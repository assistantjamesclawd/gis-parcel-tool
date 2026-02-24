#!/usr/bin/env python3
"""
Wasatch County GIS Parcel Query Tool
=====================================
Queries the Wasatch County ArcGIS REST API to find parcels by zone,
acreage, and location. Returns owner names, addresses, septic ratings,
and planning area.

Usage:
  python3 wasatch_parcel_query.py --zone RA-5 --min-acres 5 --max-acres 30
  python3 wasatch_parcel_query.py --zone M --min-acres 10 --lat 40.375 --lon -111.405 --radius 25000
  python3 wasatch_parcel_query.py --list-zones

API Endpoints:
  Zoning:   https://maps.wasatch.utah.gov/arcgis/rest/services/MapLayers/Zoning/MapServer/33
  Parcels:  https://maps.wasatch.utah.gov/arcgis/rest/services/MapLayers/Web_Map_Parcels/MapServer/20
  Assessor: https://maps.wasatch.utah.gov/arcgis/rest/services/MapLayers/Assessor_Public_Parcel/MapServer/81
  Project:  https://utility.arcgisonline.com/arcgis/rest/services/Geometry/GeometryServer/project
"""

import urllib.request
import urllib.parse
import json
import argparse
import time
import sys
import os

# Load zones database
_DB_PATH = os.path.join(os.path.dirname(__file__), 'zones_db.json')
try:
    with open(_DB_PATH) as f:
        ZONES_DB = json.load(f)
except FileNotFoundError:
    ZONES_DB = {}

def get_zone_info(county, zone_code):
    """Return zone info dict from zones_db.json, or None if not found."""
    return ZONES_DB.get('counties', {}).get(county, {}).get('zones', {}).get(zone_code)

# API endpoints
ZONE_URL = "https://maps.wasatch.utah.gov/arcgis/rest/services/MapLayers/Zoning/MapServer/33/query"
PARCEL_URL = "https://maps.wasatch.utah.gov/arcgis/rest/services/MapLayers/Web_Map_Parcels/MapServer/20/query"
ASSESSOR_URL = "https://maps.wasatch.utah.gov/arcgis/rest/services/MapLayers/Assessor_Public_Parcel/MapServer/81/query"
PROJ_URL = "https://utility.arcgisonline.com/arcgis/rest/services/Geometry/GeometryServer/project"

# Wasatch County uses WKID 102743 (Utah Central State Plane, feet)
COUNTY_SR = 102743

def project_wgs84_to_county(lat, lon):
    """Convert WGS84 lat/lng to Wasatch County coordinate system."""
    geom = json.dumps({
        "geometryType": "esriGeometryPoint",
        "geometries": [{"x": lon, "y": lat}]
    })
    params = urllib.parse.urlencode({
        'inSR': 4326,
        'outSR': COUNTY_SR,
        'geometries': geom,
        'f': 'json'
    })
    req = urllib.request.urlopen(f"{PROJ_URL}?{params}", timeout=8)
    data = json.loads(req.read())
    geoms = data.get('geometries', [{}])
    return geoms[0].get('x', 0), geoms[0].get('y', 0)

def get_zone_at_point(lat, lon):
    """Return the zone designation at a given lat/lng point."""
    x, y = project_wgs84_to_county(lat, lon)
    params = urllib.parse.urlencode({
        'geometry': json.dumps({"x": x, "y": y, "spatialReference": {"wkid": COUNTY_SR}}),
        'geometryType': 'esriGeometryPoint',
        'spatialRel': 'esriSpatialRelIntersects',
        'outFields': 'ZONE_,NAME',
        'f': 'json',
        'inSR': COUNTY_SR
    })
    req = urllib.request.urlopen(f"{ZONE_URL}?{params}", timeout=8)
    data = json.loads(req.read())
    feats = data.get('features', [])
    if feats:
        return feats[0]['attributes'].get('ZONE_', 'Unknown')
    return 'Municipal/No county zone'

def list_all_zones():
    """List all zone types in Wasatch County.
    Note: returnDistinctValues is not supported on this layer — fetch all polygons and deduplicate client-side.
    """
    params = urllib.parse.urlencode({
        'where': '1=1',
        'outFields': 'ZONE_',
        'f': 'json',
        'returnGeometry': 'false',
        'resultRecordCount': 500
    })
    req = urllib.request.urlopen(f"{ZONE_URL}?{params}", timeout=10)
    data = json.loads(req.read())
    if 'error' in data:
        raise RuntimeError(f"Zone API error: {data['error']}")
    return sorted(set(
        f['attributes']['ZONE_']
        for f in data.get('features', [])
        if f['attributes'].get('ZONE_')
    ))

def query_parcels_by_zone(zones, min_acres=5, max_acres=30, cx=None, cy=None, radius_ft=None):
    """
    Query parcels matching the given zones within an optional spatial radius.
    
    zones: list of zone codes e.g. ['RA-5', 'M', 'RA-1']
    Returns list of parcel attribute dicts.
    """
    zone_list = ','.join(f"'{z}'" for z in zones)
    where = f"Zoning IN ({zone_list}) AND TaxAcres >= {min_acres} AND TaxAcres <= {max_acres}"
    
    params = {
        'where': where,
        'outFields': 'TaxParcel,TaxAcres,Name1,Name2,PropertyAddress,PropertyCity,Zoning,PlnArea,SepticSuitability,MailAddress',
        'returnGeometry': 'false',
        'f': 'json',
        'resultRecordCount': 1000
    }
    
    if cx and cy and radius_ft:
        envelope = {
            "xmin": cx - radius_ft, "ymin": cy - radius_ft,
            "xmax": cx + radius_ft, "ymax": cy + radius_ft,
            "spatialReference": {"wkid": COUNTY_SR}
        }
        params['geometry'] = json.dumps(envelope)
        params['geometryType'] = 'esriGeometryEnvelope'
        params['spatialRel'] = 'esriSpatialRelIntersects'
        params['inSR'] = COUNTY_SR
    
    encoded = urllib.parse.urlencode(params)
    req = urllib.request.urlopen(f"{PARCEL_URL}?{encoded}", timeout=15)
    data = json.loads(req.read())
    
    features = data.get('features', [])
    result = [f['attributes'] for f in features]
    result.sort(key=lambda x: x.get('TaxAcres', 0), reverse=True)
    return result, data.get('exceededTransferLimit', False)

def print_parcels(parcels, exceeded, county='wasatch', show_zone_info=True):
    """Pretty print parcel results with zone code annotations."""
    print(f"\n{'='*60}")
    print(f"Found {len(parcels)} parcels{' (more exist — increase limit)' if exceeded else ''}")
    print(f"{'='*60}\n")
    
    last_zone = None
    
    for p in parcels:
        addr = p.get('PropertyAddress', '') or '(no address — likely undeveloped)'
        city = p.get('PropertyCity', '') or ''
        owner = p.get('Name1', 'Unknown')
        septic = p.get('SepticSuitability', 'N/A')
        zone = p.get('Zoning', '?')
        
        # Print zone info header when zone changes
        if show_zone_info and zone != last_zone:
            zi = get_zone_info(county, zone)
            if zi:
                print(f"\n── {zone}: {zi['full_name']} ──")
                print(f"   Glamping eligible: {'✅ YES' if zi.get('glamping_eligible') else '❌ NO' if zi.get('glamping_eligible') is False else '❓ Unknown'}")
                cups = [u for u in zi.get('conditional_uses', []) if u.get('use_number') == 1519]
                if cups:
                    print(f"   Group Transient Lodging (1519): CUP required")
                print(f"   Code: {zi.get('code_url', 'N/A')}")
                print()
            last_zone = zone
        
        print(f"Parcel: {p.get('TaxParcel', '?')}")
        print(f"  Zone: {zone} | Acres: {p.get('TaxAcres', 0):.2f} | Septic: {septic}/4")
        print(f"  Owner: {owner}")
        print(f"  Address: {addr}{', ' + city if city else ''}")
        print(f"  Planning Area: {p.get('PlnArea', '?')}")
        print()

def main():
    parser = argparse.ArgumentParser(description='Wasatch County GIS Parcel Query Tool')
    parser.add_argument('--zone', nargs='+', default=['RA-5', 'M', 'RA-1'],
                        help='Zone codes to search (default: RA-5 M RA-1)')
    parser.add_argument('--min-acres', type=float, default=5.0)
    parser.add_argument('--max-acres', type=float, default=30.0)
    parser.add_argument('--lat', type=float, help='Center latitude for radius search')
    parser.add_argument('--lon', type=float, help='Center longitude for radius search')
    parser.add_argument('--radius', type=float, default=25000, help='Search radius in feet (default: 25000)')
    parser.add_argument('--check-zone', nargs=2, type=float, metavar=('LAT', 'LON'),
                        help='Check zone at a specific lat/lng point')
    parser.add_argument('--list-zones', action='store_true', help='List all zone types with glamping eligibility')
    parser.add_argument('--zone-info', metavar='ZONE_CODE', help='Show detailed code info for a zone (e.g. RA-5)')
    parser.add_argument('--county', default='wasatch', help='County to query (default: wasatch)')
    parser.add_argument('--output', choices=['text', 'json', 'csv'], default='text')
    
    args = parser.parse_args()
    
    if args.list_zones:
        print(f"\n{args.county.title()} County Zone Types:\n")
        api_zones = list_all_zones()
        db_zones = ZONES_DB.get('counties', {}).get(args.county, {}).get('zones', {})
        for z in api_zones:
            zi = db_zones.get(z)
            if zi:
                eligible = '✅ Glamping eligible (CUP)' if zi.get('glamping_eligible') else '❌ Not eligible' if zi.get('glamping_eligible') is False else '❓ Unknown'
                print(f"  {z:12} {zi['full_name']}")
                print(f"             {eligible}")
            else:
                print(f"  {z:12} (no code data — add to zones_db.json)")
        return
    
    if args.zone_info:
        zi = get_zone_info(args.county, args.zone_info)
        if not zi:
            print(f"No info for zone '{args.zone_info}' in county '{args.county}'")
            print("Add it to zones_db.json")
            return
        print(f"\n{'='*60}")
        print(f"{args.zone_info}: {zi['full_name']}")
        print(f"{'='*60}")
        print(f"Chapter: {zi.get('chapter', 'N/A')}")
        print(f"Code URL: {zi.get('code_url', 'N/A')}")
        print(f"Min lot: {zi.get('min_lot_acres', 'N/A')} acres")
        print(f"Glamping eligible: {'✅ YES' if zi.get('glamping_eligible') else '❌ NO' if zi.get('glamping_eligible') is False else '❓ Unknown'}")
        print(f"\nCharacter: {zi.get('character', 'N/A')}")
        print(f"\nSTR Notes: {zi.get('statewide_str_notes', 'N/A')}")
        print(f"\nPermitted Uses:")
        for u in zi.get('permitted_uses', []):
            print(f"  • {u}")
        print(f"\nConditional Uses:")
        for u in zi.get('conditional_uses', []):
            num = f"({u['use_number']}) " if 'use_number' in u else ''
            note = f" — {u['notes']}" if 'notes' in u else ''
            print(f"  • {num}{u['description']}{note}")
        print(f"\nPlanning Areas: {', '.join(zi.get('planning_areas', []))}")
        return

    if args.check_zone:
        lat, lon = args.check_zone
        zone = get_zone_at_point(lat, lon)
        print(f"Zone at ({lat}, {lon}): {zone}")
        return
    
    cx, cy = None, None
    if args.lat and args.lon:
        print(f"Projecting center point ({args.lat}, {args.lon})...")
        cx, cy = project_wgs84_to_county(args.lat, args.lon)
        print(f"  → County coords: ({cx:.0f}, {cy:.0f})")
    
    print(f"Querying zones: {args.zone}")
    print(f"Acreage: {args.min_acres} – {args.max_acres} acres")
    if cx:
        print(f"Radius: {args.radius:,.0f} ft from center point")
    
    parcels, exceeded = query_parcels_by_zone(
        args.zone,
        min_acres=args.min_acres,
        max_acres=args.max_acres,
        cx=cx, cy=cy,
        radius_ft=args.radius if cx else None
    )
    
    if args.output == 'json':
        print(json.dumps(parcels, indent=2))
    elif args.output == 'csv':
        if parcels:
            fields = list(parcels[0].keys())
            print(','.join(fields))
            for p in parcels:
                print(','.join(str(p.get(f, '')) for f in fields))
    else:
        print_parcels(parcels, exceeded, county=args.county)
        
        # Summary by planning area
        areas = {}
        for p in parcels:
            area = p.get('PlnArea', 'Unknown')
            areas[area] = areas.get(area, 0) + 1
        print("\nBy Planning Area:")
        for area, count in sorted(areas.items(), key=lambda x: x[1], reverse=True):
            print(f"  {area}: {count} parcels")

if __name__ == '__main__':
    main()

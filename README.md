# GIS Parcel Query Tool

Built during Utah glamping resort research (Feb 24, 2026).

## What It Does

Queries county ArcGIS REST APIs to find parcels by zone, acreage, and location — bypassing the need for a browser or interactive GIS map. Returns confirmed zone designations, owner names, addresses, acreage, and septic suitability.

## Why It Matters

Most real estate searches only show listed properties. This tool finds **all parcels** in a target zone — including off-market land — so you can approach owners directly. Combined with zoning code research (what uses each zone allows), this lets you build a targeted acquisition list before anything hits Zillow.

## Current Implementation

**Wasatch County, Utah** — `wasatch_parcel_query.py`

API base: `https://maps.wasatch.utah.gov/arcgis/rest/services/`

Key endpoints:
- `MapLayers/Zoning/MapServer/33` — Zoning polygons (field: `ZONE_`)
- `MapLayers/Web_Map_Parcels/MapServer/20` — Full parcel data (owner, address, septic, planning area)
- `MapLayers/Assessor_Public_Parcel/MapServer/81` — Assessor data (acreage, parcel ID)

Coordinate system: WKID 102743 (Utah Central State Plane, feet)
Projection service: ArcGIS Online geometry server

## Usage

```bash
# Find all RA-5 parcels 5-30 acres in Wasatch County
python3 wasatch_parcel_query.py --zone RA-5 --min-acres 5 --max-acres 30

# Search near Wallsburg (lat/lng)
python3 wasatch_parcel_query.py --zone RA-5 M --lat 40.375 --lon -111.405 --radius 20000

# Check zone at a specific point
python3 wasatch_parcel_query.py --check-zone 40.375 -111.405

# List all zone types
python3 wasatch_parcel_query.py --list-zones

# Export to CSV
python3 wasatch_parcel_query.py --zone RA-5 --output csv > wasatch_ra5_parcels.csv

# Export to JSON
python3 wasatch_parcel_query.py --zone RA-5 M RA-1 --output json > all_parcels.json
```

## Key Finding (Wasatch County)

Group Transient Lodging (Use #1519) is a Conditional Use in:
- **RA-5** (Residential-Agricultural, 5-acre min) — abundant in Wallsburg, Heber Valley South, Daniel
- **RA-1** (Residential-Agricultural, 1-acre min) — widespread Heber Valley
- **M** (Mountain Zone) — East Hills, Lake Creek corridor

This means a glamping resort can be developed on rural residential/mountain land with a CUP — not just on rare commercial parcels.

## Extending to Other Counties

Most Utah counties use ArcGIS REST APIs. Pattern to replicate:

1. Find the county's ArcGIS server: `maps.[county].utah.gov/arcgis/rest/services`
2. Identify the Zoning layer and its zone field name
3. Identify the Parcel/Assessor layer with owner/acreage data
4. Determine the coordinate system (usually a Utah State Plane projection)

Counties to add next:
- Washington County (Zion corridor) — `maps.washco.utah.gov` (confirmed working)
- Garfield County (Bryce corridor)
- Iron County (Cedar City/Brian Head)
- Weber County (Ogden Valley) — `maps.wasatch.utah.gov`... wait, that's Wasatch. Weber is `webercountyutah.gov/GIS/gizmo2`

## Product Potential

This pattern — zone lookup + parcel owner data + listing overlay — is a genuinely useful product for:
- Real estate developers finding off-market land in specific zones
- Glamping/STR resort developers identifying CUP-eligible parcels
- Any buyer who wants to approach landowners directly before listing

Could be productized as a SaaS tool: pick county → pick zone → get parcel list with owner contacts.

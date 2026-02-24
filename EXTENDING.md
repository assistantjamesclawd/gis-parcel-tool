# Extending to Other Counties

## How to Add a New County

Most US counties with modern GIS infrastructure use ArcGIS Server REST APIs.
The pattern is the same — only the URLs, layer IDs, field names, and coordinate systems change.

### Step 1: Find the ArcGIS REST endpoint

Common patterns:
```
https://maps.[county].utah.gov/arcgis/rest/services
https://gis.[county].gov/arcgis/rest/services
https://[county].maps.arcgis.com/arcgis/rest/services
https://arcgis.[county].[state].gov/arcgis/rest/services
```

Or search: `"[County Name] ArcGIS REST services zoning"`

### Step 2: Find the Zoning layer

Browse the services list for something named `Zoning`, `LandUse`, `Planning`, or similar.
Get the layer JSON to find field names:
```
GET /MapServer?f=json
GET /MapServer/0?f=json   ← check "fields" array for zone field name
```

### Step 3: Find the Parcel layer

Look for: `Parcel`, `Assessor`, `TaxParcel`, `WebMapParcels`
Key fields you want: owner name, mailing address, property address, acreage, parcel ID

### Step 4: Determine the coordinate system

Check `spatialReference.wkid` in the MapServer JSON response.
Utah counties commonly use:
- 102743 (Utah Central State Plane, feet) — Wasatch, Salt Lake
- 102742 (Utah North State Plane, feet) — Weber, Cache, Davis
- 102744 (Utah South State Plane, feet) — Washington, Kane, Iron, Garfield

### Step 5: Create a county config

```python
COUNTY_CONFIGS = {
    "wasatch": {
        "zone_url": "https://maps.wasatch.utah.gov/arcgis/rest/services/MapLayers/Zoning/MapServer/33/query",
        "parcel_url": "https://maps.wasatch.utah.gov/arcgis/rest/services/MapLayers/Web_Map_Parcels/MapServer/20/query",
        "zone_field": "ZONE_",
        "acres_field": "TaxAcres",
        "owner_field": "Name1",
        "address_field": "PropertyAddress",
        "sr": 102743,
    },
    "washington": {
        "zone_url": "https://gis.washco.utah.gov/portal/apps/...",
        "parcel_url": "...",
        "zone_field": "ZONE_TYPE",  # may differ
        "acres_field": "GIS_ACRES",
        "owner_field": "OWNER",
        "address_field": "SITUS_ADDR",
        "sr": 102744,  # Utah South
    },
}
```

## Utah Counties — Status

| County | ArcGIS Available | Zoning Layer Found | Notes |
|--------|-----------------|-------------------|-------|
| Wasatch | ✅ | ✅ Layer 33 | Fully working |
| Washington | ✅ | 🔍 To explore | gis.washco.utah.gov |
| Weber | ✅ | 🔍 To explore | webercountyutah.gov/GIS/gizmo2 |
| Garfield | ❓ | ❓ | Small county, may have limited GIS |
| Iron | ❓ | ❓ | To investigate |
| Kane | ✅ | 🔍 To explore | gis.kane.utah.gov |
| Summit | ✅ | 🔍 To explore | summitcounty.gis.utah.gov |

## STR-Relevant Zones by County (Research Notes)

### Wasatch County
- **RA-5** — Group Transient Lodging is CUP (Use #1519) ✅
- **RA-1** — Group Transient Lodging is CUP ✅
- **M** (Mountain) — Group Transient Lodging is CUP ✅
- Source: wasatch.municipalcodeonline.com, chapters 16.07–16.09

### Weber County
- **DRR-1** (Destination Resort Recreation) — glamping permitted by right ✅
- **FV-3** (Forest Valley) — STR requires CUP ⚠️
- **FR-3** (Forest Residential) — STR requires CUP ⚠️
- Note: DRR-1 land mostly owned by Snowbasin Resort Co. / Ogden City Corp.

### Washington County
- Resort Overlay Zone — STR/glamping allowed ✅
- Fire sprinkler requirement if occupancy >10 ⚠️

### Kane County
- Resort Commercial (RC) — STR/lodging allowed ✅
- Min lot size: 10,000 sq ft
- C-2 Commercial — also allows lodging ✅

### Summit County
- Resort Center (RC) — allowed ✅ but land costs $1M+/acre
- Eastern Planning District — case-by-case, outside Park City moratorium
- Coalville: MPD pathway proven (Wohali: 303 resort units approved)

## Use Case Ideas

Beyond glamping, this tool pattern is useful for:
- **Solar farms** — find agricultural/open land in utility corridors
- **Cell towers** — find parcels in highway commercial zones
- **Tiny home communities** — find counties where ADUs are CUP
- **Cannabis operations** — find industrial/agricultural zones where permitted
- **Warehouse/logistics** — find I-zoned parcels above size threshold
- **Conservation easements** — find large agricultural parcels eligible for easements

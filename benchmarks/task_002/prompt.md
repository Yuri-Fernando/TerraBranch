# Repair CRS axis order

The input positions are stored as `[latitude, longitude]`. Emit GeoJSON-order
coordinates `[longitude, latitude]` and preserve the declared EPSG:4326 CRS.


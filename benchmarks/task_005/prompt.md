# Join fire points to the nearest climate cell

For each point, choose the independently nearest latitude and longitude grid
coordinates. Return fire IDs and sampled temperature anomaly. Coordinates are
EPSG:4326 and ties select the lowest grid index.


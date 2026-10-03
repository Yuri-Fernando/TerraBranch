import json
import sys
from pathlib import Path

source, output = map(Path, sys.argv[1:3])
data = json.loads((source / "join.json").read_text())
values = []
for fire in data["fires"]:
    y = min(range(len(data["latitude"])), key=lambda i: abs(data["latitude"][i] - fire["latitude"]))
    x = min(range(len(data["longitude"])), key=lambda i: abs(data["longitude"][i] - fire["longitude"]))
    values.append(data["temperature_anomaly"][y][x])
result = {"crs": data["crs"], "fire_id": [f["fire_id"] for f in data["fires"]], "temperature_anomaly": values}
output.mkdir(parents=True, exist_ok=True)
(output / "result.json").write_text(json.dumps(result))


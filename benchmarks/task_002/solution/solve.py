import json
import sys
from pathlib import Path

source, output = map(Path, sys.argv[1:3])
data = json.loads((source / "points.json").read_text())
result = {"axis_order": ["longitude", "latitude"], "crs": data["crs"], "points": [[p[1], p[0]] for p in data["points"]]}
output.mkdir(parents=True, exist_ok=True)
(output / "result.json").write_text(json.dumps(result))


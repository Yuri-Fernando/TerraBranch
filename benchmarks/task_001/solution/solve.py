import json
import sys
from pathlib import Path

source, output = map(Path, sys.argv[1:3])
data = json.loads((source / "temperature.json").read_text())
result = {"values": [value - 273.15 for value in data["values"]], "units": "degC", "standard_name": data["standard_name"]}
output.mkdir(parents=True, exist_ok=True)
(output / "result.json").write_text(json.dumps(result))


import json
import sys
from pathlib import Path

source, output = map(Path, sys.argv[1:3])
data = json.loads((source / "series.json").read_text())
mean = sum(data["values"]) / len(data["values"])
result = {"climatology": mean, "anomalies": [v - mean for v in data["values"]], "units": data["units"], "baseline": data["baseline"]}
output.mkdir(parents=True, exist_ok=True)
(output / "result.json").write_text(json.dumps(result))


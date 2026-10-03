import json
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

source, output = map(Path, sys.argv[1:3])
data = json.loads((source / "timestamps.json").read_text())
counts = Counter(data["timestamps"])
day, end = date.fromisoformat(data["start"]), date.fromisoformat(data["end"])
expected = []
while day <= end:
    expected.append(day.isoformat())
    day += timedelta(days=1)
result = {"missing": sorted(set(expected) - set(counts)), "duplicates": sorted(k for k, v in counts.items() if v > 1), "frequency": data["frequency"]}
output.mkdir(parents=True, exist_ok=True)
(output / "result.json").write_text(json.dumps(result))


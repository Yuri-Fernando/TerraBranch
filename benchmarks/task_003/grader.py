import sys
from pathlib import Path
from terrabench.benchmark import evaluate_task

print(evaluate_task(Path(__file__).parent, Path(sys.argv[1])))


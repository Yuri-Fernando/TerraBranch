from pathlib import Path

import build_end_to_end_notebook as builder

builder.NOTEBOOK = (
    Path(__file__).resolve().parents[1]
    / "notebooks"
    / "scientific_validation"
    / "terrabench_climate_fire_tutorial.ipynb"
)

if __name__ == "__main__":
    builder.main()

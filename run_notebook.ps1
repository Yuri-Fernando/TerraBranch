$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $projectRoot

py -3.12 -m ipykernel install --user --name terrabench-py312 --display-name "TerraBench Python 3.12"
py -3.12 -m jupyter lab notebooks/scientific_validation/terrabench_climate_fire_tutorial.ipynb

# Scientific validation notebooks

Use `terrabench_climate_fire_tutorial.ipynb` for the new reproducible tutorial:

```powershell
py -3.12 -m pip install -r requirements-notebook.txt
py -3.12 -m jupyter lab notebooks/scientific_validation/terrabench_climate_fire_tutorial.ipynb
```

`TerraBench_EarthLab_End_to_End.ipynb` predates this tutorial and is preserved
unchanged. The new notebook has a unique filename to prevent Google Drive from
merging the two artifacts.

To rebuild the tutorial's clean source from the versioned template logic:

```powershell
py -3.12 scripts/build_climate_fire_tutorial.py
```

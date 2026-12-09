"""Copy aggregate results and simplified neighborhood boundaries into site/. Run after analyze.py."""
import json
from pathlib import Path

import shapely
from shapely.geometry import mapping, shape

ROOT = Path(__file__).parent
res = json.loads((ROOT / "results" / "results.json").read_text())
(ROOT / "site" / "data.js").write_text("const RESULTS = " + json.dumps(res, separators=(",", ":")) + ";\n")

fix = {"Iah / Airport Area": "IAH / Airport Area", "Macgregor": "MacGregor"}
feats = []
for f in json.loads((ROOT / "data" / "super_neighborhoods.geojson").read_text())["features"]:
    g = shapely.set_precision(shape(f["geometry"]).simplify(0.0006, preserve_topology=True), 0.00001)
    name = f["properties"]["SNBNAME"].title()
    feats.append({"type": "Feature", "properties": {"name": fix.get(name, name)}, "geometry": mapping(g)})
areas = {"type": "FeatureCollection", "features": feats}
(ROOT / "site" / "areas.js").write_text("const AREAS = " + json.dumps(areas, separators=(",", ":")) + ";\n")
fu = ROOT / "results" / "followup.json"
if fu.exists():
    f = json.loads(fu.read_text())
    (ROOT / "site" / "followup.js").write_text("const FOLLOW = " + json.dumps(f, separators=(",", ":")) + ";\n")
print("wrote site/data.js, site/areas.js and site/followup.js")

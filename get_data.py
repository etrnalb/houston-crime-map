"""Download HPD's yearly NIBRS files and the super neighborhood boundaries into data/ (not committed)."""
import sys
import time
from pathlib import Path

import requests

DATA = Path(__file__).parent / "data"
CSV = "https://www.houstontx.gov/sites/default/files/migrated/police/cs/xls/NIBRSPublicView{year}.csv"
AREAS = ("https://services.arcgis.com/NummVBqZSIJKUeVR/arcgis/rest/services/COH_Super_Neighborhoods_view/"
         "FeatureServer/3/query?where=1%3D1&outFields=POLYID,SNBNAME&outSR=4326&f=geojson")
HEADERS = {"User-Agent": "houston-crime-map (research; github.com/etrnalb/houston-crime-map)"}


def fetch(url, path):
    r = requests.get(url, headers=HEADERS, timeout=300)
    r.raise_for_status()
    path.write_bytes(r.content)
    print(f"{path.name}: {len(r.content) / 1e6:.1f} MB")


def main(years=range(2019, 2027)):
    DATA.mkdir(exist_ok=True)
    for y in years:
        fetch(CSV.format(year=y), DATA / f"nibrs_{y}.csv")
        time.sleep(2)
    fetch(AREAS, DATA / "super_neighborhoods.geojson")


if __name__ == "__main__":
    main(*(range(int(a), int(a) + 1) for a in sys.argv[1:2]))

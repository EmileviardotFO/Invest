"""EUR/USD : taux de référence quotidien de la BCE (API publique, gratuite, sans clé).

Écrit : data/fx.json — dernier taux, taux du 1er jour ouvré de l'année, points de fin de mois sur 2 ans.
"""
import csv
import io
import json
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "fx.json"
URL = "https://data-api.ecb.europa.eu/service/data/EXR/D.USD.EUR.SP00.A?format=csvdata&startPeriod={start}"
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def main():
    start = f"{date.today().year - 2}-01-01"
    with urllib.request.urlopen(URL.format(start=start), timeout=60) as r:
        rows = list(csv.DictReader(io.StringIO(r.read().decode("utf-8"))))
    obs = [(x["TIME_PERIOD"], float(x["OBS_VALUE"])) for x in rows if x.get("OBS_VALUE")]
    obs.sort()
    last_d, last_v = obs[-1]
    y = last_d[:4]
    prev_year = [v for d, v in obs if d < f"{y}-01-01"]
    ends = {}
    for d, v in obs:
        ends[d[:7]] = (d, v)  # dernier taux de chaque mois
    pts = [{"d": d, "v": v, "label": f"{MOIS[int(m[5:]) - 1]} {m[2:4]}"} for m, (d, v) in sorted(ends.items())][-13:]
    out = {
        "updated": date.today().isoformat(),
        "note": "Généré par scripts/fetch_fx.py (taux de référence BCE).",
        "EURUSD": {
            "last": last_v,
            "last_date": last_d,
            "year_start": prev_year[-1] if prev_year else obs[0][1],
            "points": pts,
        },
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"EUR/USD {last_v} au {last_d}")


if __name__ == "__main__":
    main()

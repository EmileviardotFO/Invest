"""Cours de toutes les valeurs suivies (Yahoo Finance via yfinance, gratuit).

Lit : data/universe.json (liste des tickers), data/veille/*.json (indicateurs), data/prices.json (historique déjà collecté)
Écrit : data/prices.json — dernière clôture, 30 dernières séances, clôtures de fin de mois sur 5 ans.
Ne supprime jamais un historique existant : les nouvelles valeurs complètent les anciennes.
"""
import json
from datetime import date
from pathlib import Path

import yfinance as yf

ROOT = Path(__file__).resolve().parent.parent
UNIVERSE = ROOT / "data" / "universe.json"
OUT = ROOT / "data" / "prices.json"


def tickers():
    u = json.loads(UNIVERSE.read_text(encoding="utf-8"))
    for c in u["categories"]:
        for it in c["items"]:
            if it["type"] != "devise":
                yield it["ticker"], it.get("currency", "EUR")
    # Produits des fiches instruments (ETF, crypto) : même collecte, pour valoriser le portefeuille
    inst = json.loads((ROOT / "data" / "instruments.json").read_text(encoding="utf-8"))
    for v in inst["items"].values():
        if v.get("ticker"):
            yield v["ticker"], "EUR"
    # Indicateurs des tableaux de veille (taux, cours en dollars) : collectés sans être affichés dans l'univers
    for p in sorted((ROOT / "data" / "veille").glob("*.json")):
        for tk in json.loads(p.read_text(encoding="utf-8")).get("tickers", []):
            yield tk, "USD"


def main():
    out = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"series": {}}
    series = out.setdefault("series", {})
    for tk, cur in dict(tickers()).items():
        try:
            h = yf.Ticker(tk).history(period="5y", interval="1d", auto_adjust=False)
        except Exception as e:  # une source en panne ne doit pas bloquer les autres
            print(f"{tk} : échec ({e})")
            continue
        if h.empty:
            print(f"{tk} : aucune donnée")
            continue
        close = h["Close"].dropna()
        monthly = close.resample("ME").last().dropna()
        old = series.get(tk, {})
        months = {x["m"]: x["c"] for x in old.get("monthly", [])}
        months.update({d.strftime("%Y-%m"): round(float(v), 4) for d, v in monthly.items()})
        daily = {x["d"]: x["c"] for x in old.get("daily", [])}
        daily.update({d.strftime("%Y-%m-%d"): round(float(v), 4) for d, v in close.tail(30).items()})
        days = sorted(daily)
        series[tk] = {
            "currency": cur,
            "last": daily[days[-1]],
            "last_date": days[-1],
            "prev": daily[days[-2]] if len(days) > 1 else None,
            "daily": [{"d": d, "c": daily[d]} for d in days[-30:]],
            "monthly": [{"m": m, "c": months[m]} for m in sorted(months)],
            "high_52w": round(float(close.tail(252).max()), 2),
            "low_52w": round(float(close.tail(252).min()), 2),
            "ma200": round(float(close.tail(200).mean()), 2),
        }
        print(f"{tk} : {series[tk]['last']} au {series[tk]['last_date']}")
    out["updated"] = date.today().isoformat()
    out["note"] = "Généré par scripts/fetch_prices.py (Yahoo Finance via yfinance). Clôtures non ajustées."
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

"""Cours des catégories de la page Marchés (Yahoo Finance via yfinance, gratuit).

Lit : data/marches/*.json (ETF et sociétés de chaque catégorie), data/market.json (dernier état connu)
Écrit : data/market.json — par valeur : dernière clôture, performances (1 jour, 1 semaine, 1 mois, depuis janvier,
        1 an, 5 ans), 52 clôtures hebdomadaires ; embarqué dans la page.
        docs/charts/<valeur>.json — 400 dernières séances + clôtures hebdomadaires sur 5 ans ; chargé à la demande
        par le graphique de cours.
Une valeur introuvable est notée dans « missing » et garde son dernier état connu.
"""
import json
import re
import time
from datetime import date, timedelta
from pathlib import Path

import yfinance as yf

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "market.json"
CHARTS = ROOT / "docs" / "charts"
CUR = {".PA": "EUR", ".DE": "EUR", ".AS": "EUR", ".MI": "EUR", ".HE": "EUR", ".BR": "EUR", ".MC": "EUR", ".SW": "CHF",
       ".L": "GBp", ".ST": "SEK", ".OL": "NOK", ".CO": "DKK"}


def currency(tk):
    if tk.endswith("-EUR"):
        return "EUR"
    m = re.search(r"\.[A-Z]+$", tk)
    return CUR.get(m.group(0), "USD") if m else "USD"


def safe(tk):
    return re.sub(r"[^A-Za-z0-9]", "_", tk)


def tickers():
    seen = []
    for p in sorted((ROOT / "data" / "marches").glob("*.json")):
        c = json.loads(p.read_text(encoding="utf-8"))
        for it in c.get("etfs", []) + c.get("companies", []):
            if it["tk"] not in seen:
                seen.append(it["tk"])
    return seen


def pct(last, ref):
    return round((last / ref - 1) * 100, 2) if ref else None


def main():
    out = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"t": {}}
    T, missing = out.setdefault("t", {}), []
    CHARTS.mkdir(parents=True, exist_ok=True)
    for tk in tickers():
        try:
            h = yf.Ticker(tk).history(period="5y", interval="1d", auto_adjust=False)
            close = h["Close"].dropna()
        except Exception as e:  # une valeur en panne ne doit pas bloquer les autres
            print(f"{tk} : échec ({e})")
            close = []
        if len(close) < 2:
            print(f"{tk} : aucune donnée")
            missing.append(tk)
            continue
        close.index = close.index.tz_localize(None)
        last, d = float(close.iloc[-1]), close.index[-1]

        def at(day):  # dernière clôture à cette date ou avant
            s = close[close.index <= day]
            return float(s.iloc[-1]) if len(s) else None

        five = float(close.iloc[0]) if (d - close.index[0]).days > 1750 else None  # 5 ans si l'historique les couvre
        weekly = close.resample("W-FRI").last().dropna()
        T[tk] = {
            "cur": currency(tk), "l": round(last, 4), "d": d.strftime("%Y-%m-%d"),
            "p": {"d1": pct(last, float(close.iloc[-2])), "w1": pct(last, at(d - timedelta(days=7))),
                  "m1": pct(last, at(d - timedelta(days=30))), "ytd": pct(last, at(d.replace(month=1, day=1) - timedelta(days=1))),
                  "y1": pct(last, at(d - timedelta(days=365))), "y5": pct(last, five)},
            "hi": round(float(close.tail(252).max()), 4), "lo": round(float(close.tail(252).min()), 4),
            "w": [round(float(v), 4) for v in weekly.tail(53)],
        }
        daily = close.tail(400)
        older = weekly[weekly.index < daily.index[0]]
        (CHARTS / f"{safe(tk)}.json").write_text(json.dumps({
            "t": tk, "cur": currency(tk),
            "wd": [x.strftime("%Y-%m-%d") for x in older.index], "wc": [round(float(v), 4) for v in older],
            "d": [x.strftime("%Y-%m-%d") for x in daily.index], "c": [round(float(v), 4) for v in daily],
        }, separators=(",", ":")), encoding="utf-8")
        print(f"{tk} : {T[tk]['l']} {T[tk]['cur']} au {T[tk]['d']}")
        time.sleep(0.15)
    out["updated"] = date.today().isoformat()
    out["missing"] = missing
    out["note"] = "Généré par scripts/fetch_market.py (Yahoo Finance via yfinance). Clôtures non ajustées des dividendes, en devise de cotation."
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(T)} valeurs, {len(missing)} introuvables : {missing}")


if __name__ == "__main__":
    main()

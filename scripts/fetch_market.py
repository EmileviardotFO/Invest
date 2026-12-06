"""Cours des catégories de la page Marchés (Yahoo Finance via yfinance, gratuit).

Lit : data/marches/*.json (ETF et sociétés de chaque catégorie), data/market.json (dernier état connu)
Écrit : data/market.json — par valeur : dernière clôture, performances (1 jour, 1 semaine, 1 mois, depuis janvier,
        1 an, 5 ans), 52 clôtures hebdomadaires ; embarqué dans la page.
        docs/charts/<valeur>.json — 400 dernières séances + clôtures hebdomadaires sur 5 ans ; chargé à la demande
        par le graphique de cours.
        data/profiles.json — fiche d'identité de chaque valeur (secteur, effectifs, capitalisation), relue chaque mois.
Une valeur introuvable est notée dans « missing » et garde son dernier état connu ; le champ « alts » d'une valeur
donne des symboles de rechange.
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
    """Valeur -> symboles Yahoo de rechange (champ « alts ») à essayer si le premier ne répond pas."""
    seen = {}
    for p in sorted((ROOT / "data" / "marches").glob("*.json")):
        c = json.loads(p.read_text(encoding="utf-8"))
        for it in c.get("etfs", []) + c.get("companies", []):
            seen.setdefault(it["tk"], it.get("alts", []))
    return seen


def history(sym):
    try:
        h = yf.Ticker(sym).history(period="5y", interval="1d", auto_adjust=False)
        return h["Close"].dropna()
    except Exception as e:  # une valeur en panne ne doit pas bloquer les autres
        print(f"{sym} : échec ({e})")
        return []


def profile(sym, old):
    """Fiche d'identité (secteur, effectifs, capitalisation, résumé en anglais) : relue au plus une fois par mois."""
    if old and old.get("at", "") > (date.today() - timedelta(days=30)).isoformat():
        return old
    try:
        i = yf.Ticker(sym).info or {}
    except Exception as e:
        print(f"{sym} : fiche indisponible ({e})")
        return old
    keep = {"sector": i.get("sector"), "industry": i.get("industry"), "country": i.get("country"), "employees": i.get("fullTimeEmployees"),
            "mcap": i.get("marketCap"), "mcur": i.get("currency"), "web": i.get("website"), "sum": i.get("longBusinessSummary"),
            "pe": i.get("trailingPE"), "dy": i.get("dividendYield"), "family": i.get("fundFamily"), "assets": i.get("totalAssets")}
    keep = {k: v for k, v in keep.items() if v not in (None, "")}
    return {**keep, "at": date.today().isoformat()} if keep else old


def pct(last, ref):
    return round((last / ref - 1) * 100, 2) if ref else None


def main():
    out = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"t": {}}
    T, missing = out.setdefault("t", {}), []
    CHARTS.mkdir(parents=True, exist_ok=True)
    PF = ROOT / "data" / "profiles.json"
    profiles = json.loads(PF.read_text(encoding="utf-8")) if PF.exists() else {}
    for tk, alts in tickers().items():
        src, close = tk, history(tk)
        for alt in alts:
            if len(close) >= 2:
                break
            src, close = alt, history(alt)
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
        if src != tk:
            T[tk]["src"] = src
        pf = profile(src, profiles.get(tk))
        if pf:
            profiles[tk] = pf
            if pf.get("mcur"):  # devise réelle de cotation, plus sûre que celle déduite du suffixe
                T[tk]["cur"] = pf["mcur"]
            if pf.get("mcap"):
                T[tk]["mc"], T[tk]["mcur"] = pf["mcap"], pf.get("mcur")
        daily = close.tail(400)
        older = weekly[weekly.index < daily.index[0]]
        (CHARTS / f"{safe(tk)}.json").write_text(json.dumps({
            "t": tk, "cur": T[tk]["cur"], "info": {k: v for k, v in (profiles.get(tk) or {}).items() if k != "at"},
            "wd": [x.strftime("%Y-%m-%d") for x in older.index], "wc": [round(float(v), 4) for v in older],
            "d": [x.strftime("%Y-%m-%d") for x in daily.index], "c": [round(float(v), 4) for v in daily],
        }, separators=(",", ":")), encoding="utf-8")
        print(f"{tk} : {T[tk]['l']} {T[tk]['cur']} au {T[tk]['d']}")
        time.sleep(0.15)
    PF.write_text(json.dumps(profiles, ensure_ascii=False, indent=1), encoding="utf-8")
    out["updated"] = date.today().isoformat()
    out["missing"] = missing
    out["note"] = "Généré par scripts/fetch_market.py (Yahoo Finance via yfinance). Clôtures non ajustées des dividendes, en devise de cotation."
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(T)} valeurs, {len(missing)} introuvables : {missing}")


if __name__ == "__main__":
    main()

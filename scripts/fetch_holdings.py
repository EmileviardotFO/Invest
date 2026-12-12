#!/usr/bin/env python3
"""Composition des ETF (lignes et poids) → docs/etf/<valeur>.json, lu à la demande par l'app et le site.

Sources, par ordre de priorité :
1. `data/etf_compositions.json` (manuel) : relevé sur le site de l'émetteur, daté et sourcé. L'emporte toujours.
2. Yahoo via yfinance (`funds_data.top_holdings`) : dix premières lignes et leur poids, plus la répartition
   sectorielle. Gratuit, sans clé ; Yahoo ne publie pas la composition complète.

Univers : tous les ETF des catégories de la page Marchés (`data/marches/*.json`, champ `etf`) et les ETF des fiches
produits (`data/instruments.json`, kind « ETF »). Une composition bouge peu : chaque fichier est relu au plus une fois
tous les REFRESH_DAYS jours (BUDGET fichiers par passage), sauf avec --force.
On corrige ce script, jamais les fichiers générés.
"""
import json, re, sys, datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "etf"
MANUAL = ROOT / "data" / "etf_compositions.json"
REFRESH_DAYS = 20
BUDGET = 60
TODAY = dt.date.today().isoformat()


def safe(tk):
    return re.sub(r"[^A-Za-z0-9]", "_", tk)


def universe():
    """Symbole Yahoo -> {name, isin, alts}."""
    u = {}
    for p in sorted((ROOT / "data" / "marches").glob("*.json")):
        c = json.loads(p.read_text(encoding="utf-8"))
        for it in c.get("etfs", []):
            if it.get("tk"):
                u.setdefault(it["tk"], {"name": it.get("name"), "isin": it.get("isin"), "alts": it.get("alts", [])})
    ins = json.loads((ROOT / "data" / "instruments.json").read_text(encoding="utf-8"))
    for isin, it in ins.get("items", {}).items():
        if it.get("kind") == "ETF" and it.get("ticker"):
            u.setdefault(it["ticker"], {"name": it.get("name"), "isin": isin, "alts": []})
    return u


def fresh(path):
    try:
        d = json.loads(path.read_text(encoding="utf-8")).get("lu") or "2000-01-01"
        return (dt.date.today() - dt.date.fromisoformat(d)).days < REFRESH_DAYS
    except Exception:
        return False


def pct(x):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return x


SECTEURS = {"technology": "Technologie", "financial services": "Finance", "healthcare": "Santé",
            "consumer cyclical": "Consommation cyclique", "communication services": "Communication",
            "industrials": "Industrie", "consumer defensive": "Consommation de base", "energy": "Énergie",
            "utilities": "Services publics", "realestate": "Immobilier", "real estate": "Immobilier",
            "basic materials": "Matériaux"}


def fr_sectors(rows):
    return [[SECTEURS.get(str(n).lower(), n), v] for n, v in rows]


def from_yahoo(sym):
    import yfinance as yf
    fd = yf.Ticker(sym).funds_data
    th = fd.top_holdings
    if th is None or len(th) == 0:
        return None
    col = "Holding Percent" if "Holding Percent" in th.columns else th.columns[-1]
    vals = [pct(v) for v in th[col].tolist()]
    scale = 100.0 if vals and max(v or 0 for v in vals) <= 1.0 else 1.0
    rows = []
    for (s, r), v in zip(th.iterrows(), vals):
        if v is None:
            continue
        name = str(r.get("Name") or s)
        rows.append([name, round(v * scale, 2), str(s) if s and str(s) != name else None])
    sectors = []
    try:
        sw = fd.sector_weightings or {}
        sectors = sorted(([k.replace("_", " "), round(float(v) * 100, 1)] for k, v in sw.items() if v), key=lambda x: -x[1])
    except Exception:
        pass
    return {"rows": rows, "sectors": sectors, "src": "Yahoo Finance (dix premières lignes)", "asof": None, "n": None}


def main():
    force = "--force" in sys.argv
    OUT.mkdir(parents=True, exist_ok=True)
    manual = json.loads(MANUAL.read_text(encoding="utf-8")).get("etf", {}) if MANUAL.exists() else {}
    done = 0
    # Les ETF à proxy passent après les autres (ils recopient un fichier déjà écrit)
    for tk, meta in sorted(universe().items(), key=lambda kv: bool((manual.get(kv[0]) or {}).get("proxy"))):
        path = OUT / f"{safe(tk)}.json"
        m = manual.get(tk) or (manual.get(meta.get("isin")) if meta.get("isin") else None)
        if m and m.get("proxy"):
            # ETF synthétique : le panier détenu n'est pas l'exposition ; on montre l'indice via un ETF physique
            pp = OUT / f"{safe(m['proxy'])}.json"
            if not pp.exists():
                continue
            P = json.loads(pp.read_text(encoding="utf-8"))
            data = {"rows": P["rows"], "sectors": P.get("sectors", []), "asof": P.get("asof"), "n": P.get("n"),
                    "lu": P.get("lu"), "src": m["src"] + " — lignes de " + (P.get("name") or m["proxy"]) + ", " + P.get("src", "")}
            m = None
        elif m:
            data = {"rows": [[r["name"], r["w"], r.get("tk")] for r in m["rows"]], "sectors": m.get("sectors", []),
                    "src": m["src"], "asof": m.get("asof"), "n": m.get("n")}
        else:
            if not force and fresh(path):
                continue
            if done >= BUDGET:
                continue
            data = None
            for sym in [tk] + list(meta.get("alts", [])):
                try:
                    data = from_yahoo(sym)
                except Exception as e:  # une valeur en panne ne doit pas bloquer les autres
                    print(f"{sym} : échec ({e})")
                if data:
                    break
            done += 1
            if not data:
                print(f"{tk} : pas de composition disponible")
                continue
        data["sectors"] = fr_sectors(data.get("sectors") or [])
        top = round(sum(r[1] for r in data["rows"] if r[1]), 2)
        out = {"tk": tk, "name": meta.get("name"), "isin": meta.get("isin"), "lu": data.get("lu") or (data["asof"] if m else TODAY), "asof": data["asof"],
               "src": data["src"], "n": data["n"], "top": top, "other": round(max(0.0, 100 - top), 2) if top else None,
               "rows": data["rows"], "sectors": data["sectors"]}
        path.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"{tk} : {len(data['rows'])} lignes ({data['src']})")


if __name__ == "__main__":
    main()

"""Données de l'application mobile (docs/app/).

Lit : data/market.json, data/marches.json, data/marches/*.json, data/analyses.json, data/catalogue.json,
      data/news.json, data/suivi.json, data/queue.json, docs/fiches/*.json, docs/charts/*.json (liste seulement)
Écrit : docs/app/data/core.json  (chargé au démarrage : cours, catégories, analyses, news, veille)
        docs/app/data/search.json (chargé à la première recherche : catalogue complet)
Lancer : python3 scripts/build_app.py (appelé aussi à la fin de build_site.py)
Rien de personnel ici : les listes et notes d'Emile restent dans le navigateur (localStorage, partagé avec le site).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DOCS = ROOT / "docs"
OUT = DOCS / "app" / "data"

PERF = ["d1", "w1", "m1", "ytd", "y1", "y5"]


def load(p, default=None):
    p = Path(p)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def fname(tk):
    """Même règle que le site : caractères spéciaux remplacés par _."""
    return "".join(c if c.isalnum() else "_" for c in tk)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    market = load(DATA / "market.json", {"t": {}})
    # Cours allégés : [devise, dernier, date, d1, w1, m1, ytd, y1, y5, PER, PER prévu, capitalisation, devise cap., domaine, plus haut 52s, plus bas 52s]
    v = {}
    for tk, m in market.get("t", {}).items():
        p = m.get("p") or {}
        v[tk] = [m.get("cur"), m.get("l"), m.get("d")] + [p.get(k) for k in PERF] + [
            m.get("pe"), m.get("fpe"), m.get("mc"), m.get("mcur"), m.get("web"), m.get("hi"), m.get("lo")]

    idx = load(DATA / "marches.json", {"families": []})
    cats = {}
    for f in sorted((DATA / "marches").glob("*.json")):
        c = load(f)
        keep = ("tk", "name", "sym", "pays", "sub", "desc", "domain", "isin", "ter", "etf")
        cats[c["id"]] = {
            "id": c["id"], "name": c["name"], "updated": c.get("updated"),
            "insight": c.get("insight"),
            "companies": [{k: i[k] for k in keep if k in i} for i in c.get("companies", [])],
            "etfs": [{k: i[k] for k in keep if k in i} for i in c.get("etfs", [])],
            "basket": c.get("basket", []),
        }

    analyses = (load(DATA / "analyses.json", {"t": {}}) or {}).get("t", {})
    fiches = {}
    for f in sorted((DOCS / "fiches").glob("*.json")):
        F = load(f)
        if F.get("tk"):
            fiches[F["tk"]] = {"f": f.stem, "full": bool(F.get("notes") and F.get("piliers"))}
    charts = sorted(p.stem for p in (DOCS / "charts").glob("*.json"))

    news = load(DATA / "news.json", {"items": []})
    items = sorted(news.get("items", []), key=lambda x: x.get("date", ""), reverse=True)[:80]
    suivi = load(DATA / "suivi.json", {})
    queue = load(DATA / "queue.json", {"items": []})
    qi = queue.get("items", [])

    core = {
        "updated": market.get("updated"),
        "v": v,
        "families": idx.get("families", []),
        "cats": cats,
        "an": analyses,
        "fiches": fiches,
        "charts": charts,
        "news": [{k: n.get(k) for k in ("ticker", "date", "kind", "title", "source", "url", "tone")} for n in items],
        "suivi": {"seuil": suivi.get("seuil"), "seuils": suivi.get("seuils", {}), "tickers": suivi.get("tickers", []),
                  "valo": suivi.get("valo", {})},
        "queue": {"total": len(qi), "fait": sum(1 for i in qi if i.get("status") == "fait"),
                  "en_cours": [i.get("symbol") for i in qi if i.get("status") == "en_cours"]},
    }

    cat_of = {}
    for c in cats.values():
        for i in c["companies"] + c["etfs"]:
            cat_of.setdefault(i["tk"], c["id"])
    seen, search = set(), []
    for c in cats.values():
        for i in c["companies"] + c["etfs"]:
            if i["tk"] in seen:
                continue
            seen.add(i["tk"])
            search.append([i["tk"], i.get("name"), i.get("sym"), i.get("pays", ""), i.get("sub", ""), c["id"], 1 if i.get("etf") else 0])
    for i in (load(DATA / "catalogue.json", {"items": []}) or {}).get("items", []):
        if i["tk"] in seen:
            continue
        seen.add(i["tk"])
        search.append([i["tk"], i.get("name"), i.get("sym"), i.get("pays", ""), i.get("sub", ""), i.get("cat", ""), 0])

    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    (OUT / "core.json").write_text(dump(core), encoding="utf-8")
    (OUT / "search.json").write_text(dump({"items": search}), encoding="utf-8")
    print(f"App : core {len(dump(core)) // 1024} Ko, recherche {len(search)} valeurs")


if __name__ == "__main__":
    main()

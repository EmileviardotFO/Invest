"""Embarque les données dans le site.

Lit : data/analyses.json (complété par historique.py), data/universe.json, data/prices.json, data/fx.json, data/news.json, data/plan.json, data/instruments.json, data/companies/*.json
Écrit : docs/index.html (contenu de <script id="seed">), sans toucher au reste de la page.
Lancer : python3 scripts/build_site.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PAGE = ROOT / "docs" / "index.html"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def main():
    import historique  # complète data/analyses.json (type, cours, piliers, ce qui a changé) et archive les fiches
    historique.main()
    import suivi  # planning des passes, avancement, contrôles (data/suivi/), recopié dans le coffre Cerveau
    suivi.main()
    seed = {
        "universe": load("universe.json"),
        "prices": load("prices.json"),
        "fx": load("fx.json"),
        "news": load("news.json"),
        "plan": load("plan.json"),
        "instruments": load("instruments.json"),
        "opportunites": [
            json.loads(p.read_text(encoding="utf-8"))
            for p in sorted((DATA / "opportunites").glob("*.json"), reverse=True)
        ],
        "secteurs": {
            p.stem: json.loads(p.read_text(encoding="utf-8"))
            for p in sorted((DATA / "secteurs").glob("*.json"))
        },
        "onchain": load("onchain.json") if (DATA / "onchain.json").exists() else {"entities": {}},
        "marches": {"index": load("marches.json"), "cats": {
            p.stem: json.loads(p.read_text(encoding="utf-8"))
            for p in sorted((DATA / "marches").glob("*.json"))
        }},
        "market": load("market.json") if (DATA / "market.json").exists() else {"t": {}},
        "analyses": load("analyses.json")["t"],
        "signaux": load("signaux.json") if (DATA / "signaux.json").exists() else {"items": []},
        "catalogue": load("catalogue.json")["items"] if (DATA / "catalogue.json").exists() else [],
        "themes": {
            p.stem: json.loads(p.read_text(encoding="utf-8"))
            for p in sorted((DATA / "themes").glob("*.json"))
        },
        "veille": {
            p.stem: json.loads(p.read_text(encoding="utf-8"))
            for p in sorted((DATA / "veille").glob("*.json"))
        },
        "detenteurs": {
            p.stem: json.loads(p.read_text(encoding="utf-8"))
            for p in sorted((DATA / "detenteurs").glob("*.json"))
        },
        "indices": {
            p.stem: json.loads(p.read_text(encoding="utf-8"))
            for p in sorted((DATA / "indices").glob("*.json"))
        },
        "logos": sorted(tk for tk, r in (load("logos.json") if (DATA / "logos.json").exists() else {}).items()
                        if r.get("status") == "ok"),
        "companies": {
            p.stem: json.loads(p.read_text(encoding="utf-8"))
            for p in sorted((DATA / "companies").glob("*.json"))
        },
    }
    blob = json.dumps(seed, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = PAGE.read_text(encoding="utf-8")
    pat = re.compile(r'(<script id="seed" type="application/json">)(.*?)(</script>)', re.S)
    if not pat.search(html):
        raise SystemExit("Bloc seed introuvable dans docs/index.html")
    html = pat.sub(lambda m: m.group(1) + blob + m.group(3), html, count=1)
    PAGE.write_text(html, encoding="utf-8")
    print(f"Site mis à jour : {len(blob) // 1024} Ko de données embarquées")
    import build_app  # données de l'application mobile (docs/app/data)
    build_app.main()


if __name__ == "__main__":
    main()

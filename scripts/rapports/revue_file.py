"""Revue hebdomadaire : complète la file d'attente (data/queue.json) avec les leaders manquants et le radar, même quand
la file a plus de MIN_TODO éléments « todo ». Réutilise scripts/build_queue.py sans le modifier :
- seuil de complément levé (MIN_TODO), nombre d'ajouts fixé ici ;
- secteurs les moins couverts en tête de l'entrelacement (ordre passé en argument, du moins au plus couvert) ;
- symboles à écarter (analyse complète déjà faite hors dépôt) passés avec --exclure ;
- lignes radar retenues seulement à partir de --score-min (sinon l'entrelacement des secteurs peu couverts fait
  entrer des notes très basses, ex. 5/100 le 2026-12-27).
Usage : python3 scripts/rapports/revue_file.py --complete 80 --rapide 174 --ordre mines,defense,... --exclure ACN --score-min 40
build_queue n'efface jamais une ligne ; emile et promotion ne sont pas touchés (pas de --rebuild)."""
import argparse, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build_queue as b

ap = argparse.ArgumentParser()
ap.add_argument("--complete", type=int, required=True)
ap.add_argument("--rapide", type=int, required=True)
ap.add_argument("--ordre", default="")
ap.add_argument("--exclure", default="")
ap.add_argument("--score-min", type=float, default=0)
a = ap.parse_args()
b.MIN_TODO = 10 ** 9
b.TARGET_COMPLETE = a.complete
b.TARGET_RAPIDE = a.rapide
if a.ordre:
    o = [s for s in a.ordre.split(",") if s]
    b.SECTOR_ORDER = o + [s for s in b.SECTOR_ORDER if s not in o]
b.EXCLUS = set(b.EXCLUS) | {s for s in a.exclure.split(",") if s}
_load = b.load


def load(p, default=None):
    d = _load(p, default)
    if Path(p).name == "radar.json" and d and a.score_min:
        d = dict(d, rows=[r for r in d.get("rows", []) if (r.get("score") or 0) >= a.score_min])
    return d


b.load = load
sys.argv = [sys.argv[0]]
b.main()

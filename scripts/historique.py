#!/usr/bin/env python3
"""Historique des analyses : rien ne se perd quand une fiche est refaite.

Lit   : docs/fiches/<valeur>.json, data/analyses.json
Écrit : data/analyses.json (complète l'entrée datée de la fiche, n'en supprime et n'en réécrit jamais),
        docs/fiches/archives/<valeur>_<date>.json (copie de chaque version d'une fiche, gardée pour toujours)

Pour chaque fiche, l'entrée de data/analyses.json à la même date reçoit ce qui lui manque :
  type  complète | rapide | mise à jour
  cours cours à la date de l'analyse
  pil   notes des piliers {"02": 3, …} (photo des notes, pour comparer d'une analyse à l'autre)
  chg   ce qui a changé depuis l'analyse précédente (champ depuis_la_derniere_fiche de la fiche)
Un champ déjà rempli n'est jamais modifié. Appelé par build_site.py ; se lance aussi seul :
  python3 scripts/historique.py
"""
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AN = ROOT / "data" / "analyses.json"
FICHES = ROOT / "docs" / "fiches"
ARCH = FICHES / "archives"
CHG_MAX = 700  # caractères ; le texte complet reste dans la fiche archivée


def court(t):
    t = " ".join(str(t).split())
    if len(t) <= CHG_MAX:
        return t
    cut = t[:CHG_MAX]
    k = max(cut.rfind(". "), cut.rfind(" ; "))
    return (cut[:k + 1] if k > CHG_MAX // 2 else cut.rstrip()) + " …"


def main():
    A = json.loads(AN.read_text(encoding="utf-8"))
    T = A["t"]
    ARCH.mkdir(exist_ok=True)
    changed = archived = 0
    for f in sorted(FICHES.glob("*.json")):
        try:
            F = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        d = F.get("date")
        if not d or not F.get("notes"):
            continue  # fiche réduite (séries longues seulement)
        dst = ARCH / f"{f.stem}_{d}.json"
        if not dst.exists() or dst.read_bytes() != f.read_bytes():
            # même date, contenu corrigé (contrôle du matin) : l'archive suit la version en vigueur
            shutil.copyfile(f, dst)
            archived += 1
        same = [e for e in T.get(F["tk"], []) if e.get("d") == d]
        if not same:
            continue
        e = same[-1]
        add = {}
        if F.get("type"):
            add["type"] = F["type"]
        if F.get("cours") is not None:
            add["cours"] = F["cours"]
        pil = {p["id"]: p.get("note") for p in F.get("piliers", [])}
        if pil:
            add["pil"] = pil
        dep = F.get("depuis_la_derniere_fiche") or F.get("depuis")
        if dep and len(T[F["tk"]]) > 1 and not str(dep).lower().startswith("première"):
            add["chg"] = court(dep)
        for k, v in add.items():
            if k not in e:
                e[k] = v
                changed += 1
    if changed:
        AN.write_text(json.dumps(A, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Historique : {changed} champ(s) complété(s), {archived} fiche(s) archivée(s)")


if __name__ == "__main__":
    main()

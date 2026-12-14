"""Radar à pépites : une note de priorité par société, pour choisir qui mérite une analyse profonde (étage 2).

Lit : data/fundamentals/us.json, us_series.json et, s'ils existent, eu.json, eu_series.json (Europe, rapports ESEF)
Écrit : data/radar.json — une ligne par société : note, qualité, décote, signaux, drapeau « piège possible », raison.

Ce n'est pas une recommandation : la note dit seulement où regarder en premier.

  note = 100 × QUALITÉ × DÉCOTE + SIGNAUX
  QUALITÉ (0 à 1) = moyenne des rangs à l'intérieur du maillon (rang centile, 1 = meilleur) de : ROIC, marge
      opérationnelle, stabilité de la marge (écart-type faible), croissance du chiffre d'affaires sur 3 ans, dette
      nette / EBITDA (faible). Financières : rentabilité des fonds propres, croissance, stabilité de la marge nette.
  DÉCOTE (0 à 1) = moyenne de : rang de bon marché dans le maillon (PER, VE/EBIT, rendement du cash-flow libre ;
      financières : PER et cours / fonds propres) et écart au propre historique (PER actuel / PER médian sur 10 ans,
      noté 1 à −50 % et plus, 0 à +50 % et plus, linéaire entre les deux).
  SIGNAUX : + SIG_DD si baisse de plus de DD_SEUIL % depuis le plus haut de 52 semaines ; + SIG_ACC si la
      croissance accélère (croissance sur 1 an > croissance sur 3 ans + ACC_PTS points) ; + SIG_MARGE si la marge
      opérationnelle s'élargit (douze mois > moyenne des 3 derniers exercices + MARGE_PTS points).
  PIÈGE POSSIBLE quand le PER est sous la médiane du maillon ET (marge douze mois > moyenne 10 ans + PIEGE_SD écarts-
      types et > PIEGE_RATIO × cette moyenne : haut de cycle ; ou résultat douze mois < PIEGE_CHUTE × résultat du
      dernier exercice, ou chiffre d'affaires en baisse de plus de 10 % sur un an : bénéfices en chute).
  Maillons de moins de MIN_PAIRS sociétés : rangs calculés dans le secteur.
  ZONES : une société américaine est classée contre les sociétés américaines de son maillon, une société européenne
      contre les européennes (niveaux de valorisation différents d'une zone à l'autre) ; champ zone = us | eu.
  PETITES CAPITALISATIONS (champ petite de us.json, sous 2 Md$) : classées contre les sociétés de référence de leur
      maillon (les petites ne servent jamais de comparaison), et écartées du choix (champ exclu) sauf si : bénéfice net
      positif au moins 2 des 3 derniers exercices, cash-flow libre positif au moins 2 des 3 derniers exercices,
      dilution annuelle ≤ SMALL_DIL % (la liquidité minimale est filtrée dans fundamentals_us.py).
"""
import json
import statistics
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

# ---------------------------------------------------------------- paramètres (un seul endroit)
MIN_PAIRS = 5
DD_SEUIL, SIG_DD = 25.0, 5.0
ACC_PTS, SIG_ACC = 5.0, 5.0
MARGE_PTS, SIG_MARGE = 2.0, 5.0
PIEGE_SD, PIEGE_RATIO, PIEGE_CHUTE = 1.5, 1.3, 0.75
QUAL = [("roic", +1), ("mop", +1), ("mop_sd", -1), ("g3", +1), ("nd_ebitda", -1)]
QUAL_FIN = [("roe", +1), ("g3", +1), ("mop_sd", -1)]
CHEAP = [("pe", -1), ("ev_ebit", -1), ("fcf_y", +1)]
CHEAP_FIN = [("pe", -1), ("pb", -1)]
SMALL_DIL = 3.0          # petite capitalisation : dilution annuelle maximale, en %


def pct_rank(vals, x, sign):
    """Rang centile de x parmi vals (0 = pire, 1 = meilleur) selon le sens `sign`."""
    v = [y for y in vals if y is not None]
    if x is None or len(v) < 2:
        return None
    below = sum(1 for y in v if (y < x if sign > 0 else y > x))
    eq = sum(1 for y in v if y == x) - 1
    return (below + eq / 2) / (len(v) - 1)


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def main():
    rows, ser = [], {}
    for zone in ("us", "eu"):
        f = DATA / "fundamentals" / f"{zone}.json"
        if not f.exists():
            continue
        z = json.loads(f.read_text(encoding="utf-8"))
        try:
            ser.update(json.loads((DATA / "fundamentals" / f"{zone}_series.json").read_text(encoding="utf-8"))["t"])
        except (OSError, ValueError, KeyError):
            pass
        for r in z["rows"]:
            if r.get("maillon"):
                rows.append(dict(r, zone=zone))
    groups = {}
    by_sector = {}
    for r in rows:
        if r.get("petite"):
            continue  # les petites capitalisations ne servent pas de comparaison
        groups.setdefault((r["zone"], r["maillon"]), []).append(r)
        by_sector.setdefault((r["zone"], r["secteur"]), []).append(r)
    out = []
    for r in rows:
        g = groups.get((r["zone"], r["maillon"]), [])
        peers = g if len(g) >= MIN_PAIRS else by_sector.get((r["zone"], r["secteur"]), [])
        peers = [p for p in peers if p["fin"] == r["fin"]]
        if r.get("petite"):
            peers = peers + [r]  # la société elle-même rejoint ses comparables pour le calcul de son rang
        q_def, c_def = (QUAL_FIN, CHEAP_FIN) if r["fin"] else (QUAL, CHEAP)
        nd = r.get("nd_ebitda")
        qs = []
        for k, sg in q_def:
            x = r.get(k)
            vals = [p.get(k) for p in peers]
            if k == "nd_ebitda":  # trésorerie nette = meilleur cas, tous au même niveau
                x = max(x, 0) if x is not None else None
                vals = [max(v, 0) if v is not None else None for v in vals]
            if k == "mop_sd" and r["fin"]:
                x = None
            qs.append(pct_rank(vals, x, sg))
        qual = mean(qs)
        cs = [pct_rank([p.get(k) for p in peers], r.get(k), sg) for k, sg in c_def]
        rel = mean(cs)
        own = None
        if r.get("pe") and r.get("pe_med10"):
            ratio = r["pe"] / r["pe_med10"] - 1
            own = min(max(0.5 - ratio, 0), 1)  # −50 % -> 1 ; +50 % -> 0
        dec = mean([rel, own])
        if qual is None or dec is None:
            continue
        sig, why = 0.0, []
        if r.get("dd") is not None and r["dd"] <= -DD_SEUIL:
            sig += SIG_DD
            why.append(f"{-r['dd']:.0f} % sous son plus haut de 52 semaines")
        if r.get("g1") is not None and r.get("g3") is not None and r["g1"] > r["g3"] + ACC_PTS:
            sig += SIG_ACC
            why.append(f"croissance qui accélère ({r['g1']:.0f} % sur un an contre {r['g3']:.0f} % par an sur trois)")
        s = ser.get(r["tk"], {})
        mops = [e / c * 100 for e, c in zip(s.get("ebit", []), s.get("ca", [])) if e is not None and c]
        if r.get("mop") is not None and len(mops) >= 3 and r["mop"] > statistics.mean(mops[-3:]) + MARGE_PTS:
            sig += SIG_MARGE
            why.append(f"marge qui s'élargit ({r['mop']:.0f} % contre {statistics.mean(mops[-3:]):.0f} % en moyenne sur 3 ans)")
        piege = []
        med_pe = statistics.median([p["pe"] for p in peers if p.get("pe")]) if any(p.get("pe") for p in peers) else None
        if r.get("pe") and med_pe and r["pe"] < med_pe:
            if (r.get("mop") is not None and r.get("mop_moy") and r.get("mop_sd") is not None
                    and r["mop"] > r["mop_moy"] + PIEGE_SD * r["mop_sd"] and r["mop"] > PIEGE_RATIO * r["mop_moy"]):
                piege.append(f"haut de cycle possible : marge de {r['mop']:.0f} % contre {r['mop_moy']:.0f} % en moyenne sur 10 ans")
            rns = s.get("rn") or []
            if rns and rns[-1] and rns[-1] > 0 and r.get("rn") is not None and r["rn"] < PIEGE_CHUTE * rns[-1]:
                piege.append("bénéfice des douze derniers mois en chute par rapport au dernier exercice")
            if r.get("g1") is not None and r["g1"] < -10:
                piege.append(f"chiffre d'affaires en baisse de {-r['g1']:.0f} % sur un an")
        note = 100 * qual * dec + sig
        exclu = []
        if r.get("petite"):
            rn3 = [x for x in (s.get("rn") or [])[-3:] if x is not None]
            fcf3 = [x for x in (s.get("fcf") or [])[-3:] if x is not None]
            if sum(1 for x in rn3 if x > 0) < 2:
                exclu.append("bénéfice net positif moins de 2 des 3 derniers exercices")
            if sum(1 for x in fcf3 if x > 0) < 2:
                exclu.append("cash-flow libre positif moins de 2 des 3 derniers exercices")
            if r.get("dil") is not None and r["dil"] > SMALL_DIL:
                exclu.append(f"dilution de {r['dil']:.1f} % par an")
        head = [f"qualité {qual * 100:.0f}/100 dans son maillon", f"décote {dec * 100:.0f}/100"]
        if r.get("pe") and r.get("pe_med10"):
            head.append(f"PER {r['pe']:.0f} contre {r['pe_med10']:.0f} en médiane sur 10 ans")
        out.append({"tk": r["tk"], "name": r["name"], "exch": r.get("exch"), "secteur": r["secteur"], "maillon": r["maillon"],
                    "zone": r["zone"], "pays": r.get("pays") if r["zone"] == "eu" else None,
                    "mc": r.get("mc_usd") if r["zone"] == "eu" else r.get("mc"), "score": round(note, 1), "qualite": round(qual * 100), "decote": round(dec * 100),
                    "signaux": round(sig), "piege": piege or None, "petite": True if r.get("petite") else None,
                    "exclu": exclu or None, "why": " ; ".join((["petite capitalisation"] if r.get("petite") else []) + head + why)})
    out.sort(key=lambda x: -x["score"])
    for i, x in enumerate(out, 1):
        x["rang"] = i
    head = {"updated": date.today().isoformat(),
            "note": ("Radar : note = 100 × qualité × décote + signaux ; paramètres et définitions en tête de scripts/radar.py. "
                     "Rangs à l'intérieur du maillon et de la zone (us, eu), contre les sociétés de référence (≥ 2 Md$) ; mc en M$. petite = petite capitalisation ; exclu = raisons qui l'écartent du choix. piege = raisons de se méfier d'un PER bas. Analyses, pas des "
                     "recommandations."),
            "params": {"MIN_PAIRS": MIN_PAIRS, "DD_SEUIL": DD_SEUIL, "SIG_DD": SIG_DD, "ACC_PTS": ACC_PTS, "SIG_ACC": SIG_ACC,
                       "MARGE_PTS": MARGE_PTS, "SIG_MARGE": SIG_MARGE, "PIEGE_SD": PIEGE_SD, "PIEGE_RATIO": PIEGE_RATIO,
                       "PIEGE_CHUTE": PIEGE_CHUTE, "SMALL_DIL": SMALL_DIL, "QUAL": QUAL, "QUAL_FIN": QUAL_FIN, "CHEAP": CHEAP, "CHEAP_FIN": CHEAP_FIN}}
    body = ",\n".join(json.dumps({k: v for k, v in x.items() if v is not None}, ensure_ascii=False, separators=(",", ":"))
                      for x in out)
    (DATA / "radar.json").write_text("{" + json.dumps(head, ensure_ascii=False)[1:-1] + ',"rows":[\n' + body + "\n]}\n",
                                     encoding="utf-8")
    print(f"Radar : {len(out)} sociétés notées ({sum(1 for x in out if x['zone'] == 'eu')} européennes), {sum(1 for x in out if x.get('piege'))} pièges possibles")


if __name__ == "__main__":
    main()

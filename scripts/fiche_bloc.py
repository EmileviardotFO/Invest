#!/usr/bin/env python3
"""Rend le bloc « === FICHE INVEST OUTLOOK === » à partir d'une fiche docs/fiches/<tk>.json."""
import json, sys
def nf(x):
    if x is None: return "nn"
    return (f"{x:g}").replace('.', ',')
def bloc(tk):
    F = json.load(open(f'docs/fiches/{tk}.json'))
    N = F['notes']
    L = []
    a = L.append
    a("=== FICHE INVEST OUTLOOK ===")
    a(f"valeur: {F['tk']} | {F['name']} | {F['place']} | {F['cur']}")
    a(f"date: {F['date']}")
    a(f"type: {F['type']}")
    a(f"verdict: {F['verdict']}")
    v = "non notée" if N.get('v') is None else f"{N['v']}/100"
    a(f"notes: qualite {N['q']}/100 | potentiel {N['p']}/100 | valorisation {v} | confiance {N['conf']}")
    a("piliers: " + " | ".join(f"{p['id']} {nf(p['note'])}" for p in F['piliers']))
    a(f"eliminatoires: {F['eliminatoires']}")
    a(f"structurel_ou_passager: {F['structurel']}")
    a(f"these: {F['these']}")
    a(f"histoire: {F['histoire']}")
    a("faits_recents:")
    for x in F['faits']: a(f"- {x['d']} : {x['t']}")
    a("calculs:")
    for c in F['calculs']: a(f"- {c[0]} : {c[1]} — {c[2]}")
    a("scenarios_12_mois: " + " / ".join(f"{s['n']} {s['p']} % : {s['t']}" for s in F['scen12']))
    a("scenarios_5_ans: " + " / ".join(f"{s['n']} {s['p']} % : {s['t']}" for s in F['scen5']))
    a("risques: " + " ".join(f"{i+1}. {r}" for i, r in enumerate(F['risques'])))
    a(f"ce_qui_ferait_changer_d_avis: {F['changer']}")
    a("prochaines_dates:")
    for x in F['dates']: a(f"- {x['d']} : {x['t']}")
    a(f"niveaux_reperes: {F['niveaux']}")
    a(f"dividende: {F['dividende']}")
    a("sensibilites: " + " | ".join(f"{k} {v2:+d}" for k, v2 in F['sensibilites'].items()))
    a("liens: " + " ; ".join(f"{t} ({r})" for t, r in F['liens']))
    a("averifier: " + " ; ".join(F['averifier']))
    a("sources: " + " ; ".join(F['sources']))
    a("depuis_la_derniere_fiche: " + (F.get('depuis_la_derniere_fiche') or F.get('depuis') or 'première fiche'))
    a("=== FIN ===")
    return "\n".join(L)
if __name__ == '__main__':
    for tk in sys.argv[1:]:
        print(bloc(tk)); print()

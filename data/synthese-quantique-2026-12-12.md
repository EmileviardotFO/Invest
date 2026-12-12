# Informatique quantique — synthèse du 12 décembre 2026 (passe rapide puis analyses complètes des pure-players)

Dix valeurs : les dix premières lignes de l'ETF WisdomTree Quantum Computing UCITS (WQTM, IE000W8WMSL2) au 10 décembre
2026, qui pèsent ensemble 41,6 % du fonds. Passe rapide : piliers 02, 04, 05, 09, 14, 15 seulement ; notes
renormalisées, non comparables à une analyse complète. Couche sectorielle : `methode/secteurs/informatique-quantique.md`
du projet claude.ai « Investissement », écrite le même jour. Première passe sur ce secteur.

**Multiples calculés par nous** à partir des communiqués du 3e trimestre 2026, des comptes SEC et des cours de clôture
du 11 décembre 2026 (10 décembre pour Fujitsu). Le détail de chaque calcul est dans `docs/fiches/<valeur>.json`.

Règle de la couche : **on ne compare pas les pure-players aux grands groupes.** Le tableau est donc en deux parties.

## 1. Les pure-players — analyses complètes (15 piliers), même jour

| Valeur | Poids WQTM | Cours | Qualité | Potentiel | Valorisation | VE / ventes | Années de trésorerie | Rendement attendu 5 ans | Asymétrie | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| **QNT** Quantinuum | 5,07 % | 51,52 $ | **60** | 52 | 19 | 359 × prévision 2026 | ≈ 6,7 | +1,7 %/an | 3,5 | à surveiller |
| **IONQ** IonQ | 5,86 % | 28,83 $ | 49 | **55** | 36 | 17,4 × prévision 2026 | ≈ 7,8 | −1,0 %/an | 4,4 | à surveiller |
| **INFQ** Infleqtion | 4,03 % | 8,42 $ | 46 | 51 | **40** | 30,8 × prévision 2026 | ≈ 6,2 | **+3,3 %/an** | **4,9** | à creuser |
| **QBTS** D-Wave | 5,65 % | 9,01 $ | 39 | 40 | 19 | 223 × 12 mois | ≈ 3,5 | −6,4 %/an | 4,0 | éviter pour l'instant |
| **RGTI** Rigetti | 4,78 % | 10,63 $ | 33 | 31 | 19 | 242 × 12 mois | ≈ 6 | −12,7 %/an | 3,6 | éviter |
| **QUBT** QCi | 2,85 % | 5,55 $ | 29 | 34 | 54 | non significatif | > 15 | −3,5 %/an | 3,1 | éviter (gouvernance) |

Rendement attendu et asymétrie : calculés par script à partir de nos trois scénarios à cinq ans (prix cibles écrits
dans chaque fiche, champ `scen5`), sans dividende. Ce sont des hypothèses, pas des prévisions.

**Le constat central : un profil de loterie.** Les six ont une asymétrie forte (le gain du scénario favorable vaut 3 à
5 fois la perte du scénario défavorable), mais le scénario défavorable est jugé le plus probable ou presque pour quatre
d'entre elles. Résultat : une espérance de rendement à cinq ans proche de zéro ou négative. Ce sont des options, pas
des placements de fond. Seule Infleqtion ressort légèrement positive, parce qu'elle est la moins chère.

Ce qui fait la différence entre elles :
- **Quantinuum** : meilleure technologie et meilleur bilan, mais un client a fait 60 % des ventes 2025 (S-1) et le prix
  suppose déjà la réussite.
- **IonQ** : seule échelle commerciale, mais la croissance est surtout achetée (Oxford Ionics plus de 1 Md$, SkyWater
  1,8 Md$) et payée en actions.
- **Infleqtion** : environ 75 % des ventes viennent des capteurs et du temps, un débouché réel ; mais retraitement de
  deux contrats publics au 2e trimestre et marge brute négative au 3e.
- **D-Wave** : tout dépend du rachat de Davidson (plus de 100 M$ de ventes, rentable), dont le prix n'est pas publié et
  dont le mode de paiement est contradictoire selon les analystes (numéraire pour Wedbush, surtout actions pour Jefferies).
- **Rigetti** : ventes en recul, 4e trimestre suspendu à un système de 8,4 M$ en Inde, retard technique sur IBM et Google.
- **QCi** : critère éliminatoire de gouvernance (rapports de vendeurs à découvert fin 2024 et début 2025, actions
  collectives en 2025, non jugées).

## 2. Les grands groupes (le quantique y est une option)

| Valeur | Poids WQTM | Cours | Qualité | Potentiel | Valorisation | PER | VE / résultat d'exploitation | Rend. cash-flow libre | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| **GOOGL** Alphabet | 2,95 % | 268,17 $ | 89 | 70 | 70 | 14,0 (flatté) | 20,1 | 0,6 % | à surveiller |
| **AMZN** Amazon | 3,03 % | 252,87 $ | 85 | 70 | 60 | 20,3 (flatté) | 26,8 | −1,7 % | à surveiller |
| **IBM** IBM | 3,69 % | 275,86 $ | 78 | 60 | 60 | 23,3 | n.d. | 5,6 % | à surveiller |
| **6702.T** Fujitsu | 3,65 % | 4 046 ¥ | 69 | 60 | 60 | 22,6 (prévision) | n.d. | n.d. | à surveiller |

## 3. Lecture

**Faits**
- Un seul pure-player fait un vrai chiffre d'affaires : IonQ, 173,8 M$ au 3e trimestre, 505-515 M$ prévus en 2026. Mais
  83,5 M$ du trimestre viennent de la fonderie SkyWater rachetée. Les cinq autres réunis
  devraient faire environ 140 M$ de ventes en 2026 (prévisions des sociétés, estimation pour D-Wave et QCi).
- Tous ont de quoi tenir : de 3,5 années de trésorerie (D-Wave) à plus de 7 (IonQ). Aucun critère éliminatoire de
  refinancement.
- Ils se diluent : nombre d'actions en hausse sur un an de 12 % chez IonQ, 39 % chez D-Wave et 45 % chez Rigetti selon
  nos comptes SEC (IonQ plus que doublé depuis fin 2024).
- Le résultat net publié ne veut rien dire chez IonQ, Rigetti et Quantinuum : il est déformé par la réévaluation des bons
  de souscription (896 M$ de gain chez IonQ au 3e trimestre).
- Les mouvements de décembre sont des réactions à des annonces (NSA les 2-3 décembre, Nvidia, journée quantique
  d'IBM le 10 décembre) et au marché (hausse des taux de la Fed, inflation à 3,7 %), pas à des résultats.

**Hypothèses**
- Aucune technologie (ions, supraconducteurs, atomes neutres, recuit, photonique) n'a gagné ; les feuilles de route
  convergent vers 2028-2029 pour les premières machines tolérantes aux fautes.
- Les grands groupes (IBM, Google) financent leur feuille de route sur leurs profits ; les pure-players sur leurs
  actionnaires.

**À vérifier**
- Cours de clôture du 11 décembre de Quantinuum et d'Infleqtion (sources de presse, pas le pipeline).
- Trésorerie nette et cash-flow libre de Fujitsu ; dette nette / EBITDA d'IBM hors crédit-bail.
- Conditions du rachat de Davidson par D-Wave ; acceptation de la machine C-DAC chez Rigetti.

## 4. Ce que le secteur apprend

- **WQTM, c'est deux ETF en un** : au moins 28 % de pure-players très volatils (les six du tableau 1) et des grands groupes
  qui stabilisent. La performance du fonds dépendra surtout des premiers.
- **La seule pure-player à un prix comparable à une valeur de croissance est Infleqtion** (31 fois ses ventes prévues),
  parce qu'elle vend déjà des capteurs. IonQ suit (17 fois, mais en partie avec une fonderie).
- **Le meilleur bilan et la meilleure technologie (Quantinuum) coûtent le plus cher** : 359 fois les ventes.
- **Pour s'exposer au thème sans risque de survie**, IBM et Alphabet portent l'option quantique dans des comptes qui
  n'en dépendent pas.
- Sensibilités communes : budgets publics américains (+2), taux et appétit pour le risque (−2), dilution (−2).

## 5. Ce qui a changé dans la journée

La passe rapide du matin (6 piliers) a été complétée l'après-midi pour les six pure-players : piliers 03, 06, 07,
08, 10, 11, 12, 13 ajoutés, notes recalculées sur 15 piliers (non comparables aux notes rapides, qui étaient
renormalisées). Verdicts inchangés sauf QCi, passée de « piège possible » à « éviter » (critère de gouvernance), et
Rigetti, D-Wave confirmées en « éviter ». Panier de la page Quantique revu : Quantinuum, Infleqtion, IonQ, IBM, Alphabet.

## 6. Suite proposée

Grands groupes (IBM, Alphabet, Amazon, Fujitsu) en analyse complète plus tard ; prix et paiement de Davidson (D-Wave) ; suivi des résultats du 4e trimestre (février-mars 2027), qui testent trois
prévisions exigeantes (IonQ, Rigetti, Infleqtion).

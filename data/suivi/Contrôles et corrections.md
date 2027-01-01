---
type: suivi
thème: "[[Invest Outlook]]"
agent: invest-outlook
maj: 2027-01-01
source: "Invest Outlook — scripts/suivi.py (https://github.com/EmileviardotFO/Invest/blob/main/data/suivi)"
---
# Contrôles et corrections

> Note générée automatiquement après chaque passe (dépôt Invest, `scripts/suivi.py`) : ne pas modifier à la main. Données : `data/suivi/suivi.json`. Voir aussi [[Planning des analyses]] · [[Avancement des analyses]] · [[Contrôles et corrections]].

Généré le 2027-01-01 07:25 UTC.

Brief du double contrôle (relecture indépendante, à la source, des analyses de la semaine ; tous les dimanches à 07 h 23 depuis le 14/12/2026, quotidien avant).

## État des fiches analysées

- pas encore contrôlée : 220
- corrigé : 65
- ok : 48
- à revoir : 1

Dernier contrôle enregistré : **2027-01-01**. Fiches pas encore contrôlées : **220** (prises au prochain contrôle, les plus anciennes d'abord).

## Évolution du taux d'erreur

| Contrôle | Fiches | ok | corrigé | à revoir | à refaire | Taux d'erreur | Reste |
|---|---|---|---|---|---|---|---|
| 2026-12-10 | 25 | 6 | 18 | 1 | 0 | 72,0 % | 0 |
| 2026-12-11 | 14 | 2 | 12 | 0 | 0 | 85,7 % | 0 |
| 2026-12-25 | 27 | 13 | 14 | 0 | 0 | 51,9 % | 182 |
| 2026-12-29 | 53 | 29 | 24 | 0 | 0 | 45,3 % | 179 |
| 2027-01-01 | 0 | 0 | 0 | 0 | 0 | — % | 220 |

Taux d'erreur = (corrigé + à refaire) / fiches contrôlées. Au-delà de 20 % sur une semaine, la consigne du contrôle recommande de revenir à un contrôle plus fréquent.

## Contrôle du 2027-01-01

[Fichier complet](https://github.com/EmileviardotFO/Invest/blob/main/data/controles/2027-01-01.json) · 07:23 UTC (début) – en cours

**Périmètre** : Fiches écrites depuis le contrôle du 2026-12-29 : 41 fiches des nuits du 30 et du 31 décembre 2026 et du 1er janvier 2027 (6 analyses complètes : CVE, HLMA.L, EXO.AS, DIE.BR, BKE, NOKIA.HE ; 35 rapides ; les fiches de la nuit du 29 portent déjà un contrôle postérieur à leur écriture) + le retard (179 fiches du « reste » précédent). Contrôle en cours : ce fichier est mis à jour au fil du travail.

**Reste pour le contrôle suivant** : {'symbole': 'ETN', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'GEV', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'LR.PA', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'NEX.PA', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'PRY.MI', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'SIE.DE', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'SU.PA', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'VRT', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'AMKR', 'type': 'complète', 'date': '2026-12-07'}, {'symbole': 'AVGO', 'type': 'complète', 'date': '2026-12-07'}, {'symbole': 'TSM', 'type': 'complète', 'date': '2026-12-07'}, {'symbole': 'ISRG', 'type': 'complète', 'date': '2026-12-08'}, {'symbole': 'ASML.AS', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'CENX', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'FG', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'GOOGL', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'HO.PA', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'INFQ', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'IONQ', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'QBTS', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'QNT', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'QUBT', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'REGN', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'RGTI', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'SBET', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'SNDK', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'WFC', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'AMT', 'type': 'complète', 'date': '2026-12-13'}, {'symbole': 'BTC-EUR', 'type': 'complète', 'date': '2026-12-13'}, {'symbole': 'CEG', 'type': 'complète', 'date': '2026-12-13'}, {'symbole': 'ETH-EUR', 'type': 'complète', 'date': '2026-12-13'}, {'symbole': 'MSTR', 'type': 'complète', 'date': '2026-12-13'}, {'symbole': 'SOL-EUR', 'type': 'complète', 'date': '2026-12-13'}, {'symbole': 'CMI', 'type': 'complète', 'date': '2026-12-14'}, {'symbole': 'COR', 'type': 'complète', 'date': '2026-12-14'}, {'symbole': 'IT', 'type': 'complète', 'date': '2026-12-15'}, {'symbole': 'MFC', 'type': 'complète', 'date': '2026-12-15'}, {'symbole': 'ALNY', 'type': 'complète', 'date': '2026-12-16'}, {'symbole': 'INTU', 'type': 'complète', 'date': '2026-12-16'}, {'symbole': 'FCFS', 'type': 'complète', 'date': '2026-12-17'}, {'symbole': 'FTI', 'type': 'complète', 'date': '2026-12-17'}, {'symbole': 'ICG.L', 'type': 'complète', 'date': '2026-12-18'}, {'symbole': 'KALMAR.HE', 'type': 'complète', 'date': '2026-12-18'}, {'symbole': 'III.L', 'type': 'complète', 'date': '2026-12-19'}, {'symbole': 'VAIAS.HE', 'type': 'complète', 'date': '2026-12-19'}, {'symbole': 'CTPNV.AS', 'type': 'complète', 'date': '2026-12-20'}, {'symbole': 'RMV.L', 'type': 'complète', 'date': '2026-12-20'}, {'symbole': 'IHP.L', 'type': 'complète', 'date': '2026-12-21'}, {'symbole': 'KKR', 'type': 'complète', 'date': '2026-12-21'}, {'symbole': 'BBOX.L', 'type': 'complète', 'date': '2026-12-22'}, {'symbole': 'HLN.L', 'type': 'complète', 'date': '2026-12-22'}, {'symbole': 'COL.MC', 'type': 'complète', 'date': '2026-12-23'}, {'symbole': 'HACK.ST', 'type': 'complète', 'date': '2026-12-23'}, {'symbole': 'IREN', 'type': 'mise à jour', 'date': '2026-12-12'}, {'symbole': 'ABT', 'type': 'rapide', 'date': '2026-12-08'}, {'symbole': 'BDX', 'type': 'rapide', 'date': '2026-12-08'}, {'symbole': 'BSX', 'type': 'rapide', 'date': '2026-12-08'}, {'symbole': 'EL.PA', 'type': 'rapide', 'date': '2026-12-08'}, {'symbole': 'MDT', 'type': 'rapide', 'date': '2026-12-08'}, {'symbole': 'SHL.DE', 'type': 'rapide', 'date': '2026-12-08'}, {'symbole': 'SYK', 'type': 'rapide', 'date': '2026-12-08'}, {'symbole': '6702.T', 'type': 'rapide', 'date': '2026-12-12'}, {'symbole': 'AMZN', 'type': 'rapide', 'date': '2026-12-12'}, {'symbole': 'AVA', 'type': 'rapide', 'date': '2026-12-12'}, {'symbole': 'GRMN', 'type': 'rapide', 'date': '2026-12-12'}, {'symbole': 'IBM', 'type': 'rapide', 'date': '2026-12-12'}, {'symbole': 'LMAT', 'type': 'rapide', 'date': '2026-12-12'}, {'symbole': 'VSNT', 'type': 'rapide', 'date': '2026-12-12'}, {'symbole': 'CPT', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'CRUS', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'HWM', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'NPB', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'OXY', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'RDDT', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'TGT', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'XZO', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'CTVA', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'CVNA', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'FTAI', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'GLP', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'HESM', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'NOC', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'PKE', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'RBLX', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'TECK', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'ALLFG.AS', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'BIIB', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'BITTI.HE', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'EMEIS.PA', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'ENT.L', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'MYCR.ST', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'MZTI', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'ODC', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'SPG', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'YUBICO.ST', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'ZEAL.CO', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'AAL.L', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'ALO.PA', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'AMBEA.ST', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'CNA.L', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'EPI-A.ST', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'GSK.L', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'MRL.MC', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'PSON.L', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'TYRES.HE', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'WTRG', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'BE', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'CVSG.L', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'ERO', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'HER.MI', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'JBSS', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'LITE', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'MGEE', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'PLX.PA', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'STOR-B.ST', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'SYENS.BR', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'ATEA.OL', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'BBVA.MC', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'CCC.L', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'ENG.MC', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'ENI.MI', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'IPS.PA', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'MING.OL', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'RATO-B.ST', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'SFER.MI', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'TEF.MC', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'UMI.BR', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'CRE.L', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'DEME.BR', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'DOCS.L', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'FORTUM.HE', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'MAU.PA', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'MRP', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'NK.PA', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'TIETO.HE', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'WALL-B.ST', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'WLY', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'WPP.L', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'CHTR', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'CRWD', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'DLN.L', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'DOM.ST', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'IIIN', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'IP.MI', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'LIGHT.AS', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'QQ.L', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'SAAB-B.ST', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'SHAW.L', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'ANTO.L', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'EL', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'EPRO-B.ST', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'FLOW.AS', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'HEIA.AS', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'HMSO.L', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'PUUILO.HE', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'SBNOR.OL', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'TDG', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'TRP', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'TWEKA.AS', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'WEIR.L', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'ELE.MC', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'EPR.OL', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'GLE.PA', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'RAT.L', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'SYSR.ST', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'TELIA.ST', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'TRE.MC', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'VIG.VI', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'AFRY.ST', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'BALL', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'CHEF', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'DNB.OL', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'GDWN.L', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'HUFV-A.ST', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'MF.PA', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'PLNW.PA', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'QLT.L', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'RLIA.MC', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'SVS.L', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'CVE', 'type': 'complète', 'date': '2026-12-30'}, {'symbole': 'HLMA.L', 'type': 'complète', 'date': '2026-12-30'}, {'symbole': 'EXO.AS', 'type': 'complète', 'date': '2026-12-31'}, {'symbole': 'DIE.BR', 'type': 'complète', 'date': '2026-12-31'}, {'symbole': 'BKE', 'type': 'complète', 'date': '2027-01-01'}, {'symbole': 'NOKIA.HE', 'type': 'complète', 'date': '2027-01-01'}, {'symbole': 'UNI.MC', 'type': 'rapide', 'date': '2026-12-30'}, {'symbole': 'ALMB.CO', 'type': 'rapide', 'date': '2026-12-30'}, {'symbole': 'BPT.L', 'type': 'rapide', 'date': '2026-12-30'}, {'symbole': 'ABN.AS', 'type': 'rapide', 'date': '2026-12-30'}, {'symbole': 'RBI.VI', 'type': 'rapide', 'date': '2026-12-30'}, {'symbole': 'SCR.PA', 'type': 'rapide', 'date': '2026-12-30'}, {'symbole': 'BURE.ST', 'type': 'rapide', 'date': '2026-12-30'}, {'symbole': 'BRG.OL', 'type': 'rapide', 'date': '2026-12-30'}, {'symbole': 'A2A.MI', 'type': 'rapide', 'date': '2026-12-30'}, {'symbole': 'HTWS.L', 'type': 'rapide', 'date': '2026-12-30'}, {'symbole': 'GMED', 'type': 'rapide', 'date': '2026-12-30'}, {'symbole': 'HG', 'type': 'rapide', 'date': '2026-12-30'}, {'symbole': 'ADEA', 'type': 'rapide', 'date': '2026-12-31'}, {'symbole': 'CARM.PA', 'type': 'rapide', 'date': '2026-12-31'}, {'symbole': 'DSCV.L', 'type': 'rapide', 'date': '2026-12-31'}, {'symbole': 'WBD.MI', 'type': 'rapide', 'date': '2026-12-31'}, {'symbole': 'FICO', 'type': 'rapide', 'date': '2026-12-31'}, {'symbole': 'SOBO', 'type': 'rapide', 'date': '2026-12-31'}, {'symbole': 'BELFA', 'type': 'rapide', 'date': '2026-12-31'}, {'symbole': 'DYVOX.ST', 'type': 'rapide', 'date': '2026-12-31'}, {'symbole': 'LRE.L', 'type': 'rapide', 'date': '2026-12-31'}, {'symbole': 'MONY.L', 'type': 'rapide', 'date': '2026-12-31'}, {'symbole': 'DRS', 'type': 'rapide', 'date': '2026-12-31'}, {'symbole': 'AKE.PA', 'type': 'rapide', 'date': '2027-01-01'}, {'symbole': 'CSV', 'type': 'rapide', 'date': '2027-01-01'}, {'symbole': 'SVT.L', 'type': 'rapide', 'date': '2027-01-01'}, {'symbole': 'AKSO.OL', 'type': 'rapide', 'date': '2027-01-01'}, {'symbole': 'DRI', 'type': 'rapide', 'date': '2027-01-01'}, {'symbole': 'FCT.MI', 'type': 'rapide', 'date': '2027-01-01'}, {'symbole': 'CRN.L', 'type': 'rapide', 'date': '2027-01-01'}, {'symbole': 'POST', 'type': 'rapide', 'date': '2027-01-01'}, {'symbole': 'BCPC', 'type': 'rapide', 'date': '2027-01-01'}, {'symbole': 'USNA', 'type': 'rapide', 'date': '2027-01-01'}, {'symbole': 'CLA-B.ST', 'type': 'rapide', 'date': '2027-01-01'}, {'symbole': 'BREE.L', 'type': 'rapide', 'date': '2027-01-01'}

## Contrôle du 2026-12-29

[Fichier complet](https://github.com/EmileviardotFO/Invest/blob/main/data/controles/2026-12-29.json) · 07:23 UTC (début) – 08:25 UTC environ

**Périmètre** : Fiches écrites ou modifiées depuis le contrôle du 2026-12-25 : 50 fiches des nuits du 26 au 29 décembre (8 analyses complètes, 42 rapides ; les fiches de la nuit du 25 étaient déjà contrôlées) + la mise à jour SECZ du 2026-12-27 + deux fiches du retard (ABBN.SW, ENR.DE, complètes du 2026-12-06). Balayage automatique des 51 fiches de la fenêtre par script (notes sur 100 = pondérations, note_methode, cohérence avec data/analyses.json, résumés < 1 800 caractères, statut dans la file, sources citée…

**Fiches modifiées ou signalées**

- ABBN.SW (complète) — corrigé, 2 écart(s) : Tous les chiffres clés (T3 2026, neuf mois, 2025, bilan, dette nette 1 332 M$) et tous les multiples confirmés à la source. Événement manqué ajouté : la Chine a interdit le 5 nov. 2026 le volet chino…
- ACA.PA (rapide) — corrigé, 1 écart(s) : Chiffres clés et CET1 exacts à la source ; un contrôle secondaire du PER refait sur base homogène (7,1 au lieu de 6,7), sans effet sur le PER retenu ni le verdict.
- AUTO.OL (rapide) — corrigé, 6 écart(s) : Trimestres confirmés à la source (EBIT du T4 2025 = 55,8 M$). Nombre d'actions corrigé après annulation du 2026-12-16 : 3 324,5 M en circulation (fiche 3 408,3 M) ; VE / EBIT 27,4 → 26,8, PER estimé…
- BAMNB.AS (rapide) — corrigé, 4 écart(s) : Trois chiffres clés confirmés (CA 2025 7 040 M€, EBITDA ajusté 400,3 M€, semestre 2026 exact ; EBIT 2025 238,2 M€ relevé). Loyers comptés deux fois dans la VE (la trésorerie nette de BAM est après lo…
- COFA.PA (rapide) — corrigé, 2 écart(s) : 3 chiffres clés confirmés (CA 1 847,3, RN 222,0, ≈ 149 M actions par déduction), calculs exacts. Corrigé : 166,2 M€ / +7,8 % = activités hors assurance, pas l'information seule (80,0 M€, +16,2 %).
- COST.L (rapide) — corrigé, 4 écart(s) : Trois chiffres clés confirmés (CA 2025 1 045,7 M£, EBIT 44,8 M£, semestre 2026 exact). Actions 266,13 M au lieu de 272,3 M : capitalisation 711 M£, PER 18,7 (égal au maillon), VE / EBIT 12,7. Dividen…
- CRL.MI (rapide) — corrigé, 4 écart(s) : Carel Industries (identité confirmée). Chiffres clés confirmés (CA 9 mois 578,2, EBIT 101,2, RN 72,6 ; ≈ 112,5 M actions). Multiples exacts. Corrigé : cours cibles des scénarios 12 mois incohérents a…
- ECG (rapide) — corrigé, 9 écart(s) : Identité confirmée (NYSE : ECG, CIK 2015845). Chiffres clés relus aux quatre 8-K de résultats : conformes ; calculs conformes. Sources interdites retirées ou marquées « non vérifié » ; aucun multiple…
- ENR.DE (complète) — corrigé, 5 écart(s) : Chiffres de l'exercice 2026 concordants avec la presse du 11 nov. 2026 (RTTNews, Börsen-Zeitung) et Quartr ; communiqué de la société non relu (redirection vers omterra.com refusée). Multiples refait…
- GE (complète) — corrigé, 8 écart(s) : Chiffres clés et calculs confirmés (8-K et 10-Q du T3 2026). Source Motley Fool retirée : la réaction du cours est relue dans nos clôtures (−8,2 % en quatre séances, pas −9 %), Bernstein rattaché à l…
- HEI (rapide) — corrigé, 10 écart(s) : Chiffres publiés tous exacts (8-K du 2026-12-15). Erreur de calcul corrigée : capitalisation au cours de HEI pour les deux catégories (48 655 M$) → 41 020 M$ au cours de chaque catégorie (HEI-A 257,8…
- HSX.L (rapide) — corrigé, 2 écart(s) : Relu à la source : communiqué des résultats annuels 2025 (copie PDF lsegissuerservices.com), page des résultats semestriels 2026 (hiscoxgroup.com/node/53936) et tableau de l'annonce RNS (TradingView…
- KINV-B.ST (rapide) — corrigé, 3 écart(s) : Actif net (29 624 M SEK ; 108 SEK au 2026-09-30), trésorerie nette 7 421, 276,97 M actions confirmés ; calculs exacts. Corrigé : directeur général = Helena Saxon (pas Georgi Ganev) ; écart 271 / 1 19…
- MKS.L (complète) — corrigé, 2 écart(s) : Aucune erreur : deux précisions sous la tolérance (actions émises 2 066,4 M relevées, ventes d'Ocado Retail et de l'international lues au rapport annuel), chiffres de tête et multiples inchangés. Sig…
- OLED (complète) — corrigé, 4 écart(s) : Comptes 2025, neuf mois 2026, actions, concentration, bilan confirmés à sec.gov. Corrigé : 75,0 M$ des placements à long terme sont des participations minoritaires et obligations convertibles, pas de…
- PAGE.L (rapide) — corrigé, 2 écart(s) : Relu à la source : résultats semestriels 2026 (PDF investors.michaelpage.com) ; résultats 2025 par le résumé Investegate de l'annonce RNS (le PDF de la société n'a pas pu être ouvert). Confirmés sans…
- RF.PA (rapide) — corrigé, 2 écart(s) : Résultat 2025 (−403 M€), commissions, valeur du portefeuille et nombre d'actions (≈ 65,5 M) confirmés. Corrigé : rachats 2026 annoncés ≈ 200 M€ et non ≈ 120 M€ (distributions ≈ 2,6 fois le FRE). Seme…
- SBMO.AS (complète) — corrigé, 1 écart(s) : Tous les chiffres clés et tous les calculs confirmés à la source (communiqués 2026-02-26, 2026-08-06, 2026-11-12, rapport annuel 2025, relevé des rachats du 2026-12-23). Seule correction : libellé «…
- SCYR.MC (rapide) — corrigé, 4 écart(s) : CA, EBIT et résultat 2025 confirmés ; mais la dette nette totale publiée est de 6 359 M€ (et non 5 218 M€ lus par l'étage 1), l'EBITDA 2025 de 1 357,6 M€ (et non 1 280) et les actions 796,86 M (et no…
- SECT-B.ST (rapide) — corrigé, 1 écart(s) : Semestre mai-octobre 2026 confirmé à la source ; calculs exacts. Corrigé : la prétendue erreur d'unité de l'étage 1 n'existe pas (mc en M€ par convention, PER 143,5 = exercice clos fin avril). Nombre…
- SECZ (mise à jour) — corrigé, 4 écart(s) : 10-Q T3 2026 et communiqué du 9 nov. relus : actions, trésorerie, dette, CA, pertes exacts ; calculs exacts. Sources interdites retirées, chiffres recoupés. Arguments des piliers 14/15 remis aux chif…
- TER (complète) — corrigé, 3 écart(s) : Chiffres clés tous confirmés à la source (8-K du 2026-10-27 et du 2026-02-02, 10-K 2025). Trois corrections mineures : loyers au 2026-09-27 (137,1 et non 83 M$ : trésorerie nette 488 M$, VE 33 915 M$…
- TKO.PA (rapide) — corrigé, 2 écart(s) : Chiffres clés confirmés au rapport semestriel (RN IFRS 186,0, fonds propres 3 195,7, 176,53 M actions, commissions 190,4). Calculs exacts. Corrigé : libellé 237,5 / 4,1 M€ (résultat d'investissement,…
- UQA.VI (rapide) — corrigé, 1 écart(s) : Chiffres clés confirmés (primes 8 354,7, revenus d'assurance 7 115,5, RN 424,8, BPA 9 mois 1,29 ; actions 306,97 M par recoupement). Calculs exacts. Corrigé : ratio combiné 9 mois 2026 de 91,0 % inch…

**Erreurs récurrentes**

- Dernier dépôt ou communiqué non lu, événements postérieurs non recherchés, nombre d'actions périmé (AUTO.OL : annulation du 2026-12-16 manquée, −2,5 % d'actions ; COST.L, SCYR.MC, BAMNB.AS : actions de fin de période non relevées ; ABBN.SW : interdiction chinoise du 2026-11-05 sur la vente de la ro… — consigne proposée : QUATRIÈME OCCURRENCE — consigne proposée le 2026-12-25, toujours pas dans les passes de nuit : « Avant d'écrire, ouvrir la page des communiqués de la société (ou la liste des dépôts SEC) et lister tout ce qui est paru depuis le dernier rapport trimestriel : acquisitions, cessions, émissions ou annu…
- Mélange de dates, de bases ou de périmètres dans un chiffre (HEI : cours de la classe ordinaire appliqué aux actions A, capitalisation surévaluée de 19 % ; BAMNB.AS : loyers comptés deux fois dans la VE ; SCYR.MC : dette nette reprise de l'étage 1 au lieu du chiffre publié, −18 % ; OLED : participa… — consigne proposée : QUATRIÈME OCCURRENCE — à ajouter aux passes : « (1) Dette, trésorerie et nombre d'actions viennent du bilan publié, jamais de l'étage 1 ; écrire si la dette nette publiée inclut déjà les loyers avant de les ajouter. (2) Société à plusieurs classes d'actions cotées : capitalisation = somme de (actio…
- Étage 1 : nombre d'actions moyen ou dilué au lieu du nombre en circulation (HSX.L +10 %, BAMNB.AS +8 %, ACA.PA +7 %, JYSK.CO +12 %, BOY.L +3,5 %), dette introuvable ou périmée (SBMO.AS, MKS.L, MICC.AS, PEAB-B.ST, HEI, VRSN, GEST.MC sans loyers, SCYR.MC −18 %), exercice 2024 encore lu (LDO.MI, AALB.… — consigne proposée : Scripts à corriger (scripts/fundamentals_eu.py et fundamentals_us.py) : nombre d'actions de fin de période de préférence ; banques : ne pas retenir InsuranceRevenue comme chiffre d'affaires ; distribution = dividende de l'exercice / résultat du même exercice ; alerte quand la dette est introuvable…
- Sites de promotion boursière ou agrégateurs cités pour un chiffre (GE : Motley Fool ; ECG : MarketBeat, StockAnalysis, StockTitan ; HSX.L : MarketBeat ; SECZ : GuruFocus, Stocktwits, StockAnalysis) ; Investing.com et Benzinga pour des transcriptions — consigne proposée : À trancher par Emile (question ouverte depuis le 2026-12-25) : soit les transcriptions de conférences reprises par ces sites sont admises (texte de la société), soit la consigne des passes dit « transcription : site de la société ou Quartr seulement ».
- Bases de calcul non homogènes dans un maillon (construction : VE avec ou sans loyers, EBIT, EBITA ou EBITDA ajusté selon la fiche ; LDO.MI : VE / EBITA visé 2026 contre VE / EBIT de douze mois ailleurs ; VSVS.L et GEST.MC : multiples ajustés comparés à des médianes comptables ; base du PER variable) — consigne proposée : QUATRIÈME OCCURRENCE — à ajouter à la méthode : « Le champ n.ev est toujours VE (dette nette publiée + loyers) / EBIT comptable des douze derniers mois ; un multiple ajusté ou prévisionnel va dans un champ à part (n.ev_aj) et dans le texte. » La base est écrite dans chaque fiche (progrès), mais le…

**Reste pour le contrôle suivant** : {'symbole': 'ETN', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'GEV', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'LR.PA', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'NEX.PA', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'PRY.MI', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'SIE.DE', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'SU.PA', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'VRT', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'AMKR', 'type': 'complète', 'date': '2026-12-07'}, {'symbole': 'AVGO', 'type': 'complète', 'date': '2026-12-07'}, {'symbole': 'TSM', 'type': 'complète', 'date': '2026-12-07'}, {'symbole': 'ISRG', 'type': 'complète', 'date': '2026-12-08'}, {'symbole': 'ASML.AS', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'CENX', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'FG', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'GOOGL', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'HO.PA', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'INFQ', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'IONQ', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'QBTS', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'QNT', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'QUBT', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'REGN', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'RGTI', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'SBET', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'SNDK', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'WFC', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'AMT', 'type': 'complète', 'date': '2026-12-13'}, {'symbole': 'BTC-EUR', 'type': 'complète', 'date': '2026-12-13'}, {'symbole': 'CEG', 'type': 'complète', 'date': '2026-12-13'}, {'symbole': 'ETH-EUR', 'type': 'complète', 'date': '2026-12-13'}, {'symbole': 'MSTR', 'type': 'complète', 'date': '2026-12-13'}, {'symbole': 'SOL-EUR', 'type': 'complète', 'date': '2026-12-13'}, {'symbole': 'CMI', 'type': 'complète', 'date': '2026-12-14'}, {'symbole': 'COR', 'type': 'complète', 'date': '2026-12-14'}, {'symbole': 'IT', 'type': 'complète', 'date': '2026-12-15'}, {'symbole': 'MFC', 'type': 'complète', 'date': '2026-12-15'}, {'symbole': 'ALNY', 'type': 'complète', 'date': '2026-12-16'}, {'symbole': 'INTU', 'type': 'complète', 'date': '2026-12-16'}, {'symbole': 'FCFS', 'type': 'complète', 'date': '2026-12-17'}, {'symbole': 'FTI', 'type': 'complète', 'date': '2026-12-17'}, {'symbole': 'ICG.L', 'type': 'complète', 'date': '2026-12-18'}, {'symbole': 'KALMAR.HE', 'type': 'complète', 'date': '2026-12-18'}, {'symbole': 'III.L', 'type': 'complète', 'date': '2026-12-19'}, {'symbole': 'VAIAS.HE', 'type': 'complète', 'date': '2026-12-19'}, {'symbole': 'CTPNV.AS', 'type': 'complète', 'date': '2026-12-20'}, {'symbole': 'RMV.L', 'type': 'complète', 'date': '2026-12-20'}, {'symbole': 'IHP.L', 'type': 'complète', 'date': '2026-12-21'}, {'symbole': 'KKR', 'type': 'complète', 'date': '2026-12-21'}, {'symbole': 'BBOX.L', 'type': 'complète', 'date': '2026-12-22'}, {'symbole': 'HLN.L', 'type': 'complète', 'date': '2026-12-22'}, {'symbole': 'COL.MC', 'type': 'complète', 'date': '2026-12-23'}, {'symbole': 'HACK.ST', 'type': 'complète', 'date': '2026-12-23'}, {'symbole': 'IREN', 'type': 'mise à jour', 'date': '2026-12-12'}, {'symbole': 'ABT', 'type': 'rapide', 'date': '2026-12-08'}, {'symbole': 'BDX', 'type': 'rapide', 'date': '2026-12-08'}, {'symbole': 'BSX', 'type': 'rapide', 'date': '2026-12-08'}, {'symbole': 'EL.PA', 'type': 'rapide', 'date': '2026-12-08'}, {'symbole': 'MDT', 'type': 'rapide', 'date': '2026-12-08'}, {'symbole': 'SHL.DE', 'type': 'rapide', 'date': '2026-12-08'}, {'symbole': 'SYK', 'type': 'rapide', 'date': '2026-12-08'}, {'symbole': '6702.T', 'type': 'rapide', 'date': '2026-12-12'}, {'symbole': 'AMZN', 'type': 'rapide', 'date': '2026-12-12'}, {'symbole': 'AVA', 'type': 'rapide', 'date': '2026-12-12'}, {'symbole': 'GRMN', 'type': 'rapide', 'date': '2026-12-12'}, {'symbole': 'IBM', 'type': 'rapide', 'date': '2026-12-12'}, {'symbole': 'LMAT', 'type': 'rapide', 'date': '2026-12-12'}, {'symbole': 'VSNT', 'type': 'rapide', 'date': '2026-12-12'}, {'symbole': 'CPT', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'CRUS', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'HWM', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'NPB', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'OXY', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'RDDT', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'TGT', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'XZO', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'CTVA', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'CVNA', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'FTAI', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'GLP', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'HESM', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'NOC', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'PKE', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'RBLX', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'TECK', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'ALLFG.AS', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'BIIB', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'BITTI.HE', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'EMEIS.PA', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'ENT.L', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'MYCR.ST', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'MZTI', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'ODC', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'SPG', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'YUBICO.ST', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'ZEAL.CO', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'AAL.L', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'ALO.PA', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'AMBEA.ST', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'CNA.L', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'EPI-A.ST', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'GSK.L', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'MRL.MC', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'PSON.L', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'TYRES.HE', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'WTRG', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'BE', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'CVSG.L', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'ERO', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'HER.MI', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'JBSS', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'LITE', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'MGEE', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'PLX.PA', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'STOR-B.ST', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'SYENS.BR', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'ATEA.OL', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'BBVA.MC', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'CCC.L', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'ENG.MC', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'ENI.MI', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'IPS.PA', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'MING.OL', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'RATO-B.ST', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'SFER.MI', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'TEF.MC', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'UMI.BR', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'CRE.L', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'DEME.BR', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'DOCS.L', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'FORTUM.HE', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'MAU.PA', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'MRP', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'NK.PA', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'TIETO.HE', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'WALL-B.ST', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'WLY', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'WPP.L', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'CHTR', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'CRWD', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'DLN.L', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'DOM.ST', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'IIIN', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'IP.MI', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'LIGHT.AS', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'QQ.L', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'SAAB-B.ST', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'SHAW.L', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'ANTO.L', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'EL', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'EPRO-B.ST', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'FLOW.AS', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'HEIA.AS', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'HMSO.L', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'PUUILO.HE', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'SBNOR.OL', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'TDG', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'TRP', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'TWEKA.AS', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'WEIR.L', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'ELE.MC', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'EPR.OL', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'GLE.PA', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'RAT.L', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'SYSR.ST', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'TELIA.ST', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'TRE.MC', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'VIG.VI', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'AFRY.ST', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'BALL', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'CHEF', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'DNB.OL', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'GDWN.L', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'HUFV-A.ST', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'MF.PA', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'PLNW.PA', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'QLT.L', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'RLIA.MC', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'SVS.L', 'type': 'rapide', 'date': '2026-12-23'}

## Contrôle du 2026-12-25

[Fichier complet](https://github.com/EmileviardotFO/Invest/blob/main/data/controles/2026-12-25.json) · 07:23 UTC (début) – 08:45 UTC environ

**Périmètre** : Dernier contrôle enregistré : 2026-12-11 (aucun fichier de contrôle entre le 12 et le 24 décembre ; le passage du 20 n'a rien écrit). Fenêtre théorique : depuis le 2026-12-11 00 h 00 (heure des Féroé), soit 209 fiches jamais contrôlées. Fait à ce passage : (1) balayage automatique des 209 fiches par script (notes sur 100 = pondérations, note_methode, cohérence avec data/analyses.json, résumés < 1 800 caractères, statut dans la file, sources citées) ; (2) relecture à la source primaire des 27 fi…

**Fiches modifiées ou signalées**

- ABDN.L (rapide) — corrigé, 2 écart(s) : Relu : résultats 2025 (RNS 2026-03-03, lse.co.uk) : revenu net 1 276 (1 321), charges 1 012, résultat ajusté 264 (255), ii 155 / Adviser 86 / Investments 64, avant impôt 442, Standard Life +236, rest…
- BIOMAR.CO (complète) — corrigé, 6 écart(s) : Relu à la source : rapport T3 2026 (2026-11-02, PDF investors.biomar.com : CA, volumes, EBITDA, EBIT, bénéfice, BPA, flux, dette 2 400, fonds propres, actions, objectifs), rapport S1 2026 (biomar.com…
- ENO.MC (rapide) — corrigé, 1 écart(s) : Relu à la source : informe de resultados 2025 (grupoelecnor.com, 2026-02-26 : CA 4 387,3, EBITDA 267,8, EBIT 160,0 confirmé, bénéfice 110,7, trésorerie nette avec recours 199,0, 87 M d'actions, inves…
- EUROB.AT (rapide) — corrigé, 7 écart(s) : Relu (To Vima et Cyprus Mail reprenant le communiqué du 2026-10-29) : bénéfice de neuf mois 1 161 M€, 1 209 ajusté, revenus 2 776, coûts 995 (35,8 %), rentabilité tangible 16,9 %, actif net tangible…
- FABG.ST (rapide) — corrigé, 1 écart(s) : Relu dans le rapport du 2026-10-21 (PDF Cision) : loyers 2 678 / 2 581 / 3 480, résultat d'exploitation net 1 986 / 1 906 / 2 583, résultat de gestion 1 166 / 1 050 / 1 421, résultat net 1 212 et −34…
- GFC.PA (complète) — corrigé, 5 écart(s) : Relus à la source : communiqué annuel 2025 (2026-02-10, Business Wire), semestriel (2026-07-22) et activité à neuf mois (2026-10-14) ; compte rendu de l'AG du 2026-04-22 (gecina.fr) ; communiqué 2022…
- HILS.L (rapide) — corrigé, 4 écart(s) : Relu : annonce des résultats 2025 (PDF hsgroup.com, 2026-03-11) : CA 868,8 M£, résultat sous-jacent 151,3 (17,4 %), comptable 120,1, BPA 132,2 / 102,7 p, FCF 106,9, dette nette 50,8 / 10,9, EBITDA 18…
- KIE.L (rapide) — corrigé, 2 écart(s) : Relu : chiffre d'affaires 4 393 M£ (comptable 4,35 Md£), EBIT ajusté 169,8 M£ et comptable 118,7 M£, BPA 23,5 p / 14,1 p, dividende 7,8 p, carnet 11,9 Md£, trésorerie 232,4 M£ et moyenne 10,7 M£, 76…
- KLR.L (complète) — corrigé, 3 écart(s) : Relus à la source : communiqué annuel 2025 (keller.com, 2026-03-03) et semestriel 2026 (keller.com, 2026-08-04) — ventes, résultat ajusté et comptable, résultat net, BPA, cash-flow libre, dette nette…
- NFLX (complète) — corrigé, 2 écart(s) : Relus à la source : lettre du T3 2026 (ir.netflix.net) et 10-Q du T3 2026 (sec.gov, 0001065280-26-000291 : page de garde 4 106 325 903 actions, dette 15 132 M$ au bilan / 15,3 Md$ au nominal, trésore…
- SAMPO.HE (rapide) — corrigé, 1 écart(s) : Relu à la source : résultats 2025 (sampo.com 2026-02-05 : revenus nets 9 078, primes émises 10 738, souscription 1 485, ratio combiné 83,6 %, avant impôt 2 436, net 1 998, BPA 0,74, opérationnel 0,50…
- SOI.PA (rapide) — corrigé, 1 écart(s) : Période confirmée : exercice clos le 31 mars, semestre clos le 2026-09-30. Communiqué du 2026-11-18 : ventes 317 / 231 M€, marge brute 33,3 %, EBITDA 103 / 79, résultat courant 35 / 11, net −45 / −67…
- SPX.L (rapide) — corrigé, 2 écart(s) : Relu dans le rapport semestriel 2026 (RNS du 2026-08-11, PDF directorstalkinterviews.com) : CA 863,8 / 822,2 / 1 702,9 M£, résultat ajusté 171,1 / 158,8 / 339,9, comptable 154,2 / 106,8 / 265,4, RN 9…
- VALMT.HE (rapide) — corrigé, 3 écart(s) : Relu : communiqué des neuf mois 2026 (2026-10-28, Inderes) : commandes, ventes 3 920 / 3 720, EBITA comparable 434 / 423, EBITA 376 / 343, résultat 179 / 175, BPA 0,97 et 1,21, carnet 4 470, FCF 251…

**Erreurs récurrentes**

- Dernier dépôt ou communiqué non lu, événements postérieurs non recherchés (EUROB.AT : rachat de Fibank et augmentation de capital de 800 M€ manqués, nombre d'actions faux ; NFLX : droits FIFA du 2026-12-17 ; HILS.L : rachat de Southwest Galvanizing ; VALMT.HE : rapport du 3e trimestre « non lu », d… — consigne proposée : TROISIÈME OCCURRENCE — à ajouter aux passes de nuit : « Avant d'écrire, ouvrir la page des communiqués de la société (ou la liste des dépôts SEC) et lister tout ce qui est paru depuis le dernier rapport trimestriel : acquisitions, émissions ou annulations d'actions, rachats, amendes. Le nombre d'ac…
- Mélange de dates ou de bases dans un chiffre (HILS.L : cotations de matinée données pour des clôtures ; SPX.L : « 25 % au-dessus » au lieu de 33 % ; ENO.MC : écart au record calculé à une autre date ; KIE.L : cours dit au-dessus d'un objectif qu'il n'atteint pas ; FABG.ST : 13 points au lieu de 8 ;… — consigne proposée : TROISIÈME OCCURRENCE — à ajouter : « Tout pourcentage du verdict, des niveaux et des faits est recalculé par script à partir du cours de la fiche et des clôtures de docs/charts ; une variation de cours est toujours une variation de clôture à clôture. »
- Étage 1 Europe : nombre d'actions = moyenne pondérée de l'exercice, sans les rachats, annulations ou émissions récents (SAB.MC +18 % de capitalisation, OSB.L +17 %, BALD-B.ST +12 %, FGP.L +9 %, KLR.L +5,7 %, STB.OL +3,8 %, HILS.L +3,8 %, BKT.MC +3,5 %) ; marges brutes aberrantes aux États-Unis (CPR… — consigne proposée : Script à corriger (scripts/fundamentals_eu.py) : préférer le nombre d'actions de fin de période au nombre moyen, et signaler dans « alerte » tout écart de plus de 5 % entre les deux ; retraiter les séries d'actions des divisions (fundamentals_us.py et _eu.py). En attendant, les passes doivent toujo…
- Sites de promotion boursière ou agrégateurs cités en source secondaire (Motley Fool, Zacks, GuruFocus, Seeking Alpha, Stocktwits) dans environ 25 fiches ; Investing.com dans 40 — consigne proposée : À trancher par Emile : soit les transcriptions de conférences reprises par ces sites sont admises (texte de la société), soit la consigne des passes dit « transcription : site de la société, Quartr ou dépôt 8-K ; jamais Motley Fool, Zacks, GuruFocus, Seeking Alpha, Stocktwits ».
- Base du PER de n.per non homogène (ajusté, opérationnel ou comptable selon les fiches) — consigne proposée : Le champ n.per_base est maintenant rempli dans les fiches des deux nuits (progrès) ; reste à l'afficher dans le tableau du site.

**Reste pour le contrôle suivant** : {'symbole': 'ABBN.SW', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'ENR.DE', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'ETN', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'GEV', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'LR.PA', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'NEX.PA', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'PRY.MI', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'SIE.DE', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'SU.PA', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'VRT', 'type': 'complète', 'date': '2026-12-06'}, {'symbole': 'AMKR', 'type': 'complète', 'date': '2026-12-07'}, {'symbole': 'AVGO', 'type': 'complète', 'date': '2026-12-07'}, {'symbole': 'TSM', 'type': 'complète', 'date': '2026-12-07'}, {'symbole': 'ISRG', 'type': 'complète', 'date': '2026-12-08'}, {'symbole': 'ASML.AS', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'CENX', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'FG', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'GOOGL', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'HO.PA', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'INFQ', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'IONQ', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'QBTS', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'QNT', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'QUBT', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'REGN', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'RGTI', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'SBET', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'SNDK', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'WFC', 'type': 'complète', 'date': '2026-12-12'}, {'symbole': 'AMT', 'type': 'complète', 'date': '2026-12-13'}, {'symbole': 'BTC-EUR', 'type': 'complète', 'date': '2026-12-13'}, {'symbole': 'CEG', 'type': 'complète', 'date': '2026-12-13'}, {'symbole': 'ETH-EUR', 'type': 'complète', 'date': '2026-12-13'}, {'symbole': 'MSTR', 'type': 'complète', 'date': '2026-12-13'}, {'symbole': 'SECZ', 'type': 'complète', 'date': '2026-12-13'}, {'symbole': 'SOL-EUR', 'type': 'complète', 'date': '2026-12-13'}, {'symbole': 'CMI', 'type': 'complète', 'date': '2026-12-14'}, {'symbole': 'COR', 'type': 'complète', 'date': '2026-12-14'}, {'symbole': 'IT', 'type': 'complète', 'date': '2026-12-15'}, {'symbole': 'MFC', 'type': 'complète', 'date': '2026-12-15'}, {'symbole': 'ALNY', 'type': 'complète', 'date': '2026-12-16'}, {'symbole': 'INTU', 'type': 'complète', 'date': '2026-12-16'}, {'symbole': 'FCFS', 'type': 'complète', 'date': '2026-12-17'}, {'symbole': 'FTI', 'type': 'complète', 'date': '2026-12-17'}, {'symbole': 'ICG.L', 'type': 'complète', 'date': '2026-12-18'}, {'symbole': 'KALMAR.HE', 'type': 'complète', 'date': '2026-12-18'}, {'symbole': 'III.L', 'type': 'complète', 'date': '2026-12-19'}, {'symbole': 'VAIAS.HE', 'type': 'complète', 'date': '2026-12-19'}, {'symbole': 'CTPNV.AS', 'type': 'complète', 'date': '2026-12-20'}, {'symbole': 'RMV.L', 'type': 'complète', 'date': '2026-12-20'}, {'symbole': 'IHP.L', 'type': 'complète', 'date': '2026-12-21'}, {'symbole': 'KKR', 'type': 'complète', 'date': '2026-12-21'}, {'symbole': 'BBOX.L', 'type': 'complète', 'date': '2026-12-22'}, {'symbole': 'HLN.L', 'type': 'complète', 'date': '2026-12-22'}, {'symbole': 'COL.MC', 'type': 'complète', 'date': '2026-12-23'}, {'symbole': 'HACK.ST', 'type': 'complète', 'date': '2026-12-23'}, {'symbole': 'IREN', 'type': 'mise à jour', 'date': '2026-12-12'}, {'symbole': 'ABT', 'type': 'rapide', 'date': '2026-12-08'}, {'symbole': 'BDX', 'type': 'rapide', 'date': '2026-12-08'}, {'symbole': 'BSX', 'type': 'rapide', 'date': '2026-12-08'}, {'symbole': 'EL.PA', 'type': 'rapide', 'date': '2026-12-08'}, {'symbole': 'MDT', 'type': 'rapide', 'date': '2026-12-08'}, {'symbole': 'SHL.DE', 'type': 'rapide', 'date': '2026-12-08'}, {'symbole': 'SYK', 'type': 'rapide', 'date': '2026-12-08'}, {'symbole': '6702.T', 'type': 'rapide', 'date': '2026-12-12'}, {'symbole': 'AMZN', 'type': 'rapide', 'date': '2026-12-12'}, {'symbole': 'AVA', 'type': 'rapide', 'date': '2026-12-12'}, {'symbole': 'GRMN', 'type': 'rapide', 'date': '2026-12-12'}, {'symbole': 'IBM', 'type': 'rapide', 'date': '2026-12-12'}, {'symbole': 'LMAT', 'type': 'rapide', 'date': '2026-12-12'}, {'symbole': 'VSNT', 'type': 'rapide', 'date': '2026-12-12'}, {'symbole': 'CPT', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'CRUS', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'HWM', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'NPB', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'OXY', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'RDDT', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'TGT', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'XZO', 'type': 'rapide', 'date': '2026-12-13'}, {'symbole': 'CTVA', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'CVNA', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'FTAI', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'GLP', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'HESM', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'NOC', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'PKE', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'RBLX', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'TECK', 'type': 'rapide', 'date': '2026-12-14'}, {'symbole': 'ALLFG.AS', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'BIIB', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'BITTI.HE', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'EMEIS.PA', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'ENT.L', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'MYCR.ST', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'MZTI', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'ODC', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'SPG', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'YUBICO.ST', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'ZEAL.CO', 'type': 'rapide', 'date': '2026-12-15'}, {'symbole': 'AAL.L', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'ALO.PA', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'AMBEA.ST', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'CNA.L', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'EPI-A.ST', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'GSK.L', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'MRL.MC', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'PSON.L', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'TYRES.HE', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'WTRG', 'type': 'rapide', 'date': '2026-12-16'}, {'symbole': 'BE', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'CVSG.L', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'ERO', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'HER.MI', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'JBSS', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'LITE', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'MGEE', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'PLX.PA', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'STOR-B.ST', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'SYENS.BR', 'type': 'rapide', 'date': '2026-12-17'}, {'symbole': 'ATEA.OL', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'BBVA.MC', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'CCC.L', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'ENG.MC', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'ENI.MI', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'IPS.PA', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'MING.OL', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'RATO-B.ST', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'SFER.MI', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'TEF.MC', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'UMI.BR', 'type': 'rapide', 'date': '2026-12-18'}, {'symbole': 'CRE.L', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'DEME.BR', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'DOCS.L', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'FORTUM.HE', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'MAU.PA', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'MRP', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'NK.PA', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'TIETO.HE', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'WALL-B.ST', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'WLY', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'WPP.L', 'type': 'rapide', 'date': '2026-12-19'}, {'symbole': 'CHTR', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'CRWD', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'DLN.L', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'DOM.ST', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'IIIN', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'IP.MI', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'LIGHT.AS', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'QQ.L', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'SAAB-B.ST', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'SHAW.L', 'type': 'rapide', 'date': '2026-12-20'}, {'symbole': 'ANTO.L', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'EL', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'EPRO-B.ST', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'FLOW.AS', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'HEIA.AS', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'HMSO.L', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'PUUILO.HE', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'SBNOR.OL', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'TDG', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'TRP', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'TWEKA.AS', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'WEIR.L', 'type': 'rapide', 'date': '2026-12-21'}, {'symbole': 'ELE.MC', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'EPR.OL', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'GLE.PA', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'RAT.L', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'SYSR.ST', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'TELIA.ST', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'TRE.MC', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'VIG.VI', 'type': 'rapide', 'date': '2026-12-22'}, {'symbole': 'AFRY.ST', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'BALL', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'CHEF', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'DNB.OL', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'GDWN.L', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'HUFV-A.ST', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'MF.PA', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'PLNW.PA', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'QLT.L', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'RLIA.MC', 'type': 'rapide', 'date': '2026-12-23'}, {'symbole': 'SVS.L', 'type': 'rapide', 'date': '2026-12-23'}

## Contrôle du 2026-12-11

[Fichier complet](https://github.com/EmileviardotFO/Invest/blob/main/data/controles/2026-12-11.json) · 07:23 UTC (début) – 08:20 UTC environ

**Périmètre** : Fiches écrites par les passes du 2026-12-11 (01 h 13 et 04 h 47) : 2 analyses complètes (ADBE, PAYX) et 12 passes rapides (GD, AIR, ABNB, YETI, KHC, PLAB, SFD, KGC, FSM, BLBD, CMCSA, CEG). Chiffres clés relus à la source primaire (10-K, 10-Q, 8-K pièce 99.1, 6-K, communiqués et présentations des sociétés) par huit relecteurs indépendants, calculs refaits par script, notes recalculées à partir des pondérations, cohérence avec data/analyses.json, data/queue.json, l'étage 1 et les blocs FICHE du p…

**Fiches modifiées ou signalées**

- ADBE (complète) — corrigé, 7 écart(s) : Relu au communiqué du 2026-12-09 (exercice clos le 27 novembre 2026, donc exercice entier et non douze mois glissants) : compte de résultat, bilan, flux du 4e trimestre, réconciliation, objectifs 202…
- PAYX (complète) — corrigé, 8 écart(s) : Relus à la source : communiqué du 1er trimestre 2027 (8-K pièce 99.1) et 10-Q au 31 août 2026 (page de garde 355 980 473 actions, revenus par métier, résultat, flux, dette, événements postérieurs : r…
- GD (rapide) — corrigé, 3 écart(s) : Relus à la source : communiqué du 3e trimestre 2026 (compte de résultat, segments, flux, bilan, carnet de 220 339 M$ dont 111 796 M$ financés), communiqué de l'exercice 2025, 10-Q (270 223 709 action…
- AIR (rapide) — corrigé, 6 écart(s) : Relus à la source : communiqués de l'exercice 2026 et du 1er trimestre 2027, 10-Q au 31 août 2026 (40 194 211 actions, dette 885,0 M$, trésorerie 104,5 M$, segments, clients, ligne de crédit, MRO Hol…
- ABNB (rapide) — corrigé, 3 écart(s) : Relu au 10-Q du 30 septembre 2026, à la lettre aux actionnaires du 3e trimestre 2026 (8-K, pièce 99.1) et à celle du 4e trimestre 2025 : actions de la page de garde, chiffre d'affaires, résultat d'ex…
- YETI (rapide) — corrigé, 3 écart(s) : Relu au communiqué du 3e trimestre 2026 (8-K, pièce 99.1), au 10-Q du 3 octobre 2026 et au communiqué de l'exercice 2025 : 72,73 millions d'actions au 5 novembre 2026, ventes, résultat d'exploitation…
- PLAB (rapide) — corrigé, 5 écart(s) : Relus à la source : communiqué de l'exercice 2026 (8-K pièce 99.1 du 2026-12-09 : compte de résultat, bilan, flux, réconciliation, prévision du 1er trimestre 2027) et 10-Q du 3e trimestre 2026 ; tous…
- SFD (rapide) — corrigé, 8 écart(s) : Relu à la source : communiqué du 3e trimestre 2026 (8-K sur sec.gov : segments, objectif, bilan, flux), communiqué de l'exercice 2025 (site de la société), communiqués du 2e trimestre et du 8 septemb…
- KGC (rapide) — corrigé, 4 écart(s) : Relu dans les communiqués de la société (3e trimestre 2026, exercice 2025, mise à jour du 2026-09-23 sur sec.gov) : ventes, résultat opérationnel, résultat net et ajusté, BPA, flux, investissements,…
- BLBD (rapide) — corrigé, 3 écart(s) : Relus à la source : communiqué de l'exercice 2026 (8-K pièce 99.1 du 2026-12-02 : compte de résultat, bilan, flux, réconciliations) et 10-K 2026 (page de garde, activité, carnet, Micro Bird, dette, r…
- CMCSA (rapide) — corrigé, 7 écart(s) : Relus à la source : communiqués du 2026-10-22 et du 2026-01-29, 10-Q du 3e trimestre 2026 (page de garde, bilan, flux, impôts payés), annonce du 2026-06-29. Tous les chiffres de douze mois (CA, EBIT,…
- CEG (rapide) — corrigé, 8 écart(s) : Relus à la source : 10-Q du 3e trimestre 2026 (page de garde 351 608 504 actions au 31 octobre, bilan, flux, compte de résultat, note 2 sur Calpine), pièce 99.1 du 8-K du 2026-11-09, communiqués du 2…

**Notes sur 100** : Les 14 fiches : les trois notes égalent le calcul des pondérations (fiches rapides : six piliers renormalisés, note_methode présent). Aucune correction ne change une note sur 100 ni un verdict de fond.

**Erreurs récurrentes**

- Dernier dépôt trimestriel non lu en entier ou événements postérieurs non recherchés (SFD : refinancement et prix de Nathan's ; PLAB : action collective, 10-Q du 3e trimestre ignoré ; ADBE : départ d'un dirigeant, rachat de Topaz Labs ; CMCSA : accord ITV, restructuration ; AIR : placement privé déc… — consigne proposée : « Ouvrir le DERNIER 10-Q déposé (vérifier sa date dans la liste des dépôts) et lire page de garde, note sur les litiges, événements postérieurs ; puis lister les 8-K déposés depuis. Écrire dans sources la date du dernier dépôt lu. »
- Base du PER de n.per non homogène : ajusté (KHC 10,6 ; CEG 18,4) ou retraité (BLBD 8,6) contre comptable ailleurs, sans marqueur lisible par le tableau — consigne proposée : « n.per = PER comptable sur douze mois ; s'il n'est pas représentatif, mettre le PER retraité et ajouter n.per_base = “ajusté” ou “retraité” » — et faire afficher ce marqueur par le tableau du site.
- Mélange de périodes ou de dates dans un ratio (PAYX : couverture des intérêts ; YETI : rémunération en actions de l'exercice sur un cash-flow de douze mois ; GD : amortissements de l'exercice ; ADBE et CEG : variation depuis janvier ou plus bas au cours de la veille) — consigne proposée : « Numérateur et dénominateur sur la même fenêtre de douze mois ; toute variation de cours recalculée au cours de la fiche, pas reprise du pipeline de la veille. »
- Points laissés « à vérifier » ou « non publiés » alors que le document déjà ouvert les donnait (ABNB, YETI, BLBD, GD, ADBE, AIR) — consigne proposée : « Avant d'écrire “à vérifier”, chercher le mot dans les documents déjà cités en sources. »
- Rendement à cinq ans pondéré calculé par annualisation du cumul pondéré (KGC) au lieu de la moyenne pondérée des rendements annualisés — consigne proposée : « Rendement pondéré = moyenne des rendements annualisés des trois scénarios, pondérée par les probabilités » (à écrire dans methode/04).
- Pilier 13 noté sur des données minces ou anciennes (ADBE, PAYX), avec un effet sur le seuil de promotion (PAYX) — consigne proposée : Jugement, non réécrit. Proposition : pilier 13 « non noté » sans consensus daté de moins de trois mois.
- n.cap arrondi à l'entier pour les capitalisations de moins de 10 Md€ (AIR 4, YETI 2, PLAB 1, SFD 7, KGC 21) ; l'unité est maintenant bien l'euro (erreur d'hier disparue) — consigne proposée : « n.cap en Md€ avec une décimale sous 25 Md€. »
- Affirmation du verdict plus forte que les chiffres de la fiche ou tirée d'une hypothèse (SFD : « dette quasi nulle », « le dividende suit le bénéfice » ; YETI : « rachète 11 % de son capital par an » ; ABNB : rendement sur une base propre ; CMCSA : « revenu par client » ; GD : périmètre de l'enquêt… — consigne proposée : « Chaque chiffre du verdict doit se retrouver tel quel dans calculs, sur la base commune ; aucune hypothèse (“vraisemblablement”) ne devient un fait dans le verdict. »
- Objectif ou indicateur lu sur la mauvaise base (CEG : objectif 2029 « base » pris pour le total ; PAYX : croissance publiée prise pour organique l'année de Paycor ; KGC : prix du trimestre pris pour la moyenne de douze mois) — consigne proposée : « Pour tout objectif de la direction, ouvrir la présentation d'origine et écrire la définition (périmètre, base, année). »
- Deux fiches du même maillon écrites la même nuit sur des bases différentes sans le dire (KGC et FSM : cours de l'or à terme ou au comptant ; KHC et SFD : ajusté ou comptable, minoritaires) — consigne proposée : « Cours d'une matière première = clôture du contrat du pipeline (GC=F…), le dire ; relire la fiche du pair avant de comparer. »

## Contrôle du 2026-12-10

[Fichier complet](https://github.com/EmileviardotFO/Invest/blob/main/data/controles/2026-12-10.json) · 07:23 UTC (début) – 09:40 UTC environ

**Périmètre** : Premier double contrôle (aucun fichier antérieur dans data/controles/) : fiches écrites les 2026-12-09 et 2026-12-10, soit 4 analyses complètes et 21 passes rapides. Chiffres clés relus à la source primaire (10-K, 10-Q, 8-K pièce 99.1 sur sec.gov, sites des sociétés), calculs refaits par script, notes recalculées à partir des pondérations, cohérence avec data/analyses.json, data/queue.json et l'étage 1.

**Fiches modifiées ou signalées**

- AEP (complète) — corrigé, 5 écart(s) : Chiffres clés des comptes tous exacts à la source (10-Q du 30 septembre 2026, annexe 2025, 8-K du 2026-10-28). Deux retouches de texte, aucune note ne change. Étage 1 faux pour AEP : cash-flow libre…
- LOPE (complète) — corrigé, 7 écart(s) : Chiffres clés, calculs, notes et série sur dix ans (2017, 2018, 2021, 2022, 2025 relus) exacts. Part de GCU sur l'exercice 2025 : 89,5 % (10-K 2025), la fiche appliquait le 89,1 % des neuf mois 2026.…
- SPGI (complète) — corrigé, 4 écart(s) : Tous les chiffres clés exacts (10-Q du 30 septembre 2026, 8-K du 2026-10-27 et du 2026-02-10, rapport annuel 2025). Une erreur factuelle sur les minoritaires (CME), contredite par la fiche elle-même.…
- AAPL (complète) — corrigé, 4 écart(s) : Tous les chiffres clés exacts (10-K de l'exercice clos le 26 septembre 2026). Seule erreur : la date du communiqué de résultats (2 novembre, pas 30 octobre). Aucune note ne change. Étage 1 : la tréso…
- ADBE (rapide) — corrigé, 3 écart(s) : Chiffres de l'exercice clos le 27 novembre 2026 exacts (8-K du 2026-12-09). Une erreur : la part des abonnements (somme de lignes arrondies). Raison de la promotion reformulée dans la file : Creativi…
- WFC (rapide) — corrigé, 2 écart(s) : Tous les chiffres clés exacts (8-K du 2026-10-13, 10-Q du 3e trimestre 2026). Le BPA de JPMorgan au 3e trimestre 2026 (5,57 $), lu via une copie, est confirmé sur sec.gov. Explication de l'écart de P…
- AROC (rapide) — corrigé, 5 écart(s) : Chiffres clés exacts. L'EBITDA ajusté de la société (931,5 M$) contient 67,1 M$ d'éléments ponctuels (plus-values de cessions et règlement de taxe) que la fiche retirait du PER mais pas de l'EBITDA :…
- CP (rapide) — corrigé, 3 écart(s) : Chiffres clés exacts (8-K du 2026-10-28, 10-Q, communiqué 2025). Conversion correcte : cours NYSE en dollars US, taux Banque du Canada du 2026-12-09 (1,4288), PER calculé en dollars canadiens. Retouc…
- KLIC (rapide) — corrigé, 3 écart(s) : Tous les chiffres de l'exercice clos le 3 octobre 2026 exacts (10-K, 8-K du 2026-11-18). Retouches : nom du directeur général, provision pour créances douteuses confirmée à 0 $. Classement corrigé :…
- WAL (rapide) — corrigé, 1 écart(s) : Chiffres clés exacts (8-K du 2026-10-19 et du 2026-01-26, page de garde du 10-Q, 10-K 2025) : fonds propres tangibles 62,22 $, CET1 10,9 %, dépôts non assurés 29,7 % fin 2025. Précision : le résultat…
- WDC (rapide) — corrigé, 4 écart(s) : Chiffres clés exacts (8-K du 2026-08-05 et du 2026-10-22, 10-Q au 2 octobre 2026, 10-K 2026). Points « à vérifier » levés : 374 323 269 actions au 15 octobre 2026, amortissements, tirage de la ligne…
- BA (rapide) — corrigé, 3 écart(s) : Chiffres clés exacts (8-K du 2026-10-27, 10-Q, communiqué 2025). Retraitement des plus-values refait sur la bonne fenêtre de douze mois ; baisse du titre du 27 octobre chiffrée. Aucune note ne change…
- KDP (rapide) — corrigé, 12 écart(s) : Chiffres au 30 septembre 2026 exacts, mais ÉVÉNEMENT MANQUÉ : augmentation de capital du 12-16 novembre 2026 (66,7 millions d'actions à 34,50 $, environ 2,25 Md$ nets pour rembourser de la dette). Ca…
- LYV (rapide) — corrigé, 2 écart(s) : Tous les chiffres clés exacts (8-K du 2026-11-05, 10-Q). Une estimation remplacée par le chiffre publié. VE/EBIT 57,0 contre 52,3 à l'étage 1 : la fiche rajoute les fonds des clients et les minoritai…
- MRK (rapide) — corrigé, 4 écart(s) : Tous les chiffres clés exacts (10-K 2025, 10-Q du 3e trimestre 2026). Une incohérence de texte : les trois acquisitions citées font 26,4 Md$ en huit mois, pas 25,3 en treize. PER 15,6 = base retraité…
- ORCL (rapide) — à revoir, 3 écart(s) : Chiffres clés exacts (communiqués du 2026-06-10 et du 1er trimestre de l'exercice 2027), mais trois bases de calcul à homogénéiser, non réécrites : dette du 31 août rapportée à l'EBITDA de l'exercice…
- PPG (rapide) — corrigé, 2 écart(s) : Tous les chiffres clés exacts (communiqués, 10-Q du 3e trimestre 2026). Une incohérence de texte. VE/EBIT 14,6 contre 12,0 à l'étage 1 : l'étage 1 a tort (il prend le total des résultats de segment,…
- RCL (rapide) — corrigé, 5 écart(s) : Chiffres clés exacts (8-K et 10-Q du 3e trimestre 2026). Nombre d'actions de la page de garde désormais lu (267,47 millions) : capitalisation 88,4 → 88,2 Md$, aucun multiple ne bouge à l'arrondi. Lib…
- VLO (rapide) — corrigé, 2 écart(s) : Chiffres clés exacts (8-K et 10-Q du 3e trimestre 2026). Intérêts minoritaires désormais relus : 3 110 M$, non comptés dans la valeur d'entreprise (5,8 fois l'EBIT avec, 5,6 sans). Le haut de cycle e…

**Notes sur 100** : Les 25 fiches : les trois notes égalent le calcul des pondérations (fiches rapides : six piliers renormalisés, note_methode présent).

**Erreurs récurrentes**

- Champ n.cap de data/analyses.json rempli en Md$ au lieu de Md€ (16 fiches sur 25 : AEP, SPGI, AAPL, A, CP, WDC, AMD, BA, KDP, LYV, MRK, NSC, ORCL, PPG, RCL, VLO) — consigne proposée : Dans les passes de nuit : « n.cap = capitalisation en M$ / 1 000 / taux EUR/USD de data/fx.json, arrondi ; écrire le taux dans le calcul “Capitalisation” ».
- Base du PER repris dans n.per non homogène : ajusté ou retraité (AMD 64,5 ; ORCL 11,7 ; MRK 15,6) contre comptable ailleurs (KDP, LYV, WDC retraité de la plus-value) — consigne proposée : « n.per = PER comptable sur douze mois (cours / BPA dilué) ; si un élément exceptionnel le rend non représentatif, mettre le PER retraité et ajouter n.per_base = “ajusté” ou “retraité” ».
- Événements postérieurs au dernier 10-Q non recherchés (KDP : augmentation de capital du 16 novembre ; ORCL : émission d'actions comptée dans la capitalisation mais pas dans la dette nette) — consigne proposée : « Avant de calculer la capitalisation, lister les 8-K, 424B et S-3 déposés depuis le dernier 10-Q ; capitalisation et dette nette à la même date ».
- Mélange de périodes ou de fenêtres : bilan du dernier trimestre rapporté à l'EBITDA du dernier exercice (ORCL), plus-values de l'exercice entier retirées d'un résultat de douze mois glissants (BA), part de l'exercice calculée avec le taux des neuf mois (LOPE) — consigne proposée : « Numérateur et dénominateur d'un ratio sur la même fenêtre de douze mois ; tout retraitement est recalculé sur cette fenêtre ».
- EBITDA ou résultat « ajusté » de la société repris sans lire le rapprochement (AROC : plus-values de cessions dans l'EBITDA ajusté) — consigne proposée : « Lire le rapprochement résultat net → EBITDA ajusté ; donner aussi le multiple hors éléments ponctuels ».
- Multiples des scénarios à douze mois qui ne redonnent pas les fourchettes de cours écrites (AEP, SPGI, AAPL) — consigne proposée : « Vérifier par script que multiple × bénéfice = cours annoncé dans chaque scénario ».
- Mentions périmées « étage 1 absent / pas de médiane de maillon » (AAPL, SPGI, AMD, PPG, RCL) et points « à vérifier » que la source primaire permettait de lever (pages de garde, amortissements) — consigne proposée : « L'étage 1 existe : citer la médiane du maillon de data/sectors.json ; trouver l'adresse du dépôt par recherche web plutôt que la construire (les adresses construites sont refusées) ».
- Rendement à cinq ans pondéré calculé de deux façons (valeur pondérée chez WDC, moyenne pondérée des rendements ailleurs) — consigne proposée : « Rendement pondéré = moyenne des rendements annualisés des trois scénarios, pondérée par les probabilités » (à écrire dans methode/04).
- Pilier 13 ou 15 noté sans donnée de consensus, ou pilier 15 noté 3 malgré une espérance très inférieure à 10 % par an (AMD, MRK, LOPE, AEP) — consigne proposée : Jugement : non réécrit. Proposition : barème chiffré du pilier 15 dans le référentiel (par exemple moins de 3 % par an = 2 au plus).

## À contrôler au prochain passage

- ETN — complète, analyse du 2026-12-06
- GEV — complète, analyse du 2026-12-06
- LR.PA — complète, analyse du 2026-12-06
- NEX.PA — complète, analyse du 2026-12-06
- PRY.MI — complète, analyse du 2026-12-06
- SIE.DE — complète, analyse du 2026-12-06
- SU.PA — complète, analyse du 2026-12-06
- VRT — complète, analyse du 2026-12-06
- AMKR — complète, analyse du 2026-12-07
- AVGO — complète, analyse du 2026-12-07
- TSM — complète, analyse du 2026-12-07
- ABT — rapide, analyse du 2026-12-08
- BDX — rapide, analyse du 2026-12-08
- BSX — rapide, analyse du 2026-12-08
- EL.PA — rapide, analyse du 2026-12-08
- ISRG — complète, analyse du 2026-12-08
- MDT — rapide, analyse du 2026-12-08
- SHL.DE — rapide, analyse du 2026-12-08
- SYK — rapide, analyse du 2026-12-08
- 6702.T — rapide, analyse du 2026-12-12
- AMZN — rapide, analyse du 2026-12-12
- ASML.AS — complète, analyse du 2026-12-12
- AVA — rapide, analyse du 2026-12-12
- CENX — complète, analyse du 2026-12-12
- FG — complète, analyse du 2026-12-12
- GOOGL — complète, analyse du 2026-12-12
- GRMN — rapide, analyse du 2026-12-12
- HO.PA — complète, analyse du 2026-12-12
- IBM — rapide, analyse du 2026-12-12
- INFQ — complète, analyse du 2026-12-12
- IONQ — complète, analyse du 2026-12-12
- IREN — mise à jour, analyse du 2026-12-12
- LMAT — rapide, analyse du 2026-12-12
- QBTS — complète, analyse du 2026-12-12
- QNT — complète, analyse du 2026-12-12
- QUBT — complète, analyse du 2026-12-12
- REGN — complète, analyse du 2026-12-12
- RGTI — complète, analyse du 2026-12-12
- SBET — complète, analyse du 2026-12-12
- SNDK — complète, analyse du 2026-12-12
- VSNT — rapide, analyse du 2026-12-12
- WFC — complète, analyse du 2026-12-12
- AMT — complète, analyse du 2026-12-13
- BTC-EUR — complète, analyse du 2026-12-13
- CEG — complète, analyse du 2026-12-13
- CPT — rapide, analyse du 2026-12-13
- CRUS — rapide, analyse du 2026-12-13
- ETH-EUR — complète, analyse du 2026-12-13
- HWM — rapide, analyse du 2026-12-13
- MSTR — complète, analyse du 2026-12-13
- NPB — rapide, analyse du 2026-12-13
- OXY — rapide, analyse du 2026-12-13
- RDDT — rapide, analyse du 2026-12-13
- SOL-EUR — complète, analyse du 2026-12-13
- TGT — rapide, analyse du 2026-12-13
- XZO — rapide, analyse du 2026-12-13
- CMI — complète, analyse du 2026-12-14
- COR — complète, analyse du 2026-12-14
- CTVA — rapide, analyse du 2026-12-14
- CVNA — rapide, analyse du 2026-12-14
- FTAI — rapide, analyse du 2026-12-14
- GLP — rapide, analyse du 2026-12-14
- HESM — rapide, analyse du 2026-12-14
- NOC — rapide, analyse du 2026-12-14
- PKE — rapide, analyse du 2026-12-14
- RBLX — rapide, analyse du 2026-12-14
- TECK — rapide, analyse du 2026-12-14
- ALLFG.AS — rapide, analyse du 2026-12-15
- BIIB — rapide, analyse du 2026-12-15
- BITTI.HE — rapide, analyse du 2026-12-15
- EMEIS.PA — rapide, analyse du 2026-12-15
- ENT.L — rapide, analyse du 2026-12-15
- IT — complète, analyse du 2026-12-15
- MFC — complète, analyse du 2026-12-15
- MYCR.ST — rapide, analyse du 2026-12-15
- MZTI — rapide, analyse du 2026-12-15
- ODC — rapide, analyse du 2026-12-15
- SPG — rapide, analyse du 2026-12-15
- YUBICO.ST — rapide, analyse du 2026-12-15
- ZEAL.CO — rapide, analyse du 2026-12-15
- AAL.L — rapide, analyse du 2026-12-16
- ALNY — complète, analyse du 2026-12-16
- ALO.PA — rapide, analyse du 2026-12-16
- AMBEA.ST — rapide, analyse du 2026-12-16
- CNA.L — rapide, analyse du 2026-12-16
- EPI-A.ST — rapide, analyse du 2026-12-16
- GSK.L — rapide, analyse du 2026-12-16
- INTU — complète, analyse du 2026-12-16
- MRL.MC — rapide, analyse du 2026-12-16
- PSON.L — rapide, analyse du 2026-12-16
- TYRES.HE — rapide, analyse du 2026-12-16
- WTRG — rapide, analyse du 2026-12-16
- BE — rapide, analyse du 2026-12-17
- CVSG.L — rapide, analyse du 2026-12-17
- ERO — rapide, analyse du 2026-12-17
- FCFS — complète, analyse du 2026-12-17
- FTI — complète, analyse du 2026-12-17
- HER.MI — rapide, analyse du 2026-12-17
- JBSS — rapide, analyse du 2026-12-17
- LITE — rapide, analyse du 2026-12-17
- MGEE — rapide, analyse du 2026-12-17
- PLX.PA — rapide, analyse du 2026-12-17
- STOR-B.ST — rapide, analyse du 2026-12-17
- SYENS.BR — rapide, analyse du 2026-12-17
- ATEA.OL — rapide, analyse du 2026-12-18
- BBVA.MC — rapide, analyse du 2026-12-18
- CCC.L — rapide, analyse du 2026-12-18
- ENG.MC — rapide, analyse du 2026-12-18
- ENI.MI — rapide, analyse du 2026-12-18
- ICG.L — complète, analyse du 2026-12-18
- IPS.PA — rapide, analyse du 2026-12-18
- KALMAR.HE — complète, analyse du 2026-12-18
- MING.OL — rapide, analyse du 2026-12-18
- RATO-B.ST — rapide, analyse du 2026-12-18
- SFER.MI — rapide, analyse du 2026-12-18
- TEF.MC — rapide, analyse du 2026-12-18
- UMI.BR — rapide, analyse du 2026-12-18
- CRE.L — rapide, analyse du 2026-12-19
- DEME.BR — rapide, analyse du 2026-12-19
- DOCS.L — rapide, analyse du 2026-12-19
- FORTUM.HE — rapide, analyse du 2026-12-19
- III.L — complète, analyse du 2026-12-19
- MAU.PA — rapide, analyse du 2026-12-19
- MRP — rapide, analyse du 2026-12-19
- NK.PA — rapide, analyse du 2026-12-19
- TIETO.HE — rapide, analyse du 2026-12-19
- VAIAS.HE — complète, analyse du 2026-12-19
- WALL-B.ST — rapide, analyse du 2026-12-19
- WLY — rapide, analyse du 2026-12-19
- WPP.L — rapide, analyse du 2026-12-19
- CHTR — rapide, analyse du 2026-12-20
- CRWD — rapide, analyse du 2026-12-20
- CTPNV.AS — complète, analyse du 2026-12-20
- DLN.L — rapide, analyse du 2026-12-20
- DOM.ST — rapide, analyse du 2026-12-20
- IIIN — rapide, analyse du 2026-12-20
- IP.MI — rapide, analyse du 2026-12-20
- LIGHT.AS — rapide, analyse du 2026-12-20
- QQ.L — rapide, analyse du 2026-12-20
- RMV.L — complète, analyse du 2026-12-20
- SAAB-B.ST — rapide, analyse du 2026-12-20
- SHAW.L — rapide, analyse du 2026-12-20
- ANTO.L — rapide, analyse du 2026-12-21
- EL — rapide, analyse du 2026-12-21
- EPRO-B.ST — rapide, analyse du 2026-12-21
- FLOW.AS — rapide, analyse du 2026-12-21
- HEIA.AS — rapide, analyse du 2026-12-21
- HMSO.L — rapide, analyse du 2026-12-21
- IHP.L — complète, analyse du 2026-12-21
- KKR — complète, analyse du 2026-12-21
- PUUILO.HE — rapide, analyse du 2026-12-21
- SBNOR.OL — rapide, analyse du 2026-12-21
- TDG — rapide, analyse du 2026-12-21
- TRP — rapide, analyse du 2026-12-21
- TWEKA.AS — rapide, analyse du 2026-12-21
- WEIR.L — rapide, analyse du 2026-12-21
- BBOX.L — complète, analyse du 2026-12-22
- ELE.MC — rapide, analyse du 2026-12-22
- EPR.OL — rapide, analyse du 2026-12-22
- GLE.PA — rapide, analyse du 2026-12-22
- HLN.L — complète, analyse du 2026-12-22
- RAT.L — rapide, analyse du 2026-12-22
- SYSR.ST — rapide, analyse du 2026-12-22
- TELIA.ST — rapide, analyse du 2026-12-22
- TRE.MC — rapide, analyse du 2026-12-22
- VIG.VI — rapide, analyse du 2026-12-22
- AFRY.ST — rapide, analyse du 2026-12-23
- BALL — rapide, analyse du 2026-12-23
- CHEF — rapide, analyse du 2026-12-23
- COL.MC — complète, analyse du 2026-12-23
- DNB.OL — rapide, analyse du 2026-12-23
- GDWN.L — rapide, analyse du 2026-12-23
- HACK.ST — complète, analyse du 2026-12-23
- HUFV-A.ST — rapide, analyse du 2026-12-23
- MF.PA — rapide, analyse du 2026-12-23
- PLNW.PA — rapide, analyse du 2026-12-23
- QLT.L — rapide, analyse du 2026-12-23
- RLIA.MC — rapide, analyse du 2026-12-23
- SVS.L — rapide, analyse du 2026-12-23
- A2A.MI — rapide, analyse du 2026-12-30
- ABN.AS — rapide, analyse du 2026-12-30
- ALMB.CO — rapide, analyse du 2026-12-30
- BPT.L — rapide, analyse du 2026-12-30
- BRG.OL — rapide, analyse du 2026-12-30
- BURE.ST — rapide, analyse du 2026-12-30
- CVE — complète, analyse du 2026-12-30
- GMED — rapide, analyse du 2026-12-30
- HG — rapide, analyse du 2026-12-30
- HLMA.L — complète, analyse du 2026-12-30
- HTWS.L — rapide, analyse du 2026-12-30
- RBI.VI — rapide, analyse du 2026-12-30
- SCR.PA — rapide, analyse du 2026-12-30
- UNI.MC — rapide, analyse du 2026-12-30
- ADEA — rapide, analyse du 2026-12-31
- BELFA — rapide, analyse du 2026-12-31
- CARM.PA — rapide, analyse du 2026-12-31
- DIE.BR — complète, analyse du 2026-12-31
- DRS — rapide, analyse du 2026-12-31
- DSCV.L — rapide, analyse du 2026-12-31
- DYVOX.ST — rapide, analyse du 2026-12-31
- EXO.AS — complète, analyse du 2026-12-31
- FICO — rapide, analyse du 2026-12-31
- LRE.L — rapide, analyse du 2026-12-31
- MONY.L — rapide, analyse du 2026-12-31
- SOBO — rapide, analyse du 2026-12-31
- WBD.MI — rapide, analyse du 2026-12-31
- AKE.PA — rapide, analyse du 2027-01-01
- AKSO.OL — rapide, analyse du 2027-01-01
- BCPC — rapide, analyse du 2027-01-01
- BKE — complète, analyse du 2027-01-01
- BREE.L — rapide, analyse du 2027-01-01
- CLA-B.ST — rapide, analyse du 2027-01-01
- CRN.L — rapide, analyse du 2027-01-01
- CSV — rapide, analyse du 2027-01-01
- DRI — rapide, analyse du 2027-01-01
- FCT.MI — rapide, analyse du 2027-01-01
- NOKIA.HE — complète, analyse du 2027-01-01
- POST — rapide, analyse du 2027-01-01
- SVT.L — rapide, analyse du 2027-01-01
- USNA — rapide, analyse du 2027-01-01


# Invest Outlook — consignes pour Claude

Lire ce fichier avant toute modification. Il fait foi pour l'architecture et les conventions.

## Ce qu'est le projet

Plateforme personnelle de suivi des investissements d'Emile, sœur de Salmon Outlook (même architecture, même
charte). Pas de transactions : on suit, on comprend, on anticipe.

Objectifs :
- budget d'épargne d'environ 2 500 € par mois ; un socle régulier sur un ETF S&P 500 éligible PEA (100 à 300 €),
  le reste en sélection d'actions et, plus tard, d'autres produits (ETF, obligations, crypto) ;
- stratégie fixée sur un an, positions tenues au moins 2 ans, perspectives suivies sur 4 à 5 ans
  (résultats, objectifs, effet sur le cours) ;
- **distinguer une baisse structurelle d'une baisse passagère** : chaque fiche sépare les fondamentaux
  (ventes, objectifs, carnet, dette) du cours, avec des règles d'alerte explicites ;
- être notifié (ntfy) quand une règle se déclenche, ou qu'une publication approche.

Philosophie, comme pour le saumon : tout automatique, gratuit (aucune API payante), passages calés sur l'utile
(un passage par soir de bourse).

## Confidentialité — règle absolue

Dépôt **public** (GitHub Pages gratuit, https://emileviardotfo.github.io/Invest/). Jamais de montants détenus, prix de revient, numéros de compte ni rien
de personnel dans le code, les données ou les commits. La carte « Ma position » enregistre la saisie dans le
navigateur (localStorage) uniquement. Les clés vont dans les secrets GitHub (`NTFY_TOPIC`).

## Architecture

```
sources publiques ──> scripts/fetch_*.py ──> data/*.json ──> scripts/build_site.py ──> docs/index.html
 (Yahoo/yfinance,       (un script par source)                (embarque les données       (site + app PWA)
  BCE, Google News)                                            dans <script id="seed">)
```

- `data/universe.json` (manuel) : ce qu'on suit, par catégorie, avec éligibilité PEA. Ajouter une ligne suffit
  pour que le cours et les news arrivent au prochain passage. `"page": true` = fiche complète.
- `data/companies/<ticker>.json` (manuel pour l'instant) : fiche société — profil, thèse, diagnostic
  (signaux ok / watch / alert + règle), valorisation, CA annuel et trimestriel, objectifs, agenda.
- `data/plan.json` (manuel) : budget, piliers, règles d'alerte.
- `data/prices.json`, `data/fx.json`, `data/news.json` : générés. On corrige le script, pas le JSON.
  On ne supprime jamais l'historique collecté.
- `docs/index.html` : un seul fichier, interface en français, adresse `#/overview`, `#/co/<ticker>/<onglet>`
  (apercu, cours, activite, resultats, analyse, news, fiche), `#/news`. Recherche `/` dans tout (valeurs, chiffres, CA,
  régions, news, agenda). `sw.js` + `manifest.webmanifest` = app installable : changer `VERSION` dans `sw.js`
  quand la liste `SHELL` change.
- `.github/workflows/update.yml` : lundi-vendredi 17:41 UTC, puis commit des données.

## Pages privées (rien dans le dépôt)

- `#/portfolio` : import de l'export CSV Trade Republic (Service → Relevés de compte → Export des transactions),
  lu dans le navigateur. Seules les opérations d'investissement sont gardées (localStorage `io-tx`) ; dépenses
  carte et virements jamais conservés. Cours : pipeline, sinon `data/instruments.json` (prix de référence
  datés), sinon saisie (`io-man`). Obligations valorisées en % du nominal, converties via EUR/USD.
- `#/strategie` : budget mensuel et poches (profil offensif par défaut, `PROFILES` dans la page), règles de
  seuil (cours ou écart à la moyenne 200 jours) qui modifient le montant du mois ; garde-fou « fondamentaux » pour
  les actions (diagnostic de la fiche) ; réserve d'opportunité. Réglages dans `io-strat`, `io-reserve`.
  Hypothèse de travail : résident fiscal français ; compte-titres prioritaire, PEA alimenté à petite dose.

- `#/deploiement` : placer un capital (part immédiate globale ou par poche, reste sur 1 à 12 mois, répartition
  par poche) ; une règle de baisse déclenchée avance une tranche, une règle d'excès en repousse une partie ; échéance
  ferme. Réglages dans `io-deploy`.
- `#/indice/<id>` : fiche indice depuis `data/indices/<id>.json` (pourquoi il a monté, pourquoi il monterait /
  baisserait, historique annuel, grandes baisses, objectifs des banques, effet change). Premier : SPX.

- `#/signaux` : journal des signaux (`data/signaux.json`, rendu par `sigPage()`). Ce qu'Emile entend passer ailleurs
  (réseaux sociaux, lettres d'information) et ce que la vérification en a fait : affirmation par affirmation, verdict
  (vrai / en partie vrai / trompeur / faux / non vérifiable / écarté), le pourquoi, **le cours au jour du signal**, ce que
  ça a changé dans les fiches, et la liste à double-checker. Principe : quand une idée circule, l'écart de prix est déjà
  fait ; le journal mesure donc ce que le public croyait et à quel cours, pas ce qu'il faut acheter. Les affirmations et
  les points à vérifier sont indexés dans la recherche (`buildIndex`).
- `#/opportunites/<AAAA-MM>` : rubrique mensuelle (`data/opportunites/*.json`, la plus récente en premier) :
  thèmes (IA, cuivre, saumon…), sociétés classées « à creuser / à suivre / piège possible », poche dividendes avec
  calculette de revenu. Une tâche planifiée (le 1er du mois, 7 h 37 heure des Féroé) ajoute l'édition directement
  dans l'artifact claude.ai (clé `opportunites` du seed) : avant de republier depuis ce dépôt, récupérer les
  éditions ajoutées dans l'artifact et les enregistrer dans `data/opportunites/`, sinon elles seraient écrasées.
- `#/detenteurs/<id>` : structure de la détention depuis `data/detenteurs/<id>.json` (photo par groupe à plusieurs dates en
  barres empilées, comparateur de deux dates, achats/ventes, levier, prix de revient, vendeurs contraints). Premier :
  bitcoin. Chaque mois, ajouter le relevé River dans `snaps` sans supprimer les anciens.
- `#/detail/<secteur>/<clé>` : pages « Aller plus loin » décrites dans `details` de la fiche secteur (blocs `cards`,
  `bars`, `signed`, `points`). Bitcoin : `vendeurs`, `objectifs`.
- `#/veille/<id>` : tableau de veille depuis `data/veille/<id>.json`. Indicateurs `auto` (below / above / value sur un
  ticker du pipeline, liste `tickers` collectée par `fetch_prices.py`) ou saisis à la main avec leur date ; `alerts` =
  seuils notifiés par `check_alerts.py`. Flux ETF, liquidations, levier, Fed : pas de source gratuite fiable, saisie.
- Veille quantique (`data/veille/quantique.json`, 2026-12-12) : règles de renfort de WQTM fixées à l'avance (sous 24,30 € = zone de renfort si les jalons sont tenus, au-dessus de 36,45 € = pas de renfort ; seuils à revoir après chaque révision trimestrielle de l'indice), jalons promis par société (statut ok / watch / alert, à mettre à jour aux résultats), années de trésorerie, émissions d'actions. Les `alerts` de tous les tableaux de veille sont aussi passées à l'app (`suivi.veille` de `core.json`, carte « À regarder ») et les notifications affichent la devise de la cotation.
- Analyse d'un ETF : entrée `type: "ETF"` dans `data/analyses.json` (sans notes sur 100), détail dans `data/analyse-etf-<symbole>-<date>.md` ; `build_app.py` écarte ces entrées du fichier des entreprises. Premier : WQTM.DE.
- `scripts/fetch_onchain.py` → `data/onchain.json` : solde quotidien d'adresses bitcoin publiques listées dans
  `onchain` du fichier de veille (API ouvertes mempool.space / blockstream.info). N'ajouter une adresse que si son
  attribution est confirmée par une source citée. Sortie supérieure à `onchain_threshold` BTC = notification ; champ
  `seuil` (BTC) et `titre` propres à une entrée. Entrée `pubkey` au lieu d'`address` = sortie P2PK des débuts (pas
  d'adresse) : lue par le scripthash Esplora (SHA-256 du script, les deux ordres d'octets essayés). Depuis le 2026-12-13 :
  clés de Satoshi (bloc de genèse et bloc 9, adresse et P2PK, clés vérifiées par hachage), seuil 0,0001 BTC = signal
  d'alarme cryptographique. Elles ne couvrent pas les ~22 000 sorties de Satoshi (nœud complet ou service payant requis).
- Tuiles des fiches secteur : champ `pop` {title, unit, pts[{k,v}], note, signed?, auto:'monthly'?} = bulle avec
  mini-graphique en barres au survol ou au toucher (`bindPops`).
- Fiche secteur : graphique du cours en barres (30 jours, 1 an, 5 ans) quand une tuile a un champ `live`.
- `#/marches` (accueil) et `#/marche/<id>` : grandes catégories (`data/marches.json` = index des 19 catégories et de
  leur statut ; `data/marches/<id>.json` = insight, ETF, sociétés, panier). `scripts/fetch_market.py` collecte chaque
  valeur → `data/market.json` (performances, embarqué) et `docs/charts/<valeur>.json` (graphique de cours, chargé à la
  demande ; secours : 52 clôtures hebdomadaires embarquées). Ajouter une catégorie = créer son fichier et passer son
  statut à « pilote » ; le push relance la collecte. Top et flop = calculés parmi les sociétés de la catégorie.
  Insights et paniers : revus à la main, au plus une fois par mois. Logos : vérifiés (`docs/logos`, voir plus bas), initiales sinon.
- `#/suivi` : listes personnelles (Long terme, Court terme, Dividendes, ou créées) dans `io-lists` (navigateur
  uniquement) : valeur, date et cours d'ajout. On ajoute depuis la fiche d'une valeur ou par saisie dans la liste.
- Fiche d'une valeur (fenêtre `openChart`, lien direct `#/marche/<cat>/<valeur>`) : description française (`desc` du
  fichier de catégorie, écrite à la main), identité collectée (`data/profiles.json`, recopiée dans le fichier de
  graphique), courbe, listes de suivi. `digBtn(sujet, faits, libellé, type)` : plan d'analyse selon le type
  (`societe`, `etf`, `secteur`, sinon mouvement de marché).
- Veille des mouvements : `data/suivi.json` (tickers surveillés, `seuil` en %, `seuils` par valeur) lu par
  `check_alerts.py` ; une notification ntfy par valeur et par jour quand la variation depuis la clôture précédente
  dépasse le seuil, avec lien vers `#/marche/<catégorie>/<valeur>`. La liste est à synchroniser avec « Mon suivi ». `valo` : seuils de valorisation par valeur
  (`fpe_max`, `pe_max`, `peg_max`), une notification par mois. PER, PER prévu et PEG sont embarqués dans `market.json`
  (médiane du PER prévu par catégorie affichée dans la fiche).
- Calculs : **tout ratio comptable ou de valorisation est calculé par nous** à partir des chiffres publiés par la
  société (communiqués, rapports) et du cours ; noter la base et le détail du calcul. Yahoo ne sert qu'au cours et
  comme point de comparaison signalé : ses PER prévus se sont révélés trompeurs (Nexans 13 contre 22 calculé).
- Sources : **jamais Wikipédia** (exigence d'Emile). Sources acceptées : documents des sociétés, registres officiels
  (SEC), émetteurs d'ETF, Yahoo Finance (cours, profil rédigé d'après les documents de la société), presse.
- Catalogue élargi : `scripts/fetch_catalogue.py` → `data/catalogue.json`. S&P 500 : positions du SPDR SPY publiées
  par State Street (secteurs GICS complétés par le jeu de données GitHub). Europe : liste figée de symboles (environ
  620, grands indices nationaux) à remplacer par les positions publiées d'un ETF européen. Niveau allégé : cours,
  fiche Yahoo et graphique, pas de description française.
- Fiche détaillée (`enrichFiche`) sans appel payant : chiffres clés et comptes annuels (`data/profiles.json`, Yahoo,
  relus chaque mois ; changer `PV` dans `fetch_market.py` force la relecture) ; histoire et détention : date de
  création, ancien nom et maison mère tirés de la présentation officielle, anciens noms et immatriculation lus dans
  le registre de la SEC (valeurs américaines), principaux détenteurs institutionnels (13F), liens vers le site officiel
  et les rapports annuels ; titres de presse (`data/headlines.json`, Google Actualités) ; performance par année.
- Projet claude.ai « Investissement » : base de connaissance des analyses. `methode/01-methode-analyse.md` (plan et
  bloc « === FICHE INVEST OUTLOOK === … === FIN === »), `methode/02-sources.md`, `methode/03-profil.md`,
  `fiches/<SYMBOLE>.md` (socle factuel puis blocs FICHE, le plus récent en haut),
  `methode/04-referentiel-15-piliers.md` (socle commun : 15 piliers notés 0-5, trois notes sur 100 — qualité,
  potentiel, valorisation — et critères éliminatoires), `methode/secteurs/<secteur>.md` (couche sectorielle ;
  électrification-énergie faite), `claude/valeurs-suivies.md`,
  `claude/00-mode-emploi.md`. Quand Emile transmet un bloc FICHE : l'ajouter à `fiches/<SYMBOLE>.md` (outil Projects)
  et à `data/analyses.json`. Le prompt de `digBtn` renvoie à cette méthode et demande le bloc FICHE.
- Séries longues : les quatre saumoniers ont une fiche RÉDUITE (`docs/fiches/MOWI_OL|BAKKA_OL|SALM_OL|GSF_OL.json`) ne contenant que `tk`, `name`, `place`, `cur` et `series10`.
  Attention : `fullFiche` exige `notes` et `piliers`, donc le bloc « Dix ans de comptes » de ces quatre valeurs NE S'AFFICHE PAS encore (le message « aucune analyse complète enregistrée » apparaît à la place).
  La donnée est en place, le rendu attendra l'analyse complète ou un garde dans `fullFiche`. Marge retenue pour les quatre : EBIT opérationnel hors réévaluation de la biomasse (IAS 41),
  chacune dans sa devise de publication (Mowi en Md€, SalMar et Grieg en Md NOK, Bakkafrost en Md DKK) ; volume abattu et EBIT par kilo dans la note. Grieg ne garde que Rogaland : le Finnmark est parti avec le Canada chez Cermaq.
- Dimension demande et coût de revient : champ `demande` {note, rows[{y, org, px, vol, mb, carnet, bb, conc}]} d'une fiche, écrit le 2026-12-07 pour les dix de l'électrification.
  `org` croissance organique publiée en %, `px`/`vol` contributions prix et volume en points, `mb` marge brute en % (miroir du coût de revient), `carnet` dans l'unité des comptes, `bb` commandes sur facturation, `conc` part du débouché dominant en %.
  CONSTAT CENTRAL : **aucune des dix sociétés ne publie la décomposition prix/volume** — `px` et `vol` sont nuls partout sauf Vertiv 2022. ABB va jusqu'à regrouper prix et volume en un seul poste dans son propre pont de résultat.
  Les substituts publiés sont la marge brute, le carnet et sa couverture, le ratio commandes sur facturation, la part du débouché dominant et la répartition régionale ; les notes portent aussi le jugement sur la saturation par débouché et par région, et ce qui reste intranchable.
  Legrand ne publie AUCUN carnet (vente en flux par la distribution) et Prysmian AUCUNE marge brute (compte de résultat par nature). Vertiv a cessé de publier commandes et carnet au trimestre le 2026-02-11 : observation annuelle seulement, via le 10-K.
  Pas encore de rendu dans `docs/index.html` : la donnée est en place, le bloc d'affichage reste à écrire.
- Analyses complètes : `docs/fiches/<valeur>.json` (symbole avec `_` à la place des caractères spéciaux), chargées à
  la demande par `fullFiche` dans la fiche (environ 15 Ko chacune, hors de la page). Champs : notes {q,p,v,conf},
  piliers[{id,nom,note,conf,pour,contre}], calculs, scen12, scen5, risques, changer, faits, dates, sensibilites, liens,
  averifier, sources. Résumé et notes repris dans `data/analyses.json` (clés `n`, `verdict`) pour la future carte
  par secteur (qualité × valorisation). Même contenu en bloc FICHE dans le projet claude.ai.
- Secteur électrification : 10 analyses faites le 2026-12-06 (Schneider la plus fouillée ; les 9 autres reprises à partir des communiqués
  officiels, confiance faible restante sur innovation, risques et scénarios) ; tableau « Analyses du secteur » dans la page de catégorie (notes de `data/analyses.json`) ;
  synthèse dans `data/synthese-electrification-2026-12-06.md` et dans le projet claude.ai. Multiples calculés par nous (PER, valeur d'entreprise / résultat 2026, rendement du cash-flow : clés `per`, `ev`, `evk`, `fcf`, `cap` de `n`) ; carte qualité × valorisation `sectorMap(R)` sous le tableau (bulle = capitalisation en Md€, couleur = potentiel). Méthode disponible en trois skills du compte d'Emile : `analyse-societe`, `mise-a-jour-valeur`, `passe-secteur`. Séries longues : champ `series10` {unit, note, rows[{y, ca, mop, rn, fcf, div}]} d'une fiche `docs/fiches/<valeur>.json`, rendu en barres par `s10(F, det)` dans le bloc « Dix ans de comptes » (absent si le champ manque ; `ca`, `rn`, `fcf` dans l'unité `unit`, `mop` en %, `div` par action dans la devise). Dettes nettes d'ABB, Siemens Energy, GE Vernova et Siemens lues au bilan le 2026-12-07 (voir la section du fichier de synthèse) : Siemens tombe de 17,9 à 15,8 fois, sa note de valorisation passe à 62. Séries longues `series10` écrites le 2026-12-07 pour les dix du secteur, les trois semi-conducteurs et les quatre saumoniers. À faire : piliers innovation et risques, pépites, résumé dans la fiche Marchés et analyse complète dans la page société ; exercice 2026 de Siemens à ajouter à sa série ; voir la liste des documents restant à relever à la main dans le fichier de synthèse.
- Double contrôle : tâche planifiée chaque matin à 7 h 23 (heure des Féroé). Relit à la source primaire chaque fiche écrite
  depuis le contrôle précédent (identité, chiffres clés à 2 %, calculs refaits, notes = pondérations, cohérence entre
  docs/fiches, data/analyses.json, projet claude.ai et file). Champ `controle` {date, statut ok | corrigé | à revoir | à refaire,
  ecarts[{champ, avant, apres, source}], note} dans chaque fiche ; journal dans `data/controles/<date>.json` avec les erreurs
  récurrentes. Une fiche « à refaire » repart en « todo » dans la file.
- Classement : `data/classification_overrides.json` l'emporte sur le code SIC. Révision du 2026-12-09 : 171 reclassements
  (plateformes en ligne, agences de notation, paiements, crypto…), maillon `crypto` créé, `exclu` et `actions_par_titre` (ADR).
  Nombre d'actions : page de garde, sinon nombre dilué si l'écart dépasse 0,6 à 3 fois ; si le dilué dépasse 50 fois la page de
  garde, c'est une erreur d'échelle du dépôt et la page de garde fait foi.
- **Suivi des analyses (2026-12-15)** : `scripts/suivi.py` (appelé par `build_site.py`, donc à chaque passe et chaque soir, et par
  `fundamentals.yml` après la file) écrit `data/suivi/` : `suivi.json` (machine), `Planning des analyses.md` (simulation de la
  règle de réservation sur les 14 prochaines passes), `Avancement des analyses.md` (objectif, jour par jour, secteurs, revues),
  `Contrôles et corrections.md` (brief du double contrôle : taux d'erreur par contrôle, fiches corrigées, erreurs récurrentes,
  fiches pas encore contrôlées). Un fichier n'est réécrit que si son contenu change. Recopié tel quel dans le coffre Cerveau
  (`20 Patrimoine/Bourse/Invest Outlook/Suivi/`) par le workflow `suivi_cerveau.yml` du dépôt marches-data (toutes les heures,
  Mac éteint compris) et par la synchro du Mac. On corrige le script, jamais les fichiers.
- File : `scripts/build_queue.py --rebuild` réordonne les « todo » ; les éléments `emile` et `promotion` ne sont jamais retirés.
- Secteur santé, maillon MATÉRIEL MÉDICAL : passe du 2026-12-08. Une analyse complète (Intuitive Surgical, ISRG) et sept rapides
  (MDT, SYK, BSX, ABT, BDX, SHL.DE, EL.PA), couche sectorielle `methode/secteurs/sante.md` dans le projet claude.ai. Synthèse dans
  `data/synthese-sante-materiel-2026-12-08.md` et dans le projet (`fiches/_secteur-sante-materiel-2026-12-08.md`). Notes d'une passe
  rapide : six piliers seulement (02, 04, 05, 09, 14, 15), les trois notes sur 100 sont renormalisées sur les pondérations
  disponibles et NE se comparent PAS à celles d'une analyse complète ; chaque fiche le dit dans son champ `note_methode`.
  CONSTAT CENTRAL : **aucune société du maillon ne publie sa part récurrente** (consommables + service), pourtant désignée comme
  indicateur central par la couche santé. Seule Intuitive la rend calculable (75,8 %) parce qu'elle ventile systèmes / instruments /
  service. Laissée à null partout ailleurs : ne jamais l'estimer. Deuxième piège : les marges brutes ne sont PAS comparables entre
  elles (Abbott inclut l'amortissement des incorporels, Medtronic l'exclut, Becton Dickinson a huit points d'écart entre comptable
  et ajusté) — écrire la base à chaque fois. Siemens Healthineers est une fiche PARTIELLE : piliers 05 et 09 non notés, bilan et
  nombre d'actions non relevés (serveur de documents inaccessible), donc capitalisation, VE et rendement du cash-flow à null ; la
  carte du secteur l'exclut automatiquement (elle filtre sur `cap`). Les documents restant à relever à la main sont listés avec
  leurs adresses exactes à la fin du fichier de synthèse.
- Secteur semi-conducteurs : analyses complètes de TSMC (TSM), Broadcom (AVGO) et Amkor (AMKR) le 2026-12-07, couche sectorielle `methode/secteurs/semi-conducteurs.md` dans le projet claude.ai (chaîne de valeur en 9 maillons, concentration clients et part produite à Taïwan obligatoires à chiffrer, comparer à l'intérieur d'un maillon seulement). Les trois sont dans la catégorie `tech`. Une note de pilier ou de valorisation à `null` s'affiche « non notée » et ne casse ni le tableau ni le classement.
- Analyses conservées : résumés courts par valeur, pour ne jamais repartir de zéro. `data/analyses.json` (publics,
  embarqués, écrits par Claude) + `io-notes` (collés par l'utilisateur dans la fiche, navigateur). Le bouton
  « Creuser » de la fiche joint le dernier résumé et demande ce qui a changé. « Copier mes listes et analyses »
  (page Suivi) sert à les transmettre pour les intégrer au dépôt. Garder chaque résumé sous 1 800 caractères.
- **Historique des analyses (décision d'Emile du 2026-12-12) : on ne remplace jamais une analyse, on en ajoute une.**
  `data/analyses.json` garde toutes les entrées d'une valeur, la plus récente en dernier : `d`, `by`, `type`
  (complète | rapide | mise à jour), `cours`, `verdict`, `n` (notes), `pil` (notes des piliers à cette date), `chg`
  (**ce qui a changé depuis l'analyse précédente**, 700 caractères au plus : cours, notes, piliers, verdict, hypothèses),
  `s` (résumé). À chaque nouvelle analyse d'une valeur déjà notée : AJOUTER une entrée (ne pas modifier ni supprimer les
  anciennes), écrire `chg` (ou `depuis_la_derniere_fiche` dans la fiche, repris automatiquement), puis remplacer
  `docs/fiches/<valeur>.json`. `scripts/historique.py` (appelé par `build_site.py`, donc chaque soir et à chaque
  reconstruction) complète `type`, `cours`, `pil` et `chg` de l'entrée datée à partir de la fiche, sans jamais toucher un
  champ déjà rempli, et copie chaque version d'une fiche dans `docs/fiches/archives/<valeur>_<date>.json` (jamais
  supprimées ; non lues par le site ni par l'app). Rendu : bloc « Historique des analyses » — `histHtml(tk)` dans
  `docs/index.html` (fiche d'une valeur et onglet Analyse d'une société), `historyCard` dans `ios/…/Views/ValeurView.swift`
  (affiché dès deux analyses) : date, type, cours et variation, verdict, trois notes avec l'écart à l'analyse précédente,
  ce qui a changé, piliers modifiés, résumé dépliable. Écart entre une passe rapide et une analyse complète : signalé
  comme non comparable. Avant de refaire une analyse, relire la dernière entrée et la dernière archive : on repart de là.
- `openChart(valeur)` : graphique de cours en courbe (1M, 6M, 1A, 5A), lecture au curseur ou au doigt.
- `#/douane` : droits de douane américains depuis `data/themes/douane.json` (par pays, par produit, chronologie,
  réactions passées, attentes, effet par poche, bénéficiaires). Les lignes détenues sont repérées dans le navigateur
  (ISIN de `impacts.rows`), jamais écrites dans le dépôt. Mise à jour manuelle après chaque étape (auditions, décision).
- Bouton « Creuser » (`digBtn(sujet, faits)`) : lien `claude.ai/new?q=…` qui ouvre une recherche approfondie avec le
  contexte public de la page (jamais le portefeuille). Fonctionne aussi sur GitHub Pages. Bloc `holders` des fiches
  secteur : grands détenteurs, statut tient / plie / sous pression.
- Claude intégré : bouton « Demander à Claude » (capacité `sample` de l'artifact), qui envoie le contexte de la page,
  le portefeuille et la stratégie du navigateur. Absent sur GitHub Pages (pas de capacité), le bouton s'y masque.

- `#/secteur/<id>` : fiche secteur depuis `data/secteurs/<id>.json` (insight, données de marché — une tuile
  `live` lit le cours du pipeline —, « investir maintenant ? » pour/contre, 3 scénarios à 8 mois avec signaux à
  guetter, jauge de risque, prévisions en barres, causes, comment s'exposer). Cuivre et bitcoin pour commencer.

## Application iPhone (`ios/`, projet Xcode SwiftUI)

Décision du 2026-12-09 : app native installée depuis Xcode, PAS d'app web en ligne (la PWA `docs/app/` a été retirée le
jour même). Voir `ios/README.md` (installation, onglets, import du portefeuille).
- Onglets : News · Mes valeurs (Portefeuille déplié par défaut, performance en direct ; Suivis) · Entreprises (fichier
  par secteur, classes provisoires) · Secteurs (évolution 1M à 5A, détail par secteur).
- Données publiques : `scripts/build_app.py` (appelé à la fin de `build_site.py`, donc chaque soir) écrit
  `docs/data/app/core.json` (cours allégés en tableau — ordre documenté dans le script —, catégories, analyses, news,
  veille, fiches produits `instruments`), `search.json`, `fichier.json` (analyses + radar SEC, classes
  `leader / pepite / emergent / piege` = CRITÈRES PROVISOIRES à définir avec Emile, texte dans `CRITERES`),
  `secteurs.json` (médiane des performances par période, indice équipondéré hebdomadaire sur 3 ans, performances par
  valeur). Graphiques et analyses complètes lus à la demande dans `docs/charts/` et `docs/fiches/`. On corrige le
  script, jamais le JSON. 10 ans par secteur : pas d'historique collecté (fetch_market garde 3,5 ans hebdomadaires).
- Privé : portefeuille (export CSV Trade Republic importé dans l'app, fichier local).
  Portefeuille (dernier état, 2026-12-12) : mise en page RECOPIÉE de Trade Republic aux couleurs de la charte — nom du compte,
  valeur et variation de la période, périodes en texte 1J 1S 1M 6M YTD 1A Max (Max par défaut), courbe seule (verte en gain,
  rouge en perte) avec pointillés au point de départ, tuiles Investi / Plus-value / Revenus, sections Investissements, Fonds
  communs de placement, Crypto, Obligations (en bas) — remplacées le même jour par « Actions et ETF », « PEA », « Crypto »,
  « Obligations » ; ETF et fonds : vignette NOIRE harmonisée avec un libellé court (champ `short` de `data/instruments.json`,
  sinon déduit du nom par `Line.fundLabel`), pas de logo d'émetteur (`LineIcon`) ; logos 26 px, textes 13/11 ;
  Mode sombre (2026-12-12) : toutes les couleurs de `Theme.swift` suivent le réglage du téléphone (`Color.dyn(clair, sombre)`) :
  fond presque noir, cartes anthracite, teintes de la charte éclaircies ; vignettes « flottantes » (`.floating`, liseré clair et
  ombre) pour que logos et vignettes noires des ETF (`Color.fundTile`, anthracite en sombre) se détachent du fond.
  Courbe du portefeuille EN % AUTOUR DE 0 (2026-12-12) : gain de la période = variation de (valeur − investi), base = valeur
  au départ + versements nets ; vert au-dessus de 0, rouge en dessous ; les versements ne font plus sauter la courbe.
  Fiche produit : au doigt sur un point d'achat, prix réellement payé (Trade Republic) et clôture du jour (Yahoo) ;
  l'écart vient de l'heure d'achat et, pour la crypto, de l'écart de prix du courtier (1 à 4 % relevés sur le bitcoin).
  chaque ligne : nom, valeur, gain de la période à droite
  (calculé avec `PHPoint.parts`) ; filtre discret « Tout ⌄ » gris en haut à droite ; textes un cran plus petits partout.
  Style « plateforme » retenu le 2026-12-12 (canevas, page « Nouvelle interface »), AUX COULEURS DE LA CHARTE : lignes
  flottantes sans carte (logo carré 42 px, nom, quantité en étiquette « ×… » puis valeur, écart ▲ ▼ à droite), pastilles de
  filtre (Tout par défaut, une ou plusieurs catégories détenues ; obligations toujours en bas), sélecteur « Depuis l'achat /
  Aujourd'hui » ; Suivis en pastilles de listes + lignes resserrées (`FollowRow`) ; recherche animée en fondu
  (`SearchResults`, Entreprises et ajout à une liste) ; logos gardés en mémoire (`LogoCache`).
  Écran Portefeuille (version précédente) = proposition B retenue le 2026-12-09 (canevas claude.ai « Portefeuille — 4 propositions ») avec une COURBE :
  carte de tête (valeur en direct, plus-value latente, courbe valeur + montant investi en pointillés, périodes 1M 3M 6M 1A Départ),
  puis une carte par poche (Obligations, PEA, ETF, Crypto, Actions) dépliable, lignes avec logo, nom complet, plus-value € et %.
  Historique recalculé dans le téléphone (`Model/PortfolioHistory.swift`) : quantités du jour × clôtures Yahoo, change du jour ;
  obligations au prix payé puis à l'estimation ; lignes transférées sans prix (PEA) : prix de revient = cours au jour du transfert.
  Quand un relevé officiel de l'ancien teneur de compte donne le prix de revient d'une ligne transférée, on le reporte dans la
  colonne `amount` (négatif, `price` laissé vide) de sa ligne `FREE_RECEIPT` de `transactions-placements.csv` (dépôt privé) :
  la ligne est alors traitée comme un achat à ce coût et la mention « cours au jour du transfert » disparaît. Relevés et
  détail du calcul dans le dossier `pea/` du dépôt privé (jamais ici). `Store.syncTransactions` recharge aussi quand seuls
  des montants ont changé (signature = somme des montants et des quantités).
  Fiche produit (`Views/ProduitView.swift`, route `.product(ISIN)`) : prix moyen tracé sur la courbe, achats en points, revenus nets,
  rendement actuariel et prochain coupon pour une obligation. Logos : champ `logo` de `data/instruments.json` (sinon ticker, sinon ISIN).
  Valeurs sans fichier de graphique (sociétés du fichier, fonds) : cours et historique lus chez Yahoo depuis le téléphone
  (`Model/History.swift`) ; fonds sans symbole connu retrouvés par leur ISIN (recherche Yahoo, gardée dans le téléphone). Cours en direct : Yahoo
  `v8/finance/chart`, appelé depuis le téléphone.
- Listes de suivi communes au site et à l'app : fichier `listes.json` {updated, lists} du dépôt GitHub PRIVÉ
  `EmileviardotFO/invest-prive` (à créer par Emile), lu et écrit par l'API contents avec un jeton personnel à droits
  limités à ce dépôt (Contents : lecture et écriture), gardé dans le navigateur (`io-sync-token`) et dans le trousseau
  de l'iPhone. Dernière modification gagnante (`io-lists-updated`, ISO avec millisecondes) ; la première
  synchronisation d'un appareil fusionne (rien n'est perdu). Code : `syncLists` dans `docs/index.html`,
  `ios/…/Model/Sync.swift` et `Store.syncLists`. Le même dépôt privé recevra les transactions Trade Republic.
- News : `fetch_news.py` couvre la veille, les sociétés analysées, les actions des fiches produits (presse française
  pour les sociétés françaises, anglophone pour les autres) et `MARCHE` = un sujet par catégorie de la page Marchés
  (Google Actualités États-Unis en anglais, plus la Bourse de Paris) ; champ `cat` = catégorie (filtre de l'onglet News,
  calculé par `build_app.py` pour les sociétés), `top` = à la une ; `check_alerts.py` envoie chaque soir une
  notification ntfy récapitulant les titres à la une pas encore envoyés.
- Logos : `scripts/fetch_logos.py` (workflow `logos.yml`, le 3 du mois, à la demande, et à chaque modification de
  `data/logos_overrides.json`) prend l'icône sur le SITE OFFICIEL déclaré par la société (sinon l'icône relevée par
  Google sur ce domaine précis, jamais l'icône générique), vérifie que le domaine correspond au nom, que l'image est
  lisible et non vide, la recadre et l'écrit dans `docs/logos/<valeur>.png` ; `data/logos.json` garde le statut
  (ok / nom≠domaine / image refusée / exclu). Seuls les « ok » s'affichent (site et app), sinon les initiales. Revue
  visuelle du 2026-12-09 sur planches (999 logos) ; `logos_overrides.json` confirme les domaines écartés à tort et exclut
  contrats à terme et fonds au site de leur gérant.
- Fiche de l'app : cours 1M, 6M, 3A (hebdomadaire puis quotidien), Max (mensuel depuis la cotation : champ `mx` des
  fichiers `docs/charts/`, avec `dv` = dividendes versés par mois et `lat` = date de relecture, écrits par
  `fetch_market.py` au plus une fois par mois, `LONG_BUDGET` valeurs par passage) ; dividende calculé par nous
  (rendement 12 mois, versements par année en barres, croissance 5 ans), chiffres de la société, objectifs des analystes,
  comptes annuels, détenteurs, histoire (champ `info`, Yahoo et SEC). « Creuser avec Claude » adapte la demande à la
  classe du fichier (pépite, émergente, leader, piège) et au maillon (`Store.classContext`).
- Notes cliquables (2026-12-12) : dans la carte « Dernière analyse » de la fiche, chaque note sur 100 ouvre `NoteDetailView`
  (`Views/NoteDetailView.swift`) : pilier par pilier, points gagnés sur points possibles en barres (note × poids × 0,2, poids
  ramenés sur 100 si un pilier n'est pas noté), arguments pour et contre au toucher, écart signalé si le recalcul diffère de
  la note enregistrée, multiples et niveaux (valorisation), scénarios (potentiel), éliminatoires (qualité), piliers à confiance
  moyenne ou faible et points à vérifier. « Lire l'analyse complète » ouvre `FullAnalysisSheet` (tous les tiroirs ouverts).
  Pondérations recopiées dans `NoteKind.weights` : à modifier en même temps que le référentiel. Champ facultatif `complement`
  d'une fiche : ajout du même jour (notes inchangées), affiché sous le titre de l'analyse complète.
- Liens profonds : `investoutlook://v/<valeur>`, `secteur/<id>`, `valeurs`, `news` (à utiliser dans les notifications
  ntfy une fois l'app installée ; elles pointent encore vers le site).
- Code écrit sans pouvoir compiler (pas de Xcode dans l'environnement de Claude) : erreurs de compilation à corriger
  à partir de ce qu'Emile renvoie.

## Couverture large — étage 1 (ratios SEC, sans tokens) et étage 2 (file d'attente des analyses)

Plan décidé le 2026-12-07 : le point de vue le plus large possible, avec de vraies données. Étage 1 = calcul automatique
de nos ratios pour toutes les sociétés américaines ; étage 2 = passes Claude (01 h 13 et 04 h 47, 1 complète + 6 rapides)
qui prennent la suite de `data/queue.json`. Revue le dimanche 21 h 19 ; extension à l'Europe (ESEF) prévue le 14 décembre.

- `scripts/fundamentals_us.py` (workflow `.github/workflows/fundamentals.yml`, chaque nuit à 02:03 UTC et à la demande) :
  télécharge les fichiers en masse de la SEC (`companyfacts.zip`, `submissions.zip`, `company_tickers_exchange.json`),
  garde les déposants cotés NYSE / Nasdaq / CBOE qui déposent 10-K, 10-Q ou 20-F, lit 10 ans d'exercices et les douze
  mois glissants (dernier exercice + cumul 10-Q − même cumul un an plus tôt), calcule PER, VE/EBIT, VE/EBITDA, rendement
  du cash-flow libre, dette nette/EBITDA, marges, ROIC, croissance 1/3/5 ans, stabilité de marge, dilution, distribution ;
  financières (SIC 6000-6499) : cours/fonds propres, rentabilité des fonds propres, PER, pas de VE. Paramètres en tête du
  script (`MIN_MCAP` = 300 M$ depuis le 2026-12-10, `REF_MCAP` = 2 Md$, `MIN_ADV_SMALL` = 1 M$/jour, `MIN_YEARS` = 3,
  `YEARS` = 10). User-Agent SEC : **secret `SEC_USER_AGENT` uniquement**,
  jamais dans le code (le workflow s'arrête avec un message clair s'il manque).
  Cours : Yahoo via yfinance, clôtures seulement (quotidiennes sur 1 an, mensuelles sur 11 ans pour l'historique) ;
  actions en circulation : `dei:EntityCommonStockSharesOutstanding` (repli : actions diluées du dernier trimestre si
  absente ou < 60 % de celles-ci, cas des catégories multiples). Capitalisation et VE calculées par nous.
  Limites connues : émetteurs 20-F exclus de l'univers (ADR, ratio inconnu : on ne calcule pas leur capitalisation) ;
  Berkshire (actions A / B) à vérifier ; historique sectoriel biaisé par les survivants.
- Sorties : `data/fundamentals/us.json` (une ligne par société, montants en M$), `data/fundamentals/us_series.json`
  (séries annuelles, PER et VE/EBIT à chaque clôture d'exercice), `data/sectors.json` (par secteur et par maillon :
  médianes, historique 10 ans des médianes de PER et VE/EBIT, `prime_pe` / `prime_ev` = écart à cet historique),
  `data/fundamentals_meta.json` (balises par ordre de préférence, balises effectivement retenues, formules, contrôle des
  cinq grandes sociétés AAPL MSFT JNJ XOM JPM, alertes de ratios aberrants, journal). Non embarqués dans la page.
  On corrige le script, jamais le JSON.
- `data/classification.json` : code SIC → maillon (la plage la plus étroite l'emporte), industrie Yahoo → maillon
  (sociétés sans SIC), maillon → secteur (catégories de la page Marchés + `telecoms-medias`), `fin`, thèmes évidents.
  On compare à l'intérieur d'un maillon, jamais entre maillons. Corrections : `data/classification_overrides.json`
  (par symbole : `maillon`, `themes`), qui l'emporte toujours.
- `scripts/radar.py` → `data/radar.json` : note = 100 × qualité × décote + signaux (définitions et paramètres en tête du
  script), drapeau `piege` (haut de cycle, bénéfices en chute). Dit où regarder, ne recommande rien.
- `scripts/build_queue.py` → `data/queue.json` : `items[{symbol, name, place, pays, secteur, maillon, type complete|rapide,
  source emile|promotion|leader|radar, priority (ordre de passage, le plus petit d'abord), reason, added, status
  todo|en_cours|fait, started, done}]`. N'efface jamais une ligne ; exclut `docs/fiches/` et la passe santé du 2026-12-08 ;
  complète quand il reste moins de 120 « todo » ; reconstruit l'ordre des « todo » la première fois que le radar existe.
  Tant que l'étage 1 n'a pas tourné, la file vient du catalogue de la page Marchés (valeurs américaines, capitalisation
  Yahoo pour le seul classement). Les passes mettent `status`, `started`, `done` à jour et poussent le fichier.
- **Petites capitalisations (300 M$ à 2 Md$), décision d'Emile du 2026-12-10** : c'est là que les écarts de prix sont les
  plus fréquents (peu d'analystes), mais aussi les pièges. Règles : `petite: true` dans `us.json` ; il faut des échanges
  quotidiens moyens d'au moins 1 M$ sur 3 mois (`adv`, en M$) ; elles ne servent jamais de comparaison (médianes de
  `sectors.json` et rangs du radar = sociétés de référence ≥ 2 Md$, `n_petites` compte les autres) ; le radar les écarte
  (`exclu`) sans bénéfice net positif au moins 2 des 3 derniers exercices, sans cash-flow libre positif au moins 2 des 3,
  ou avec une dilution de plus de 3 % par an ; jamais « leader » ; dans la file, environ un tiers des lignes radar
  (`petite: true`, `SMALL_SHARE` de `build_queue.py`), quota tenu à chaque passage du workflow.
  **Fiche d'une petite capitalisation (passes de nuit et contrôle du matin)** : écrire « petite capitalisation » dans la
  fiche ; dire si la valeur est disponible chez Trade Republic (recherche du nom ou de l'ISIN sur traderepublic.com ;
  si l'on ne peut pas le vérifier, écrire « disponibilité Trade Republic : à vérifier ») ; vérifier en plus : actionnaire
  de contrôle, dépendance à un client ou à un produit, financement des 24 prochains mois, émissions d'actions récentes,
  qualité de l'auditeur et retards de dépôt à la SEC.

### Étage 1 Europe — rapports ESEF (2026-12-14)

- `scripts/fundamentals_eu.py` (job `europe` du workflow `fundamentals.yml`, chaque nuit après les États-Unis, et à la demande
  avec les entrées `europe_seule`, `limite`, `budget`) : mêmes indicateurs et mêmes formules que `fundamentals_us.py`, dont il
  réutilise `finish`, `aggregate`, `sanity`, les cours Yahoo et le classement. Sources : **filings.xbrl.org** (XBRL International,
  rapports ESEF collectés auprès des mécanismes officiels : AMF, AFM, FSMA, CONSOB, CNMV, CMVM, FI suédoise, Nasdaq Helsinki,
  Virk, Oslo Børs, OeKB, LuxSE, PAP, Athex ; Royaume-Uni via la FCA, même format, taxonomie IFRS), faits lus en xBRL-JSON
  (sans dimension) ; change **BCE** ; Yahoo pour la clôture, la devise de cotation et l'industrie des valeurs non classées.
  Pas d'adresse mail : l'en-tête User-Agent donne le lien du dépôt.
- Couverture : FR, NL, BE, IT, ES, PT, FI, SE, DK, NO, AT, LU, GB, PL, GR. **Allemagne et Irlande absentes de filings.xbrl.org,
  Suisse hors ESEF** : `data/hors_esef.json` (avec la raison pour chaque valeur classée à la main non couverte). Rapports
  déposés à la main dans `data/manuel/<SYMBOLE>/` : listés dans `hors_esef.json`, lecture automatique pas encore écrite.
- Différences avec les États-Unis : **pas de douze mois glissants** (seuls les rapports annuels sont balisés : tous les ratios
  portent sur le dernier exercice publié, `fye`) ; historique court (ESEF depuis 2020-2021, `MIN_YEARS` = 2 ; lecture d'un
  rapport sur deux, chacun donnant deux exercices, `MAX_FILINGS` = 4) ; pas de page de garde : actions = 
  `NumberOfSharesOutstanding`, sinon moyenne pondérée, contrôlées par le résultat par action (écart de plus de 2 fois = le
  BPA fait foi : erreur d'échelle vue sur Alm. Brand) ; résultat d'exploitation : `ProfitLossFromOperatingActivities`, sinon
  extension de la société reconnue par son nom (`EXT`), sinon avant impôt + charges − produits financiers. Montants en
  millions de la devise des comptes (`cur`) ; `mc`, `ca_e`, `rn_e`, `ve_e` en M€ ; `mc_usd` en M$ (seuils 300 M$ et 2 Md$
  communs, médianes « ensemble »). `fin` = maillon financier, sinon comptes de banque ou d'assurance.
- Correspondance LEI → symbole : `data/fundamentals/eu_map.json` (public : LEI et symboles seulement). D'abord le classement à
  la main (nom et pays), puis la recherche Yahoo sur le nom déposé (ressemblance des noms ≥ 0,5, place du pays). Une erreur se
  corrige à la main dans ce fichier : `"how": "manuel"` avec le bon `tk` (ou `"tk": null` pour écarter), jamais écrasé.
- Téléchargements : chaque rapport n'est lu qu'une fois (extrait compact gardé par `actions/cache`, clé `eu-facts-`) ; chaque
  nuit `DL_BUDGET_MIN` minutes au plus (8 en parallèle), dernier rapport de chaque société d'abord, puis les plus anciens ;
  `reste_a_telecharger` dans `data/fundamentals_eu_meta.json`. Les rapports pèsent souvent des dizaines de Mo : la couverture
  complète de l'historique prend plusieurs nuits.
- Classement : environ 850 valeurs européennes classées à la main le 2026-12-14 dans
  `data/classification_overrides.json` (champs `nom`, `pays`, `main`) ; les autres par l'industrie Yahoo ; le reste
  « à classer », listé dans `a_classer` de `fundamentals_eu_meta.json`.
- Sorties : `data/fundamentals/eu.json`, `eu_series.json`, `data/fundamentals_eu_meta.json` (balises retenues, `diagnostic` =
  balises candidates quand dette, résultat d'exploitation ou chiffre d'affaires manquent, `controle`, `couverture` par pays,
  `a_classer`, `alertes`), `data/hors_esef.json`. `data/sectors.json` garde `secteurs` / `maillons` (États-Unis) et reçoit
  `eu`, `ensemble` (États-Unis + Europe, mc en Md$) et `ecart_eu_us` (PER et VE/EBIT médians par maillon, écart en %).
- Radar : `scripts/radar.py` lit les deux zones et classe chaque société **contre les sociétés de sa zone** (champ `zone`,
  `mc` en M$ pour toutes). File : `build_queue.py` ajoute à chaque passage les leaders européens manquants (3 premiers du
  maillon européen en « complete », 4e à 10e en « rapide ») et le radar européen (60 lignes « todo » au plus), entrelacés au
  rythme d'une passe puis alternés par blocs de 7 avec les « todo » existants ; emile et promotion gardent leur place.
  Champs `zone: "eu"`, `pays`, `place` (Euronext Paris…).
- Actions : en plus du BPA, si ni BPA ni fonds propres, un cours / chiffre d'affaires au-delà de 100 déclenche la même
  correction d'échelle ; PER > 500 signalé. Société dont le dernier exercice lu a plus de 25 mois (`MAX_AGE_DAYS`) : écartée
  (`perimes` de la méta, raison dans `hors_esef.json`).
- **État au 2026-12-14** (premiers passages) : 809 sociétés (GB 238, SE 147, FR 104, NL 66, NO 47, ES 47, IT 36, FI 32,
  DK 28, BE 24, AT 16, PT 10, LU 7, GR 7, **PL 0** : les dépôts polonais de filings.xbrl.org s'arrêtent à 2022-2023) ;
  158 à classer ; 203 sociétés écartées pour rapport trop ancien (Kering, Prosus, UCB, Intesa… : rapports 2024-2025 absents
  de filings.xbrl.org ou illisibles) ; LVMH et Novo Nordisk encore sur l'exercice 2024 (rapport 2025 absent). Contrôle
  à la source (rapports et communiqués) : Schneider (CA 40 152 / RN 4 163 M€ 2025), LVMH (84 683 / 12 550 M€ 2024),
  Novo Nordisk (290 403 / 100 988 M DKK 2024) exacts ; ASML : CA exact (32 667 M€), résultat ESEF 10 213 M€ contre 9 609
  publié dans le communiqué, **écart normal : le rapport ESEF est en IFRS, le communiqué en US GAAP** ; Siemens hors ESEF.
  Actions retenues : Schneider 577 M (en circulation, BPA ≈ 568 M dilué), LVMH 499,7 M, Novo 4 463 M, ASML 385 M.
- Limites : yfinance `info` (industrie) refusé depuis GitHub Actions (« Invalid Crumb ») : classement automatique par
  industrie désactivé (`EU_INDUSTRY=1` pour réessayer) ; dette introuvable pour ~140 sociétés (balises propres à la
  société), lue par composantes ou par passifs financiers pour ~95 (signalé dans `alerte`) ; historique 5 à 7 exercices
  (le texte du radar dit « médiane sur 10 ans » : en Europe, c'est sur les exercices disponibles).

## Charte (reprise de Salmon Outlook)

Fond Sand `#ebe4d6`, cartes `rgba(251,247,239,.95)`, filets `#dbd0bd`. Encre propre à la plateforme :
bleu pétrole `#1d4f6e` (le vert reste au saumon). Hausse `#17754f`, baisse `#a53f1a`. Polices Inter Tight
(titres, chiffres) + Inter. Barres de préférence (y compris performances mensuelles) ; exception : le cours
lui-même en courbe. Survol = lecture du chiffre. Blocs teintés par sujet (société, devise, actualités, agenda).

## Prochaines étapes

1. Lecture automatique des communiqués AMF (open data DILA) pour mettre à jour CA, objectifs et alertes
   « objectif abaissé » sans saisie.
2. Fiches complètes pour les concurrents (Legrand, ABB, Siemens, Eaton) et un ETF S&P 500 PEA.
3. Page « Stratégie annuelle » : répartition du budget, versements mois par mois.
4. Crypto (BTC, ETH) via Yahoo.

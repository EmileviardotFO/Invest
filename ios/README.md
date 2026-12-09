# Invest Outlook — application iPhone (SwiftUI)

App native, installée depuis Xcode sur ton iPhone. Rien n'est publié sur l'App Store.

- **Données publiques** (cours, analyses, news, secteurs, fichier entreprises) : lues sur
  `https://emileviardotfo.github.io/Invest/data/app/*.json`, mises à jour chaque soir de bourse par le robot,
  gardées en cache pour le hors-ligne.
- **Portefeuille et listes** : uniquement dans le téléphone (fichier de l'app, jamais envoyé).
- **Cours en direct** du portefeuille et des valeurs suivies : Yahoo Finance, appelé depuis le téléphone, toutes les
  minutes tant que l'onglet Mes valeurs est ouvert (actions européennes souvent différées d'environ 15 minutes).

## Onglets

1. **News** — à regarder (seuils de mouvement et de valorisation), à la une, fil par jour, filtres.
2. **Mes valeurs** — Portefeuille (valeur et variation du jour en direct, courbe de la journée, groupes ETF /
   actions / PEA / crypto et obligations, dépliés par défaut) et Suivis (listes, ajout par recherche).
3. **Entreprises** — fichier par secteur : notes des analyses (qualité · potentiel · valorisation) ou du radar SEC
   (qualité · décote), classes provisoires Leaders / Émergentes / Pépites / Pièges, tri et recherche.
4. **Secteurs** — évolution sur 1, 2, 3, 6 mois, 1, 3 et 5 ans ; détail : indice du secteur, sociétés classées,
   lignes détenues et suivies repérées.

## Installer sur l'iPhone (une fois)

1. Sur le Mac : `git clone https://github.com/EmileviardotFO/invest` (ou télécharger le zip), puis ouvrir
   `ios/InvestOutlook/InvestOutlook.xcodeproj` (Xcode 16 ou plus récent).
2. Xcode → Settings → Accounts : ajouter ton identifiant Apple.
3. Cible InvestOutlook → Signing & Capabilities : choisir ton équipe (« Personal Team »). Si l'identifiant
   `fo.emileviardot.investoutlook` est refusé, en mettre un autre unique.
4. Brancher l'iPhone, l'activer dans Réglages → Confidentialité et sécurité → Mode développeur, le choisir en haut
   de Xcode, puis ▶︎ (Cmd-R).
5. Au premier lancement : Réglages → Général → VPN et gestion de l'appareil → faire confiance à ton profil.

Avec un compte Apple gratuit, l'app doit être réinstallée depuis Xcode tous les 7 jours. Avec le programme
développeur (99 $ par an), elle reste un an, et TestFlight devient possible.

## Mettre à jour le portefeuille

Trade Republic → Profil → Relevés / Export des transactions, période « depuis l'ouverture » → enregistrer le CSV
dans Fichiers → Mes valeurs → « Réimporter un export ». Une fois par mois suffit (les cours, eux, se mettent à jour
seuls ; seules les quantités viennent de l'export).

## Liens depuis les notifications

Schéma `investoutlook://` : `investoutlook://v/SU.PA` (fiche), `investoutlook://secteur/tech`,
`investoutlook://valeurs`, `investoutlook://news`.

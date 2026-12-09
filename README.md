# Invest Outlook

Suivi personnel des investissements : cours, actualités, résultats et signaux d'alerte, par catégorie.
Site statique (GitHub Pages) installable comme une app, mis à jour automatiquement chaque soir de bourse.

## Mise en route

1. Créer un dépôt public `invest` sur GitHub et y pousser ce dossier.
2. Settings → Pages → Source : branche `main`, dossier `/docs`.
3. Settings → Actions → General → Workflow permissions : « Read and write ».
4. (Option) Settings → Secrets → Actions : `NTFY_TOPIC` = un nom de sujet secret, puis s'abonner à ce sujet
   dans l'app ntfy (gratuite) pour recevoir les alertes.
5. Onglet Actions → « Mise à jour quotidienne » → Run workflow, pour le premier remplissage.

Application mobile : https://emileviardotfo.github.io/Invest/app/ — sur iPhone, l'ouvrir dans Safari → Partager → « Sur l'écran d'accueil ».

En local : `python3 scripts/build_site.py`, puis ouvrir `docs/index.html`.

Pas un conseil en investissement.

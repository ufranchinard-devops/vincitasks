# Rapport de TP – CI/CD M1

Nom(s) : Ulrich , Tarmeekan , Suliman 
Dépôt : https://github.com/ufranchinard-devops/vincitasks

## Jour 1 – Contrôle des changements et premier pipeline
- Règles de protection choisies et justification :

Ruleset `protection-main`, statut Active, appliqué à la branche par défaut (`main`).

| Règle | Risque couvert |
|---|---|
| Restrict deletions | La suppression accidentelle ou malveillante de `main`. |
| Block force pushes | La réécriture de l'historique et la perte de commits. |
| Require a pull request before merging | Un changement poussé directement, sans trace ni possibilité de relecture. |
| 1 approbation obligatoire | La fusion d'un code que personne d'autre n'a relu. |
| Require review from Code Owners | La fusion sans l'accord d'une personne responsable du code. |
| Dismiss stale pull request approvals | La fusion de commits ajoutés après une approbation, donc non relus. |
| Require conversation resolution | La fusion alors qu'une remarque de relecture n'est pas traitée. |
| Bypass list vide | Le contournement des règles, y compris par l'administrateur du dépôt. |
| Require status checks to pass (`Lint (ruff)`, `Tests (Python 3.11)`, `Tests (Python 3.12)`) | La fusion d'un code dont le style ou les tests sont en échec. |
| Require branches to be up to date | La fusion d'une branche testée sans les derniers changements de `main`. |

Au départ, je travaillais seul, avec 0 approbation. Après l'ajout du groupe, la règle passe à 1 approbation avec revue des Code Owners. Sur la ligne des workflows, `Tarmi95` est ajouté pour que mes Pull Requests puissent être approuvées. Les collaborateurs `Tarmi95` et `sulispurz` ont ensuite été ajoutés (accès en écriture) et leur revue a été demandée sur la PR #2. `Tarmi95` l'a approuvée avec le commentaire « nice », puis elle a été fusionnée.

**Mise à jour du 2026-12-02 (jour 3).** En relisant la règle R2 de la PSSI, j'ai constaté que le ruleset `protection-main` était revenu à **0 approbation**, ce qui contredit le paragraphe ci-dessus : le code pouvait être fusionné sans relecteur, seul le déploiement en production étant contrôlé. Le réglage est rétabli à **1 approbation obligatoire** avec **revue des Code Owners** (`dismiss stale reviews` reste actif). Les PR suivantes, dont celle qui contient ce texte, sont relues par un collaborateur avant fusion.

- Preuve du refus de push direct (capture) :

![Refus du push direct](captures/etape4-refus.png)

Extrait du terminal :

```text
> git push
remote: error: GH013: Repository rule violations found for refs/heads/main.
remote: Review all repository rules at https://github.com/ufranchinard-devops/vincitasks/rules?ref=refs%2Fheads%2Fmain
remote:
remote: - Changes must be made through a pull request.
remote:
To https://github.com/ufranchinard-devops/vincitasks.git
 ! [remote rejected] main -> main (push declined due to repository rule violations)
error: failed to push some refs to 'https://github.com/ufranchinard-devops/vincitasks.git'
```

- Durée du pipeline avant / après cache :

Premier pipeline (un seul job, étape 8) : 13 s pour le job, dont 8 s pour `pip install`.

Durée de `pip install` avec les deux jobs et la matrice (étapes 10 et 11) :

| Job | Sans cache | Cache, premier passage | Cache, second passage |
|---|---|---|---|
| Lint (ruff) | 3 s | 3 s (cache absent) | 3 s (cache trouvé) |
| Tests (Python 3.11) | 4 s | 4 s (cache absent) | 3 s (cache trouvé) |
| Tests (Python 3.12) | 13 s | 4 s (cache trouvé) | 2 s (cache trouvé) |

Analyse : le gain se voit surtout sur le job Python 3.12. La version de Python n'explique probablement pas tout : `lint` utilise aussi Python 3.12 et reste à 3 s, donc les 13 s relèvent sans doute en partie d'une variation entre machines. Au premier passage, le test 3.12 a réutilisé le cache créé juste avant par `lint`. Avec si peu de dépendances et une seule mesure par cas, le gain reste difficile à quantifier. Le temps de restauration du cache, compté dans l'étape `setup-python`, n'est pas inclus.

- Analyse de l'échec volontaire (étape 9) :

Le test `test_health` attendait `"ko"` au lieu de `"ok"` (`tests/test_tasks.py:4`) : `AssertionError: assert 'ok' == 'ko'`, 1 test en échec et 7 réussis. Après `git revert`, le pipeline est repassé au vert.

![Échec du test dans les logs](captures/etape9-echec.png)

Délai : l'exécution a démarré à 14:06:25 UTC et s'est terminée à 14:06:42 UTC, le résultat était donc disponible environ 17 secondes après son lancement.

Savoir vite qu'un test échoue permet de prendre rapidement les actions correctives, par exemple un retour en arrière. La cause est plus facile à trouver, car le changement est récent, et on évite de fusionner du code cassé sur lequel d'autres pourraient s'appuyer.

- Blocage d'une Pull Request en échec (étape 12) :

Avec les checks obligatoires, le bouton Merge est grisé lorsqu'un test échoue. Le job Python 3.12 apparaît annulé, car la matrice arrête par défaut les autres jobs au premier échec (`fail-fast`).

![Fusion bloquée](captures/etape12-blocage.png)

- Difficultés rencontrées :
  - Python n'était pas installé au départ.
  - La commande `source .venv/bin/activate` de l'énoncé ne fonctionne pas sous Windows.
  - Aucune clé SSH n'était configurée : le dépôt distant utilise HTTPS.
  - Le premier push a échoué (`Repository not found`) car le dépôt n'était pas encore créé sur GitHub.
  - Le commit du premier pipeline a d'abord été fait sur `main` au lieu de la branche : il a été déplacé sur `ci/premier-pipeline`.
  - Un check obligatoire mal saisi (`link` au lieu de `Lint (ruff)`) bloquait la Pull Request.

## Jour 2 – Build, versionnement et déploiement continu

### Test local et taille des images

L'image répond sur `/health` avec la version `0.0.1-local` et s'exécute avec l'UID 10001 (non root).

![Test local](captures/jour2-test-local.png)

| Image de base | Taille sur disque | Taille compressée |
|---|---|---|
| `python:3.12-slim` | 196 MB | 47,3 MB |
| `python:3.12` (complète) | 1,62 GB | 416 MB |

Sortie de `docker images vincitasks` :

```text
IMAGE              ID             DISK USAGE   CONTENT SIZE
vincitasks:full    b240bf478902       1.62GB          416MB
vincitasks:local   c32a33417641        196MB         47.3MB
```

L'image slim est environ 8 fois plus petite : elle se télécharge et se déploie plus vite, et contient moins de composants susceptibles de présenter des failles.

### Image 1.0.0

Digest : `sha256:1404758fd32622e5e730e09f2fed29e964c60aa8f03750b6a75e5d540d66e58b`

Un tag est une étiquette lisible (`1.0.0`, `latest`) qui peut être déplacée vers une autre image. Un digest est l'empreinte calculée à partir du contenu de l'image : il désigne toujours exactement la même.

### Environnements et déploiement continu

| Environnement | Règles de protection |
|---|---|
| `recette` | Aucune approbation ; branche `main` et tags `v*`. |
| `production` | Approbation obligatoire (`Tarmi95` ou `sulispurz`), Prevent self-review ; branche `main` et tags `v*`. |

Après la fusion de la PR #7, l'image a été construite puis déployée en recette, et la production a attendu une approbation. `Tarmi95` a approuvé et le déploiement en production a réussi (exécution créée à 12:41:05 UTC, production démarrée à 12:49:46 UTC, l'essentiel de l'écart étant l'attente de l'approbation).

![Attente d'approbation](captures/jour2-attente-approbation.png)

![Résumé du déploiement](captures/jour2-resume.png)

Le déploiement se fait par digest. Le test de fumée vérifie que `/health` répond avec la version attendue. Une ligne de succès affichant la réponse et le commit a été ajoutée au script (PR #9) :

![Test de fumée en recette](captures/jour2-smoke-test.png)

L'erreur `curl: (56)` correspond au premier essai, lancé avant que l'application soit prête. Le script a réessayé et le test a réussi.

### Release v1.1.0

Release publiée automatiquement après l'approbation de la production : https://github.com/ufranchinard-devops/vincitasks/releases/tag/v1.1.0

C'est un incrément **mineur** (`1.0.0` → `1.1.0`) : le champ `priorite` est une nouvelle fonctionnalité compatible avec l'existant. Il est facultatif, avec la valeur par défaut `normale`, donc les clients actuels continuent de fonctionner. Un correctif (`1.0.1`) ne concernerait qu'une correction de bogue, et un incrément majeur (`2.0.0`) un changement incompatible.

Remarque : dans notre dépôt, le champ `priorite` avait été fusionné avant le tag `v1.0.0`. Les deux versions le contiennent donc, et les changements entre ces deux tags portent sur le pipeline et la documentation.

### Retour arrière et temps de restauration

Scénario : la 1.1.0 est déclarée défectueuse, retour à la 1.0.0 avec le workflow `Rollback production` (version saisie : `1.0.0`), approuvé par `sulispurz`.

| Moment (UTC) | Événement |
|---|---|
| 10:50:34 | Lancement du workflow avec la version 1.0.0 |
| 10:52:53 | Approbation par `sulispurz`, début du déploiement |
| 10:53:09 | Test de fumée réussi : `{"status":"ok","version":"1.0.0"}` |

![Retour arrière réussi](captures/jour2-rollback.png)

Temps de restauration mesuré : **2 min 35 s** entre le lancement et le test de fumée réussi, dont 2 min 19 s d'attente d'approbation et 16 s de déploiement technique. L'image redéployée a le digest `sha256:1404758fd32622e5e730e09f2fed29e964c60aa8f03750b6a75e5d540d66e58b`, identique à celui de la 1.0.0.

Deux idées pour le réduire :
1. Notifier automatiquement les approbateurs (message dans un canal) et prévoir une astreinte, car l'attente humaine représente l'essentiel du temps.
2. Déclencher le retour arrière automatiquement quand le test de fumée ou une sonde de santé échoue après un déploiement, avec une approbation a posteriori.

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

### Partie A, étape 1 : inventaire des secrets

Commandes lancées à la racine du dépôt : `gitleaks git -v` (gitleaks 8.30.1, 24 commits analysés) et `bandit -r app wsgi.py` (bandit 1.9.4). Les valeurs des secrets ne sont volontairement pas recopiées dans ce rapport.

| Fichier et ligne | Règle | Vrai secret ou faux positif ? | Justification |
|---|---|---|---|
| `app/config.py:10` (`STORAGE_SECRET_ACCESS_KEY`) | gitleaks `generic-api-key` ; bandit `B105` | Vrai secret | Chaîne aléatoire à forte entropie affectée à une clé d'accès au stockage. La valeur est fictive dans l'exercice, mais elle est traitée comme réelle. Présente dans l'historique depuis le commit `0e316b5` (import du code de départ). |
| `app/config.py:8` (`SECRET_KEY`) | bandit `B105` (non vu par gitleaks) | Vrai secret | Clé de signature de l'application écrite en dur. Gitleaks l'ignore, car la valeur est du texte lisible, donc à faible entropie. |
| `app/config.py:9` (`STORAGE_ACCESS_KEY_ID`) | gitleaks `aws-access-token` (version 8.24.3 de l'action CI uniquement) | Identifiant de clé, secret à traiter | Cet identifiant a le format d'une clé d'accès (préfixe `AKIA`). Mon gitleaks local (8.30.1) et bandit ne le signalent pas, mais l'action GitHub (8.24.3) le détecte lors d'un scan complet : le résultat dépend de la version de l'outil. À externaliser avec les autres valeurs. |

Autres alertes bandit, qui ne sont pas des secrets :

| Fichier et ligne | Règle | Sévérité | Risque |
|---|---|---|---|
| `wsgi.py:6` | `B104` | moyenne | Écoute sur toutes les interfaces réseau. |
| `app/routes.py:71` | `B608` | moyenne | Requête SQL construite par concaténation, risque d'injection SQL. |
| `app/routes.py:79` | `B506` | moyenne | `yaml.load` non sûr, exécution possible d'objets arbitraires. |

**Les deux outils trouvent-ils les mêmes choses ?** Non.
- **gitleaks** cherche des secrets avec des règles (formats connus et entropie) et parcourt **tout l'historique Git** : il verrait aussi un secret supprimé depuis. Avec ma version locale (8.30.1), il ne signale ici qu'une seule valeur, car les deux autres sont lisibles ou ressemblent peu à une clé aléatoire ; la version 8.24.3 utilisée par l'action CI en signale deux (lignes 9 et 10).
- **bandit** est un outil d'analyse statique du code Python **actuel** : il repère les affectations de chaînes à des variables dont le nom évoque un mot de passe (`B105`), ce qui lui fait voir `SECRET_KEY`. Il détecte aussi des défauts de code qui ne sont pas des secrets (injection SQL, `yaml.load`), mais il ne lit pas l'historique.

Les deux outils sont donc complémentaires, et aucun ne suffit seul : bandit ne lit pas l'historique, et gitleaks, selon sa version, peut manquer des valeurs lisibles comme `SECRET_KEY`.

### Partie A, étape 2 : procédure de remédiation

Procédure appliquée si ces secrets étaient réels. Le dépôt étant public, tout secret commité est considéré comme compromis dès sa publication : supprimer la ligne du code ne suffit pas.

**1. Quoi faire en premier, et dans quel ordre**
1. **Révoquer et remplacer** les secrets avant de toucher au code (règle R1 de la PSSI : révocation sous 24 heures). Pour les clés de stockage, créer de nouvelles clés chez le fournisseur puis désactiver les anciennes. Pour `SECRET_KEY`, en générer une nouvelle, ce qui invalide aussi les sessions et jetons déjà signés.
2. **Prévenir** les personnes concernées (voir ci-dessous).
3. **Vérifier l'absence d'usage frauduleux** (voir ci-dessous).
4. **Corriger le code** : externaliser les valeurs dans des variables d'environnement et dans les secrets de l'environnement.
5. **Empêcher la récidive** : gitleaks dans le pipeline, hook pre-commit et protection au push.
6. **Décider du sort de l'historique Git** (voir ci-dessous).

**2. Qui prévenir**
- Le RSSI, qui valide la réponse à l'incident.
- Le propriétaire du service de stockage, qui effectue la rotation des clés.
- L'équipe de développement, qui doit mettre à jour ses variables et ses copies locales.
- Le DPO, si des données personnelles ont pu être exposées (notification possible à la CNIL sous 72 heures).

**3. Vérifier qu'aucun usage frauduleux n'a eu lieu**
- Consulter les journaux d'audit du fournisseur pour ces clés, depuis le commit `0e316b5` (30/11/2026, 11:05 UTC) jusqu'à la révocation : adresses IP, régions et horaires inhabituels, objets lus, créés ou supprimés.
- Surveiller la facturation (pic de consommation anormal).
- Pour `SECRET_KEY`, rechercher des connexions ou des sessions suspectes.
- Le dépôt étant public, on suppose que les secrets ont été lus : l'absence de trace dans les journaux n'est donc qu'une preuve partielle.

**4. Faut-il réécrire l'historique Git ?**

| | Détail |
|---|---|
| Avantages | Retire les secrets de tous les commits, les scanners ne les signalent plus, et on limite les futurs clones qui les contiendraient. |
| Risques | Tous les identifiants de commit changent : les tags `v1.0.0` et `v1.1.0`, les Pull Requests et les images liées à un commit sont rompus. Il faut un push forcé, que la règle de protection de `main` interdit. Chaque collaborateur doit recloner le dépôt. On perd aussi de la traçabilité (règle R10 sur la conservation des preuves). |
| Ce que cela ne résout pas | Les copies déjà faites (clones, forks, caches). Surtout, un secret encore valide reste exploitable : seule la révocation supprime le risque. |

Position retenue : révoquer d'abord, puis ne réécrire l'historique que si une donnée non révocable a été exposée. Dans le cas contraire, on conserve l'historique et on liste dans `.gitleaksignore` les empreintes des secrets révoqués, avec la date de révocation.

Point propre à ce projet : le `Dockerfile` copie le dossier `app`, donc les images publiques `1.0.0` et `1.1.0` publiées sur GHCR contiennent aussi ces valeurs. Elles doivent être retirées ou reconstruites après correction.

### Partie A, étape 3 : externaliser les secrets

- **Code :** dans `app/config.py`, les trois valeurs écrites en dur (`SECRET_KEY`, `STORAGE_ACCESS_KEY_ID`, `STORAGE_SECRET_ACCESS_KEY`) sont remplacées par `os.environ.get("NOM", "")`. Les 8 tests passent toujours.
- **Stockage du secret :** une nouvelle valeur aléatoire de `SECRET_KEY` (générée avec le module `secrets` de Python) est enregistrée comme **secret de l'environnement `production`** (Settings › Environments › production). Elle n'existe pas au niveau du dépôt : seuls les jobs qui déclarent `environment: production`, donc après approbation, peuvent la lire. La valeur n'apparaît ni dans le code, ni dans ce rapport.
- **Transmission au conteneur :** `scripts/deploy.sh` lance le conteneur avec `-e SECRET_KEY` (sans valeur : Docker recopie la variable de l'environnement du job). Les jobs `deploy-recette`, `deploy-production` et le workflow `rollback.yml` fournissent la variable avec `env: SECRET_KEY: ${{ secrets.SECRET_KEY }}` sur l'étape de déploiement uniquement, pour limiter son exposition. En recette, aucun secret n'existe : la variable est vide.
- **Preuve :** après la fusion de la PR #14, la recette puis la production se sont déployées avec succès, la production après approbation de `sulispurz`. GitHub masque la valeur dans les journaux, donc on constate que le déploiement réussit mais pas la valeur reçue par le conteneur.
- **Limites :** la clé de l'ancien code reste dans l'historique Git et dans les images `1.0.0` et `1.1.0` : elle doit être considérée comme compromise et ne plus être utilisée. Les clés de stockage (`STORAGE_*`) ne sont pas encore fournies au conteneur, car l'application ne les utilise pas.

### Partie A, étape 4 : gitleaks en CI et en pre-commit

**Workflow `security.yml`.** Il contient le job `secrets` (gitleaks avec `fetch-depth: 0`), déclenché sur `push` et `pull_request` vers `main`, ainsi qu'à la demande (`workflow_dispatch`). Il applique `permissions: {}` au niveau du workflow, puis `contents: read` et `pull-requests: read` au seul job.

**Le job échoue-t-il alors que les secrets ont été retirés ?** Cela dépend de ce qui est analysé :
- Sur une **Pull Request** et sur un **push** vers `main`, le job a **réussi**. Le journal montre que l'action ne scanne que les commits de l'événement (`1 commits scanned`, `no leaks found`) : l'ancien commit `0e316b5` n'est pas examiné.
- Sur un **lancement manuel** (scan de tout l'historique), le job a **échoué** : `31 commits scanned`, `leaks found: 2`, dans `app/config.py` aux lignes 10 (`generic-api-key`) et 9 (`aws-access-token`), commit `0e316b5`.

Les secrets ont été retirés du code actuel, mais ils restent dans l'historique Git, que le scan complet lit. Supprimer une valeur d'un fichier ne l'enlève donc pas du dépôt : seule la révocation supprime le risque.

**Fichier `.gitleaksignore`.** Il liste les deux empreintes (champ `Fingerprint`) des valeurs fictives de l'exercice, traitées comme révoquées le 2026-12-02, avec un commentaire daté. Après son ajout, un scan complet local (`gitleaks git`, 31 commits) donne `no leaks found`. Ce fichier ne doit contenir que des secrets réellement révoqués, jamais un secret encore valide.

**Hook pre-commit.** `.pre-commit-config.yaml` exécute gitleaks sur les fichiers indexés avant chaque commit, après `pre-commit install`. Avec le dépôt officiel `gitleaks/gitleaks`, le hook échouait sous Windows : pre-commit compile l'outil lui-même et Windows bloque l'exécutable (`WinError 4551`, stratégie de contrôle d'application). Le commit était refusé pour une raison technique, pas à cause du secret. J'ai donc utilisé un hook local qui appelle le gitleaks installé sur la machine (`entry: gitleaks git --pre-commit --staged --redact -v`, `language: system`). Limite : chaque développeur doit avoir gitleaks installé.

**Preuve du refus.** Un fichier contenant un faux jeton `ghp_` suivi de 36 caractères aléatoires est refusé au commit : règle `github-pat`, fichier `faux-jeton.txt`, `leaks found: 1`. Le fichier n'a jamais été commité ni poussé.

![Commit refusé par le hook pre-commit](captures/jour3-precommit-refus.png)

**Protection côté GitHub.** Secret scanning et Push protection sont activés sur le dépôt (Settings › Code security) : GitHub bloque aussi un push contenant un secret reconnu.

### Partie A, étape 5 : durcir les workflows

**Mesures appliquées** à `ci.yml`, `cd.yml`, `rollback.yml` et `security.yml` :
- `permissions: {}` au niveau du workflow, puis uniquement les droits nécessaires par job (`contents: read` pour lint et tests ; `contents: read` et `packages: write` pour la construction de l'image ; `contents: write` pour la seule release ; `packages: read` pour le retour arrière).
- `persist-credentials: false` sur chaque `actions/checkout`, pour ne pas laisser le jeton dans la configuration Git du poste d'exécution.
- Actions `actions/checkout` et `actions/setup-python` épinglées par **SHA de commit** (avec le numéro de version en commentaire) au lieu d'un tag, qui peut être déplacé.
- Aucune expression `${{ github.event... }}` dans un bloc `run:` : les valeurs passent par `env:`, ce qui évite l'injection de commande (par exemple l'entrée `version` du retour arrière).
- `SECRET_KEY` est transmis au conteneur par `-e SECRET_KEY` (valeur lue dans l'environnement du job), et jamais écrit dans un fichier ou dans le journal : GitHub masque sa valeur.

**Preuve.** Après la fusion, le pipeline CD a fonctionné avec ces permissions réduites : le déploiement en production a été approuvé par `sulispurz` (exécution 46894018726) et s'est terminé correctement.

**Limites.**
- Seules `checkout` et `setup-python` sont épinglées par SHA. Les actions `docker/*`, `actions/upload-artifact` et `gitleaks/gitleaks-action` restent référencées par tag : un tag déplacé pourrait y exécuter du code modifié.
- `rollback.yml` a été durci mais n'a pas été relancé après cette modification.
- Les clés `STORAGE_*` ne sont pas transmises au conteneur : l'application ne les utilise pas pour l'instant.

### Partie A, étape 6 : Dependabot

**Fichier `.github/dependabot.yml`** : trois écosystèmes surveillés, `pip`, `github-actions` et `docker`, chacun avec `directory: "/"` et une vérification hebdomadaire.

**Résultat.** Dependabot a ouvert **11 Pull Requests** en quelques minutes (#22 à #32). Aucune n'a été fusionnée.

| PR | Mise à jour | Écosystème | CI |
|---|---|---|---|
| #22 | image `python:3.12-slim` vers `3.15-slim` | docker | réussie |
| #23 | `docker/login-action` 3 vers 4 | github-actions | réussie |
| #24 | `actions/checkout` 4.4.0 vers 7.0.1 | github-actions | réussie |
| #25 | `actions/upload-artifact` 4 vers 7 | github-actions | réussie |
| #26 | `docker/metadata-action` 5 vers 6 | github-actions | réussie |
| #27 | `flask` 3.0.3 vers 3.1.3 | pip | **échec (Lint)** |
| #28 | `docker/build-push-action` 6 vers 7 | github-actions | réussie |
| #29 | `requests` 2.31.0 vers 2.34.2 | pip | réussie |
| #30 | `werkzeug` 3.0.3 vers 3.1.9 | pip | réussie |
| #31 | `jinja2` 3.1.4 vers 3.1.6 | pip | réussie |
| #32 | `pyyaml` 6.0.2 vers 6.0.4 | pip | réussie |

**Cas de la PR #27 (conflit de dépendances).** L'installation échoue avec `ResolutionImpossible` : Flask 3.1.3 exige Werkzeug 3.1 ou plus, alors que `requirements.txt` fixe `Werkzeug==3.0.3`. Dependabot met à jour un paquet à la fois, donc cette PR est incompatible seule ; elle doit être traitée avec la #30 (Werkzeug 3.1.9). La CI a donc bloqué une mise à jour cassante avant `main`.

**Autres constats.**
- La PR #24 met à jour une action épinglée par SHA : Dependabot lit le commentaire de version, ce qui rend l'épinglage maintenable.
- Plusieurs PR sont des changements de version majeure (Python 3.12 vers 3.15, actions 4 vers 7) : on les teste avant de fusionner, sans les accepter à l'aveugle.

### Partie B, étape 7 : pipeline de sécurité

`security.yml` contient cinq jobs en parallèle, déclenchés sur `push` et `pull_request` vers `main`, chaque lundi à 6 h (`cron: "0 6 * * 1"`) et à la demande :

| Job | Outil | Bloquant | Règle PSSI |
|---|---|---|---|
| `secrets` | gitleaks | oui | R1 |
| `sast` | Semgrep (`p/python`, `p/owasp-top-ten`), rapport SARIF envoyé à Code scanning | non | R4 |
| `bandit` | Bandit, sévérité moyenne et plus | oui | R4 |
| `sca` | pip-audit puis Trivy `fs` (HIGH, CRITICAL, correctif disponible) | oui | R3 |
| `image` | build, SBOM CycloneDX (conservé 90 jours), scan Trivy de l'image | oui | R3, R5, R6, R10 |

Les droits suivent le moindre privilège (R7) : `permissions: {}` puis `contents: read` par job, plus `security-events: write` pour `sast` seul.

### Partie B, étape 8 : résultats sur le code actuel

Premier lancement (PR #34, exécution 46903920697) : `secrets` et `sast` réussissent, **`bandit`, `sca` et `image` échouent**, comme attendu.

**Bandit (3 alertes de sévérité moyenne, bloquantes)**

| Règle | Fichier | Sévérité | Problème |
|---|---|---|---|
| B104 | `wsgi.py:6` | moyenne | écoute sur `0.0.0.0` avec `debug=True` |
| B608 | `app/routes.py:71` | moyenne (confiance faible) | requête SQL construite par concaténation : injection SQL possible |
| B506 | `app/routes.py:79` | moyenne (confiance haute) | `yaml.load` avec `yaml.Loader` : exécution d'objets arbitraires |

**pip-audit (25 lignes, 14 identifiants distincts, 4 paquets, correctif disponible partout)**

| Paquet | Version | Identifiants | Correctif |
|---|---|---|---|
| flask | 3.0.3 | PYSEC-2026-2151 | 3.1.3 |
| werkzeug | 3.0.3 | PYSEC-2026-1860, 2045, 3417 / 2046 / 2044 / 2320 / 4312 | de 3.0.6 à 3.1.9 |
| jinja2 | 3.1.4 | PYSEC-2026-1471, 1472, 1475 | 3.1.5 et 3.1.6 |
| requests | 2.31.0 | PYSEC-2026-1872, 1873, 2275 | de 2.32.0 à 2.33.0 |

pip-audit ne donne pas de sévérité. Il échoue avant l'étape Trivy `fs` du même job : celle-ci n'a donc pas été exécutée, ce qui est une limite de ce découpage.

**Trivy sur l'image (bloquant)** : 1 vulnérabilité de sévérité HIGH, `CVE-2026-124851` dans `libzstd1` (image de base Debian), version installée 1.5.7+dfsg-1, corrigée en 1.5.7+dfsg-1+deb13u1. Les paquets Python de l'image ne sont pas signalés.

**Semgrep** (non bloquant) : le rapport SARIF est envoyé à l'onglet Security › Code scanning, qui affiche **15 alertes ouvertes** (2 erreurs, 13 avertissements) :

| Sévérité | Règle | Fichier |
|---|---|---|
| erreur | `avoid-pyyaml-load` | `app/routes.py:79` |
| erreur | `tainted-sql-string` | `app/routes.py:71` |
| avertissement | `avoid_app_run_with_bad_host` | `wsgi.py:6` |
| avertissement (9) | `github-actions-mutable-action-tag` (action référencée par un tag modifiable) | `cd.yml` (6), `ci.yml`, `rollback.yml`, `security.yml` |
| avertissement (3) | `dependabot-missing-cooldown` | `.github/dependabot.yml` |

Les trois premières alertes recoupent celles de Bandit (B506, B608, B104) : les deux outils voient les mêmes failles de code. Les alertes sur les actions et sur Dependabot sont propres à Semgrep, qui analyse aussi les fichiers de workflow.

**SBOM** : le job `image` archive `sbom-cyclonedx` (format CycloneDX, conservé 90 jours, soit jusqu'au 2027-03-02), conformément aux règles R6 et R10.

**Lancement manuel sur `main`** (exécution 46907178655) : `secrets` et `sast` réussissent ; `bandit`, `sca` et `image` échouent, avec les problèmes listés ci-dessus.

**Lien avec Dependabot (étape 6)** : ses PR proposent justement les corrections des paquets signalés (Flask 3.1.3, Werkzeug 3.1.9, Jinja2 3.1.6, requests 2.34.2).

**Contrôles obligatoires.** Les checks `secrets`, `bandit`, `sca` et `image` ont été ajoutés aux status checks requis de `main` après la fusion de la PR #34 (sinon elle se bloquait elle-même). Dès lors, aucune PR ne pouvait être fusionnée tant que ces problèmes restaient présents, y compris une PR de documentation.

**Corrections apportées** (une seule PR, qui devait elle-même passer les 7 checks) :

| Problème | Correction |
|---|---|
| B506 / `avoid-pyyaml-load`, `app/routes.py:79` | `yaml.safe_load` à la place de `yaml.load` avec `yaml.Loader` |
| B608 / `tainted-sql-string`, `app/routes.py:71` | requête paramétrée `LIKE ?` : la saisie n'est plus concaténée au SQL |
| B104 / `avoid_app_run_with_bad_host`, `wsgi.py:6` | écoute sur `127.0.0.1` et `debug=True` retiré (le conteneur utilise gunicorn, donc il n'est pas touché) |
| pip-audit, 14 identifiants | Flask 3.1.3, Werkzeug 3.1.9, Jinja2 3.1.6, requests 2.34.2 (les versions proposées par Dependabot) |
| Trivy, `CVE-2026-124851` (`libzstd1`) | `apt-get upgrade` dans l'image finale, avant le passage à l'utilisateur non-root |

Vérification locale avant envoi : 8 tests réussis, `ruff` sans erreur, Bandit sans alerte, pip-audit « No known vulnerabilities found ». Le correctif de l'image n'a pas pu être testé en local ; c'est le job `image` de la CI qui le confirme.

### Partie C, étape 9 : corriger le code, avec tests de non-régression

Méthode : les tests de `tests/test_security.py` ont été écrits **avant** la correction, puis exécutés contre l'ancien code (celui d'avant la PR #35, remis temporairement dans l'arbre de travail), puis contre le code corrigé.

| Faille | Test de non-régression | Ancien code | Code corrigé |
|---|---|---|---|
| Injection SQL (`/tasks/search`) | `?q=' OR '1'='1` ne renvoie aucune tâche | **échec** (toutes les tâches renvoyées) | réussite |
| Désérialisation YAML (`/tasks/import`) | `!!python/object/apply:os.system` refusé avec un code 400 | **échec** | réussite |
| Serveur de développement (`wsgi.py`) | pas de `debug=True`, pas d'écoute sur `0.0.0.0` | **échec** | réussite |
| Fonctionnement normal (recherche, import valide) | 2 tests de contrôle | réussite | réussite |

Sur l'ancien code : `3 failed, 2 passed`. La sortie contenait le mot `test` : la commande `echo test` du YAML malveillant a réellement été **exécutée** par le serveur, ce qui prouve l'exécution de code à distance. Sur le code corrigé : `13 passed` (5 nouveaux tests et les 8 existants).

Corrections : requête SQL paramétrée (`LIKE ?`) ; `yaml.safe_load` avec réponse 400 si le document est invalide ou n'est pas une liste ; `wsgi.py` écoute sur `127.0.0.1` sans mode debug (le conteneur utilise gunicorn, donc il n'est pas concerné). Le test YAML a imposé un vrai correctif au-delà de `safe_load` : sans gestion de l'erreur, la réponse était un code 500 et non 400.

### Partie C, étape 10 : mettre à jour les dépendances

Faite dans la PR #35 : Flask 3.1.3, Werkzeug 3.1.9, Jinja2 3.1.6, requests 2.34.2, versions identiques à celles proposées par Dependabot. Les tests passent et `pip-audit -r requirements.txt` répond `No known vulnerabilities found`. Les PR Dependabot correspondantes (#27, #29, #30, #31) ont été fermées comme sans objet ; sept autres restent ouvertes volontairement (sauts de version majeure à tester).

### Partie C, étape 11 : exception documentée

Aucune vulnérabilité sans correctif ne subsiste : toutes celles qui en avaient un ont été corrigées. `.trivyignore` ne contient donc qu'une **exception fictive** (`CVE-2099-0001`, identifiant inexistant) qui montre le format imposé par la règle R8 : identifiant, justification, validé par (« RSSI (fictif) »), date d'ajout et expiration à 30 jours (`exp:2027-01-01`, que Trivy applique lui-même). Limite : rien n'impose que la validation vienne réellement du RSSI, et `.gitleaksignore` n'a pas de mécanisme d'expiration.

### Partie C, étape 12 : matrice de conformité PSSI

| Règle | Contrôle automatisé | Où dans le pipeline | Preuve produite | Limite ou risque résiduel |
|---|---|---|---|---|
| R1 : aucun secret dans le code ni l'historique | gitleaks sur tout l'historique ; hook pre-commit ; secret scanning et push protection GitHub | `security.yml` job `secrets` ; poste du développeur | échec du scan complet (2 fuites, commit `0e316b5`) ; capture du refus pre-commit | **Les valeurs restent dans l'historique** (non réécrit) et sont masquées par `.gitleaksignore` : seule la révocation protège. Sur PR, seuls les commits de l'événement sont scannés. Le délai de 24 h de révocation est une procédure humaine, non contrôlée. Le hook exige gitleaks installé. |
| R2 : revue par une autre personne, approbation tracée | environnements `recette` et `production` avec relecteurs obligatoires et auto-approbation interdite ; ruleset `protection-main` (PR obligatoire) | `cd.yml` (jobs de déploiement) | capture de l'attente d'approbation ; production approuvée par `sulispurz` (exécution 46894018726) | Le ruleset exigeait **0 approbation** jusqu'au 2026-12-02 : seul le déploiement en production était relu. Il exige désormais **1 approbation** et la revue des Code Owners, donc aucun code n'est fusionné sans relecteur distinct de l'auteur (la relecture apparaît dans l'historique de chaque PR). Limites : avec trois personnes, un relecteur peut approuver sans lire en détail ; `CODEOWNERS` ne protège pas contre un administrateur qui modifie le ruleset (liste de contournement vide, mais le réglage reste modifiable). |
| R3 : aucune vulnérabilité haute ou critique avec correctif | pip-audit ; Trivy `fs` ; Trivy sur l'image (HIGH, CRITICAL, `ignore-unfixed`) ; Dependabot | `security.yml` jobs `sca` et `image` ; `dependabot.yml` | run en échec (14 identifiants, `CVE-2026-124851`) puis run vert | `ignore-unfixed` laisse passer ce qui n'a pas de correctif (à justifier dans `.trivyignore`). Pas de nouveau scan d'une image déjà publiée : une CVE publiée plus tard n'est vue qu'à la prochaine exécution (hebdomadaire). |
| R4 : analyse de code à chaque modification, moyenne et plus bloquantes | Bandit (bloquant, moyenne et plus) ; Semgrep (rapport) | `security.yml` jobs `bandit` et `sast`, à chaque PR et push | sortie Bandit (3 alertes) ; 15 alertes dans Code scanning | **Semgrep n'est pas bloquant** : seule Bandit applique la règle. 12 avertissements Semgrep restent (actions par tag, cooldown Dependabot). Proposition : rendre Semgrep bloquant sur les erreurs. |
| R5 : image de base minimale, non root, analysée avant publication | `python:3.12-slim` ; `USER appuser` (UID 10001) ; scan Trivy de l'image | `Dockerfile` ; `security.yml` job `image` | job `image` vert ; image de 196 Mo contre 1,62 Go (jour 2) | Le scan tourne sur les PR, **pas dans `cd.yml`** juste avant la publication : le contrôle est indirect, via les checks requis de `main`. Proposition : ajouter un scan Trivy dans `cd.yml` avant `docker push`. |
| R6 : SBOM pour chaque version livrée | Trivy au format CycloneDX | `security.yml` job `image` | artefact `sbom-cyclonedx` (CycloneDX, conservé 90 jours) | Le SBOM décrit l'image construite pour le scan, **pas l'image publiée** (digest) ni jointe à la release. Proposition : le générer sur le digest publié et l'ajouter à la release. |
| R7 : moindre privilège, secrets en coffre | `permissions: {}` puis droits par job ; `persist-credentials: false` ; secrets d'environnement GitHub | tous les workflows | workflows durcis (étape 5) ; `SECRET_KEY` dans l'environnement `production` | Pas de coffre dédié (Vault, gestionnaire cloud) : les secrets sont dans GitHub. Plusieurs actions restent référencées par tag (`docker/*`, `gitleaks-action`). |
| R8 : dérogation justifiée, validée, 30 jours maximum | `.trivyignore` (avec `exp:`) ; `.gitleaksignore` daté | racine du dépôt | fichiers versionnés, exception fictive documentée | Aucun contrôle automatique de la validation par le RSSI, ni de la limite de 30 jours dans `.gitleaksignore`. |
| R9 : tests de sécurité dynamiques en recette | OWASP ZAP (baseline) sur l'application construite, règles dans `zap-rules.tsv`, test de non-régression des en-têtes | `dast.yml`, déclenché à la fin du CD réussi | run `47091479347` ; rapport JSON `captures/zap-rapport-run1.json`, HTML dans l'artefact du run | **Le scan se lance après la production** : `workflow_run` attend la fin de tout le CD. Il ne bloque donc pas une mise en production. Proposition : un job ZAP dans `cd.yml`, entre la recette et la production. Le premier scan a eu lieu sur le code déjà corrigé. |
| R10 : journaux et preuves conservés 90 jours | rétention des artefacts à 90 jours (SBOM) | `security.yml` job `image` ; réglage du dépôt pour les journaux | artefacts `sbom-cyclonedx` et `gitleaks-results.sarif` (expiration au 2027-03-02) | La durée de conservation des **journaux** dépend du réglage GitHub du dépôt, non vérifié ni imposé par le pipeline. Proposition : contrôler ce réglage et exporter les preuves vers un stockage dédié. |

Bonus (CodeQL, signature cosign, règle Semgrep personnalisée) : réalisés, voir « Partie C, bonus ». La règle R9 est couverte depuis le jour 4 (voir plus bas), avec la limite indiquée ci-dessus.

### Partie C, bonus

**1. Règle Semgrep personnalisée (`debug=True`).** Le dossier `semgrep-rules/` contient la règle `vincitasks-flask-debug-true` (motif `$APP.run(..., debug=True, ...)`, sévérité erreur) et son fichier de test annoté (`# ruleid:` pour le cas interdit, `# ok:` pour deux cas autorisés). Le job `sast` exécute `semgrep --test semgrep-rules`, puis le scan avec cette règle en plus de `p/python` et `p/owasp-top-ten`.
- Sur l'**ancien** `wsgi.py` (`app.run(host="0.0.0.0", port=8000, debug=True)`) : 1 alerte.
- Sur le code **actuel** : 0 alerte. Le test intégré passe (`1/1: All tests passed`).

**2. Job CodeQL** (`github/codeql-action/init` et `analyze`, version 3, `queries: security-extended`, langage Python, non bloquant). Comparaison avec Semgrep :

| | Semgrep | CodeQL |
|---|---|---|
| Portée | code Python, fichiers de workflow, `dependabot.yml` | code Python uniquement (dans cette configuration) |
| Alertes sur le code actuel | 12 avertissements, **tous dans les workflows et `dependabot.yml`** (actions par tag modifiable, cooldown Dependabot) | **0 alerte** sur `app/` et `wsgi.py` |
| `debug=True` | détecté par la règle personnalisée | détecté aussi, par la règle native `py/flask-debug` (sévérité haute) |

CodeQL a signalé de lui-même le fichier de test de la règle Semgrep (`semgrep-rules/no-debug-true.py`, ligne 6), qui contient volontairement `debug=True` : c'est un faux positif sans danger, mais il confirme que les deux outils voient la même faille. Le dossier est exclu de l'analyse par `.github/codeql/codeql-config.yml`. **Limites :** je n'ai pas lancé CodeQL sur l'ancien code (injection SQL, YAML), donc je ne peux pas comparer leur couverture sur les failles corrigées ; les deux outils ne remplacent pas Bandit, qui reste le seul bloquant.

**3. Signature de l'image avec cosign (sans clé, OIDC).** Dans `cd.yml`, le job `image` reçoit `id-token: write`, installe cosign (action épinglée par SHA) et signe l'image **par son digest**. Les jobs `deploy-recette` et `deploy-production` vérifient la signature avant tout déploiement : l'émetteur doit être `token.actions.githubusercontent.com` et l'identité le workflow `cd.yml` de ce dépôt sur `main` ou sur un tag `v*`. Une image non signée, ou signée par un autre workflow, est refusée.
- **Limite 1 (levée) :** cette étape ne pouvait s'exécuter qu'après fusion. Preuve : dans le CD `47087285408` (fusion de la PR #38), le job « Construire et publier l'image » (avec signature) et le job « Déployer en recette » (étape « Vérifier la signature de l'image », puis déploiement et test de fumée) sont verts ; la production a été annulée sans approbation.
- **Limite 2 :** `rollback.yml` n'a **pas** été modifié, car les images 1.0.0 et 1.1.0 ne sont pas signées : une vérification les ferait échouer. Un retour arrière ne contrôle donc pas la signature.

## Jour 4 – DAST, non-régression, performance du pipeline

### Étape 1 : DAST avec OWASP ZAP

`zap-rules.tsv` est à la racine (séparateurs : vraies tabulations, vérifié). `.github/workflows/dast.yml` se déclenche après le CD (`workflow_run`, `types: [completed]`) et à la main (`workflow_dispatch`) ; le job ne s'exécute que si le CD a réussi. Il construit l'image, la démarre sur le runner (recette simulée), crée une tâche de test, lance `zap-baseline.py` sur `/tasks`, puis archive `zap-rapport.html` et `zap-rapport.json` (`if: always()`, 90 jours). Le workflow n'extrait pas le code du `workflow_run` (finding Semgrep, voir étape 6) : le CD ne se déclenche que sur `main` ou un tag, jamais sur une PR.

Premier scan : run `47091479347`, réussi (rapport JSON dans `captures/zap-rapport-run1.json`, HTML dans l'artefact du run). Il a eu lieu sur le code **déjà corrigé** (étape 2), car `dast.yml` ne pouvait tourner qu'une fois fusionné dans `main`. Je n'ai donc pas de rapport « avant correction ».

| Règle | Alerte | Niveau | Décision | Justification (PSSI) |
|---|---|---|---|---|
| 10055 | CSP : directive sans repli | Moyen | WARN | `default-src 'none'` bloque déjà tout par défaut ; l'alerte vise des directives (`frame-ancestors`, `form-action`) sans objet pour une API JSON. Suivi sans blocage |
| 90004 | `Cross-Origin-Resource-Policy` absent | Faible | WARN | Durcissement utile (R9), à ajouter plus tard ; risque faible pour une API |
| 10063 | `Permissions-Policy` absent | Faible | WARN | Pas de page web ni de fonctionnalité navigateur à restreindre |
| 10049 | Contenu non stockable | Info | IGNORE | Voulu : `Cache-Control: no-store` évite la mise en cache de données de tâches (R9) |
| 10021 | `X-Content-Type-Options` absent | – | FAIL (règle conservée) | Corrigé à l'étape 2 : ne doit pas réapparaître |
| 10038 | CSP absent | – | WARN (règle conservée) | Corrigé à l'étape 2 |

### Étape 2 : corriger et protéger

Une fonction `@app.after_request` dans `app/__init__.py` ajoute `X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'none'` et `Cache-Control: no-store` à **toutes** les réponses, erreurs 404 et 400 comprises. `tests/test_en_tetes.py` vérifie les trois en-têtes sur cinq routes (`/health`, `/tasks`, `/tasks/search`, une 404, une 400). Écrit avant la correction : les 5 cas échouaient, tous passent ensuite (21 tests au total, ruff propre).

### Étape 3 : IAST pédagogique

**Comment `tests/test_iast.py` détecte une injection.** Une fixture remplace `get_db` par une sonde qui enveloppe la connexion SQLite (le « puits » SQL instrumenté). Chaque entrée utilisateur (titre, recherche, import) contient un marqueur, `ZZTAINTZZ`. À chaque `execute()`, la sonde regarde si le marqueur apparaît dans le **texte SQL** et non dans les paramètres liés : si oui, la donnée est arrivée au puits sans paramétrage, donc une injection est possible, et le test échoue.

- **Échec sur le code de départ** (`captures/iast-echec-code-depart.txt`) : `SELECT * FROM tasks WHERE title LIKE '%ZZTAINTZZ%'`, 1 test en échec (recherche), 2 réussis.
- **Succès sur le code corrigé** (`captures/iast-succes-code-corrige.txt`) : 3 tests réussis.
- **Failles que ce test ne détecte pas :** le YAML dangereux (`yaml.load`) : le puits observé est `execute()`, pas le chargeur YAML (l'entrée YAML ne traverse pas de puits SQL non paramétré, et le test réussit même sur l'ancien code) ; `debug=True` (aucune requête dans les tests) ; les dépendances vulnérables ; les secrets ; les en-têtes manquants ; tout puits non instrumenté, et toute route non couverte par les tests fonctionnels (l'IAST ne voit que le code réellement exécuté).

### Étape 4 : performance du pipeline

Durées avant (médiane des runs réussis) : CI 35 s, Security 60 s, CD 140 s, DAST 73 s.

Optimisations appliquées (PR #41) : `concurrency` sur Security (un run en double est annulé : preuve, un run lancé à la main a été annulé après 19 s par le suivant) ; `timeout-minutes` sur chaque job de la CI, de Security et du CD ; cache pip dans les jobs Python de Security. Le cache Docker du CD (`type=gha`) existait déjà. **Écarté :** `paths-ignore`, car les sept checks sont obligatoires : une PR de documentation n'enverrait pas ces checks et resterait bloquée.

| Workflow | Durée avant | Optimisation | Durée après |
|---|---|---|---|
| Security | 60 s | cache pip, concurrency, timeouts | 72 s au total, mais le job CodeQL (47 à 55 s) a été ajouté entre-temps et fixe désormais la durée. Par job : Bandit 20 → 9 s, SCA 28 → 22 s (cache chaud) |
| CI | 35 s | timeouts | 42 à 51 s (variation normale, pas d'optimisation de vitesse) |
| CD | 140 s | timeouts (cache Docker déjà présent) | non mesuré proprement : les runs sont annulés avant la production |
| DAST | 73 s | timeouts | 102 s (variation du téléchargement de l'image ZAP) |

Bilan honnête : le gain de vitesse est modeste (cache pip : quelques secondes). Le bénéfice principal est la robustesse (jobs bornés, runs en double annulés).

### Étape 5 : indicateurs DORA et SLO

Sortie de `python scripts/dora.py --jours 7` :

```
=== Indicateurs DORA sur 7 jours ===
Fréquence de déploiement : 7, soit 1.00 par jour
Délai de mise en production : médiane 6.4 min
Taux d'échec des changements : 14 % (1 rollback(s))
Temps de restauration (rollback) : médiane 2.6 min

=== Performance de la CI (90 exécutions) ===
Durée médiane : 0.6 min, p95 : 0.9 min
Taux de succès : 94 %
SLO 95 % des CI < 10 min : respecté
```

**Critique des hypothèses.** (1) Un déploiement = une exécution réussie du CD : un run vert prouve que la commande a abouti, pas qu'un utilisateur utilise la nouvelle version ; chez nous il n'y a pas de vrai environnement, seulement un runner. (2) Seuls les `failure` comptent comme échecs : les CD annulés ou expirés (par exemple 2 h 16 d'attente de production) ne sont ni succès ni échec, donc le taux de 14 % est sous-estimé. (3) Un échec = un CD en échec ou un rollback : un bug découvert plus tard et corrigé sans rollback n'apparaît pas. (4) La durée vient de `updatedAt - createdAt`, qui inclut files d'attente et approbations. (5) 7 jours de TP, avec des fusions faites pour la démonstration : ce n'est pas le rythme d'une équipe réelle. (6) Le délai part du commit : la durée de revue n'est pas isolée. **Pour une vraie équipe :** distinguer recette et production, relier chaque incident à son déploiement, mesurer la revue séparément, calculer sur 30 à 90 jours par équipe.

### Étape 6 : analyse de cause d'un échec

**1. Symptôme.** Règles de la branche `main`, PR #39 : « Merging is blocked. A conversation must be resolved before this pull request can be merged », alors que 11 checks sont verts et que 2 personnes ont approuvé (`captures/echec-pr39-conversation-bloquante.png`).

**2. Composant défaillant.** Code : `.github/workflows/dast.yml` faisait un `checkout` du code du `workflow_run` (`ref: head_sha`), motif signalé par Semgrep.

**3. Cinq pourquoi.**
1. Pourquoi la fusion est-elle bloquée ? Une conversation de revue n'est pas résolue.
2. Pourquoi cette conversation ? Semgrep a commenté `dast.yml` ligne 29, et la règle de la branche exige la résolution des conversations.
3. Pourquoi ce motif dans le fichier ? Je l'ai écrit à partir du modèle du sujet (`ref: head_sha`) sans le comparer aux règles Semgrep du dépôt.
4. Pourquoi ne l'ai-je vu qu'après ? Semgrep ne tourne qu'après l'ouverture de la PR, et rend son avis sous forme de commentaire.
5. Pourquoi aucune alerte avant ? Il n'existait aucun moyen de lancer ces règles en local avant de pousser.

**Cause principale :** le retour de sécurité arrive trop tard (sur la PR, pas avant le commit). Le même motif avait bloqué la PR #34 (actions référencées par tag) et la PR #40 (liens `http://localhost` dans un rapport HTML).

**4. Correction et contrôle ajouté.** Correction : `ref:` retiré de `dast.yml`, conversation résolue, nouvelles approbations (PR #39). Contrôle : `scripts/semgrep-local.sh` lance en local, via Docker, les mêmes règles que le CI avant de pousser. Testé : il fonctionne (194 règles, 36 fichiers) et remonte 23 alertes, toutes déjà connues (actions par tag dans `cd.yml`, `ci.yml`, `rollback.yml`, `security.yml`, cooldown Dependabot) ou liées à la copie locale du rapport ZAP (non versionnée). **Limite :** le script échoue tant que ces alertes connues ne sont pas corrigées (`--error`) ; il sert à repérer les **nouvelles**.

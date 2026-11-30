# Rapport de TP – CI/CD M1

Nom(s) : Ulrich
Dépôt : https://github.com/ufranchinard-devops/vincitasks

## Jour 1 – Contrôle des changements et premier pipeline
- Règles de protection choisies et justification :

Ruleset `protection-main`, statut Active, appliqué à la branche par défaut (`main`).

| Règle | Risque couvert |
|---|---|
| Restrict deletions | La suppression accidentelle ou malveillante de `main`. |
| Block force pushes | La réécriture de l'historique et la perte de commits. |
| Require a pull request before merging | Un changement poussé directement, sans trace ni possibilité de relecture. |
| 0 approbation obligatoire | Réglage choisi au départ, en solo : l'auteur ne peut pas approuver sa propre PR, qui resterait bloquée. Il ne couvre pas le risque d'une fusion sans relecture. |
| Dismiss stale pull request approvals | La fusion de commits ajoutés après une approbation, donc non relus. |
| Require conversation resolution | La fusion alors qu'une remarque de relecture n'est pas traitée. |
| Bypass list vide | Le contournement des règles, y compris par l'administrateur du dépôt. |

La revue des Code Owners n'est pas activée : au moment de la configuration, je travaillais seul sur le dépôt. Les collaborateurs `Tarmi95` et `sulispurz` ont ensuite été ajoutés (accès en écriture) et leur revue a été demandée sur la PR #2. `Tarmi95` l'a approuvée avec le commentaire « nice », puis elle a été fusionnée.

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
- Difficultés rencontrées :
  - Python n'était pas installé au départ.
  - La commande `source .venv/bin/activate` de l'énoncé ne fonctionne pas sous Windows.
  - Aucune clé SSH n'était configurée : le dépôt distant utilise HTTPS.
  - Le premier push a échoué (`Repository not found`) car le dépôt n'était pas encore créé sur GitHub.

## Jour 2 – Build, versionnement et déploiement continu

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline

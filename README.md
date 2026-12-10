# Projet ST2DSO — coffre documentaire Portelune

Application déployée et vérifiée le 9 décembre 2026 : [ouvrir Portelune](https://projet-g7-portelune.wonderfulcliff-67725120.francecentral.azurecontainerapps.io). **Documents fictifs uniquement.**

- Énoncé : `enonces/Projet - Chaîne DevSecOps.pdf`.
- Périmètre confirmé : **E1 à E5** ; E6 retirée par le formateur selon la confirmation du groupe.
- Livrables : [menaces](docs/projet/menaces.md), [chaîne et architecture](docs/projet/chaine.md), [cinq décisions](docs/projet/decisions.md).
- Soutenance : [PowerPoint et notes de parole](docs/projet/Soutenance-Portelune.pptx), [vidéo de l’interface](docs/projet/Video_final.mov), [scénario et preuves à ouvrir](docs/projet/demo.md). Le [guide oral](docs/projet/Guide-soutenance-Portelune.pdf) et la [restitution API historique](docs/projet/Demonstration-API-Portelune-3min.mp4) restent disponibles en complément.
- [Preuves réelles et limites](docs/projet/preuves.md), [contrat API](docs/projet/api.md), [exploitation](docs/projet/exploitation.md).

## État vérifié

La livraison utilise une PR relue, des contrôles obligatoires et une approbation production par un autre salarié. La démonstration contrôlée E5 a ajouté une étiquette, détecté cet écart, puis restauré la configuration par le pipeline approuvé ; un contrôle final est revenu sans écart. Les rapports filtrés sont dans `docs/projet/preuves/`.

Le contrôle de version a réussi lors du premier déploiement. Après la restauration, Terraform a réussi mais le contrôle immédiat a lu l’ancienne révision prête et fait échouer le run. Une vérification indépendante en lecture seule a ensuite confirmé le nouveau digest et le commit public ; ce résultat est distinct du statut rouge historique. Le vérificateur de cette livraison attend désormais de façon bornée que révision, image, santé HTTPS, commit et run de fabrication correspondent tous. Le rapport est un instantané daté du test E5 ; une livraison ultérieure des livrables peut avoir un autre commit.

Le parcours API réel a utilisé GitHub OAuth et un PDF fictif : création, dépôt, téléchargement avec empreinte identique, refus anonyme, décision, fermeture du dépôt, déconnexion et refus de la session révoquée. Il a été enregistré sur le commit `da9f813a1be7ec327dba99ca91f9bede2ca7fc9b`. Les preuves datées distinguent ce parcours des livraisons ultérieures.

Rôles du scénario : Dooblax = ESN ; Maxiiime78, ayms94 et cher0ku93 = salariés approbateurs. Ces attributions ne décrivent pas leurs employeurs réels. La répartition orale du guide est proposée ; elle n’invente pas l’auteur des travaux.

## Authentification et accès Azure

GitHub OAuth Device Flow identifie les agents, sans scope de dépôt ni secret client. Le serveur vérifie leur identifiant numérique ; le navigateur reçoit uniquement une session Portelune d’une heure conservée en mémoire, dont seule l’empreinte est persistée. L’ESN est exclue. Les jetons GitHub ne sont ni transmis au navigateur ni conservés.

Entra/OIDC conserve son rôle pour Azure : PLAN en lecture et DEPLOY sous environnement protégé. L’application et le job de purge utilisent une identité managée limitée à Blob. L’accès Graph à la gestion des inscriptions a réellement été refusé ; aucun droit d’annuaire n’a été élargi.

Le fournisseur Terraform demande ListSecrets même sans secret applicatif. La PR prépare donc un plan depuis l’état sauvegardé et observe les réglages ARM accessibles en lecture. **Le plan complet rafraîchi et contrôlé reste exécuté sous approbation production avant apply.** L’observation E5 porte sur les huit ressources gérées et les champs documentés ; elle ne prétend pas couvrir tous les champs calculés du fournisseur. Voir [mise en service](docs/projet/mise-en-service.md).

## Parcours et conservation

1. L’agent crée un dossier et obtient un lien de dépôt valable sept jours, affiché une seule fois.
2. Le candidat dépose au plus dix PDF/PNG/JPEG de 5 Mio, sans compte ni droit de lecture.
3. Seul l’agent propriétaire peut consulter et décider « retenu » ou « non retenu ».
4. La décision ferme le dépôt et fixe J+30. L’accès est refusé à l’échéance ; la purge physique passe chaque heure. Les dossiers sans décision sont purgés à J+90, politique additionnelle à valider pour un usage réel.

Les tests à horloge simulée ne signifient pas que trente jours se sont écoulés sur Azure. Une garantie de correction critique en moins de 72 h exige encore la validation de la [rotation nominative proposée](docs/projet/exploitation.md#rotation-nominative-proposée-e4) et des notifications d’échec réellement reçues. Le plafond pédagogique annoncé en séance reste à retrouver ; la [consommation CI mesurée](docs/projet/budget-ci.md) est documentée. L’exception réseau pédagogique expire le 11 décembre ; le prototype n’est pas validé pour des données personnelles réelles.

## Vérifier sans Docker Desktop

Python 3.12 et Terraform sont nécessaires. Depuis la racine :

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements-dev.txt
.venv/bin/python -m pytest -q
.venv/bin/python -m ruff check .
terraform -chdir=terraform init -backend=false -input=false -lockfile=readonly
terraform -chdir=terraform validate
terraform -chdir=terraform test
.venv/bin/python scripts/demo.py
```

La répétition locale écoute sur `127.0.0.1:8000`, utilise SQLite temporaire et deux identités synthétiques ; ces identités sont refusées en production. Les builds et scans de conteneur s’exécutent sur les runners GitHub, avec GHCR. Aucun contournement du MDM ni `terraform apply` local.

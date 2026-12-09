# Projet ST2DSO – coffre de documents Portelune

- Énoncé : `enonces/Projet - Chaîne DevSecOps.pdf`.
- Livrables : `docs/projet/` (`menaces.md`, `chaine.md`, `decisions.md`).
- Support de présentation et vidéo de secours de la démo dans `docs/projet/` avant 9 h 10 le 10/12.

## État du travail au 9 décembre 2026

Application, tests, Terraform et workflows sont implémentés. Des runs GitHub réels sont enregistrés dans le registre des preuves. **Aucun déploiement Azure de l’application n’est revendiqué.**
Rôles du scénario : Dooblax = ESN ; Maxiiime78, ayms94 et cher0ku93 = salariés approbateurs. Les protections GitHub sont appliquées ; l’authentification des agents reste à finaliser.

**Périmètre révisé : E1 à E5. E6 a été retirée par le formateur, conformément à la confirmation du groupe le 09/12/2026.** Les règles de détection d’attaques et de notification Azure ne sont plus un livrable ni un prérequis. Les contrôles d’accès, la rétention, les rescans de vulnérabilités (E4) et la détection de dérive (E5) restent actifs.

Les outils locaux sont présents. Un compte invité a été connecté pour l’inspection de ses droits d’annuaire : lecture globale des applications refusée (HTTP 403). Toute création de ressources Azure passe par OIDC dans la CI, conformément à `AZURE.md`.

## Application et tests sans Docker Desktop

Python 3.12 et Terraform sont nécessaires. Depuis la racine du dépôt :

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

La démonstration locale écoute uniquement sur `http://127.0.0.1:8000`, utilise des données temporaires et les identités fictives `demo-alice` et `demo-bob`. Ne pas y déposer de vrais documents. Le stockage est effacé à l'arrêt. Ce mode est exclu de l'image de production et refusé si `PORTELUNE_ENV=production`.

Les agents utilisent GitHub OAuth Device Flow, puis une session Portelune d’une heure gardée en mémoire. L’API vérifie les identifiants numériques des salariés ; l’ESN est exclue. Les jetons GitHub ne sont ni transmis au navigateur ni persistés. Entra continue d’authentifier les identités Azure du pipeline : ses droits d’annuaire ne sont plus un prérequis métier. Voir [l’API et ses contrôles](docs/projet/api.md), et sa description OpenAPI `/openapi.json`.

## Parcours

1. L'agent crée une demande ; un lien de dépôt valable 7 jours est affiché une seule fois.
2. Le candidat dépose au plus 10 documents PDF/PNG/JPEG de 5 Mo chacun, sans compte.
3. Seul l'agent propriétaire peut les télécharger et décider « retenu » ou « non retenu ».
4. Le dépôt se ferme à la décision. L'accès aux documents est refusé exactement à J+30 ; la purge physique tourne chaque heure. Les dossiers sans décision sont purgés à J+90.

## Mise en service et preuves

- [Chaîne, architecture et résultats](docs/projet/chaine.md)
- [Analyse des menaces](docs/projet/menaces.md)
- [Cinq décisions](docs/projet/decisions.md)
- [Prérequis de mise en service](docs/projet/mise-en-service.md)
- [Exploitation, délai de 72 h et retour arrière](docs/projet/exploitation.md)
- [Préparation de la soutenance](docs/projet/demo.md)
- [État des preuves](docs/projet/preuves.md)

Les builds et les scans d'image s'exécutent sur les runners GitHub, avec publication dans GHCR. Aucun moteur Docker local ni modification du MDM n'est nécessaire. Terraform réutilise `cae-st2dso-partage` et ne crée des ressources que dans le groupe attribué. Aucun `terraform apply` local.

## État de la livraison et choix OAuth

Les PR n°1 et n°7 ont été approuvées et fusionnées. Le run `48363208321` a réellement construit, scanné, publié et attesté l’image de la version Entra. Son digest et sa preuve restent des traces datées ; ils ne prouvent pas cette nouvelle version OAuth. Aucun déploiement applicatif Azure n’est encore revendiqué.

L’audit de DEPLOY a confirmé la connexion Azure et refusé la lecture Microsoft Graph (HTTP 403). Sur instruction d’Ilyès le 09/12/2026, la connexion des agents est remplacée par GitHub OAuth afin de terminer avec le périmètre d’accès fourni. Aucune permission d’annuaire ni protection MDM n’est contournée. L’application OAuth « Portelune - Groupe 7 » a été enregistrée sur cher0ku93, Device Flow et expiration activés, sans secret client. Client ID public : `Ov23li7xmjae8appnyTe`.

Variables GitHub : `PORTELUNE_OAUTH_CLIENT_ID` et `AGENT_GITHUB_IDS`. Les variables Azure fournies sont conservées. Revue indépendante, contrôles et approbation de production restent requis. La nouvelle infrastructure ajoute un conteneur Blob privé `auth` pour les challenges temporaires et empreintes de sessions ; les jetons GitHub ne sont pas stockés.

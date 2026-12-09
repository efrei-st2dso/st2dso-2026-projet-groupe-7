# Projet ST2DSO – coffre de documents Portelune

- Énoncé : `enonces/Projet - Chaîne DevSecOps.pdf`.
- Livrables : `docs/projet/` (`menaces.md`, `chaine.md`, `decisions.md`).
- Support de présentation et vidéo de secours de la démo dans `docs/projet/` avant 9 h 10 le 10/12.

## État du travail au 8 décembre 2026

Application, tests, Terraform et workflows sont implémentés. **Aucun déploiement Azure ni run GitHub n'est revendiqué.**
Rôles du scénario attribués sur instruction d’Ilyès : Dooblax = ESN ; Maxiiime78, ayms94 et cher0ku93 = salariés approbateurs. Ilyès (cher0ku93) est responsable des alertes ; l’adresse d’alerte est fournie par la variable GitHub privée `ALERT_EMAIL` (réception à tester après déploiement). Les protections GitHub et l’identité Entra des agents restent à configurer/vérifier.
Les outils locaux sont présents ; Azure CLI n'a pas de session connectée. L'accès Azure prévu passe exclusivement par OIDC dans la CI, conformément à `AZURE.md`.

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

En production, l'agent utilise un jeton Entra délégué, limité au scope `access_as_agent` et vérifié par signature, émetteur, audience, expiration et identifiant objet autorisé. L'interface actuelle demande ce jeton dans un champ masqué ; un parcours de connexion interactif reste à réaliser avant usage réel.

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

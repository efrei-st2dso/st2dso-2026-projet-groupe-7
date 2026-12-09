# Chaîne DevSecOps

Périmètre révisé le 09/12/2026 : E1–E5. E6 est retirée ; aucune règle Azure Monitor ni notification d’attaque n’est requise.

## Architecture de l'infrastructure en production

![Architecture cible, non encore déployée](architecture.svg)

HTTPS vers Container Apps dans l'environnement partagé. Agent : GitHub OAuth puis session Portelune vérifiée par l’API ; candidat : lien limité au dépôt. L'API et le job de purge accèdent au stockage Blob privé par identité managée. Les journaux applicatifs utiles au diagnostic n’incluent ni jeton ni document. Les identités GitHub plan et déploiement sont distinctes, selon `AZURE.md`. GHCR contient le code et ses dépendances, jamais les documents.

## Chaîne, du commit à l'exploitation

```mermaid
flowchart LR
  A[PR salarié ou ESN] --> B[Tests + audit + secrets + IaC]
  B --> C[Revue par une autre personne]
  C --> D[main protégée]
  D --> E[Build unique en CI]
  E --> F[Scan image + SBOM]
  F --> G[GHCR digest + attestation]
  G --> H[Approbation production salarié distinct]
  H --> I[OIDC deploy + plan contrôlé + apply]
  I --> J[Comparaison image / version déployée]
  J --> K[Rescans E4 + dérive E5]
  K --> A
```

Les règles de protection GitHub sont des contrôles externes : les fichiers YAML ne suffisent pas à les activer. Leur existence doit être vérifiée par un administrateur avant `PROTECTIONS_VERIFIED=true`. Ce marqueur ne remplace ni la protection ni sa preuve. L'ESN peut contribuer au code, pas approuver ni déclencher la production. Le job ne tente pas de déployer tant que la configuration n'est pas confirmée.

### Contrôles

| Contrôle | Étape | Ce qu'il détecte | Bloque, alerte ou périodique | Pourquoi |
|---|---|---|---|---|
| Tests de parcours, IDOR, OAuth, sessions et refus ESN, lien expiré, rétention, concurrence | PR / commit | Fuite entre agents, auth invalide, conservation ou écrasement de données | Bloquant | Fonctions essentielles du coffre et régression à fort impact |
| Ruff, y compris règles de sécurité | PR / commit | Erreurs Python et constructions dangereuses simples | Bloquant | Rapide, reproductible ; ce n'est pas un audit complet de code |
| pip-audit sur 24 dépendances verrouillées | PR / commit | Vulnérabilités publiées des dépendances Python | Bloquant, toute vulnérabilité connue | Petit périmètre ; corriger ou examiner avant livraison, sans suppression globale du contrôle |
| Trivy secrets et configurations HIGH/CRITICAL | PR / commit | Secrets dans l'arbre courant, défauts IaC | Bloquant sauf exception ciblée et datée | Empêcher les fuites et erreurs évidentes ; historique Git à auditer séparément si un secret y a figuré |
| Terraform fmt/validate et tests simulés négatifs | PR / commit | Syntaxe, image modifiable, mauvais groupe Azure | Bloquant | Retour rapide avant toute connexion Azure |
| Prévisualisation depuis l’état + observation ARM, puis plan complet protégé | PR / main configuré | Blob public, HTTP, clé partagée, rôle excessif, ressource hors inventaire, destruction | Bloquant | Le plan PR ne rafraîchit pas le fournisseur (ListSecrets interdit à PLAN). Production rafraîchit et contrôle le plan binaire réellement appliqué ; remplacements soumis à migration revue |
| Revue PR + approbation production indépendante | Fusion / déploiement | Livraison par une personne seule ou par l'ESN | Bloquant, protections appliquées | E1 ; aucune auto-approbation, pas de bypass, production limitée à main |
| Trivy image HIGH/CRITICAL, y compris sans correctif | Après build, avant publication | Vulnérabilités Python et OS de l'image exacte | Bloquant | Les documents seraient sensibles en usage réel ; si pas de correctif, isoler le service plutôt qu'ignorer une critique |
| SBOM CycloneDX + attestation GitHub + image par digest | Publication / déploiement | Image substituée ou provenance non traçable | Bloquant | Relier code, dépendances, workflow, image et version exposée ; pas de reconstruction après scan |
| Pull anonyme de l'image | Déploiement | GHCR encore privé ou digest indisponible | Bloquant | Éviter un mot de passe de registre en production |
| Version HTTP et image de la révision Azure comparées au SHA/digest attendus | Après apply | Mauvaise version réellement déployée | Bloquant | Un apply vert ne prouve pas à lui seul la version servie |
| Écart des réglages ARM gérés / état Terraform | Toutes les 6 h | Modification Azure hors IaC | Alerte par échec du workflow | Pas de remise en conformité automatique susceptible d'écraser une intervention utile |
| Rescan du digest en production | Toutes les 6 h | Nouvelle CVE après publication | Alerte par échec du workflow | La revue humaine et l'astreinte assurent le délai de correction ; GitHub peut retarder un cron |
| Purge horaire | Exploitation | Données à supprimer après décision ou dossier abandonné | Périodique | Refus de lecture à J+30, suppression physique au prochain passage sain |

### Résultats

| Résultat | Contrôle | Corrigé ou accepté | Justification | Lien |
|---|---|---|---|---|
| Parcours et contrôles Python réussis | pytest | Vérifié localement | Rapports réels dans `evidence/local/`, manifeste des fichiers testés | [Preuves](preuves.md) |
| Trois scénarios Terraform simulés réussis | terraform test | Vérifié localement | Fournisseur mocké ; aucun accès/déploiement Azure | [Tests](../../terraform/tests/architecture.tftest.hcl) |
| Configuration Terraform valide | terraform validate | Vérifié localement | Fournisseur officiel azurerm 4.81.0, verrous Mac et Linux | [Preuves](preuves.md) |
| Zéro vulnérabilité connue sur 24 dépendances | pip-audit | Vérifié localement le 08/12 | Résultat limité à la base interrogée à cet instant ; pas un scan d'image | [Preuves](preuves.md) |
| AZU-0012 : endpoint réseau du stockage non restreint | Trivy IaC | Exception proposée, non approuvée | Blob anonyme et clés interdits ; réseau dédié indisponible ; démo sans données réelles ; expiration 11/12 | [Exception](../../.trivyignore.yaml) |
| Compte invité connecté ; accès OIDC de lecture vérifié | Inspection locale et CI | Lecture vérifiée | Droits annuaire utilisateur limités ; droits deploy à tester par job protégé | [Mise en service](mise-en-service.md) |
| Runs CI et scan d’image réels ; aucun déploiement | GitHub / Azure | À réaliser | PR n°1 approuvée et fusionnée ; image publique construite et scannée ; attestation corrigée et vérifiée ; variante OAuth et déploiement à terminer | [Preuves attendues](preuves.md) |

Les exécutions distantes du 09/12 et leurs résultats rouges/verts sont détaillés dans [le registre des preuves](preuves.md). La base du conteneur a été corrigée après un scan réellement bloquant. La variante OAuth retire la dépendance à la gestion des inscriptions Entra pour les agents ; elle doit produire ses propres runs et preuves de parcours réels.

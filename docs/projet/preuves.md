# Registre des preuves

État : travail local le 8 décembre 2026. **Ne pas confondre code préparé, test simulé, run CI et observation de production.** Aucun run GitHub ni déploiement Azure de cette implémentation n'a été observé.

## Contrôles locaux

`evidence/local/manifest.json` contient les heures UTC, versions, codes de retour et empreintes SHA-256 des fichiers contrôlés. Les sorties de tests, la couverture, les vérifications Terraform, Actionlint et les rapports d'audit y sont enregistrés lors des vérifications finales. Les scénarios Terraform utilisent un fournisseur mocké ; les tests JWT utilisent de vraies signatures RSA générées pour le test, pas le vrai tenant Entra.

Le rapport pip-audit du 08/12 a interrogé 24 dépendances et signalé zéro vulnérabilité connue. Ce résultat n'est ni un scan de conteneur ni une garantie future. Le scan Trivy initial a relevé AZU-0012 sur le réseau du stockage ; son exception proposée est ciblée, justifiée et expirante. Les rapports finaux doivent conserver la distinction entre résultat brut et résultat avec exception.

Les preuves locales sont ignorées par Git car les rapports peuvent contenir des chemins machine. Le dossier existe localement et est inclus dans la livraison de travail ; choisir les extraits utiles et vérifiés avant de les committer. Aucun secret, jeton, état Terraform ou plan intégral n'est nécessaire.

## Preuves distantes à compléter

| Exigence / contrôle | Preuve attendue | État |
|---|---|---|
| E1 séparation | Protection main, règles production, rôles salariés/ESN, refus d'auto-approbation et double intervention | Rôles attribués : Dooblax ESN ; Maxiiime78, ayms94, cher0ku93 salariés ; règles non vérifiées |
| E2 OIDC | Run lecture réussi puis déploiement avec identités distinctes ; rôle runtime limité | Workflow fourni ; droits effectifs non testés |
| E3 provenance | SHA commit, URL run, digest, SBOM image, attestation, version servie et digest de la révision | Aucun artefact d'image créé |
| E4 <72 h | Publication advisory UTC → livraison corrigée UTC, astreinte week-end, scan de l'image déployée | Organisation et notification à confirmer |
| E5 prévention | Run rouge sur mutation dangereuse puis correctif vert ; plan appliqué conforme | Tests locaux disponibles, run CI absent |
| E5 dérive | Modification de test autorisée puis détection refresh-only, sans correction à la main | À préparer avec le formateur, aucune dérive réelle revendiquée |
| E6 attaque / personne prévenue | Requêtes de test, règle activée, email effectivement reçu et horodaté | Ilyès (cher0ku93) : `ALERT_EMAIL` renseigné le 09/12/2026 ; réception non vérifiée |
| Service / rétention | Deux agents réels de test, candidat anonyme, Blob privé, exécution du job de purge | Tests locaux ; intégration Azure non exécutée |
| Budget | Minutes cumulées des runs et coût Azure observé | Budget et consommation non disponibles |

## Ajouter une preuve

Référencer un commit ou un run réel, sa date et ce qu'il démontre. Conserver un résultat rouge utile et le correctif correspondant. Pour une acceptation, donner la justification, le périmètre, un responsable et une échéance. Ne jamais remplir une URL de run, un SHA de commit ou une capture avec une valeur fictive.

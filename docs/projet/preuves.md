# Registre des preuves

État : **Azure déployé, parcours API réel réussi et démonstration contrôlée E5 terminée.** Rapports datés, sans jeton, état Terraform ni plan intégral.

## Livraison et provenance

- **Dernière livraison complète vérifiée — run Portelune #48** : [48397171885](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48397171885), **succès**, commit **dc654074afcc6b58cceb0f9e2ccc2c183124458e**, image **ghcr.io/efrei-st2dso/st2dso-2026-projet-groupe-7@sha256:21601db5a8572941de5e1c5d0594d6bde59190edc4a2e9c46ab143199f2244fb**. [Attestation correspondante](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/attestations/78872191). **Recontrôle en lecture le 10/12/2026** : révision projet-g7-portelune--0000002 active et saine, même digest ; /version répond HTTP 200 avec ce commit et ce pipeline. [Rapport daté](preuves/livraison-finale.json). Les livraisons ci-dessous sont historiques et ne remplacent pas cette preuve de la version servie.

- Premier déploiement : [48380396947](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48380396947), initié par cher0ku93 et approuvé par ayms94. Le parcours OAuth/API a été enregistré sur cette version.
- Commit du parcours : `da9f813a1be7ec327dba99ca91f9bede2ca7fc9b` ; image : `ghcr.io/efrei-st2dso/st2dso-2026-projet-groupe-7@sha256:fcb986d63e491e29f8dbd50ceb47431e1c1900b2d24c7445a44d113d5dc4fc63`.
- [Attestation de cette image](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/attestations/78833563) ; [vérification cryptographique du dépôt, workflow et commit](preuves/provenance-demo-verifiee.json).
- Restauration E5 : [48388401061](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48388401061) ; commit `39d0f7949b7f664aeddcf05b8d4bd7b9b27906e3` ; image observée lors de la réconciliation `ghcr.io/efrei-st2dso/st2dso-2026-projet-groupe-7@sha256:990e3780adc5fd7c5a1b1c1b3bc35b75d324864e14d359ee2b5bb8291b6c69aa`. L’apply a réussi ; le contrôle immédiat a échoué en lisant l’ancienne révision prête. [La vérification indépendante après attente a réussi](preuves/revision-verifiee.json) ; le run historique reste rouge.
- [Provenance cryptographique de l’image réconciliée](preuves/provenance-verifiee.json). Le correctif d’attente bornée est testé avec anciennes révisions, anciennes routes HTTP et erreurs de lecture transitoires ; il conserve toutes les comparaisons et refuse un mauvais digest ou une mauvaise version.
- [État final filtré](preuves/etat-final.json), [SBOM](preuves/sbom-image.cdx.json), [scan daté de l’image](preuves/scan-image.json). Les rapports restent attachés à leur digest ; ne pas assimiler une ancienne image publiée à la version actuelle.

## Exigences E1 à E5

| Exigence | Preuve et portée |
|---|---|
| E1 séparation | [Rôles et protections relus](protections.json) : quatre contrôles requis, revue indépendante, production main seulement, auto-approbation et bypass interdits ; ESN write et exclue de la production. La première livraison a réellement été approuvée par ayms94. |
| E2 secrets | OIDC PLAN/DEPLOY et identité managée Blob réellement utilisés. Parcours Azure réussi sans clé de stockage ni secret client OAuth. Aucune lecture des valeurs de secrets dans l’observateur ARM. |
| E3 provenance | Run #48 réussi, digest Azure et /version recontrôlés le 10/12 ; [preuve actuelle](preuves/livraison-finale.json), SBOM et attestation du même run. Chaque digest garde ses propres preuves. |
| E4 vulnérabilités | Rescan réel du digest déployé réussi dans les runs d’exploitation. Runbook 72 h et scans toutes les six heures. Aucune crise critique réellement corrigée sous 72 h n’est inventée ; [rotation nominative proposée](exploitation.md#rotation-nominative-proposée-e4), non validée par le groupe ; réception des notifications à tester. |
| E5 prévention | Tests négatifs réels de la politique : blob public, HTTP, clé partagée, rôle excessif, image modifiable, inventaire et destruction. Le plan complet rafraîchi sous DEPLOY est contrôlé avant apply. Ce n’est pas une preuve d’un apply dangereux volontaire. |
| E5 dérive | [Étiquette contrôlée](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48388595889) → [détection en échec attendu](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48389852016) → [restauration approuvée](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48388401061) → [contrôle sans écart](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48394453802). Rapports ci-dessous. |

## Parcours fonctionnel et conservation

[Rapport HTTPS Azure et OAuth GitHub réel](preuves/parcours-api-azure.json) : treize étapes, document entièrement fictif, téléchargement avec empreinte identique ; accès anonyme et session révoquée refusés, dépôt fermé après décision. Une seule identité réelle a été utilisée dans ce rapport. L’isolation entre agents, la concurrence et les échéances sont aussi couvertes par les tests automatisés ; la répétition locale à deux identités ne doit pas être présentée comme deux connexions Azure réelles.

L’échéance J+30 a été vérifiée. Le rapport ne prétend pas prouver trente jours écoulés ni une suppression physique après trente jours. L’état connu du job horaire est consigné dans l’état final ; distinguer un job configuré d’une exécution effectivement observée.

## Rapports E5 et limite de l’observation

- [Injection sans modification de données](preuves/e5-injection.json).
- [État initial sans écart](preuves/e5-etat-initial.json).
- [Ressource et catégorie de champ détectées](preuves/e5-detection.json).
- [Retour sans écart](preuves/e5-retour-conforme.json).

L’observateur effectue des GET ARM sur les huit ressources gérées et compare les champs déclarés dans son rapport à l’état Terraform sauvegardé. Il ne demande pas les valeurs des secrets et ne prétend pas être un refresh-only complet du fournisseur. Les champs calculés du fournisseur, Queue et site statique inutilisés et les objets non suivis par cet inventaire ne sont pas couverts. La prévisualisation PR ne rafraîchit pas le fournisseur ; production conserve le plan complet rafraîchi et la politique sur le fichier appliqué.

## Résultats rouges conservés et corrections

- [Image Debian bloquée par des HIGH](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48268549743) : base officielle Alpine corrigée et recontrôlée, sans exception de CVE.
- [Audit Entra protégé](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48364350152) : connexion DEPLOY Azure réussie, Graph HTTP 403. Option agents remplacée par GitHub OAuth avec autorisation utilisateur ; aucune permission Entra inventée.
- [Premier contrôle d’exploitation](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48382857773) : image saine, refresh refusé avant résultat. Corrigé par observation ARM et séparation de la prévisualisation/du plan complet protégé, PR 10.
- PR 11 : Azure renvoie `minReplicas:null` pour le défaut zéro. Normalisation ciblée avec test d’un vrai changement à 1 ; huit ressources ensuite observées sans écart. Ce cas n’est pas présenté comme une modification manuelle.

E6 a été retirée selon la confirmation du groupe le 9 décembre. Aucun résultat de détection d’attaque ni réception d’email n’est revendiqué. La consommation technique est maintenant [mesurée](budget-ci.md) : 123,68 minutes-jobs sur l’historique conservé. Le plafond pédagogique de séance reste à retrouver ; la rotation E4 proposée ne démontre pas une astreinte effective.

[Rapport qualité historique du commit 39d0f79](preuves/qualite-verifiee.json) : 71 tests Python, zéro échec/erreur, couverture du code applicatif 95,29 %, trois tests JavaScript et quatre scénarios Terraform simulés. Les rapports complets datés restent dans les artefacts du run.

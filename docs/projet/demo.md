# Soutenance du 10 décembre 2026

Périmètre confirmé : E1–E5 ; E6 retirée. Documents fictifs uniquement. Support et vidéo de secours à remettre avant 9 h 10, heure de Paris.

## Support et méthode

- [Guide oral : procédé, choix et répartition proposée](Guide-soutenance-Portelune.pdf).
- [Vidéo API de trois minutes](Demonstration-API-Portelune-3min.mp4).
- [Méthode et empreintes de la vidéo](Demonstration-API-Portelune-methode.json).
- [Architecture en image](architecture.svg) et [preuves](preuves.md).

La vidéo présente les réponses réellement enregistrées par HTTPS sur Azure, avec une vraie connexion GitHub et un PDF fictif. C’est une restitution légendée, sans audio, et non une capture continue du navigateur. Son rapport source et les empreintes des fichiers permettent de la vérifier. Le parcours a été enregistré sur `da9f813a1be7ec327dba99ca91f9bede2ca7fc9b` ; la démonstration E5 et la réconciliation ultérieure sont référencées séparément.

## Démonstration de trois minutes

0:00–0:20 : adresse HTTPS, version réellement servie et contexte des documents fictifs.

0:20–2:30 : les treize résultats enregistrés : santé, version, OpenAPI, accès anonyme refusé, connexion réelle, création, dépôt, téléchargement vérifié, refus anonyme, décision, dépôt fermé, révocation, refus après révocation.

2:30–3:00 : digest du parcours, approbation indépendante et résultat E5. Les liens préparés prouvent l’injection d’étiquette, la détection, la restauration approuvée et le retour sans écart. Ne pas lancer un changement dangereux en direct.

## Présentation de cinq minutes

1. Incident client, actifs et menace IDOR — 45 s.
2. Architecture, droits candidat/agent et identités OAuth/OIDC/managée — 60 s.
3. Du commit au digest réellement servi : revue, contrôles, build, SBOM, attestation, approbation — 90 s.
4. E5 observé, adaptation aux droits Reader et organisation E4 sous 72 h — 60 s.
5. Limites et résultats effectivement prouvés — 45 s.

Répartition orale proposée : Dooblax, service et tests ; Maxiiime78, infrastructure ; ayms94, menaces et sécurité ; cher0ku93, CI/CD, intégration et démonstration. Cela ne prétend pas attribuer l’auteur de chaque travail. Chaque membre doit comprendre les cinq décisions et les variantes : budget réduit, approbateur indisponible le week-end, CVE sans correctif, registre compromis, lien de dépôt divulgué, besoin de réseau privé.

## Limites à annoncer

Une seule identité réelle dans le rapport API Azure ; séparation entre agents et rétention testées automatiquement et en répétition locale. J+30 vérifié comme échéance, sans prétendre trente jours réellement écoulés. L’observation ARM ne couvre pas tous les champs du fournisseur. Exception réseau pédagogique jusqu’au 11/12, pas d’antivirus, budget et astreinte à confirmer. Aucun résultat d’attaque E6 ni correction critique réelle sous 72 h inventés.

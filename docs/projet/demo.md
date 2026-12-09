# Soutenance du 10 décembre 2026

Périmètre confirmé : E1–E5 ; E6 retirée. Documents fictifs uniquement. Support et vidéo de secours à remettre avant 9 h 10, heure de Paris.

## Support et méthode

- [PowerPoint de soutenance : huit diapositives principales et sept annexes](Soutenance-Portelune.pptx). Les notes contiennent le texte à dire, les transitions, les temps de parole et les sources ; les annexes couvrent les cinq décisions, les questions du jury et les preuves cliquables.
- [Capture réelle de l’interface : parcours agent et candidat](Demonstration-interface-Portelune.mp4), 3 min 47,6 s, sans audio. Connexion GitHub, demande, dépôt d’un PDF d’exemple, consultation, décision et refus d’un nouveau dépôt après clôture. C’est la vidéo de secours principale.
- [Empreintes et méthode de la copie publiée](Demonstration-interface-Portelune-methode.json). L’original de l’utilisateur reste conservé hors dépôt ; la copie est compressée, avec des masques de confidentialité sur les codes, liens temporaires et éléments du bureau. La chronologie du parcours et ses résultats ne sont pas remplacés.
- [Guide oral : procédé, choix et répartition proposée](Guide-soutenance-Portelune.pdf).
- [Restitution API historique de trois minutes](Demonstration-API-Portelune-3min.mp4).
- [Méthode et empreintes de cette restitution API](Demonstration-API-Portelune-methode.json).
- [Architecture en image](architecture.svg) et [preuves](preuves.md).

La vidéo de l’interface est l’enregistrement utilisateur du 09/12/2026. Le PDF calendrier y sert de document d’exemple ; aucune pièce de candidature réelle n’est utilisée. Elle ne prouve pas à elle seule le digest de production : utiliser les preuves de livraison datées séparément. La restitution API complémentaire présente, elle, les réponses réellement enregistrées par HTTPS avec un PDF fictif sur `da9f813a1be7ec327dba99ca91f9bede2ca7fc9b` ; elle n’est pas une capture du navigateur. Ces deux vidéos ne doivent pas être confondues.

## Preuves de chaîne à préparer avant l’oral

- E1 : [PR 12 relue](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/pull/12) et [protections vérifiées](protections.json).
- E2 : identités OIDC PLAN et DEPLOY dans le [workflow](../../.github/workflows/ci.yml), identité managée et rôle limité dans [Terraform](../../terraform/main.tf) ; ne jamais afficher de jeton ni d’état Terraform brut.
- E3 : [livraison finale verte](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48397171885), commit `dc654074`, image `sha256:21601db5…`, [attestation de cette image](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/attestations/78872191), SBOM et rapport de comparaison de révision dans les artefacts du run.
- Scan bloquant : [image vulnérable refusée](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48268549743).
- E5 : [dérive détectée](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48389852016), puis [retour conforme](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48394453802). Ce sont des contrôles historiques distincts du run final.
- E4 : [rescans et procédure de correction](exploitation.md). L’astreinte nominative et la réception des notifications restent à confirmer ; aucun incident critique corrigé sous 72 h n’est inventé.

Le sujet impose trois minutes au total pour le service et un contrôle de chaîne en action, avec des runs préparés. Le film complet de secours dure 3 min 47,6 s : prévoir des extraits pour respecter le créneau, puis montrer le contrôle E5 rouge/vert déjà exécuté. Ne rien modifier en production pendant la soutenance.

## Démonstration de trois minutes

0:00–0:20 : adresse HTTPS, version réellement servie et contexte des documents fictifs.

0:20–2:30 : les treize résultats enregistrés : santé, version, OpenAPI, accès anonyme refusé, connexion réelle, création, dépôt, téléchargement vérifié, refus anonyme, décision, dépôt fermé, révocation, refus après révocation.

2:30–3:00 : digest du parcours, approbation indépendante et résultat E5. Les liens préparés prouvent l’injection d’étiquette, la détection, la restauration approuvée et le retour sans écart. Ne pas lancer un changement dangereux en direct.

## Présentation de cinq minutes

| Intervenant | Diapositives | Durée | Partie |
|---|---|---|---|
| Maxime GODIN / Dooblax | 1–2 | 1 min | Besoin, menaces du service, parcours métier |
| Maxime CHAMONT / Maxiiime78 | 3–4 | 1 min 20 | Architecture, droits, identités et protections |
| Ilyès KHEROUA / cher0ku93 | 5 et 8 | 1 min 20 | CI/CD, provenance, image servie et conclusion |
| Aymane MERDJI / ayms94 | 6–7 | 1 min 20 | Contrôles IaC, dérive et exploitation E4 |

Total : cinq minutes. Les diapositives 9–15 sont une réserve pour les questions.

Répartition orale proposée : Dooblax, service et tests ; Maxiiime78, infrastructure ; ayms94, menaces et sécurité ; cher0ku93, CI/CD, intégration et démonstration. Cela ne prétend pas attribuer l’auteur de chaque travail. Chaque membre doit comprendre les cinq décisions et les variantes : budget réduit, approbateur indisponible le week-end, CVE sans correctif, registre compromis, lien de dépôt divulgué, besoin de réseau privé.

## Limites à annoncer

Une seule identité réelle dans le rapport API Azure ; séparation entre agents et rétention testées automatiquement et en répétition locale. J+30 vérifié comme échéance, sans prétendre trente jours réellement écoulés. L’observation ARM ne couvre pas tous les champs du fournisseur. Exception réseau pédagogique jusqu’au 11/12, pas d’antivirus, budget et astreinte à confirmer. Aucun résultat d’attaque E6 ni correction critique réelle sous 72 h inventés.

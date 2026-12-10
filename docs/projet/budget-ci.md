# Budget de minutes CI : mesure du 10/12/2026

## Chiffre annoncé en séance

Le [sujet, page 2](../../enonces/Projet%20-%20Cha%C3%AEne%20DevSecOps.pdf) indique seulement un « budget de minutes d’exécution, communiqué en séance ». Le PDF renvoyé le 10 décembre est identique à celui du dépôt et ne donne aucun nombre, période ou répartition par groupe. La recherche dans les documents accessibles n’a pas retrouvé ce chiffre. **Le plafond pédagogique et son périmètre restent à confirmer ; aucune conformité à ce plafond n’est affirmée.**

## Consommation technique observée

Relevé API GitHub du **10/12/2026 à 08 h 55 min 35 s, heure de Paris**, couvrant l’historique conservé du dépôt : **120 runs**, 345 jobs listés, dont **201 jobs exécutés mesurables**, aucune erreur de lecture. Période de création des runs : du 09/12 à 09:05:24 UTC au 10/12 à 07:46:14 UTC. Les runs ultérieurs à cet instantané ne sont pas comptés.

| Famille | Minutes de jobs mesurées |
|---|---:|
| Portelune (PR / main / relances) | 93,23 |
| Azure access audit | 13,52 |
| Operations E4/E5 | 4,90 |
| Dependabot, contrôle Entra et injection E5 | 12,03 |
| **Total** | **123,68** |

Méthode : additionner completed_at − started_at des jobs terminés ayant un runner affecté, soit **7 421 secondes**. Les jobs parallèles s’additionnent ; attentes d’approbation, jobs sans runner et jobs ignorés ne sont pas assimilés à du calcul. Les tentatives sont demandées avec filter=all et les identifiants de jobs dédupliqués. Un arrondi supérieur séparé de chaque job donnerait **220 minutes** : estimation de planification, pas facture. [Synthèse](preuves/usage-ci.json), [jobs et liens sources](preuves/usage-ci-jobs.json).

## Fréquence et projection

Les cinq runs Operations observés représentent 294 secondes de jobs cumulées, soit **58,8 s/run en moyenne** ; ils incluent quatre lancements manuels et un planifié. Le [run planifié observé](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48497516743) a consommé 59 secondes de jobs. Avec quatre passages par jour, cela projette **environ 4 minutes-jobs/jour**, ou **8 minutes/jour si chaque job est arrondi séparément**, hors PR, livraisons, reprises et variations de téléchargement. Ce petit échantillon ne constitue pas un plafond garanti ; refaire le relevé après fusion des médias.

La fréquence de six heures conserve une marge pour le traitement humain E4. Construire, rescanner et attester aux étapes nécessaires, utiliser des timeouts et ne pas relancer des jobs déjà réussis limitent le travail. Réduire la fréquence sans revoir le délai de détection et d’intervention fragiliserait E4.

## Facturation GitHub et enveloppe pédagogique

Le dépôt est **public** et tous les labels de runners mesurés sont ubuntu-latest. GitHub indique que le calcul sur ses runners standards dans un dépôt public est gratuit et ne réduit pas le calcul inclus du compte : [facturation Actions](https://docs.github.com/en/billing/concepts/product-billing/github-actions), [temps des jobs](https://docs.github.com/en/actions/how-tos/monitor-workflows/view-job-execution-time). Cela ne remplace pas l’enveloppe pédagogique imposée par le formateur. Aucun relevé de facturation global de l’organisation n’a été publié ; stockage d’artefacts, registre et ressources Azure sont distincts et ne sont pas déclarés gratuits ici.

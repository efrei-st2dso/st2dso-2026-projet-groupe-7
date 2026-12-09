# Préparer la soutenance du 10 décembre 2026

Périmètre évalué : E1–E5 ; E6 retirée selon la confirmation du groupe le 09/12/2026.

Échéance : support et vidéo de secours dans `docs/projet/` avant **9 h 10, heure de Paris**. La démo doit utiliser des runs préparés. Aucun vrai document personnel.

## Démo de trois minutes à enregistrer

| Temps | Écran et démonstration |
|---|---|
| 0:00–0:35 | Agent A crée un dossier et obtient le lien de dépôt ; montrer la connexion GitHub ; ne pas montrer la session Portelune |
| 0:35–1:05 | Candidat ouvre le lien sans compte et dépose un PDF marqué « DOCUMENT FICTIF » |
| 1:05–1:40 | Agent A télécharge ; agent B ne voit pas le dossier et reçoit 404 en accès direct |
| 1:40–2:10 | Décision retenu/non retenu ; dépôt fermé ; montrer le test de rétention avec horloge simulée en précisant que ce n'est pas 30 jours écoulés en production |
| 2:10–3:00 | Ouvrir un run déjà exécuté de rejet d'une configuration dangereuse, puis le correctif vert ; afficher SHA, digest, SBOM et contrôle de version si réellement déployé |

Avant déploiement, la démo locale peut être préparée avec `scripts/demo.py`. Les identités `demo-alice`/`demo-bob` et le SQLite temporaire sont **uniquement locaux**. Ne pas présenter cette séquence comme une preuve de fonctionnement Azure.

## Présentation de cinq minutes

1. Incident client, actifs et menace IDOR (45 s).
2. Architecture et identités, OIDC et aucun secret permanent (60 s).
3. Du commit au digest réellement servi, emplacement des contrôles (90 s).
4. Dérive E5, délai de 72 h E4 et coût des scans (60 s).
5. Limites observées et état exact des preuves (45 s).

Chaque membre doit expliquer les cinq décisions et les variantes : budget réduit, indisponibilité d'un approbateur le week-end, CVE sans correctif, registre compromis, fuite d'un lien de dépôt, besoin d'un réseau privé. Répartition des parties à décider par le groupe.

## Fichiers à produire après les vrais runs

- Support final de présentation, cohérent avec l'état réellement atteint.
- Vidéo de secours de la démonstration, sans jeton ni donnée réelle.
- Liens de PR/commits/runs et rapports choisis dans `preuves.md`.
- Captures des protections GitHub et rapprochement image/code.

Ces fichiers n'ont pas été fabriqués ici : filmer un déploiement inexistant produirait une fausse preuve. Le présent document est le scénario de préparation, pas le support final ni une vidéo.

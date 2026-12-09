# Menaces

## Périmètre

Coffre de documents de test pour une agence locative : dépôt anonyme par lien, consultation par l'agent propriétaire, décision et suppression à J+30. Frontière de confiance entre candidat, API, identité Entra, Blob privé et chaîne GitHub/Azure. Méthode : actifs → acteurs/points d'entrée → scénarios → impact/probabilité → contrôles. P1 = fuite ou compromission de production ; P2 = disponibilité et exploitation. Architecture cible, pas encore déployée.

## Menaces retenues

| Menace | Cible (service ou chaîne) | Exigence concernée | Priorité | Contrôle qui la couvre |
|---|---|---|---|---|
| Usurpation d'agent ou accès direct au dossier d'un autre agent (IDOR) | API / documents | Service, E2 | P1 | JWT signé RS256, tenant/audience/scope/expiration vérifiés, liste d'agents, contrôle du propriétaire à chaque lecture/décision ; tests croisés |
| Lien de dépôt volé, deviné ou présent dans les logs | Candidat / API / journalisation | Service, E2 | P1 | 256 bits aléatoires, empreinte SHA-256 seulement en stockage, secret dans le fragment du lien puis en en-tête, pas d'accès en lecture, durée 7 jours, fermé à la décision |
| ESN ou salarié livrant seul un changement malveillant | Dépôt / pipeline / Azure | E1 | P1 | PR et revue, validation du dernier envoi, contrôles requis, environnement production approuvé par un autre salarié, interdiction d'auto-approbation et du contournement administrateur ; scénario : Dooblax ESN, trois autres comptes salariés |
| Vol d'un secret de déploiement ou extension des droits du job | Pipeline / plateforme | E2 | P1 | OIDC avec sujets exacts fournis, séparation plan/déploiement, permission id-token par job, identité managée runtime, aucun secret Azure permanent |
| Substitution d'image, dépendance ou action compromise | Dépôt / registre / livraison | E3, E4 | P1 | Dépendances hashées, actions épinglées au commit, base Docker par digest, scan avant publication, SBOM, attestation, déploiement par digest et comparaison au runtime |
| Dépendance vulnérable après la livraison | Image en production | E4 | P1 | Rescan du digest déployé toutes les 6 h, Dependabot quotidien, astreinte et escalade <72 h ; calendrier et réception des notifications à prouver |
| Blob public, HTTP ou rôle excessif ; changement manuel | Terraform / Azure | E5 | P1 | Validation, tests négatifs, politique sur le plan exact appliqué ; détection de dérive toutes les 6 h, aucune correction manuelle |
| Brute force, exploration des identifiants, erreurs répétées | API publique / exploitation | E6 | P2 | Refus 401/403/404 audités sans jeton, métriques Azure : 10 refus d'un même code en 5 min → groupe d'action email ; test de notification à effectuer |
| Saturation ou fichier malveillant | Upload / navigateur agent | Service, E6 | P2 | 5 Mo, 10 fichiers, signature PDF/PNG/JPEG, noms de stockage aléatoires, téléchargement forcé, CSP ; pas d'antivirus ni de WAF dans ce budget de démo |
| Documents conservés après échéance / purge en échec | Blob / job de purge | Service | P1 | Refus d'accès dès J+30, purge horaire idempotente, pas de versioning ni soft-delete ; reprise au prochain job, délai physique <1 h si job sain |

Risque proposé, à faire approuver : endpoint réseau Blob public mais accès aux données privé par identité (AZU-0012, exception ciblée jusqu'au 11/12/2026). Un Private Endpoint exigerait un réseau dédié absent de l'environnement partagé. Données de test exclusivement ; aucune acceptation pour un service réel. Limites : vol d'un jeton d'agent autorisé, attaque distribuée lente, absence d'antivirus, absence d'astreinte nominative confirmée.

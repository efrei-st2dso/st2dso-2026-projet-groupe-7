# API Portelune et authentification

L’API REST est intégrée à Flask. Sa description OpenAPI 3 est servie par `/openapi.json` et versionnée dans `portelune/static/openapi.json`. OAuth identifie la personne ; l’API décide ensuite quels dossiers elle peut lire ou modifier. Aucun endpoint ne permet au navigateur de choisir le propriétaire d’un dossier.

## Connexion réelle des agents

1. Depuis le site Portelune, cliquer sur « Se connecter avec GitHub ». Le navigateur appelle `POST /auth/device`, avec origine exacte, JSON et en-tête `X-Portelune-Request: 1`.
2. Portelune demande un code à l’application OAuth dédiée, sans scope de dépôt, d’organisation ou d’email. Le site affiche le code utilisateur et un lien fixe vers `https://github.com/login/device`. Le code confidentiel du fournisseur reste dans un blob privé temporaire.
3. L’utilisateur valide lui-même sur GitHub le code qu’il vient de demander. Ne pas approuver un code reçu d’un tiers. Le navigateur interroge `POST /auth/device/poll` avec son challenge privé ; le serveur impose l’intervalle et un verrou optimiste partagé entre workers.
4. Après validation, le serveur utilise temporairement le jeton GitHub pour lire `/user`, vérifie l’identifiant numérique et le type User, puis écarte les jetons GitHub et de renouvellement. Il refuse tout scope inattendu.
5. Il retourne une session Portelune aléatoire de 256 bits, valable une heure. Seule son empreinte est persistée. Le navigateur garde le secret en mémoire et l’envoie à l’API dans `Authorization: Bearer …`. Un PAT ou un jeton GitHub fourni directement est refusé.
6. `POST /auth/logout` révoque la session. Une réponse de connexion arrivant après déconnexion est révoquée sans devenir active. Les réponses et liens affichés d’un compte précédent sont effacés.

Le mode OAuth Device Authorization est choisi pour ce prototype sans secret client et sans droits d’administration Entra. Pour un service réel, privilégier un parcours web standard revu et un fournisseur d’identité métier ; le risque de phishing au code fait partie des limites de cette démonstration.

## Autorisations

Comptes employés vérifiés publiquement sur GitHub : cher0ku93 `104194626`, Maxiiime78 `124362575`, ayms94 `134039655`. L’ESN Dooblax `125288108` est exclue. Les changements de noms de connexion ne changent pas ces identifiants. La configuration et la politique du plan exigent au moins deux salariés ; ni un inconnu ni l’ESN ne peuvent y être ajoutés silencieusement.

## Ressources métier

| Méthode et route | Autorisation | Résultat |
|---|---|---|
| POST /api/cases | Session agent | Crée une demande et son lien de dépôt de sept jours |
| GET /api/cases | Session agent | Liste uniquement les dossiers de cet agent |
| POST /api/deposits/{case_id} | X-Deposit-Token | Dépôt multipart : PDF/PNG/JPEG, 5 Mio, dix documents |
| GET /api/cases/{case_id}/documents/{file_id} | Session du propriétaire | Téléchargement forcé ; 404 pour un autre agent |
| POST /api/cases/{case_id}/decision | Session du propriétaire | retained/rejected ; dépôt fermé, rétention trente jours |
| GET /healthz | Public | État du processus |
| GET /version | Public | Commit et pipeline de l’image |

Les erreurs sont génériques ; aucun document, jeton ou adresse personnelle n’est journalisé. Les sessions, challenges et compteurs expirés sont nettoyés par la tâche de purge horaire ; leur expiration est appliquée immédiatement à la lecture. Le démarrage OAuth est limité à trente demandes par fenêtre globale de dix minutes afin de limiter les appels externes ; ce plafond protège un petit prototype et peut affecter sa disponibilité en cas d’abus.

## Conservation de l’accès Azure

Les variables Azure et la fédération OIDC fournies restent inchangées. Entra continue d’authentifier les identités du pipeline et l’identité managée accède aux blobs. Seul le fournisseur de connexion des agents change. La nouvelle infrastructure ajoute un troisième conteneur Blob privé `auth`, jamais un registre de jetons public.

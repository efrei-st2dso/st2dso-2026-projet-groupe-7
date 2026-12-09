# Mise en service : prérequis réels

E6 retirée du sujet le 09/12/2026. Le déploiement ne dépend plus d’une adresse d’alerte ni de ressources Azure de notification.

État au 9 décembre 2026 : **premier déploiement Azure vérifié** dans le run [48380396947](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48380396947), approuvé par ayms94. Le parcours OAuth et API HTTPS a également réussi avec un PDF fictif. Les étapes ci-dessous décrivent la procédure ; les contrôles d’exploitation et la démonstration E5 restent à finaliser. Ne jamais copier de token Azure, secret ou tfstate dans le dépôt ou une discussion.

## 1. GitHub et séparation des personnes

Comptes connus : Maxime Godin `Dooblax`, Maxime Chamont `Maxiiime78`, Aymane Merdji `ayms94`, Ilyès Kheroua `cher0ku93`. Rôles du scénario choisis sur instruction d’Ilyès le 08/12/2026 : **Dooblax = intervenant ESN** ; **Maxiiime78, ayms94, cher0ku93 = salariés approbateurs**. Il s’agit d’une répartition pour l’exercice, pas d’une affirmation sur leurs employeurs réels.

Un administrateur du dépôt doit :

1. Protéger `main` : PR obligatoire, au moins une revue, annuler les revues après nouvel envoi, approbation du dernier envoi par une autre personne, contrôles `quality` et, après configuration Azure, `azure-plan`. Aucun push direct/force, suppression ou bypass administrateur.
2. Créer l'environnement **`production`**. Autoriser uniquement `main`, désigner les salariés approbateurs, interdire l'auto-approbation et le bypass. L'ESN n'est pas approbateur et n'a aucun accès Azure de production. Vérifier également l'absence de droits hérités par équipe.
3. Protéger les modifications de `.github/workflows/`, `scripts/check_plan.py`, `terraform/`, `.trivyignore.yaml` et des fichiers de dépendances par une revue salariée ; CODEOWNERS fourni avec les trois salariés ; activer « Require review from Code Owners ».
4. Tester avec deux comptes : un auteur ne peut pas approuver son propre déploiement ; l'ESN peut proposer une PR mais ne peut pas produire un job de déploiement approuvé. Ne pas utiliser une dérogation pour la démo.
5. Vérifier les règles actives (pas seulement un fichier déclaratif). Déposer des captures sans informations sensibles et leurs dates dans `docs/projet/preuves/`, puis renseigner `.github/release-policy.json` et les variables ci-dessous. Ne mettre `PROTECTIONS_VERIFIED=true` qu'après cette vérification et revue de l'exception réseau.

Le dépôt observé est public : les protections d'environnement sont donc disponibles selon la [documentation GitHub](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments). Les règles et les rôles effectifs ont été appliqués et relus le 09/12/2026 ; voir [la preuve de configuration](protections.json).

## 2. Variables du dépôt

Les variables Azure déjà annoncées par le formateur sont documentées dans `AZURE.md`. Les identifiants seuls ne sont pas des secrets ; ne pas créer de mot de passe de service principal.

| Variable supplémentaire | Valeur à obtenir / vérifier |
|---|---|
| `PORTELUNE_OAUTH_CLIENT_ID` | `Ov23li7xmjae8appnyTe`, client ID public de l’application GitHub créée et vérifiée |
| `AGENT_GITHUB_IDS` | `[104194626,124362575,134039655]`, identifiants salariés vérifiés sur GitHub ; ESN exclue |
| `ESN_LOGIN` | Fixé à `Dooblax` dans le workflow |
| `RELEASE_APPROVERS` | Fixé à `["Maxiiime78","ayms94","cher0ku93"]` dans le workflow ; configurer ces mêmes comptes dans `production` |
| `PROTECTIONS_VERIFIED` | `true` uniquement après vérification des règles actives et des rôles ; laisser absent sinon |

`AZURE_LOCATION` doit être `francecentral`, le groupe `rg-st2dso-projet-groupe-7`, l'environnement celui fourni `cae-st2dso-partage`. Les sujets OIDC personnalisés contiennent les identifiants stables de l'organisation/dépôt : conserver exactement les sujets fédérés décrits dans `AZURE.md`. Ne pas recréer les identités ni modifier les fédérations.

## 3. Identité des agents

Le groupe a choisi GitHub OAuth Device Flow après le refus réel de Microsoft Graph avec l’identité de plan, le compte invité et l’identité DEPLOY. L’application OAuth « Portelune - Groupe 7 », appartenant à cher0ku93, est enregistrée avec Device Flow et expiration activés. Aucun secret client généré, aucun scope de dépôt, d’organisation ou d’email demandé. Le groupe n’a pas élargi ses droits Entra.

Le site demande un code utilisateur, puis l’utilisateur le valide lui-même sur GitHub. Le serveur lit l’identité numérique depuis GitHub et autorise uniquement les salariés configurés. Il écarte les jetons GitHub et retourne une session Portelune de 256 bits valable une heure, dont seule l’empreinte est conservée. Le navigateur garde le secret en mémoire. Voir [le contrat de l’API](api.md). Les identités fictives restent exclusivement locales ; en production les variables incomplètes, un inconnu et l’ESN sont refusés.

Le callback requis pour l’inscription GitHub est l’URL exacte du projet `/auth/callback`. Le flux choisi n’utilise pas ce callback ; cette route retire tout paramètre en redirigeant vers l’accueil sans créer de session. Les retours OAuth sont exclusivement traités dans les échanges serveur. Ne pas journaliser ou filmer les secrets de session, device_code ou jetons GitHub. Le code utilisateur doit provenir d’une connexion que l’utilisateur vient de démarrer sur Portelune.

## 4. Première exécution et registre

1. Publier cette implémentation dans une branche, ouvrir une PR et faire exécuter `quality`. Aucun Docker Desktop requis.
2. Faire fusionner selon la protection ; lancer **Azure access audit (read only)** sur `main`. Conserver le run et les rapports filtrés. Cela prouve une connexion OIDC de lecture, pas encore tous les droits de déploiement.
3. Sur `main`, le job `image` construit, scanne puis publie dans `ghcr.io/efrei-st2dso/st2dso-2026-projet-groupe-7`. Le dépôt/organisation doit autoriser la publication de packages par Actions. La première publication GHCR peut être privée : un propriétaire doit autoriser la visibilité publique de ce package de code uniquement. Si cette visibilité n'est pas autorisée, faire valider une variante ACR Tasks au lieu d'ajouter un mot de passe.
4. La production teste le pull **sans identifiant** avant toute connexion Azure. Si le package est privé, le job échoue sans créer de ressource.
5. Après revue indépendante de la variante OAuth et confirmation des variables et protections, le job `azure-plan` utilise l'identité de lecture. Son tout premier plan peut employer un digest zéro **uniquement pour visualiser la création** ; ce plan n'est jamais appliqué. Le job de production planifie séparément avec le digest réellement construit, puis applique exclusivement ce fichier binaire après contrôle.
6. Un autre salarié approuve `production`. OIDC deploy et Terraform créent les ressources prévues. Aucune commande de mutation Azure ni `terraform apply` depuis le Mac.
7. Vérifier `/healthz`, `/version`, digest de la révision, parcours de deux agents, refus candidat en lecture, exécution de purge. Une validation Terraform locale ne prouve pas les quotas, RBAC conditionnels, restrictions Azure ou délais de propagation.

## 5. Coûts et limites

Pas d'environnement supplémentaire, VM, SKU Premium, WAF ou Defender payant. Standard LRS, application à zéro au repos, maximum deux réplicas ; job de purge court chaque heure. GHCR/Actions soumis aux quotas du dépôt et à la politique de l'organisation. Stockage et exécution peuvent être facturés : coût réel à vérifier dans le budget commun avant livraison.

Estimation de planification, non mesurée : PR 3–8 minutes ; main avec image/plan/déploiement 10–25 minutes cumulées de jobs ; surveillance quatre fois par jour environ 8–20 minutes/jour. Le premier téléchargement de bases de scan peut coûter davantage. Le budget de séance n'a pas été communiqué. Ajuster les fréquences selon les mesures réelles ; conserver la marge de détection et d'intervention pour E4.

## Références de conception

- [Ressource Container App Terraform](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/container_app)
- [Advisory officiel Trivy : utiliser des versions saines et épinglées](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23) ; action 0.35.0 au commit officiel, binaire 0.76.1 fixé explicitement. Les checksums des outils locaux ont été vérifiés avant exécution.

## Trace de l’option Entra abandonnée

Le run `48364350152` a été approuvé et exécuté : Azure/login DEPLOY réussit, le groupe du projet et l’environnement partagé sont lisibles, puis Microsoft Graph refuse la lecture des applications (HTTP 403). La preuve est conservée dans `entra-audit.json`. L’option Entra pour les comptes agents est retirée du code, sans modifier la fédération Azure du pipeline. Aucune inscription Entra fictive et aucune réutilisation de l’identité de déploiement comme compte agent.

L’attribution Blob cible l’identité managée nouvellement créée. Le fournisseur reçoit `skip_service_principal_aad_check=true`, option officielle pour éviter une vérification d’annuaire lors de sa propagation et déclarer le type ServicePrincipal. Les droits Azure et les conditions RBAC du formateur continuent de s’appliquer ; aucune permission Graph n’est accordée. [Documentation HashiCorp](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/role_assignment).

## Observation du stockage après le premier déploiement

Le premier contrôle d’exploitation `48382857773` a rescanné avec succès le digest déployé, mais le rafraîchissement Terraform a échoué avant de produire un rapport de dérive. Ce résultat n’est pas présenté comme une dérive détectée.

Le fournisseur AzureRM 4.81.0 interroge par défaut les services Queue et site statique par le plan de données, même quand Portelune ne les configure pas. L’identité PLAN a les droits de lecture ARM fournis par le cours ; on ne lui ajoute pas de droits de données. Le paramètre officiel `features.storage.data_plane_available=false` limite ces sondes héritées. Blob, ses propriétés et ses conteneurs restent gérés et observés par les API ARM ; aucun `-refresh=false`, aucune clé et aucun changement de rôle. Les services Queue et site statique ne font pas partie du service évalué. Le prochain plan réel et le prochain contrôle d’exploitation doivent valider la correction.

Références : [paramètre du fournisseur](https://github.com/hashicorp/terraform-provider-azurerm/blob/v4.81.0/internal/provider/features.go), [lectures ARM et sondes de données](https://github.com/hashicorp/terraform-provider-azurerm/blob/v4.81.0/internal/services/storage/storage_account_resource.go). En cas d’erreur, les workflows publient seulement des catégories connues ; ni sortie brute du fournisseur, ni jeton, ni tfstate.

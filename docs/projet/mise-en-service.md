# Mise en service : prérequis réels

E6 retirée du sujet le 09/12/2026. Le déploiement ne dépend plus d’une adresse d’alerte ni de ressources Azure de notification.

État au 9 décembre 2026 : **premier déploiement Azure vérifié** dans le run [48380396947](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48380396947), approuvé par ayms94. Le parcours OAuth et API HTTPS a également réussi avec un PDF fictif. Les contrôles d’exploitation et la démonstration E5 ont ensuite été vérifiés ; les étapes ci-dessous décrivent la procédure. Ne jamais copier de token Azure, secret ou tfstate dans le dépôt ou une discussion.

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

Mesure du 10/12 à 08 h 55 sur l’historique conservé : **123,68 minutes-jobs** (120 runs, 201 jobs mesurables), ou 220 minutes avec arrondi séparé par job ; Operations projette environ 4 minutes-jobs/jour à quatre passages quotidiens (8 avec arrondi), hors livraisons et reprises. Le dépôt public utilise des runners standards dont le calcul est gratuit selon GitHub ; le plafond pédagogique annoncé en séance reste à retrouver, car le PDF ne le chiffre pas : [méthode, sources et limites](budget-ci.md).

## Références de conception

- [Ressource Container App Terraform](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/container_app)
- [Advisory officiel Trivy : utiliser des versions saines et épinglées](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23) ; action 0.35.0 au commit officiel, binaire 0.76.1 fixé explicitement. Les checksums des outils locaux ont été vérifiés avant exécution.

## Trace de l’option Entra abandonnée

Le run `48364350152` a été approuvé et exécuté : Azure/login DEPLOY réussit, le groupe du projet et l’environnement partagé sont lisibles, puis Microsoft Graph refuse la lecture des applications (HTTP 403). La preuve est conservée dans `entra-audit.json`. L’option Entra pour les comptes agents est retirée du code, sans modifier la fédération Azure du pipeline. Aucune inscription Entra fictive et aucune réutilisation de l’identité de déploiement comme compte agent.

L’attribution Blob cible l’identité managée nouvellement créée. Le fournisseur reçoit `skip_service_principal_aad_check=true`, option officielle pour éviter une vérification d’annuaire lors de sa propagation et déclarer le type ServicePrincipal. Les droits Azure et les conditions RBAC du formateur continuent de s’appliquer ; aucune permission Graph n’est accordée. [Documentation HashiCorp](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/role_assignment).

## Observer avec les droits de lecture fournis

Le premier contrôle d’exploitation `48382857773` a rescanné avec succès le digest déployé, mais le rafraîchissement Terraform a échoué avant de produire un rapport de dérive. La lecture de la PR 10 confirme un refus d’autorisation après déploiement ; il ne s’agit pas d’une dérive détectée.

AzureRM 4.81.0 appelle inconditionnellement `ListSecrets` pour lire Container Apps et ses jobs, même sans secret configuré. L’identité PLAN a les droits Reader prévus par le cours, qui n’accordent pas ces actions. Aucun élargissement de rôle ni utilisation de DEPLOY dans une PR.

La prévisualisation PR/main utilise donc `terraform plan -refresh=false` depuis l’état sauvegardé. Elle est clairement identifiée comme une prévisualisation et n’est jamais appliquée. En parallèle, un observateur effectue uniquement des GET ARM et compare huit ressources gérées à cet état : tags, identité, rôle Blob, stockage privé/TLS/clés/rétention, image, environnement, conteneurs/variables, ingress, trafic, échelle, sondes et purge. Les noms de secrets déclarés suffisent à détecter une configuration interdite ; aucune lecture de leur valeur. Une erreur de lecture fait échouer le contrôle ; une dérive est archivée et peut faire l’objet de la réconciliation revue.

En exploitation, le même observateur échoue en cas de différence ou d’erreur. Il ne s’agit plus d’un refresh-only Terraform complet : les champs calculés propres au fournisseur et les services Queue/site statique inutilisés sont hors périmètre. Le fournisseur reçoit aussi `features.storage.data_plane_available=false` pour éviter ses sondes héritées de ces deux services.

**La production conserve son plan complet avec rafraîchissement**, sous l’identité DEPLOY après approbation indépendante ; sa politique est vérifiée sur le fichier binaire réellement appliqué. La détection, la restauration approuvée et le retour sans écart ont ensuite été réellement exécutés ; voir le registre des preuves. Aucun état, plan intégral ou journal brut n’est archivé.

Références : [lecture Container App avec ListSecrets](https://github.com/hashicorp/terraform-provider-azurerm/blob/v4.81.0/internal/services/containerapps/container_app_resource.go), [lecture Job avec ListSecrets](https://github.com/hashicorp/terraform-provider-azurerm/blob/v4.81.0/internal/services/containerapps/container_app_job_resource.go), [paramètre storage](https://github.com/hashicorp/terraform-provider-azurerm/blob/v4.81.0/internal/provider/features.go).

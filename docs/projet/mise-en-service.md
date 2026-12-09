# Mise en service : prérequis réels

E6 retirée du sujet le 09/12/2026. Le déploiement ne dépend plus d’une adresse d’alerte ni de ressources Azure de notification.

État au 9 décembre 2026 : **non déployé**. Ces étapes préparent un déploiement par pipeline ; elles ne constituent pas une preuve d'exécution. Ne jamais copier de token Azure, secret ou tfstate dans le dépôt ou une discussion.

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
| `ENTRA_AUDIENCE` | Client ID UUID de l’API Entra v2, également utilisé par la SPA ; scope `api://CLIENT_ID/access_as_agent` |
| `AGENT_OBJECT_IDS` | Tableau JSON des identifiants objets des agents de test autorisés, ex. format `["UUID"]` sans inventer les UUID |
| `ESN_LOGIN` | Fixé à `Dooblax` dans le workflow |
| `RELEASE_APPROVERS` | Fixé à `["Maxiiime78","ayms94","cher0ku93"]` dans le workflow ; configurer ces mêmes comptes dans `production` |
| `PROTECTIONS_VERIFIED` | `true` uniquement après vérification des règles actives et des rôles ; laisser absent sinon |

`AZURE_LOCATION` doit être `francecentral`, le groupe `rg-st2dso-projet-groupe-7`, l'environnement celui fourni `cae-st2dso-partage`. Les sujets OIDC personnalisés contiennent les identifiants stables de l'organisation/dépôt : conserver exactement les sujets fédérés décrits dans `AZURE.md`. Ne pas recréer les identités ni modifier les fédérations.

## 3. Identité des agents

Les identités du pipeline ne sont pas les comptes des agents de l'application. Le groupe doit provisionner ou configurer l’authentification et les comptes de test. L’implémentation actuelle utilise une inscription API Entra, des jetons v2 et le scope délégué `access_as_agent`. Vérifier les droits de l’identité de déploiement avant de conclure qu’un administrateur Entra est nécessaire : le refus observé jusqu’ici concerne uniquement l’identité de plan. Si les droits d’annuaire requis ne sont pas disponibles, demander une délégation adaptée ou choisir un mécanisme d’authentification compatible avec le périmètre autorisé. L'application vérifie signature RS256, émetteur, audience, tenant, temps et identifiant objet. Aucun endpoint ne fait confiance à un simple `X-MS-CLIENT-PRINCIPAL-ID`.

L’interface de production utilise le bouton « Se connecter avec Microsoft », via MSAL Browser officiel 5.31.1 servi depuis l’application et verrouillé par version, intégrité npm et empreintes des fichiers. Le flux est une autorisation par code avec PKCE, sans secret client ; les jetons restent en mémoire. Le callback `/auth/callback` contient uniquement le pont Microsoft. Le champ d’identité fictive n’existe que dans la démo locale. Le parcours avec le vrai tenant reste à vérifier avant de le déclarer fonctionnel.

Après revue et fusion de la finalisation, lancer **Entra project registration** sur main, opération `audit`. Un autre salarié doit approuver ce job de production. Il utilise `AZURE_CLIENT_ID_DEPLOY`, lit le groupe et le domaine réel de l’environnement partagé, puis vérifie l’accès Microsoft Graph. Si les droits sont suffisants, lancer `configure` après approbation : inscription mono-tenant, jetons v2, scope délégué `access_as_agent`, callback HTTPS exact du projet, aucune clé ni mot de passe. Le script refuse les callbacks hors projet et les remplacements de configurations existantes inattendues. Il ne modifie aucun droit d’annuaire. Renseigner `ENTRA_AUDIENCE` avec le client ID UUID obtenu ; la SPA et l’API utilisent cette inscription unique. Le refus de lecture Graph du compte invité a été constaté ; les droits de déploiement restent à mesurer par ce workflow.

## 4. Première exécution et registre

1. Publier cette implémentation dans une branche, ouvrir une PR et faire exécuter `quality`. Aucun Docker Desktop requis.
2. Faire fusionner selon la protection ; lancer **Azure access audit (read only)** sur `main`. Conserver le run et les rapports filtrés. Cela prouve une connexion OIDC de lecture, pas encore tous les droits de déploiement.
3. Sur `main`, le job `image` construit, scanne puis publie dans `ghcr.io/efrei-st2dso/st2dso-2026-projet-groupe-7`. Le dépôt/organisation doit autoriser la publication de packages par Actions. La première publication GHCR peut être privée : un propriétaire doit autoriser la visibilité publique de ce package de code uniquement. Si cette visibilité n'est pas autorisée, faire valider une variante ACR Tasks au lieu d'ajouter un mot de passe.
4. La production teste le pull **sans identifiant** avant toute connexion Azure. Si le package est privé, le job échoue sans créer de ressource.
5. Après confirmation des variables et protections, le job `azure-plan` utilise l'identité de lecture. Son tout premier plan peut employer un digest zéro **uniquement pour visualiser la création** ; ce plan n'est jamais appliqué. Le job de production planifie séparément avec le digest réellement construit, puis applique exclusivement ce fichier binaire après contrôle.
6. Un autre salarié approuve `production`. OIDC deploy et Terraform créent les ressources prévues. Aucune commande de mutation Azure ni `terraform apply` depuis le Mac.
7. Vérifier `/healthz`, `/version`, digest de la révision, parcours de deux agents, refus candidat en lecture, exécution de purge. Une validation Terraform locale ne prouve pas les quotas, RBAC conditionnels, restrictions Azure ou délais de propagation.

## 5. Coûts et limites

Pas d'environnement supplémentaire, VM, SKU Premium, WAF ou Defender payant. Standard LRS, application à zéro au repos, maximum deux réplicas ; job de purge court chaque heure. GHCR/Actions soumis aux quotas du dépôt et à la politique de l'organisation. Stockage et exécution peuvent être facturés : coût réel à vérifier dans le budget commun avant livraison.

Estimation de planification, non mesurée : PR 3–8 minutes ; main avec image/plan/déploiement 10–25 minutes cumulées de jobs ; surveillance quatre fois par jour environ 8–20 minutes/jour. Le premier téléchargement de bases de scan peut coûter davantage. Le budget de séance n'a pas été communiqué. Ajuster les fréquences selon les mesures réelles ; conserver la marge de détection et d'intervention pour E4.

## Références de conception

- [Ressource Container App Terraform](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/container_app)
- [Advisory officiel Trivy : utiliser des versions saines et épinglées](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23) ; action 0.35.0 au commit officiel, binaire 0.76.1 fixé explicitement. Les checksums des outils locaux ont été vérifiés avant exécution.

## Blocage Entra observé après approbation

Le workflow Entra a été approuvé et exécuté : Azure/login DEPLOY réussit, le groupe du projet et l’environnement partagé sont lisibles, puis Microsoft Graph refuse la lecture des applications (HTTP 403). La répétition du même job ne constitue pas un correctif. Faire configurer l’inscription Portelune par un administrateur autorisé ou obtenir une délégation adaptée au projet. Ne pas demander Global Administrator ni Directory.ReadWrite.All par défaut. Le groupe reste responsable du code, du contrôle des scopes et de la liste des agents. Aucun identifiant d’API fictif ni réutilisation de l’identité de déploiement comme application de connexion.

Callback exact issu du domaine Azure vérifié : `https://projet-g7-portelune.wonderfulcliff-67725120.francecentral.azurecontainerapps.io/auth/callback`. Une seule inscription mono-tenant suffit pour la SPA et l’API actuelles ; retourner son client ID UUID et les identifiants objets des comptes de test autorisés. Aucun secret client n’est requis.

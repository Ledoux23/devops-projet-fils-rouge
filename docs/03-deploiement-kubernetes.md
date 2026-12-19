# Projet Fil Rouge DevOps – IC GROUP
## Étape 3 : Déploiement et orchestration avec Kubernetes

## 1. Objectif

Cette étape consiste à déployer l'infrastructure applicative IC GROUP sur un cluster Kubernetes local avec Minikube.

L'objectif est de reprendre l'architecture précédemment réalisée avec Docker Compose et de la transposer dans Kubernetes en utilisant :

- Les Deployments pour gérer les applications.
- Un StatefulSet pour PostgreSQL.
- Des Services pour la communication interne.
- Des PersistentVolumeClaims pour la persistance des données.
- Une ConfigMap pour les paramètres applicatifs.
- Un Secret pour les informations sensibles.
- Ingress NGINX pour exposer les applications avec des noms de domaine.

## 2. Environnement technique

| Composant | Version / Configuration |
|---|---|
| Système de travail | Windows avec WSL2 Ubuntu 26.04 |
| Docker Desktop | 4.94.0 |
| Docker Engine | 29.8.2 |
| Kubernetes | v1.37.0 |
| Minikube | v1.39.0 |
| kubectl | v1.36.1 |
| Pilote Minikube | Docker |
| Ingress Controller | NGINX |
| Namespace | ic-group |

Minikube est installé sous Windows et utilise Docker Desktop comme pilote. Les commandes Kubernetes sont exécutées depuis WSL grâce au kubeconfig exporté depuis Windows.

Le cluster utilise le runtime containerd. Les images Docker locales ont donc été transférées explicitement dans Minikube.

## 3. Architecture déployée

L'infrastructure comporte quatre composants applicatifs et une base de données :

| Composant | Image | Ressource Kubernetes | Port |
|---|---|---|---|
| Site vitrine Flask | ic-webapp:1.0 | Deployment | 8080 |
| Odoo | odoo:13.0 | Deployment | 8069 |
| PostgreSQL | postgres:12 | StatefulSet | 5432 |
| pgAdmin | dpage/pgadmin4:8.14 | Deployment | 80 |

Les applications communiquent avec PostgreSQL via le Service interne `db`.

### Schéma logique

```text
                    NAVIGATEUR WINDOWS
                           |
              Noms de domaine locaux
                           |
                     Ingress NGINX
                           |
             +-------------+-------------+
             |             |             |
       icgroup.local  odoo.icgroup.local  pgadmin.icgroup.local
             |             |             |
         ic-webapp        Odoo          pgAdmin
         Service        Service        Service
             |             |             |
         Flask:8080     Odoo:8069      pgAdmin:80
                           |
                           |
                    Service db:5432
                           |
                       PostgreSQL
                       StatefulSet
                           |
                      postgres-pvc
```

## 4. Préparation de l'environnement

### 4.1 Vérifier le cluster

```bash
kubectl config current-context
kubectl get nodes -o wide
kubectl get pods -A
```

Le contexte utilisé est `minikube` et le nœud doit être en état `Ready`.

### 4.2 Préparer le kubeconfig dans WSL

Le kubeconfig Windows a été exporté depuis PowerShell :

```powershell
kubectl config view --raw --flatten > "$env:USERPROFILE\minikube-kubeconfig.yaml"
```

Puis copié dans WSL :

```bash
WIN_HOME=$(wslpath "$(powershell.exe -NoProfile -Command '$env:USERPROFILE' | tr -d '\r')")

mkdir -p ~/.kube

cp "$WIN_HOME/minikube-kubeconfig.yaml" ~/.kube/config

chmod 600 ~/.kube/config
```

Vérification :

```bash
kubectl config current-context
```

Résultat attendu :

```text
minikube
```

### 4.3 Charger les images dans Minikube

Les images construites ou récupérées avec Docker Desktop ont été transférées dans Minikube :

```powershell
minikube image load ic-webapp:1.0
minikube image load odoo:13.0
minikube image load postgres:12
minikube image load dpage/pgadmin4:8.14
```

Vérification :

```powershell
minikube image ls
```

Dans les manifests, `imagePullPolicy: IfNotPresent` permet d'utiliser les images déjà présentes dans le cluster.

## 5. Organisation des manifests Kubernetes

Les fichiers de déploiement sont organisés comme suit :

```text
kubernetes/
├── namespace/
│   └── namespace.yaml
│
├── config/
│   └── configmap.yaml
│
├── postgres/
│   ├── pvc.yaml
│   ├── statefulset.yaml
│   └── service.yaml
│
├── odoo/
│   ├── pvc.yaml
│   ├── deployment.yaml
│   └── service.yaml
│
├── pgadmin/
│   ├── pvc.yaml
│   ├── deployment.yaml
│   └── service.yaml
│
├── webapp/
│   ├── deployment.yaml
│   └── service.yaml
│
└── ingress/
    └── ingress.yaml
```

## 6. Namespace, ConfigMap et Secret

### 6.1 Namespace

Fichier `kubernetes/namespace/namespace.yaml`.

Le namespace `ic-group` permet d'isoler les ressources du projet.

Application :

```bash
kubectl apply -f kubernetes/namespace/namespace.yaml
```

### 6.2 ConfigMap

Fichier `kubernetes/config/configmap.yaml`.

Elle contient les URL utilisées par le site vitrine :

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: ic-group-config
  namespace: ic-group
data:
  ODOO_URL: "http://odoo.icgroup.local"
  PGADMIN_URL: "http://pgadmin.icgroup.local"
```

Application :

```bash
kubectl apply -f kubernetes/config/configmap.yaml
```

### 6.3 Secret

Les identifiants PostgreSQL et pgAdmin sont stockés dans un Secret Kubernetes.

Le Secret a été créé à partir du fichier `.env` :

```bash
kubectl create secret generic ic-group-secrets \
  --from-env-file=.env \
  --namespace=ic-group \
  --dry-run=client -o yaml | kubectl apply -f -
```

Les clés utilisées sont :

- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `PGADMIN_DEFAULT_EMAIL`
- `PGADMIN_DEFAULT_PASSWORD`

Le fichier `.env` doit rester exclu du dépôt Git.

Ne jamais afficher, publier ou versionner les mots de passe.

## 7. Déploiement de PostgreSQL

PostgreSQL constitue la base de données centrale d'Odoo.

### Ressources créées

- Un PersistentVolumeClaim de 5 Gi.
- Un StatefulSet avec une réplique.
- Un Service interne nommé `db`.

Le volume persistant est monté dans :

```text
/var/lib/postgresql/data
```

Application :

```bash
kubectl apply -f kubernetes/postgres/pvc.yaml
kubectl apply -f kubernetes/postgres/statefulset.yaml
kubectl apply -f kubernetes/postgres/service.yaml
```

Vérification :

```bash
kubectl get pvc -n ic-group
kubectl get statefulsets -n ic-group
kubectl get pods -n ic-group
kubectl get services -n ic-group
```

Test de disponibilité PostgreSQL :

```bash
kubectl exec postgres-0 -n ic-group -- \
  sh -c 'pg_isready -U "$POSTGRES_USER" -d postgres'
```

Résultat obtenu :

```text
/var/run/postgresql:5432 - accepting connections
```

Le Service `db` permet aux autres applications du namespace d'accéder à PostgreSQL sur le port 5432.

## 8. Déploiement d'Odoo

Odoo est déployé à partir de l'image `odoo:13.0`.

### Configuration

- Deployment : `odoo`
- Service : `odoo`
- Port HTTP : 8069
- Volume persistant : `odoo-pvc`
- Base de données : PostgreSQL via le Service `db`

Les variables d'environnement `HOST`, `USER` et `PASSWORD` permettent à Odoo de se connecter à PostgreSQL.

Application :

```bash
kubectl apply -f kubernetes/odoo/pvc.yaml
kubectl apply -f kubernetes/odoo/deployment.yaml
kubectl apply -f kubernetes/odoo/service.yaml
```

Vérification :

```bash
kubectl rollout status deployment/odoo -n ic-group
kubectl logs deployment/odoo -n ic-group --tail=50
```

Les logs ont confirmé :

- Le démarrage d'Odoo 13.0.
- La lecture de la configuration `/etc/odoo/odoo.conf`.
- La connexion à la base PostgreSQL via `db:5432`.
- Le démarrage du serveur HTTP sur le port 8069.

## 9. Déploiement de pgAdmin

pgAdmin permet d'administrer graphiquement PostgreSQL.

### Configuration

- Deployment : `pgadmin`
- Service : `pgadmin`
- Image : `dpage/pgadmin4:8.14`
- Port HTTP : 80
- Volume persistant : `pgadmin-pvc`

Les identifiants sont récupérés depuis le Secret Kubernetes.

Application :

```bash
kubectl apply -f kubernetes/pgadmin/pvc.yaml
kubectl apply -f kubernetes/pgadmin/deployment.yaml
kubectl apply -f kubernetes/pgadmin/service.yaml
```

Vérification :

```bash
kubectl rollout status deployment/pgadmin -n ic-group
kubectl logs deployment/pgadmin -n ic-group --tail=30
```

### Connexion de pgAdmin à PostgreSQL

Dans l'interface pgAdmin, enregistrer un serveur avec les paramètres suivants :

| Paramètre | Valeur |
|---|---|
| Host | db |
| Port | 5432 |
| Maintenance database | postgres |
| Username | odoo |
| Password | Valeur de POSTGRES_PASSWORD dans le fichier .env |

Le nom `db` correspond au Service Kubernetes PostgreSQL.

## 10. Déploiement du site vitrine Flask

Le site vitrine réutilise l'image Docker `ic-webapp:1.0`.

### Configuration

- Deployment : `ic-webapp`
- Service : `ic-webapp`
- Port HTTP : 8080
- Variables d'environnement : `ODOO_URL` et `PGADMIN_URL`, injectées depuis la ConfigMap.

Application :

```bash
kubectl apply -f kubernetes/webapp/deployment.yaml
kubectl apply -f kubernetes/webapp/service.yaml
```

Vérification :

```bash
kubectl rollout status deployment/ic-webapp -n ic-group
kubectl logs deployment/ic-webapp -n ic-group --tail=30
```

Test temporaire :

```bash
kubectl port-forward service/ic-webapp 8080:8080 -n ic-group
```

Accès :

```text
http://localhost:8080
```

La page d'accueil IC GROUP a été testée avec succès.

## 11. Configuration d'Ingress NGINX

Ingress NGINX permet d'exposer plusieurs applications à travers une entrée HTTP commune, en fonction du nom de domaine demandé.

Le contrôleur Ingress était déjà installé dans Minikube.

Vérification :

```bash
kubectl get pods -n ingress-nginx
kubectl get ingressclass
kubectl get svc -n ingress-nginx
```

Le contrôleur `ingress-nginx-controller` était en état `Running`, avec la classe `nginx`.

### 11.1 Règles de routage

Fichier `kubernetes/ingress/ingress.yaml`.

Les trois hôtes configurés sont :

| Hôte | Service backend | Port |
|---|---|---|
| icgroup.local | ic-webapp | 8080 |
| odoo.icgroup.local | odoo | 8069 |
| pgadmin.icgroup.local | pgadmin | 80 |

Application :

```bash
kubectl apply -f kubernetes/ingress/ingress.yaml
```

Vérification :

```bash
kubectl get ingress -n ic-group
kubectl describe ingress ic-group-ingress -n ic-group
```

### 11.2 Tester les règles de routage

Le contrôleur Ingress était exposé en NodePort sur le port 32080.

L'accès direct à l'adresse interne du nœud Minikube depuis WSL n'était pas disponible. Nous avons donc utilisé la commande Minikube sous Windows :

```powershell
minikube service ingress-nginx-controller -n ingress-nginx --url
```

Minikube a fourni deux adresses locales. La première, `http://127.0.0.1:52978`, a permis de tester les trois applications.

Tests :

```powershell
curl.exe -I -H "Host: icgroup.local" http://127.0.0.1:52978

curl.exe -I -H "Host: odoo.icgroup.local" http://127.0.0.1:52978

curl.exe -I -H "Host: pgadmin.icgroup.local" http://127.0.0.1:52978
```

Résultats obtenus :

| Application | Réponse HTTP | Interprétation |
|---|---|---|
| Site vitrine | 200 OK | Page servie correctement |
| Odoo | 303 SEE OTHER | Redirection vers `/web` |
| pgAdmin | 302 FOUND | Redirection vers `/login` |

Ces réponses ont confirmé le bon fonctionnement des trois règles Ingress.

### 11.3 Accès depuis le navigateur Windows

Pour obtenir un accès local stable sur le port HTTP standard, nous avons utilisé :

```powershell
kubectl port-forward -n ingress-nginx service/ingress-nginx-controller 80:80
```

Cette commande doit rester active dans un terminal PowerShell.

Le fichier Windows suivant a ensuite été modifié avec les droits administrateur :

```text
C:\Windows\System32\drivers\etc\hosts
```

Entrées ajoutées :

```text
127.0.0.1 icgroup.local
127.0.0.1 odoo.icgroup.local
127.0.0.1 pgadmin.icgroup.local
```

Les trois applications sont alors devenues accessibles depuis le navigateur :

- http://icgroup.local
- http://odoo.icgroup.local
- http://pgadmin.icgroup.local

**Remarque :** le port-forward est temporaire. Il faut conserver le terminal ouvert pour maintenir l'accès. Après un redémarrage du cluster ou de la session, il faudra relancer cette commande.

## 12. Vérifications globales

Les commandes suivantes permettent de contrôler les ressources du projet :

```bash
kubectl get all -n ic-group

kubectl get pvc -n ic-group

kubectl get ingress -n ic-group

kubectl get configmap -n ic-group

kubectl get secrets -n ic-group
```

Pour vérifier les déploiements :

```bash
kubectl rollout status deployment/odoo -n ic-group

kubectl rollout status deployment/pgadmin -n ic-group

kubectl rollout status deployment/ic-webapp -n ic-group
```

Pour consulter les logs :

```bash
kubectl logs deployment/odoo -n ic-group

kubectl logs deployment/pgadmin -n ic-group

kubectl logs deployment/ic-webapp -n ic-group
```

## 13. Points de vigilance et bonnes pratiques

- Les données PostgreSQL, Odoo et pgAdmin sont stockées sur des volumes persistants.
- Les mots de passe sont stockés dans un Secret Kubernetes et ne doivent pas être inscrits en clair dans les manifests.
- Le fichier `.env` doit être exclu de Git.
- PostgreSQL reste accessible uniquement à l'intérieur du cluster via le Service `db`.
- Les applications utilisent des Services de type `ClusterIP`.
- Ingress NGINX constitue le point d'entrée HTTP des applications.
- Les images locales doivent être chargées dans Minikube lorsque le cluster utilise un magasin d'images distinct de Docker Desktop.
- Le déploiement utilise Odoo 13.0 pour respecter les contraintes pédagogiques du projet. Cette version est ancienne et ne doit pas être considérée comme une version recommandée pour une nouvelle mise en production.

**Attention :** ne pas utiliser `kubectl delete pvc` ou supprimer les volumes sans avoir prévu une sauvegarde. La suppression des volumes persistants peut entraîner une perte de données.

## 14. Bilan de l'étape 3

L'infrastructure IC GROUP a été déployée avec succès sur Kubernetes.

Les objectifs suivants ont été atteints :

- Création et utilisation d'un namespace dédié.
- Gestion de la configuration avec ConfigMap.
- Gestion des identifiants avec Secret.
- Déploiement de PostgreSQL avec StatefulSet et stockage persistant.
- Déploiement d'Odoo et connexion à PostgreSQL.
- Déploiement de pgAdmin.
- Déploiement du site vitrine Flask.
- Création des Services Kubernetes.
- Configuration du routage HTTP avec Ingress NGINX.
- Accès aux trois applications depuis le navigateur Windows avec des noms de domaine locaux.

**Résultat final :** les trois applications sont accessibles :

- Site vitrine : http://icgroup.local
- Odoo : http://odoo.icgroup.local
- pgAdmin : http://pgadmin.icgroup.local

Cette étape valide les compétences de conteneurisation, d'orchestration Kubernetes, de gestion du stockage persistant, de configuration applicative et d'exposition de services avec Ingress.

La prochaine étape du projet consistera à automatiser les déploiements avec Jenkins et à intégrer les pratiques CI/CD.
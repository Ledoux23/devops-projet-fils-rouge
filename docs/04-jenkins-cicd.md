# Étape 4 – Intégration et déploiement continus avec Jenkins (CI/CD)

## 1. Objectif

Cette étape consiste à mettre en place une chaîne CI/CD avec Jenkins afin d'automatiser les opérations suivantes :

- Récupération du code source depuis GitHub.
- Exécution des tests automatisés de l'application Flask.
- Construction de l'image Docker.
- Publication de l'image sur Docker Hub.
- Déploiement automatique de la nouvelle version sur Kubernetes.

L'objectif est de garantir qu'une nouvelle version de l'application IC GROUP puisse être testée, construite, publiée et déployée automatiquement.

## 2. Architecture mise en place

![Architecture Jenkins](../jenkins-tools/images/jenkins-architecture.png)

Les composants utilisés sont :

| Composant | Rôle |
|---|---|
| GitHub | Hébergement du code source |
| Jenkins | Orchestration du pipeline CI/CD |
| Pytest | Tests automatisés Flask |
| Docker | Construction des images |
| Docker Hub | Registre des images |
| Kubernetes | Déploiement de l'application |

Dépôt GitHub :

`https://github.com/Ledoux23/devops-projet-fils-rouge.git`

Image Docker :

`mtt2023/ic-webapp`

## 3. Installation de Jenkins avec Docker

Jenkins est exécuté dans un conteneur Docker à partir de l'image officielle `jenkins/jenkins:lts-jdk21`.

Le Dockerfile personnalisé se trouve dans :

`jenkins-tools/Dockerfile`

Il intègre notamment :

- Git pour récupérer le code source.
- Docker CLI pour construire et publier les images.
- kubectl pour communiquer avec Kubernetes.
- Python 3 et venv pour exécuter les tests Flask.
- Les plugins Jenkins nécessaires au pipeline.

Pour construire et démarrer Jenkins depuis la racine du projet :

```bash
docker compose -f jenkins-tools/docker-compose.yml up -d --build
```

Vérifier que le conteneur fonctionne :

```bash
docker ps
```

Jenkins est accessible à l'adresse :

`http://localhost:8081`

Le volume Docker `jenkins_home` permet de conserver la configuration et les données de Jenkins.

Le socket Docker est monté dans le conteneur pour permettre à Jenkins d'utiliser le moteur Docker de l'environnement hôte.

## 4. Configuration des identifiants Jenkins

Les identifiants sensibles sont enregistrés dans le gestionnaire de credentials Jenkins.

Deux credentials ont été configurés :

| ID Jenkins | Type | Utilisation |
|---|---|---|
| `dockerhub-credentials` | Username with password | Authentification Docker Hub |
| `kubernetes-jenkins-token` | Secret text | Authentification Kubernetes |

Le credential Docker Hub utilise un Access Token avec les permissions nécessaires à la publication des images.

Le token Kubernetes est associé au ServiceAccount `jenkins-deployer`, dans le namespace `ic-group`.

Aucun mot de passe ni token ne doit être enregistré directement dans le dépôt Git ou dans le Jenkinsfile.

## 5. Configuration de l'accès Kubernetes

### 5.1 ServiceAccount et RBAC

Un ServiceAccount dédié à Jenkins a été créé dans le namespace `ic-group`.

Fichier :

`kubernetes/jenkins-rbac.yaml`

Le rôle Kubernetes limite les permissions de Jenkins aux opérations nécessaires :

- Consultation du Deployment `ic-webapp`.
- Modification de ce Deployment.
- Consultation des pods, ReplicaSets et Services.

Application de la configuration :

```bash
kubectl apply -f kubernetes/jenkins-rbac.yaml
```

Vérification des permissions :

```bash
kubectl auth can-i get deployments/ic-webapp -n ic-group
kubectl auth can-i patch deployments/ic-webapp -n ic-group
kubectl auth can-i list pods -n ic-group
kubectl auth can-i list replicasets -n ic-group
```

Les quatre commandes ont retourné `yes`.

Les permissions restent limitées au namespace `ic-group`. Jenkins ne dispose pas de droits d'administration globaux sur le cluster.

### 5.2 Connexion sécurisée

Jenkins utilise un kubeconfig temporaire généré pendant l'exécution du pipeline.

Le token Kubernetes est injecté depuis les credentials Jenkins grâce au mécanisme `withCredentials`.

Le certificat de l'autorité de certification Minikube est monté dans le conteneur Jenkins en lecture seule :

`/var/jenkins_home/.kube/minikube-ca.crt`

La validation TLS est conservée : aucune désactivation de la vérification des certificats n'est utilisée.

Le kubeconfig temporaire utilise notamment :

- `host.docker.internal` pour joindre l'API Kubernetes depuis le conteneur Jenkins.
- Le port API publié par le conteneur Minikube.
- Le certificat CA Minikube.
- `tls-server-name: localhost` pour la vérification du certificat.

### 5.3 Détection dynamique du port API Kubernetes

Le port publié par Docker pour l'API Minikube peut changer après un redémarrage du cluster.

Pour éviter de coder un port fixe dans le Jenkinsfile, le pipeline récupère automatiquement le port avec :

```bash
docker port minikube 8443/tcp
```

La commande utilisée dans le Jenkinsfile est :

```bash
API_PORT=$(docker port minikube 8443/tcp | head -n 1 | awk -F: '{gsub(/\r/, "", $NF); print $NF}')
```

Le port détecté est ensuite utilisé dans le kubeconfig temporaire :

```yaml
server: https://host.docker.internal:${API_PORT}
```

Une vérification de la connexion est effectuée avant le déploiement :

```bash
kubectl get deployment ic-webapp -n ic-group
```

Cette vérification utilise une ressource autorisée par le RBAC de Jenkins.

## 6. Gestion et renouvellement du token Kubernetes

### 6.1 Durée de validité

Le credential Jenkins `kubernetes-jenkins-token` contient un token associé au ServiceAccount `jenkins-deployer`.

Ce token est généré avec une durée demandée de 24 heures.

Il est donc nécessaire de le renouveler périodiquement pour éviter les échecs d'authentification du pipeline.

Pour ce projet, le renouvellement est effectué manuellement depuis WSL2. Aucune automatisation supplémentaire n'est nécessaire.

### 6.2 Générer un nouveau token depuis WSL

Depuis le terminal WSL, vérifier d'abord que le cluster Minikube est accessible :

```bash
kubectl get nodes
```

Générer ensuite un nouveau token :

```bash
kubectl create token jenkins-deployer \
  -n ic-group \
  --duration=24h
```

La commande retourne une chaîne de caractères correspondant au nouveau token.

Copier cette valeur pour la mettre à jour dans Jenkins.

**Important :** le token est un secret. Ne pas le publier, ne pas l'ajouter au dépôt Git et ne pas le transmettre dans les logs.

La durée effectivement accordée dépend également de la configuration du serveur Kubernetes.

### 6.3 Mettre à jour le credential Jenkins

Ouvrir Jenkins dans le navigateur :

`http://localhost:8081`

Suivre les étapes suivantes :

1. Ouvrir **Manage Jenkins**.
2. Accéder à **Credentials**.
3. Sélectionner le domaine contenant les identifiants du projet.
4. Rechercher le credential `kubernetes-jenkins-token`.
5. Ouvrir ce credential et cliquer sur **Update**.
6. Remplacer l'ancien secret par le nouveau token généré depuis WSL.
7. Enregistrer les modifications.

L'identifiant doit rester inchangé :

`kubernetes-jenkins-token`

Il n'est pas nécessaire de modifier le Jenkinsfile ni le RBAC Kubernetes lors d'un renouvellement normal.

### 6.4 Vérifier le renouvellement

Après la mise à jour du credential :

1. Ouvrir le job Jenkins `ic-group-ci-cd`.
2. Cliquer sur **Build Now**.
3. Consulter **Console Output**.
4. Vérifier que le pipeline se termine avec succès.

Résultat attendu :

```text
Pipeline CI/CD termine avec succes !
Finished: SUCCESS
```

Cette procédure permet de maintenir l'accès de Jenkins à Kubernetes sans stocker durablement le token dans le dépôt du projet.

## 7. Tests automatisés de l'application Flask

Les tests sont définis dans :

`tests/test_app.py`

Trois tests ont été développés :

1. Vérification du code HTTP 200 de la page d'accueil.
2. Vérification de la présence du nom IC GROUP.
3. Vérification de l'utilisation des URL Odoo et pgAdmin configurées par variables d'environnement.

Les dépendances de développement sont définies dans :

`requirements-dev.txt`

Exécution locale :

```bash
python -m pytest -v
```

Résultat obtenu :

```text
3 passed
```

Les tests sont également exécutés automatiquement par Jenkins avant la construction de l'image Docker.

## 8. Pipeline CI/CD

Le pipeline est défini dans le fichier `Jenkinsfile`, situé à la racine du dépôt.

Le job Jenkins créé est :

`ic-group-ci-cd`

Il est configuré en mode **Pipeline script from SCM**, avec les paramètres suivants :

- SCM : Git
- Repository URL : `https://github.com/Ledoux23/devops-projet-fils-rouge.git`
- Branch : `*/main`
- Script Path : `Jenkinsfile`

### 8.1 Les étapes du pipeline

| Stage | Description |
|---|---|
| Checkout | Récupération du code depuis GitHub |
| Tests Flask | Installation des dépendances et exécution de pytest |
| Build Docker | Construction de l'image avec un tag basé sur le commit Git |
| Push Docker Hub | Publication des tags sur Docker Hub |
| Deploy Kubernetes | Mise à jour du Deployment et vérification du rollout |

### 8.2 Versionnement des images

Le pipeline utilise l'identifiant court du commit Git comme tag Docker.

Exemple :

```text
mtt2023/ic-webapp:ffe56fe7463c
```

Le tag `latest` est également publié.

Cette méthode permet de retrouver précisément la version du code correspondant à une image déployée.

## 9. Résultats et validation

Le pipeline Jenkins `ic-group-ci-cd` s'est exécuté avec succès.

Résultat final :

```text
Pipeline CI/CD termine avec succes !
Finished: SUCCESS
```

L'image publiée et déployée a été vérifiée dans Kubernetes.

Commande :

```bash
kubectl get deployment ic-webapp -n ic-group \
  -o jsonpath='{.spec.template.spec.containers[0].image}{"\n"}'
```

Résultat obtenu lors de la dernière validation :

```text
mtt2023/ic-webapp:ffe56fe7463c
```

Vérification des pods :

```bash
kubectl get pods -n ic-group
```

État constaté :

```text
NAME                         READY   STATUS
ic-webapp-86975f76ff-8ssfz   1/1     Running
odoo-5645cc75b6-s4dx5        1/1     Running
pgadmin-74865f75b4-58npx     1/1     Running
postgres-0                   1/1     Running
```

Vérification du déploiement :

```bash
kubectl rollout status deployment/ic-webapp -n ic-group
```

Résultat :

```text
deployment "ic-webapp" successfully rolled out
```

Ces résultats confirment que la nouvelle image a été publiée puis déployée correctement sur Kubernetes.

## 10. Conclusion

L'étape 4 a permis de mettre en place une chaîne CI/CD fonctionnelle avec Jenkins.

Le processus automatise désormais les principales opérations du cycle de livraison :

- Vérification de la qualité du code.
- Construction de l'image Docker.
- Publication sur Docker Hub.
- Déploiement de la nouvelle version sur Kubernetes.
- Vérification du déploiement et du rollout.

La connexion Jenkins–Kubernetes utilise une détection dynamique du port API, un certificat CA valide et un RBAC limité aux ressources nécessaires.

La gestion du token Kubernetes repose sur un renouvellement manuel documenté depuis WSL2, avec mise à jour du credential Jenkins.

Cette architecture permet de conserver une chaîne CI/CD fonctionnelle, sécurisée et adaptée à un environnement Kubernetes local.
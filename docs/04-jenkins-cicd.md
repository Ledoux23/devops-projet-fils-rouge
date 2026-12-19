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

### 5.2 Connexion sécurisée

Jenkins utilise un kubeconfig temporaire généré pendant l'exécution du pipeline.

Le token Kubernetes est injecté depuis les credentials Jenkins.

Le certificat de l'autorité de certification Minikube est monté dans le conteneur Jenkins en lecture seule.

La validation TLS est conservée : aucune désactivation de la vérification des certificats n'est utilisée.

**Remarque :** l'accès actuel repose sur le port API local `58867` et un token de 24 heures. Ces paramètres devront être stabilisés ou renouvelés pour une exploitation durable, notamment après un redémarrage de Minikube.

## 6. Tests automatisés de l'application Flask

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

## 7. Pipeline CI/CD

Le pipeline est défini dans le fichier `Jenkinsfile`, situé à la racine du dépôt.

Le job Jenkins créé est :

`ic-group-ci-cd`

Il est configuré en mode **Pipeline script from SCM**, avec les paramètres suivants :

- SCM : Git
- Repository URL : `https://github.com/Ledoux23/devops-projet-fils-rouge.git`
- Branch : `*/main`
- Script Path : `Jenkinsfile`

### 7.1 Les étapes du pipeline

| Stage | Description |
|---|---|
| Checkout | Récupération du code depuis GitHub |
| Tests Flask | Installation des dépendances et exécution de pytest |
| Build Docker | Construction de l'image avec un tag basé sur le commit Git |
| Push Docker Hub | Publication des tags sur Docker Hub |
| Deploy Kubernetes | Mise à jour du Deployment et vérification du rollout |

### 7.2 Versionnement des images

Le pipeline utilise l'identifiant court du commit Git comme tag Docker.

Exemple :

```text
mtt2023/ic-webapp:70f665df2b4f
```

Le tag `latest` est également publié.

Cette méthode permet de retrouver précisément la version du code correspondant à une image déployée.

## 8. Résultats et validation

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
  -o=jsonpath='{.spec.template.spec.containers[0].image}{"\n"}'
```

Résultat :

```text
mtt2023/ic-webapp:70f665df2b4f
```

Vérification du pod :

```bash
kubectl get pods -n ic-group -l app=ic-webapp
```

Résultat :

```text
NAME                        READY   STATUS    RESTARTS
ic-webapp-bf8464b9f-zjxb9   1/1     Running   0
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

## 9. Conclusion

L'étape 4 a permis de mettre en place une chaîne CI/CD fonctionnelle avec Jenkins.

Le processus automatise désormais les principales opérations du cycle de livraison :

- Vérification de la qualité du code.
- Construction de l'image Docker.
- Publication sur Docker Hub.
- Déploiement de la nouvelle version sur Kubernetes.

Cette automatisation réduit les interventions manuelles et améliore la reproductibilité des déploiements.

**Point d'amélioration :** stabiliser l'accès à l'API Kubernetes et mettre en place une stratégie de renouvellement des credentials afin de rendre le pipeline plus durable.
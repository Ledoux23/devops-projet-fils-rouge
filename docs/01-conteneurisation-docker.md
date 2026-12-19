# Projet Fil Rouge DevOps – IC GROUP

## Étape 1 : Analyse et conteneurisation du site vitrine avec Docker

**Entreprise :** IC GROUP  
**Projet :** Projet Fil Rouge DevOps  
**Application :** Site web vitrine IC GROUP  
**Technologies :** Python, Flask, Docker, Gunicorn  
**Version de l'image Docker :** `ic-webapp:1.0`

---

## 1. Présentation du projet

Dans le cadre de son activité, la société IC GROUP souhaite mettre en place un site web vitrine permettant d'accéder à deux applications internes :

- **Odoo Community 13.0** : ERP permettant notamment la gestion des ventes, achats, comptabilité, inventaire et ressources humaines. Cette version intègre également un module LMS (Learning Management System) destiné à la diffusion des formations internes.
- **pgAdmin** : interface graphique permettant d'administrer les bases de données PostgreSQL utilisées par Odoo.

Le site vitrine a été développé par l'équipe de développement de l'entreprise.

L'objectif de cette première phase consiste à récupérer le code source existant, analyser son fonctionnement et conteneuriser l'application avec Docker.

Une exigence importante du cahier des charges consiste à rendre configurables les URLs des applications Odoo et pgAdmin au moyen de variables d'environnement.

### Dépôt source

https://github.com/eazytraining/projet-fils-rouge.git

---

## 2. Environnement de travail

Le projet est réalisé dans un environnement Linux sous WSL.

Les principaux outils utilisés sont :

| Outil | Utilisation |
|---|---|
| Git | Récupération du code source |
| Python | Langage de développement |
| Flask | Framework web |
| Docker | Conteneurisation |
| Gunicorn | Serveur WSGI de production |

---

## 3. Récupération du code source

Clonage du dépôt GitHub :

```bash
git clone https://github.com/eazytraining/projet-fils-rouge.git
```

Accès au répertoire du projet :

```bash
cd projet-fils-rouge
```

Installation de l'utilitaire `tree` si nécessaire :

```bash
sudo apt install tree -y
```

Affichage de l'arborescence :

```bash
tree -L 3
```

### 3.1. Structure du projet initial

```text
projet-fils-rouge/
│
├── Dockerfile
├── Projet Fil Rouge.pdf
├── Readme.md
├── app.py
├── images/
│   ├── export_var.jpeg
│   ├── offre_emploi.jpeg
│   ├── pipeline.jpeg
│   ├── releases.jpeg
│   ├── releases.txt
│   ├── server_def.jpeg
│   ├── site_vitrine.jpeg
│   └── synoptique_Kubernetes.jpeg
│
├── jenkins-tools/
│   ├── Dockerfile
│   ├── docker-compose.yml
│   ├── jenkins-install.sh
│   ├── jenkins.conf
│   └── start.sh
│
├── releases.txt
│
├── static/
│   ├── CSS/
│   │   ├── bootstrap.bundle.min.js
│   │   ├── bootstrap.esm.min.js
│   │   ├── bootstrap.min.css
│   │   ├── bootstrap.min.js
│   │   └── style.css
│   │
│   └── images/
│       ├── PgAdmin4.png
│       ├── img-icon.png
│       ├── img-icon1.png
│       ├── odoo.jpg
│       └── youtube-brands.svg
│
└── templates/
    └── index.html
```

### 3.2. Identification des principaux fichiers

| Fichier / Répertoire | Description |
|---|---|
| `app.py` | Code source de l'application Flask |
| `templates/` | Pages HTML générées par Flask |
| `static/` | Ressources statiques : CSS, JavaScript et images |
| `Dockerfile` | Fichier de construction de l'image Docker |
| `releases.txt` | Informations de version et URLs |
| `jenkins-tools/` | Ressources liées à Jenkins |

---

## 4. Analyse du fonctionnement de l'application

### 4.1. Analyse du fichier app.py

Le fichier `app.py` constitue le point d'entrée de l'application.

Le code initial utilise Flask et récupère les URLs des applications depuis les variables d'environnement :

```python
ODOO_URL = os.environ.get('ODOO_URL')
PGADMIN_URL = os.environ.get('PGADMIN_URL')
```

Ces variables permettent de configurer les liens vers Odoo et pgAdmin sans modifier le code source.

La route principale est définie avec :

```python
@app.route("/")
def main():
    return render_template(
        'index.html',
        name=socket.gethostname(),
        odoo_url=ODOO_URL,
        pgadmin_url=PGADMIN_URL
    )
```

Lorsqu'un utilisateur accède à la racine du site, Flask retourne le template `index.html`.

Les paramètres transmis au template sont :

- `name` : nom d'hôte de l'environnement d'exécution.
- `odoo_url` : URL de l'application Odoo.
- `pgadmin_url` : URL de pgAdmin.

### 4.2. Analyse du fichier index.html

Le fichier `templates/index.html` contient l'interface graphique du site vitrine.

Il utilise le moteur de templates Jinja2 intégré à Flask.

Les liens vers les applications sont dynamiques :

```html
<a href="{{ odoo_url }}">
```

```html
<a href="{{ pgadmin_url }}">
```

Les images associées aux applications sont chargées depuis le répertoire `static/images/`.

Cette organisation permet de conserver la même image Docker tout en modifiant les adresses des applications au lancement du conteneur.

### 4.3. Analyse du fichier releases.txt

Le fichier initial contient :

```text
ODOO_URL: https://odoo.comm
PGADMIN_URL: https://pgadmin.org
version: 1.0
```

Ces valeurs constituent des exemples de configuration.

Les véritables URLs seront fournies au lancement du conteneur à travers les variables d'environnement.

### 4.4. Anomalies identifiées

L'analyse du code source a permis d'identifier plusieurs points à améliorer :

- Le fichier `Dockerfile` initial était vide.
- Aucun fichier `requirements.txt` n'était présent.
- Le code Python contenait des imports inutilisés.
- Une instruction d'affichage utilisait `args.odoo_url` au lieu de `args.pgadmin_url`.
- Le démarrage de l'application devait être complété.
- Le serveur Flask intégré n'est pas adapté à une utilisation en production.

Ces constats ont conduit à une simplification du code et à l'utilisation de Gunicorn pour exécuter l'application.

---

## 5. Adaptation du code Python

Le fichier `app.py` a été simplifié afin de privilégier la configuration par variables d'environnement.

### Nouveau contenu de app.py

```python
from flask import Flask, render_template
import socket
import os

app = Flask(__name__)

# URLs des applications récupérées depuis les variables d'environnement
ODOO_URL = os.environ.get("ODOO_URL", "#")
PGADMIN_URL = os.environ.get("PGADMIN_URL", "#")


@app.route("/")
def main():
    return render_template(
        "index.html",
        name=socket.gethostname(),
        odoo_url=ODOO_URL,
        pgadmin_url=PGADMIN_URL
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
```

### Explication

- `Flask(__name__)` initialise l'application Flask.
- `os.environ.get()` récupère les variables d'environnement.
- `render_template()` génère la page HTML.
- `socket.gethostname()` récupère le nom d'hôte du conteneur.
- `app.run()` permet de démarrer l'application directement en mode développement.

En production, Gunicorn sera utilisé comme serveur WSGI.

---

## 6. Création du fichier requirements.txt

Le projet ne disposant pas de fichier de dépendances Python, nous avons créé `requirements.txt`.

Commande :

```bash
nano requirements.txt
```

Contenu :

```text
Flask==3.1.2
gunicorn==23.0.0
```

Ce fichier permet de déclarer les dépendances nécessaires à l'application.

- **Flask** : framework utilisé pour développer l'application web.
- **Gunicorn** : serveur WSGI utilisé pour exécuter Flask en production.

Le versionnage des dépendances permet de reproduire plus facilement l'environnement logiciel.

---

## 7. Création du Dockerfile

Le Dockerfile initial étant vide, nous avons créé notre propre configuration.

Commande :

```bash
nano Dockerfile
```

### Contenu du Dockerfile

```dockerfile
# Image de base Python
FROM python:3.12-slim

# Variables d'environnement Python
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Répertoire de travail
WORKDIR /app

# Installation des dépendances
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copie des fichiers de l'application
COPY app.py .
COPY templates/ templates/
COPY static/ static/

# Création d'un utilisateur non privilégié
RUN useradd --create-home --uid 10001 appuser \
    && chown -R appuser:appuser /app

USER appuser

# Port d'écoute
EXPOSE 8080

# Démarrage avec Gunicorn
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "2", "--access-logfile", "-", "--error-logfile", "-", "app:app"]
```

### 7.1. Explication des instructions

| Instruction | Rôle |
|---|---|
| `FROM` | Définit l'image de base Python 3.12 slim |
| `ENV` | Configure le comportement de Python |
| `WORKDIR` | Définit `/app` comme répertoire de travail |
| `COPY` | Copie les fichiers nécessaires dans l'image |
| `RUN` | Installe les dépendances et crée l'utilisateur |
| `USER` | Exécute l'application sans privilèges root |
| `EXPOSE` | Documente le port d'écoute 8080 |
| `CMD` | Lance Gunicorn avec deux workers |

### 7.2. Choix de sécurité

L'instruction :

```dockerfile
USER appuser
```

permet d'exécuter l'application avec un utilisateur non privilégié.

Cette pratique limite les risques liés à l'exécution d'une application directement avec les privilèges root.

L'option `--no-cache-dir` évite de conserver le cache d'installation de pip dans l'image, ce qui contribue à réduire sa taille.

---

## 8. Construction de l'image Docker

La construction de l'image a été réalisée depuis le répertoire racine du projet.

Commande :

```bash
docker build -t ic-webapp:1.0 .
```

Explication :

- `docker build` : construit une image Docker.
- `-t` : attribue un nom et un tag à l'image.
- `ic-webapp` : nom de l'image.
- `1.0` : version de l'image.
- `.` : indique que le contexte de construction est le répertoire courant.

Vérification de la création de l'image :

```bash
docker images
```

L'image `ic-webapp:1.0` est alors disponible localement.

---

## 9. Lancement du conteneur

Le conteneur a été démarré avec les variables d'environnement nécessaires.

Commande :

```bash
docker run -d \
  --name ic-webapp \
  -p 8080:8080 \
  -e ODOO_URL=http://localhost:8069 \
  -e PGADMIN_URL=http://localhost:5050 \
  ic-webapp:1.0
```

### Explication des paramètres

| Paramètre | Signification |
|---|---|
| `-d` | Exécution en arrière-plan |
| `--name` | Attribution du nom `ic-webapp` |
| `-p 8080:8080` | Publication du port 8080 |
| `-e ODOO_URL` | Configuration de l'URL Odoo |
| `-e PGADMIN_URL` | Configuration de l'URL pgAdmin |
| `ic-webapp:1.0` | Image utilisée pour créer le conteneur |

Les URLs configurées sont des adresses locales correspondant aux ports prévus pour les futurs services Odoo et pgAdmin.

Le site vitrine est accessible indépendamment du déploiement de ces deux applications.

---

## 10. Vérification du fonctionnement

Plusieurs commandes ont été utilisées pour vérifier le bon fonctionnement du conteneur.

### 10.1. Vérification des conteneurs actifs

```bash
docker ps
```

Cette commande permet de vérifier que le conteneur `ic-webapp` est démarré et que le port 8080 est publié.

### 10.2. Consultation des logs

```bash
docker logs ic-webapp
```

Cette commande permet de consulter les journaux de l'application et de vérifier le démarrage du serveur Gunicorn.

### 10.3. Test HTTP

```bash
curl http://localhost:8080
```

Cette commande permet de vérifier que le serveur web répond correctement.

La réponse HTTP contient le code HTML de la page d'accueil IC GROUP.

### 10.4. Test depuis le navigateur

L'application est également accessible depuis un navigateur web à l'adresse :

http://localhost:8080

La page d'accueil présente les deux applications :

- Odoo
- pgAdmin

Les liens sont générés dynamiquement à partir des variables d'environnement.

### 10.5. Résultat obtenu

Les quatre vérifications ont été réalisées avec succès :

- Construction de l'image Docker.
- Démarrage du conteneur.
- Consultation des logs.
- Réponse HTTP de l'application.

**Résultat : le site vitrine IC GROUP fonctionne correctement dans son conteneur Docker.**

---

## 11. Bilan de cette première étape

Cette première phase a permis de transformer une application Flask fournie par l'équipe de développement en une image Docker personnalisée.

Les principales réalisations sont :

1. Récupération et analyse du code source depuis GitHub.
2. Compréhension de l'architecture Flask et du moteur de templates Jinja2.
3. Adaptation du code Python.
4. Création du fichier `requirements.txt`.
5. Création d'un Dockerfile.
6. Installation des dépendances dans l'image.
7. Utilisation de Gunicorn comme serveur WSGI.
8. Exécution du conteneur avec un utilisateur non privilégié.
9. Configuration des URLs par variables d'environnement.
10. Validation du fonctionnement de l'application.

### Technologies et compétences acquises

| Technologie | Compétence démontrée |
|---|---|
| Git | Récupération d'un dépôt distant |
| Python | Lecture et adaptation du code |
| Flask | Compréhension du fonctionnement d'une application web |
| Docker | Construction d'une image personnalisée |
| Dockerfile | Automatisation de la construction |
| Gunicorn | Exécution d'une application Flask en production |
| Variables d'environnement | Externalisation de la configuration |
| Linux | Manipulation des fichiers et commandes système |

---

## 12. Prochaine étape : Docker Compose

La première étape a permis de conteneuriser le site vitrine indépendamment des autres applications.

La suite du projet consistera à mettre en place une architecture multi-conteneurs avec Docker Compose.

Les services à déployer seront :

- **IC Webapp** : site vitrine.
- **Odoo 13 Community** : application ERP et LMS.
- **PostgreSQL** : système de gestion de base de données.
- **pgAdmin** : interface graphique d'administration PostgreSQL.

L'objectif sera de créer un réseau Docker permettant aux différents services de communiquer entre eux, tout en assurant la persistance des données grâce aux volumes Docker.

Cette architecture constituera la première version complète de l'environnement applicatif IC GROUP.

---

**Fin de l'étape 1 – Conteneurisation du site vitrine IC GROUP avec Docker.**
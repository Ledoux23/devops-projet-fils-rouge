# Projet Fil Rouge DevOps – IC GROUP

## Étape 2 : Orchestration des services avec Docker Compose

### 1. Objectif

Après avoir conteneurisé le site vitrine Flask dans l'étape 1, l'objectif est maintenant de déployer l'ensemble des composants de l'infrastructure IC GROUP avec Docker Compose.

L'architecture regroupe quatre services applicatifs et une base de données :

- **IC Webapp** : site vitrine Flask développé en Python.
- **Odoo 13.0** : application de gestion et LMS.
- **PostgreSQL 12** : base de données utilisée par Odoo.
- **pgAdmin 4** : interface d'administration de PostgreSQL.

Docker Compose permet de décrire, configurer et démarrer tous ces conteneurs à partir d'un seul fichier YAML.

### 2. Architecture déployée

| Service | Image Docker | Port hôte | Fonction |
|---|---|---:|---|
| ic-webapp | ic-webapp:1.0 | 8080 | Site vitrine Flask |
| odoo | odoo:13.0 | 8069 | Application Odoo |
| db | postgres:12 | Non publié | Base de données |
| pgadmin | dpage/pgadmin4:8.14 | 5050 | Administration PostgreSQL |

Les services communiquent entre eux sur le réseau Docker Compose.

Les noms des services servent de noms DNS internes. Par exemple, Odoo et pgAdmin peuvent joindre PostgreSQL en utilisant le nom d'hôte `db` et le port `5432`.

### 3. Préparation de l'environnement

Vérification de la disponibilité de Docker Compose :

```bash
docker compose version
```

Le conteneur autonome de l'étape précédente a été supprimé afin d'éviter un conflit de nom ou de port :

```bash
docker rm -f ic-webapp
```

L'image `ic-webapp:1.0` a été conservée et réutilisée par Docker Compose.

### 4. Gestion des variables d'environnement

Un fichier `.env` est utilisé pour centraliser les paramètres sensibles et les identifiants des services.

Exemple de structure :

```dotenv
POSTGRES_USER=odoo
POSTGRES_PASSWORD=REMPLACER_PAR_UN_MOT_DE_PASSE_FORT

PGADMIN_DEFAULT_EMAIL=admin@icgroup.com
PGADMIN_DEFAULT_PASSWORD=REMPLACER_PAR_UN_AUTRE_MOT_DE_PASSE_FORT
```

Le fichier `.env` doit être exclu du dépôt Git afin de ne pas publier les identifiants :

```gitignore
.env
```

**Important :** les valeurs présentées ici sont des exemples. Les vrais mots de passe ne doivent jamais être publiés dans Git.

### 5. Configuration Docker Compose

Le fichier `docker-compose.yml` décrit les quatre services, leurs dépendances, leurs ports et leurs volumes.

```yaml
services:

  # Base de données PostgreSQL
  db:
    image: postgres:12
    restart: unless-stopped
    environment:
      POSTGRES_DB: postgres
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER} -d postgres"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Application Odoo
  odoo:
    image: odoo:13.0
    restart: unless-stopped
    depends_on:
      db:
        condition: service_healthy
    ports:
      - "8069:8069"
    environment:
      HOST: db
      USER: ${POSTGRES_USER}
      PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - odoo_data:/var/lib/odoo

  # Administration PostgreSQL
  pgadmin:
    image: dpage/pgadmin4:8.14
    restart: unless-stopped
    depends_on:
      db:
        condition: service_healthy
    ports:
      - "5050:80"
    environment:
      PGADMIN_DEFAULT_EMAIL: ${PGADMIN_DEFAULT_EMAIL}
      PGADMIN_DEFAULT_PASSWORD: ${PGADMIN_DEFAULT_PASSWORD}
    volumes:
      - pgadmin_data:/var/lib/pgadmin

  # Site vitrine IC GROUP
  ic-webapp:
    image: ic-webapp:1.0
    restart: unless-stopped
    ports:
      - "8080:8080"
    environment:
      ODOO_URL: http://localhost:8069
      PGADMIN_URL: http://localhost:5050

volumes:
  postgres_data:
  odoo_data:
  pgadmin_data:
```

### 6. Rôle des volumes persistants

Trois volumes nommés sont déclarés :

- `postgres_data` : conserve les données PostgreSQL.
- `odoo_data` : conserve les données et fichiers associés à Odoo.
- `pgadmin_data` : conserve la configuration de pgAdmin.

Ces volumes permettent de préserver les données lorsque les conteneurs sont arrêtés ou recréés.

Il faut éviter la commande `docker compose down -v` lorsque l'on souhaite conserver les données, car elle supprime également les volumes déclarés par le projet.

### 7. Validation de la configuration

Avant le démarrage, vérification de la configuration :

```bash
docker compose config
```

Cette commande vérifie et affiche la configuration Compose après résolution des variables d'environnement.

Démarrage des services :

```bash
docker compose up -d
```

L'option `-d` démarre les conteneurs en arrière-plan.

Pour consulter leur état :

```bash
docker compose ps
```

Pour suivre les journaux :

```bash
docker compose logs -f
```

Pour consulter uniquement les dernières lignes des journaux pgAdmin :

```bash
docker compose logs --tail=30 pgadmin
```

### 8. Correction de l'erreur pgAdmin

Lors du premier démarrage, pgAdmin ne parvenait pas à démarrer avec l'adresse :

```text
admin@icgroup.local
```

Le journal indiquait que cette adresse n'était pas considérée comme valide.

L'adresse a été remplacée dans `.env` par :

```dotenv
PGADMIN_DEFAULT_EMAIL=admin@icgroup.com
```

Le conteneur pgAdmin a ensuite été recréé pour prendre en compte la nouvelle variable d'environnement :

```bash
docker compose up -d --force-recreate pgadmin
```

Il était important de recréer le conteneur : un simple redémarrage n'aurait pas modifié les variables d'environnement déjà injectées lors de sa création.

### 9. Résultat obtenu

La commande suivante a confirmé le bon démarrage des quatre services :

```bash
docker compose ps
```

État constaté :

| Service | État |
|---|---|
| db | Up (healthy) |
| ic-webapp | Up |
| odoo | Up |
| pgadmin | Up |

Les journaux pgAdmin ont également confirmé le bon fonctionnement de l'interface :

- authentification réussie ;
- chargement de l'interface `/browser/` ;
- réponses HTTP 200 pour les ressources et requêtes observées.

### 10. Accès aux applications

Depuis le navigateur :

| Application | URL |
|---|---|
| Site vitrine IC GROUP | http://localhost:8080 |
| Odoo | http://localhost:8069 |
| pgAdmin | http://localhost:5050 |

Pour pgAdmin, l'authentification utilise l'adresse et le mot de passe configurés dans `.env`.

Pour enregistrer PostgreSQL dans pgAdmin, utiliser les paramètres suivants :

| Paramètre | Valeur |
|---|---|
| Host name/address | `db` |
| Port | `5432` |
| Maintenance database | `postgres` |
| Username | `odoo` |
| Password | Valeur de `POSTGRES_PASSWORD` dans `.env` |

Le nom `db` est utilisé car pgAdmin communique avec PostgreSQL depuis le réseau Docker Compose, et non depuis le navigateur ou la machine hôte.

### 11. Commandes utiles

```bash
# Démarrer les services
docker compose up -d

# Afficher les services
docker compose ps

# Consulter tous les journaux
docker compose logs -f

# Consulter les journaux d'un service
docker compose logs -f odoo

# Arrêter les services sans supprimer les volumes
docker compose down

# Redémarrer les services
docker compose restart

# Recréer un service après modification de sa configuration
docker compose up -d --force-recreate pgadmin
```

### 12. Bilan de l'étape

Cette étape a permis de passer d'un conteneur Flask indépendant à une architecture composée de plusieurs services interdépendants.

Les acquis techniques sont :

- utilisation de Docker Compose pour orchestrer plusieurs conteneurs ;
- configuration des services avec des variables d'environnement ;
- communication interconteneurs par résolution DNS ;
- gestion des dépendances avec `depends_on` et un healthcheck ;
- persistance des données avec des volumes nommés ;
- consultation et analyse des journaux Docker ;
- diagnostic et correction d'une erreur de configuration pgAdmin.

**Étape 2 terminée : l'environnement multi-conteneurs IC GROUP est démarré avec Docker Compose.**

La prochaine étape consiste à préparer le déploiement de cette architecture sur Kubernetes.
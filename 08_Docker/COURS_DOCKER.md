# Docker — Cours introductif

**BTS CIEL — Préparation aux TP3 à TP5**

Les blocs de commandes suivent la convention de la séquence (voir [DOCUMENT_0, § 6](DOCUMENT_0.md#6-conventions-utilisées-dans-les-documents)) : 🐳 commandes Docker exécutées depuis la machine hôte, 📦 commandes exécutées dans un conteneur.

## Objectifs

- Comprendre le fonctionnement de Docker.
- Construire une image à partir d'un `Dockerfile`.
- Créer, démarrer et administrer des conteneurs.
- Persister des données avec des volumes et des bind mounts.
- Faire communiquer plusieurs conteneurs.
- Déployer une application multi-services avec Docker Compose.
- Appliquer les principales règles de sécurité.

---

## 1. Introduction à Docker

### 1.1. Pourquoi Docker ?

Une application Python nécessite un environnement précis : version de Python, bibliothèques, dépendances système et éventuellement une base de données.

Sans Docker, cet environnement doit être installé et configuré sur chaque machine. Cela peut entraîner des problèmes de compatibilité (« ça marche sur mon ordinateur, mais pas ailleurs »).

Un environnement virtuel Python (`venv`) isole les paquets Python, mais ne garantit pas l'identité de l'ensemble du système (version de Python, bibliothèques système, services annexes).

**Docker permet de conteneuriser une application**, c'est-à-dire de réunir son code et ses dépendances dans une image reproductible.

### 1.2. Conteneurisation et virtualisation

- **Machine virtuelle (VM)** : émule une machine complète avec son propre système d'exploitation et son noyau.
- **Conteneur** : isole une application et son environnement, tout en partageant le noyau du système hôte.

| Critère | Machine virtuelle | Conteneur |
| --- | --- | --- |
| Système d'exploitation | Complet, avec son propre noyau | Partage le noyau de l'hôte |
| Taille | Importante (plusieurs Go) | Plus légère (quelques dizaines à centaines de Mo) |
| Démarrage | Plus lent (démarrage d'un système) | Rapide (démarrage d'un processus) |
| Isolation | Forte | Bonne, mais non absolue |

**Avantages de Docker :**

- Portabilité et reproductibilité.
- Isolation des applications.
- Démarrage rapide.
- Utilisation efficace des ressources.

**Limite importante :** un conteneur n'est pas une machine virtuelle et ne constitue pas, à lui seul, une garantie de sécurité.

> **Remarque —** sous Windows et macOS, Docker Desktop exécute les conteneurs Linux dans une machine virtuelle légère (WSL 2 sous Windows). Les conteneurs partagent alors le noyau de cette machine virtuelle.

---

## 2. Architecture et fonctionnement de Docker

Docker repose sur une architecture client/serveur.

| Composant | Rôle |
| --- | --- |
| Client Docker (`docker`) | Envoie les commandes au démon |
| Démon Docker (`dockerd`) | Construit les images et gère les conteneurs, les réseaux et les volumes |
| Image | Modèle servant à créer des conteneurs |
| Conteneur | Instance d'une image |
| Registre | Dépôt d'images (ex. : Docker Hub) |

Lorsqu'on exécute :

```bash
# 🐳 DOCKER
docker run -it --rm python:3.12-slim
```

Docker :

1. recherche l'image localement ;
2. la télécharge depuis Docker Hub si nécessaire ;
3. crée un conteneur à partir de cette image ;
4. démarre le conteneur, qui exécute la commande par défaut de l'image (ici l'interpréteur Python interactif).

Les options `-it` attachent un terminal interactif ; `--rm` supprime le conteneur à sa sortie (`exit()` pour quitter Python).

Docker s'appuie notamment sur les mécanismes du noyau Linux :

- **Namespaces** : isolation des processus, du réseau et du système de fichiers.
- **Cgroups** : contrôle des ressources (CPU, mémoire).

---

## 3. Images et conteneurs

### 3.1. Différence entre image et conteneur

- Une **image** est un modèle immuable contenant l'application et son environnement.
- Un **conteneur** est une instance créée à partir de cette image, avec une couche modifiable qui lui est propre.

Une même image peut servir à créer plusieurs conteneurs indépendants.

### 3.2. Commandes essentielles

```bash
# 🐳 DOCKER — images
docker pull python:3.12-slim
docker images
docker build -t flask-api .
```

```bash
# 🐳 DOCKER — conteneurs
docker run -p 5000:5000 flask-api
docker ps
docker ps -a
docker logs <id>
docker stop <id>
docker start <id>
docker rm <id>
docker exec -it <id> bash
docker inspect <id>
```

**Remarques :**

- `docker ps` affiche les conteneurs actifs.
- `docker ps -a` affiche également les conteneurs arrêtés.
- `docker stop` arrête un conteneur sans le supprimer.
- `docker rm` supprime un conteneur arrêté.
- `<id>` peut être remplacé par le début de l'identifiant ou par le nom du conteneur (colonne `NAMES`).

Options courantes de `docker run` :

| Option | Rôle |
| --- | --- |
| `-p 8080:5000` | Publie le port 5000 du conteneur sur le port 8080 de l'hôte |
| `-d` | Lance le conteneur en arrière-plan (*detached*) |
| `--name api1` | Donne un nom choisi au conteneur |
| `--rm` | Supprime automatiquement le conteneur à son arrêt |
| `-v <source>:<destination>` | Monte un dossier de l'hôte ou un volume dans le conteneur |
| `-e VAR=valeur` | Définit une variable d'environnement |

Les données stockées uniquement dans un conteneur disparaissent lorsqu'il est supprimé. Il faut donc utiliser des volumes ou des bind mounts pour les conserver.

---

## 4. Construire une image : le `Dockerfile`

### 4.1. Principe

Un `Dockerfile` est un fichier texte qui décrit les étapes de construction d'une image Docker.

| Instruction | Fonction |
| --- | --- |
| `FROM` | Choisir l'image de base |
| `WORKDIR` | Définir le répertoire de travail |
| `COPY` | Copier des fichiers dans l'image |
| `RUN` | Exécuter une commande pendant la construction |
| `CMD` | Définir la commande de démarrage par défaut |
| `ENTRYPOINT` | Définir la commande principale (les arguments de `CMD` lui sont alors passés) |
| `EXPOSE` | Documenter un port utilisé |
| `ENV` | Définir une variable d'environnement |

Attention : `EXPOSE` ne publie pas réellement un port. C'est l'option `-p` de `docker run` (ou `ports:` dans Compose) qui rend un port accessible depuis l'hôte.

### 4.2. Exemple : conteneuriser l'application Flask

Version du TP3 (application dans un seul fichier `src/app.py`) :

```dockerfile
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/

EXPOSE 5000

CMD ["python", "src/app.py"]
```

Version des TP4 et TP5 (application organisée en *package*, lancée par `run.py`) :

```dockerfile
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ /app/src/
COPY run.py /app/run.py

EXPOSE 5000

CMD ["python", "run.py"]
```

`ENV PYTHONUNBUFFERED=1` demande à Python d'écrire immédiatement ses sorties : elles apparaissent sans délai dans `docker logs`.

Construction et lancement :

```bash
# 🐳 DOCKER — dans le dossier contenant le Dockerfile
docker build -t flask-api .
docker run -p 5000:5000 flask-api
```

L'application doit écouter sur :

```python
host="0.0.0.0"
```

et non sur `127.0.0.1`, afin d'être accessible depuis l'extérieur du conteneur : dans un conteneur, `127.0.0.1` désigne l'interface de bouclage **du conteneur**.

**Remarque :** copier et installer les dépendances **avant** de copier le code applicatif. Docker peut ainsi réutiliser son cache lors des reconstructions : tant que `requirements.txt` ne change pas, l'étape `pip install` n'est pas rejouée.

---

## 5. Persistance des données : volumes et bind mounts

### 5.1. Pourquoi utiliser des volumes ?

Un conteneur est éphémère : les données enregistrées dans son système de fichiers disparaissent avec lui.

Les volumes et les bind mounts permettent de conserver les données indépendamment du cycle de vie des conteneurs.

### 5.2. Deux mécanismes

| Mécanisme | Fonction | Utilisation dans la séquence |
| --- | --- | --- |
| Volume nommé | Espace de stockage géré par Docker | Données PostgreSQL (TP4, TP5) |
| Bind mount | Dossier de l'hôte monté dans le conteneur | Journaux `logs/` (TP3 à TP5) |

Exemple de bind mount (TP3) :

```bash
# 🐳 DOCKER — Linux / macOS, dans le dossier du projet
mkdir -p logs
docker run -p 5000:5000 -v "$(pwd)/logs:/app/logs" flask-api
```

Sous Windows PowerShell, remplacer `$(pwd)` par `${PWD}`. Dans un fichier Compose, un chemin relatif suffit (`./logs:/app/logs`).

Exemple de volume nommé avec Compose :

```yaml
services:
  postgres_db:
    volumes:
      - pgdata:/var/lib/postgresql/data

volumes:
  pgdata:
```

### 5.3. Commandes importantes

Docker Compose préfixe le nom des volumes par le nom du projet : le volume `pgdata` du TP4 s'appelle `tp4_pgdata`.

```bash
# 🐳 DOCKER
docker volume ls
docker volume inspect tp4_pgdata
```

Avec Docker Compose :

```bash
# 🐳 DOCKER — dans le dossier du projet Compose
docker compose down
```

Arrête et supprime les conteneurs et les réseaux du projet, mais conserve les volumes.

```bash
# 🐳 DOCKER — dans le dossier du projet Compose
docker compose down -v
```

Supprime également les volumes : **les données qu'ils contiennent sont perdues**.

**Note :** utiliser un volume nommé pour conserver les données PostgreSQL.

---

## 6. Réseaux Docker

### 6.1. Communication entre conteneurs

Docker permet de connecter plusieurs conteneurs à un même réseau virtuel.

Sur un réseau **défini par l'utilisateur** — c'est le cas des réseaux créés par Docker Compose —, les services peuvent communiquer en utilisant directement leur nom.

Exemple :

```text
flask_api → postgres_db:5432
```

L'API n'a donc pas besoin de connaître l'adresse IP de PostgreSQL : Docker assure la résolution du nom grâce à son DNS interne, joignable dans chaque conteneur à l'adresse `127.0.0.11`.

> **Remarque —** sur le réseau `bridge` par défaut (conteneurs lancés avec `docker run` sans option `--network`, comme au TP3), cette résolution par nom n'est **pas** disponible : les conteneurs ne se joignent que par leur adresse IP.

### 6.2. Ports et mapping

La commande :

```bash
# 🐳 DOCKER
docker run -p 8080:5000 flask-api
```

signifie :

- `8080` : port accessible sur la machine hôte ;
- `5000` : port utilisé dans le conteneur.

Le port interne peut rester identique alors que le port externe change. Pour ne rendre un port accessible que depuis le poste lui-même, préciser l'adresse : `-p 127.0.0.1:8080:5000`.

### 6.3. Segmentation des réseaux

Il est possible de créer plusieurs réseaux pour limiter les communications entre services.

Exemple (TP5) :

```yaml
services:
  flask_api:
    networks:
      - frontend
      - backend

  postgres_db:
    networks:
      - backend

networks:
  frontend:
  backend:
```

Dans cet exemple :

- l'API est connectée aux deux réseaux ;
- PostgreSQL est uniquement connecté au réseau interne `backend` ;
- un conteneur connecté seulement au réseau `frontend` ne pourrait pas joindre la base.

Deux mesures se complètent :

- la **segmentation** limite les communications **entre conteneurs** ;
- l'**absence de publication** du port 5432 empêche l'accès à la base **depuis l'hôte et le réseau extérieur**.

Cette segmentation constitue une mesure de sécurité importante (TP5).

> **Pour aller plus loin —** l'option `internal: true` d'un réseau Compose interdit en plus tout accès vers l'extérieur (Internet) depuis les conteneurs de ce réseau.

Commandes utiles :

```bash
# 🐳 DOCKER
docker network ls
docker network inspect bridge
```

---

## 7. Docker Compose

### 7.1. Principe

Docker Compose permet de décrire et de démarrer une application composée de plusieurs conteneurs à partir d'un fichier `docker-compose.yml`.

Il centralise notamment :

- les services ;
- les images et leur construction ;
- les ports ;
- les variables d'environnement ;
- les volumes ;
- les réseaux ;
- les dépendances entre services.

> **Remarque —** la commande actuelle est `docker compose` (plugin, sans tiret). L'ancienne commande `docker-compose` (version 1) n'est plus maintenue. La clé `version:` en tête de fichier est obsolète et ignorée : elle n'est plus nécessaire. La clé `name:` fixe le nom du projet, utilisé comme préfixe des ressources créées.

### 7.2. Exemple : API Flask et PostgreSQL (TP4)

```yaml
name: tp4

services:
  flask_api:
    build: .
    ports:
      - "5000:5000"
    environment:
      POSTGRES_USER: admin
      POSTGRES_PASSWORD: admin
      POSTGRES_DB: students_db
    depends_on:
      postgres_db:
        condition: service_healthy

  postgres_db:
    image: postgres:15
    environment:
      POSTGRES_USER: admin
      POSTGRES_PASSWORD: admin
      POSTGRES_DB: students_db
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U admin -d students_db"]
      interval: 5s
      timeout: 5s
      retries: 5

volumes:
  pgdata:
```

Sans section `networks`, Compose crée un réseau par défaut pour le projet (`tp4_default`) et y connecte tous les services. Le TP5 remplace ce réseau unique par les réseaux `frontend` et `backend` (§ 6.3). PostgreSQL n'a pas de section `ports` : il n'est joignable que depuis le réseau Docker.

### 7.3. Points importants

- `services` : liste des conteneurs.
- `build` : construction à partir d'un `Dockerfile`.
- `image` : utilisation d'une image existante.
- `ports` : publication des ports.
- `environment` : configuration par variables d'environnement.
- `volumes` : persistance des données.
- `networks` : communication entre services.
- `healthcheck` : vérification de l'état d'un service.
- `depends_on` : gestion des dépendances de démarrage.

Attention : `depends_on` seul ne garantit pas que la base est prête. L'association avec un `healthcheck` et `condition: service_healthy` permet d'attendre que le service soit opérationnel.

### 7.4. Commandes essentielles

```bash
# 🐳 DOCKER — dans le dossier du projet Compose
docker compose up --build
docker compose up -d --build
docker compose ps
docker compose logs flask_api
docker compose exec flask_api bash
docker compose down
docker compose down -v
```

---

## 8. Bonnes pratiques et sécurité

### 8.1. Construire des images propres

- Utiliser des images officielles et légères (`python:3.12-slim`).
- Installer uniquement les dépendances nécessaires.
- Figer les versions des dépendances (`requirements.txt`).
- Utiliser `pip install --no-cache-dir`.
- Créer un fichier `.dockerignore`.

Exemple :

```text
.venv
__pycache__
*.pyc
.git
.env
logs
*.pcap
```

Ce fichier évite d'intégrer inutilement — ou dangereusement, dans le cas de `.env` — des fichiers dans l'image.

### 8.2. Protéger les applications

Quelques règles essentielles :

- Ne jamais intégrer de mots de passe directement dans le code ou l'image.
- Utiliser des variables d'environnement pour la configuration.
- Ne pas versionner le fichier `.env`.
- Utiliser des mots de passe robustes (les identifiants `admin` / `admin` des TP sont réservés à l'environnement local).
- Ne pas exposer les ports inutiles ; lier à `127.0.0.1` un port qui ne doit être joint que depuis le poste.
- Segmenter les réseaux.
- Utiliser un compte PostgreSQL aux droits limités.
- Éviter d'exécuter l'application en root (instruction `USER` dans le `Dockerfile`). Dans les TP, l'application s'exécute en root pour simplifier, notamment l'installation d'outils d'observation au TP5.
- Désactiver le mode debug en dehors du développement local : le débogueur de Flask permet d'exécuter du code Python depuis le navigateur.

### 8.3. Journaux et nettoyage

Les journaux permettent de surveiller une application et de détecter les incidents.

```bash
# 🐳 DOCKER
docker logs <id>
docker compose logs
```

Pour consulter les ressources :

```bash
# 🐳 DOCKER
docker system df
docker ps -a
docker volume ls
```

Pour nettoyer les ressources inutilisées :

```bash
# 🐳 DOCKER
docker system prune
```

**Attention :** les commandes de nettoyage avec suppression des volumes (`docker volume prune`, `docker compose down -v`) peuvent entraîner une perte définitive des données.

---

## 9. Synthèse et préparation aux TP

### 9.1. Les notions indispensables

| Notion | À retenir |
| --- | --- |
| Image | Modèle utilisé pour créer des conteneurs |
| Conteneur | Instance isolée d'une image |
| `Dockerfile` | Recette de construction d'une image |
| `docker build` | Construire une image |
| `docker run` | Créer et démarrer un conteneur |
| `-p` | Publier un port vers l'hôte |
| `0.0.0.0` | Écouter sur toutes les interfaces réseau |
| Volume | Conserver les données (géré par Docker) |
| Bind mount | Monter un dossier de l'hôte |
| Réseau Docker | Faire communiquer les conteneurs |
| DNS interne | Résoudre les noms des services |
| Docker Compose | Gérer plusieurs conteneurs |
| Healthcheck | Vérifier qu'un service est opérationnel |
| Segmentation | Limiter les communications réseau |
| HTML et JSON | Page affichée par le navigateur et données structurées d'une API |
| Jinja2 | Insérer des valeurs Python dans un template HTML |

### 9.2. Correspondance avec les TP

| TP | Notions principales | Compétences visées |
| --- | --- | --- |
| **TP1** | Première page HTML avec Flask, routes JSON, processus/port/interface, codes HTTP | C08 Coder, C10 Exploiter |
| **TP2** | Wireshark, outils réseau du navigateur, HTML et JSON, TCP, modèle OSI, code 405 | C10 Exploiter |
| **TP3** | Application des TP1–2 dans Docker, image, conteneur, ports, bridge, bind mount | C09 Installer, C08 Coder, C10 Exploiter |
| **TP4** | Templates Jinja2, séparation logique/présentation, Docker Compose, API + PostgreSQL, volume nommé | C09 Installer, C08 Coder, C10 Exploiter |
| **TP5** | Tableau de bord Flask, état et journaux, réseaux Docker, segmentation, analyse de trafic | C10 Exploiter, C09 Installer |

---

## 10. Notions complémentaires nécessaires aux TP

| Notion | TP concernés |
| --- | --- |
| Flask : routes, HTML et JSON | TP1 à TP5 |
| Templates Jinja2 | TP4 et TP5 |
| Flask-SQLAlchemy et application factory | TP4 et TP5 |
| SQL et PostgreSQL | TP4 et TP5 |
| Wireshark, `tcpdump` et TCP | TP2, TP3 et TP5 |

---

## 11. Référence des commandes Docker essentielles

### 11.1. Consulter et explorer les conteneurs

```bash
# 🐳 DOCKER
docker ps
```

Liste les conteneurs en cours d'exécution.

```bash
# 🐳 DOCKER
docker ps -a
```

Liste tous les conteneurs, y compris ceux qui sont arrêtés.

```bash
# 🐳 DOCKER
docker logs <id_ou_nom>
```

Affiche les journaux d'un conteneur (ce que le processus écrit sur sa sortie standard et sa sortie d'erreur).

```bash
# 🐳 DOCKER
docker logs -f <id_ou_nom>
```

Suit les journaux en temps réel, ce qui permet notamment d'observer les messages produits au démarrage d'une application.

```bash
# 🐳 DOCKER
docker inspect <id_ou_nom>
```

Affiche les informations détaillées d'un objet Docker, notamment d'un conteneur, au format JSON. L'option `-f` extrait une valeur précise, par exemple l'adresse IP :

```bash
# 🐳 DOCKER
docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' <id_ou_nom>
```

```bash
# 🐳 DOCKER
docker exec -it <id_ou_nom> bash
```

Ouvre un terminal interactif dans un conteneur en cours d'exécution (invite `root@xxxxx:/app#` dans les TP).

Si `bash` n'est pas disponible dans l'image, utiliser plutôt :

```bash
# 🐳 DOCKER
docker exec -it <id_ou_nom> sh
```

### 11.2. Images et cycle de vie des conteneurs

| Commande | Explication |
| --- | --- |
| `docker pull <image>` | Télécharge une image depuis un registre, par exemple Docker Hub. |
| `docker images` | Liste les images présentes localement. |
| `docker build -t <nom> .` | Construit une image à partir du `Dockerfile` situé dans le répertoire courant. |
| `docker run -p 8080:5000 <image>` | Crée et démarre un conteneur. Le port `8080` de la machine hôte est redirigé vers le port `5000` du conteneur. La syntaxe est `PORT_HÔTE:PORT_CONTENEUR`. |
| `docker run -d -p 8080:5000 <image>` | Crée et démarre un conteneur en arrière-plan (`-d` signifie *detached*). |
| `docker port <id_ou_nom>` | Affiche les ports publiés d'un conteneur. |
| `docker stop <id_ou_nom>` | Arrête un conteneur en cours d'exécution. |
| `docker start <id_ou_nom>` | Démarre un conteneur arrêté. |
| `docker rm <id_ou_nom>` | Supprime un conteneur arrêté. |
| `docker system df` | Affiche l'espace disque utilisé par les images, les conteneurs, les volumes et le cache de construction Docker. |
| `docker system prune` | Supprime les ressources Docker inutilisées : conteneurs arrêtés, réseaux inutilisés, images sans étiquette (*dangling*) et cache de construction. À utiliser avec prudence. Les volumes ne sont pas supprimés par défaut. |

**Note :** les commandes `docker rm` et `docker system prune` peuvent entraîner la suppression de ressources nécessaires à certains travaux pratiques.

### 11.3. Volumes et persistance des données

```bash
# 🐳 DOCKER
docker volume ls
```

Liste les volumes Docker existants.

```bash
# 🐳 DOCKER
docker volume inspect tp4_pgdata
```

Affiche les caractéristiques détaillées du volume `tp4_pgdata`, notamment son point de montage et ses informations de stockage.

Cette commande est particulièrement utile au TP4 pour vérifier la configuration du volume qui assure la persistance des données de PostgreSQL.

| Commande | Explication |
| --- | --- |
| `docker volume ls` | Liste les volumes Docker existants. |
| `docker volume inspect <nom>` | Affiche les informations détaillées d'un volume. |
| `docker volume rm <nom>` | Supprime un volume non utilisé par un conteneur. |
| `docker volume prune` | Supprime les volumes locaux inutilisés. À utiliser avec prudence, car ils peuvent contenir des données persistantes. |

### 11.4. Réseaux Docker

```bash
# 🐳 DOCKER
docker network ls
```

Liste les réseaux Docker disponibles, y compris ceux créés automatiquement par Docker Compose (préfixés par le nom du projet, par exemple `tp5_backend`).

```bash
# 🐳 DOCKER
docker network inspect tp5_backend
```

Affiche les caractéristiques du réseau `tp5_backend` : sous-réseau, passerelle et conteneurs connectés avec leurs adresses IP.

Cette commande permet de comprendre la segmentation réseau mise en place au TP5.

| Commande | Explication |
| --- | --- |
| `docker network ls` | Liste les réseaux Docker. |
| `docker network inspect <nom>` | Affiche les caractéristiques d'un réseau et les conteneurs qui y sont connectés. |
| `docker network inspect bridge` | Inspecte le réseau par défaut `bridge`. |
| `docker network disconnect <réseau> <conteneur>` | Déconnecte un conteneur d'un réseau (TP5). |
| `docker network connect <réseau> <conteneur>` | Connecte un conteneur à un réseau (TP5). |

### 11.5. Commandes Docker Compose

| Commande | Explication |
| --- | --- |
| `docker compose up --build` | Construit ou reconstruit les images nécessaires, puis démarre les services définis dans le fichier Compose. |
| `docker compose up -d` | Démarre les services en arrière-plan. |
| `docker compose ps` | Affiche l'état des conteneurs du projet Compose. |
| `docker compose ps -q <service>` | Affiche uniquement l'identifiant du conteneur d'un service. |
| `docker compose logs <service>` | Affiche les journaux d'un service. |
| `docker compose logs -f <service>` | Suit les journaux d'un service en temps réel. |
| `docker compose exec <service> bash` | Ouvre un terminal interactif dans le conteneur d'un service en cours d'exécution. |
| `docker compose exec <service> <commande>` | Exécute une commande dans le conteneur d'un service (par exemple `tcpdump` au TP5). |
| `docker compose cp <service>:<chemin> .` | Copie un fichier du conteneur vers le dossier courant de l'hôte. |
| `docker compose down` | Arrête et supprime les conteneurs et les réseaux créés pour le projet. Par défaut, les volumes nommés sont conservés. |
| `docker compose down -v` | Supprime également les volumes nommés déclarés dans le fichier Compose et les volumes anonymes attachés aux conteneurs. Les données stockées dans ces volumes sont alors perdues. Les volumes externes ne sont pas supprimés. |

**Remarque :** les commandes `docker compose` s'exécutent depuis le répertoire contenant le fichier Compose, sauf si un autre fichier ou répertoire est explicitement indiqué. Elles désignent les conteneurs par leur **nom de service** (`flask_api`), alors que les commandes `docker` utilisent le **nom du conteneur** (`flask_api` au TP4, `tp5-flask_api-1` au TP5).

### 11.6. Commandes à retenir

| Niveau | Commandes |
| --- | --- |
| Indispensables | `docker build`, `docker run`, `docker ps`, `docker stop` |
| À maîtriser pour les TP | `docker volume inspect`, `docker network inspect`, `docker compose exec` |
| À connaître pour le diagnostic | `docker logs`, `docker inspect`, `docker system df` |
| À utiliser avec prudence | `docker system prune`, `docker volume prune`, `docker compose down -v` |

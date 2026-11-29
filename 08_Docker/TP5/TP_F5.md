# TP5 – Réseaux Docker et analyse du trafic

| Fiche du TP | |
| --- | --- |
| **Durée** | ≈ 1 h 45 |
| **Prérequis** | **TP4 terminé** (application Compose API + PostgreSQL) ; acquis réseau du TP2 (TCP, handshake, capture) ; lecture conseillée : [COURS_DOCKER.md](../COURS_DOCKER.md), partie 6 |
| **Notions abordées** | Réseaux Docker définis par l'utilisateur (`frontend`, `backend`) ; DNS interne ; interfaces `eth0` / `eth1` / `lo`, table de routage ; ICMP ; capture avec `tcpdump` et Wireshark ; protocole PostgreSQL ; isolation réseau et système de fichiers |
| **Compétences** | **C10 — Exploiter un réseau informatique** (réseaux Docker, analyse de trafic) ; **C09 — Installer** (segmentation réseau) — tâches de diagnostic et de supervision réseau |
| **Environnements** | 💻 machine hôte · 🐳 Docker · 📦 conteneur Flask · 🐘 PostgreSQL · 🌐 navigateur |
| **Guide général** | [DOCUMENT_0.md](../DOCUMENT_0.md) (conventions, sécurité, dossier technique) |

## Objectifs

- Comprendre les réseaux Docker (bridge, DNS interne).
- Séparer les flux avec deux réseaux (`frontend`, `backend`).
- Expliquer pourquoi une base non publiée reste joignable par l'API.
- Observer le trafic entre conteneurs (Wireshark, `tcpdump`).
- Vérifier l'isolation réseau et l'isolation du système de fichiers.

> L'objectif est de **comprendre et observer** la couche réseau qui relie les conteneurs, et de mettre en place une **segmentation** : la base est isolée sur un réseau interne.

> **Avant de commencer —**
> - Les services du TP4 sont arrêtés : dans le dossier `TP4/`, exécuter `docker compose down` (le port 5000 doit être libre).
> - Toutes les commandes `docker` et `docker compose` s'exécutent sur la machine hôte, depuis le dossier `TP5/`.
> - Trois terminaux seront utilisés (voir [DOCUMENT_0, § 6.2](../DOCUMENT_0.md#62-terminaux)) :
>   - **Terminal A** : terminal ouvert **dans** le conteneur Flask (📦) ;
>   - **Terminal B** et **Terminal C** : terminaux de la machine hôte (🐳), pour lancer une capture et générer du trafic en parallèle.
> - Un accès à Internet est nécessaire depuis le conteneur Flask pour installer les outils d'observation (partie 2).

## Contexte

L'application est composée de **deux conteneurs Docker**, lancés avec Docker Compose :

- `flask_api` → API web et tableau de bord ;
- `postgres_db` → base de données PostgreSQL.

Ces noms sont les **noms des services** Compose. Au TP5, les conteneurs ne reçoivent pas de nom fixe (`container_name`) : Docker Compose les nomme `tp5-flask_api-1` et `tp5-postgres_db-1`. Les commandes `docker compose exec`, `logs` ou `cp` utilisent le nom du service ; les commandes `docker` (comme `docker network disconnect`) utilisent le nom du conteneur.

### Rappel : technologies utilisées par Docker

Docker s'appuie sur plusieurs mécanismes du noyau Linux :

| Technologie | Rôle |
| --- | --- |
| Namespaces | Isolation des processus, du réseau, du système de fichiers |
| cgroups | Limitation des ressources (CPU, mémoire) |
| Bridge réseau | Communication interne entre conteneurs d'un même réseau |
| NAT (iptables) | Publication de ports et accès vers l'extérieur |

Chaque conteneur possède :

- ses **propres interfaces réseau** ;
- une **adresse IP interne** par réseau auquel il est connecté ;
- sa **propre pile TCP/IP**.

> Un conteneur **n'est pas une machine virtuelle** : il partage le noyau de l'hôte.

## Architecture de l'application

```text
                  Machine hôte
                localhost:5000
                       │  port publié 5000:5000
┌──────────────────────┼───────────────────────────────────┐
│ Réseau tp5_frontend                                      │
│                      ▼                                   │
│                ┌───────────┐                             │
│                │ flask_api │                             │
│                └─────┬─────┘                             │
└──────────────────────┼───────────────────────────────────┘
┌──────────────────────┼───────────────────────────────────┐
│ Réseau tp5_backend                                       │
│                      │  postgres_db:5432                 │
│               ┌──────┴──────┐                            │
│               │ postgres_db │  port 5432 non publié      │
│               └─────────────┘                            │
└──────────────────────────────────────────────────────────┘
```

Principe :

- l'API est **accessible depuis l'extérieur** (réseau `frontend` + port publié) ;
- la base de données est **accessible uniquement depuis l'API** (réseau `backend`, aucun port publié).

## Arborescence du projet

```text
TP5/
├── src/
│   └── app/
│       ├── __init__.py
│       ├── routes.py
│       ├── models.py
│       └── templates/
│           └── index.html
├── run.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── logs/               (créé automatiquement au premier lancement)
├── .dockerignore
└── .gitignore
```

## Évolutions de l'application par rapport au TP4

`routes.py`, `models.py`, `run.py`, `requirements.txt` et le `Dockerfile` sont identiques à ceux du TP4. Seuls changent :

- **`src/app/__init__.py`** : la page d'accueil devient un **tableau de bord**. Elle teste la base (`SELECT 1`) et affiche « Connecté » ou « Indisponible », la liste des étudiants et les dix dernières lignes de `logs/log.txt`. Des délais de connexion courts (`connect_timeout`, `tcp_user_timeout`) permettent d'afficher « Indisponible » en quelques secondes si la base devient injoignable (partie 7).
- **`src/app/templates/index.html`** : présentation en tableau et affichage du journal.
- **`docker-compose.yml`** : ajout des réseaux `frontend` et `backend`.

Le dossier `logs` est monté depuis l'hôte : les lignes du journal sont conservées après le redémarrage des conteneurs.

## Configuration Docker

> **Remarque —** si le port 5000 est déjà pris sur la machine hôte, modifier **uniquement** le port de l'hôte dans le mapping, par exemple `"5001:5000"`, puis utiliser `http://localhost:5001`. Le port interne du conteneur (5000), `EXPOSE` et `run.py` ne changent pas (voir TP3, partie 3).

### `docker-compose.yml`

```yaml
# Nom du projet Compose : fixe le préfixe des ressources créées
# (réseaux tp5_frontend et tp5_backend, volume tp5_pgdata,
# conteneurs tp5-flask_api-1 et tp5-postgres_db-1).
name: tp5

services:
  flask_api:
    build: .
    ports:
      - "5000:5000"
    volumes:
      - ./logs:/app/logs
    environment:
      POSTGRES_USER: admin
      POSTGRES_PASSWORD: admin
      POSTGRES_DB: students_db
    depends_on:
      postgres_db:
        condition: service_healthy
    networks:
      - frontend
      - backend

  postgres_db:
    image: postgres:15
    # Port PostgreSQL volontairement NON publié sur l'hôte (segmentation).
    # À décommenter uniquement pour une expérience ponctuelle depuis l'hôte,
    # en le liant à 127.0.0.1 pour ne pas exposer la base au réseau local.
    # ports:
    #   - "127.0.0.1:5432:5432"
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
    networks:
      - backend

volumes:
  pgdata:

networks:
  frontend:
  backend:
```

Deux réseaux sont utilisés :

| Réseau | Rôle | Conteneurs connectés |
| --- | --- | --- |
| `frontend` | Accès externe à l'API | `flask_api` |
| `backend` | Communication interne API ↔ base | `flask_api`, `postgres_db` |

### `Dockerfile`

```dockerfile
FROM python:3.12-slim

# Affiche immédiatement les sorties Python dans `docker logs`
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ /app/src/
COPY run.py /app/run.py

EXPOSE 5000

CMD ["python", "run.py"]
```

---

## Partie 0 – Lancer l'application

Dans le Terminal A, démarrer les conteneurs :

```bash
# 🐳 DOCKER — Terminal A, dans le dossier TP5/
docker compose up -d --build
```

Vérifier l'état des conteneurs :

```bash
# 🐳 DOCKER — Terminal A
docker compose ps
```

> **Résultat attendu —** (colonnes simplifiées)
>
> ```text
> NAME                SERVICE       STATUS                   PORTS
> tp5-flask_api-1     flask_api     Up 3 seconds             0.0.0.0:5000->5000/tcp
> tp5-postgres_db-1   postgres_db   Up 8 seconds (healthy)   5432/tcp
> ```

Ouvrir le tableau de bord :

```text
# 🌐 NAVIGATEUR
http://localhost:5000
```

Tester les routes :

```bash
# 💻 MACHINE HÔTE — Terminal A
curl -i http://localhost:5000/
curl http://localhost:5000/api/status
curl http://localhost:5000/api/student-status
curl http://localhost:5000/api/user/eleve
curl http://localhost:5000/students
```

> **Résultat attendu —** la page affiche « Application : Application Flask en ligne », « Base de données : Connecté », les étudiants (aucun au départ : la base du TP5 est distincte de celle du TP4) et les dernières entrées de `logs/log.txt`. Les routes API répondent en JSON comme au TP4.

Ajouter un étudiant fictif pour peupler le tableau de bord (commande du TP4, § 4.3) :

```bash
# 💻 MACHINE HÔTE — Linux / macOS (sous PowerShell : Invoke-RestMethod, voir TP4 § 4.3)
curl -X POST http://localhost:5000/students \
     -H "Content-Type: application/json" \
     -d '{"name":"Carnus","email":"carnus@example.org"}'
```

---

## Partie 1 – Comprendre les réseaux Docker

Lister les réseaux Docker :

```bash
# 🐳 DOCKER — Terminal A
docker network ls
```

> **Résultat attendu —** en plus des réseaux par défaut (`bridge`, `host`, `none`), les deux réseaux du projet :
>
> ```text
> tp5_backend
> tp5_frontend
> ```

### Inspection d'un réseau

Inspecter le réseau `frontend` :

```bash
# 🐳 DOCKER — Terminal A
docker network inspect tp5_frontend
```

Variantes utiles :

```bash
# 🐳 DOCKER — Terminal A
# Affichage coloré (si l'outil jq est installé sur la machine hôte)
docker network inspect tp5_frontend | jq
# Enregistrer le résultat dans un fichier, pour le dossier technique
docker network inspect tp5_frontend > frontend.json
```

Repérer les informations suivantes :

- `Subnet` (sous-réseau) ;
- `Gateway` (passerelle) ;
- les conteneurs connectés (`Containers`) et leurs adresses IP internes (`IPv4Address`).

Faire la même chose pour le réseau `tp5_backend`.

### Questions

1. Quel est le **sous-réseau** (`Subnet`) du réseau `frontend` ?
2. Quel est le **sous-réseau** du réseau `backend` ?
3. Quels conteneurs sont connectés à chaque réseau ?
4. Quelle **adresse IP interne** possède chaque conteneur ?

<details>
<summary><strong>Réponses</strong></summary>

Les valeurs exactes varient d'un poste à l'autre. Exemple :

```json
"Subnet": "172.19.0.0/16",
"Gateway": "172.19.0.1"
```

- Docker attribue à chaque réseau une plage d'adresses privée distincte.
- La passerelle est l'adresse du bridge Linux qui relie le réseau à l'hôte.

Conteneurs connectés :

| Réseau | Conteneurs | Exemple d'adresses |
| --- | --- | --- |
| `tp5_frontend` | `tp5-flask_api-1` uniquement | 172.19.0.2 |
| `tp5_backend` | `tp5-flask_api-1` et `tp5-postgres_db-1` | 172.18.0.3 et 172.18.0.2 |

Le conteneur Flask possède donc **deux adresses IP**, une par réseau. Chaque conteneur dispose :

- d'une adresse IP interne par réseau ;
- d'une interface virtuelle (paire *veth*) par réseau ;
- d'un namespace réseau isolé.

</details>

---

## Partie 2 – Comprendre les interfaces réseau

### 2.1. Ouvrir un terminal dans le conteneur Flask

Dans le Terminal A :

```bash
# 🐳 DOCKER — Terminal A
docker compose exec flask_api bash
```

> **Résultat attendu —** l'invite devient `root@xxxxx:/app#` : les commandes suivantes du Terminal A s'exécutent **dans** le conteneur. Pour revenir à la machine hôte : `exit`.

### 2.2. Installer les outils d'observation

L'image `python:3.12-slim` est volontairement minimale : elle ne contient pas les outils réseau nécessaires au TP. Les installer **dans le conteneur Flask** :

```bash
# 📦 CONTENEUR FLASK — Terminal A
# Invite attendue : root@xxxxx:/app#
apt update
apt install -y iproute2 iputils-ping postgresql-client tcpdump
```

| Paquet | Outils | Utilisé en |
| --- | --- | --- |
| `iproute2` | `ip`, `ss` | Parties 2 et 5 |
| `iputils-ping` | `ping` | Parties 4, 6 et 7 |
| `postgresql-client` | `psql` | Parties 5 et 6 |
| `tcpdump` | `tcpdump` | Partie 6 |

> **Attention —** ces outils sont installés **dans le conteneur en cours d'exécution**, et non dans l'image : ils disparaissent dès que le conteneur est recréé (`docker compose down`, `docker compose up --build`). Il faut alors les réinstaller. Ils ne doivent pas être ajoutés à une image de production.

> **En cas d'erreur —** `Temporary failure resolving 'deb.debian.org'` : le conteneur n'accède pas à Internet (proxy ou filtrage de l'établissement). Le signaler à l'enseignant.

### 2.3. Interfaces et routes

Afficher les interfaces réseau :

```bash
# 📦 CONTENEUR FLASK — Terminal A
ip a
```

Observation : un conteneur connecté à plusieurs réseaux possède **plusieurs interfaces réseau**.

> **Résultat attendu —** (forme abrégée, obtenue avec `ip -brief a`)
>
> ```text
> lo          UNKNOWN   127.0.0.1/8
> eth0@if61   UP        172.18.0.3/16
> eth1@if62   UP        172.19.0.2/16
> ```

| Interface | Rôle |
| --- | --- |
| `eth0` / `eth1` | Une interface par réseau Docker (`backend` et `frontend`) |
| `lo` | Interface de bouclage du conteneur |

> **Remarque —** l'ordre `eth0` / `eth1` n'est pas garanti : pour savoir quelle interface correspond à quel réseau, comparer leurs adresses avec les sous-réseaux relevés en partie 1.

Afficher la table de routage du conteneur :

```bash
# 📦 CONTENEUR FLASK — Terminal A
ip route
```

> **Résultat attendu —** (exemple)
>
> ```text
> default via 172.18.0.1 dev eth0
> 172.18.0.0/16 dev eth0 proto kernel scope link src 172.18.0.3
> 172.19.0.0/16 dev eth1 proto kernel scope link src 172.19.0.2
> ```
>
> Une route par réseau connecté, plus une route par défaut vers la passerelle de l'un des réseaux.

---

## Partie 3 – DNS interne Docker

Docker fournit un **serveur DNS interne** sur les réseaux définis par l'utilisateur.

Dans le conteneur Flask, tester la résolution du nom du service PostgreSQL :

```bash
# 📦 CONTENEUR FLASK — Terminal A
getent hosts postgres_db
```

> **Résultat attendu —** `172.18.0.2      postgres_db` (l'adresse est celle de PostgreSQL sur le réseau `backend`).

Les conteneurs peuvent donc communiquer en utilisant le **nom du service** au lieu d'une adresse IP. C'est ce que fait l'application : `postgresql://...@postgres_db:5432/...`.

Afficher le serveur DNS utilisé par le conteneur :

```bash
# 📦 CONTENEUR FLASK — Terminal A
cat /etc/resolv.conf
```

> **Résultat attendu —** `nameserver 127.0.0.11` : l'adresse du DNS interne de Docker, joignable depuis chaque conteneur.

---

## Partie 4 – Communication entre conteneurs

Depuis le conteneur Flask :

```bash
# 📦 CONTENEUR FLASK — Terminal A
ping -c 4 postgres_db
```

L'option `-c 4` limite l'envoi à quatre paquets (sans elle, arrêter avec `Ctrl` + `C`).

> **Résultat attendu —** `4 packets transmitted, 4 received, 0% packet loss`.

### Question

Pourquoi cette communication fonctionne-t-elle ?

<details>
<summary><strong>Réponse</strong></summary>

Les deux conteneurs sont connectés au **même réseau Docker `backend`**. Le DNS interne de Docker (`127.0.0.11`) traduit `postgres_db` en adresse IP du conteneur PostgreSQL, et le bridge Linux du réseau `backend` achemine les paquets.

```text
flask_api  →  bridge du réseau backend  →  postgres_db
```

</details>

---

## Partie 5 – Connexion PostgreSQL

Dans le conteneur Flask, définir le mot de passe pour la session courante, puis se connecter :

```bash
# 📦 CONTENEUR FLASK — Terminal A
export PGPASSWORD=admin
psql -h postgres_db -U admin -d students_db
```

> **Résultat attendu —** l'invite devient `students_db=#`.

```sql
-- 🐘 CONTENEUR POSTGRESQL (console psql ouverte depuis le conteneur Flask)
SELECT * FROM students;
\q
```

`\q` quitte `psql` et revient à l'invite `root@xxxxx:/app#`.

### Question

Pourquoi cette connexion fonctionne-t-elle **alors que le port 5432 n'est pas publié** ?

<details>
<summary><strong>Réponse</strong></summary>

Parce que la communication se fait **à l'intérieur du réseau Docker `backend`**. La publication de port (`ports:` ou `-p`) n'est nécessaire que pour accéder au conteneur **depuis la machine hôte ou depuis l'extérieur**.

```text
Client
   ↓
réseau frontend (port 5000 publié)
   ↓
flask_api
   ↓
réseau backend (port 5432 non publié)
   ↓
postgres_db
```

</details>

Afficher les connexions TCP établies vers PostgreSQL (après avoir consulté au moins une fois le tableau de bord) :

```bash
# 📦 CONTENEUR FLASK — Terminal A
ss -tn | grep 5432
```

> **Résultat attendu —** (exemple)
>
> ```text
> ESTAB 0 0 172.18.0.3:44856 172.18.0.2:5432
> ```
>
> Adresse et port éphémère du conteneur Flask, puis adresse et port 5432 de PostgreSQL : ce sont les connexions conservées par l'application (*pool* de connexions).

---

## Partie 6 – Analyse du trafic réseau entre conteneurs

Les conteneurs Docker utilisent la **pile réseau Linux standard**. Nous allons observer les échanges entre :

- l'**hôte** ;
- le conteneur **Flask** ;
- le conteneur **PostgreSQL**.

> **Remarque —** les captures de cette partie sont réalisées **dans le conteneur Flask**, avec `tcpdump`. Les terminaux B et C sont des terminaux de la machine hôte qui exécutent des commandes dans le conteneur grâce à `docker compose exec`. Le Terminal A reste ouvert dans le conteneur.

### 6.1. Observation du trafic HTTP avec Wireshark (machine hôte)

Objectif : observer le trafic HTTP entre l'hôte et l'API Flask.

1. Lancer **Wireshark** sur la 💻 machine hôte.
2. Démarrer une capture sur l'interface de bouclage (`lo`, *Loopback: lo0* ou *Adapter for loopback traffic capture*). Sous Linux, l'interface `any` montre en plus le trafic sur les bridges Docker.
3. Appliquer le filtre :

   ```text
   tcp.port == 5000
   ```

4. Dans le Terminal B, générer du trafic :

   ```bash
   # 💻 MACHINE HÔTE — Terminal B
   curl -v http://localhost:5000
   ```

5. Dans Wireshark, observer l'établissement de la connexion TCP, la requête HTTP et la réponse HTTP.

Le trafic arrive sur `localhost:5000` côté hôte, puis Docker le redirige vers le conteneur Flask (publication `5000:5000`, mécanismes NAT / `docker-proxy`).

> **Remarque —** sous Windows et macOS avec Docker Desktop, la visibilité de ce trafic dépend du poste. Si `localhost:5000` n'apparaît pas sur l'interface de bouclage, vérifier d'abord la requête avec `curl` (`curl.exe` sous PowerShell), puis utiliser les captures internes au conteneur décrites ci-dessous. La capture directe des interfaces virtuelles de Docker Desktop depuis l'hôte n'est pas garantie.

### 6.2. Analyse ICMP avec `tcpdump` dans le conteneur

Objectif : vérifier la connectivité entre les conteneurs Flask et PostgreSQL via ICMP.

**Terminal B — capture**

```bash
# 🐳 DOCKER — Terminal B
docker compose exec flask_api tcpdump -i any -nn -tttt icmp
```

| Option | Utilité |
| --- | --- |
| `-i any` | Capture sur toutes les interfaces du conteneur |
| `-nn` | N'effectue pas de résolution de noms ni de ports |
| `-tttt` | Affiche la date et l'heure complètes de chaque paquet |
| `icmp` | Filtre : uniquement le protocole ICMP |

**Terminal C — génération du trafic**

```bash
# 🐳 DOCKER — Terminal C
docker compose exec flask_api ping -c 4 postgres_db
```

> **Résultat attendu —** dans le Terminal B, des lignes `ICMP echo request` (envoi du ping par le conteneur Flask) et `ICMP echo reply` (réponse du conteneur PostgreSQL), par exemple :
>
> ```text
> 2026-... eth0 Out IP 172.18.0.3 > 172.18.0.2: ICMP echo request, id 34718, seq 1, length 64
> 2026-... eth0 In  IP 172.18.0.2 > 172.18.0.3: ICMP echo reply, id 34718, seq 1, length 64
> ```
>
> Interprétation : la communication réseau entre les conteneurs est fonctionnelle.

Arrêter la capture : `Ctrl` + `C` dans le Terminal B.

### 6.3. Observation du trafic PostgreSQL (TCP 5432)

Objectif : capturer le handshake TCP et les échanges de données entre Flask et PostgreSQL.

#### 6.3.1. Analyse directe dans le terminal

**Terminal B — capture**

```bash
# 🐳 DOCKER — Terminal B
docker compose exec flask_api tcpdump -i any -nn -vv -X port 5432
```

| Option | Utilité |
| --- | --- |
| `-vv` | Affichage détaillé des en-têtes |
| `-X` | Affiche le contenu des paquets en hexadécimal et en ASCII |
| `port 5432` | Filtre : uniquement le trafic PostgreSQL |

**Terminal C — connexion PostgreSQL**

```bash
# 🐳 DOCKER — Terminal C
docker compose exec flask_api psql -h postgres_db -U admin -d students_db
```

Le mot de passe est demandé : saisir `admin` (la variable `PGPASSWORD` définie dans le Terminal A ne s'applique pas aux autres terminaux).

Puis dans `psql` :

```sql
-- 🐘 CONTENEUR POSTGRESQL — Terminal C
SELECT 1;
\q
```

> **Résultat attendu —** dans le Terminal B :
>
> - le handshake TCP : `Flags [S]`, `Flags [S.]`, `Flags [.]` (SYN, SYN/ACK, ACK) ;
> - puis les échanges PostgreSQL (authentification, requête, réponse).

Arrêter la capture : `Ctrl` + `C` dans le Terminal B.

#### 6.3.2. Capture dans un fichier pour Wireshark

**Terminal B — capture**

```bash
# 🐳 DOCKER — Terminal B
docker compose exec flask_api tcpdump -i any -nn port 5432 -w capture.pcap
```

- `-w capture.pcap` : enregistre les paquets dans un fichier, créé dans le répertoire de travail du conteneur (`/app`), pour une analyse ultérieure dans Wireshark.

**Terminal C — connexion PostgreSQL**

```bash
# 🐳 DOCKER — Terminal C
docker compose exec flask_api psql -h postgres_db -U admin -d students_db
```

```sql
-- 🐘 CONTENEUR POSTGRESQL — Terminal C
SELECT 1;
\q
```

Arrêter `tcpdump` avec `Ctrl` + `C` dans le Terminal B, puis copier le fichier du conteneur vers le dossier courant de l'hôte :

```bash
# 🐳 DOCKER — Terminal B, dans le dossier TP5/
docker compose cp flask_api:/app/capture.pcap .
```

Si besoin, vérifier le fichier dans le conteneur :

```bash
# 📦 CONTENEUR FLASK — Terminal A
ls -lh capture.pcap        # taille du fichier
tcpdump -r capture.pcap    # relecture de la capture en mode texte
```

Sur la 💻 machine hôte :

- ouvrir `capture.pcap` avec **Wireshark** (filtre : `tcp.port == 5432`) ;
- observer la séquence d'ouverture de connexion :

  ```text
  SYN
  SYN, ACK
  ACK
  ```

  Ce mécanisme est appelé **three-way handshake TCP** (voir TP2).

### 6.4. Observation détaillée des requêtes SQL

Objectif : analyser le contenu des requêtes SQL échangées entre le client et PostgreSQL, directement dans `tcpdump` ou dans Wireshark (plus lisible).

#### 6.4.1. Analyse directe avec `tcpdump`

**Terminal B**

```bash
# 🐳 DOCKER — Terminal B
docker compose exec flask_api tcpdump -i any -nn -tttt -s 0 -X port 5432
```

| Option | Rôle |
| --- | --- |
| `-s 0` | Capture les paquets en entier (taille de capture maximale) |
| `-X` | Contenu en hexadécimal et en ASCII (`-A` afficherait uniquement l'ASCII) |

**Terminal C**

```bash
# 🐳 DOCKER — Terminal C
docker compose exec flask_api psql -h postgres_db -U admin -d students_db
```

Exécuter quelques requêtes :

```sql
-- 🐘 CONTENEUR POSTGRESQL — Terminal C
SELECT 1;
SELECT NOW();
\q
```

Puis arrêter la capture (`Ctrl` + `C` dans le Terminal B).

> **Remarque —** le protocole PostgreSQL découpe les échanges en messages binaires, mais le texte des requêtes SQL y figure tel quel. Dans cette configuration, aucun chiffrement TLS n'est activé : les requêtes (`SELECT NOW()`) et les résultats sont **lisibles** dans la capture. L'authentification SCRAM-SHA-256 protège le mot de passe (il ne circule pas en clair), mais ne chiffre pas le reste de la session. Distinguer dans la capture les échanges d'authentification (`SCRAM-SHA-256`) des requêtes.

#### 6.4.2. Capture pour analyse avec Wireshark

**Terminal B — capture**

```bash
# 🐳 DOCKER — Terminal B
docker compose exec flask_api tcpdump -i any -s 0 -w postgres.pcap port 5432
```

**Terminal C — génération du trafic**

```bash
# 🐳 DOCKER — Terminal C
docker compose exec flask_api psql -h postgres_db -U admin -d students_db
```

```sql
-- 🐘 CONTENEUR POSTGRESQL — Terminal C
SELECT 1;
\q
```

Arrêter la capture (`Ctrl` + `C` dans le Terminal B), puis copier le fichier sur l'hôte :

```bash
# 🐳 DOCKER — Terminal B, dans le dossier TP5/
docker compose cp flask_api:/app/postgres.pcap .
```

Ouvrir `postgres.pcap` avec **Wireshark** et :

- filtrer sur `tcp.port == 5432` (Wireshark décode automatiquement le protocole `PGSQL`) ;
- reconstituer le flux TCP (*clic droit → Suivre → Flux TCP*) ;
- observer la séquence : handshake TCP, authentification PostgreSQL, requête, réponse.

> **Attention —** les fichiers `.pcap` contiennent le contenu des échanges : ils restent sur le poste et ne sont pas diffusés (voir [DOCUMENT_0, § 8.3](../DOCUMENT_0.md#83-règles-impératives)).

---

## Partie 7 – Isolation réseau

Dans le navigateur, recharger le tableau de bord et noter l'état de la base :

```text
# 🌐 NAVIGATEUR
http://localhost:5000
```

Depuis la **machine hôte** (Terminal B), déconnecter le conteneur Flask du réseau `backend` (une seule des deux formes) :

```bash
# 🐳 DOCKER — Terminal B
docker compose ps
docker network disconnect tp5_backend tp5-flask_api-1
# OU, sans saisir le nom du conteneur :
docker network disconnect tp5_backend $(docker compose ps -q flask_api)
```

> **Remarque —** la forme `$(...)` fonctionne sous Linux, macOS et PowerShell ; dans l'invite `cmd`, utiliser le nom du conteneur.

Dans le conteneur Flask (le Terminal A reste ouvert) :

```bash
# 📦 CONTENEUR FLASK — Terminal A
ping -c 2 postgres_db
```

> **Résultat attendu —** `ping: postgres_db: Name or service not known` : le conteneur Flask ne partage plus aucun réseau avec PostgreSQL, le DNS interne ne résout plus son nom et aucune route n'y mène.

Recharger le tableau de bord :

```text
# 🌐 NAVIGATEUR
http://localhost:5000
```

> **Résultat attendu —** après quelques secondes, la page s'affiche avec « Base de données : Indisponible » et aucun étudiant ; l'application elle-même reste joignable par le réseau `frontend`.

Reconnecter le réseau :

```bash
# 🐳 DOCKER — Terminal B
docker network connect tp5_backend tp5-flask_api-1
# OU
docker network connect tp5_backend $(docker compose ps -q flask_api)
```

```bash
# 📦 CONTENEUR FLASK — Terminal A
ping -c 2 postgres_db
```

> **Résultat attendu —** le ping fonctionne de nouveau, et le tableau de bord affiche « Base de données : Connecté ».

---

## Partie 8 – Isolation du système de fichiers

Dans le conteneur Flask (Terminal A, ou `docker compose exec flask_api bash`), créer deux fichiers : l'un dans le répertoire de travail `/app`, l'autre dans le dossier `logs` monté depuis l'hôte :

```bash
# 📦 CONTENEUR FLASK — Terminal A
touch test.txt
touch logs/test_logs.txt
ls
ls logs
```

Sur la machine hôte, dans le dossier `TP5/` :

```bash
# 💻 MACHINE HÔTE — Terminal B, dans le dossier TP5/ (sous PowerShell : dir et dir logs)
ls
ls logs
```

> **Résultat attendu —** `test.txt` **n'existe pas** sur l'hôte ; `test_logs.txt` apparaît dans `logs/`.

**Question**

Expliquer la différence entre les deux fichiers.

<details>
<summary><strong>Réponse</strong></summary>

Chaque conteneur possède **son propre système de fichiers** (namespace de montage, couche modifiable au-dessus de l'image) : `test.txt` n'existe que dans le conteneur et disparaîtra à sa suppression.

Le dossier `/app/logs` est un **bind mount** du dossier `logs` de l'hôte (TP3, TP4) : ce qui y est écrit est écrit directement sur l'hôte. L'isolation ne s'applique pas aux dossiers explicitement partagés.

</details>

---

## Arrêt des conteneurs

Quitter le conteneur Flask si ce n'est pas déjà fait :

```bash
# 📦 CONTENEUR FLASK — Terminal A
exit
```

Arrêter et supprimer les conteneurs et les réseaux du projet :

```bash
# 🐳 DOCKER — Terminal A, dans le dossier TP5/
docker compose down
docker ps
```

> **Résultat attendu —** aucun conteneur du TP5 ne reste actif ; le volume `tp5_pgdata` est conservé.

Pour réinitialiser la base, et seulement dans ce cas :

```bash
# 🐳 DOCKER — Terminal A, dans le dossier TP5/
docker compose down -v
```

> **Attention —** cette commande supprime le volume `tp5_pgdata` et toutes les données PostgreSQL du TP5.

---

## Vérification finale et erreurs fréquentes

> **Résultat attendu —** les deux réseaux `tp5_frontend` et `tp5_backend` existent ; PostgreSQL n'est connecté qu'au réseau `backend` et n'est pas publié ; le conteneur Flask résout `postgres_db` et s'y connecte ; la déconnexion du `backend` rend la base injoignable, sa reconnexion rétablit le service.

> **En cas d'erreur —**
> - `port is already allocated` : les services du TP4 tournent encore (`docker compose down` dans `TP4/`).
> - `bash: ip: command not found`, `ping: command not found`, `psql: command not found` ou `tcpdump: executable file not found` : les outils n'ont pas été installés, ou le conteneur a été recréé depuis (voir partie 2.2).
> - `service "flask_api" is not running` : vérifier `docker compose ps` et les journaux (`docker compose logs flask_api`).
> - `Error response from daemon: No such container` lors de `docker network disconnect` : vérifier le nom exact du conteneur avec `docker compose ps`, ou utiliser la forme `$(docker compose ps -q flask_api)`.
> - `docker compose cp` ne trouve pas le fichier : la capture a été arrêtée avant d'avoir été écrite, ou le nom de fichier diffère ; vérifier avec `ls -lh` dans le conteneur.

---

## Synthèse

Docker s'appuie sur plusieurs mécanismes Linux.

| Mécanisme | Rôle |
| --- | --- |
| Namespaces | Isolation (processus, réseau, système de fichiers) |
| Interfaces veth | Interfaces virtuelles reliant chaque conteneur à un bridge |
| Bridge Linux | Commutation entre les conteneurs d'un même réseau |
| iptables | NAT pour la publication de ports, isolation entre réseaux |
| DNS interne | Résolution des noms de services (`127.0.0.11`) |

Un conteneur se comporte donc **comme une petite machine isolée** du point de vue du réseau et des fichiers, tout en partageant le noyau de l'hôte : ce n'est pas une machine virtuelle.

---

## Questions de compréhension (synthèse)

1. Pourquoi l'API peut-elle joindre `postgres_db` sans connaître son adresse IP ?
2. Pourquoi la base reste-t-elle accessible à l'API alors que son port 5432 n'est pas publié sur l'hôte ?
3. Quel est l'intérêt de séparer `frontend` et `backend` ?
4. Que montre `docker network disconnect` sur la communication entre conteneurs ?
5. Pourquoi un fichier créé dans le conteneur n'apparaît-il pas sur l'hôte, sauf dans le dossier `logs` ?
6. Que révèle la capture du trafic PostgreSQL sur la confidentialité des échanges ? Quelle mesure permettrait de la renforcer ?

## Bilan

Savoir :

- lister et inspecter les réseaux Docker (sous-réseau, passerelle, conteneurs) ;
- expliquer la résolution DNS interne entre services ;
- justifier qu'une base non publiée reste joignable sur le réseau interne ;
- capturer et analyser le trafic entre conteneurs (ICMP, TCP, PostgreSQL) ;
- démontrer l'isolation réseau et l'isolation du système de fichiers d'un conteneur.

> **Pour le dossier technique —** voir [DOCUMENT_0, § 10.4 – TP5](../DOCUMENT_0.md#tp5--réseaux-docker-et-segmentation).

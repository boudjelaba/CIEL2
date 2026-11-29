# TP4 – Déployer une API multi-conteneurs avec Docker Compose

| Fiche du TP | |
| --- | --- |
| **Durée** | ≈ 1 h |
| **Prérequis** | **TP3 terminé** (image, conteneur, bind mount, mapping de ports) ; notions de base de données relationnelle et de SQL (`SELECT`) ; lecture conseillée : [COURS_DOCKER.md](../COURS_DOCKER.md), parties 5 à 7 |
| **Notions abordées** | Docker Compose ; variables d'environnement ; volume nommé ; `depends_on` et `healthcheck` ; résolution DNS des noms de services ; Flask-SQLAlchemy, application factory, blueprint ; templates Jinja2 |
| **Compétences** | **C09 — Installer** (architecture multi-conteneurs) ; **C08 — Coder** (API + ORM) ; **C10 — Exploiter** (volumes, journaux) ; notions de sécurité d'infrastructure — activité D2, tâches D2-T1 et D2-T3 |
| **Environnements** | 💻 machine hôte · 🐳 Docker · 🐘 PostgreSQL · 🌐 navigateur |
| **Guide général** | [DOCUMENT_0.md](../DOCUMENT_0.md) (conventions, sécurité, dossier technique) |

## Objectifs

- Déployer une application **multi-conteneurs** avec Docker Compose.
- Faire communiquer une API Flask et une base PostgreSQL.
- Utiliser des variables d'environnement pour la configuration.
- Mettre en place un volume PostgreSQL persistant.
- Comprendre l'association `depends_on` + `healthcheck`.

> **Avant de commencer —**
> - Docker Desktop est démarré (ou le service Docker sous Linux) ; `docker compose version` affiche une version 2 ou plus récente.
> - Les conteneurs du TP3 sont arrêtés : `docker ps` ne doit afficher aucun conteneur `flask-api` (le port 5000 doit être libre).
> - Toutes les commandes `docker compose` s'exécutent depuis le dossier `TP4/`, qui contient `docker-compose.yml`.
> - Un accès à Internet est nécessaire au premier lancement (téléchargement des images `python:3.12-slim` et `postgres:15`).

---

## Contexte professionnel

Vous devez déployer une API de gestion d'étudiants.

Contraintes :

- exposer un service HTTP ;
- stocker les données dans une base PostgreSQL ;
- fonctionner dans un environnement isolé ;
- être redémarrable sans perte de données ;
- sécuriser l'architecture réseau (la base n'est pas exposée).

Architecture cible :

```text
                 Machine hôte
   Client (curl, navigateur) → localhost:5000
                     │  port publié 5000:5000
┌────────────────────┼───────────────────────────┐
│ Réseau Docker du projet (tp4_default)          │
│                    ▼                           │
│        flask_api (API Flask, port 5000)        │
│                    │  postgres_db:5432         │
│                    ▼                           │
│        postgres_db (PostgreSQL, non publié)    │
└────────────────────┼───────────────────────────┘
                     ▼
          Volume nommé tp4_pgdata (données)
```

---

## 1. Structure du projet

Cette version reprend le service Flask des TP1 à TP3 et le réorganise en *package* pour séparer les routes, les modèles et les templates.

```text
TP4/
├── src/
│   └── app/
│       ├── __init__.py
│       ├── routes.py
│       ├── models.py
│       └── templates/
│           └── index.html
├── run.py
├── requirements.txt
├── logs/               (créé automatiquement au premier lancement)
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
└── .gitignore
```

### `requirements.txt`

```text
Flask==3.1.3
Flask-SQLAlchemy==3.1.1
SQLAlchemy==2.0.58
psycopg2-binary==2.9.13
```

Les versions sont figées pour que chaque poste installe exactement les mêmes bibliothèques (reproductibilité).

| Paquet | Rôle |
| --- | --- |
| `Flask` | Framework web |
| `Flask-SQLAlchemy` / `SQLAlchemy` | ORM : manipulation de la base à travers des classes Python |
| `psycopg2-binary` | Pilote de connexion à PostgreSQL |

### `src/app/__init__.py`

La fonction `create_app()` (*application factory*) crée et configure l'application. L'adresse de la base est construite à partir des **variables d'environnement** et du **nom du service** `postgres_db`.

```python
import logging
import os

from flask import Flask, jsonify, render_template

from .models import Student, db
from .routes import student_bp


def create_app():
    # Journalisation : dans le fichier logs/log.txt (bind mount ./logs)
    # ET dans la console (visible avec `docker logs flask_api`).
    os.makedirs("logs", exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(message)s",
        handlers=[
            logging.FileHandler("logs/log.txt", encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )

    app = Flask(__name__)

    app.config["SQLALCHEMY_DATABASE_URI"] = (
        f"postgresql://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}"
        f"@postgres_db:5432/{os.getenv('POSTGRES_DB')}"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)
    app.register_blueprint(student_bp)

    @app.route("/")
    def home():
        students = Student.query.order_by(Student.id).all()
        logging.info("Page d'accueil consultée")
        return render_template(
            "index.html",
            service_status="Application Flask en ligne",
            database_status="PostgreSQL connecté",
            students=students
        )

    @app.route("/api/status")
    def status():
        return jsonify({"status": "OK"})

    @app.route("/api/student-status")
    def student_status():
        return jsonify({"status": "ok", "message": "API Student Running"})

    @app.route("/api/user/<name>")
    def user(name):
        return jsonify({"name": name, "role": "student"})

    with app.app_context():
        db.create_all()

    return app
```

### `src/app/routes.py`

```python
import logging

from flask import Blueprint, jsonify, request

from .models import Student, db

student_bp = Blueprint("student_bp", __name__, url_prefix="/students")


@student_bp.route("", methods=["GET"])
@student_bp.route("/", methods=["GET"])
def list_students():
    students = Student.query.order_by(Student.id).all()
    result = [
        {"id": student.id, "name": student.name, "email": student.email}
        for student in students
    ]
    logging.info("Liste des étudiants consultée")
    return jsonify(result)


@student_bp.route("", methods=["POST"])
@student_bp.route("/", methods=["POST"])
def add_student():
    data = request.get_json()

    if not data or not data.get("name") or not data.get("email"):
        return jsonify({"error": "Invalid data"}), 400

    student = Student(name=data["name"], email=data["email"])
    db.session.add(student)
    db.session.commit()
    logging.info("Étudiant ajouté")

    return jsonify({"message": "Student added"}), 201
```

### `src/app/models.py`

```python
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Student(db.Model):
    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(100), nullable=False)
```

### `src/app/templates/index.html`

Le template reçoit les valeurs transmises par `home()` et les affiche avec les expressions `{{ ... }}`. Les blocs `{% ... %}` permettent de tester une condition et de parcourir la liste des étudiants.

```html
<!doctype html>
<html lang="fr">
<head>
    <meta charset="utf-8">
    <title>Application Flask — TP4</title>
</head>
<body>
    <h1>Application de gestion des étudiants</h1>

    <h2>État des services</h2>
    <p>Application : {{ service_status }}</p>
    <p>Base de données : {{ database_status }}</p>

    <h2>Étudiants ({{ students|length }})</h2>
    {% if students %}
    <ul>
        {% for student in students %}
        <li>{{ student.name }} — {{ student.email }}</li>
        {% endfor %}
    </ul>
    {% else %}
    <p>Aucun étudiant enregistré.</p>
    {% endif %}

    <h2>Routes API</h2>
    <ul>
        <li><a href="/api/status">État JSON</a></li>
        <li><a href="/api/student-status">Message d'état de l'API étudiants</a></li>
        <li><a href="/api/user/eleve">Profil JSON</a></li>
        <li><a href="/students">Liste JSON des étudiants</a></li>
    </ul>
</body>
</html>
```

### `run.py`

```python
import os
from src.app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=os.getenv("FLASK_DEBUG", "False") == "True"
    )
```

Le mode debug n'est activé que si la variable d'environnement `FLASK_DEBUG` vaut `True` : il reste **désactivé** par défaut, car le débogueur interactif ne doit jamais être joignable depuis le réseau.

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

### `docker-compose.yml`

```yaml
# Nom du projet Compose : fixe le préfixe des ressources créées
# (volume tp4_pgdata, réseau tp4_default), quel que soit le nom du dossier.
name: tp4

services:
  flask_api:
    build: .
    container_name: flask_api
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

  postgres_db:
    image: postgres:15
    container_name: postgres_db
    environment:
      POSTGRES_USER: admin
      POSTGRES_PASSWORD: admin
      POSTGRES_DB: students_db
    volumes:
      - pgdata:/var/lib/postgresql/data
    # Port PostgreSQL NON publié sur l'hôte : l'API y accède par le réseau
    # Docker et les vérifications se font avec `docker exec ... psql`.
    # Option (client graphique sur l'hôte) : décommenter les deux lignes
    # suivantes. La liaison à 127.0.0.1 évite d'exposer la base au réseau local.
    # ports:
    #   - "127.0.0.1:5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U admin -d students_db"]
      interval: 5s
      timeout: 5s
      retries: 5

volumes:
  pgdata:
```

| Directive | Rôle |
| --- | --- |
| `name: tp4` | Nom du projet : préfixe des ressources créées (`tp4_pgdata`, `tp4_default`) |
| `build: .` | Construit l'image de l'API à partir du `Dockerfile` du dossier |
| `image: postgres:15` | Utilise l'image officielle PostgreSQL |
| `container_name` | Nom fixe des conteneurs (`flask_api`, `postgres_db`) |
| `ports` | Publie le port 5000 de l'API sur l'hôte ; PostgreSQL n'est **pas** publié |
| `environment` | Variables d'environnement (identifiants de la base) |
| `volumes` | Bind mount `./logs` pour les journaux ; volume nommé `pgdata` pour les données PostgreSQL |
| `healthcheck` | Teste régulièrement si PostgreSQL accepte les connexions (`pg_isready`) |
| `depends_on: condition: service_healthy` | Ne démarre l'API qu'une fois PostgreSQL déclaré sain |

> **Remarque —** les deux services sont automatiquement raccordés à un réseau créé par Compose (`tp4_default`), sur lequel chaque service est joignable par son **nom**.

### `.dockerignore`

Exclut du contexte de construction les fichiers inutiles ou sensibles :

```text
.venv
__pycache__
*.pyc
.git
.gitignore
.env
logs
*.pcap
```

### `.gitignore`

Exclut du dépôt Git les fichiers générés et les secrets :

```text
.venv/
__pycache__/
*.pyc
*.pyo
*.pyd
*.sqlite3
*.log
logs/
*.pcap
.env
```

---

## 2. Environnement virtuel (facultatif)

L'application est conçue pour s'exécuter **dans Docker** : elle se connecte à l'hôte `postgres_db`, qui n'existe que sur le réseau Docker du projet. Un environnement virtuel local n'est donc **pas nécessaire** ; il sert seulement à l'autocomplétion et à la vérification du code dans l'éditeur.

```bash
# 💻 MACHINE HÔTE — Linux / macOS (python3 si python n'existe pas)
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

```powershell
# 💻 MACHINE HÔTE — Windows PowerShell (en cmd : .venv\Scripts\activate.bat)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Vérifier l'installation (commande identique sur tous les systèmes) :

```bash
# 💻 MACHINE HÔTE — environnement virtuel activé
pip show Flask psycopg2-binary
```

---

## 3. Lancement

Vérifier que Docker répond :

```bash
# 🐳 DOCKER — dans le dossier TP4/
docker info
```

Construire l'image et lancer les deux conteneurs en arrière-plan :

```bash
# 🐳 DOCKER — dans le dossier TP4/
docker compose up -d --build
```

> **Remarque —** au premier lancement, PostgreSQL initialise la base : l'API ne démarre qu'après quelques secondes, lorsque le `healthcheck` est validé.

Vérifier l'état des services :

```bash
# 🐳 DOCKER
docker compose ps
```

> **Résultat attendu —** (colonnes simplifiées)
>
> ```text
> NAME          SERVICE       STATUS                    PORTS
> flask_api     flask_api     Up 5 seconds              0.0.0.0:5000->5000/tcp
> postgres_db   postgres_db   Up 11 seconds (healthy)   5432/tcp
> ```
>
> La colonne `PORTS` de PostgreSQL indique `5432/tcp` **sans** `0.0.0.0:` : le port est utilisé à l'intérieur du réseau Docker mais n'est pas publié sur l'hôte.

Vérifier la présence du volume PostgreSQL :

```bash
# 🐳 DOCKER
docker volume ls
```

> **Résultat attendu —** un volume nommé `tp4_pgdata`.

Suivre les journaux de l'API (`Ctrl` + `C` pour arrêter l'affichage, sans arrêter le conteneur) :

```bash
# 🐳 DOCKER
docker compose logs -f flask_api
```

Adresses disponibles :

```text
# 🌐 NAVIGATEUR
http://localhost:5000                   page HTML (état des services, liste des étudiants)
http://localhost:5000/api/status        route d'état des TP1 à TP3
http://localhost:5000/api/student-status  message d'état de l'API étudiants
http://localhost:5000/students          liste JSON des étudiants (ou /students/)
```

## 4. Tester l'API

### 4.1. Vérifier l'API

```bash
# 💻 MACHINE HÔTE
curl -i http://localhost:5000/
curl http://localhost:5000/api/status
curl http://localhost:5000/api/student-status
```

> **Résultat attendu —** `200 OK` pour la page, puis `{"status":"OK"}` et `{"message":"API Student Running","status":"ok"}`.
>
> Flask trie les clés des objets JSON par ordre alphabétique : `message` apparaît avant `status`.

### 4.2. Lister les étudiants

```bash
# 💻 MACHINE HÔTE
curl http://localhost:5000/students
```

> **Résultat attendu —** `[]` : un tableau JSON, vide au départ.

### 4.3. Ajouter un étudiant

Les données saisies sont **fictives** ; les adresses utilisent le domaine réservé `example.org`.

```bash
# 💻 MACHINE HÔTE — Linux / macOS
curl -X POST http://localhost:5000/students \
     -H "Content-Type: application/json" \
     -d '{"name":"Carnus","email":"carnus@example.org"}'
```

```powershell
# 💻 MACHINE HÔTE — Windows PowerShell
Invoke-RestMethod -Method Post -Uri http://localhost:5000/students `
  -ContentType "application/json" `
  -Body '{"name":"Carnus","email":"carnus@example.org"}'
```

> **Résultat attendu —** `{"message":"Student added"}` (code 201).

Vérifier l'ajout :

```bash
# 💻 MACHINE HÔTE
curl http://localhost:5000/students
```

> **Résultat attendu —** `[{"email":"carnus@example.org","id":1,"name":"Carnus"}]`. L'étudiant apparaît aussi dans la page `http://localhost:5000`.

### 4.4. Vérifier les journaux

```bash
# 🐳 DOCKER
docker logs flask_api
docker logs postgres_db
```

> **Résultat attendu —** les journaux de l'API montrent les requêtes reçues (`"POST /students HTTP/1.1" 201`) ; ceux de PostgreSQL se terminent par `database system is ready to accept connections`. Les mêmes lignes de l'API sont écrites dans `logs/log.txt` sur l'hôte (bind mount).

### 4.5. Interroger directement la base

Ouvrir une console `psql` **dans le conteneur PostgreSQL** (le client `psql` est fourni par l'image `postgres:15`) :

```bash
# 🐳 DOCKER
docker exec -it postgres_db psql -U admin -d students_db
```

L'invite devient `students_db=#`. Exécuter :

```sql
-- 🐘 CONTENEUR POSTGRESQL
\dt
SELECT * FROM students;
\q
```

| Commande | Rôle |
| --- | --- |
| `\dt` | Liste les tables (la table `students` a été créée par `db.create_all()`) |
| `SELECT * FROM students;` | Affiche les enregistrements (le point-virgule est obligatoire) |
| `\q` | Quitte `psql` et revient au terminal de la machine hôte |

## 5. Exercice : persistance

1. Ajouter un étudiant :

    ```bash
    # 💻 MACHINE HÔTE — Linux / macOS (sous PowerShell, adapter avec Invoke-RestMethod comme au § 4.3)
    curl -X POST http://localhost:5000/students \
         -H "Content-Type: application/json" \
         -d '{"name":"Exercice","email":"exercice@example.org"}'
    curl http://localhost:5000/students
    ```

2. Arrêter et supprimer les conteneurs **sans** supprimer le volume, puis relancer :

    ```bash
    # 🐳 DOCKER — dans le dossier TP4/
    docker compose down
    docker compose up -d
    ```

3. Vérifier que l'étudiant existe toujours. Expliquer pourquoi.

    ```bash
    # 💻 MACHINE HÔTE
    curl http://localhost:5000/students
    ```

4. Vérifier que le volume existe et l'inspecter :

    ```bash
    # 🐳 DOCKER
    docker volume ls
    docker volume inspect tp4_pgdata
    ```

> **Résultat attendu —** les étudiants sont toujours présents ; `docker volume inspect` affiche notamment le nom `tp4_pgdata` et son point de montage (`Mountpoint`) géré par Docker.

## 6. Réinitialiser la base (démonstration)

> **Attention —** l'option `-v` supprime le volume `tp4_pgdata` et **toutes les données** de la base.

```bash
# 🐳 DOCKER — dans le dossier TP4/
docker compose down -v
docker compose up -d
```

Vérifier :

```bash
# 💻 MACHINE HÔTE (attendre quelques secondes que l'API redémarre)
curl http://localhost:5000/students
```

> **Résultat attendu —** `[]` : le volume a été supprimé, la base a été recréée, la table est vide.

Remarques :

- `logs/log.txt` est écrit dans le dossier `logs` monté depuis l'hôte : il n'est pas concerné par `down -v`. Ce montage est conservé au TP5.
- `.dockerignore` évite de copier `.venv`, `__pycache__` ou `logs` dans l'image.
- Le volume nommé assure la persistance de PostgreSQL ; les identifiants passent par des variables d'environnement.

---

## 7. Notions de sécurité

1. Pourquoi ne pas exposer le port PostgreSQL sur le réseau, et encore moins sur Internet ?
2. Que se passe-t-il si l'on remplace `0.0.0.0` par `127.0.0.1` dans `run.py` ?
3. Quel est l'intérêt d'un volume pour la base de données ?

<details>
<summary><strong>Réponses</strong></summary>

1. Une base exposée peut être sondée par n'importe quelle machine qui atteint le port : tentatives de connexion, attaques par dictionnaire sur des mots de passe faibles (comme `admin` / `admin`), exploitation de vulnérabilités du serveur. Seule l'API a besoin de la base : PostgreSQL reste donc sur le réseau Docker, sans publication de port.
2. Flask n'écoute plus que sur l'interface de bouclage du conteneur : l'API devient injoignable depuis l'hôte, même avec le port publié (voir TP3, partie 4).
3. Les données sont stockées en dehors du conteneur : elles survivent à sa suppression, à sa recréation (`docker compose down` / `up`) et à la mise à jour de l'image.

</details>

> **Pour aller plus loin —** pour connecter un client graphique (pgAdmin, DBeaver…) depuis l'hôte, décommenter dans `docker-compose.yml` la publication `127.0.0.1:5432:5432` : la base n'est alors joignable que depuis le poste lui-même. En situation réelle, les identifiants seraient placés dans un fichier `.env` non versionné.

---

## 8. Vérification finale et erreurs fréquentes

> **Résultat attendu —** `docker compose ps` affiche les deux services, PostgreSQL en `(healthy)` ; les routes `/api/status`, `/api/student-status`, `/api/user/<name>` et `/students` répondent en JSON ; les étudiants ajoutés survivent à `docker compose down` / `up`.

> **En cas d'erreur —**
> - `port is already allocated` sur 5000 : un conteneur du TP3 tourne encore (`docker ps`, puis `docker stop <id>`).
> - `Conflict. The container name "/flask_api" is already in use` : un ancien conteneur porte ce nom ; exécuter `docker compose down` dans `TP4/`, ou `docker rm -f flask_api postgres_db`.
> - `dependency failed to start: container postgres_db is unhealthy` : consulter `docker logs postgres_db` ; si la base a été initialisée avec d'autres identifiants, la réinitialiser avec `docker compose down -v`.
> - `curl` renvoie `Connection reset` ou `Empty reply` juste après le lancement : l'API démarre encore ; attendre quelques secondes et vérifier `docker compose ps`.
> - `415 Unsupported Media Type` sur un `POST` : l'en-tête `Content-Type: application/json` est absent.
> - `400` et `{"error":"Invalid data"}` : le JSON envoyé ne contient pas `name` et `email`.
> - Modifications du code sans effet : relancer avec `docker compose up -d --build`.

---

## Questions de compréhension (synthèse)

1. À quoi sert `depends_on: condition: service_healthy` ? Que se passerait-il sans le `healthcheck` ?
2. Comment l'API retrouve-t-elle la base alors qu'aucune adresse IP n'est écrite en dur ?
3. Pourquoi les identifiants de la base sont-ils passés par variables d'environnement plutôt qu'écrits dans le code ?
4. Quelle est la différence entre `docker compose down` et `docker compose down -v` pour les données ?
5. Pourquoi est-il préférable de ne pas rendre PostgreSQL directement accessible depuis l'extérieur de l'infrastructure, alors que l'API Flask doit être accessible par le client ?

## Bilan

Savoir :

- écrire un `docker-compose.yml` orchestrant plusieurs services ;
- configurer une application par variables d'environnement ;
- faire dialoguer une API et une base via le nom de service ;
- garantir la persistance d'une base avec un volume nommé ;
- synchroniser le démarrage des services avec `healthcheck` et `depends_on`.

> **Pour le dossier technique —** voir [DOCUMENT_0, § 10.4 – TP4](../DOCUMENT_0.md#tp4--orchestration-des-services-avec-docker-compose).

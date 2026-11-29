# TP3 – Conteneurisation avec Docker

| Fiche du TP | |
| --- | --- |
| **Durée** | ≈ 1 h |
| **Prérequis** | **TP1 et TP2 terminés** (service Flask, notions réseau) ; Docker installé et fonctionnel (Docker Desktop ou Docker Engine) ; lecture conseillée : [COURS_DOCKER.md](../COURS_DOCKER.md), parties 1 à 5 et 6.1–6.2 |
| **Notions abordées** | Image et conteneur ; `Dockerfile` (`FROM`, `WORKDIR`, `COPY`, `RUN`, `EXPOSE`, `CMD`) ; `docker build`, `docker run`, `docker ps`, `docker stop`, `docker rm` ; publication de ports `-p hôte:conteneur`, NAT ; réseau `bridge`, adresse IP interne, namespaces ; bind mount (`-v`) et persistance des données |
| **Compétences** | **C09 — Installer un réseau / système informatique** (déploiement conteneurisé) ; **C08 — Coder** (`Dockerfile`) ; **C10 — Exploiter** (réseau et volumes) — tâche D2-T3 |
| **Environnements** | 💻 machine hôte · 🐳 Docker · 🌐 navigateur |
| **Guide général** | [DOCUMENT_0.md](../DOCUMENT_0.md) (conventions, sécurité, dossier technique) |

## Objectifs

- Conteneuriser un service Flask avec un `Dockerfile`.
- Construire une image et lancer un conteneur.
- Comprendre la publication de ports (`-p`) et le NAT Docker.
- Externaliser des données avec un bind mount.
- Comprendre le rôle de `0.0.0.0` dans un conteneur et l'isolation réseau.

> **Avant de commencer —**
> - Docker Desktop est démarré (Windows, macOS) ou le service Docker est actif (Linux) : `docker version` doit afficher une section `Server`.
> - Toutes les commandes s'exécutent sur la machine hôte, depuis le dossier `TP3/` (celui qui contient le `Dockerfile`).
> - Le serveur Flask du TP2 est arrêté (`Ctrl` + `C`) : le port 5000 doit être libre.
> - L'environnement virtuel Python n'est plus nécessaire : Python et Flask sont installés **dans l'image**.

---

On exécute maintenant le même service dans un conteneur.

Reprendre la version obtenue au TP2. Le fichier `src/app.py` fourni dans ce dossier conserve la page HTML et les deux routes JSON `/api/status` et `/api/user/<name>`, et ajoute la journalisation utilisée dans la partie 5 :

```python
from datetime import datetime
import logging
import os

from flask import Flask, jsonify, render_template

# Journalisation : dans le fichier logs/log.txt (persisté par le bind mount)
# ET dans la console (visible avec `docker logs`).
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

@app.route("/")
def home():
    logging.info("Page d'accueil consultée")
    return render_template("index.html")

@app.route("/api/status")
def status():
    logging.info("Route API status consultée")
    return jsonify({
        "status": "OK",
        "timestamp": datetime.now().isoformat()
    })

@app.route("/api/user/<name>")
def user(name):
    logging.info("Route API user consultée")
    return jsonify({
        "name": name,
        "role": "student"
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
```

> **Remarque —** les messages sont écrits à la fois dans le fichier `logs/log.txt` et dans la console : ils sont donc visibles avec `docker logs`.

---

## Partie 1 – Image et conteneur

Créer le fichier `Dockerfile` à la racine du dossier `TP3/` :

```dockerfile
FROM python:3.12-slim

# Affiche immédiatement les sorties Python dans `docker logs`
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/

EXPOSE 5000

CMD ["python", "src/app.py"]
```

| Instruction | Rôle |
| --- | --- |
| `FROM python:3.12-slim` | Image de base : Debian allégée avec Python 3.12 |
| `ENV PYTHONUNBUFFERED=1` | Affiche immédiatement les sorties de Python dans les journaux du conteneur |
| `WORKDIR /app` | Répertoire de travail dans l'image |
| `COPY requirements.txt .` puis `RUN pip install ...` | Installe les dépendances (étape mise en cache par Docker) |
| `COPY src/ ./src/` | Copie le code de l'application |
| `EXPOSE 5000` | **Documente** le port utilisé (ne le publie pas) |
| `CMD [...]` | Commande lancée au démarrage du conteneur |

### 1.1. Construire l'image

```bash
# 🐳 DOCKER — dans le dossier TP3/
docker build -t flask-api .
```

Le point final désigne le **contexte de construction** : le dossier courant, qui contient le `Dockerfile`.

Vérifier :

```bash
# 🐳 DOCKER
docker images
```

> **Résultat attendu —** l'image `flask-api` (tag `latest`) apparaît dans la liste.

**Question**

Quelle est la différence entre une image Docker et un conteneur Docker ?

<details>
<summary><strong>Réponse</strong></summary>

| Image | Conteneur |
| --- | --- |
| Modèle statique, en lecture seule | Instance en cours d'exécution (ou arrêtée) créée à partir d'une image |

Une même image peut servir à créer plusieurs conteneurs indépendants.

</details>

### 1.2. Vérifier dans Docker Desktop (facultatif)

> **Remarque —** Docker Desktop n'est **pas obligatoire**. Avec Docker Engine sous Linux, ignorer les étapes « Docker Desktop » : `docker images`, `docker ps` et `docker inspect` donnent les mêmes informations dans le terminal.

1. Dans Docker Desktop, ouvrir l'onglet **Images**.
2. Vérifier que `flask-api` apparaît.

## Partie 2 – Lancer un conteneur

```bash
# 🐳 DOCKER — Terminal A
docker run -p 5000:5000 flask-api
```

Le conteneur s'exécute au premier plan : le Terminal A affiche ses journaux et reste occupé.

Dans un **second terminal** (Terminal B), tester :

```bash
# 💻 MACHINE HÔTE — Terminal B
curl http://localhost:5000/api/status
```

> **Résultat attendu —** `{"status":"OK","timestamp":"..."}`. Les lignes de journal correspondantes apparaissent dans le Terminal A.

La page HTML reste accessible ; ses liens ouvrent les réponses JSON des routes API :

```text
# 🌐 NAVIGATEUR
http://localhost:5000/
```

**Observer dans Docker Desktop (facultatif)**

Onglet **Containers** → conteneur basé sur `flask-api` :

- le **port mapping** (5000 → 5000) ;
- le **Container ID**.

Sans Docker Desktop :

```bash
# 🐳 DOCKER — Terminal B
docker ps
```

> **Résultat attendu —** une ligne avec l'image `flask-api`, un identifiant (`CONTAINER ID`), un nom généré automatiquement (`NAMES`) et la colonne `PORTS` : `0.0.0.0:5000->5000/tcp`.

**Question**

Où s'exécute maintenant le processus Python ?

- Sur l'hôte ?
- Dans une machine virtuelle ?
- Dans un conteneur ?

<details>
<summary><strong>Réponse</strong></summary>

Dans un **conteneur**, isolé du reste du système par les namespaces Linux.

> Ce n'est **pas** une machine virtuelle complète : le conteneur partage le noyau de l'hôte (ou celui de la machine virtuelle légère de Docker Desktop sous Windows et macOS).

```text
Navigateur / curl
    │
    ▼
Machine hôte
Port 5000
    │
    │ NAT Docker (publication de port)
    ▼
Conteneur
Port 5000
    │
    ▼
Processus Flask
```

</details>

### Tester une connexion vers un port fermé

```bash
# 💻 MACHINE HÔTE — Terminal B
curl http://127.0.0.1:5999
```

**Question**

Quel message apparaît ? Que signifie-t-il ?

<details>
<summary><strong>Réponse</strong></summary>

`curl: (7) Failed to connect to 127.0.0.1 port 5999 ... Couldn't connect to server`

Aucun processus n'écoute et aucun port n'est publié sur 5999 : la connexion TCP est refusée. C'est une erreur **réseau**, à distinguer du 404 (erreur **applicative**) vu au TP1.

</details>

## Partie 3 – Publication de port

Arrêter le conteneur :

```bash
# 🐳 DOCKER — Terminal B
docker ps
docker stop <container_id>
```

> **Remarque —** il suffit de saisir les premiers caractères de l'identifiant (par exemple `docker stop 3f2a`), ou d'utiliser le nom de la colonne `NAMES`.

Relancer l'API dans un conteneur avec un port externe différent :

```bash
# 🐳 DOCKER — Terminal A
docker run -p 8080:5000 flask-api
```

Tester :

```bash
# 💻 MACHINE HÔTE — Terminal B
curl http://localhost:8080
curl http://localhost:5000
```

> **Résultat attendu —** la première commande affiche la page HTML ; la seconde échoue (connexion refusée) : plus rien n'est publié sur le port 5000 de l'hôte.

### Questions

1. Pourquoi utilise-t-on 8080 dans l'URL ?
2. Le service écoute-t-il toujours sur 5000 dans le conteneur ?

<details>
<summary><strong>Réponses</strong></summary>

1. Parce que :
   - 8080 = port publié sur la machine hôte ;
   - 5000 = port interne du conteneur.
2. Oui. Flask écoute toujours sur 5000 dans le conteneur : seul le port publié sur l'hôte a changé.

</details>

### Observer avec Wireshark

Sur la 💻 machine hôte, capturer l'interface de bouclage avec le filtre :

```text
tcp.port == 8080
```

Générer du trafic :

```bash
# 💻 MACHINE HÔTE — Terminal B
curl http://localhost:8080
```

**Questions**

1. Dans Wireshark, quel port de destination voyez-vous côté machine hôte ?
2. Le port interne de Flask a-t-il changé ? Le vérifier avec :

```bash
# 🐳 DOCKER — Terminal B
docker ps
docker port <container_id>
```

<details>
<summary><strong>Réponses</strong></summary>

1. Dans Wireshark (machine hôte), le port de destination est **8080**.
2. Non. `docker ps` affiche `0.0.0.0:8080->5000/tcp` et `docker port` affiche `5000/tcp -> 0.0.0.0:8080` : le port interne de Flask reste 5000. Il n'a jamais changé ; seul le port externe change.

```text
Navigateur / curl
    │
    ▼
Machine hôte
Port 8080
    │
    │ NAT Docker
    ▼
Conteneur
Port 5000
    │
    ▼
Flask
```

</details>

> **Remarque —** avec Docker Desktop (Windows, macOS), le conteneur s'exécute dans une machine virtuelle légère : Wireshark sur l'hôte voit le trafic vers `localhost:8080`, mais pas le trafic à l'intérieur de cette machine virtuelle.

---

### Identifier l'adresse IP interne du conteneur

Le conteneur lancé avec `-p 8080:5000` tourne toujours dans le Terminal A.

```bash
# 🐳 DOCKER — Terminal B
docker ps
docker inspect <container_id>
```

Dans le résultat (au format JSON), rechercher la rubrique `Networks` → `bridge` → `"IPAddress": "172.17.0.X"`.

Pour n'afficher que cette valeur :

```bash
# 🐳 DOCKER — Terminal B
docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' <container_id>
```

> **Remarque —** sous Windows PowerShell, la commande fonctionne telle quelle avec les apostrophes. Dans l'invite de commandes `cmd`, remplacer les apostrophes par des guillemets.

### Réseau Docker

Docker crée automatiquement :

- un réseau virtuel nommé `bridge` ;
- une interface virtuelle par conteneur ;
- un sous-réseau interne.

Vérifier :

```bash
# 🐳 DOCKER — Terminal B
docker network ls
```

> **Résultat attendu —** au moins les trois réseaux par défaut :
>
> ```text
> NETWORK ID     NAME      DRIVER    SCOPE
> xxxxxxxxxxxx   bridge    bridge    local
> xxxxxxxxxxxx   host      host      local
> xxxxxxxxxxxx   none      null      local
> ```

Inspecter le réseau `bridge` (réseau virtuel interne de Docker) :

```bash
# 🐳 DOCKER — Terminal B
docker network inspect bridge
```

Repérer :

- le sous-réseau (*Subnet*, par exemple `172.17.0.0/16`) ;
- la passerelle (*Gateway*, par exemple `172.17.0.1`) ;
- les conteneurs connectés et leur adresse IP privée (par exemple `172.17.0.2/16`).

---

## Partie 4 – `127.0.0.1` dans un conteneur

Arrêter le conteneur en cours :

```bash
# 🐳 DOCKER — Terminal B
docker ps
docker stop <container_id>
```

Modifier `src/app.py` sur la machine hôte :

```python
app.run(host="127.0.0.1", port=5000)
```

Reconstruire l'image, puis relancer un conteneur :

```bash
# 🐳 DOCKER — Terminal A
docker build -t flask-api .
docker run -p 5000:5000 flask-api
```

> **Remarque —** une modification du code n'est prise en compte qu'après **reconstruction** de l'image : le code est copié dans l'image au moment du `docker build`.

Tester :

```bash
# 💻 MACHINE HÔTE — Terminal B
curl http://localhost:5000
```

> **Résultat attendu —** la requête échoue, par exemple : `curl: (56) Recv failure: Connection reset by peer` ou `curl: (52) Empty reply from server`, selon la plateforme. Le conteneur, lui, fonctionne : il affiche `Running on http://127.0.0.1:5000`.

### Question

Pourquoi cela ne fonctionne-t-il plus ? Expliquer ce que représente `127.0.0.1` dans un conteneur.

<details>
<summary><strong>Réponse</strong></summary>

Dans un conteneur :

```text
127.0.0.1 = interface de bouclage DU CONTENEUR (son propre namespace réseau)
```

Donc :

- le service n'écoute que sur l'interface de bouclage interne du conteneur ;
- le trafic redirigé par Docker arrive sur l'interface `eth0` du conteneur (adresse `172.17.0.X`), sur laquelle aucun processus n'écoute.

</details>

### Règle fondamentale

Dans un conteneur, un service qui doit être joint depuis l'extérieur écoute sur :

```python
host="0.0.0.0"
```

Sinon le service est inaccessible.

**Corriger avant de continuer**

```bash
# 🐳 DOCKER — Terminal B
docker ps
docker stop <container_id>
```

Corriger `src/app.py` en remettant :

```python
app.run(host="0.0.0.0", port=5000)
```

## Partie 5 – Persistance des données (bind mount)

L'application journalise les consultations dans `logs/log.txt`, relativement au répertoire de travail `/app` : le fichier est donc créé dans `/app/logs/` à l'intérieur du conteneur.

Créer le dossier local qui recevra les journaux :

```bash
# 💻 MACHINE HÔTE — Linux / macOS
mkdir -p logs
```

```powershell
# 💻 MACHINE HÔTE — Windows PowerShell
New-Item -ItemType Directory -Force logs
```

Reconstruire l'image (le code a été corrigé) :

```bash
# 🐳 DOCKER — Terminal A
docker build -t flask-api .
```

Lancer le conteneur en montant le dossier `logs` de l'hôte dans `/app/logs` (une seule commande, selon le système) :

```bash
# 🐳 DOCKER — Terminal A — Linux / macOS
docker run -p 5000:5000 -v "$(pwd)/logs:/app/logs" flask-api
```

```powershell
# 🐳 DOCKER — Terminal A — Windows PowerShell
docker run -p 5000:5000 -v "${PWD}/logs:/app/logs" flask-api
```

```bat
:: 🐳 DOCKER — Terminal A — Windows invite de commandes (cmd)
docker run -p 5000:5000 -v "%cd%\logs:/app/logs" flask-api
```

Appeler plusieurs fois la page et une route API (4 ou 5 fois au total) :

```bash
# 💻 MACHINE HÔTE — Terminal B
curl http://localhost:5000/
curl http://localhost:5000/api/status
```

Arrêter **puis supprimer** le conteneur :

```bash
# 🐳 DOCKER — Terminal B
docker ps
docker stop <container_id>
docker rm <container_id>
docker ps -a
```

> **Résultat attendu —** après `docker rm`, le conteneur n'apparaît plus dans `docker ps -a`.

Vérifier le contenu du fichier sur l'hôte :

```bash
# 💻 MACHINE HÔTE — Linux / macOS (sous Windows PowerShell : Get-Content logs/log.txt)
cat logs/log.txt
```

Ou ouvrir directement le fichier `logs/log.txt` dans l'éditeur.

> **Résultat attendu —** des lignes du type `2026-..., ... - Page d'accueil consultée` et `... "GET / HTTP/1.1" 200 -`.

> **Remarque —** l'heure des journaux est celle du conteneur, en UTC par défaut : elle peut différer de l'heure locale. Sous Linux, le fichier appartient à `root`, car il a été créé par le processus du conteneur.

**Question**

Pourquoi le fichier journal est-il toujours présent après l'arrêt puis la suppression du conteneur ?

<details>
<summary><strong>Réponse</strong></summary>

Le dossier local `logs` est monté dans `/app/logs` à l'intérieur du conteneur. Il s'agit d'un **bind mount** : le conteneur écrit directement dans le dossier de l'hôte, et les données survivent à la suppression du conteneur.

Sans ce montage, le fichier aurait été écrit dans la couche modifiable du conteneur, supprimée avec lui.

</details>

## Partie 6 – Deux conteneurs

Lancer deux conteneurs **en arrière-plan** (option `-d`, *detached*), afin de garder la main dans le terminal :

```bash
# 🐳 DOCKER — Terminal A
docker run -d -p 8080:5000 flask-api
docker run -d -p 8081:5000 flask-api
docker ps
```

Puis :

```bash
# 💻 MACHINE HÔTE — Terminal A
curl http://localhost:8080
curl http://localhost:8081
```

> **Résultat attendu —** les deux commandes renvoient la page HTML ; `docker ps` affiche deux conteneurs, publiés respectivement sur `0.0.0.0:8080->5000/tcp` et `0.0.0.0:8081->5000/tcp`.

**Question**

Comment deux serveurs peuvent-ils utiliser le port 5000 en même temps ?

<details>
<summary><strong>Réponse</strong></summary>

Chaque conteneur possède :

- son propre namespace réseau (sa propre pile TCP/IP et sa propre adresse IP) ;
- donc son propre port 5000 interne.

Les ports publiés sur l'hôte sont différents :

- 8080 → conteneur 1 ;
- 8081 → conteneur 2.

</details>

**Arrêter et supprimer les deux conteneurs**

```bash
# 🐳 DOCKER — Terminal A
docker ps
docker stop <container_id_1> <container_id_2>
docker rm <container_id_1> <container_id_2>
```

## Partie 7 – Nettoyage

Les conteneurs arrêtés restent présents tant qu'ils ne sont pas supprimés. Les lister :

```bash
# 🐳 DOCKER
docker ps -a
```

Supprimer ceux créés pendant le TP avec `docker rm <container_id>`.

> **Remarque —** l'option `--rm` de `docker run` supprime automatiquement le conteneur à son arrêt (par exemple `docker run --rm -p 5000:5000 flask-api`).

> **Attention —** `docker container prune` supprime **tous** les conteneurs arrêtés du poste, y compris ceux d'autres projets : l'utiliser en connaissance de cause.

---

## Vérification finale et erreurs fréquentes

> **Résultat attendu —** l'image `flask-api` existe ; un conteneur lancé avec `-p 5000:5000 -v ...` sert la page HTML et les routes JSON ; `logs/log.txt` est présent sur l'hôte après la suppression du conteneur.

> **En cas d'erreur —**
> - `Cannot connect to the Docker daemon` / `error during connect` : Docker Desktop n'est pas démarré, ou le service Docker est arrêté (Linux : `sudo systemctl start docker`).
> - `permission denied while trying to connect to the Docker daemon socket` (Linux) : ajouter l'utilisateur au groupe `docker`, puis se reconnecter, ou utiliser `sudo`.
> - `port is already allocated` : un autre conteneur (ou le serveur Flask du TP2) occupe déjà le port. Le repérer avec `docker ps` et l'arrêter.
> - `failed to solve: ... not found` lors du `docker build` : la commande n'est pas lancée depuis le dossier `TP3/`, ou le point final (contexte) a été oublié.
> - Modifications du code sans effet : l'image n'a pas été reconstruite (`docker build -t flask-api .`).
> - `logs/log.txt` absent sur l'hôte : le chemin du `-v` est incorrect (exécuter la commande depuis `TP3/`) ou, sous Windows, le partage de fichiers de Docker Desktop n'autorise pas ce dossier.

---

## Synthèse à compléter

| Notion | Définition |
| --- | --- |
| Service réseau | |
| Image Docker | |
| Conteneur | |
| `-p` | |
| `127.0.0.1` | |
| `0.0.0.0` | |
| Bind mount | |

<details>
<summary><strong>Réponses</strong></summary>

| Notion | Définition |
| --- | --- |
| Service réseau | Processus écoutant sur un port et une interface |
| Image Docker | Modèle immuable servant à créer des conteneurs |
| Conteneur | Instance isolée d'une image en exécution |
| `-p` | Publication d'un port du conteneur sur l'hôte (redirection DNAT) |
| `127.0.0.1` | Interface de bouclage locale, propre à chaque namespace réseau |
| `0.0.0.0` | Toutes les interfaces réseau |
| Bind mount | Dossier de l'hôte monté dans le conteneur : les données persistent après sa suppression |

```text
Image ≠ Conteneur ≠ Machine virtuelle
```

</details>

## Conclusion

- Un service réseau = processus + port + interface réseau.
- HTTP repose sur TCP.
- Docker isole les processus et le réseau.
- Docker utilise du NAT (DNAT) pour publier un port.
- Un conteneur n'est pas une machine virtuelle.
- Les données à conserver doivent être externalisées (bind mount, volume).

> **Images à retenir —** un conteneur n'est pas visible directement depuis l'extérieur : Docker crée un réseau privé. La publication de port (`-p`) agit comme un routeur miniature. Le bind mount agit comme un disque externe branché au conteneur.

---

## Questions de compréhension (synthèse)

1. Quelle est la différence fondamentale entre une image et un conteneur ?
2. Dans `-p 8080:5000`, que désigne chaque nombre ?
3. Pourquoi un service qui écoute sur `127.0.0.1` dans un conteneur est-il injoignable depuis l'hôte ?
4. Pourquoi les données écrites dans un bind mount survivent-elles à la suppression du conteneur ?
5. Comment deux conteneurs peuvent-ils « tous les deux » écouter sur le port 5000 ?

## Bilan

Savoir :

- écrire un `Dockerfile` et construire l'image d'une application Python ;
- lancer, lister, arrêter et supprimer des conteneurs ;
- publier un service par mapping de ports et expliquer le NAT Docker ;
- diagnostiquer l'erreur classique `host="127.0.0.1"` dans un conteneur ;
- persister des données applicatives avec un bind mount.

> **Pour le dossier technique —** voir [DOCUMENT_0, § 10.4 – TP3](../DOCUMENT_0.md#tp3--conteneurisation-et-persistance-des-données).

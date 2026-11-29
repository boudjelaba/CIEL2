# TP1 – Développement d'un service HTTP avec Flask

| Fiche du TP | |
| --- | --- |
| **Durée** | ≈ 30 min |
| **Prérequis** | Bases de Python (fonctions, dictionnaires) ; notions d'algorithmique ; usage d'un terminal |
| **Notions abordées** | Service HTTP, route, route dynamique (`<name>`) ; processus, port TCP, interface d'écoute (`127.0.0.1`) ; méthode GET, codes 200 et 404 ; environnement virtuel Python (`venv`) |
| **Compétences** | **C08 — Coder** (développement d'un composant logiciel) ; **C10 — Exploiter** (identification d'un service en écoute) — activité D2, tâches D2-T3 et D2-T4 |
| **Environnements** | 💻 machine hôte · 🌐 navigateur |
| **Guide général** | [DOCUMENT_0.md](../DOCUMENT_0.md) (conventions, sécurité, dossier technique) |

## Objectifs

- Comprendre qu'un service réseau = processus + port + interface.
- Afficher une page HTML avec Flask et tester les routes API dans le navigateur et avec `curl`.
- Distinguer une réponse HTML d'une réponse JSON.
- Lire les principaux codes HTTP (200, 404) et distinguer erreur applicative et erreur réseau.
- Repérer un port TCP en écoute et le processus associé.

> **Avant de commencer —**
> - Python 3 et `curl` installés sur la machine hôte (`python --version`, `curl --version`).
> - Tout le TP se déroule sur la 💻 machine hôte, dans le dossier `TP1/`.
> - Deux terminaux seront nécessaires : le premier fait tourner le serveur, le second envoie les requêtes.

---

## 1. Préparation du projet

### 1.1. Règle de travail

> **Remarque —** après chaque modification du code :
>
> 1. arrêter le serveur (`Ctrl` + `C` dans le terminal du serveur) ;
> 2. le relancer : `python src/app.py`.

### 1.2. Arborescence

Créer l'arborescence suivante dans un dossier de travail `TP1/` (les fichiers fournis dans ce dossier servent de référence) :

```text
TP1/
├── requirements.txt
└── src/
    ├── app.py
    └── templates/
        └── index.html
```

### 1.3. Fichier `requirements.txt`

```text
Flask>=3.0,<4
```

### 1.4. Fichier `src/app.py`

```python
from flask import Flask, jsonify, render_template

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/status")
def status():
    return jsonify({"status": "OK"})

@app.route("/api/user/<name>")
def user(name):
    return jsonify({
        "name": name,
        "role": "student"
    })

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
```

- `127.0.0.1` : adresse de bouclage (*localhost*) — seul le poste lui-même peut joindre le service.
- `5000` : port TCP du service.

### 1.5. Fichier `src/templates/index.html`

```html
<!doctype html>
<html lang="fr">
<head>
    <meta charset="utf-8">
    <title>Première page Flask</title>
</head>
<body>
    <h1>Bienvenue</h1>
    <p>Cette page HTML est envoyée par l'application Flask.</p>
    <h2>Exemples de réponses JSON</h2>
    <ul>
        <li><a href="/api/status">État du service</a></li>
        <li><a href="/api/user/eleve">Profil d'un élève</a></li>
    </ul>
</body>
</html>
```

`render_template("index.html")` demande à Flask de charger le fichier situé dans `src/templates/` et de renvoyer son contenu comme page HTML. Les routes `/api/status` et `/api/user/<name>` sont des routes d'API : elles renvoient du JSON avec `jsonify()`.

> **Remarque —** HTML décrit le contenu d'une page affichée par le navigateur. JSON représente des données structurées que le navigateur peut afficher ou qu'un autre programme peut traiter.

### 1.6. Environnement virtuel et installation

Créer l'environnement virtuel dans le dossier du projet :

```bash
# 💻 MACHINE HÔTE — dans le dossier TP1/
python -m venv .venv
```

> **Remarque —** sous Linux et macOS, si la commande `python` n'existe pas, utiliser `python3`. Une fois l'environnement virtuel activé, `python` est toujours disponible.

Activer l'environnement virtuel (une seule des commandes suivantes, selon le système) :

```bash
# 💻 MACHINE HÔTE — Linux / macOS
source .venv/bin/activate
```

```powershell
# 💻 MACHINE HÔTE — Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```bat
:: 💻 MACHINE HÔTE — Windows invite de commandes (cmd)
.venv\Scripts\activate.bat
```

> **En cas d'erreur —** si PowerShell refuse d'exécuter le script d'activation (stratégie d'exécution du poste), utiliser l'invite de commandes (`cmd`) ou appeler directement l'interpréteur de l'environnement : `.venv\Scripts\python.exe` à la place de `python`.

Installer les dépendances :

```bash
# 💻 MACHINE HÔTE — environnement virtuel activé
pip install -r requirements.txt
```

> **Résultat attendu —** l'invite du terminal commence par `(.venv)` et l'installation se termine sans erreur (`Successfully installed ... Flask-3.x ...`).

---

## 2. Lancement du service

Dans le **premier terminal** (environnement virtuel activé) :

```bash
# 💻 MACHINE HÔTE — Terminal A (serveur)
python src/app.py
```

> **Résultat attendu —**
>
> ```text
>  * Serving Flask app 'app'
>  * Debug mode: off
> WARNING: This is a development server. Do not use it in a production deployment. ...
>  * Running on http://127.0.0.1:5000
> Press CTRL+C to quit
> ```
>
> L'avertissement `WARNING` est normal : le serveur intégré à Flask est réservé au développement.

Ne pas fermer ce terminal : il affiche une ligne pour chaque requête reçue.

### 2.1. Tester avec le navigateur

```text
# 🌐 NAVIGATEUR
http://127.0.0.1:5000
```

Le navigateur affiche la page HTML. Cliquer sur les deux liens pour afficher les réponses JSON des routes API.

### 2.2. Tester les réponses HTML et JSON avec `curl`

Ouvrir un **second terminal**, dans le dossier du projet (l'environnement virtuel n'est pas nécessaire pour `curl`) :

```bash
# 💻 MACHINE HÔTE — Terminal B (client)
curl http://127.0.0.1:5000
curl http://127.0.0.1:5000/api/status
```

> **Résultat attendu —** la première commande affiche le code HTML de la page ; la seconde affiche `{"status":"OK"}`.

> **Remarque —** sous Windows PowerShell, écrire `curl.exe` à la place de `curl` (par exemple `curl.exe http://127.0.0.1:5000`) : dans certaines versions de PowerShell, `curl` est un alias d'une autre commande, qui n'accepte pas les mêmes options.

**Question 1**

Quelle méthode HTTP est utilisée par défaut ?

<details>
<summary><strong>Réponse</strong></summary>

**GET**

- Un navigateur envoie une requête GET lorsqu'on saisit une URL.
- `curl` utilise GET par défaut.

</details>

### 2.3. Analyse du fonctionnement réseau

L'application est maintenant :

- un **processus** (l'interpréteur Python),
- à l'écoute sur le **port TCP 5000**,
- sur l'adresse **127.0.0.1**.

Afficher le port en écoute et le processus associé (une seule commande, selon le système) :

```bash
# 💻 MACHINE HÔTE — Linux
ss -ltnp | grep 5000
```

```bash
# 💻 MACHINE HÔTE — macOS
lsof -nP -iTCP:5000 -sTCP:LISTEN
```

```powershell
# 💻 MACHINE HÔTE — Windows PowerShell
netstat -ano | findstr :5000
# Relever le PID (dernière colonne), puis :
Get-Process -Id <PID>
```

> **Remarque —** `netstat -an | grep 5000` (Linux, macOS) affiche aussi le port en écoute, mais sans le processus : l'option `-p` de `ss`, `lsof` ou l'option `-o` de `netstat` sous Windows sont nécessaires pour l'identifier.

**Questions**

1. Quel est le numéro de port ?
2. Quelle est l'adresse IP d'écoute ?
3. Quel processus écoute sur ce port ?

<details>
<summary><strong>Réponses</strong></summary>

| Élément | Réponse |
| --- | --- |
| Port | 5000 |
| Adresse IP | 127.0.0.1 |
| Processus | `python` (ou `python3`, `python.exe`) |

Un service réseau =

```text
Processus + Port + Interface réseau
```

Si un des trois manque, le service n'est pas accessible.

</details>

### 2.4. Codes HTTP

```bash
# 💻 MACHINE HÔTE — Terminal B
curl -i http://127.0.0.1:5000
```

L'option `-i` affiche les en-têtes de la réponse. Repérer la première ligne :

```text
HTTP/1.1 200 OK
```

**Question**

Que signifie 200 ?

<details>
<summary><strong>Réponse</strong></summary>

Succès : la requête a été traitée correctement.

</details>

Tester une route inexistante :

```bash
# 💻 MACHINE HÔTE — Terminal B
curl -i http://127.0.0.1:5000/test
```

**Question**

Pourquoi obtient-on 404 ?

<details>
<summary><strong>Réponse</strong></summary>

La route demandée n'existe pas dans l'application.

404 est une erreur **applicative** : le serveur a bien été contacté et a répondu. Ce n'est **pas** une erreur réseau.

</details>

### 2.5. Erreur applicative ou erreur réseau ?

Dans le **Terminal A**, arrêter le serveur (`Ctrl` + `C`), puis relancer la requête dans le **Terminal B** :

```bash
# 💻 MACHINE HÔTE — Terminal B (serveur arrêté)
curl -i http://127.0.0.1:5000
```

> **Résultat attendu —** `curl: (7) Failed to connect to 127.0.0.1 port 5000 ... Couldn't connect to server` (le texte exact varie selon la version de `curl`). Aucune ligne `HTTP/1.1` n'apparaît : aucun serveur n'a répondu.

Relancer ensuite le serveur dans le Terminal A (`python src/app.py`).

**Question**

Comparer ce message avec la réponse 404 précédente. Lequel indique un problème réseau ?

<details>
<summary><strong>Réponse</strong></summary>

La connexion refusée : aucun processus n'écoute sur le port 5000, la connexion TCP ne peut pas s'établir. Avec un 404, la connexion TCP a réussi, la requête HTTP a été reçue et l'application a répondu qu'elle ne connaît pas la route.

</details>

### 2.6. Route dynamique

Relancer le serveur :

```bash
# 💻 MACHINE HÔTE — Terminal A (serveur)
python src/app.py
```

Puis :

```bash
# 💻 MACHINE HÔTE — Terminal B
curl http://127.0.0.1:5000/api/user/Carnus
```

> **Résultat attendu —** `{"name":"Carnus","role":"student"}`

**Questions**

1. Donner l'URL complète.
2. Que représente `<name>` dans la route ?

<details>
<summary><strong>Réponses</strong></summary>

URL complète :

```text
http://127.0.0.1:5000/api/user/Carnus
```

`<name>` est un **paramètre dynamique** : la partie de l'URL située à cet emplacement est transmise à la fonction `user(name)`.

URL → traitement serveur → réponse

</details>

---

## 3. Vérification finale et erreurs fréquentes

> **Résultat attendu —** la page HTML s'affiche dans le navigateur ; `/api/status` et `/api/user/<name>` renvoient du JSON ; `/test` renvoie 404 ; le port 5000 est en écoute sur `127.0.0.1` par un processus Python.

> **En cas d'erreur —**
> - `ModuleNotFoundError: No module named 'flask'` : l'environnement virtuel n'est pas activé, ou `pip install -r requirements.txt` n'a pas été exécuté.
> - `Address already in use` / « port 5000 déjà utilisé » : un autre programme utilise le port. Sous macOS, désactiver le récepteur AirPlay (voir [DOCUMENT_0, § 7](../DOCUMENT_0.md#7-organisation-et-déroulement-des-tp)) ou utiliser `port=5001` dans `app.run()` et dans les URL.
> - `TemplateNotFound: index.html` : le fichier n'est pas dans `src/templates/`.
> - `curl` affiche une page inattendue ou une erreur 403 sous macOS : la requête a été reçue par le récepteur AirPlay et non par Flask (même cause que ci-dessus).

---

## Conclusion

Un service réseau repose sur :

```text
Processus + Port + Interface réseau
```

---

## Questions de compréhension (synthèse)

1. Citez les trois éléments indispensables à un service réseau accessible.
2. Pourquoi un code 404 n'est-il pas une « panne réseau » ?
3. Quelle est la différence entre l'adresse `127.0.0.1` et le port `5000` dans l'URL testée ?
4. Que renverrait `curl -X POST http://127.0.0.1:5000/api/status` ? (Indice : la route n'autorise que GET — voir TP2.)

## Bilan

Savoir :

- écrire et lancer un service HTTP minimal en Flask ;
- vérifier qu'un processus écoute sur un port et une interface donnés ;
- afficher une page HTML rendue par Flask et distinguer sa réponse des réponses JSON de l'API ;
- tester une API avec `curl` et interpréter les codes HTTP 200 et 404 ;
- distinguer une erreur applicative (404) d'un problème de connectivité (connexion refusée).

> **Pour le dossier technique —** voir [DOCUMENT_0, § 10.4 – TP1](../DOCUMENT_0.md#tp1--création-et-fonctionnement-du-service-http).

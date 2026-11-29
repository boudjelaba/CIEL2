# TP2 – Analyse réseau d'un service HTTP

| Fiche du TP | |
| --- | --- |
| **Durée** | ≈ 1 h |
| **Prérequis** | **TP1 terminé** (service Flask fonctionnel) ; Wireshark installé, avec les droits de capture sur l'interface de bouclage ; notions de base d'adressage IP et de ports |
| **Notions abordées** | Capture et filtrage de trafic (`tcp.port == 5000`) ; 3-way handshake TCP, port éphémère côté client ; méthodes HTTP, code 405 (*Method Not Allowed*) ; réponses HTML et JSON observées dans les outils de développement ; couches OSI 3 (IP), 4 (TCP), 7 (HTTP) |
| **Compétences** | **C10 — Exploiter un réseau informatique** (analyse de trafic, outils réseau) — tâche D3-T1 (diagnostic) |
| **Environnements** | 💻 machine hôte (terminal et Wireshark) · 🌐 navigateur |
| **Guide général** | [DOCUMENT_0.md](../DOCUMENT_0.md) (conventions, sécurité, dossier technique) |

## Objectifs

- Observer le fonctionnement réseau réel d'un service HTTP (Wireshark et outils de développement du navigateur).
- Identifier le 3-way handshake TCP (SYN, SYN/ACK, ACK).
- Relier HTTP, TCP et IP au modèle OSI.
- Comprendre les ports éphémères et le code 405.

> **Avant de commencer —**
> - Reprendre le projet du TP1 (dossier `TP2/`, environnement virtuel activé).
> - Wireshark doit pouvoir capturer l'interface de bouclage :
>   - Linux : interface `lo` (droits de capture : groupe `wireshark` ou lancement avec les droits administrateur) ;
>   - macOS : interface *Loopback: lo0* ;
>   - Windows : interface *Adapter for loopback traffic capture* (Npcap). Npcap doit être installé avec la prise en charge du trafic de bouclage ; cette installation peut demander les droits administrateur. Si le poste ne l'autorise pas, utiliser une capture fournie par l'enseignant ou la capture interne au conteneur décrite au TP5.
> - Capturer **uniquement** l'interface de bouclage : ne pas capturer le trafic d'un réseau partagé (voir [DOCUMENT_0, § 8](../DOCUMENT_0.md#8-cadre-réglementaire-et-responsabilités)).

---

## 1. Préparer le service

On observe maintenant ce qui se passe réellement sur le réseau.

Dans `src/app.py`, modifier la dernière ligne :

```python
app.run(host="0.0.0.0", port=5000)
```

> **Remarque —** le passage de `127.0.0.1` (TP1) à `0.0.0.0` fait écouter le service sur **toutes** les interfaces, et non plus seulement sur la boucle locale. Ce réglage prépare le TP3 (conteneur).

> **Attention —** avec `0.0.0.0`, le service devient joignable depuis les autres machines du même réseau. Travailler sur un réseau de confiance ; si le pare-feu du système demande d'autoriser Python, n'autoriser que les réseaux privés. Arrêter le serveur en fin de séance.

Relancer l'application :

```bash
# 💻 MACHINE HÔTE — Terminal A (serveur)
python src/app.py
```

> **Résultat attendu —** le serveur affiche désormais deux adresses :
>
> ```text
>  * Running on all addresses (0.0.0.0)
>  * Running on http://127.0.0.1:5000
>  * Running on http://<adresse IP du poste>:5000
> ```

Ne pas fermer ce terminal.

## 2. Capture avec Wireshark

Sur la 💻 machine hôte, démarrer Wireshark et lancer une capture sur l'interface de bouclage (voir *Avant de commencer*).

Appliquer le filtre d'affichage suivant :

```text
tcp.port == 5000
```

Générer une requête dans un **second terminal** :

```bash
# 💻 MACHINE HÔTE — Terminal B (client)
curl http://127.0.0.1:5000/api/status
```

## 3. Observer le 3-way handshake TCP

Dans Wireshark, identifier dans l'ordre :

1. SYN
2. SYN/ACK
3. ACK

Puis :

4. la requête HTTP ;
5. la réponse HTTP.

### Questions

1. IP source ?
2. IP destination ?
3. Port source ?
4. Port destination ?

<details>
<summary><strong>Réponses</strong></summary>

Pour le premier paquet (SYN), envoyé par le client :

| Élément | Valeur attendue |
| --- | --- |
| IP source | 127.0.0.1 |
| IP destination | 127.0.0.1 |
| Port source | Port éphémère (ex. : 53214) |
| Port destination | 5000 |

</details>

5. Relancer plusieurs fois la commande `curl`. Pourquoi le port source change-t-il à chaque fois ?

<details>
<summary><strong>Réponse</strong></summary>

Chaque exécution de `curl` ouvre une nouvelle connexion TCP, et le système attribue un **port éphémère** au client pour chaque connexion.

- Un serveur écoute sur un port fixe (5000).
- Un client utilise un port temporaire, choisi par le système.

</details>

## 4. Observer HTTP dans TCP

Utiliser l'option `-v` (*verbose*) :

```bash
# 💻 MACHINE HÔTE — Terminal B
curl -v http://127.0.0.1:5000/api/status
```

Les lignes commençant par `>` sont envoyées par le client ; celles commençant par `<` sont reçues du serveur.

Identifier :

- la **méthode HTTP** ;
- le **chemin** ;
- le **protocole**.

<details>
<summary><strong>Réponse</strong></summary>

On observe :

```text
> GET /api/status HTTP/1.1
```

- **Méthode HTTP** : `GET`
- **Chemin demandé** : `/api/status`
- **Protocole utilisé** : `HTTP/1.1`

</details>

### 4.1. Observer les requêtes du navigateur

1. Ouvrir la page dans le navigateur :

   ```text
   # 🌐 NAVIGATEUR
   http://127.0.0.1:5000
   ```

2. Ouvrir les outils de développement (`F12` ou `Ctrl` + `Maj` + `I` sous Windows et Linux ; `Cmd` + `Option` + `I` sous macOS).
3. Choisir l'onglet **Réseau** (*Network*), effacer la liste, puis recharger la page.
4. Cliquer sur les liens vers `/api/status` et `/api/user/eleve`.
5. Sélectionner chaque requête et relever son URL, son code HTTP et son type de contenu (*Content-Type*).

Comparer les résultats :

| Ressource | Type de contenu attendu | Rôle |
| --- | --- | --- |
| `/` | `text/html; charset=utf-8` | Page interprétée et affichée par le navigateur |
| `/api/status` | `application/json` | Données structurées de l'API |
| `/api/user/eleve` | `application/json` | Données structurées de l'API (route dynamique) |

Les outils du navigateur présentent les requêtes HTTP d'une navigation normale (URL, en-têtes, réponses). Wireshark montre, en plus, les paquets TCP qui transportent ces échanges sur l'interface réseau.

## 5. Forcer une autre méthode

```bash
# 💻 MACHINE HÔTE — Terminal B
curl -v -X POST http://127.0.0.1:5000/api/status
```

### Question

Quel code HTTP est retourné ? Pourquoi ?

<details>
<summary><strong>Réponse</strong></summary>

**405 Method Not Allowed**

La route Flask n'accepte que GET (Flask ajoute automatiquement HEAD et OPTIONS). La réponse contient d'ailleurs l'en-tête `Allow: GET, HEAD, OPTIONS` (l'ordre peut varier), qui indique les méthodes acceptées.

| Code | Type d'erreur |
| --- | --- |
| 404 | Route inexistante |
| 405 | Méthode non autorisée pour une route existante |

</details>

## 6. Modèle OSI

HTTP fonctionne au-dessus de quel protocole ?

À quelles couches appartiennent les protocoles suivants ?

| Protocole | Couche OSI |
| --- | --- |
| HTTP | ? |
| TCP | ? |
| IP | ? |

<details>
<summary><strong>Réponse</strong></summary>

Dans cet échange (HTTP/1.1), HTTP fonctionne au-dessus de **TCP**.

| Protocole | Couche |
| --- | --- |
| HTTP | 7 (Application) |
| TCP | 4 (Transport) |
| IP | 3 (Réseau) |

</details>

Pourquoi HTTP/1.1 ne peut-il pas fonctionner directement sur IP ?

<details>
<summary><strong>Réponse</strong></summary>

IP achemine des paquets d'une machine à une autre, sans garantie : un paquet peut être perdu, dupliqué ou arriver dans le désordre, et IP ne connaît pas les ports.

HTTP/1.1 a besoin :

- d'une **connexion** entre deux processus identifiés par leurs ports ;
- d'un **transport fiable** : données complètes, sans erreur et dans l'ordre (accusés de réception, retransmissions).

C'est le rôle de TCP (couche 4).

> **Remarque —** la version la plus récente, HTTP/3, utilise QUIC, un protocole de transport fiable construit sur UDP. Le besoin reste le même : HTTP s'appuie toujours sur une couche transport.

</details>

---

## 7. Vérification finale et erreurs fréquentes

> **Résultat attendu —** la capture montre, pour une requête `curl`, le handshake (SYN, SYN/ACK, ACK), la requête `GET /api/status`, la réponse `200 OK` et la fermeture de la connexion ; un `POST` sur `/api/status` renvoie 405.

> **En cas d'erreur —**
> - Aucun paquet dans Wireshark : vérifier l'interface choisie (bouclage, et non Wi-Fi ou Ethernet) et le filtre (`tcp.port == 5000`).
> - Sous Windows, aucune interface de bouclage proposée : Npcap n'est pas installé avec la prise en charge du *loopback*.
> - Les paquets apparaissent mais pas le protocole HTTP : vérifier que le port utilisé est bien 5000, ou utiliser *Analyser → Décoder comme…* pour forcer le décodage HTTP.
> - Les requêtes du navigateur vers `localhost` peuvent utiliser l'adresse IPv6 `::1` : utiliser `127.0.0.1` dans l'URL pour observer de l'IPv4.

---

## Conclusion

Chaîne complète, de l'application jusqu'à l'interface :

```text
Application (client curl / navigateur, serveur Flask)
↓
HTTP  (couche 7)
↓
TCP   (couche 4)
↓
IP    (couche 3)
↓
Interface réseau (ici l'interface de bouclage, sans carte physique)
```

## Questions de compréhension (synthèse)

1. Dans quel ordre apparaissent les paquets d'ouverture d'une connexion TCP ?
2. Pourquoi le port source change-t-il à chaque requête alors que le port destination reste 5000 ?
3. Pourquoi HTTP/1.1 ne peut-il pas fonctionner directement sur IP, sans TCP ?
4. Quelle différence de signification y a-t-il entre les codes 404 et 405 ?

## Bilan

Savoir :

- capturer et filtrer le trafic d'un service avec Wireshark ;
- identifier le 3-way handshake TCP et le situer dans l'échange HTTP ;
- comparer dans les outils du navigateur les réponses HTML et JSON ;
- placer HTTP, TCP et IP dans le modèle OSI ;
- expliquer le rôle d'un port éphémère et le sens du code 405.

> **Pour le dossier technique —** voir [DOCUMENT_0, § 10.4 – TP2](../DOCUMENT_0.md#tp2--analyse-des-communications-tcphttp).

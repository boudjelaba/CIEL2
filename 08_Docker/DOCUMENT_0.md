# Document 0 – Guide général de la séquence « Du service HTTP aux réseaux Docker » (TP1 à TP5)

## Sommaire

1. [Présentation de la séquence](#1-présentation-de-la-séquence)
2. [Objectifs pédagogiques et compétences](#2-objectifs-pédagogiques-et-compétences)
3. [Notions techniques abordées](#3-notions-techniques-abordées)
4. [Prérequis](#4-prérequis)
5. [Environnement matériel et logiciel](#5-environnement-matériel-et-logiciel)
6. [Conventions utilisées dans les documents](#6-conventions-utilisées-dans-les-documents)
7. [Organisation et déroulement des TP](#7-organisation-et-déroulement-des-tp)
8. [Cadre réglementaire et responsabilités](#8-cadre-réglementaire-et-responsabilités)
9. [Règles de sécurité de l'environnement pédagogique](#9-règles-de-sécurité-de-lenvironnement-pédagogique)
10. [Dossier technique (compte rendu)](#10-dossier-technique-compte-rendu)
11. [Modalités d'évaluation](#11-modalités-dévaluation)
12. [Documents de la séquence](#12-documents-de-la-séquence)

---

## 1. Présentation de la séquence

### 1.1. Contexte

La séquence fait évoluer **une même application Flask** en cinq étapes : d'abord exécutée et observée localement, elle est ensuite conteneurisée, reliée à une base de données PostgreSQL avec Docker Compose, puis placée dans une architecture réseau segmentée.

À chaque étape, l'application conserve sa page HTML et ses routes JSON (`/api/status`, `/api/user/<name>`), ce qui permet de vérifier en permanence que les évolutions n'ont rien cassé.

La séquence est **exclusivement constituée des TP1 à TP5**. Toutes les manipulations sont des activités de déploiement, d'observation et de vérification, réalisées sur l'infrastructure locale.

### 1.2. Organisation générale

| TP | Thématique | Compétence principale | Durée indicative | Technologies |
| --- | --- | --- | --- | --- |
| [TP1](TP1/TP_F1.md) | Service HTTP avec Flask | Déployer un service réseau | ≈ 30 min | Python, Flask, `curl`, navigateur |
| [TP2](TP2/TP_F2.md) | TCP / HTTP / modèle OSI | Analyser les échanges réseau | ≈ 1 h | Wireshark, outils de développement du navigateur |
| [TP3](TP3/TP_F3.md) | Docker | Conteneuriser une application | ≈ 1 h | Docker, `Dockerfile`, bind mount |
| [TP4](TP4/TP_F4.md) | Docker Compose | Orchestrer plusieurs services | ≈ 1 h | Docker Compose, PostgreSQL, Jinja2, SQLAlchemy |
| [TP5](TP5/TP_F5.md) | Réseaux Docker | Comprendre et vérifier la segmentation réseau | ≈ 1 h 45 | Réseaux Docker, DNS interne, `tcpdump`, Wireshark |

Un cours de référence accompagne les TP3 à TP5 : [COURS_DOCKER.md](COURS_DOCKER.md).

### 1.3. Fil conducteur

```text
TP1  Flask local (127.0.0.1)           → un service = processus + port + interface
TP2  Flask local (0.0.0.0) + Wireshark → TCP, HTTP, modèle OSI
TP3  Flask dans un conteneur           → image, conteneur, ports, bind mount
TP4  Flask + PostgreSQL (Compose)      → orchestration, volume nommé, DNS des services
TP5  Flask + PostgreSQL segmentés      → réseaux frontend/backend, isolation, analyse de trafic
```

---

## 2. Objectifs et compétences

- développer et lancer un service HTTP minimal, puis identifier le processus, le port et l'interface sur lesquels il écoute ;
- distinguer une réponse HTML d'une réponse JSON, et une erreur applicative (404, 405) d'une erreur réseau (connexion refusée) ;
- observer et interpréter une communication TCP/HTTP (3-way handshake, ports éphémères, couches OSI) ;
- conteneuriser une application avec un `Dockerfile`, publier un port et persister des données ;
- déployer une application multi-services avec Docker Compose (variables d'environnement, `healthcheck`, volume nommé) ;
- mettre en place et vérifier une segmentation réseau entre conteneurs ;
- analyser le trafic entre conteneurs et en tirer des conclusions sur la sécurité des échanges ;
- rendre compte de son travail dans un dossier technique argumenté.

| Compétence | TP concernés |
| --- | --- |
| C08 — Coder | TP1, TP3, TP4 |
| C09 — Installer | TP3, TP4, TP5 |
| C10 — Exploiter | TP1 à TP5 |

---

## 3. Notions techniques abordées

| Notion | TP1 | TP2 | TP3 | TP4 | TP5 |
| --- | :-: | :-: | :-: | :-: | :-: |
| Flask : routes, HTML et JSON | ✔ | ✔ | ✔ | ✔ | ✔ |
| Processus, port TCP, interface d'écoute (`127.0.0.1` / `0.0.0.0`) | ✔ | ✔ | ✔ | | |
| Codes HTTP 200, 404, 405 | ✔ | ✔ | | | |
| Capture et analyse de trafic (Wireshark, `tcpdump`) | | ✔ | ✔ | | ✔ |
| TCP : 3-way handshake, port éphémère, modèle OSI | | ✔ | | | ✔ |
| Image, conteneur, `Dockerfile` | | | ✔ | ✔ | ✔ |
| Publication de ports, NAT, réseau `bridge` | | | ✔ | | ✔ |
| Bind mount et volume nommé | | | ✔ | ✔ | ✔ |
| Docker Compose, variables d'environnement, `healthcheck` | | | | ✔ | ✔ |
| Templates Jinja2, Flask-SQLAlchemy, application factory | | | | ✔ | ✔ |
| SQL et PostgreSQL | | | | ✔ | ✔ |
| Réseaux Docker, DNS interne, segmentation, isolation | | | | | ✔ |

---

## 4. Prérequis

### 4.1. Connaissances

- Bases de Python (fonctions, dictionnaires).
- Usage d'un terminal (se déplacer dans les dossiers, lancer une commande).
- Notions d'adressage IP et de ports.
- Notions de base de données relationnelle et de SQL (`SELECT`), à partir du TP4.

Chaque TP suppose le précédent terminé.

### 4.2. Matériel

- Un poste sur lequel on peut installer et lancer Docker.
- Interface de bouclage (Wireshark) ; sous Windows, Npcap installé avec la prise en charge du trafic de bouclage (*loopback*).

---

## 5. Environnement matériel et logiciel

### 5.1. Logiciels et outils

| Logiciel / Outil | Utilisation | TP |
| --- | --- | --- |
| Python 3 (3.12 ou plus récent) | Développement et exécution de l'application Flask | TP1 à TP5 |
| Visual Studio Code | Édition du code et des fichiers de configuration | TP1 à TP5 |
| Navigateur web | Affichage des pages HTML et outils de développement réseau | TP1 à TP5 |
| `curl` | Requêtes HTTP de test | TP1 à TP5 |
| Wireshark | Analyse des communications réseau | TP2, TP3, TP5 |
| Docker Engine / Docker Desktop | Construction des images et exécution des conteneurs | TP3 à TP5 |
| Docker Compose (plugin `docker compose`) | Orchestration des services | TP4, TP5 |
| PostgreSQL (image `postgres:15`) | Système de gestion de base de données | TP4, TP5 |
| `psql` | Client PostgreSQL en ligne de commande | TP4, TP5 |
| `tcpdump` | Capture du trafic à l'intérieur d'un conteneur | TP5 |

### 5.2. Versions de référence

| Élément | Version de référence | Où elle est fixée |
| --- | --- | --- |
| Image Python | `python:3.12-slim` | `Dockerfile` (TP3 à TP5) |
| Flask | `>=3.0,<4` (TP1 à TP3) ; `3.1.3` (TP4, TP5) | `requirements.txt` |
| Flask-SQLAlchemy / SQLAlchemy / psycopg2-binary | `3.1.1` / `2.0.58` / `2.9.13` | `requirements.txt` (TP4, TP5) |
| Image PostgreSQL | `postgres:15` | `docker-compose.yml` (TP4, TP5) |
| Docker Compose | v2 ou plus récent (commande `docker compose`, sans tiret) | installation Docker |

### 5.3. Environnement d'exécution Docker

L'environnement de référence (et recommandé) est une installation de Docker directement sur le poste de travail :

- **Sous Windows :** Docker Desktop, généralement configuré avec le moteur WSL 2.
- **Sous macOS :** Docker Desktop.
- **Sous Linux :** Docker Engine et le plugin Docker Compose.

**L'utilisation de Docker dans une machine virtuelle reste possible**, à condition de disposer d'un environnement compatible, correctement configuré et pleinement fonctionnel. L'exécution de Docker dans une machine virtuelle peut nécessiter une configuration spécifique de l'hyperviseur, notamment lorsque la virtualisation imbriquée (*nested virtualization*) est nécessaire.

Il appartient à l'étudiant de vérifier la compatibilité de son environnement et son bon fonctionnement **avant** de commencer les travaux pratiques :

```bash
# 🐳 DOCKER
docker version
docker compose version
docker run --rm hello-world
```

---

## 6. Conventions utilisées dans les documents

### 6.1. Environnement d'exécution des commandes

Chaque bloc de commandes indique, en première ligne, **où** il doit être exécuté :

| Symbole | Environnement | Description |
| --- | --- | --- |
| 💻 | MACHINE HÔTE | Ordinateur, terminal habituel (Python, `curl`, fichiers du projet) |
| 🐳 | DOCKER | Commandes `docker` / `docker compose` exécutées **depuis la machine hôte** |
| 📦 | CONTENEUR FLASK | Terminal ouvert **à l'intérieur** du conteneur applicatif (invite `root@xxxxx:/app#`) |
| 🐘 | CONTENEUR POSTGRESQL | Console PostgreSQL ouverte avec `psql` (invite `students_db=#`) |
| 🌐 | NAVIGATEUR | Adresse à ouvrir dans le navigateur |

Exemples :

```bash
# 🐳 DOCKER
docker compose up -d --build
```

```bash
# 📦 CONTENEUR FLASK
# Invite attendue : root@xxxxx:/app#
ip a
```

```sql
-- 🐘 CONTENEUR POSTGRESQL
\dt
```

```text
# 🌐 NAVIGATEUR
http://localhost:5000
```

Les variantes propres à un système sont signalées dans la ligne de repère, par exemple `# 💻 MACHINE HÔTE — Windows PowerShell`. Sauf indication contraire, les commandes s'exécutent **depuis le dossier du TP** (celui qui contient `requirements.txt`, le `Dockerfile` ou le `docker-compose.yml`).

### 6.2. Terminaux

Lorsqu'un TP utilise plusieurs terminaux en même temps, ils sont nommés :

- **Terminal A** : terminal principal ; au TP5, il est ouvert à l'intérieur du conteneur Flask (📦).
- **Terminal B**, **Terminal C** : nouveaux terminaux ouverts sur la machine hôte (💻 / 🐳), par exemple pour lancer une capture et générer du trafic en parallèle.

### 6.3. Encadrés et réponses

- **Avant de commencer —** prérequis, services à démarrer, dossier de travail.
- **Résultat attendu —** ce qu'on doit observer pour valider l'étape.
- **Remarque —** information complémentaire.
- **Attention —** risque d'erreur, de perte de données ou de sécurité.
- **En cas d'erreur —** erreurs fréquentes et pistes de résolution.

Les réponses aux questions sont placées dans des blocs repliables « Réponse ». Il est demandé de chercher avant de les consulter.

---

## 7. Organisation et déroulement des TP

- Lire les consignes en entier avant de commencer.
- Vérifier les résultats obtenus avant de passer à l'étape suivante.
- Reprendre le projet du TP précédent et conserver ses routes : les pages HTML et les réponses JSON doivent rester accessibles.
- Analyser les résultats et signaler toute différence avec les résultats attendus.
- Conserver les captures d'écran utiles à la compréhension des manipulations (voir [§ 10](#10-dossier-technique-compte-rendu)).
- Ne pas se limiter à copier-coller les commandes : comprendre leur rôle et leur fonctionnement.
- Répondre aux questions en apportant des explications techniques précises.
- **Arrêter les services du TP précédent avant de démarrer le suivant** : tous les TP utilisent le port 5000 de la machine hôte.

```bash
# 🐳 DOCKER — vérifier qu'aucun conteneur d'un TP précédent n'occupe le port 5000
docker ps
```

> **En cas d'erreur —** « *port is already allocated* » ou « *address already in use* » : un autre service utilise déjà le port. Arrêter l'ancien conteneur (`docker stop <id>`, ou `docker compose down` dans le dossier du TP concerné). Sous macOS, le récepteur AirPlay occupe souvent le port 5000 : le désactiver (*Réglages Système → Général → AirDrop et Handoff → Récepteur AirPlay*) ou publier l'application sur un autre port de l'hôte (par exemple `5001:5000`).

---

## 8. Dossier technique (compte rendu)

### 8.1. Principes

Tout au long de la séquence, vous devez constituer un **dossier technique individuel**, enrichi progressivement à l'issue de chaque TP.

Ce dossier doit témoigner de la compréhension de l'infrastructure étudiée, de son fonctionnement et des choix techniques réalisés. Il doit permettre de comprendre les manipulations réalisées, de suivre la démarche adoptée et de vérifier les compétences acquises.

Pour chaque TP, sélectionner les éléments pertinents parmi les catégories suivantes :

1. Objectifs et contexte technique.
2. Manipulations et configurations significatives.
3. Commandes exécutées et résultats obtenus.
4. Captures d'écran, extraits de configuration et schémas.
5. Explication des mécanismes techniques essentiels, analyse et interprétation des résultats.
6. Réponses aux questions de synthèse.
7. Liens avec les TP précédents, lorsque cela est pertinent.

Toutes ces catégories ne nécessitent pas obligatoirement une rubrique distincte. Les éléments doivent être organisés de manière cohérente et permettre de suivre la démarche.

Il n'est pas demandé de recopier l'ensemble des manipulations réalisées pendant les TP : sélectionner les éléments qui démontrent la compréhension.

### 8.2. Consignes de rédaction

- Les explications sont personnelles et rédigées avec ses propres mots.
- Les commandes importantes sont accompagnées d'une explication de leur rôle et de l'environnement dans lequel elles ont été exécutées (machine hôte, conteneur Flask, console PostgreSQL).
- Les captures d'écran sont lisibles, sélectionnées et commentées.
- Les schémas comportent un titre et des légendes.
- Les résultats sont interprétés et non simplement reproduits.

> **Remarque —** une capture d'écran ne constitue pas une explication. Commenter ce qui est observé et expliquer pourquoi ce résultat est obtenu.

### 8.3. Informations sur l'environnement de travail

Préciser au début du dossier :

- le système d'exploitation utilisé et sa version ;
- la version de Docker (`docker version`) et de Docker Compose (`docker compose version`) ;
- l'environnement utilisé : Docker Desktop ou Docker Engine ;
- le type de machine : physique ou virtuelle ;
- si une machine virtuelle est utilisée : le logiciel de virtualisation (VirtualBox, VMware, Hyper-V, etc.) et le mode de configuration réseau (NAT, pont / *bridged*, etc.).

### 8.4. Contenu attendu par TP

Pour chaque TP, répondre également aux questions de synthèse de la fiche.

#### TP1 – Création et fonctionnement du service HTTP

1. Présentation du service
   - Rôle de l'application Flask.
   - Page HTML affichée à la racine et routes JSON `/api/status` et `/api/user/<name>`.
   - Différence entre le contenu HTML et les données JSON.
   - Rôle de l'adresse `127.0.0.1` et du port `5000`.
2. Fonctionnement et vérifications
   - Démarrage du serveur et vérification de son fonctionnement.
   - Présentation d'une requête réalisée avec `curl` ou un navigateur.
   - Identification du processus à l'écoute sur le port 5000.
   - Comparaison des réponses HTTP 200 et 404.
3. Compréhension technique
   - Rôle du processus serveur, du port TCP et de l'adresse IP d'écoute dans la mise à disposition d'un service réseau.
   - Pourquoi une réponse 404 prouve que le serveur a été contacté, contrairement à une connexion refusée.

Illustrations attendues : le serveur en fonctionnement ; la vérification du port ; un exemple de réponse HTTP commenté.

#### TP2 – Analyse des communications TCP/HTTP

1. Observation d'une communication
   - Interface réseau et filtre utilisés.
   - Adresses IP et ports source et destination.
   - Identification du client et du serveur.
2. Analyse des protocoles
   - Les trois étapes du 3-way handshake TCP et le rôle de SYN, SYN/ACK et ACK.
   - Le rôle du port éphémère.
   - Identification d'une requête HTTP et de sa réponse.
   - Observation, avec les outils de développement du navigateur, des requêtes de la page et des routes API.
   - Comparaison des types de contenu HTML et JSON, des méthodes GET et POST, et des réponses 404 et 405.
3. Synthèse
   - Tableau associant HTTP, TCP et IP à leur couche OSI de référence.
   - Explication brève de l'intervention de ces protocoles dans une communication.

Illustrations attendues : une capture annotée du 3-way handshake ; une capture annotée d'un échange HTTP.

#### TP3 – Conteneurisation et persistance des données

1. Création et fonctionnement du conteneur
   - Rôle du `Dockerfile` et de ses principales instructions.
   - Différence entre image et conteneur.
   - Construction et lancement du conteneur.
   - Localisation du processus Python.
   - Vérification que la page HTML et les routes JSON des TP précédents fonctionnent dans le conteneur.
2. Réseau et publication des ports
   - Mapping entre le port de l'hôte et celui du conteneur.
   - Différence entre `127.0.0.1` et `0.0.0.0`.
   - Rôle du réseau `bridge`.
   - Comment deux conteneurs peuvent utiliser le même port interne.
3. Persistance des données
   - Le bind mount `logs` et son rôle.
   - Pourquoi les journaux stockés dans le dossier de l'hôte restent disponibles après la suppression du conteneur.
4. Schéma d'architecture : machine hôte, conteneurs, ports publiés, réseau Docker et dossier de données.

Illustrations attendues : un extrait commenté du `Dockerfile` ; une vérification des conteneurs et des ports ; une vérification de la persistance des données ; un schéma d'architecture.

#### TP4 – Orchestration des services avec Docker Compose

1. Présentation de l'architecture
   - Rôle de Flask et de PostgreSQL.
   - Intérêt de séparer les services dans deux conteneurs.
   - Schéma de l'architecture et des communications.
2. Orchestration et communication
   - Rôle de Docker Compose.
   - Principales directives du fichier `docker-compose.yml`.
   - Rôle du nom de service dans la résolution DNS.
   - Communication entre Flask et PostgreSQL.
3. Disponibilité et persistance
   - Rôle du `healthcheck` et de `depends_on`.
   - Fonctionnement du volume nommé `pgdata`.
   - Différence entre `docker compose down` et `docker compose down -v`.
4. Interface, configuration et sécurité
   - Affichage, par le template Jinja2, des valeurs transmises par Python.
   - Séparation entre routes, modèles et présentation.
   - Vérification que `/api/status`, `/api/user/<name>` et les routes JSON des étudiants sont toujours accessibles.
   - Rôle des variables d'environnement.
   - Intérêt de ne pas exposer PostgreSQL directement sur l'hôte et de séparer les services applicatifs des services de stockage.

Illustrations attendues : un extrait commenté du fichier Compose ; un schéma d'architecture ; une preuve de communication entre Flask et PostgreSQL ; une preuve de persistance après redémarrage.

#### TP5 – Réseaux Docker et segmentation

1. Tableau de bord et architecture réseau
   - État de l'application et de PostgreSQL affiché dans le tableau de bord.
   - Liste des étudiants et entrées du journal visibles dans la page.
   - Vérification que les routes API des TP précédents répondent toujours en JSON.
   - Rôle des réseaux `frontend` et `backend`.
   - Justification du raccordement de Flask aux deux réseaux et de PostgreSQL au seul réseau `backend`.
   - Schéma présentant les conteneurs, les réseaux, les adresses IP et les sous-réseaux.
2. Communication entre conteneurs
   - Interfaces réseau et principales routes.
   - Rôle des interfaces `eth0`, `eth1` et `lo`.
   - Résolution DNS de `postgres_db`.
   - Communication avec PostgreSQL sans publication du port 5432 sur l'hôte.
3. Analyse des communications
   - Différence entre le trafic HTTP et le trafic PostgreSQL.
   - Rôle des messages ICMP *Echo Request* et *Echo Reply*.
   - Identification du 3-way handshake TCP.
   - Ce que la capture révèle du contenu des échanges (requêtes SQL lisibles en l'absence de TLS) et limites de l'analyse.
4. Vérification de l'isolation
   - Résultats de la déconnexion du réseau `backend` et ce qu'ils démontrent sur les possibilités de communication entre conteneurs.
   - Conséquences sur la communication avec PostgreSQL et sur le tableau de bord.
   - Test d'isolation du système de fichiers avec `test.txt`, comparé au dossier `logs` monté depuis l'hôte.
5. Mécanismes Linux : compléter et commenter le tableau de synthèse (namespaces, interfaces veth, bridge Linux, iptables, DNS interne Docker).

Illustrations attendues : un schéma de segmentation ; une observation des interfaces réseau ; une preuve de résolution DNS ; une capture d'un échange TCP ; une comparaison avant et après déconnexion du backend ; une capture du tableau de bord avec l'état des services et les dernières entrées du journal.

### 8.5. Nombre d'illustrations

| TP | Captures d'écran | Schémas |
| --- | --- | --- |
| TP1 | 3 | 0 |
| TP2 | 2 | 0 |
| TP3 | 3 | 1 |
| TP4 | 3 | 1 |
| TP5 | 5 | 1 |

Il s'agit de **maxima indicatifs**, et non d'un quota à atteindre : une illustration n'est utile que si elle est commentée et apporte une preuve.

### 8.6. Exigences de présentation

Le dossier doit comporter :

- une page de garde ;
- un sommaire ;
- les informations sur l'environnement de travail ([§ 10.3](#103-informations-sur-lenvironnement-de-travail)) ;
- une organisation claire par TP ;
- des captures et schémas numérotés et légendés ;
- une conclusion générale personnelle.

Les observations doivent être issues de vos propres manipulations. Le dossier est rédigé avec un vocabulaire technique précis et une présentation professionnelle.

### 8.7. Rendu final

Le dossier complet est remis à l'issue du TP5.

Il comporte une conclusion générale présentant l'évolution de l'infrastructure, les principales difficultés rencontrées, les choix techniques effectués et les mesures mises en œuvre pour assurer son fonctionnement et sa sécurité.

---

## 11. Modalités d'évaluation

**L'évaluation porte sur la compréhension technique, la pertinence des preuves apportées, la qualité de l'analyse et la capacité à établir des liens entre les cinq TP.**

| Critère | Points |
| --- | --- |
| Compréhension des notions techniques | 6 |
| Pertinence des manipulations et résultats présentés | 4 |
| Analyse et interprétation | 4 |
| Qualité des illustrations et schémas | 3 |
| Qualité de la rédaction et rigueur technique | 3 |
| **Total** | **20** |

---

## 12. Documents de la séquence

| Document | Contenu |
| --- | --- |
| `DOCUMENT_0.md` | Ce guide général |
| [COURS_DOCKER.md](COURS_DOCKER.md) | Cours de référence sur Docker et Docker Compose (TP3 à TP5) |
| [TP1/TP_F1.md](TP1/TP_F1.md) | Développement d'un service HTTP avec Flask |
| [TP2/TP_F2.md](TP2/TP_F2.md) | Analyse réseau d'un service HTTP |
| [TP3/TP_F3.md](TP3/TP_F3.md) | Conteneurisation avec Docker |
| [TP4/TP_F4.md](TP4/TP_F4.md) | Déploiement multi-conteneurs avec Docker Compose |
| [TP5/TP_F5.md](TP5/TP_F5.md) | Réseaux Docker et analyse du trafic |

Chaque dossier `TPx/` contient, en plus de la fiche, les fichiers sources de référence du TP (`requirements.txt`, `src/`, et selon le TP `Dockerfile`, `docker-compose.yml`, `run.py`).

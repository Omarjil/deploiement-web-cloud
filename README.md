# Déploiement d'une application web sur AWS

> **Mini-projet 2** — Module Cloud — ENIAD S9 — Équipe de 4 personnes
>
> Application web conteneurisée (FastAPI + PostgreSQL) déployée sur une VM AWS EC2,
> exposée en HTTPS via Nginx, avec stockage objet S3, sauvegardes automatisées et supervision.

---

## 1. Contexte et objectif

Le sujet demande de déployer une application web sur un cloud public en utilisant :

- une **VM Linux** (Ubuntu/Debian) ou des conteneurs Docker ;
- un **serveur web** (Nginx) ;
- une **base de données** (PostgreSQL) ;
- les **services cloud associés** (stockage, IAM, supervision, sauvegarde).

**Résultat attendu :** une URL HTTPS publique qui affiche une application fonctionnelle,
une infrastructure reproductible, une documentation claire et une démonstration en soutenance.

---

## 2. Ce que l'équipe doit livrer

| Livrable | Description | Responsable |
|---|---|---|
| Application web | CRUD de tâches + authentification simple + upload de fichier | Membre 2 |
| Infrastructure AWS | EC2, Security Groups, IAM Role, IP publique, DNS | Membre 1 |
| Base de données | PostgreSQL, schéma, migrations, sauvegardes | Membre 3 |
| Stockage objet | Bucket S3 privé + upload via IAM Role | Membre 3 |
| Sécurité | HTTPS Let's Encrypt, SSH restreint, secrets hors du code | Membre 4 |
| Supervision | CloudWatch (CPU, réseau) + alarme budget | Membre 1 / 4 |
| Documentation | README, architecture, procédure de déploiement, rapport | Membre 4 |
| Démo | Scénario de 10 minutes + vidéo de secours | Tous |

Le détail des tâches par personne et par semaine est dans **[docs/PLAN-EQUIPE.md](docs/PLAN-EQUIPE.md)**.

---

## 3. Architecture cible

```mermaid
flowchart LR
    U[Utilisateur] -->|HTTPS 443| N[Nginx + Certbot]
    N -->|proxy 8000| A[FastAPI - Docker]
    A --> P[(PostgreSQL)]
    A -->|IAM Role - pas de clés| S[(Amazon S3)]
    CRON[Cron backup] --> P
    CRON --> S
    CW[CloudWatch] -.->|CPU / réseau| VM[EC2 t3.micro]
    VM --- N
    VM --- A
```

| Élément | Choix | Justification |
|---|---|---|
| Compute | EC2 `t3.micro` Ubuntu 24.04 | Free Tier 750 h/mois, maîtrise totale de l'IaaS |
| Conteneurisation | Docker + Docker Compose | Déploiement reproductible, isolation des services |
| Reverse proxy | Nginx | Terminaison HTTP, en-têtes de sécurité, sert de point d'entrée |
| TLS | Let's Encrypt + Certbot | HTTPS gratuit et automatisé |
| Base de données | PostgreSQL 16 (conteneur + volume) | Simple, gratuit, sauvegardable via `pg_dump` |
| Stockage fichiers | Amazon S3 (bucket privé) | Service managé, accès via IAM Role (aucune clé en dur) |
| DNS | `sslip.io` / `nip.io` | Domaine gratuit pointant sur l'IP publique, sans achat |
| Supervision | CloudWatch + alarme budget | Métriques gratuites et protection contre la facturation |

Détails et alternatives : **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**.

---

## 4. Stack technique

- **Backend** : Python 3.12, FastAPI, SQLAlchemy, Uvicorn
- **Base de données** : PostgreSQL 16
- **Frontend** : templates Jinja2 (HTML/CSS léger)
- **Conteneurs** : Docker, Docker Compose
- **Reverse proxy** : Nginx
- **Cloud** : AWS (EC2, S3, IAM, CloudWatch, Budgets)
- **CI** : GitHub Actions (build de l'image Docker)
- **Sauvegarde** : script Bash + `cron` + `aws s3 cp`

---

## 5. Organisation de l'équipe (4 personnes)

| Membre | Rôle | Périmètre principal | Branche Git |
|---|---|---|---|
| **Membre 1** | Architecte Cloud / Infra | Compte AWS, EC2, Security Groups, IAM, DNS, coûts | `feat/infra` |
| **Membre 2** | Développeur Backend | API FastAPI, authentification, CRUD, templates, tests | `feat/app` |
| **Membre 3** | Data / DevOps | PostgreSQL, S3, sauvegardes, CI/CD, scripts | `feat/data-devops` |
| **Membre 4** | Sécurité / Doc / Démo | Nginx, HTTPS, durcissement, rapport, slides, démo | `feat/secu-doc` |

> Remplacez « Membre 1..4 » par les prénoms dans ce tableau et dans `docs/PLAN-EQUIPE.md`.

**Règle d'or :** chacun code sa partie, mais **tout le monde doit savoir expliquer l'architecture complète** le jour de la soutenance.

---

## 6. Planning sur 4 semaines

| Semaine | Objectif commun | Livrable de fin de semaine |
|---|---|---|
| **S1 — Cadrage** | Compte AWS, alarme budget, app qui tourne en local, repo prêt | `docker compose up` fonctionne sur les 4 machines |
| **S2 — Déploiement** | VM créée, Docker installé, application accessible en HTTP | URL publique `http://<ip>` opérationnelle |
| **S3 — Services cloud** | PostgreSQL, S3 + IAM, Nginx + HTTPS, sauvegardes | URL `https://...` + upload + restauration testée |
| **S4 — Finalisation** | Supervision, CI, rapport, répétition, nettoyage | Rapport PDF + démo + ressources arrêtées |

Le planning détaillé (tâches, dépendances, critères de fin) est dans **[docs/PLAN-EQUIPE.md](docs/PLAN-EQUIPE.md)**.

---

## 7. Démarrage rapide en local

Prérequis : Docker Desktop (ou Docker Engine + Compose v2).

```bash
# 1. Cloner le dépôt
git clone https://github.com/Omarjil/deploiement-web-cloud.git
cd deploiement-web-cloud

# 2. Créer le fichier d'environnement
cp .env.example .env        # Windows PowerShell : Copy-Item .env.example .env

# 3. Lancer la stack
docker compose up -d --build

# 4. Vérifier
curl http://localhost:8000/health
```

- Application : <http://localhost:8000>
- Santé de l'API : <http://localhost:8000/health>

> En local, Nginx n'est pas nécessaire : l'application est exposée sur `127.0.0.1:8000`.
> Sur la VM AWS, Nginx sert de reverse proxy public (voir `docs/DEPLOIEMENT-AWS.md`).

Pour arrêter : `docker compose down` (ajouter `-v` pour supprimer aussi les données).

---

## 8. Déploiement sur AWS (résumé)

1. **Créer une alerte de budget** (1–5 $) dans AWS Budgets — *à faire avant tout*.
2. Lancer une instance **EC2 t3.micro** Ubuntu 24.04, Security Group : `22` (votre IP uniquement), `80`, `443`.
3. Se connecter en SSH et installer Docker + Docker Compose.
4. Cloner ce dépôt et renseigner `.env`.
5. `docker compose up -d --build`.
6. Créer un bucket **S3 privé** et attacher un **IAM Role** à l'instance (accès S3 sans clés).
7. Configurer Nginx + Certbot pour HTTPS avec un domaine `sslip.io`.
8. Planifier la sauvegarde PostgreSQL (`scripts/backup.sh` via `cron`).
9. Activer CloudWatch + l'alarme budget.

Procédure pas-à-pas avec commandes : **[docs/DEPLOIEMENT-AWS.md](docs/DEPLOIEMENT-AWS.md)**.

---

## 9. Livrables et évaluation

| Critère | Ce qui est attendu | Preuve à fournir |
|---|---|---|
| Fonctionnement | Application accessible et utilisable | URL HTTPS en direct |
| Architecture | Schéma clair, choix justifiés | `docs/ARCHITECTURE.md` + slides |
| Sécurité | HTTPS, SSH restreint, IAM Role, secrets protégés | Captures + configuration |
| Base de données | Schéma, persistance, sauvegarde/restauration | Démo + script |
| Service cloud | S3 utilisé correctement | Objet visible dans la console |
| Maîtrise des coûts | Alarme budget, ressources maîtrisées | Tableau de coûts |
| Documentation | Rapport propre et reproductible | PDF + README |
| Soutenance | Démo fluide, réponses aux questions | Passage de 10 min |

---

## 10. Scénario de démonstration (10 min)

1. Ouvrir l'URL **HTTPS** et montrer le cadenas.
2. Créer un compte / se connecter.
3. Créer, modifier, supprimer une tâche (CRUD).
4. Uploader un fichier → montrer l'objet dans la console **S3**.
5. Montrer la console AWS : instance **EC2**, **Security Group**, **IAM Role**.
6. Montrer **CloudWatch** et l'**alarme budget**.
7. Restaurer une sauvegarde PostgreSQL (ou montrer le script + un fichier `.sql.gz`).
8. Conclure : architecture, coût réel, pistes d'amélioration.

> Prévoyez une **vidéo de secours** de la démo, au cas où le réseau ou le cloud serait indisponible.

---

## 11. Coûts et sécurité

### Coûts (Free Tier)

| Ressource | Coût attendu |
|---|---|
| EC2 t3.micro (750 h/mois) | 0 $ |
| EBS 30 Go | 0 $ |
| S3 (5 Go) | 0 $ |
| CloudWatch (métriques de base) | 0 $ |
| **Total** | **≈ 0 $/mois** |

**À éviter absolument :** Load Balancer (≈ 18 $/mois), NAT Gateway (≈ 32 $/mois), RDS Multi-AZ,
snapshots oubliés, Elastic IP non attachée.

### Sécurité

- SSH limité à l'IP de l'équipe, jamais `0.0.0.0/0`.
- Aucun secret dans Git : `.env` est ignoré, `.env.example` sert de modèle.
- S3 **privé** + accès via **IAM Role** attaché à l'instance.
- HTTPS obligatoire, redirection HTTP → HTTPS.
- Mots de passe PostgreSQL forts et uniques.

---

## 12. Règles Git de l'équipe

- Branches : `main` (stable), `dev` (intégration), `feat/<sujet>` (travail).
- Une **Pull Request** par fonctionnalité, relue par un autre membre.
- Commits explicites : `feat: ajoute le CRUD des tâches`, `fix: corrige le healthcheck`.
- Ne jamais pousser `.env`, clés AWS ou mots de passe.
- Chaque membre fait au moins un commit par semaine (traçabilité).

---

## 13. Checklist avant rendu

- [ ] L'application répond en HTTPS avec un certificat valide.
- [ ] Le CRUD et l'upload S3 fonctionnent.
- [ ] La sauvegarde et la restauration ont été testées.
- [ ] L'alarme budget est active.
- [ ] Le rapport PDF est relu et exporté.
- [ ] La démo a été répétée au moins une fois.
- [ ] Les ressources AWS sont arrêtées ou supprimées après la soutenance.
- [ ] Les 4 membres savent expliquer le schéma d'architecture.

Checklist complète : **[docs/CHECKLIST-RENDU.md](docs/CHECKLIST-RENDU.md)**.

---

## Structure du dépôt

```text
deploiement-web-cloud/
├─ README.md                  # Ce fichier
├─ docs/
│  ├─ PLAN-EQUIPE.md          # Tâches détaillées des 4 membres
│  ├─ ARCHITECTURE.md         # Choix techniques et schéma
│  ├─ DEPLOIEMENT-AWS.md      # Procédure pas-à-pas
│  └─ CHECKLIST-RENDU.md      # Vérifications avant soutenance
├─ app/
│  ├─ main.py                 # API FastAPI + CRUD
│  ├─ models.py               # Modèles SQLAlchemy
│  ├─ database.py             # Connexion PostgreSQL
│  ├─ requirements.txt
│  ├─ Dockerfile
│  └─ templates/index.html
├─ nginx/default.conf         # Reverse proxy
├─ scripts/
│  ├─ backup.sh               # Sauvegarde PostgreSQL → S3
│  └─ restore.sh              # Restauration d'une sauvegarde
├─ .github/workflows/ci.yml   # Build Docker automatique
├─ docker-compose.yml
├─ .env.example
├─ .gitattributes
└─ .gitignore
```

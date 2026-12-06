# Plan d'équipe — 4 personnes, 4 semaines

> Mini-projet 2 : déploiement d'une application web sur AWS.
> Ce document est la **référence de travail** : chaque membre coche ses tâches au fil de l'avancement.

---

## 1. Vue d'ensemble

| Semaine | Thème | Objectif mesurable |
|---|---|---|
| S1 | Cadrage et local | `docker compose up` fonctionne chez les 4 membres |
| S2 | Infrastructure | Application accessible en HTTP sur l'IP publique AWS |
| S3 | Services cloud | HTTPS + PostgreSQL + S3 + sauvegarde opérationnels |
| S4 | Finalisation | Rapport, CI, démo répétée, ressources nettoyées |

**Rituels d'équipe**

- **Lundi 30 min** : point de synchronisation (ce qui est fait / bloqué / prévu).
- **Jeudi 15 min** : revue des Pull Requests.
- **Vendredi** : mise à jour de ce fichier + du README si besoin.
- Canal unique de communication (WhatsApp/Discord) + un tableau de suivi (GitHub Issues).

---

## 2. Répartition des rôles

| Membre | Rôle | Responsabilité principale | Suppléant |
|---|---|---|---|
| **Membre 1** | Architecte Cloud / Infra | EC2, réseau, IAM, DNS, coûts | Membre 3 |
| **Membre 2** | Développeur Backend | API, auth, CRUD, templates, tests | Membre 4 |
| **Membre 3** | Data / DevOps | PostgreSQL, S3, sauvegardes, CI/CD | Membre 1 |
| **Membre 4** | Sécurité / Doc / Démo | Nginx, HTTPS, rapport, slides, démo | Membre 2 |

> **Important :** le suppléant doit pouvoir reprendre la partie de l'autre en cas d'absence.
> C'est aussi la meilleure préparation aux questions de soutenance.

---

## 3. Membre 1 — Architecte Cloud / Infra

### Semaine 1 — Préparation du compte

- [ ] Créer le compte AWS (ou activer AWS Educate / crédits étudiants).
- [ ] Activer l'authentification MFA sur le compte root.
- [ ] Créer un utilisateur IAM « admin-equipe » (pas d'utilisation du root au quotidien).
- [ ] **Créer une alarme de budget à 5 $** (AWS Budgets) — bloquant pour la suite.
- [ ] Choisir la région (`eu-west-3` Paris ou `eu-west-1` Irlande) et la noter dans le README.
- [ ] Vérifier que le Free Tier est actif (Billing → Free Tier).

### Semaine 2 — Mise en place de la VM

- [ ] Créer un **Security Group** `sg-web-cloud` :
  - SSH `22` → **votre IP uniquement** ;
  - HTTP `80` → `0.0.0.0/0` ;
  - HTTPS `443` → `0.0.0.0/0`.
- [ ] Lancer une instance **EC2 t3.micro**, Ubuntu 24.04, 20–30 Go gp3.
- [ ] Créer et télécharger la paire de clés SSH (la stocker hors du dépôt).
- [ ] Se connecter en SSH et mettre à jour le système.
- [ ] Créer un utilisateur Linux dédié (optionnel mais recommandé).
- [ ] Installer Docker + Docker Compose.
- [ ] Vérifier l'IP publique et la noter.
- [ ] Configurer le DNS gratuit : `<ip>.sslip.io` (ou `nip.io`).

### Semaine 3 — IAM, stockage et supervision

- [ ] Créer un **IAM Role** `role-ec2-s3` avec une politique limitée au bucket du projet.
- [ ] Attacher le rôle à l'instance EC2 (remplace les clés d'accès).
- [ ] Créer le bucket S3 **privé** (nom unique, ex. `mini-projet-cloud-<initiales>`).
- [ ] Activer le chiffrement par défaut (SSE-S3) et le blocage de l'accès public.
- [ ] Configurer CloudWatch : métriques CPU et réseau de l'instance.
- [ ] Créer une alerte CloudWatch (CPU > 80 % pendant 5 min) — bonus.

### Semaine 4 — Coûts, nettoyage et soutenance

- [ ] Remplir le tableau des coûts réels (Billing → Cost Explorer).
- [ ] Vérifier qu'aucune ressource payante non prévue n'est active.
- [ ] Préparer les captures console : EC2, Security Group, IAM Role, S3, Budgets.
- [ ] Rédiger la partie « infrastructure » du rapport.
- [ ] Après la soutenance : arrêter l'instance et supprimer les ressources inutiles.

**Critère de fin :** l'instance est accessible en SSH, Docker tourne, le rôle IAM est attaché,
l'alarme budget est active et documentée.

---

## 4. Membre 2 — Développeur Backend

### Semaine 1 — Application locale

- [ ] Initialiser la structure `app/` (FastAPI + SQLAlchemy).
- [ ] Créer les modèles : `Task` (id, titre, description, terminée, date).
- [ ] Implémenter les routes :
  - `GET /health` ;
  - `GET /` (liste des tâches) ;
  - `POST /tasks` (création) ;
  - `POST /tasks/{id}/toggle` (terminée / non terminée) ;
  - `POST /tasks/{id}/delete` (suppression).
- [ ] Créer le template `templates/index.html` (formulaire + liste).
- [ ] Écrire le `Dockerfile` de l'application.
- [ ] Vérifier que `docker compose up` fonctionne en local.
- [ ] Ajouter un jeu de données de démonstration (3 tâches).

### Semaine 2 — Intégration et robustesse

- [ ] Gérer les erreurs (DB indisponible, formulaire vide) avec des messages clairs.
- [ ] Ajouter la validation des entrées (longueur, champs obligatoires).
- [ ] Mettre en place un `healthcheck` Docker pour l'application.
- [ ] Tester le redémarrage : les données doivent persister.
- [ ] Aider Membre 1 à déployer la première version sur EC2.

### Semaine 3 — Upload S3 et auth

- [ ] Ajouter l'**upload de fichier** vers S3 via `boto3` (sans clés en dur).
- [ ] Afficher la liste des fichiers uploadés.
- [ ] Ajouter une **authentification simple** (session ou basic auth) pour protéger l'application.
- [ ] Limiter la taille des fichiers (ex. 10 Mo) et les types autorisés.
- [ ] Écrire 3–5 tests unitaires (pytest) sur les routes principales.

### Semaine 4 — Qualité et démo

- [ ] Corriger les bugs remontés par l'équipe.
- [ ] Vérifier le rendu mobile (CSS simple).
- [ ] Préparer le jeu de données de démonstration.
- [ ] Rédiger la partie « application » du rapport (fonctionnalités, routes, modèle de données).
- [ ] Répéter la démo avec Membre 4.

**Critère de fin :** l'application fait le CRUD, protège l'accès, upload un fichier dans S3
et redémarre sans perte de données.

---

## 5. Membre 3 — Data / DevOps

### Semaine 1 — Base de données et scripts

- [ ] Définir le schéma PostgreSQL (table `tasks`, index utiles).
- [ ] Configurer le service `db` dans `docker-compose.yml` (volume persistant, healthcheck).
- [ ] Écrire `.env.example` (variables DB, AWS, application).
- [ ] Vérifier la connexion application ↔ base en local.
- [ ] Créer `scripts/backup.sh` (dump + compression + rotation).

### Semaine 2 — Automatisation

- [ ] Écrire un `Makefile` ou des scripts `deploy.sh` / `restore.sh`.
- [ ] Mettre en place le workflow GitHub Actions `ci.yml` (build Docker).
- [ ] Documenter la procédure de restauration.
- [ ] Tester une sauvegarde puis une restauration complète en local.

### Semaine 3 — S3 et sauvegardes cloud

- [ ] Créer le bucket S3 avec Membre 1 (nom, région, chiffrement).
- [ ] Adapter `backup.sh` pour envoyer l'archive vers S3 (`aws s3 cp`).
- [ ] Configurer `cron` sur la VM : sauvegarde quotidienne à 02:00.
- [ ] Vérifier que les fichiers apparaissent dans S3.
- [ ] Mettre en place une rotation (7 sauvegardes maximum).
- [ ] Tester la restauration depuis S3 sur la VM.

### Semaine 4 — Monitoring et rapport

- [ ] Ajouter un script de vérification de l'espace disque et de la santé de la DB.
- [ ] Documenter le pipeline CI/CD et les sauvegardes.
- [ ] Rédiger la partie « données et exploitation » du rapport.
- [ ] Vérifier que les secrets ne sont jamais commités (`git log` + `.gitignore`).

**Critère de fin :** une sauvegarde quotidienne part vers S3 et une restauration a été prouvée.

---

## 6. Membre 4 — Sécurité / Documentation / Démo

### Semaine 1 — Cadrage et documentation

- [ ] Créer la trame du rapport (contexte, architecture, choix, sécurité, coûts, conclusion).
- [ ] Rédiger `docs/ARCHITECTURE.md` avec le schéma et les justifications.
- [ ] Mettre en place les règles Git (branches, PR, commits).
- [ ] Créer les Issues GitHub pour les tâches des 4 membres.
- [ ] Vérifier que `.gitignore` protège `.env`, clés et caches.

### Semaine 2 — Nginx et durcissement

- [ ] Configurer Nginx en reverse proxy vers l'application (`nginx/default.conf`).
- [ ] Ajouter les en-têtes de sécurité (HSTS, X-Frame-Options, X-Content-Type-Options).
- [ ] Désactiver l'affichage de la version Nginx (`server_tokens off`).
- [ ] Durcir SSH : clé uniquement, pas de root, `PasswordAuthentication no`.
- [ ] Vérifier que seuls les ports 22 (IP équipe), 80 et 443 sont ouverts.

### Semaine 3 — HTTPS et sécurité applicative

- [ ] Obtenir le certificat Let's Encrypt avec Certbot (`sslip.io`).
- [ ] Mettre en place la redirection HTTP → HTTPS.
- [ ] Vérifier le renouvellement automatique (`certbot renew --dry-run`).
- [ ] Vérifier les en-têtes et le certificat (SSL Labs ou `curl -I`).
- [ ] Rédiger la partie « sécurité » du rapport.

### Semaine 4 — Rapport, slides et démo

- [ ] Finaliser le rapport PDF (captures, schéma, coûts, difficultés rencontrées).
- [ ] Préparer 8–10 slides de soutenance.
- [ ] Écrire le scénario de démo minute par minute.
- [ ] Enregistrer une **vidéo de secours** de la démo.
- [ ] Organiser une répétition générale avec les 4 membres.
- [ ] Vérifier la checklist finale `docs/CHECKLIST-RENDU.md`.

**Critère de fin :** HTTPS valide, rapport exporté, slides prêtes, démo répétée et enregistrée.

---

## 7. Matrice des dépendances

| Tâche | Dépend de | Bloque |
|---|---|---|
| Application locale (M2) | — | Déploiement S2 |
| VM EC2 (M1) | Compte AWS + budget | Déploiement S2 |
| PostgreSQL (M3) | Application locale | Données en production |
| S3 + IAM (M1/M3) | VM EC2 | Upload et sauvegardes |
| Nginx + HTTPS (M4) | VM + DNS | Démo publique |
| Rapport (M4) | Toutes les parties | Rendu final |

**Chemin critique :** compte AWS → VM → application → Nginx/HTTPS → démo.
Si un blocage dure plus de 2 h, prévenez l'équipe et basculez sur le suppléant.

---

## 8. Definition of Done (commun)

Une tâche est considérée terminée seulement si :

- [ ] le code est poussé sur une branche et relu via Pull Request ;
- [ ] la fonctionnalité fonctionne en local **et** sur la VM ;
- [ ] la documentation ou le README est mis à jour ;
- [ ] aucune erreur dans les logs (`docker compose logs`) ;
- [ ] un autre membre sait l'expliquer et la reproduire.

---

## 9. Répartition des notes / de l'effort (indicatif)

| Domaine | Effort | Membres concernés |
|---|---|---|
| Application | 30 % | M2 (+ M4 en revue) |
| Infrastructure AWS | 25 % | M1 (+ M3) |
| Données / sauvegardes / CI | 20 % | M3 (+ M1) |
| Sécurité / doc / démo | 25 % | M4 (+ tous) |

L'objectif est que **chaque membre ait une contribution visible dans Git** (commits, PR, documentation).

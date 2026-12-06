# Architecture technique

> Ce document justifie les choix et décrit l'infrastructure cible du Mini-projet 2.

---

## 1. Schéma d'ensemble

```text
                         Internet
                            │
                            │ HTTPS 443 / HTTP 80
                            ▼
                 ┌──────────────────────┐
                 │  Security Group AWS  │
                 │  22 (IP équipe)      │
                 │  80 / 443 (public)   │
                 └──────────┬───────────┘
                            │
                            ▼
        ┌───────────────────────────────────────┐
        │        EC2 t3.micro — Ubuntu 24.04     │
        │                                        │
        │   ┌──────────────────────────────┐     │
        │   │ Nginx (hôte)                 │     │
        │   │ - TLS Let's Encrypt          │     │
        │   │ - reverse proxy → :8000      │     │
        │   │ - en-têtes de sécurité       │     │
        │   └──────────────┬───────────────┘     │
        │                  │ 127.0.0.1:8000      │
        │   ┌──────────────▼───────────────┐     │
        │   │ Docker : app FastAPI         │     │
        │   └──────┬───────────────┬───────┘     │
        │          │ SQL           │ HTTPS API   │
        │   ┌──────▼───────┐  ┌────▼─────────┐   │
        │   │ Docker :     │  │ IAM Role     │   │
        │   │ PostgreSQL   │  │ (S3, sans    │   │
        │   │ volume gp3   │  │  clés)       │   │
        │   └──────────────┘  └────┬─────────┘   │
        │          ▲               │             │
        │          │ pg_dump       │             │
        │   ┌──────┴───────┐       │             │
        │   │ cron 02:00   │───────┼──────────┐  │
        │   └──────────────┘       │          │  │
        └──────────────────────────┼──────────┼──┘
                                   │          │
                                   ▼          ▼
                            ┌──────────┐ ┌────────────┐
                            │ Amazon S3│ │ CloudWatch │
                            │ (privé)  │ │ + Budgets  │
                            └──────────┘ └────────────┘
```

---

## 2. Composants

| Composant | Technologie | Rôle |
|---|---|---|
| Réseau | VPC par défaut + Security Group | Filtrage des flux entrants/sortants |
| Compute | EC2 `t3.micro` | Héberge l'application et la base |
| Reverse proxy | Nginx (hôte) | TLS, routage, en-têtes, compression |
| Application | FastAPI + Uvicorn (conteneur) | Logique métier et rendu HTML |
| Base | PostgreSQL 16 (conteneur + volume) | Persistance des données |
| Stockage objet | Amazon S3 (bucket privé) | Fichiers uploadés et sauvegardes |
| Identité | IAM Role `role-ec2-s3` | Accès S3 sans clés d'accès |
| DNS | `sslip.io` | Nom de domaine gratuit vers l'IP publique |
| TLS | Let's Encrypt / Certbot | Certificat HTTPS gratuit, renouvellement auto |
| Supervision | CloudWatch + Budgets | Métriques et alerte de coût |
| Sauvegarde | Bash + cron + AWS CLI | Dump PostgreSQL quotidien vers S3 |

---

## 3. Flux réseau

| Flux | Source | Destination | Port | Justification |
|---|---|---|---|---|
| SSH | IP de l'équipe | EC2 | 22 | Administration uniquement |
| HTTP | Internet | EC2 | 80 | Redirection vers HTTPS + challenge ACME |
| HTTPS | Internet | EC2 | 443 | Application |
| SQL | Conteneur app | Conteneur db | 5432 | Réseau Docker interne |
| S3 | EC2 | AWS S3 | 443 | Upload / sauvegarde via IAM Role |

**Aucun autre port n'est exposé.** PostgreSQL et l'application ne sont jamais accessibles
directement depuis Internet.

---

## 4. Sécurité

### Réseau

- Security Group : SSH restreint à l'IP de l'équipe (mise à jour si l'IP change).
- Base de données non publiée sur l'hôte (pas de `ports:` pour `db` dans Compose).
- Application liée à `127.0.0.1:8000` uniquement.

### Identité et secrets

- IAM Role attaché à l'instance → le SDK AWS récupère des credentials temporaires.
- **Aucune clé d'accès dans le code ou dans Git.**
- `.env` ignoré par Git ; `.env.example` documente les variables.
- Mots de passe PostgreSQL générés aléatoirement (≥ 20 caractères).

### Application

- HTTPS obligatoire, redirection 301 depuis HTTP.
- En-têtes : `Strict-Transport-Security`, `X-Content-Type-Options`, `X-Frame-Options`,
  `Referrer-Policy`.
- `server_tokens off` dans Nginx.
- Upload limité en taille (10 Mo) et types autorisés.
- Authentification simple pour protéger l'interface (S3).

### Données

- Bucket S3 privé : blocage total de l'accès public.
- Chiffrement SSE-S3 activé.
- Sauvegardes chiffrées au repos par S3, rotation de 7 jours.
- Restauration testée au moins une fois avant la soutenance.

---

## 5. Données et sauvegardes

### Schéma initial

```sql
CREATE TABLE tasks (
    id          SERIAL PRIMARY KEY,
    title       VARCHAR(200) NOT NULL,
    description TEXT DEFAULT '',
    done        BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

### Stratégie de sauvegarde

| Élément | Valeur |
|---|---|
| Fréquence | Quotidienne à 02:00 (cron) |
| Contenu | `pg_dump` compressé (`.sql.gz`) |
| Destination | `s3://<bucket>/backups/` |
| Rétention | 7 jours (rotation locale + S3 Lifecycle) |
| Test | Restauration sur une base de test |

Commandes de restauration :

```bash
gunzip -c backups/db_2026-01-01_0200.sql.gz \
  | docker compose exec -T db psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"
```

---

## 6. Choix techniques et alternatives

| Choix | Pourquoi | Alternative écartée |
|---|---|---|
| EC2 + Docker | Maîtrise de l'IaaS, reproductible, coût Free Tier | Elastic Beanstalk / App Service : moins pédagogique |
| PostgreSQL en conteneur | Gratuit, simple, sauvegarde `pg_dump` | RDS : coûteux hors Free Tier, complexité réseau |
| Nginx sur l'hôte | Certbot natif, configuration lisible | Nginx en conteneur : gestion TLS plus complexe |
| S3 + IAM Role | Service managé, bonne pratique AWS | Stockage local : pas de service cloud |
| `sslip.io` | Domaine gratuit, HTTPS possible | Achat d'un domaine : coût inutile |
| 1 seule VM | Coût maîtrisé, architecture lisible | Multi-AZ / Load Balancer : hors budget |

---

## 7. Limites connues et améliorations possibles

- **Point unique de défaillance** : une seule VM. Une architecture HA (multi-AZ + ALB) serait
  plus robuste mais payante.
- **Base sur la même VM** : acceptable pour un TP, à séparer (RDS) en production.
- **Authentification simple** : à remplacer par OAuth/JWT en production.
- **Pas de conteneur registry** : l'image est construite sur la VM ; une CI poussant vers ECR
  serait une amélioration.
- **Supervision limitée** : CloudWatch de base ; un agent + dashboards serait un plus.

---

## 8. Coûts prévisionnels (Free Tier)

| Poste | Hypothèse | Coût |
|---|---|---|
| EC2 t3.micro | 750 h/mois | 0 $ |
| EBS gp3 | 30 Go | 0 $ |
| S3 | < 5 Go, requêtes limitées | 0 $ |
| CloudWatch | Métriques de base | 0 $ |
| Transfert sortant | < 100 Go/mois | 0 $ |
| **Total** | | **≈ 0 $** |

**Postes à éviter :** ALB (~18 $/mois), NAT Gateway (~32 $/mois), RDS Multi-AZ,
snapshots conservés, Elastic IP non attachée.

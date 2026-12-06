# Déploiement pas-à-pas sur AWS

> Procédure de référence pour installer l'application sur une instance EC2.
> À exécuter dans l'ordre. Chaque étape indique le résultat attendu.

---

## Prérequis

- Un compte AWS (ou AWS Educate / crédits étudiants).
- Une paire de clés SSH (`.pem`).
- Le dépôt cloné localement.
- Un terminal (PowerShell, Git Bash ou WSL).

> **Région utilisée dans ce guide :** `eu-west-3` (Paris). Adaptez si nécessaire.

---

## Étape 0 — Sécuriser le compte et le budget (obligatoire)

1. Activer **MFA** sur le compte root.
2. Créer un utilisateur IAM administrateur pour le travail quotidien.
3. Aller dans **AWS Budgets** → *Create budget* → **Zero-Spend Budget** ou budget mensuel.
4. Définir un montant de **5 $** et une alerte à **80 %**.
5. Renseigner une adresse e-mail reçue par toute l'équipe.

✅ **Résultat :** une alerte e-mail sera envoyée avant tout dépassement.

---

## Étape 1 — Créer le Security Group

Console → **EC2** → **Security Groups** → *Create security group*.

| Type | Port | Source | Description |
|---|---|---|---|
| SSH | 22 | **Mon IP** | Administration |
| HTTP | 80 | 0.0.0.0/0 | Redirection + ACME |
| HTTPS | 443 | 0.0.0.0/0 | Application |

Nom : `sg-web-cloud`.

✅ **Résultat :** le port 22 n'est **pas** ouvert à Internet.

---

## Étape 2 — Lancer l'instance EC2

Console → **EC2** → *Launch instance* :

- Nom : `vm-cloud-app`
- AMI : **Ubuntu Server 24.04 LTS**
- Type : **t3.micro** (éligible Free Tier)
- Paire de clés : créer `cloud-key` et télécharger le `.pem`
- Security Group : `sg-web-cloud`
- Stockage : **20–30 Go gp3**

Puis **associer une Elastic IP** à l'instance (gratuite tant qu'elle est attachée à une instance
en cours d'exécution).

✅ **Résultat :** l'instance est `running` et possède une IP publique stable.

---

## Étape 3 — Se connecter en SSH

```bash
# Linux / macOS / Git Bash
chmod 400 cloud-key.pem
ssh -i cloud-key.pem ubuntu@<IP_PUBLIQUE>
```

```powershell
# Windows PowerShell
ssh -i .\cloud-key.pem ubuntu@<IP_PUBLIQUE>
```

Mettre à jour le système :

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y ca-certificates curl gnupg git nginx certbot python3-certbot-nginx unzip
```

---

## Étape 4 — Installer Docker

```bash
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
  | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg

echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] \
https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" \
  | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

sudo usermod -aG docker $USER
newgrp docker
```

Vérification :

```bash
docker --version
docker compose version
```

---

## Étape 5 — Déployer l'application

```bash
git clone https://github.com/Omarjil/deploiement-web-cloud.git
cd deploiement-web-cloud

cp .env.example .env
nano .env
```

Renseigner au minimum :

```dotenv
POSTGRES_USER=cloudapp
POSTGRES_PASSWORD=<mot_de_passe_fort>
POSTGRES_DB=cloudapp
AWS_REGION=eu-west-3
S3_BUCKET=<nom_du_bucket>
```

Puis :

```bash
docker compose up -d --build
docker compose ps
curl http://127.0.0.1:8000/health
```

✅ **Résultat attendu :** `{"status":"ok"}` et deux conteneurs `running`.

---

## Étape 6 — Configurer Nginx

```bash
sudo cp nginx/default.conf /etc/nginx/sites-available/cloudapp
sudo ln -sf /etc/nginx/sites-available/cloudapp /etc/nginx/sites-enabled/cloudapp
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl reload nginx
```

Tester depuis votre machine :

```bash
curl -I http://<IP_PUBLIQUE>
```

✅ **Résultat :** l'application répond en HTTP.

---

## Étape 7 — Activer HTTPS (Let's Encrypt)

Créer un nom gratuit qui pointe vers l'IP :

```text
<IP_PUBLIQUE>.sslip.io
```

Exemple : `51.83.12.45.sslip.io`.

Puis :

```bash
sudo certbot --nginx -d <IP_PUBLIQUE>.sslip.io --redirect \
  -m equipe@example.com --agree-tos --non-interactive
```

Vérifier le renouvellement automatique :

```bash
sudo certbot renew --dry-run
curl -I https://<IP_PUBLIQUE>.sslip.io
```

✅ **Résultat :** certificat valide, redirection HTTP → HTTPS, renouvellement automatique.

---

## Étape 8 — Créer le bucket S3 et le rôle IAM

### Installer AWS CLI (si absent)

```bash
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
unzip awscliv2.zip
sudo ./aws/install
aws --version
```

> Pas besoin de `aws configure` : le rôle IAM fournira les credentials automatiquement.

### Bucket

```bash
export S3_BUCKET="mini-projet-cloud-<initiales>"
export AWS_REGION="eu-west-3"

aws s3api create-bucket \
  --bucket "$S3_BUCKET" \
  --region "$AWS_REGION" \
  --create-bucket-configuration LocationConstraint="$AWS_REGION"

aws s3api put-public-access-block \
  --bucket "$S3_BUCKET" \
  --public-access-block-configuration \
  BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true

aws s3api put-bucket-encryption \
  --bucket "$S3_BUCKET" \
  --server-side-encryption-configuration \
  '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}'
```

### Rôle IAM (console)

1. **IAM** → *Roles* → *Create role* → **AWS service** → **EC2**.
2. Créer une politique limitée au bucket :

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:PutObject", "s3:GetObject", "s3:DeleteObject", "s3:ListBucket"],
      "Resource": [
        "arn:aws:s3:::NOM_DU_BUCKET",
        "arn:aws:s3:::NOM_DU_BUCKET/*"
      ]
    }
  ]
}
```

3. Nommer le rôle `role-ec2-s3`, l'attacher à l'instance :
   **EC2** → instance → *Actions* → *Security* → *Modify IAM role*.

Vérification depuis la VM :

```bash
aws sts get-caller-identity
aws s3 ls "s3://$S3_BUCKET"
```

> Aucune clé d'accès n'est stockée sur la VM : le rôle fournit des credentials temporaires.

---

## Étape 9 — Sauvegarde automatique

Tester le script :

```bash
chmod +x scripts/backup.sh
./scripts/backup.sh
aws s3 ls "s3://$S3_BUCKET/backups/"
```

Planifier l'exécution quotidienne :

```bash
crontab -e
```

Ajouter :

```cron
0 2 * * * cd /home/ubuntu/deploiement-web-cloud && ./scripts/backup.sh >> /var/log/backup-cloud.log 2>&1
```

✅ **Résultat :** une archive `.sql.gz` apparaît dans S3 chaque nuit à 02:00.

---

## Étape 10 — Supervision et coûts

1. **CloudWatch** → *Alarms* → alarme `CPU > 80 %` pendant 5 minutes.
2. **Budgets** → vérifier l'alerte à 5 $.
3. **Cost Explorer** → contrôler les coûts après 24 h.

✅ **Résultat :** les métriques de la VM sont visibles et l'alerte budget est active.

---

## Étape 11 — Mettre à jour l'application

```bash
cd /home/ubuntu/deploiement-web-cloud
git pull
docker compose up -d --build
docker compose ps
```

---

## Étape 12 — Nettoyage après la soutenance

```bash
# Arrêter l'instance (conserve le disque, arrête la facturation CPU)
aws ec2 stop-instances --instance-ids <INSTANCE_ID>
```

Pour tout supprimer :

```bash
aws ec2 terminate-instances --instance-ids <INSTANCE_ID>
aws s3 rm "s3://$S3_BUCKET" --recursive
aws s3api delete-bucket --bucket "$S3_BUCKET" --region "$AWS_REGION"
```

> ⚠️ Libérez aussi l'Elastic IP si vous ne l'utilisez plus : une EIP non attachée est facturée.

---

## Dépannage

| Symptôme | Cause probable | Solution |
|---|---|---|
| `502 Bad Gateway` | Application arrêtée | `docker compose ps` puis `docker compose logs app` |
| `Connection refused` sur 5432 | Base pas prête | Vérifier le healthcheck, attendre 10 s |
| Certbot échoue | DNS ou port 80 fermé | Vérifier `sslip.io`, le Security Group et Nginx |
| `permission denied` Docker | Utilisateur hors du groupe | `sudo usermod -aG docker $USER` puis se reconnecter |
| Upload S3 refusé | Rôle IAM absent ou bucket mal nommé | Vérifier `aws sts get-caller-identity` et `S3_BUCKET` |
| Données perdues au redémarrage | Volume mal monté | Vérifier `pgdata` dans `docker compose config` |
| Facturation inattendue | Ressource oubliée | Cost Explorer + supprimer ALB/NAT/EIP/snapshots |

---

## Commandes utiles

```bash
docker compose logs -f app          # logs de l'application
docker compose restart app          # redémarrer l'app
docker compose exec db psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"
sudo tail -f /var/log/nginx/error.log
sudo certbot certificates
df -h && free -h                    # disque et mémoire
```

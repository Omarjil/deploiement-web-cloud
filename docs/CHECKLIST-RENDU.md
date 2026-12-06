# Checklist avant rendu et soutenance

> À parcourir ensemble la veille de la soutenance. Cochez chaque ligne.

---

## 1. Application

- [ ] La page d'accueil s'affiche sans erreur.
- [ ] Créer une tâche fonctionne.
- [ ] Modifier / terminer une tâche fonctionne.
- [ ] Supprimer une tâche fonctionne.
- [ ] Les données restent après `docker compose restart`.
- [ ] L'upload de fichier fonctionne et l'objet est visible dans S3.
- [ ] Les fichiers trop volumineux sont refusés (> 10 Mo).
- [ ] L'application est protégée par authentification.

## 2. Infrastructure

- [ ] L'instance EC2 est `running` et l'IP publique est stable (Elastic IP).
- [ ] Le Security Group n'ouvre que 22 (IP équipe), 80 et 443.
- [ ] Le port 22 n'est **pas** ouvert à `0.0.0.0/0`.
- [ ] Docker et Docker Compose sont installés.
- [ ] `docker compose ps` montre les conteneurs `running`.
- [ ] Le redémarrage de la VM relance bien les conteneurs (`restart: unless-stopped`).

## 3. Réseau et HTTPS

- [ ] Le domaine `sslip.io` pointe vers la bonne IP.
- [ ] `http://` redirige vers `https://`.
- [ ] Le certificat est valide (cadenas, pas d'avertissement).
- [ ] `sudo certbot renew --dry-run` réussit.
- [ ] Les en-têtes de sécurité sont présents (`curl -I`).

## 4. Base de données et stockage

- [ ] PostgreSQL est accessible uniquement depuis le réseau Docker.
- [ ] Le volume `pgdata` est bien monté.
- [ ] Un dump `pg_dump` a été généré.
- [ ] Le dump est présent dans S3 (`aws s3 ls`).
- [ ] Une restauration a été testée avec succès.
- [ ] Le bucket S3 est privé (blocage de l'accès public).
- [ ] Le chiffrement S3 est activé.
- [ ] L'IAM Role est attaché à l'instance (aucune clé dans `.env`).

## 5. Sécurité et secrets

- [ ] `.env` n'est pas versionné (`git ls-files | grep env`).
- [ ] Aucune clé AWS, aucun mot de passe dans l'historique Git.
- [ ] MFA activé sur le compte AWS.
- [ ] Les mots de passe PostgreSQL sont forts.
- [ ] SSH par clé uniquement (`PasswordAuthentication no`).

## 6. Coûts

- [ ] L'alarme budget est active (seuil 5 $).
- [ ] Aucun Load Balancer, NAT Gateway ou RDS Multi-AZ actif.
- [ ] Aucune Elastic IP non attachée.
- [ ] Le coût réel est vérifié dans Cost Explorer.
- [ ] Le tableau des coûts du rapport est à jour.

## 7. Documentation

- [ ] Le README est à jour (URL, noms de l'équipe).
- [ ] `docs/ARCHITECTURE.md` contient le schéma final.
- [ ] `docs/DEPLOIEMENT-AWS.md` permet de tout reconstruire.
- [ ] Le rapport PDF est exporté et relu.
- [ ] Les captures d'écran sont lisibles (console, site, S3, CloudWatch).
- [ ] Les 4 membres sont nommés dans le rapport.

## 8. Démonstration

- [ ] Le scénario de démo est écrit minute par minute.
- [ ] La démo a été répétée au moins une fois à 4.
- [ ] Une vidéo de secours est enregistrée.
- [ ] Les identifiants de démo sont prêts.
- [ ] Un jeu de données de démonstration existe.
- [ ] Chaque membre sait répondre aux questions sur les autres parties.

## 9. Après la soutenance

- [ ] Instance arrêtée ou terminée.
- [ ] Bucket S3 vidé puis supprimé (si demandé).
- [ ] Elastic IP libérée.
- [ ] Snapshots et volumes inutilisés supprimés.
- [ ] Dernier `git push` effectué.

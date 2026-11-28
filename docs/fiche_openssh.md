# Fiche d'étude du dataset OpenSSH

**Projet :** Analyse automatisée et classification des logs systèmes multi-sources par intelligence artificielle  
**Dataset étudié :** OpenSSH (SSH)  
**Lien fourni :** [Archive SSH — Zenodo](https://zenodo.org/records/8196385/files/SSH.tar.gz?download=1)

## 1. Description

Le dataset OpenSSH est constitué de journaux d'un serveur OpenSSH (`sshd`) d'un laboratoire, hôte `LabSZ`, observé pendant environ **28,4 jours**.

Il contient des événements d'authentification, de connexion et de déconnexion, dont de nombreuses tentatives de connexion échouées.

## 2. Formats et fichiers disponibles

Le dataset étudié contient un fichier :

- **`SSH.log`** : logs bruts, **73 417 506 octets** (environ **70,02 Mo**).

**Nombre de lignes :** 655 147, comptées par la membre avec `find /c /v ""`.

**Période observée :** du **10 décembre à 06:55:46** au **7 janvier à 17:22:01**, soit environ 28,4 jours. L'année n'est pas inscrite dans les lignes de log.

## 3. Structure des données

Les logs bruts suivent un format de type syslog :

```text
Mois Jour Heure Hôte Processus[PID]: Message
```

Éléments relevés :

- Date et heure, par exemple `Dec 10 06:55:46`.
- Hôte : `LabSZ`.
- Processus : `sshd` avec son PID.
- Message libre, qui peut comporter une adresse IP, un port, un utilisateur ou un nom d'hôte.

Aucune colonne `Level` n'a été identifiée dans les logs bruts. Le PID peut aider à regrouper les messages liés à un processus ; les règles de regroupement devront être validées pour identifier des connexions.

## 4. Types d'événements identifiés

L'analyse des 20 premières lignes et de la dernière ligne par la membre a relevé notamment :

- Échec de la résolution inverse (*reverse mapping*), avec `POSSIBLE BREAK-IN ATTEMPT`.
- `Invalid user` : utilisateur invalide.
- Requête d'authentification concernant un utilisateur invalide.
- Échec d'authentification PAM (*authentication failure*).
- `Failed password` : mot de passe incorrect.
- `Connection closed`, `[preauth]` : connexion fermée avant authentification.
- `Received disconnect` : déconnexion reçue.
- `session opened for user` : ouverture de session réussie.

## 5. Labels disponibles

Aucun fichier de labels n'a été identifié avec `SSH.log` dans l'étude transmise.

Certains messages peuvent évoquer des tentatives malveillantes, mais cela ne constitue pas une vérité terrain. **Aucune colonne `Normal/Anomaly` n'a été identifiée.**

En conséquence, le dataset ne peut pas être utilisé directement pour entraîner ou évaluer un classificateur supervisé normal/anomalie sans annotations complémentaires fiables.

## 6. Utilisation envisagée dans notre projet

- Tester l'ingestion d'un format syslog différent des autres sources.
- Tester la normalisation des IP, ports, utilisateurs et champs variables.
- Tester l'extraction des templates avec Drain3.
- Tester l'importation de nouveaux logs dans le pipeline multi-sources.
- Réaliser d'éventuelles expériences exploratoires non supervisées, **sans annoncer de score de détection fiable faute de labels**.

## 7. Limites

- Absence de labels d'anomalies vérifiés.
- Un seul serveur (`LabSZ`) et une période donnée.
- Logs `sshd` uniquement : authentification et connexions.
- Absence de l'année dans les lignes, compliquant les analyses temporelles.
- Pas d'évaluation supervisée fiable sans vérité terrain complémentaire.

## 8. Conclusion

Le dataset OpenSSH est utile pour les parties **multi-sources, prétraitement et parsing** du projet.

Il n'est pas adapté, dans son état actuel, comme dataset principal d'entraînement supervisé normal/anomalie. Il est recommandé de l'utiliser comme **source complémentaire** et de réserver l'entraînement supervisé aux datasets disposant d'annotations adaptées.

## 9. Référence scientifique

Zhu, J., He, S., He, P., Liu, J., & Lyu, M. R. (2023). *Loghub: A Large Collection of System Log Datasets for AI-driven Log Analytics*. IEEE International Symposium on Software Reliability Engineering (ISSRE).

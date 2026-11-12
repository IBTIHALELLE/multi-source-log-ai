# Fiche descriptive — Dataset Linux (Loghub)

## 1. Identification et provenance

- **Nom du dataset :** Linux (Loghub, projet LogPAI)
- **Dépôt d'origine :** https://github.com/logpai/loghub/tree/master/Linux
- **Fichier étudié :** `Linux_2k.log` (échantillon)
- **Nature :** journaux système Linux au format texte, avec horodatage, nom de machine, processus et message
- **Attention :** les résultats chiffrés ci-dessous concernent uniquement l'échantillon de 2 000 lignes, et non l'intégralité du dataset Linux.

## 2. Caractéristiques vérifiées de l'échantillon

| Critère | Résultat |
|---|---|
| Nombre de lignes | 2 000 |
| Taille du fichier | 216 485 octets (≈ 211,4 Kio) |
| Lignes vides | 0 |
| Format | Texte brut, une entrée par ligne |
| Nom de machine observé | `combo` (toutes les lignes) |
| Format général | `Mois Jour Heure hostname processus: message` |
| Dates visibles | Du 14 juin au 27 juillet (année non renseignée dans l'horodatage principal) |
| Étiquettes `normal/anomalie` | Absentes |
| Granularité des labels | Non applicable (aucun label de vérité terrain) |

**Structure d'une ligne réelle :**

```text
Jun 15 04:06:20 combo logrotate: ALERT exited abnormally with [1]
```

- `Jun 15 04:06:20` : horodatage (sans année)
- `combo` : machine émettrice
- `logrotate` : programme / processus
- `ALERT exited abnormally with [1]` : message

## 3. Exploration des événements

Principaux processus trouvés dans l'échantillon (comptage effectué sur les 2 000 lignes) :

| Processus | Nombre de lignes |
|---|---:|
| `ftpd` | 916 |
| `sshd` | 677 |
| `su` | 172 |
| `kernel` | 76 |
| `klogind` | 46 |
| `logrotate` | 43 |

Quelques indicateurs textuels observés :

- `authentication failure` : 490 occurrences ; indique un échec d'authentification, **pas nécessairement une anomalie confirmée**.
- `session opened` : 123 occurrences ; ouverture de session.
- `session closed` : 123 occurrences ; fermeture de session.
- `ALERT exited abnormally` : 43 occurrences ; problème d'exécution signalé par `logrotate`.

Ces comptes reflètent la présence des expressions dans les messages, **pas des classes supervisées**.

## 4. Exemples réels de logs

Les lignes ci-dessous ont été extraites directement du fichier `Linux_2k.log` ; numéros indiqués pour les retrouver dans l'échantillon.

```text
[L1]  Jun 14 15:16:01 combo sshd(pam_unix)[19939]: authentication failure; logname= uid=0 euid=0 tty=NODEVssh ruser= rhost=218.188.2.4
[L2]  Jun 14 15:16:02 combo sshd(pam_unix)[19937]: check pass; user unknown
[L4]  Jun 15 02:04:59 combo sshd(pam_unix)[20882]: authentication failure; logname= uid=0 euid=0 tty=NODEVssh ruser= rhost=220-135-151-1.hinet-ip.hinet.net  user=root
[L14] Jun 15 04:06:18 combo su(pam_unix)[21416]: session opened for user cyrus by (uid=0)
[L15] Jun 15 04:06:19 combo su(pam_unix)[21416]: session closed for user cyrus
[L16] Jun 15 04:06:20 combo logrotate: ALERT exited abnormally with [1]
[L17] Jun 15 04:12:42 combo su(pam_unix)[22644]: session opened for user news by (uid=0)
[L18] Jun 15 04:12:43 combo su(pam_unix)[22644]: session closed for user news
[L83] Jun 17 07:07:00 combo ftpd[29504]: connection from 24.54.76.216 (24-54-76-216.bflony.adelphia.net) at Fri Jun 17 07:07:00 2005
[L144] Jun 19 04:08:57 combo cups: cupsd shutdown succeeded
```

## 5. Labels : disponibilité et limites

Aucune colonne ni annotation de vérité terrain `NORMAL` / `ANOMALIE` n'est fournie dans cet échantillon de texte brut. Des termes tels que `authentication failure` et `ALERT` constituent des **descriptions d'événements**, non des étiquettes vérifiées pour un apprentissage supervisé.

Par conséquent, l'échantillon ne suffit pas, en l'état, à entraîner et évaluer honnêtement un classifieur supervisé normal/anomalie.

## 6. Exploitation envisagée dans le projet multi-sources

1. **Analyse exploratoire :** mesurer la diversité des processus et la fréquence des messages.
2. **Prétraitement :** extraire le timestamp, le nom d'hôte, le processus et le contenu ; normaliser les champs variables (PID, IP, etc.).
3. **Parsing :** expérimenter Drain3 pour extraire des templates de messages.
4. **Anomalies non supervisées :** tester une méthode comme Isolation Forest sur des caractéristiques dérivées des messages ou de leurs fréquences (après vectorisation). Les scores signaleront des observations inhabituelles, pas des attaques confirmées.
5. **Généralisation multi-sources :** compléter les jeux labellisés comme BGL/HDFS par une source Linux non labellisée.

**Limite essentielle :** sans étiquettes de référence, impossible de calculer un F1-score de détection d'anomalies fiable sur ce dataset seul. Une validation indépendante ou une annotation serait nécessaire.

## 7. Conclusion

L'échantillon Linux est léger, lisible et contient des événements variés (SSH, FTP, sessions, noyau, etc.). Il convient à l'étude du format des logs, aux essais de nettoyage/parsing et à une exploration non supervisée. Il ne doit pas être présenté comme un jeu de données d'anomalies labellisées.

## Références

- LogPAI / Loghub : https://github.com/logpai/loghub
- Dossier Linux : https://github.com/logpai/loghub/tree/master/Linux
- Fichier analysé : `Linux_2k.log` fourni pour le projet

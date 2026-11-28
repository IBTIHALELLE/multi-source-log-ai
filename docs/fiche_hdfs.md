# Fiche d'étude du dataset HDFS

**Projet :** Analyse automatisée et classification des logs systèmes multi-sources par intelligence artificielle
**Dataset étudié :** HDFS_v1 — Loghub
**Lien :** [Loghub — GitHub](https://github.com/logpai/loghub)

## 1. Description

Le dataset HDFS est constitué de journaux produits par **HDFS (Hadoop Distributed File System)**. HDFS est un système qui stocke de gros fichiers en les découpant en **blocs**, répartis sur plusieurs machines.

Les logs ont été générés dans un cloud privé avec des charges de travail de test (benchmark). Ils couvrent environ 38,7 heures en novembre 2008.

Contrairement à Apache, ce dataset est **annoté** : des chercheurs ont identifié les anomalies à l'aide de règles écrites à la main. Il est l'un des datasets de référence les plus utilisés pour la détection d'anomalies dans les logs.

## 2. Formats et fichiers disponibles

Le dossier `HDFS` du dépôt Loghub contient cinq fichiers :

- `HDFS_2k.log` : échantillon de logs bruts.
- `HDFS_2k.log_structured.csv` : le même échantillon, structuré.
- `HDFS_2k.log_templates.csv` : templates des événements de l'échantillon.
- `HDFS_templates.csv` : templates des événements du dataset complet.
- `README.md` : documentation du dataset.

Le nombre de lignes de l'échantillon a été vérifié : **exactement 2 000 lignes**.

Le dataset complet n'est pas sur GitHub mais sur **Zenodo** : [https://zenodo.org/records/8196385](https://zenodo.org/records/8196385) (archive `HDFS_v1.zip`, **186,6 Mo compressée**). Son contenu a été vérifié après téléchargement :

| **Fichier**                              | **Taille** | **Contenu**                                                            |
| ---------------------------------------- | ---------- | ---------------------------------------------------------------------- |
| HDFS.log                                 | 1 578 Mo   | Tous les logs bruts : **11 175 629 lignes**                            |
| README.md                                | —          | Documentation                                                          |
| preprocessed/anomaly_label.csv           | 18,6 Mo    | **Les labels** : 575 061 blocs (`BlockId`, `Label` = Normal / Anomaly) |
| preprocessed/Event_traces.csv            | 125,4 Mo   | **Les sessions déjà regroupées** : 575 061 lignes, une par bloc        |
| preprocessed/Event_occurrence_matrix.csv | 53,1 Mo    | Pour chaque bloc, le nombre d'apparitions de chaque type d'événement   |
| preprocessed/HDFS.npz                    | 52,9 Mo    | Données prétraitées au format NumPy                                    |
| preprocessed/HDFS.log_templates.csv      | < 0,1 Mo   | 29 templates d'événements (E1 à E29)                                   |

Période couverte par `HDFS.log` : du **9 novembre 2008 à 20 h 35** au **11 novembre 2008 à 11 h 16**, soit environ **38,7 heures**.

Pour la phase 1, le fichier `anomaly_label.csv` et un échantillon de 104 815 lignes structurées (`HDFS_100k.log_structured.csv`) ont aussi été utilisés. Ils proviennent du dépôt GitHub `logpai/loglizer` (dossier `data/HDFS`), du même laboratoire. Le fichier de labels est identique à celui de Zenodo (mêmes 575 061 blocs, même répartition).

## 3. Structure des données

Le fichier structuré contient **neuf colonnes** :

- `LineId` : identifiant de la ligne.
- `Date` : date (format AAMMJJ, par exemple 081109 = 9 novembre 2008).
- `Time` : heure (format HHMMSS).
- `Pid` : identifiant du processus.
- `Level` : niveau de journalisation.
- `Component` : composant HDFS qui a écrit la ligne (par exemple `dfs.DataNode$PacketResponder`).
- `Content` : contenu du message.
- `EventId` : identifiant du type d'événement.
- `EventTemplate` : structure générique du message.

Exemple de ligne brute :

```
081109 203615 148 INFO dfs.DataNode$PacketResponder: PacketResponder 1 for block blk_38865049064139660 terminating
```

Chaque message contient un **identifiant de bloc** de la forme `blk_` suivi d'un nombre (`blk_38865049064139660`). Cet identifiant, appelé **BlockId**, est essentiel pour les labels.

## 4. Types d'événements identifiés

- Le fichier `HDFS_2k.log_templates.csv` contient **14 types d'événements** (E1 à E14).
- Le fichier `HDFS_templates.csv` du dépôt GitHub contient **30 types d'événements**.
- Le fichier `preprocessed/HDFS.log_templates.csv` de l'archive Zenodo contient **29 types d'événements** (E1 à E29). C'est cette liste qui est utilisée dans `Event_traces.csv`.

Attention : les numéros (EventId) ne sont pas les mêmes d'un fichier à l'autre. Il faut toujours se référer au texte du template.

Les événements concernent notamment :

- La réception et l'écriture des blocs (`Receiving block`, `Received block`).
- L'enregistrement des blocs (`addStoredBlock`, `allocateBlock`).
- La fin des transferts (`PacketResponder … terminating`).
- La lecture des blocs (`Served block`).
- La réplication et la suppression des blocs (`ask … to replicate`, `Deleting block`).
- Les vérifications (`Verification succeeded`).
- Des erreurs et exceptions (`Got exception while serving`, `writeBlock received exception`).

Les niveaux de journalisation **INFO** (1 920 lignes) et **WARN** (80 lignes) ont été observés dans l'échantillon de 2 000 lignes. Le niveau WARN ne constitue pas une étiquette d'anomalie.

## 5. Labels disponibles

Le dataset HDFS **possède des labels Normal / Anomaly**, dans le fichier `anomaly_label.csv` (colonnes `BlockId` et `Label`).

**Point essentiel : les labels ne sont pas donnés par ligne, mais par bloc (BlockId).**

- Toutes les lignes qui parlent d'un même bloc forment une **session**.
- Le label (Normal ou Anomaly) porte sur **la session entière**.
- Une ligne isolée n'a pas de label. Il ne faut pas recopier le label d'une session sur chacune de ses lignes, car une session anormale contient aussi beaucoup de lignes banales.

Répartition des labels (vérifiée sur le fichier complet) :

| **Label** | **Nombre de blocs** | **Pourcentage** |
| --------- | ------------------- | --------------- |
| Normal    | 558 223             | 97,07 %         |
| Anomaly   | 16 838              | 2,93 %          |
| **Total** | **575 061**         | 100 %           |

Les classes sont donc **très déséquilibrées** : environ 3 anomalies pour 100 blocs.

**Sessions déjà regroupées.** L'archive Zenodo contient `Event_traces.csv`, où chaque ligne correspond à **une session complète** (575 061 lignes) :

| **Colonne**  | **Contenu**                                                                                                   |
| ------------ | ------------------------------------------------------------------------------------------------------------- |
| BlockId      | Identifiant du bloc                                                                                           |
| Label        | `Success` (= Normal) ou `Fail` (= Anomaly)                                                                    |
| Type         | Vide pour les blocs normaux, un numéro pour les blocs anormaux (probablement le type d'anomalie, à confirmer) |
| Features     | La séquence complète des événements du bloc, par exemple `[E5,E22,E5,E5,E11,E9,…]`                            |
| TimeInterval | Temps écoulé entre deux événements successifs                                                                 |
| Latency      | Durée totale de la session                                                                                    |

Attention : les labels n'ont pas le même nom dans les deux fichiers (`Normal`/`Anomaly` dans `anomaly_label.csv`, `Success`/`Fail` dans `Event_traces.csv`). Sur les exemples vérifiés, ils correspondent. Il faudra contrôler cette correspondance sur tous les blocs en phase 2.

Observations sur l'échantillon de 104 815 lignes (7 940 sessions) :

- Une session normale contient en général **13 à 16 lignes**.
- Quelques sessions sont très longues (jusqu'à 249 lignes).
- Certains types d'événements (exceptions, interruptions) n'apparaissent **que dans des sessions anormales**.
- Toutes les lignes contiennent un BlockId. Dans l'échantillon de 2 000 lignes, 3 lignes en contiennent plusieurs.

## 6. Utilisation envisagée dans notre projet

Ce dataset pourrait servir à :

- **Entraîner et évaluer un classificateur supervisé** normal/anomalie, grâce à ses labels fiables.
- Travailler **au niveau des sessions** : un exemple d'apprentissage = un BlockId = toutes ses lignes regroupées.
- Partir directement de `Event_traces.csv`, qui contient déjà les 575 061 sessions complètes avec leur label. Cela évite de regrouper soi-même les 11 millions de lignes.
- Pour DistilBERT, transformer chaque séquence d'événements en texte, en remplaçant chaque EventId par la phrase de son template (fichier `HDFS.log_templates.csv`).
- Entraîner une baseline (TF-IDF + Logistic Regression), puis tester DistilBERT.
- Comparer ses résultats avec ceux obtenus sur BGL.

Format prévu dans notre pipeline commun :

| **source** | **text**            | **label**                 | **group_id** |
| ---------- | ------------------- | ------------------------- | ------------ |
| HDFS       | texte de la session | 0 (Normal) ou 1 (Anomaly) | BlockId      |

## 7. Limites

- Les labels sont **par session et non par ligne**, ce qui impose de regrouper les lignes par BlockId avant tout entraînement.
- Les **échantillons fournis ne suffisent pas** pour construire les sessions :
  - l'échantillon de 2 000 lignes est tiré sur trois jours et contient 2 200 blocs différents, soit presque une seule ligne par bloc ;
  - l'échantillon de 100 000 lignes ne couvre que les 26 premières minutes sur 38,7 heures, donc les sessions y sont incomplètes. Exemple vérifié : le bloc `blk_7503483334202473044` a 16 événements dans l'échantillon, alors que sa session complète dans `Event_traces.csv` continue avec d'autres événements (E23, E21…). Il faut donc utiliser les données complètes de Zenodo (`HDFS.log` ou `Event_traces.csv`).
- **Fort déséquilibre des classes** (2,93 % d'anomalies) : l'accuracy n'est pas une bonne mesure. Il faudra utiliser la précision, le rappel et le F1-score de la classe anomalie.
- **Sessions parfois longues** : certaines peuvent dépasser la limite de 512 tokens de DistilBERT.
- Logs d'un seul système et d'une seule période (2008) : un modèle entraîné sur HDFS ne fonctionnera pas forcément sur Apache ou OpenSSH.
- Labels obtenus par des règles : ils sont fiables pour la recherche, mais pas forcément parfaits.

## 8. Conclusion

Le dataset HDFS de Loghub est **adapté à l'entraînement et à l'évaluation supervisés** de notre projet, car il fournit des labels Normal/Anomaly fiables pour 575 061 blocs.

Il demande toutefois une préparation spécifique : les lignes doivent être **regroupées en sessions par BlockId**, et le modèle doit classer des sessions, pas des lignes.

L'archive Zenodo facilite ce travail, car elle fournit déjà les sessions complètes dans `Event_traces.csv`.

Il est recommandé de le conserver comme **deuxième dataset supervisé**, après BGL. En phase 2, il faudra utiliser les données complètes de Zenodo, et non les échantillons GitHub.

## 9. Référence scientifique

Xu, W., Huang, L., Fox, A., Patterson, D., & Jordan, M. I. (2009). Detecting Large-Scale System Problems by Mining Console Logs. ACM Symposium on Operating Systems Principles (SOSP).

Zhu, J., He, S., He, P., Liu, J., & Lyu, M. R. (2023). Loghub: A Large Collection of System Log Datasets for AI-driven Log Analytics. IEEE International Symposium on Software Reliability Engineering (ISSRE).

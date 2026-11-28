
# Data Schema — Multi-Source Log AI

## Objectif

Définir un format commun pour les datasets préparés
du projet de classification des logs par IA.

## Colonnes communes

| Colonne | Description |
|---|---|
| source | Nom de la source |
| text | Message ou session préparée pour l'IA |
| label | 0 = Normal, 1 = Anomaly, vide = sans label |
| group_id | Identifiant de session ou groupe, si disponible |
| timestamp | Horodatage, si disponible |
| label_original | Label original du dataset |
| text_raw | Texte avant normalisation |

## Règles communes

1. Les colonnes source, text, label et group_id
   doivent exister dans chaque fichier préparé.

2. La colonne text ne doit pas être vide.

3. Pour BGL, chaque ligne représente un événement.

4. Pour HDFS, chaque ligne représente une session
   identifiée par BlockId.

5. Pour Apache et OpenSSH, label reste vide
   en l'absence d'annotations fiables.

6. Les labels originaux doivent être conservés
   lorsqu'ils existent.

7. Les doublons ne doivent pas être supprimés
   automatiquement.

8. Chaque source conserve son propre fichier préparé.

9. Les séparations train, validation et test seront
   définies selon les caractéristiques de chaque source.

## Fichiers attendus

- bgl_prepared.csv
- hdfs_prepared.csv
- apache_prepared.csv
- openssh_prepared.csv

## Modèles prévus

- Baseline : TF-IDF + Logistic Regression
- Modèle principal : DistilBERT

## Validation

Ce format doit être approuvé par les membres P1,
P2 et P3 avant les exports définitifs.

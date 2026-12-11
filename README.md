
# Analyse automatisée et classification des logs systèmes multi-sources par intelligence artificielle

**Projet du module Intelligence Artificielle et Big Data**  
ENSA Marrakech — Filière RSSP  
Année universitaire : 2026–2027

## Présentation du projet

Ce projet vise à développer une solution d'analyse automatisée des journaux systèmes (logs) provenant de plusieurs environnements informatiques.

L'objectif principal est de détecter et classifier les événements normaux et anormaux grâce à un modèle d'intelligence artificielle, tout en proposant une interface interactive pour explorer les données et visualiser les prédictions.

## Rapport et présentation

Les livrables du projet sont disponibles dans le dossier `docs/` :

- **Rapport final :** [`docs/rapport/`](docs/rapport/)
- **Présentation de soutenance :** [`docs/presentation/`](docs/presentation/)

Ces dossiers contiennent les documents remis dans le cadre du projet.

## Architecture et fonctionnement

Le projet suit les étapes suivantes :

1. Préparation et nettoyage des fichiers de logs.
2. Normalisation des données dans un format commun.
3. Validation et contrôle de la qualité des données.
4. Expérimentation de l'extraction de templates avec Drain3.
5. Entraînement d'un modèle DistilBERT sur BGL et HDFS.
6. Évaluation des performances du modèle.
7. Intégration dans une application interactive Streamlit.

## Organisation du dépôt

```text
multi-source-log-ai/
|
|-- app/
|   |-- streamlit_app_p5.py
|
|-- src/
|   |-- preprocessing/
|   |-- training/
|
|-- data/
|   |-- raw/
|   |-- processed/
|
|-- models/
|   |-- distilbert_multisource_v2/
|
|-- docs/
|   |-- rapport/
|   |-- presentation/
|
|-- README.md
|-- .gitignore
|-- .gitattributes
```

**Description des dossiers :**

- `app/` : application Streamlit et interface utilisateur.
- `src/preprocessing/` : scripts de préparation, normalisation et validation.
- `src/training/` : scripts associés à la préparation des données pour l'entraînement.
- `data/` : emplacement des données brutes et préparées. Les datasets volumineux ne sont pas tous versionnés sur GitHub.
- `models/` : modèle DistilBERT V2 et tokenizer sauvegardés.
- `docs/rapport/` : rapport académique du projet.
- `docs/presentation/` : présentation de soutenance.

### Résultats de l'évaluation finale

| Métrique | BGL | HDFS |
|---|---|---|
| Accuracy | 99,15 % | 99,55 % |
| Précision (anomalie) | 100,00 % | 96,30 % |
| Rappel (anomalie) | 86,82 % | 88,14 % |
| F1-score (anomalie) | 92,95 % | 92,04 % |

Ces résultats ont été obtenus sur deux échantillons réservés de 2 000 observations chacun. Ils ne garantissent pas les mêmes performances sur toutes les sources ou de nouvelles données.

## Lancer l'application Streamlit

### 1. Cloner le dépôt

```bash
git clone https://github.com/IBTIHALELLE/multi-source-log-ai.git
cd multi-source-log-ai
```

### 2. Créer un environnement virtuel

```bash
python -m venv .venv
```

Sous Windows PowerShell :

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Installer les dépendances

Si le fichier `requirements.txt` est présent :

```bash
python -m pip install -r requirements.txt
```

### 4. Lancer Streamlit

```bash
python -m streamlit run app/streamlit_app_p5.py
```

L'application sera généralement accessible à :

http://localhost:8501

### 5. Tester le modèle

L'utilisateur peut :

- Importer un fichier CSV préalablement préparé.
- Sélectionner une source de journaux.
- Explorer les observations.
- Lancer les prédictions avec DistilBERT V2.
- Consulter les événements prédits normaux ou anormaux.
- Exporter les résultats.

Le modèle sauvegardé dans `models/distilbert_multisource_v2/` est nécessaire pour effectuer les prédictions.

Les poids du modèle sont gérés avec Git LFS. Si nécessaire, exécuter :

```bash
git lfs pull
```

## Technologies utilisées

Python, Pandas, Scikit-learn, PyTorch, Hugging Face Transformers, DistilBERT, Drain3, Google Colab, Streamlit, Git et GitHub.

## Limites

- Déséquilibre entre les événements normaux et anormaux.
- Risques de répétition de messages similaires entre les ensembles.
- Troncature possible des séquences dépassant 512 tokens.
- Absence d'annotations d'anomalies vérifiées pour Apache et OpenSSH.
- Prototype académique, non validé pour un déploiement en production.

## Équipe

Projet réalisé par :

- EL ABBASSI Ibtihal
- EL OUAHHABY Bouchra
- MERINI Doha
- SORKAH Rania
- ZAKI Yasmina

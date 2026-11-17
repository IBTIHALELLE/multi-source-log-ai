# Multi-Source Log AI

## Présentation du projet

**Analyse automatisée et classification des logs systèmes multi-sources par intelligence artificielle**

Projet académique réalisé par une équipe de 5 étudiants de l'ENSA Marrakech.

L'objectif est de développer un système capable d'analyser des journaux informatiques provenant de différentes sources et d'identifier les événements normaux et anormaux à l'aide de modèles d'intelligence artificielle.

## 1. Technologies utilisées

- **Langage :** Python
- **Machine Learning :** scikit-learn, Logistic Regression
- **Deep Learning :** PyTorch, Hugging Face Transformers, DistilBERT
- **Prétraitement :** Pandas, NumPy, Drain3
- **Environnement :** Google Colab
- **Application web :** Streamlit
- **Collaboration :** Git et GitHub

## 2. Datasets étudiés

| Dataset | Utilisation envisagée |
|---|---|
| HDFS | Détection d'anomalies par session |
| BGL | Classification d'événements |
| Apache | Analyse et parsing des logs |
| OpenSSH | Analyse de logs de sécurité |

Les datasets seront validés avant leur utilisation dans l'entraînement.

## 3. Organisation du repository

- `docs/` : documentation et fiches d'étude.
- `data/raw/` : données brutes.
- `data/processed/` : données préparées.
- `notebooks/` : notebooks d'exploration et d'expérimentation.
- `src/preprocessing/` : nettoyage et parsing.
- `src/training/` : entraînement des modèles.
- `src/evaluation/` : évaluation des performances.
- `models/` : références et configurations des modèles.
- `app/` : interface Streamlit.
- `results/` : graphiques et résultats.

Les datasets volumineux et les poids des modèles ne sont pas destinés à être stockés directement dans GitHub.

## 4. Installation de l'environnement

Pour travailler localement, cloner le repository :

```bash
git clone https://github.com/IBTIHALELLE/multi-source-log-ai.git
cd multi-source-log-ai
```

L'accès au dépôt privé nécessite une autorisation GitHub.

Créer et activer un environnement Python virtuel, puis installer les dépendances :

```bash
python -m venv .venv
```

Sous Windows :

```bash
.venv\Scripts\activate
```

Sous Linux :

```bash
source .venv/bin/activate
```

Installer les bibliothèques :

```bash
python -m pip install -r requirements.txt
```

Les versions seront stabilisées après les tests de compatibilité.

## 5. Environnement Google Colab

Un premier notebook de validation est disponible :

`notebooks/00_test_environment.ipynb`

Il permet de vérifier :

- Les versions de Python et des bibliothèques.
- La disponibilité d'un GPU CUDA.
- Le chargement de DistilBERT.
- L'exécution d'un premier passage du modèle sur un texte.

**Test réalisé :** le modèle DistilBERT pré-entraîné a été chargé et exécuté avec succès dans une session Google Colab disposant d'un GPU Tesla T4.

Cela ne constitue pas encore un entraînement ni une évaluation de classification.

La disponibilité des GPU dans Colab dépend des quotas et des ressources allouées.

## 6. Méthodologie du projet

1. Étudier et sélectionner les datasets.
2. Nettoyer et préparer les logs.
3. Construire les ensembles d'entraînement, validation et test.
4. Entraîner Logistic Regression comme baseline.
5. Effectuer le fine-tuning de DistilBERT.
6. Comparer les modèles avec le F1-score, la précision et le rappel.
7. Intégrer le modèle retenu dans une application Streamlit.

## 7. Collaboration

Chaque membre travaille sur une branche dédiée à sa tâche.

Les modifications sont proposées au repository commun à l'aide de Pull Requests, puis vérifiées avant intégration dans `main`.

## 8. État actuel

**Phase en cours : préparation de l'environnement et étude des datasets.**

Les modèles de classification n'ont pas encore été entraînés sur les datasets du projet.

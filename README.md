7. Organisation et collaboration de l'équipe

Le projet est réalisé par une équipe de cinq étudiants. Chaque membre dispose d'une branche GitHub dédiée pour développer et tester son travail indépendamment.

Membre

Branche GitHub

Responsabilité — Phase 2

P1

p1

Préparation du dataset HDFS et des sessions

P2

p2

Préparation et normalisation du dataset BGL

P3

p3

Préparation des logs Apache et OpenSSH

P4

p4

Parsing des logs avec Drain3

P5

p5

Contrôle qualité des données et préparation des séparations

Règles de collaboration

La branche main contient la version commune et validée du projet.

Chaque membre développe et teste son travail sur sa propre branche.

Les modifications sont intégrées à main à l'aide de Pull Requests.

Les fichiers doivent respecter les conventions communes définies dans docs/data_schema.md après leur validation par l'équipe.

Les datasets volumineux et les poids des modèles ne sont pas stockés directement dans le repository.

8. État d'avancement du projet

Phase 1 — Cadrage et préparation : terminée

Les principales réalisations de cette phase sont :

Étude des quatre sources de logs : HDFS, BGL, Apache et OpenSSH.

Identification des structures, volumes et annotations disponibles.

Création des fiches documentaires des quatre datasets.

Mise en place de l'architecture GitHub.

Configuration des dépendances Python.

Vérification de l'environnement Google Colab.

Test de chargement et d'inférence du modèle DistilBERT pré-entraîné sur GPU.

Création des cinq branches de collaboration.

Phase 2 — Construction et préparation des datasets : en cours

Les travaux de cette phase comprennent :

Préparation des sessions HDFS et association des labels.

Extraction, nettoyage et normalisation des logs BGL.

Préparation des fichiers Apache et OpenSSH.

Expérimentation du parsing automatique avec Drain3.

Définition du schéma commun des données.

Contrôle des valeurs manquantes, des doublons et de la conformité des labels.

Préparation des ensembles d'entraînement, de validation et de test, avec contrôle des risques de fuite de données.

Premiers résultats :

Un prototype de prétraitement BGL a été présenté sur un échantillon de 2 000 événements.

Un premier script de validation de données a été testé avec succès sur un exemple fictif dans Google Colab.

Ces premiers tests ne constituent pas encore une validation complète des datasets.

Prochaines étapes

Finaliser et vérifier les datasets préparés.

Construire les ensembles train/validation/test.

Entraîner une baseline TF-IDF + Logistic Regression.

Réaliser le fine-tuning de DistilBERT.

Évaluer et comparer les performances.

Intégrer le modèle retenu dans une application Streamlit.

Statut actuel : Phase 2 en cours. Aucun résultat de classification supervisée n'est encore validé.

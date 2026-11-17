L'analyse du dataset Apache de Loghub a permis d'identifier 2 000 logs répartis en six types d'événements (E1 à E6), avec 1 405 messages de niveau `notice` et 595 messages de niveau `error`. Aucune valeur manquante n'a été détectée dans les six colonnes du fichier structuré.

Les événements sont représentés par des templates récurrents, ce qui rend ce dataset intéressant pour tester les opérations de parsing, de normalisation et d'analyse multi-sources.

Cependant, l'absence de labels d'anomalie vérifiés ne permet pas son utilisation directe pour l'entraînement et l'évaluation d'un modèle supervisé de détection normal/anomalie.

Il est donc recommandé d'utiliser Apache comme source complémentaire pour les tests de prétraitement et d'intégration, tandis que l'entraînement supervisé reposera sur des sources disposant d'annotations adaptées, notamment BGL ou HDFS.

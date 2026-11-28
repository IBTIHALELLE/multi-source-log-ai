# Fiche d'étude du dataset BGL

**Projet :** Analyse automatisée et classification des logs systèmes multi-sources par intelligence artificielle  
**Dataset étudié :** BGL (Blue Gene/L) — Loghub  
**Lien :** https://github.com/logpai/loghub

## 1. Description

Le dataset BGL est constitué de journaux d'un supercalculateur Blue Gene/L du laboratoire Lawrence Livermore National Laboratory (États-Unis). Il contient des messages RAS (*Reliability, Availability, Serviceability*) émis par les composants de la machine : noyau, applications, cartes et gestion matérielle.

Il est proposé dans Loghub pour la recherche sur l'analyse des logs, notamment la détection d'anomalies. Contrairement à Apache, ses lignes sont étiquetées au niveau de chaque événement.

## 2. Formats et fichiers disponibles

Le dossier étudié contient les fichiers suivants :

- `BGL_2k.log` : logs bruts (échantillon).
- `BGL_2k.log_structured.csv` : logs structurés.
- `BGL_2k.log_templates.csv` : templates des événements.
- `README.md` : documentation du dataset.

Le fichier `BGL_2k.log` contient **2 000 lignes** (période indiquée dans la fiche : du 03/06/2005 au 03/01/2006).

Le dataset complet `BGL.log` a également été examiné par P2 : **709 Mo**, **4 747 963 lignes**, du 03/06/2005 au 04/01/2006. Parmi elles, **34 470 lignes** (environ 0,73 %) comportent moins de 10 champs.

## 3. Structure des données

Une ligne brute BGL contient 10 champs, le dernier étant le message libre. Exemple reproduit dans la fiche d'origine :

```text
- 1117838570 2005.06.03 R02-M1-N0-C:J12-U11 2005-06-03-15.42.50.675872 R02-M1-N0-C:J12-U11 RAS KERNEL INFO instruction cache parity error corrected
```

| Champ | Signification |
|---|---|
| `Label` | `-` si normal ; sinon code de catégorie d'alerte |
| `Timestamp` | Date en secondes Unix |
| `Date` | Date lisible (`AAAA.MM.JJ`) |
| `Node` | Nœud matériel émetteur |
| `Time` | Horodatage précis à la microseconde |
| `NodeRepeat` | Répétition du nœud |
| `Type` | Type de message (`RAS`) |
| `Component` | Composant émetteur (`KERNEL`, `APP`, `MMCS`, `DISCOVERY`, `HARDWARE`…) |
| `Level` | Niveau de journalisation (`INFO`, `WARNING`, `SEVERE`, `ERROR`, `FATAL`) |
| `Content` | Texte du message, utilisable par le modèle |

Le fichier structuré ajoute `LineId`, `EventId` et `EventTemplate`, soit **13 colonnes** au total.

## 4. Types d'événements identifiés

Le fichier de templates de l'échantillon contient **120 types d'événements**.

**Répartition des composants dans les 2 000 lignes :** KERNEL (1 820), APP (107), DISCOVERY (35), MMCS (35), HARDWARE (3).

**Répartition des niveaux :** INFO (1 597), FATAL (347), ERROR (41), WARNING (8), SEVERE (7).

L'échantillon contient **1 367 messages distincts sur 2 000** ; certains messages sont donc répétés.

## 5. Labels disponibles

Le premier champ de chaque log est la véritable étiquette : `-` pour un événement normal, ou un code d'alerte pour un événement anormal.

**Conversion proposée :** `0` = normal (`-`) ; `1` = anomalie (autre code d'alerte). Le label d'origine doit rester conservé.

### 5.1 Répartition des labels

| Ensemble | Normaux | Anomalies | Total |
|---|---:|---:|---:|
| BGL_2k | 1 857 (92,85 %) | 143 (7,15 %) | 2 000 |
| BGL complet | 4 399 503 (92,66 %) | 348 460 (7,34 %) | 4 747 963 |

**12 types d'alerte dans BGL_2k :** KERNDTLB (60), KERNSTOR (30), APPSEV (17), KERNMNTF (11), KERNTERM (7), KERNREC (5), APPRES (4), APPREAD (3), KERNRTSP (2), APPTO (2), APPCHILD (1), APPOUT (1).

Pour le dataset complet, la fiche de P2 indique **41 types d'alerte**, dont 20 avec moins de 100 occurrences (271 lignes au total). Les cinq types les plus fréquents représentent environ 92 % des anomalies ; KERNDTLB seul environ 44 %. Quatre types n'apparaîtraient qu'une fois : MONILL, KERNTLBE, KERNEXT et KERNBIT.

L'échantillon 2k reflète à peu près le taux global d'anomalies, mais contient seulement **12 des 41 types** du fichier complet.

### 5.2 Le champ `Level` n'est pas le label

| Level | Normal | Anomalie |
|---|---:|---:|
| INFO | 1 597 | 0 |
| WARNING | 8 | 0 |
| ERROR | 41 | 0 |
| SEVERE | 7 | 0 |
| FATAL | 204 | 143 |

Toutes les anomalies de cet échantillon sont de niveau `FATAL`, mais **204 des 347 messages FATAL sont annotés normaux**. Il est donc incorrect d'utiliser automatiquement `Level` comme label normal/anomalie.

### 5.3 Analyse de 20 événements

Échantillon décrit par P2 : 10 événements normaux tirés au hasard et 10 anomalies représentant 10 types d'alerte (graine 42, script `analyse_bgl.py`). Cet échantillon sert à comprendre les messages, **pas à estimer des fréquences**.

| N° | Label | Component | Level | Content (abrégé) | Lecture |
|---:|---|---|---|---|---|
| 1 | `-` | KERNEL | INFO | instruction cache parity error corrected | Erreur matérielle détectée puis corrigée : bénin |
| 2 | `-` | KERNEL | INFO | 458720 double-hummer alignment exceptions | Compteur d'exceptions (nombre variable) : information de routine |
| 3 | `-` | KERNEL | INFO | iar 003a9260 dear 012924f8 | Valeurs de registres en hexadécimal, aucun mot d'erreur |
| 4 | `-` | KERNEL | INFO | total of 1 ddr error(s) detected and corrected | Contient « error » mais « corrected » : normal |
| 5 | `-` | KERNEL | INFO | generating core.18540 | Génération d'un fichier core, numéro variable |
| 6 | `-` | APP | FATAL | ciod: LOGIN chdir(/bgl/apps/SWL/…/2005.09.20-18.06.05) failed: No such file or directory | FATAL mais normal : chemin introuvable. Cas piège |
| 7 | `-` | KERNEL | INFO | CE sym 12, at 0x18e33e80, mask 0x04 | Erreur mémoire corrigée (CE), adresse et masque variables |
| 8 | `-` | KERNEL | INFO | 10676 total interrupts. 0 critical input interrupts. 0 microseconds total spent… | Statistiques d'interruptions, message long et chiffré |
| 9 | `-` | KERNEL | INFO | CE sym 3, at 0x0b19b8a0, mask 0x08 | Même modèle que le n°7, seules les valeurs changent |
| 10 | `-` | KERNEL | INFO | ciod: generated 64 core files for program /bgl/apps/…/sppm | Message informatif sur des fichiers core, chemin variable |
| 11 | `APPCHILD` | APP | FATAL | ciod: Error creating node map from file /p/gb2/…/8k_128x64x1_8x4x4.map: No child processes | Échec de création d'une carte de nœuds |
| 12 | `APPOUT` | APP | FATAL | ciod: LOGIN chdir(/p/gb1/stella/RAPTOR/2183) failed: Input/output error | Quasi identique au n°6, mais cause = erreur d'entrée/sortie |
| 13 | `APPREAD` | APP | FATAL | ciod: failed to read message prefix on control stream (CioStream socket to 172.16.96.116:33569 | Échec de lecture sur un flux de contrôle, IP et port variables |
| 14 | `APPRES` | APP | FATAL | ciod: Error reading message prefix on CioStream socket to 172.16.96.116:52930, Connection reset by peer | Connexion réinitialisée par l'autre extrémité |
| 15 | `APPSEV` | APP | FATAL | ciod: Error reading message prefix after LOAD_MESSAGE on CioStream socket to 172.16.96.116:42213: Link has been severed | Lien de communication coupé |
| 16 | `APPTO` | APP | FATAL | ciod: Error reading message prefix on CioStream socket to 172.16.96.116:41554, Connection timed out | Délai de connexion dépassé |
| 17 | `KERNDTLB` | KERNEL | FATAL | data TLB error interrupt | Interruption matérielle (TLB), message court sans paramètre |
| 18 | `KERNMNTF` | KERNEL | FATAL | Lustre mount FAILED : bglio336 : point /p/gb1 | Échec de montage du système de fichiers Lustre |
| 19 | `KERNREC` | KERNEL | FATAL | Error receiving packet on tree network, expecting type 57 instead of type 3 (softheader=00589370 …) PSR0=00001f01 … | Erreur de réception sur le réseau interne, valeurs hexadécimales |
| 20 | `KERNRTSP` | KERNEL | FATAL | rts panic! - stopping execution | Panique du système : arrêt de l'exécution |

**Observations de l'échantillon :**

- **Niveau :** 9 événements normaux sur 10 sont `INFO` et les 10 anomalies sont `FATAL`. L'événement normal n°6 est `FATAL` : le niveau ne doit pas remplacer le label.
- **Composant :** 6 des 10 anomalies présentées proviennent de `APP`, 4 de `KERNEL`.
- **Contenu :** le mot « error » seul ne suffit pas à identifier une anomalie. Certains événements normaux décrivent des erreurs corrigées.
- **Parties variables :** nombres, valeurs hexadécimales, IP, ports, chemins et numéros de fichiers core changent, alors que la structure générale peut rester identique. D'où l'intérêt d'essayer Drain3.
- **Cas ambigu :** les événements n°6 et n°12 ont des messages proches (`LOGIN chdir(...) failed`) mais des étiquettes différentes ; les causes finales sont distinctes. L'explication métier suggérée dans la fiche reste une hypothèse à vérifier.
- **Longueur :** les messages varient de quelques mots à plus de 200 caractères. Le nombre exact de *tokens* devra être mesuré pour DistilBERT.

## 6. Utilisation envisagée dans notre projet

- Entraîner et évaluer un classificateur supervisé normal/anomalie à partir de `Content` et du label binaire.
- Construire une baseline **TF-IDF + Logistic Regression**, puis fine-tuner **DistilBERT**.
- Tester l'extraction des templates (Drain3) et comparer les résultats aux `EventTemplate` fournis.
- Étudier les performances du modèle selon les types d'alerte d'origine.

## 7. Limites

- **Classes déséquilibrées :** environ 93 % normaux contre 7 % anomalies. Mesurer précision, rappel et F1-score de la classe anomalie, pas seulement l'accuracy.
- **Messages répétés :** un découpage aléatoire peut placer des messages très similaires entre apprentissage et test, et rendre les scores trop optimistes.
- **Alertes rares :** plusieurs catégories apparaissent très peu dans l'échantillon.
- **Découpage temporel :** les données sont ordonnées dans le temps ; il faut définir et justifier une stratégie train/validation/test.
- **Généralisation :** modèle évalué sur un supercalculateur ; ses performances ne se transposent pas automatiquement à Apache ou OpenSSH.
- **Longueur des textes :** selon l'analyse de P2, les **4 713 493 messages valides** comptent en moyenne 6,2 mots et au maximum 93 mots. **18 297** messages dépassent 50 mots. Le nombre de tokens DistilBERT reste à mesurer ; les tokens et les mots ne sont pas équivalents.
- **Lignes sans `Content` :** **34 470 lignes** du fichier complet ont 9 champs au lieu de 10. Selon l'analyse reçue, elles sont toutes annotées normales. Leur exclusion ou prise en charge reste à décider pendant la phase 2 ; après exclusion, il resterait **4 713 493 lignes**.

## 8. Conclusion

BGL est adapté à l'entraînement supervisé **normal/anomalie au niveau de chaque événement**. Il constitue le **premier candidat** pour comparer Logistic Regression et DistilBERT.

Les priorités techniques sont :

1. Utiliser **le label d'origine**, pas le champ `Level`.
2. Mesurer principalement le F1, la précision et le rappel sur la classe anomalie.
3. Définir une séparation train/validation/test qui limite les fuites dues aux messages répétés.
4. Traiter les messages sans contenu et documenter ce choix.

Les statistiques détaillées ci-dessus sont les résultats de la fiche et des explorations remises par P2 ; elles restent à reproduire dans le pipeline partagé avant l'évaluation finale.

## 9. Références scientifiques

- Zhu, J., He, S., He, P., Liu, J., & Lyu, M. R. (2023). *Loghub: A Large Collection of System Log Datasets for AI-driven Log Analytics*. IEEE International Symposium on Software Reliability Engineering (ISSRE).
- Oliner, A., & Stearley, J. (2007). *What Supercomputers Say: A Study of Five System Logs*. IEEE/IFIP International Conference on Dependable Systems and Networks (DSN).

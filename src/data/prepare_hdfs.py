"""
prepare_hdfs.py — P1 (HDFS) — Phase 2

Transforme le log brut HDFS_v1 en un CSV au format commun du projet :
    source, text, label, group_id   (+ colonnes utiles en plus)

Une ligne du CSV = une session complète = tous les messages d'un même BlockId.

Conventions (à partager avec tout le groupe) :
    - text : messages de la session, dans l'ordre chronologique,
             séparés par " | " (espace, barre verticale, espace)
    - normalisation des messages :
          blk_-123456789        -> <BLK>
          10.250.19.102:54106   -> <IP>   (adresse IP avec ou sans port, avec ou sans "/" devant)
          tout autre nombre      -> <NUM>
    - label : 0 = Normal, 1 = Anomaly (d'après anomaly_label.csv)
    - group_id : le BlockId d'origine (ex. blk_-1608999687919862906)

Colonnes produites (conformes à docs/data_schema.md) :
    source, text, label, group_id, timestamp, label_original, n_events
    + text_raw (messages bruts, non normalisés) seulement avec l'option --text-raw

Le fichier brut n'est jamais modifié.

Utilisation :
    python prepare_hdfs.py \
        --log      data/raw/HDFS_v1/HDFS.log \
        --labels   data/raw/HDFS_v1/preprocessed/anomaly_label.csv \
        --traces   data/raw/HDFS_v1/preprocessed/Event_traces.csv \
        --output   data/processed/hdfs_prepared.csv

    --traces est facultatif : il sert seulement à vérifier que nos sessions
    ont le même nombre d'événements que celles de Loghub.
    --max-lines permet de faire un essai rapide sur le début du fichier.
    --text-raw ajoute la colonne text_raw (fichier beaucoup plus lourd).
    Si --output se termine par .csv.gz, le fichier est compressé automatiquement.
"""

import argparse
import re
import sys
import time
from collections import defaultdict

import pandas as pd

SEP = " | "
SOURCE = "HDFS"

BLK_RE = re.compile(r"blk_-?\d+")
IP_RE = re.compile(r"/?\b\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?\b")
NUM_RE = re.compile(r"\d+")


def normaliser(message: str) -> str:
    """Remplace les identifiants variables par des jetons communs."""
    message = BLK_RE.sub("<BLK>", message)
    message = IP_RE.sub("<IP>", message)
    message = NUM_RE.sub("<NUM>", message)
    return " ".join(message.split())  # espaces multiples -> un seul


def decouper_ligne(ligne: str):
    """
    Découpe une ligne brute :
    081109 203518 143 INFO dfs.DataNode$DataXceiver: Receiving block blk_-1608... src: ...
    -> (date, heure, contenu du message)
    """
    morceaux = ligne.rstrip("\n").split(" ", 5)
    if len(morceaux) < 6:
        return None
    date, heure, _pid, _niveau, _composant, contenu = morceaux
    return date, heure, contenu


def horodatage(date: str, heure: str) -> str:
    """081109 + 203518 -> 2008-11-09 20:35:18"""
    return f"20{date[0:2]}-{date[2:4]}-{date[4:6]} {heure[0:2]}:{heure[2:4]}:{heure[4:6]}"


def main():
    p = argparse.ArgumentParser(description="Préparation des sessions HDFS (P1)")
    p.add_argument("--log", required=True, help="chemin vers HDFS.log")
    p.add_argument("--labels", required=True, help="chemin vers anomaly_label.csv")
    p.add_argument("--traces", default=None, help="(facultatif) Event_traces.csv pour contrôle")
    p.add_argument("--output", required=True, help="CSV de sortie, ex. data/processed/hdfs_prepared.csv")
    p.add_argument("--max-lines", type=int, default=None, help="(essai) ne lire que N lignes")
    p.add_argument("--text-raw", action="store_true",
                   help="ajouter la colonne text_raw (messages non normalisés)")
    args = p.parse_args()

    t0 = time.time()

    # ------------------------------------------------------------------
    # 1. Lecture du log et regroupement des messages par BlockId
    # ------------------------------------------------------------------
    print("1. Lecture de", args.log)
    sessions = defaultdict(list)   # BlockId -> liste de messages normalisés
    bruts = defaultdict(list)      # BlockId -> messages bruts (seulement avec --text-raw)
    debut = {}                     # BlockId -> horodatage du premier message
    cache = {}                     # évite de stocker 11 millions de fois les mêmes textes
    n_lignes = n_sans_bloc = n_multi_blocs = n_illisibles = n_avec_barre = 0

    with open(args.log, encoding="utf-8", errors="replace") as f:
        for ligne in f:
            n_lignes += 1
            if args.max_lines and n_lignes > args.max_lines:
                n_lignes -= 1
                break
            if n_lignes % 1_000_000 == 0:
                print(f"   {n_lignes:,} lignes lues ({time.time() - t0:.0f} s)")

            parties = decouper_ligne(ligne)
            if parties is None:
                n_illisibles += 1
                continue
            date, heure, contenu = parties

            blocs = list(dict.fromkeys(BLK_RE.findall(contenu)))  # uniques, ordre conservé
            if not blocs:
                n_sans_bloc += 1
                continue
            if len(blocs) > 1:
                n_multi_blocs += 1
            if "|" in contenu:
                n_avec_barre += 1

            msg = normaliser(contenu).replace("|", "/")  # garantit que " | " reste un séparateur sûr
            msg = cache.setdefault(msg, msg)

            for b in blocs:
                sessions[b].append(msg)
                if args.text_raw:
                    bruts[b].append(contenu.replace("|", "/"))
                if b not in debut:
                    debut[b] = horodatage(date, heure)

    print(f"   Lignes lues            : {n_lignes:,}")
    print(f"   Lignes illisibles      : {n_illisibles:,}")
    print(f"   Lignes sans BlockId    : {n_sans_bloc:,}")
    print(f"   Lignes avec plusieurs BlockId (ajoutées à chaque session) : {n_multi_blocs:,}")
    print(f"   Lignes contenant '|'   : {n_avec_barre:,} (remplacé par '/')")
    print(f"   Sessions trouvées      : {len(sessions):,}")
    print(f"   Messages normalisés distincts : {len(cache):,}")

    # ------------------------------------------------------------------
    # 2. Association des labels (par session, jamais par ligne)
    # ------------------------------------------------------------------
    print("\n2. Lecture des labels", args.labels)
    labels = pd.read_csv(args.labels)
    attendu = {"BlockId", "Label"}
    if not attendu.issubset(labels.columns):
        sys.exit(f"ERREUR : colonnes attendues {attendu}, trouvées {list(labels.columns)}")
    conversion = {"Normal": 0, "Anomaly": 1}
    inconnus = set(labels["Label"].unique()) - set(conversion)
    if inconnus:
        sys.exit(f"ERREUR : labels inattendus {inconnus}")

    blocs_labels = set(labels["BlockId"])
    sans_label = [b for b in sessions if b not in blocs_labels]
    sans_log = blocs_labels - set(sessions)
    print(f"   Blocs dans le fichier de labels      : {len(labels):,}")
    print(f"   Sessions du log sans label (ignorées) : {len(sans_label):,}")
    print(f"   Blocs labellisés absents du log lu    : {len(sans_log):,}"
          + ("  (normal si --max-lines est utilisé)" if args.max_lines else ""))

    # ------------------------------------------------------------------
    # 3. Construction du tableau final (ordre du fichier de labels)
    # ------------------------------------------------------------------
    print("\n3. Construction du CSV")
    lignes = []
    for blk, lab in zip(labels["BlockId"], labels["Label"]):
        msgs = sessions.get(blk)
        if not msgs:
            continue
        ligne = {
            "source": SOURCE,
            "text": SEP.join(msgs),
            "label": conversion[lab],
            "group_id": blk,
            "timestamp": debut[blk],   # horodatage du premier message de la session
            "label_original": lab,
            "n_events": len(msgs),
        }
        if args.text_raw:
            ligne["text_raw"] = SEP.join(bruts[blk])
        lignes.append(ligne)
    colonnes = ["source", "text", "label", "group_id", "timestamp", "label_original", "n_events"]
    if args.text_raw:
        colonnes.append("text_raw")
    df = pd.DataFrame(lignes, columns=colonnes)

    # Contrôles demandés par data_schema.md
    assert (df["text"].str.len() > 0).all(), "ERREUR : text vide"
    assert df["group_id"].is_unique, "ERREUR : BlockId en double"

    # ------------------------------------------------------------------
    # 4. Contrôle facultatif avec Event_traces.csv (sessions de Loghub)
    # ------------------------------------------------------------------
    if args.traces:
        print("\n4. Contrôle avec", args.traces)
        tr = pd.read_csv(args.traces, usecols=["BlockId", "Label", "Features"])
        tr["n_loghub"] = tr["Features"].str.strip("[]").str.split(",").apply(len)
        m = df[["group_id", "label_original", "n_events"]].merge(
            tr[["BlockId", "Label", "n_loghub"]], left_on="group_id", right_on="BlockId")
        corresp = {"Normal": "Success", "Anomaly": "Fail"}
        ok_label = (m["label_original"].map(corresp) == m["Label"]).mean() * 100
        ok_long = (m["n_events"] == m["n_loghub"]).mean() * 100
        print(f"   Sessions comparées                    : {len(m):,}")
        print(f"   Labels identiques (Normal=Success)    : {ok_label:.2f} %")
        print(f"   Même nombre d'événements que Loghub   : {ok_long:.2f} %")
        if ok_long < 99:
            ecarts = m[m["n_events"] != m["n_loghub"]].head(5)
            print("   Exemples d'écarts :")
            print(ecarts[["group_id", "n_events", "n_loghub"]].to_string(index=False))

    # ------------------------------------------------------------------
    # 5. Export + résumé
    # ------------------------------------------------------------------
    df.to_csv(args.output, index=False)
    print("\n5. Résumé du fichier exporté :", args.output)
    print(f"   Sessions (lignes du CSV) : {len(df):,}")
    print("   Répartition des labels :")
    rep = df["label"].value_counts().sort_index()
    for k, v in rep.items():
        print(f"      {k} ({'normal' if k == 0 else 'anomalie'}) : {v:,} ({v / len(df) * 100:.2f} %)")
    print("   Nombre d'événements par session :")
    print("     ", df["n_events"].describe().round(1).to_dict())
    long_mots = df["text"].str.split().str.len()
    print(f"   Nombre de mots par session : médiane {long_mots.median():.0f}, max {long_mots.max():,}")
    print(f"   Sessions de plus de 512 mots : {(long_mots > 512).mean() * 100:.2f} %")
    print("   Colonnes :", list(df.columns))
    print(f"\nTerminé en {time.time() - t0:.0f} s.")


if __name__ == "__main__":
    main()


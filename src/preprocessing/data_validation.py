"""Contrôles initiaux des datasets préparés — projet Multi-Source Log AI.

Usage:
    python data_validation.py --demo
    python data_validation.py data/processed/bgl_2k_prepared.csv

Ce script NE supprime aucune ligne et NE crée pas de split train/test.
"""

import argparse
from pathlib import Path
import pandas as pd

REQUIRED = ("source", "text", "label", "group_id")
SOURCES = {"BGL", "HDFS", "Apache", "OpenSSH"}
LABELED = {"BGL", "HDFS"}


def validate(df: pd.DataFrame) -> bool:
    """Affiche les contrôles et retourne True en l'absence d'erreur bloquante."""
    print(f"\nLignes analysées : {len(df):,}")
    missing_columns = [name for name in REQUIRED if name not in df.columns]
    if missing_columns:
        print(f"❌ Colonnes obligatoires absentes : {missing_columns}")
        return False

    normalized = df[list(REQUIRED)].copy()
    for name in REQUIRED:
        normalized[name] = normalized[name].astype("string").fillna("").str.strip()

    print("✅ Colonnes obligatoires présentes")
    print("\nRépartition des sources :")
    print(normalized["source"].value_counts(dropna=False).to_string())

    invalid_source = ~normalized["source"].isin(SOURCES)
    empty_text = normalized["text"].eq("")
    invalid_label = ~normalized["label"].isin(("", "0", "1"))
    missing_supervised_label = normalized["source"].isin(LABELED) & normalized["label"].eq("")

    print("\nContrôles de qualité :")
    print(f"- Sources inconnues/vides         : {invalid_source.sum():,}")
    print(f"- Textes vides                   : {empty_text.sum():,}")
    print(f"- Labels invalides               : {invalid_label.sum():,}")
    print(f"- Labels manquants BGL/HDFS      : {missing_supervised_label.sum():,}")
    print(f"- group_id manquants             : {normalized['group_id'].eq('').sum():,} (autorisé selon la source)")

    duplicate_rows = normalized.duplicated(keep=False).sum()
    print(f"- Lignes identiques (4 colonnes) : {duplicate_rows:,} (à examiner, pas à supprimer automatiquement)")

    hdfs = normalized[normalized["source"].eq("HDFS")]
    missing_hdfs_group = hdfs["group_id"].eq("").sum()
    duplicated_hdfs_group = hdfs.loc[hdfs["group_id"].ne(""), "group_id"].duplicated(keep=False).sum()
    if len(hdfs):
        print(f"- HDFS sans BlockId              : {missing_hdfs_group:,}")
        print(f"- HDFS BlockId répétés           : {duplicated_hdfs_group:,} (une ligne attendue par session)")

    errors = (invalid_source.sum() + empty_text.sum() + invalid_label.sum()
              + missing_supervised_label.sum() + missing_hdfs_group + duplicated_hdfs_group)
    print("\n" + ("✅ Validation de structure OK" if errors == 0 else "❌ Validation : erreurs à corriger"))
    return errors == 0


def main():
    parser = argparse.ArgumentParser(description="Valider un CSV préparé du projet Log AI")
    parser.add_argument("csv", nargs="?", help="Chemin du fichier CSV préparé")
    parser.add_argument("--demo", action="store_true", help="Tester sur trois lignes fictives")
    args = parser.parse_args()

    if args.demo:
        df = pd.DataFrame([
            {"source": "BGL", "text": "data TLB error interrupt", "label": "1", "group_id": ""},
            {"source": "HDFS", "text": "E1 E3 E6", "label": "0", "group_id": "blk_001"},
            {"source": "Apache", "text": "worker initialized", "label": "", "group_id": ""},
        ])
        print("Test avec des données FICTIVES (pas un résultat expérimental).")
    elif args.csv:
        path = Path(args.csv)
        if not path.is_file():
            parser.error(f"Fichier introuvable : {path}")
        df = pd.read_csv(path, dtype="string", keep_default_na=False)
        print(f"Fichier : {path}")
    else:
        parser.error("Indique le chemin d'un CSV ou utilise --demo")

    raise SystemExit(0 if validate(df) else 1)


if __name__ == "__main__":
    main()

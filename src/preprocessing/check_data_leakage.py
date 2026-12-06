#!/usr/bin/env python3
"""Contrôles P5 après séparation train/validation/test (BGL ou HDFS).

Exemple :
 python check_data_leakage.py --source BGL \
   --train data/processed/splits/bgl/bgl_train.csv \
   --validation data/processed/splits/bgl/bgl_validation.csv \
   --test data/processed/splits/bgl/bgl_test.csv

Les textes identiques entre ensembles sont signalés, sans être assimilés
automatiquement à une fuite : les templates de logs sont naturellement répétés.
Code retour 1 = erreur structurelle / fuite certaine d'identifiant ou d'ordre.
"""
import argparse
import sys
from pathlib import Path
import pandas as pd

PAIRS = (("train", "validation"), ("train", "test"), ("validation", "test"))


def load(path, source):
    df = pd.read_csv(path, dtype="string", keep_default_na=False)
    required = {"source", "text", "label", "group_id"}
    if source == "BGL":
        required.add("timestamp")
    missing = sorted(required - set(df.columns))
    if missing:
        raise ValueError(f"{path}: colonnes manquantes : {', '.join(missing)}")
    if df.empty:
        raise ValueError(f"{path}: ensemble vide")
    for col in ("source", "text", "label", "group_id"):
        df[col] = df[col].str.strip()
    if not df["source"].str.upper().eq(source).all():
        raise ValueError(f"{path}: mauvaise source")
    if df["text"].eq("").any() or not df["label"].isin(["0", "1"]).all():
        raise ValueError(f"{path}: textes vides ou labels invalides")
    if source == "BGL":
        df["timestamp"] = pd.to_numeric(df["timestamp"], errors="coerce")
        if df["timestamp"].isna().any():
            raise ValueError(f"{path}: timestamps invalides")
    elif df["group_id"].eq("").any():
        raise ValueError(f"{path}: HDFS exige un BlockId pour chaque session")
    return df


def inspect(source, parts):
    errors, warnings = [], []
    print(f"\n=== Audit des splits : {source} ===")
    for name, df in parts.items():
        positives = int(df["label"].eq("1").sum())
        print(f"{name:10s} : {len(df):5d} lignes | anomalies : {positives} ({positives/len(df):.1%})")
        if df["label"].nunique() < 2:
            warnings.append(f"{name}: une seule classe présente (métriques à interpréter avec prudence)")
        if source == "HDFS" and df["group_id"].duplicated().any():
            errors.append(f"{name}: BlockId répétés à l'intérieur de l'ensemble")

    for a, b in PAIRS:
        x, y = parts[a], parts[b]
        shared = set(x["text"]) & set(y["text"])
        if shared:
            warnings.append(f"{a}/{b}: {len(shared)} textes normalisés communs ; examiner le risque de mémorisation")
        if source == "HDFS":
            common_blocks = set(x["group_id"]) & set(y["group_id"])
            if common_blocks:
                errors.append(f"{a}/{b}: {len(common_blocks)} BlockId présents dans les deux ensembles")
        else:
            common_timestamps = set(x["timestamp"]) & set(y["timestamp"])
            if common_timestamps:
                errors.append(f"{a}/{b}: {len(common_timestamps)} timestamps identiques entre ensembles")
            # Le numéro de ligne BGL, si disponible, identifie chaque ligne brute.
            if "line_id" in x.columns and "line_id" in y.columns:
                ids = set(x["line_id"].astype(str)) & set(y["line_id"].astype(str))
                if ids:
                    errors.append(f"{a}/{b}: {len(ids)} identifiants line_id communs")

    if source == "BGL":
        if not (parts["train"]["timestamp"].max() < parts["validation"]["timestamp"].min()
                and parts["validation"]["timestamp"].max() < parts["test"]["timestamp"].min()):
            errors.append("L'ordre chronologique train < validation < test n'est pas respecté")
        # Dates (group_id) peuvent se chevaucher malgré des timestamps distincts :
        # c'est une information à auditer, pas une fuite certaine.
        for a, b in PAIRS:
            dates_a = set(parts[a]["group_id"]) - {""}
            dates_b = set(parts[b]["group_id"]) - {""}
            overlap = dates_a & dates_b
            if overlap:
                warnings.append(f"{a}/{b}: {len(overlap)} dates group_id communes (dates ≠ sessions)")

    print("\nAvertissements :")
    if warnings:
        for w in warnings:
            print("  ⚠", w)
    else:
        print("  Aucun avertissement dans les contrôles implémentés")
    print("\nErreurs bloquantes :")
    if errors:
        for e in errors:
            print("  ❌", e)
        print("\nRésultat : ÉCHEC — corriger avant l'entraînement")
    else:
        print("  Aucune erreur bloquante détectée")
        print("\nRésultat : contrôles automatisés réussis ; revue des avertissements nécessaire")
    print("NOTE : cet audit ne garantit pas l'absence de toute fuite de données.")
    return not errors


def main():
    parser = argparse.ArgumentParser(description="P5 — audit des fuites entre train/validation/test")
    parser.add_argument("--source", required=True, choices=["BGL", "HDFS"])
    parser.add_argument("--train", required=True, type=Path)
    parser.add_argument("--validation", required=True, type=Path)
    parser.add_argument("--test", required=True, type=Path)
    args = parser.parse_args()
    try:
        parts = {name: load(getattr(args, name), args.source)
                 for name in ("train", "validation", "test")}
        ok = inspect(args.source, parts)
    except (ValueError, OSError, pd.errors.ParserError) as exc:
        print(f"❌ Erreur : {exc}", file=sys.stderr)
        sys.exit(1)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

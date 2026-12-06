"""Séparation des datasets supervisés (BGL et HDFS) — Multi-Source Log AI.

BGL : séparation chronologique, sans répartir un même timestamp dans
       plusieurs ensembles. Les répétitions de messages sont signalées.
HDFS: séparation stratifiée par session (une ligne par BlockId).

Exemples :
    python split_data.py --demo
    python split_data.py bgl_2k_prepared.csv --source BGL --outdir splits/bgl
    python split_data.py hdfs_prepared.csv --source HDFS --outdir splits/hdfs

Ne jamais utiliser cette version pour Apache/OpenSSH sans labels fiables.
"""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

SEED = 42


def check_input(df: pd.DataFrame, source: str) -> pd.DataFrame:
    required = {"source", "text", "label", "group_id"}
    if source == "BGL":
        required.add("timestamp")
    missing = sorted(required.difference(df.columns))
    if missing:
        raise ValueError(f"Colonnes manquantes : {missing}")
    if len(df) < 10:
        raise ValueError("Le dataset contient moins de 10 lignes ; split non fiable.")
    df = df.copy()
    for col in ("source", "text", "label", "group_id"):
        df[col] = df[col].astype("string").fillna("").str.strip()
    if not df["source"].str.upper().eq(source).all():
        raise ValueError(f"Le CSV doit contenir uniquement la source {source}.")
    if df["text"].eq("").any():
        raise ValueError("Textes vides détectés. Corriger avant de séparer.")
    if not df["label"].isin(["0", "1"]).all():
        raise ValueError("Labels absents/invalides : seuls 0 et 1 sont autorisés.")
    if source == "HDFS":
        if df["group_id"].eq("").any():
            raise ValueError("HDFS : chaque session doit avoir un BlockId.")
        if df["group_id"].duplicated().any():
            raise ValueError("HDFS : plusieurs lignes partagent un BlockId. Une ligne par session est attendue.")
    else:
        df["timestamp"] = pd.to_numeric(df["timestamp"], errors="coerce")
        if df["timestamp"].isna().any():
            raise ValueError("BGL : timestamps manquants ou non numériques. Vérifier le format avant le split.")
        if df["timestamp"].nunique() < 3:
            raise ValueError("BGL : au moins 3 timestamps distincts sont nécessaires.")
    return df


def split_bgl(df: pd.DataFrame):
    """Découpage temporel 70/15/15, sans couper un timestamp identique."""
    ordered = df.sort_values("timestamp", kind="mergesort").reset_index(drop=True)
    sizes = ordered.groupby("timestamp", sort=True).size()
    cum = sizes.cumsum().to_numpy()
    n_groups = len(sizes)
    n = len(ordered)

    # Choisir les limites temporelles les plus proches des ratios visés,
    # tout en réservant au moins un groupe de timestamps à chaque ensemble.
    i = int(np.argmin(np.abs(cum[: n_groups - 2] - 0.70 * n)) + 1)
    possible_j = np.arange(i + 1, n_groups)
    j = int(possible_j[np.argmin(np.abs(cum[possible_j - 1] - 0.85 * n))])
    cut1, cut2 = sizes.index[i], sizes.index[j]
    train = ordered.loc[ordered["timestamp"] < cut1].copy()
    val = ordered.loc[(ordered["timestamp"] >= cut1) & (ordered["timestamp"] < cut2)].copy()
    test = ordered.loc[ordered["timestamp"] >= cut2].copy()
    assert all(len(part) for part in (train, val, test))
    assert max(train["timestamp"]) < min(val["timestamp"])
    assert max(val["timestamp"]) < min(test["timestamp"])
    return train, val, test


def split_hdfs(df: pd.DataFrame, seed: int):
    """Découpage stratifié par sessions uniques 70/15/15."""
    try:
        train, remainder = train_test_split(
            df, test_size=0.30, random_state=seed, stratify=df["label"]
        )
        val, test = train_test_split(
            remainder, test_size=0.50, random_state=seed,
            stratify=remainder["label"]
        )
    except ValueError as exc:
        raise ValueError(
            "Impossible de stratifier les sessions HDFS : vérifier le nombre de "
            "sessions par classe ou utiliser un échantillon plus large. " + str(exc)
        ) from exc
    a, b, c = (set(part["group_id"]) for part in (train, val, test))
    assert not (a & b or a & c or b & c), "Fuite de BlockId entre ensembles"
    return train, val, test


def report(parts, source: str):
    print(f"\nSource : {source} | séparation demandée ~70/15/15")
    total = sum(len(part) for part in parts)
    for name, part in zip(("train", "validation", "test"), parts):
        n_anomaly = int(part["label"].eq("1").sum())
        print(f"  {name:10s} : {len(part):6d} lignes ({len(part)/total:5.1%}), "
              f"anomalies {n_anomaly:5d} ({n_anomaly/len(part):5.1%})")
        if part["label"].nunique() < 2:
            print(f"    ATTENTION : une seule classe dans {name}. Évaluation impossible pour l'autre classe.")
    text_sets = [set(part["text"]) for part in parts]
    n_common = len((text_sets[0] & text_sets[1]) | (text_sets[0] & text_sets[2]) | (text_sets[1] & text_sets[2]))
    print(f"  Textes strictement identiques présents dans plusieurs ensembles : {n_common}")
    if n_common:
        print("  À analyser : ce chevauchement peut refléter des templates récurrents ; "
              "il ne prouve pas, à lui seul, une fuite d'information.")


def run(df, source: str, outdir: Path, seed: int = SEED):
    df = check_input(df, source)
    parts = split_bgl(df) if source == "BGL" else split_hdfs(df, seed)
    assert sum(len(x) for x in parts) == len(df), "Lignes perdues pendant le split"
    report(parts, source)
    outdir.mkdir(parents=True, exist_ok=True)
    for name, part in zip(("train", "validation", "test"), parts):
        path = outdir / f"{source.lower()}_{name}.csv"
        part.to_csv(path, index=False)
        print(f"  Enregistré : {path}")
    print("✅ Split terminé ; vérifier les avertissements avant entraînement.")
    return parts


def demo():
    # Jeu FICTIF : 120 événements BGL sur 12 timestamps, et 200 sessions HDFS.
    bgl = pd.DataFrame([
        {"source": "BGL", "text": f"message type {i % 8}",
         "label": str(int(i % 9 == 0)), "group_id": "",
         "timestamp": 1700000000 + i // 10}
        for i in range(120)
    ])
    hdfs = pd.DataFrame([
        {"source": "HDFS", "text": f"E1 E{i % 7} E3",
         "label": str(int(i % 10 == 0)), "group_id": f"blk_{i:05d}"}
        for i in range(200)
    ])
    with TemporaryDirectory() as temp:
        print("=== DÉMONSTRATION SUR DONNÉES FICTIVES — BGL ===")
        run(bgl, "BGL", Path(temp) / "bgl")
        print("\n=== DÉMONSTRATION SUR DONNÉES FICTIVES — HDFS ===")
        run(hdfs, "HDFS", Path(temp) / "hdfs")
    print("\n✅ Démonstration réussie. Aucune donnée réelle utilisée.")


def main():
    parser = argparse.ArgumentParser(description="Séparer BGL/HDFS en train/validation/test")
    parser.add_argument("csv", nargs="?", help="CSV préparé")
    parser.add_argument("--source", choices=("BGL", "HDFS"), help="Source du CSV")
    parser.add_argument("--outdir", default="data/processed/splits", help="Dossier de sortie")
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--demo", action="store_true", help="Test autonome sur données fictives")
    args = parser.parse_args()
    if args.demo:
        demo()
        return
    if not args.csv or not args.source:
        parser.error("Fournir un CSV et --source BGL ou --source HDFS, ou utiliser --demo")
    path = Path(args.csv)
    if not path.is_file():
        parser.error(f"Fichier introuvable : {path}")
    df = pd.read_csv(path, dtype="string", keep_default_na=False)
    run(df, args.source, Path(args.outdir), args.seed)


if __name__ == "__main__":
    main()

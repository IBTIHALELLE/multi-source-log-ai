
from pathlib import Path
import pandas as pd
from sklearn.model_selection import train_test_split

BASE = Path("data/processed/splits")
OUT = Path("data/processed/colab")
OUT.mkdir(parents=True, exist_ok=True)

def echantillon(path, nombre):
    df = pd.read_csv(
        path,
        usecols=["source", "text", "label"]
    )

    # Conserver les proportions normal / anomalie
    selection, _ = train_test_split(
        df,
        train_size=nombre,
        stratify=df["label"],
        random_state=42
    )
    return selection

for split, nombre in [
    ("train", 12000),
    ("validation", 2000)
]:
    bgl = echantillon(
        BASE / "bgl_600k" / f"bgl_{split}.csv",
        nombre
    )

    hdfs = echantillon(
        BASE / "hdfs" / f"hdfs_{split}.csv",
        nombre
    )

    data = pd.concat(
        [bgl, hdfs],
        ignore_index=True
    ).sample(frac=1, random_state=42)

    fichier = OUT / f"{split}_multisource.csv"
    data.to_csv(fichier, index=False)

    print(f"\n{fichier}")
    print(data.groupby(["source", "label"]).size())
    print("Total :", len(data))

print("\nPreparation terminee.")

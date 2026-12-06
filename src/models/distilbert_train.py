"""
P4 - Modèle principal : fine-tuning de DistilBERT pour la détection d'anomalies (normal / anomalie).

Entrée : les splits validés par P5 (format commun source, text, label, group_id)
    <split_dir>/train.csv, <split_dir>/validation.csv, <split_dir>/test.csv
Sortie (<out_dir>) :
    best_model/          modèle + tokenizer (meilleur F1 sur la validation)
    metrics.json         métriques validation + test, temps d'entraînement / d'inférence
    test_predictions.csv prédictions sur le test (pour la matrice de confusion, l'analyse d'erreurs)
    history.csv          loss et F1 de validation à chaque époque

Le test n'est utilisé qu'une seule fois, à la fin, avec le meilleur modèle choisi sur la validation.

Exemple (Kaggle / Colab avec GPU) :
    python distilbert_train.py --split_dir data/processed/splits/bgl --out_dir models/distilbert_bgl
HDFS (une ligne = une session, textes plus longs) : ajouter --max_len 512
"""

import argparse
import json
import random
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score, precision_score,
                             recall_score, roc_auc_score)
from torch.utils.data import DataLoader, Dataset
from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup


def set_seed(seed):
    """Reproductibilité (exigence du cahier des charges)."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def load_split(path, max_samples=None, seed=42):
    """Lit un split au format commun et garde les lignes annotées (label 0/1)."""
    df = pd.read_csv(path, dtype={"group_id": str}, keep_default_na=False, na_values=[""])
    missing = [c for c in ["source", "text", "label"] if c not in df.columns]
    if missing:
        raise ValueError(f"{path} : colonnes manquantes {missing}")
    df = df.dropna(subset=["label"])
    df = df[df["text"].astype(str).str.strip() != ""]
    df["label"] = df["label"].astype(int)
    if max_samples and len(df) > max_samples:   # sous-échantillon stratifié (essais rapides)
        df = df.groupby("label", group_keys=False).apply(
            lambda g: g.sample(max(1, int(max_samples * len(g) / len(df))), random_state=seed))
    return df.reset_index(drop=True)


class LogDataset(Dataset):
    def __init__(self, texts, labels, tokenizer, max_len):
        self.enc = tokenizer(list(texts), truncation=True, max_length=max_len, padding=False)
        self.labels = list(labels)

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, i):
        item = {k: v[i] for k, v in self.enc.items()}
        item["labels"] = self.labels[i]
        return item


def make_collate(tokenizer):
    def collate(batch):
        labels = torch.tensor([b.pop("labels") for b in batch])
        out = tokenizer.pad(batch, return_tensors="pt")   # padding dynamique (plus rapide)
        out["labels"] = labels
        return out
    return collate


@torch.no_grad()
def predict_loader(model, loader, device):
    """Renvoie (labels vrais, probabilité d'anomalie, durée en secondes)."""
    model.eval()
    ys, probs = [], []
    t0 = time.time()
    for batch in loader:
        batch = {k: v.to(device) for k, v in batch.items()}
        y = batch.pop("labels")
        with torch.autocast(device_type=device.type, enabled=device.type == "cuda"):
            logits = model(**batch).logits
        probs.append(torch.softmax(logits.float(), dim=-1)[:, 1].cpu().numpy())
        ys.append(y.cpu().numpy())
    return np.concatenate(ys), np.concatenate(probs), time.time() - t0


def compute_metrics(y, prob, threshold=0.5):
    pred = (prob >= threshold).astype(int)
    m = {
        "accuracy": accuracy_score(y, pred),
        "precision": precision_score(y, pred, zero_division=0),
        "recall": recall_score(y, pred, zero_division=0),
        "f1": f1_score(y, pred, zero_division=0),
        "f1_weighted": f1_score(y, pred, average="weighted", zero_division=0),
        "confusion_matrix": confusion_matrix(y, pred, labels=[0, 1]).tolist(),
        "n": int(len(y)),
        "n_anomalies": int(y.sum()),
    }
    m["roc_auc"] = roc_auc_score(y, prob) if len(set(y)) == 2 else None
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in m.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split_dir", required=True)
    ap.add_argument("--out_dir", required=True)
    ap.add_argument("--model_name", default="distilbert-base-uncased")
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--batch_size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--max_len", type=int, default=128)
    ap.add_argument("--max_train_samples", type=int, default=None, help="pour un essai rapide")
    ap.add_argument("--no_class_weights", action="store_true")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    set_seed(args.seed)
    split_dir, out_dir = Path(args.split_dir), Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Appareil : {device}")

    train = load_split(split_dir / "train.csv", args.max_train_samples, args.seed)
    val = load_split(split_dir / "validation.csv")
    test = load_split(split_dir / "test.csv")
    for name, d in [("train", train), ("validation", val), ("test", test)]:
        print(f"{name:<10} {len(d):>8} lignes, {d['label'].mean():.2%} d'anomalies")

    tokenizer = AutoTokenizer.from_pretrained(args.model_name)
    model = AutoModelForSequenceClassification.from_pretrained(
        args.model_name, num_labels=2, id2label={0: "normal", 1: "anomalie"},
        label2id={"normal": 0, "anomalie": 1}).to(device)

    collate = make_collate(tokenizer)
    mk = lambda d, shuffle: DataLoader(LogDataset(d["text"].astype(str), d["label"], tokenizer, args.max_len),
                                       batch_size=args.batch_size, shuffle=shuffle, collate_fn=collate)
    train_loader, val_loader, test_loader = mk(train, True), mk(val, False), mk(test, False)

    # Déséquilibre des classes : pondération inverse à la fréquence
    counts = np.bincount(train["label"], minlength=2)
    weights = None if args.no_class_weights else torch.tensor(
        len(train) / (2 * np.maximum(counts, 1)), dtype=torch.float, device=device)
    print(f"Poids des classes : {None if weights is None else weights.tolist()}")
    loss_fn = torch.nn.CrossEntropyLoss(weight=weights)

    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    total_steps = len(train_loader) * args.epochs
    scheduler = get_linear_schedule_with_warmup(optimizer, int(0.1 * total_steps), total_steps)
    scaler = torch.amp.GradScaler(enabled=device.type == "cuda")

    best_f1, history = -1.0, []
    t_train = time.time()
    for epoch in range(1, args.epochs + 1):
        model.train()
        running = 0.0
        for step, batch in enumerate(train_loader, 1):
            batch = {k: v.to(device) for k, v in batch.items()}
            y = batch.pop("labels")
            with torch.autocast(device_type=device.type, enabled=device.type == "cuda"):
                loss = loss_fn(model(**batch).logits.float(), y)
            optimizer.zero_grad()
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(optimizer)
            scaler.update()
            scheduler.step()
            running += loss.item()
            if step % 200 == 0:
                print(f"  époque {epoch} - étape {step}/{len(train_loader)} - loss {running / step:.4f}")

        yv, pv, _ = predict_loader(model, val_loader, device)
        mv = compute_metrics(yv, pv)
        history.append({"epoch": epoch, "train_loss": round(running / len(train_loader), 4), **{
            f"val_{k}": mv[k] for k in ["precision", "recall", "f1", "roc_auc"]}})
        print(f"Époque {epoch} : loss {history[-1]['train_loss']} | validation F1 {mv['f1']} "
              f"(P {mv['precision']}, R {mv['recall']})")
        if mv["f1"] > best_f1:   # on garde le meilleur modèle selon la validation
            best_f1 = mv["f1"]
            model.save_pretrained(out_dir / "best_model")
            tokenizer.save_pretrained(out_dir / "best_model")
            print("  -> meilleur modèle sauvegardé")
    train_time = time.time() - t_train

    # Évaluation finale : meilleur modèle, validation puis test (une seule fois)
    model = AutoModelForSequenceClassification.from_pretrained(out_dir / "best_model").to(device)
    yv, pv, _ = predict_loader(model, val_loader, device)
    yt, pt, infer_time = predict_loader(model, test_loader, device)
    metrics = {
        "model": args.model_name, "source": str(train["source"].iloc[0]), "args": vars(args),
        "validation": compute_metrics(yv, pv), "test": compute_metrics(yt, pt),
        "train_time_s": round(train_time, 1),
        "inference_time_ms_per_log": round(1000 * infer_time / max(len(yt), 1), 3),
    }
    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False))
    pd.DataFrame(history).to_csv(out_dir / "history.csv", index=False)
    test.assign(prob_anomalie=pt.round(4), prediction=(pt >= 0.5).astype(int)).to_csv(
        out_dir / "test_predictions.csv", index=False)

    print("\n=== Résultats (meilleur modèle) ===")
    for split in ["validation", "test"]:
        m = metrics[split]
        print(f"{split:<10} F1 {m['f1']}  précision {m['precision']}  rappel {m['recall']}  "
              f"AUC {m['roc_auc']}  matrice {m['confusion_matrix']}")
    print(f"Entraînement : {metrics['train_time_s']} s | inférence : "
          f"{metrics['inference_time_ms_per_log']} ms/log -> {out_dir}")


if __name__ == "__main__":
    main()

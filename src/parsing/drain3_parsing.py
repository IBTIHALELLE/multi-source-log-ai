"""
P4 - Parsing : extraction des templates de logs avec Drain3 (fonction F3).

Ce script :
  1. lit un fichier de logs brut et sépare l'en-tête (date, niveau, ...) du message (Content),
  2. extrait les templates avec Drain3 (avec masquage des IP, nombres, block_id, ...),
  3. compare les templates trouvés avec les templates de référence de Loghub
     (fichiers *_structured.csv) : Grouping Accuracy, Template Accuracy, nb de templates,
  4. teste plusieurs valeurs de sim_th et depth et garde la meilleure configuration,
  5. sauvegarde pour chaque source : <source>_parsed.csv (log + template_id + template)
     et un tableau récapitulatif drain3_comparison.csv.

Deux modes :
  compare : évalue Drain3 sur les échantillons Loghub 2k (avec templates de référence)
      python drain3_parsing.py compare --data_dir data --out_dir results
  apply   : ajoute les templates à un CSV préparé au format commun
            (source, text, label, group_id -- voir docs/data_schema.md)
      python drain3_parsing.py apply --input bgl_prepared.csv --output bgl_parsed.csv
      # HDFS (une ligne = une session) : indiquer le séparateur entre événements
      python drain3_parsing.py apply --input hdfs_prepared.csv --output hdfs_parsed.csv --event_sep " | "
  splits  : version sans fuite pour l'entraînement (splits de P5)
            apprend les templates sur train.csv, puis match() seul sur validation.csv / test.csv
      python drain3_parsing.py splits --split_dir data/processed/splits/bgl --out_dir data/processed/parsed/bgl
      python drain3_parsing.py splits --split_dir data/processed/splits/hdfs --out_dir data/processed/parsed/hdfs --event_sep " | "

Colonnes ajoutées (les colonnes existantes sont conservées) :
  - logs événement  : template_id, template
  - logs session    : template_sequence (ids séparés par des espaces), n_events
Les template_id sont préfixés par la source (ex : BGL_T12) pour éviter les collisions
quand les datasets sont fusionnés.
"""

import argparse
import re
import time
from pathlib import Path

import pandas as pd
from drain3 import TemplateMiner
from drain3.masking import MaskingInstruction
from drain3.template_miner_config import TemplateMinerConfig

SEED = 42  # Drain3 est déterministe, la graine est notée pour la reproductibilité

# Formats d'en-tête de chaque source (mêmes formats que le benchmark Loghub)
LOG_FORMATS = {
    "HDFS": "<Date> <Time> <Pid> <Level> <Component>: <Content>",
    "BGL": "<Label> <Timestamp> <Date> <Node> <Time> <NodeRepeat> <Type> <Component> <Level> <Content>",
    "Apache": r"\[<Time>\] \[<Level>\] <Content>",
    "OpenSSH": r"<Date> <Day> <Time> <Component> sshd\[<Pid>\]: <Content>",
}

# Masquage : les valeurs variables sont remplacées par un token avant le parsing
MASKS = [
    MaskingInstruction(r"blk_-?\d+", "BLK"),                                   # block_id HDFS
    MaskingInstruction(r"((?<=[^A-Za-z0-9])|^)(\d{1,3}\.){3}\d{1,3}(:\d+)?((?=[^A-Za-z0-9])|$)", "IP"),
    MaskingInstruction(r"((?<=[^A-Za-z0-9])|^)0x[a-fA-F0-9]+((?=[^A-Za-z0-9])|$)", "HEX"),
    MaskingInstruction(r"((?<=[^A-Za-z0-9])|^)([\-\+]?\d+(\.\d+)?)((?=[^A-Za-z0-9])|$)", "NUM"),
]


def format_to_regex(log_format):
    """Transforme '<Date> <Time> <Content>' en regex avec groupes nommés."""
    headers, regex = [], ""
    for part in re.split(r"(<[^<>]+>)", log_format):
        if part.startswith("<") and part.endswith(">"):
            name = part.strip("<>")
            headers.append(name)
            regex += f"(?P<{name}>.*?)" if name != "Content" else "(?P<Content>.*)"
        else:
            regex += re.sub(r" +", r"\\s+", part)
    return headers, re.compile("^" + regex + "$")


def load_raw_logs(path, log_format):
    """Lit le fichier brut et renvoie un DataFrame (LineId, colonnes d'en-tête, Content)."""
    headers, regex = format_to_regex(log_format)
    rows, n_bad = [], 0
    with open(path, encoding="utf-8", errors="ignore") as f:
        for i, line in enumerate(f, start=1):
            m = regex.match(line.strip())
            if m:
                rows.append({"LineId": i, **{h: m.group(h) for h in headers}})
            else:
                n_bad += 1
    if n_bad:
        print(f"  {n_bad} lignes ignorées (format non reconnu)")
    return pd.DataFrame(rows)


def build_miner(sim_th, depth):
    cfg = TemplateMinerConfig()
    cfg.drain_sim_th = sim_th
    cfg.drain_depth = depth
    cfg.masking_instructions = MASKS
    cfg.mask_prefix, cfg.mask_suffix = "<", ">"
    cfg.parametrize_numeric_tokens = True
    return TemplateMiner(config=cfg)


def run_drain(contents, sim_th, depth):
    """Applique Drain3 ligne par ligne. Renvoie (cluster_ids, templates, durée)."""
    miner = build_miner(sim_th, depth)
    t0 = time.time()
    ids = [miner.add_log_message(c)["cluster_id"] for c in contents]
    duration = time.time() - t0
    # template final de chaque cluster (après que tous les logs ont été vus)
    final = {c.cluster_id: c.get_template() for c in miner.drain.clusters}
    return ids, [final[i] for i in ids], duration, miner


def normalize_template(t):
    """Remplace tous les masques (<NUM>, <IP>, <*>...) par <*> pour comparer à Loghub."""
    t = re.sub(r"<[A-Z*]+>", "<*>", t)
    # un token qui contient une variable (ex : blk_<*>, <*>:<*>, /<*>) devient <*>
    tokens = ["<*>" if "<*>" in tok else tok for tok in t.split()]
    out = []
    for tok in tokens:                      # fusionne les <*> consécutifs
        if not (tok == "<*>" and out and out[-1] == "<*>"):
            out.append(tok)
    return " ".join(out)


def grouping_accuracy(gt_ids, pred_ids):
    """GA (Zhu et al., 2019) : une ligne est correcte si son groupe prédit contient
    exactement les mêmes lignes que son groupe de référence."""
    df = pd.DataFrame({"gt": gt_ids, "pred": pred_ids})
    gt_sizes = df["gt"].value_counts()
    correct = 0
    for _, grp in df.groupby("pred"):
        gts = grp["gt"].unique()
        if len(gts) == 1 and gt_sizes[gts[0]] == len(grp):
            correct += len(grp)
    return correct / len(df)


def template_accuracy(gt_templates, pred_templates):
    """Part des lignes dont le template prédit est identique au template de référence."""
    ok = sum(normalize_template(g) == normalize_template(p) for g, p in zip(gt_templates, pred_templates))
    return ok / len(gt_templates)


def evaluate_source(name, data_dir, out_dir, grid):
    print(f"\n=== {name} ===")
    logs = load_raw_logs(data_dir / f"{name}_2k.log", LOG_FORMATS[name])
    gt_path = data_dir / f"{name}_2k.log_structured.csv"
    gt = pd.read_csv(gt_path)[["LineId", "EventId", "EventTemplate"]] if gt_path.exists() else None
    if gt is not None:
        logs = logs.merge(gt, on="LineId", how="inner")

    results = []
    for sim_th in grid["sim_th"]:
        for depth in grid["depth"]:
            ids, tpls, dur, _ = run_drain(logs["Content"].tolist(), sim_th, depth)
            r = {"source": name, "sim_th": sim_th, "depth": depth,
                 "n_logs": len(logs), "n_templates_drain3": len(set(ids)),
                 "time_s": round(dur, 3)}
            if gt is not None:
                r["n_templates_ref"] = logs["EventId"].nunique()
                r["grouping_accuracy"] = round(grouping_accuracy(logs["EventId"], ids), 4)
                r["template_accuracy"] = round(template_accuracy(logs["EventTemplate"], tpls), 4)
            results.append(r)
            print({k: v for k, v in r.items() if k != "source"})

    res = pd.DataFrame(results)
    best = res.sort_values(["grouping_accuracy", "template_accuracy"], ascending=False).iloc[0] \
        if gt is not None else res.iloc[0]

    # Sauvegarde du parsing avec la meilleure configuration
    ids, tpls, _, miner = run_drain(logs["Content"].tolist(), best["sim_th"], int(best["depth"]))
    logs["template_id"] = [f"{name}_T{i}" for i in ids]
    logs["template"] = tpls
    to_common_schema(name, logs).to_csv(out_dir / f"{name.lower()}_parsed.csv", index=False)
    templates = (logs.groupby(["template_id", "template"]).size()
                 .reset_index(name="count").sort_values("count", ascending=False))
    templates.to_csv(out_dir / f"{name.lower()}_templates.csv", index=False)
    print(f"  Meilleure config : sim_th={best['sim_th']}, depth={int(best['depth'])}")
    return res, best


SCHEMA = ["source", "text", "label", "group_id"]
BEST_PARAMS = {  # meilleures valeurs trouvées par le mode compare
    "HDFS": (0.4, 4), "BGL": (0.4, 5), "Apache": (0.4, 4), "OpenSSH": (0.7, 5),
}


def to_common_schema(name, logs):
    """Échantillons 2k -> format commun (une ligne = un événement)."""
    out = pd.DataFrame({"source": name, "text": logs["Content"]})
    if name == "BGL":   # '-' = normal, toute autre valeur = alerte (label d'origine Loghub)
        out["label"] = (logs["Label"] != "-").astype(int)
        out["label_original"] = logs["Label"]
    else:               # HDFS : label par session (anomaly_label.csv) ; Apache/OpenSSH : non annotés
        out["label"] = pd.NA
    blk = logs["Content"].str.extract(r"(blk_-?\d+)")[0] if name == "HDFS" else None
    out["group_id"] = blk if blk is not None else pd.NA
    out["template_id"] = logs["template_id"]
    out["template"] = logs["template"]
    return out


def check_schema(df, path):
    missing = [c for c in SCHEMA if c not in df.columns]
    if missing:
        raise ValueError(f"{path} : colonnes manquantes {missing} (format commun : {SCHEMA})")


def apply_to_prepared(input_path, output_path, event_sep=None, sim_th=None, depth=None):
    """Ajoute les templates Drain3 à un CSV préparé au format commun."""
    df = pd.read_csv(input_path, dtype={"group_id": str}, keep_default_na=False, na_values=[""])
    check_schema(df, input_path)
    sources = df["source"].dropna().unique()
    out_parts = []
    for src_name in sources:
        part = df[df["source"] == src_name].copy()
        th, dp = BEST_PARAMS.get(src_name, (0.5, 4))
        th, dp = sim_th or th, depth or dp
        miner = build_miner(th, dp)
        texts = part["text"].fillna("").astype(str)
        t0 = time.time()
        if event_sep:   # une ligne = une session -> on parse chaque événement
            seqs = []
            for t in texts:
                events = [e.strip() for e in t.split(event_sep) if e.strip()]
                seqs.append([miner.add_log_message(e)["cluster_id"] for e in events])
            part["template_sequence"] = [" ".join(f"{src_name}_T{i}" for i in s) for s in seqs]
            part["n_events"] = [len(s) for s in seqs]
        else:           # une ligne = un événement
            ids = [miner.add_log_message(t)["cluster_id"] for t in texts]
            final = {c.cluster_id: c.get_template() for c in miner.drain.clusters}
            part["template_id"] = [f"{src_name}_T{i}" for i in ids]
            part["template"] = [final[i] for i in ids]
        print(f"{src_name}: {len(part)} lignes, {len(miner.drain.clusters)} templates, "
              f"sim_th={th}, depth={dp}, {time.time() - t0:.1f}s")
        out_parts.append(part)
        # liste des templates de la source (utile pour le rapport)
        tpl = pd.DataFrame([(f"{src_name}_T{c.cluster_id}", c.get_template(), c.size)
                            for c in miner.drain.clusters], columns=["template_id", "template", "count"])
        tpl.sort_values("count", ascending=False).to_csv(
            Path(output_path).with_name(f"{src_name.lower()}_templates.csv"), index=False)
    pd.concat(out_parts).to_csv(output_path, index=False)
    print(f"-> {output_path}")


UNKNOWN_ID = "UNK"  # template jamais vu pendant l'entraînement


def _parse_texts(miner, texts, src_name, event_sep, learn):
    """learn=True : add_log_message (apprend/maj les templates) -- train uniquement.
    learn=False : match() seul, les templates ne sont pas modifiés -- validation/test."""
    def one(msg):
        if learn:
            return f"{src_name}_T{miner.add_log_message(msg)['cluster_id']}"
        c = miner.match(msg, full_search_strategy="fallback")
        return f"{src_name}_T{c.cluster_id}" if c else f"{src_name}_{UNKNOWN_ID}"

    if event_sep:   # une ligne = une session
        seqs = [[one(e.strip()) for e in t.split(event_sep) if e.strip()] for t in texts]
        return {"template_sequence": [" ".join(s) for s in seqs], "n_events": [len(s) for s in seqs]}
    return {"template_id": [one(t) for t in texts]}


def apply_to_splits(split_dir, out_dir, event_sep=None, sim_th=None, depth=None):
    """Drain3 sans fuite : apprend les templates sur train.csv, puis match() seul
    sur validation.csv et test.csv. Écrit les 3 fichiers avec les colonnes ajoutées."""
    split_dir, out_dir = Path(split_dir), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    read = lambda p: pd.read_csv(p, dtype={"group_id": str}, keep_default_na=False, na_values=[""])
    train = read(split_dir / "train.csv")
    check_schema(train, split_dir / "train.csv")
    src_name = str(train["source"].dropna().iloc[0])
    th, dp = BEST_PARAMS.get(src_name, (0.5, 4))
    miner = build_miner(sim_th or th, depth or dp)

    # 1) apprentissage sur le train
    cols = _parse_texts(miner, train["text"].fillna("").astype(str), src_name, event_sep, learn=True)
    # 2) templates figés : on ré-associe aussi le train aux templates finaux
    frozen = {f"{src_name}_T{c.cluster_id}": c.get_template() for c in miner.drain.clusters}
    n_tpl = len(frozen)
    print(f"{src_name}: {n_tpl} templates appris sur train ({len(train)} lignes)")

    for split in ["train", "validation", "test"]:
        path = split_dir / f"{split}.csv"
        if not path.exists():
            print(f"  {split}.csv absent, ignoré")
            continue
        df = train if split == "train" else read(path)
        check_schema(df, path)
        if split != "train":
            cols = _parse_texts(miner, df["text"].fillna("").astype(str), src_name, event_sep, learn=False)
        for k, v in cols.items():
            df[k] = v
        if "template_id" in df:
            df["template"] = df["template_id"].map(frozen).fillna("<UNKNOWN>")
            unk = (df["template_id"].str.endswith(UNKNOWN_ID)).mean()
        else:
            ids = " ".join(df["template_sequence"]).split()
            unk = sum(i.endswith(UNKNOWN_ID) for i in ids) / max(len(ids), 1)
        df.to_csv(out_dir / f"{split}.csv", index=False)
        print(f"  {split}: {len(df)} lignes, {unk:.2%} d'événements inconnus -> {out_dir / f'{split}.csv'}")

    assert len(miner.drain.clusters) == n_tpl, "les templates ont changé pendant validation/test"
    pd.DataFrame(sorted(frozen.items()), columns=["template_id", "template"]).to_csv(
        out_dir / "templates_train.csv", index=False)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="mode", required=True)
    c = sub.add_parser("compare", help="évaluer Drain3 sur les échantillons Loghub 2k")
    c.add_argument("--data_dir", default="data")
    c.add_argument("--out_dir", default="results")
    c.add_argument("--sources", nargs="+", default=list(LOG_FORMATS))
    a = sub.add_parser("apply", help="ajouter les templates à un CSV préparé (format commun)")
    a.add_argument("--input", required=True)
    a.add_argument("--output", required=True)
    a.add_argument("--event_sep", default=None, help="séparateur d'événements si une ligne = une session (HDFS)")
    a.add_argument("--sim_th", type=float, default=None)
    a.add_argument("--depth", type=int, default=None)
    s = sub.add_parser("splits", help="Drain3 sans fuite : apprend sur train, match sur validation/test")
    s.add_argument("--split_dir", required=True, help="dossier contenant train.csv, validation.csv, test.csv")
    s.add_argument("--out_dir", required=True)
    s.add_argument("--event_sep", default=None, help="séparateur d'événements si une ligne = une session (HDFS)")
    s.add_argument("--sim_th", type=float, default=None)
    s.add_argument("--depth", type=int, default=None)
    args = ap.parse_args()

    if args.mode == "splits":
        apply_to_splits(args.split_dir, args.out_dir, args.event_sep, args.sim_th, args.depth)
        return
    if args.mode == "apply":
        apply_to_prepared(args.input, args.output, args.event_sep, args.sim_th, args.depth)
        return

    data_dir, out_dir = Path(args.data_dir), Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    grid = {"sim_th": [0.4, 0.5, 0.6, 0.7], "depth": [4, 5]}
    all_res, bests = [], []
    for name in args.sources:
        res, best = evaluate_source(name, data_dir, out_dir, grid)
        all_res.append(res)
        bests.append(best)

    pd.concat(all_res).to_csv(out_dir / "drain3_grid_search.csv", index=False)
    summary = pd.DataFrame(bests)
    summary.to_csv(out_dir / "drain3_comparison.csv", index=False)
    print("\n=== Récapitulatif (meilleure config par source) ===")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Pipeline BGL (Phase 2, P2) : logs bruts -> dataset préparé."""
import argparse, csv, random, re
from collections import Counter

# ===================== ÉTAPE 1 : CHARGER =====================
def lire_lignes(chemin, limite=None):
    """Lit le fichier ligne par ligne (sans tout charger en mémoire)."""
    with open(chemin, encoding="utf-8", errors="replace") as f:
        for numero, ligne in enumerate(f, start=1):
            if limite and numero > limite:
                break
            yield numero, ligne.rstrip("\n")


# ===================== ÉTAPE 2 : EXTRAIRE LES CHAMPS =====================
CHAMPS = ["label_original", "timestamp", "date", "node", "time",
          "node_repeat", "type", "component", "level", "content"]

def extraire_champs(ligne):
    """Découpe une ligne en 10 champs. Retourne (dictionnaire, statut)."""
    morceaux = ligne.split(None, 9)          # 10 morceaux maximum
    if len(morceaux) < 9:
        return None, "malformee"
    if len(morceaux) == 9:                   # il manque le message (Content)
        return None, "message_vide"
    return dict(zip(CHAMPS, morceaux)), "ok"


# ===================== ÉTAPE 3 : NORMALISER LES MESSAGES =====================
# L'ordre des règles compte : on remplace d'abord les motifs les plus précis.
RE_IP    = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?\b")                 # 172.16.96.116:33569
RE_NODE  = re.compile(r"\bR\d{2}-M\d-N[0-9A-F]+(?:-[A-Z]:J\d{2}-U\d{2})?\b")   # R02-M1-N0-C:J12-U11
RE_PATH  = re.compile(r"(?<![\w<>])/[\w.\-+@=/]*[\w.\-+@=]")                   # /p/gb1/stella/RAPTOR/2183
RE_HEX0X = re.compile(r"\b0x[0-9a-fA-F]+\b")                                   # 0x18e33e80
RE_HEX8  = re.compile(r"\b(?=[0-9a-fA-F]*\d)[0-9a-fA-F]{8}\b")                 # 003a9260
RE_NUM   = re.compile(r"\b\d+\b")                                              # 458720
RE_SPACE = re.compile(r"\s+")

def normaliser(message):
    t = RE_IP.sub("<IP>", message)
    t = RE_NODE.sub("<NODE>", t)
    t = RE_PATH.sub("<PATH>", t)
    t = RE_HEX0X.sub("<HEX>", t)
    t = RE_HEX8.sub("<HEX>", t)
    t = RE_NUM.sub("<NUM>", t)
    return RE_SPACE.sub(" ", t).strip()


# ===================== ÉTAPE 4 : CONVERTIR LES LABELS =====================
RE_LABEL_OK = re.compile(r"^(-|[A-Z]+)$")

def convertir_label(label_original):
    """'-' -> 0 (normal) ; type d'alerte (KERNDTLB...) -> 1 ; autre -> None (rejeté)."""
    if label_original == "-":
        return 0
    if RE_LABEL_OK.match(label_original):
        return 1
    return None


# ===================== ÉTAPE 5 : EXPORTER =====================
COLONNES = ["source", "text", "label", "group_id",
            "label_original", "component", "level", "timestamp", "line_id", "text_raw"]

def preparer(entree, sortie, frac=1.0, graine=42):
    hasard = random.Random(graine)
    stats = Counter()
    labels, niveaux, types = Counter(), Counter(), Counter()
    textes = {}                                   # texte normalisé -> [nb normaux, nb anomalies]
    with open(sortie, "w", encoding="utf-8", newline="") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(COLONNES)
        for numero, ligne in lire_lignes(entree):
            stats["lues"] += 1
            c, statut = extraire_champs(ligne)
            if statut != "ok":
                stats[statut] += 1
                continue
            y = convertir_label(c["label_original"])
            if y is None:
                stats["label_inattendu"] += 1
                continue
            texte = normaliser(c["content"])
            stats["valides"] += 1
            labels[y] += 1
            niveaux[(c["level"], y)] += 1
            if y == 1:
                types[c["label_original"]] += 1
            n = textes.setdefault(texte, [0, 0]); n[y] += 1
            if frac < 1.0 and hasard.random() > frac:
                continue
            w.writerow(["BGL", texte, y, c["date"], c["label_original"], c["component"],
                        c["level"], c["timestamp"], numero, c["content"]])
            stats["exportees"] += 1
    rapport(stats, labels, niveaux, types, textes, sortie, frac)

def rapport(stats, labels, niveaux, types, textes, sortie, frac):
    v = max(stats["valides"], 1)
    print("=== Chargement ===")
    print("Lignes lues             :", stats["lues"])
    print("Messages vides (exclus) :", stats["message_vide"])
    print("Malformées (exclues)    :", stats["malformee"])
    print("Labels inattendus       :", stats["label_inattendu"])
    print("Lignes valides          :", stats["valides"])
    print("\n=== Labels ===")
    print(f"normal   : {labels[0]} ({100*labels[0]/v:.2f} %)")
    print(f"anomalie : {labels[1]} ({100*labels[1]/v:.2f} %)")
    print("Types d'alerte distincts :", len(types))
    print("Level x label :")
    for lv in sorted({l for l, _ in niveaux}):
        print(f"  {lv:8s} normal={niveaux[(lv,0)]:>9}  anomalie={niveaux[(lv,1)]:>9}")
    conflits = [t for t, n in textes.items() if n[0] and n[1]]
    lignes_conf = sum(sum(textes[t]) for t in conflits)
    print("\n=== Normalisation ===")
    print("Messages distincts (normalisés) :", len(textes))
    print(f"Textes avec les DEUX labels     : {len(conflits)} (concernent {lignes_conf} lignes, {100*lignes_conf/v:.2f} %)")
    print("\n=== Export ===")
    print(f"Fichier : {sortie} | lignes exportées : {stats['exportees']} (frac={frac})")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Prépare le dataset BGL")
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--frac", type=float, default=1.0, help="fraction de lignes exportées (1.0 = tout)")
    a = ap.parse_args()
    preparer(a.input, a.output, a.frac)

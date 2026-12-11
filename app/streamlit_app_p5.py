
from pathlib import Path

import pandas as pd
import streamlit as st
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

st.set_page_config(
    page_title="Analyse IA des logs multi-sources",
    layout="wide"
)

MODEL_PATH = (
    Path(__file__).resolve().parents[1]
    / "models"
    / "distilbert_multisource_v2"
)

COLONNES = ["source", "text", "label", "group_id"]


@st.cache_resource
def charger_modele():
    tokenizer = AutoTokenizer.from_pretrained(
        str(MODEL_PATH),
        local_files_only=True
    )

    model = AutoModelForSequenceClassification.from_pretrained(
        str(MODEL_PATH),
        local_files_only=True
    )

    model.to("cpu")
    model.eval()
    return tokenizer, model


def predire(textes, batch_size=8):
    tokenizer, model = charger_modele()

    predictions = []
    probabilites = []

    for debut in range(0, len(textes), batch_size):
        lot = textes[debut:debut + batch_size]

        entrees = tokenizer(
            lot,
            padding=True,
            truncation=True,
            max_length=512,
            return_tensors="pt"
        )

        with torch.inference_mode():
            sorties = model(**entrees)
            proba = torch.softmax(sorties.logits, dim=-1)[:, 1]

        probabilites.extend(proba.cpu().tolist())
        predictions.extend((proba >= 0.5).int().cpu().tolist())

    return predictions, probabilites


st.title("Analyse automatisée des logs multi-sources")
st.caption("Classification des logs par intelligence artificielle — DistilBERT V2")

fichier = st.sidebar.file_uploader(
    "Importer un CSV préparé",
    type=["csv"]
)

if fichier is None:
    st.info("Importe un dataset BGL, HDFS, Apache ou OpenSSH.")
    st.stop()

df = pd.read_csv(fichier)

manquantes = [c for c in COLONNES if c not in df.columns]

if manquantes:
    st.error(f"Colonnes manquantes : {manquantes}")
    st.stop()

df = df.dropna(subset=["source", "text"]).copy()
df["source"] = df["source"].astype(str).str.strip()

sources = sorted(df["source"].unique())
choix = st.sidebar.selectbox("Source", sources)

recherche = st.sidebar.text_input("Rechercher dans les logs")

nombre = st.sidebar.slider(
    "Nombre de logs à analyser",
    min_value=1,
    max_value=100,
    value=20
)

base = df[df["source"] == choix]
vue = base

if recherche:
    vue = vue[
        vue["text"].astype(str).str.contains(
            recherche,
            case=False,
            regex=False,
            na=False
        )
    ]

c1, c2, c3 = st.columns(3)

c1.metric("Logs disponibles", f"{len(base):,}")
c2.metric("Logs affichés", f"{len(vue):,}")
c3.metric("Labels renseignés", int(vue["label"].notna().sum()))

st.subheader("Exploration des logs")
st.dataframe(vue.head(1000), use_container_width=True)

st.subheader("Statistiques")

col1, col2 = st.columns(2)

with col1:
    st.write("Messages les plus fréquents")
    st.bar_chart(vue["text"].value_counts().head(10))

with col2:
    if "level" in vue.columns and vue["level"].notna().any():
        st.write("Répartition par niveau")
        st.bar_chart(vue["level"].value_counts())
    else:
        st.metric("Messages distincts", f"{vue['text'].nunique():,}")

st.subheader("Détection d'anomalies par DistilBERT")

if choix in ["Apache", "OpenSSH"]:
    st.warning(
        "Cette source ne possède pas de labels vérifiés. "
        "Les prédictions sont exploratoires et leur fiabilité "
        "n'a pas été évaluée."
    )
else:
    st.info(
        "Le modèle a été entraîné sur BGL et HDFS. "
        "Les résultats restent à confirmer sur le jeu de test final."
    )

st.caption(
    "Les sessions HDFS dépassant 512 tokens sont tronquées. "
    "La probabilité affichée n'est pas une mesure de fiabilité calibrée."
)

if st.button("Lancer la prédiction IA", type="primary"):
    echantillon = vue.head(nombre).copy()

    if echantillon.empty:
        st.warning("Aucun log disponible pour la prédiction.")
    else:
        with st.spinner("Analyse des logs avec DistilBERT..."):
            try:
                predictions, probabilites = predire(
                    echantillon["text"].astype(str).tolist()
                )

                echantillon["prediction"] = predictions
                echantillon["score_anomalie"] = probabilites
                echantillon["classe_predite"] = echantillon[
                    "prediction"
                ].map({0: "Normal", 1: "Anomalie"})

                p1, p2 = st.columns(2)

                p1.metric(
                    "Anomalies prédites",
                    int((echantillon["prediction"] == 1).sum())
                )

                p2.metric(
                    "Logs normaux prédits",
                    int((echantillon["prediction"] == 0).sum())
                )

                st.dataframe(
                    echantillon[
                        ["source", "text", "classe_predite", "score_anomalie"]
                    ],
                    use_container_width=True
                )

                st.download_button(
                    "Télécharger les prédictions CSV",
                    data=echantillon.to_csv(index=False).encode("utf-8"),
                    file_name="predictions_distilbert.csv",
                    mime="text/csv"
                )

            except Exception as e:
                st.error(f"Erreur lors de la prédiction : {e}")

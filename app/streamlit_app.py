import pandas as pd
import streamlit as st

COLONNES = ["source", "text", "label", "group_id"]

st.set_page_config(page_title="Analyse de logs multi-sources", layout="wide")
st.title("Analyse de logs multi-sources")


@st.cache_data
def charger(fichier):
    return pd.read_csv(fichier)


fichier = st.sidebar.file_uploader("Importer un CSV prepare", type="csv")
if fichier is None:
    st.info("Importe un CSV au format source, text, label, group_id.")
    st.stop()

df = charger(fichier)
manquantes = [c for c in COLONNES if c not in df.columns]
if manquantes:
    st.error(f"Colonnes manquantes : {manquantes}")
    st.stop()

sources = sorted(df["source"].dropna().unique())
choix = st.sidebar.selectbox("Source", sources)
recherche = st.sidebar.text_input("Filtrer le texte (contient)")

vue = df[df["source"] == choix]
if recherche:
    vue = vue[vue["text"].astype(str).str.contains(recherche, case=False, regex=False)]

c1, c2, c3 = st.columns(3)
c1.metric("Lignes (source)", f"{len(df[df['source'] == choix]):,}")
c2.metric("Lignes affichees", f"{len(vue):,}")
c3.metric("Labels renseignes", int(vue["label"].notna().sum()))

st.subheader("Logs")
st.dataframe(vue.head(1000), use_container_width=True)

st.subheader("Statistiques")
st.write("Messages les plus frequents")
st.bar_chart(vue["text"].value_counts().head(10))

st.subheader("Predictions")
st.warning("Aucun modele connecte pour le moment. Les predictions seront ajoutees par P5.")

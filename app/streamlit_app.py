import numpy as np
import pandas as pd
import streamlit as st

COLONNES = ["source", "text", "label", "group_id"]


def predire(textes):
    """A remplacer par P5 : doit renvoyer une liste de 0 (normal) ou 1 (anomalie)."""
    return None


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
simule = st.sidebar.checkbox("Afficher des predictions SIMULEES (demo)")

base = df[df["source"] == choix]
vue = base
if recherche:
    vue = vue[vue["text"].astype(str).str.contains(recherche, case=False, regex=False)]

c1, c2, c3 = st.columns(3)
c1.metric("Lignes (source)", f"{len(base):,}")
c2.metric("Lignes affichees", f"{len(vue):,}")
c3.metric("Labels renseignes", int(vue["label"].notna().sum()))

st.subheader("Logs")
st.dataframe(vue.head(1000), use_container_width=True)

st.subheader("Statistiques")
g1, g2 = st.columns(2)
with g1:
    st.write("Messages les plus frequents")
    st.bar_chart(vue["text"].value_counts().head(10))
with g2:
    if "level" in vue.columns and vue["level"].notna().any():
        st.write("Repartition par niveau")
        st.bar_chart(vue["level"].value_counts())
    else:
        st.write("Nombre de messages differents")
        st.metric("Messages uniques", f"{vue['text'].nunique():,}")

st.subheader("Predictions")
if "prediction" in vue.columns:
    st.success("Colonne 'prediction' trouvee dans le CSV.")
    echantillon = vue.head(1000).copy()
elif simule:
    st.warning("PREDICTIONS SIMULEES : aleatoires, sans aucun modele. A ne pas interpreter.")
    echantillon = vue.head(1000).copy()
    rng = np.random.default_rng(0)
    echantillon["prediction"] = rng.integers(0, 2, len(echantillon))
else:
    resultat = predire(vue.head(1000)["text"].tolist())
    if resultat is None:
        st.warning("Aucun modele connecte pour le moment. Les predictions seront ajoutees par P5.")
        st.stop()
    echantillon = vue.head(1000).copy()
    echantillon["prediction"] = resultat

p1, p2 = st.columns(2)
p1.metric("Predits anomalie (1)", int((echantillon["prediction"] == 1).sum()))
p2.metric("Predits normal (0)", int((echantillon["prediction"] == 0).sum()))
st.dataframe(echantillon[["text", "prediction"]], use_container_width=True)

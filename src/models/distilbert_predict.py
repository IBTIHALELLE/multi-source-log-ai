"""
P4 - Fonction predict() réutilisable (application Streamlit de P3 / intégration P5).

Utilisation :
    from distilbert_predict import LogClassifier
    clf = LogClassifier("models/distilbert_bgl/best_model")
    clf.predict(["instruction cache parity error corrected", "data TLB error interrupt"])
    # -> [{'text': ..., 'label': 0, 'label_name': 'normal', 'prob_anomalie': 0.01}, ...]

    # ou sur un DataFrame (colonne text) :
    df = clf.predict_df(df)   # ajoute les colonnes prediction et prob_anomalie

Dans Streamlit, charger le modèle une seule fois :
    @st.cache_resource
    def get_clf():
        return LogClassifier("models/distilbert_bgl/best_model")
"""

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer


class LogClassifier:
    def __init__(self, model_dir, device=None, max_len=128, threshold=0.5):
        self.device = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
        self.tokenizer = AutoTokenizer.from_pretrained(model_dir)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_dir).to(self.device).eval()
        self.max_len, self.threshold = max_len, threshold

    @torch.no_grad()
    def predict_proba(self, texts, batch_size=64):
        """Probabilité d'anomalie pour chaque texte."""
        if isinstance(texts, str):
            texts = [texts]
        probs = []
        for i in range(0, len(texts), batch_size):
            enc = self.tokenizer([str(t) for t in texts[i:i + batch_size]], truncation=True,
                                 max_length=self.max_len, padding=True, return_tensors="pt").to(self.device)
            probs += torch.softmax(self.model(**enc).logits.float(), dim=-1)[:, 1].cpu().tolist()
        return probs

    def predict(self, texts, batch_size=64):
        if isinstance(texts, str):
            texts = [texts]
        out = []
        for t, p in zip(texts, self.predict_proba(texts, batch_size)):
            label = int(p >= self.threshold)
            out.append({"text": t, "label": label, "label_name": "anomalie" if label else "normal",
                        "prob_anomalie": round(p, 4)})
        return out

    def predict_df(self, df, text_col="text"):
        probs = self.predict_proba(df[text_col].astype(str).tolist())
        df = df.copy()
        df["prob_anomalie"] = [round(p, 4) for p in probs]
        df["prediction"] = (df["prob_anomalie"] >= self.threshold).astype(int)
        return df


def predict(texts, model_dir="models/distilbert_bgl/best_model"):
    """Raccourci : predict("un log") ou predict([...])."""
    return LogClassifier(model_dir).predict(texts)


if __name__ == "__main__":
    import sys
    clf = LogClassifier(sys.argv[1])
    for r in clf.predict(sys.argv[2:] or ["instruction cache parity error corrected"]):
        print(r)

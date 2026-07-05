import numpy as np
from typing import Tuple

class IndoBERTClassifierEngine:
    def __init__(self):
        self.categories = ["Food & Drink", "Transportasi", "Belanja", "Tagihan", "Hiburan", "Kesehatan", "Lainnya"]

    def predict_category(self, clean_text: str) -> Tuple[str, float]:
        text = clean_text.lower()
        scores = np.array([0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1])

        if any(w in text for w in ["makan", "bakso", "kopi", "starbucks", "lunch"]):
            scores[0] += 0.85
        if any(w in text for w in ["parkir", "ojek", "bensin", "grab", "gojek"]):
            scores[1] += 0.80
        if any(w in text for w in ["beli", "sepatu", "baju", "kaos"]):
            scores[2] += 0.75
        if any(w in text for w in ["listrik", "air", "internet", "wifi", "pulsa"]):
            scores[3] += 0.90
        if any(w in text for w in ["game", "film", "bioskop", "nonton", "konser"]):
            scores[4] += 0.75
        if any(w in text for w in ["obat", "vitamin", "dokter", "klinik"]):
            scores[5] += 0.85

        exp_scores = np.exp(scores - np.max(scores))
        probabilities = exp_scores / exp_scores.sum()
        max_idx = np.argmax(probabilities)
        
        return self.categories[max_idx], float(probabilities[max_idx])

classifier_engine = IndoBERTClassifierEngine()
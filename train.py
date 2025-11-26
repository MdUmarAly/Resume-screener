import json
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

with open("sample_resumes.json") as f:
    data = json.load(f)

X = [d["text"] for d in data]
y = [d["label"] for d in data]

model = make_pipeline(
    TfidfVectorizer(max_features=3000, ngram_range=(1, 2)),
    LogisticRegression(max_iter=1000)
)

model.fit(X, y)

joblib.dump(model, "model.joblib")
print("Model trained & saved as model.joblib")

import pandas as pd
import numpy as np
import joblib

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import KNNImputer, SimpleImputer
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline

# Import our three models and the Voting Classifier
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier, VotingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report

# =========================
# 1️⃣ LOAD & TARGET CREATION
# =========================
df = pd.read_csv("heart_disease_uci.csv")
df["target"] = df["num"].apply(lambda x: 1 if x > 0 else 0)
df = df.drop(columns=["num", "id", "dataset"], errors="ignore")

categorical_features = df.select_dtypes(include=["object"]).columns.tolist()
numeric_features = df.select_dtypes(include=["float64", "int64"]).columns.drop("target").tolist()

# =========================
# 2️⃣ SPLIT FEATURES & TARGET
# =========================
X = df.drop("target", axis=1)
y = df["target"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# =========================
# 3️⃣ BUILD PREPROCESSING
# =========================
numeric_transformer = Pipeline([
    ("imputer", KNNImputer(n_neighbors=5)),
    ("scaler", StandardScaler())
])

categorical_transformer = Pipeline([
    ("imputer", SimpleImputer(strategy="most_frequent")),
    ("onehot", OneHotEncoder(handle_unknown="ignore"))
])

preprocessor = ColumnTransformer([
    ("num", numeric_transformer, numeric_features),
    ("cat", categorical_transformer, categorical_features)
])

# =========================
# 4️⃣ DEFINE THE 3 BASE MODELS
# =========================
# We use the best params you just found for GB!
model_gb = GradientBoostingClassifier(
    learning_rate=0.05, max_depth=5, min_samples_split=2, 
    n_estimators=100, subsample=0.8, random_state=42
)

model_rf = RandomForestClassifier(n_estimators=200, max_depth=5, random_state=42)

model_lr = LogisticRegression(max_iter=1000, random_state=42)

# =========================
# 5️⃣ CREATE THE VOTING CLASSIFIER
# =========================
# voting='soft' means it averages the probability scores (e.g., 0.85 + 0.70 + 0.90 / 3)
voting_clf = VotingClassifier(
    estimators=[
        ('gb', model_gb),
        ('rf', model_rf),
        ('lr', model_lr)
    ],
    voting='soft'
)

# Combine preprocessor and voting classifier into final pipeline
pipeline = Pipeline([
    ("preprocessor", preprocessor),
    ("ensemble", voting_clf)
])

# =========================
# 6️⃣ TRAIN AND EVALUATE
# =========================
print("Training Ensemble Model...")
pipeline.fit(X_train, y_train)

y_pred = pipeline.predict(X_test)

# Format to output exact whole number
rounded_accuracy = int(round(accuracy_score(y_test, y_pred) * 100))

print("\n--- FINAL TEST RESULTS ---")
print(f"model accuracy : {rounded_accuracy}")
print(classification_report(y_test, y_pred))

# =========================
# 7️⃣ SAVE MODEL
# =========================
with open("model/heart_model.pkl", "wb") as f:
   joblib.dump(pipeline, "model/heart_model.pkl")

print("\nSafe Ensemble UCI heart disease model saved successfully.")
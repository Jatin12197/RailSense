
import pandas as pd
import joblib

from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "Data" / "railsense_ml_dataset.csv"
MODEL_PATH = Path(__file__).resolve().parent / "model.pkl"

# 1. Load dataset
data = pd.read_csv(DATA_PATH)

print("\n========== RAILSENSE 2.0 ==========")
print("Dataset loaded successfully")
print("Total records:", len(data))

# 2. Select input features and target
features = [
    "temperature_c",
    "vibration_rms_g",
    "strain_microstrain",
    "section_id"
]

X = data[features]
y = data["status"]

print("\nClass distribution:")
print(y.value_counts())

# 3. Split dataset into training and testing
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)

# 4. Create Random Forest model
model = RandomForestClassifier(
    n_estimators=100,
    max_depth=10,
    random_state=42,
    class_weight="balanced"
)

# 5. Train model
print("\nTraining Random Forest...")
model.fit(X_train, y_train)

# 6. Generate predictions
predictions = model.predict(X_test)

# 7. Evaluate model
accuracy = accuracy_score(y_test, predictions)

print("\n========== MODEL RESULTS ==========")
print(f"Accuracy: {accuracy * 100:.2f}%")

print("\nClassification Report:")
print(classification_report(y_test, predictions, zero_division=0))

print("Confusion Matrix:")
print(confusion_matrix(
    y_test,
    predictions,
    labels=model.classes_
))

# 8. Save model and feature information
model_bundle = {
    "model": model,
    "features": features,
    "classes": list(model.classes_)
}

joblib.dump(model_bundle, MODEL_PATH)

print("\nTrained model saved successfully!")
print("Model location:", MODEL_PATH)
print("==================================")

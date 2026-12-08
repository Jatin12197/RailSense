
import joblib
import pandas as pd

# Load the trained Random Forest model
model = joblib.load("model.pkl")

# Sample railway sensor readings
test_data = pd.DataFrame([{
    "temperature_c": 35.11,
    "vibration_rms_g": 0.101,
    "strain_microstrain": 185.3,
    "latitude": 16.5062,
    "longitude": 80.648
}])

# Predict railway track condition
prediction = model.predict(test_data)

print("RailSense 2.0 - Prediction Test")
print("--------------------------------")
print("Predicted Condition:", prediction[0])

# Display class probabilities if supported
if hasattr(model, "predict_proba"):
    probabilities = model.predict_proba(test_data)[0]

    print("\nPrediction Confidence:")
    for label, probability in zip(model.classes_, probabilities):
        print(f"{label}: {probability * 100:.2f}%")


from pathlib import Path
from datetime import datetime

import joblib
import pandas as pd

from fastapi import FastAPI
from pydantic import BaseModel

from database import create_table, save_prediction, get_prediction_count

MODEL_PATH = Path(__file__).resolve().parent / "model.pkl"

bundle = joblib.load(MODEL_PATH)

model = bundle["model"]
features = bundle["features"]

app = FastAPI(title="RailSense 2.0 ML API")

create_table()


class SensorData(BaseModel):
    temperature_c: float
    vibration_rms_g: float
    strain_microstrain: float
    section_id: int
    timestamp: str = ""


@app.get("/")
def home():
    return {
        "project": "RailSense 2.0",
        "status": "API running",
        "model": "Random Forest"
    }


@app.post("/predict")
def predict(data: SensorData):

    input_data = pd.DataFrame(
        [[
            data.temperature_c,
            data.vibration_rms_g,
            data.strain_microstrain,
            data.section_id
        ]],
        columns=features
    )

    prediction = str(model.predict(input_data)[0])

    probabilities = model.predict_proba(input_data)[0]
    confidence = float(max(probabilities) * 100)

    alert = prediction != "Normal"

    timestamp = data.timestamp or datetime.now().isoformat(
        timespec="seconds"
    )

    record_id = save_prediction(
        timestamp,
        data.section_id,
        data.temperature_c,
        data.vibration_rms_g,
        data.strain_microstrain,
        prediction,
        confidence,
        alert
    )

    return {
        "record_id": record_id,
        "section_id": data.section_id,
        "prediction": prediction,
        "confidence": round(confidence, 2),
        "maintenance_alert": alert
    }


@app.get("/summary")
def summary():

    return {
        "total_predictions": get_prediction_count()
    }


# Project Title

A brief description of what this project does and who it's for

# 🚆 RailSense
### Machine Learning-Based Railway Track Monitoring and Predictive Maintenance

RailSense is a Machine Learning-based railway track monitoring prototype designed to identify potential track abnormalities using sensor data.

The system uses a Random Forest classifier to analyse railway sensor readings and classify track conditions into **Normal, Warning, and Anomaly**. It generates maintenance alerts and displays the results through an interactive dashboard.

Additionally, iFogSim is used to simulate and compare Edge and Cloud computing architectures based on application-loop latency and network usage.
## Features
## ✨ Features

- **Machine Learning Prediction:** Random Forest classifier for railway track condition classification.
- **Three Condition Classes:** Normal, Warning, and Anomaly.
- **Sensor Data Analysis:** Uses temperature, vibration RMS, strain, and GPS information.
- **REST API:** FastAPI-based prediction service.
- **Database Management:** SQLite for storing sensor readings, predictions, and maintenance alerts.
- **Interactive Dashboard:** Streamlit dashboard for monitoring railway sections and alert statuses.
- **Maintenance Alerts:** Generates alerts for Warning and Anomaly predictions.
- **Edge vs Cloud Evaluation:** iFogSim simulation to compare application-loop latency and network usage.

## Technologies Used
## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core development and ML implementation |
| Scikit-learn | Random Forest classification |
| Pandas & NumPy | Data processing |
| FastAPI | Backend prediction API |
| Streamlit | Interactive dashboard |
| SQLite | Database management |
| Java | iFogSim simulation and API client |
| iFogSim | Edge and Cloud performance simulation |
| Joblib | Saving and loading the trained model |
## System Architecture
## 🏗️ System Architecture

### Python Machine Learning Pipeline

1. Railway sensor data is provided as input.
2. The trained Random Forest model analyses the sensor readings.
3. FastAPI receives requests and returns predictions.
4. Predictions and sensor information are stored in SQLite.
5. Warning and Anomaly predictions generate maintenance alerts.
6. Streamlit displays predictions, railway section status, and alerts.

### Edge–Cloud Simulation

The iFogSim component evaluates two processing configurations:

- **Edge Configuration:** Detection modules are distributed across three Edge devices, one for each railway section.
- **Cloud Configuration:** Detection is performed centrally on the Cloud device.

Both configurations are evaluated using application-loop latency and network usage.

**Note:** The Python ML prediction pipeline and iFogSim performance simulation are separate components of the project. The simulated iFogSim detector does not directly execute the trained Python Random Forest model.
## Machine Learning Model
## 🧠 Machine Learning Model

RailSense uses a Random Forest Classifier to identify potential railway track abnormalities.

**Model Configuration:**
- Algorithm: Random Forest Classifier
- Number of Estimators: 100
- Maximum Depth: 10
- Class Weight: Balanced
- Dataset Size: 600 synthetic records
- Training and Testing Split: 80:20
- Training Records: 480
- Testing Records: 120

**Classification Categories:**
- Normal
- Warning
- Anomaly

**Model Evaluation:**

The model achieved 95.83% accuracy on the held-out synthetic test dataset (115 correct predictions out of 120).


## Installation and Setup
## ⚙️ Installation and Setup

### Prerequisites

- Python 3.x
- Java JDK
- Git
- iFogSim environment

### 1. Clone the Repository

```bash
git clone https://github.com/Jatin12197/RailSense.git
cd RailSense
```

### 2. Install Python Dependencies

```bash
pip install -r Python/requirements.txt
```

### 3. Run the FastAPI Server

```bash
cd Python
python -m uvicorn api:app --reload
```

API documentation:

http://127.0.0.1:8000/docs

### 4. Run the Streamlit Dashboard

Open another terminal:

```bash
cd Python
python -m streamlit run app.py
```

### 5. Run the iFogSim Simulation

Import the Java source files into your configured iFogSim Java project in Eclipse.

Compile and execute the RailSense simulation class using the required iFogSim dependencies.
## Results
## 📈 Results

### Machine Learning Performance
- Test Accuracy: 95.83%
- Correct Predictions: 115 out of 120
- Dataset: 600 synthetic records

### Edge vs Cloud Simulation

Latest recorded simulation results:

| Metric | Edge | Cloud |
|---|---:|---:|
| Application-loop Latency | 1800 ms | 2198.33 ms |
| Network Usage | 4.410 | 5.805 |

In this recorded simulation, Edge achieved approximately 18.1% lower application-loop latency and 24% lower network usage than Cloud.

## Future Improvements
## 🚀 Future Improvements

- Integration with real railway sensor hardware.
- Testing with real-world railway track datasets.
- Improved anomaly detection and prediction accuracy.
- Real-time IoT sensor data collection.
- Integration of GPS-based railway section tracking.
- Further optimization of Edge and Cloud resource allocation.
- Deployment testing in a realistic railway monitoring environment.
## Author
## 👨‍💻 Author

**Jatin Choudhary**

B.Tech – Computer Science and Engineering  
VIT-AP University

GitHub: [Jatin12197](https://github.com/Jatin12197)

---

⭐ If you find this project interesting, consider giving the repository a star!

# FraudShield AI

An AI-powered transaction fraud detection and investigation platform.

## Features
- XGBoost fraud risk prediction
- SHAP explainability
- FastAPI prediction service
- Streamlit interactive dashboard
- Transaction history and high-risk alerts
- SQLite transaction database
- FAISS policy document retrieval
- LangGraph investigation workflow
- PDF investigation report generation

## Technology Stack
Python, XGBoost, Scikit-learn, SHAP, FastAPI, Streamlit,
SQLite, FAISS, Sentence Transformers, Qwen 2.5,
LangGraph and ReportLab.

## Dataset
PaySim synthetic mobile money transaction dataset.

## Project Note
This is an educational portfolio prototype trained on synthetic data.
Model predictions are risk estimates, not proof of fraud.
Human review is required before taking action.

## Model Performance

The final XGBoost model was evaluated using a chronological test split of the PaySim synthetic transaction dataset.

| Metric | Test Result |
|---|---:|
| PR-AUC | 0.99683 |
| ROC-AUC | 0.99999 |
| Precision | 97.96% |
| Recall | 99.34% |
| F1-score | 98.65% |
| Decision Threshold | 0.91 |

### Test Confusion Matrix

| | Predicted Legitimate | Predicted Fraud |
|---|---:|---:|
| Actual Legitimate | 1,244,398 | 88 |
| Actual Fraud | 28 | 4,222 |

### Model Explainability

SHAP (SHapley Additive exPlanations) was used to investigate feature contributions to model predictions.

The leading features in the sampled explanation analysis included:
- Sender balance ratio
- Transaction type
- Transaction amount

**Important:** PaySim is a synthetic dataset. These results demonstrate performance on the simulated test data and should not be interpreted as expected performance on real financial transactions. Fraud alerts require authorised human investigation.

## System Architecture

The following diagram illustrates the FraudShield AI architecture,
from transaction input to fraud scoring and investigation reporting.

![FraudShield AI Architecture](docs/architecture.png)

## Application Screenshots

### 1. Transaction Analysis
![Transaction Analysis](docs/screenshots/transaction_analysis.png)

### 2. Transaction History
![Transaction History](docs/screenshots/transaction_history.png)

### 3. High-Risk Alerts
![High-Risk Alerts](docs/screenshots/high_risk_alerts.png)

### 4. Investigation Report
![Investigation Report](docs/screenshots/investigation_report.png)
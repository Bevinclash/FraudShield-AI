
import os
import numpy as np
import pandas as pd
import joblib

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Literal

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

MODEL_PATH = PROJECT_ROOT / "models" / "fraudshield_realtime_final.joblib"

bundle = joblib.load(MODEL_PATH)

model = bundle["model"]
threshold = float(bundle["threshold"])
features = bundle["features"]
best_iteration = int(bundle["best_iteration"])

app = FastAPI(
    title="FraudShield AI - ML Scoring API",
    version="1.0.0"
)


class Transaction(BaseModel):
    step: int = Field(ge=0)
    amount: float = Field(ge=0)
    oldbalanceOrg: float = Field(ge=0)
    oldbalanceDest: float = Field(ge=0)
    type: Literal[
        "CASH_IN", "CASH_OUT", "DEBIT",
        "PAYMENT", "TRANSFER"
    ]


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "model": "XGBoost",
        "features": len(features)
    }


@app.post("/predict")
def predict(transaction: Transaction):

    try:
        data = transaction.model_dump()

        amount = data["amount"]
        step = data["step"]
        oldbalanceOrg = data["oldbalanceOrg"]
        oldbalanceDest = data["oldbalanceDest"]

        row = {
            "step": step,
            "amount": amount,
            "oldbalanceOrg": oldbalanceOrg,
            "oldbalanceDest": oldbalanceDest,
            "log_amount": np.log1p(amount),
            "sender_balance_ratio": (
                oldbalanceOrg / amount if amount > 0 else 0
            ),
            "receiver_balance_zero_before": int(
                oldbalanceDest == 0
            ),
            "hour_of_day": step % 24,
            "simulation_day": step // 24,
            "type": data["type"]
        }

        X = pd.DataFrame([row], columns=features)

        X["type"] = pd.Categorical(
            X["type"],
            categories=[
                "CASH_IN", "CASH_OUT", "DEBIT",
                "PAYMENT", "TRANSFER"
            ]
        )

        probability = float(
            model.predict_proba(
                X,
                iteration_range=(0, best_iteration + 1)
            )[0, 1]
        )

        return {
            "fraud_probability": probability,
            "threshold": threshold,
            "decision": (
                "FLAG_FOR_REVIEW"
                if probability >= threshold
                else "NOT_FLAGGED"
            ),
            "model": "XGBoost"
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@app.post("/explain")
def explain_transaction(transaction: Transaction):

    try:
        import shap

        data = transaction.model_dump()

        amount = data["amount"]
        step = data["step"]

        row = {
            "step": step,
            "amount": amount,
            "oldbalanceOrg": data["oldbalanceOrg"],
            "oldbalanceDest": data["oldbalanceDest"],
            "log_amount": np.log1p(amount),
            "sender_balance_ratio": (
                data["oldbalanceOrg"] / amount
                if amount > 0 else 0
            ),
            "receiver_balance_zero_before": int(
                data["oldbalanceDest"] == 0
            ),
            "hour_of_day": step % 24,
            "simulation_day": step // 24,
            "type": data["type"]
        }

        X = pd.DataFrame([row], columns=features)

        X["type"] = pd.Categorical(
            X["type"],
            categories=[
                "CASH_IN", "CASH_OUT", "DEBIT",
                "PAYMENT", "TRANSFER"
            ]
        )

        explainer = shap.TreeExplainer(model)
        values = explainer.shap_values(X)

        contributions = [
            {
                "feature": name,
                "shap_value": float(value)
            }
            for name, value in zip(
                features,
                np.array(values).flatten()
            )
        ]

        contributions.sort(
            key=lambda item: abs(item["shap_value"]),
            reverse=True
        )

        return {
            "explanations": contributions,
            "interpretation": (
                "SHAP values explain model behaviour, "
                "not the cause of a transaction."
            )
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )
@app.post("/investigate")
def investigate(transaction: Transaction):

    try:
        data = transaction.model_dump()

        # Run the existing ML prediction directly
        ml_result = predict(transaction)

        return {
            "transaction": data,
            "ml_result": ml_result,
            "message": (
                "ML scoring successful. "
                "Policy-based LangGraph integration "
                "is not yet active in this deployed endpoint."
            )
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )
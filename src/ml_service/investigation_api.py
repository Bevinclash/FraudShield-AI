
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Literal
import requests

app = FastAPI(
    title="FraudShield AI - Investigation API",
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
    return {"status": "healthy"}

@app.post("/investigate")
def investigate(transaction: Transaction):

    try:
        data = transaction.model_dump()

        ml_response = requests.post(
            "http://127.0.0.1:8000/predict",
            json=data,
            timeout=30
        )
        ml_response.raise_for_status()
        ml_result = ml_response.json()

        return {
            "transaction": data,
            "ml_result": ml_result,
            "message": "ML scoring successful. LangGraph integration pending."
        }

    except requests.exceptions.RequestException as error:
        raise HTTPException(
            status_code=502,
            detail=f"ML scoring service error: {error}"
        )


import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DATABASE_PATH = (
    Path.home()
    / "FraudShield_AI"
    / "data"
    / "processed"
    / "fraudshield_transactions.db"
)


def save_transaction(transaction, ml_result):

    with sqlite3.connect(DATABASE_PATH) as conn:

        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO transaction_history (
                timestamp,
                transaction_type,
                amount,
                sender_balance,
                receiver_balance,
                simulation_step,
                fraud_probability,
                review_threshold,
                model_decision,
                model_name,
                sender_account_id,
                receiver_account_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now(timezone.utc).isoformat(),
                transaction["type"],
                transaction["amount"],
                transaction["oldbalanceOrg"],
                transaction["oldbalanceDest"],
                transaction["step"],
                ml_result["fraud_probability"],
                ml_result["threshold"],
                ml_result["decision"],
                ml_result["model"],
                transaction.get("sender_account_id"),
                transaction.get("receiver_account_id")
            )
        )

        return cursor.lastrowid


def get_transaction_history(limit=100):

    with sqlite3.connect(DATABASE_PATH) as conn:

        conn.row_factory = sqlite3.Row

        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT *
            FROM transaction_history
            ORDER BY transaction_id DESC
            LIMIT ?
            """,
            (limit,)
        )

        return [dict(row) for row in cursor.fetchall()]

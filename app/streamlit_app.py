from io import BytesIO
from datetime import datetime, timezone

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)
import sys
import os
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(PROJECT_ROOT / "src")
)

import streamlit as st
import transaction_database

# Store SQLite data inside the deployed project directory.
# Hosted free filesystems may be reset when the app restarts.
DATABASE_DIR = PROJECT_ROOT / "data" / "processed"
DATABASE_DIR.mkdir(parents=True, exist_ok=True)
transaction_database.DATABASE_PATH = DATABASE_DIR / "fraudshield_transactions.db"

def initialize_database():
    with sqlite3.connect(transaction_database.DATABASE_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS transaction_history (
                transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                transaction_type TEXT,
                amount REAL,
                sender_balance REAL,
                receiver_balance REAL,
                simulation_step INTEGER,
                fraud_probability REAL,
                review_threshold REAL,
                model_decision TEXT,
                model_name TEXT,
                sender_account_id TEXT,
                receiver_account_id TEXT
            )
            """
        )

initialize_database()
save_transaction = transaction_database.save_transaction
get_transaction_history = transaction_database.get_transaction_history

import requests
import pandas as pd
import plotly.express as px
import json

def generate_investigation_pdf(transaction):

    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=45,
        leftMargin=45,
        topMargin=45,
        bottomMargin=45
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "FraudShieldTitle",
        parent=styles["Title"],
        fontSize=20,
        textColor=colors.HexColor("#163A5F"),
        alignment=TA_CENTER,
        spaceAfter=8
    )

    subtitle_style = ParagraphStyle(
        "Subtitle",
        parent=styles["Normal"],
        fontSize=10,
        alignment=TA_CENTER,
        textColor=colors.grey
    )

    story = []

    story.append(Paragraph("FRAUDSHIELD AI", title_style))
    story.append(
        Paragraph("Transaction Investigation Report", subtitle_style)
    )
    story.append(Spacer(1, 25))

    story.append(Paragraph("Transaction Details", styles["Heading2"]))
    story.append(Spacer(1, 10))

    fields = [
        ["Transaction ID", transaction.get("transaction_id", "N/A")],
        ["Timestamp", transaction.get("timestamp", "N/A")],
        ["Transaction Type", transaction.get("transaction_type", "N/A")],
        ["Amount", f"INR {float(transaction.get('amount', 0)):,.2f}"],
        ["Sender Account", transaction.get("sender_account_id", "Not provided")],
        ["Receiver Account", transaction.get("receiver_account_id", "Not provided")],
        ["Sender Balance", f"INR {float(transaction.get('sender_balance', 0)):,.2f}"],
        ["Receiver Balance", f"INR {float(transaction.get('receiver_balance', 0)):,.2f}"],
        ["Simulation Step", transaction.get("simulation_step", "N/A")],
    ]

    table = Table(fields, colWidths=[150, 330])

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EAF0F6")),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#222222")),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))

    story.append(table)
    story.append(Spacer(1, 25))

    story.append(Paragraph("Model Assessment", styles["Heading2"]))
    story.append(Spacer(1, 10))

    probability = float(transaction.get("fraud_probability", 0))
    threshold = float(transaction.get("review_threshold", 0))

    assessment = [
        ["Fraud Probability", f"{probability * 100:.2f}%"],
        ["Review Threshold", f"{threshold * 100:.2f}%"],
        ["Model Decision", transaction.get("model_decision", "N/A")],
        ["Model", transaction.get("model_name", "XGBoost")]
    ]

    assessment_table = Table(assessment, colWidths=[150, 330])

    assessment_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EAF0F6")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
    ]))

    story.append(assessment_table)
    story.append(Spacer(1, 25))

    story.append(Paragraph("Investigation Safeguards", styles["Heading2"]))
    story.append(Spacer(1, 8))

    story.append(Paragraph(
        "This report contains a machine-learning risk estimate. "
        "A flagged transaction requires authorised analyst review. "
        "The model prediction is not proof of fraud. Do not block "
        "or accuse a customer solely on the basis of this prediction.",
        styles["BodyText"]
    ))

    story.append(Spacer(1, 30))

    story.append(Paragraph(
        f"Report generated: "
        f"{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}",
        styles["Normal"]
    ))

    doc.build(story)

    buffer.seek(0)

    return buffer.getvalue()

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="FraudShield AI | Intelligence Platform",
    page_icon="🛡️",
    layout="wide"
)

# --------------------------------------------------
# CUSTOM DESIGN
# --------------------------------------------------

st.markdown("""
<style>
.stApp {
    background-color: #0B1220;
    color: #E5E7EB;
}

[data-testid="stSidebar"] {
    background-color: #111B2E;
}

.metric-card {
    background: #172338;
    padding: 20px;
    border: 1px solid #263750;
    border-radius: 12px;
}

.metric-label {
    color: #94A3B8;
    font-size: 13px;
}

.metric-value {
    color: #F8FAFC;
    font-size: 25px;
    font-weight: 700;
}
</style>
""", unsafe_allow_html=True)

# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:

    st.markdown("## 🛡️ FraudShield AI")
    st.caption("INTELLIGENCE PLATFORM")
    st.divider()

    page = st.radio(
    "Navigation",
    [
        "Transaction Analysis",
        "Transaction History",
        "High-Risk Alerts",
        "About the Platform"
    ]
)

    st.divider()

    st.caption("TECHNOLOGY STACK")
    st.write("XGBoost")
    st.write("SHAP Explainability")
    st.write("LangGraph")
    st.write("FAISS")
    st.write("FastAPI")

# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("FraudShield AI")

st.caption(
    "AI-powered transaction risk detection and investigation"
)

st.divider()

# --------------------------------------------------
# TRANSACTION ANALYSIS
# --------------------------------------------------

if page == "Transaction Analysis":

    st.subheader("Transaction Input")

    with st.form("transaction_form"):

        col1, col2 = st.columns(2)

        with col1:

            transaction_type = st.selectbox(
                "Transaction Type",
                [
                    "TRANSFER",
                    "CASH_OUT",
                    "CASH_IN",
                    "DEBIT",
                    "PAYMENT"
                ]
            )

            amount = st.number_input(
                "Transaction Amount",
                min_value=0.0,
                value=5000.0
            )

            step = st.number_input(
                "Simulation Step",
                min_value=0,
                value=100
            )

        with col2:
            sender_account_id = st.text_input(
                "Sender Account ID",
                value="ACC10001"
            )

            receiver_account_id = st.text_input(
                "Receiver Account ID",
                value="ACC20001"
            )

            oldbalanceOrg = st.number_input(
                "Sender Balance Before Transaction",
                min_value=0.0,
                value=10000.0
            )

            oldbalanceDest = st.number_input(
                "Receiver Balance Before Transaction",
                min_value=0.0,
                value=20000.0
            )

        submitted = st.form_submit_button(
            "Analyse Transaction",
            type="primary",
            use_container_width=True
        )

    # --------------------------------------------------
    # API INTEGRATION
    # --------------------------------------------------

    if submitted:

        transaction = {
            "step": int(step),
            "amount": float(amount),
            "oldbalanceOrg": float(oldbalanceOrg),
            "oldbalanceDest": float(oldbalanceDest),
            "type": transaction_type,
            "sender_account_id": sender_account_id.strip(),
            "receiver_account_id": receiver_account_id.strip()
        }

        try:

            with st.spinner("Running AI investigation..."):

                # Investigation API
                api_base_url = os.getenv(
                    "FRAUDSHIELD_API_URL",
                    "https://fraudshield-ai-cdrz.onrender.com"
                ).rstrip("/")

                response = requests.post(
                    f"{api_base_url}/investigate",
                    json=transaction,
                    timeout=120
                )

                if response.status_code != 200:
                    st.error(f"Investigation API: {response.status_code}")
                    st.code(response.text)
                    st.stop()

                result = response.json()

                # SHAP API
                shap_response = requests.post(
                    f"{api_base_url}/explain",
                    json=transaction,
                    timeout=60
                )

                shap_response.raise_for_status()

                shap_result = shap_response.json()

            # --------------------------------------------------
            # ML RESULTS
            # --------------------------------------------------

            ml = result["ml_result"]
            
            # Save analysed transaction to SQLite
            try:
                transaction_id = save_transaction(transaction, ml)
                st.success(f"Transaction saved to history. ID: {transaction_id}")
            except Exception as db_error:
                st.warning(
                    "Scoring succeeded, but this transaction could not be "
                    f"saved to history: {db_error}"
                )

            probability = ml["fraud_probability"]

            st.success(
                "Investigation completed successfully!"
            )

            st.subheader("Investigation Overview")

            c1, c2, c3 = st.columns(3)

            with c1:

                st.markdown(
                    f"""
                    <div class="metric-card">
                        <div class="metric-label">
                            Fraud Probability
                        </div>
                        <div class="metric-value">
                            {probability:.2%}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            with c2:

                st.markdown(
                    f"""
                    <div class="metric-card">
                        <div class="metric-label">
                            Review Threshold
                        </div>
                        <div class="metric-value">
                            {ml["threshold"]:.2%}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            with c3:

                st.markdown(
                    f"""
                    <div class="metric-card">
                        <div class="metric-label">
                            Model Decision
                        </div>
                        <div class="metric-value">
                            {ml["decision"]}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            # --------------------------------------------------
            # RISK PROBABILITY
            # --------------------------------------------------

            st.subheader("Risk Probability")

            st.progress(
                min(max(probability, 0.0), 1.0)
            )

            if ml["decision"] == "FLAG_FOR_REVIEW":

                st.warning(
                    "Flagged for authorised analyst review."
                )

            else:

                st.success(
                    "Not flagged at the configured threshold."
                )

            # --------------------------------------------------
            # SHAP EXPLANATIONS
            # --------------------------------------------------

            st.subheader("SHAP Feature Explanations")

            shap_df = pd.DataFrame(
                shap_result["explanations"]
            )

            shap_df = shap_df.sort_values(
                "shap_value",
                key=abs,
                ascending=True
            )

            fig = px.bar(
                shap_df,
                x="shap_value",
                y="feature",
                orientation="h",
                title="Feature Contributions to This Prediction",
                labels={
                    "shap_value": "SHAP Value",
                    "feature": "Transaction Feature"
                }
            )

            fig.add_vline(
                x=0,
                line_dash="dash"
            )

            fig.update_layout(
                template="plotly_dark",
                paper_bgcolor="#0B1220",
                plot_bgcolor="#172338",
                height=450
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            st.caption(
                shap_result["interpretation"]
            )

            # --------------------------------------------------
            # EVIDENCE VALIDATION
            # --------------------------------------------------

            st.subheader("Evidence Validation")

            checks = result.get("validation_checks")
            validation_status = result.get("validation_status")

            if isinstance(checks, dict) and validation_status:
                for check_name, passed in checks.items():
                    col1, col2 = st.columns([4, 1])
                    with col1:
                        st.write(check_name)
                    with col2:
                        if passed:
                            st.success("PASSED")
                        else:
                            st.error("FAILED")

                if validation_status == "PASSED":
                    st.success("Overall Validation: PASSED")
                else:
                    st.error("Overall Validation: FAILED")
            else:
                st.info(
                    "Evidence validation is not exposed by the currently "
                    "deployed investigation API. ML scoring and SHAP "
                    "explanations are available; policy validation is not "
                    "being reported by this endpoint."
                )

            # --------------------------------------------------
            # TRANSACTION SUMMARY
            # --------------------------------------------------

            st.subheader("Transaction Summary")
            st.json(transaction)

            # --------------------------------------------------
            # INVESTIGATION REPORT
            # --------------------------------------------------

            report_text = result.get("investigation_report")
            if not report_text:
                report_text = (
                    "FraudShield AI - Transaction Investigation Summary\\n\\n"
                    f"API message: {result.get('message', 'No additional report returned.')}\\n"
                    f"Transaction type: {transaction['type']}\\n"
                    f"Amount: INR {transaction['amount']:,.2f}\\n"
                    f"Fraud probability: {probability:.2%}\\n"
                    f"Review threshold: {ml.get('threshold', 0):.2%}\\n"
                    f"Model decision: {ml.get('decision', 'N/A')}\\n\\n"
                    "This is a model-generated risk estimate, not proof of fraud. "
                    "An authorised analyst must review any flagged transaction."
                )

            st.subheader("Investigation Report")
            with st.expander("View complete investigation report", expanded=True):
                st.text(report_text)

            # --------------------------------------------------
            # EXPORT INVESTIGATION
            # --------------------------------------------------

            st.subheader("Export Investigation")

            report_text = result["investigation_report"]

            report_json = {
                "transaction": transaction,
                "ml_prediction": ml,
                "shap_explanations": shap_result["explanations"],
                "validation_status": validation_status or "NOT_AVAILABLE",
                "validation_checks": checks if isinstance(checks, dict) else {},
                "investigation_report": report_text
            }

            col1, col2 = st.columns(2)

            with col1:

                st.download_button(
                    label="Download Investigation Report",
                    data=report_text,
                    file_name="FraudShield_Investigation_Report.txt",
                    mime="text/plain",
                    use_container_width=True
                )

            with col2:

                st.download_button(
                    label="Download Complete Analysis",
                    data=json.dumps(
                        report_json,
                        indent=4
                    ),
                    file_name="FraudShield_Complete_Analysis.json",
                    mime="application/json",
                    use_container_width=True
                )

            # --------------------------------------------------
            # SAFETY NOTICE
            # --------------------------------------------------

            st.info(
                "SHAP values explain model behaviour, not causation. "
                "Model predictions are not proof of fraud or legitimacy."
            )

        # --------------------------------------------------
        # API ERROR HANDLING
        # --------------------------------------------------

        except requests.exceptions.RequestException as error:

            st.error(
                f"API connection failed: {error}"
            )

        except (KeyError, ValueError, TypeError) as error:

            st.error(
                f"Unexpected API response: {error}"
            )


# --------------------------------------------------
# TRANSACTION HISTORY
# --------------------------------------------------

elif page == "Transaction History":

    st.title("Transaction History")
    st.caption("Review previously analysed transactions.")

    try:
        history = get_transaction_history(limit=500)

        if history:

            history_df = pd.DataFrame(history)

            # Ensure expected columns exist
            expected_columns = [
                "transaction_id",
                "timestamp",
                "transaction_type",
                "amount",
                "sender_balance",
                "receiver_balance",
                "simulation_step",
                "fraud_probability",
                "review_threshold",
                "model_decision",
                "model_name",
                "sender_account_id",
                "receiver_account_id"
            ]

            for column in expected_columns:
                if column not in history_df.columns:
                    history_df[column] = None

            # Replace missing account IDs for older records
            history_df["sender_account_id"] = (
                history_df["sender_account_id"]
                .fillna("Not provided")
                .replace("", "Not provided")
            )

            history_df["receiver_account_id"] = (
                history_df["receiver_account_id"]
                .fillna("Not provided")
                .replace("", "Not provided")
            )

            # Convert probability values safely
            history_df["fraud_probability"] = pd.to_numeric(
                history_df["fraud_probability"],
                errors="coerce"
            )

            history_df["review_threshold"] = pd.to_numeric(
                history_df["review_threshold"],
                errors="coerce"
            )

            history_df["fraud_probability"] = (
                history_df["fraud_probability"].clip(0, 1)
            )

            # --------------------------------------------------
            # TRANSACTION OVERVIEW
            # --------------------------------------------------

            st.subheader("Transaction Overview")

            total_transactions = len(history_df)

            flagged_transactions = int(
                (
                    history_df["model_decision"]
                    == "FLAG_FOR_REVIEW"
                ).sum()
            )

            average_probability = (
                history_df["fraud_probability"].mean()
            )

            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric(
                    "Total Transactions",
                    total_transactions
                )

            with col2:
                st.metric(
                    "Flagged Transactions",
                    flagged_transactions
                )

            with col3:
                st.metric(
                    "Average Fraud Probability",
                    (
                        f"{average_probability:.2%}"
                        if pd.notna(average_probability)
                        else "N/A"
                    )
                )

            st.divider()

            # --------------------------------------------------
            # TRANSACTION RECORDS
            # --------------------------------------------------

            st.subheader("Transaction Records")

            display_columns = [
                "transaction_id",
                "timestamp",
                "transaction_type",
                "amount",
                "sender_balance",
                "receiver_balance",
                "simulation_step",
                "fraud_probability",
                "review_threshold",
                "model_decision",
                "model_name",
                "sender_account_id",
                "receiver_account_id"
            ]

            display_df = history_df[display_columns].copy()

            display_df["fraud_probability"] = (
                display_df["fraud_probability"].map(
                    lambda x: f"{x:.2%}" if pd.notna(x) else "N/A"
                )
            )

            display_df["review_threshold"] = (
                display_df["review_threshold"].map(
                    lambda x: f"{x:.2%}" if pd.notna(x) else "N/A"
                )
            )

            st.dataframe(
                display_df,
                use_container_width=True,
                hide_index=True
            )

            # --------------------------------------------------
            # FRAUD PROBABILITY DISTRIBUTION
            # --------------------------------------------------

            st.subheader("Fraud Probability Distribution")

            probability_df = history_df.dropna(
                subset=["fraud_probability"]
            )

            if not probability_df.empty:

                fig = px.histogram(
                    probability_df,
                    x="fraud_probability",
                    nbins=20,
                    title="Distribution of Model Fraud Probabilities",
                    labels={
                        "fraud_probability": "Fraud Probability",
                        "count": "Number of Transactions"
                    }
                )

                fig.update_traces(
                    xbins=dict(
                        start=0,
                        end=1,
                        size=0.05
                    )
                )

                fig.update_layout(
                    template="plotly_dark",
                    paper_bgcolor="#0B1220",
                    plot_bgcolor="#172338",
                    height=450,
                    xaxis=dict(
                        range=[0, 1],
                        tickformat=".0%"
                    )
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

            else:
                st.info("No valid fraud probability values available.")

            # --------------------------------------------------
            # ACCOUNT DETAILS
            # --------------------------------------------------

            st.divider()

            st.subheader("Account Details")

            account_df = history_df[
                [
                    "transaction_id",
                    "sender_account_id",
                    "receiver_account_id"
                ]
            ]

            st.dataframe(
                account_df,
                use_container_width=True,
                hide_index=True
            )

            st.caption(
                "Historical records created before account "
                "identifiers were introduced may show "
                "'Not provided'."
            )

            # --------------------------------------------------
            # SAFETY NOTICE
            # --------------------------------------------------

            st.info(
                "Fraud probabilities are model-generated risk "
                "estimates. A model decision is not proof of fraud "
                "or legitimacy."
            )

        else:

            st.info("No transaction history available yet.")

    except Exception as error:

        st.error(
            f"Unable to load transaction history: {error}"
        )


# --------------------------------------------------
# HIGH-RISK ALERTS
# --------------------------------------------------

elif page == "High-Risk Alerts":

    st.title("High-Risk Transaction Alerts")
    st.caption("Transactions requiring authorised analyst review.")

    try:
        history = get_transaction_history(limit=500)

        if history:
            alerts_df = pd.DataFrame(history)

            required_columns = [
                "transaction_id",
                "timestamp",
                "transaction_type",
                "amount",
                "sender_account_id",
                "receiver_account_id",
                "fraud_probability",
                "review_threshold",
                "model_decision",
                "model_name"
            ]

            for column in required_columns:
                if column not in alerts_df.columns:
                    alerts_df[column] = None

            alerts_df["fraud_probability"] = pd.to_numeric(
                alerts_df["fraud_probability"], errors="coerce"
            )
            alerts_df["review_threshold"] = pd.to_numeric(
                alerts_df["review_threshold"], errors="coerce"
            )
            alerts_df["amount"] = pd.to_numeric(
                alerts_df["amount"], errors="coerce"
            )

            alerts_df["sender_account_id"] = (
                alerts_df["sender_account_id"]
                .fillna("Not provided")
                .replace("", "Not provided")
            )
            alerts_df["receiver_account_id"] = (
                alerts_df["receiver_account_id"]
                .fillna("Not provided")
                .replace("", "Not provided")
            )

            flagged_df = alerts_df[
                alerts_df["model_decision"] == "FLAG_FOR_REVIEW"
            ].copy()
            flagged_df = flagged_df.sort_values(
                "fraud_probability", ascending=False, na_position="last"
            )

            total_flagged = len(flagged_df)
            st.subheader("Alert Overview")
            metric1, metric2, metric3 = st.columns(3)

            with metric1:
                st.metric("Transactions Requiring Review", total_flagged)
            with metric2:
                max_risk = flagged_df["fraud_probability"].max() if total_flagged else None
                st.metric("Highest Fraud Probability", f"{max_risk:.2%}" if pd.notna(max_risk) else "N/A")
            with metric3:
                total_amount = flagged_df["amount"].sum() if total_flagged else 0
                st.metric("Total Flagged Amount", f"{total_amount:,.2f}")

            st.divider()

            if not flagged_df.empty:
                st.subheader("Flagged Transaction Records")
                table_df = flagged_df[required_columns].copy()
                table_df["fraud_probability"] = table_df["fraud_probability"].map(
                    lambda value: f"{value:.2%}" if pd.notna(value) else "N/A"
                )
                table_df["review_threshold"] = table_df["review_threshold"].map(
                    lambda value: f"{value:.2%}" if pd.notna(value) else "N/A"
                )
                st.dataframe(
                    table_df, use_container_width=True, hide_index=True
                )

                st.subheader("Investigation Details")
                selected_id = st.selectbox(
                    "Select Transaction ID",
                    flagged_df["transaction_id"].tolist()
                )
                selected = flagged_df[
                    flagged_df["transaction_id"] == selected_id
                ].iloc[0]

                c1, c2, c3 = st.columns(3)
                with c1:
                    value = selected["fraud_probability"]
                    st.metric("Fraud Probability", f"{value:.2%}" if pd.notna(value) else "N/A")
                with c2:
                    value = selected["review_threshold"]
                    st.metric("Review Threshold", f"{value:.2%}" if pd.notna(value) else "N/A")
                with c3:
                    value = selected["amount"]
                    st.metric("Transaction Amount", f"{value:,.2f}" if pd.notna(value) else "N/A")

                detail1, detail2 = st.columns(2)
                with detail1:
                    st.write("**Transaction ID:**", selected["transaction_id"])
                    st.write("**Transaction Type:**", selected["transaction_type"])
                    st.write("**Sender Account:**", selected["sender_account_id"])
                with detail2:
                    st.write("**Receiver Account:**", selected["receiver_account_id"])
                    st.write("**Timestamp:**", selected["timestamp"])
                    st.write("**Model:**", selected["model_name"])
                # ==========================================
                # DOWNLOAD INVESTIGATION REPORT
                # ==========================================

                st.subheader("Download Investigation Report")
                pdf_data = generate_investigation_pdf(selected.to_dict())

                st.download_button(
                    label="📄 Download Investigation Report (PDF)",
                    data=pdf_data,
                    file_name=f"FraudShield_Investigation_{selected['transaction_id']}.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
                st.warning(
                    "This transaction has been flagged for authorised analyst review. "
                    "The model alert is a risk estimate, not proof of fraud. "
                    "Do not block or accuse a customer solely on this prediction."
                )
            else:
                st.success("No transactions currently require review.")

        else:
            st.info("No transaction history available yet.")

    except Exception as error:
        st.error(f"Unable to load high-risk alerts: {error}")


# --------------------------------------------------
# ABOUT THE PLATFORM
# --------------------------------------------------

else:

    st.title("About FraudShield AI")

    st.write(
        "FraudShield AI is an end-to-end AI-powered transaction "
        "fraud detection and investigation prototype built using "
        "synthetic PaySim data."
    )

    st.markdown("""
    **Technology stack**

    - Python and Pandas
    - XGBoost
    - SHAP Explainability
    - FastAPI
    - LangGraph
    - FAISS
    - Sentence Transformers
    - Streamlit
    - SQLite
    """)

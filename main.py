import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
from datetime import date

# PAGE CONFIG
st.set_page_config(
    page_title="Personal Finance Dashboard",
    page_icon="💰",
    layout="wide"
)

# DARK DESIGN
st.markdown("""
<style>
.stApp {
    background-color: #0e1117;
    color: white;
}
[data-testid="stMetric"] {
    background-color: #1c2333;
    padding: 20px;
    border-radius: 12px;
    border: 1px solid #30394b;
}
.stButton button {
    background-color: #2563eb;
    color: white;
    border-radius: 8px;
    width: 100%;
}
h1, h2, h3 {
    color: #60a5fa;
}
</style>
""", unsafe_allow_html=True)

# DATABASE
conn = sqlite3.connect("finance.db", check_same_thread=False)

conn.execute("""
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT,
    type TEXT,
    category TEXT,
    amount REAL,
    note TEXT
)
""")
conn.commit()

# TITLE
st.title("💰 Personal Finance Dashboard")
st.caption("Manage your money. Track your future.")


# FETCH DATA
def get_data():
    return pd.read_sql_query(
        "SELECT * FROM transactions ORDER BY date DESC, id DESC",
        conn
    )


df = get_data()

# CALCULATIONS
income = df[df["type"] == "Income"]["amount"].sum()
expenses = df[df["type"] == "Expense"]["amount"].sum()
balance = income - expenses

# METRICS
c1, c2, c3 = st.columns(3)

c1.metric("💚 Total Income", f"₹{income:,.2f}")
c2.metric("🔴 Total Expenses", f"₹{expenses:,.2f}")
c3.metric("💰 Available Balance", f"₹{balance:,.2f}")

st.divider()

# ADD TRANSACTION
st.subheader("➕ Add Transaction")

# Show success message after rerun
if st.session_state.pop("added", False):
    st.success("Transaction Added Successfully!")

CATEGORIES = {
    "Income": ["Salary", "Business", "Other"],
    "Expense": ["Food", "Travel", "Shopping", "Education", "Bills", "Other"],
}

# Type is outside the form so the category list updates immediately
transaction_type = st.selectbox("Transaction Type", ["Income", "Expense"])

with st.form("transaction_form", clear_on_submit=True):
    col1, col2 = st.columns(2)

    with col1:
        category = st.selectbox("Category", CATEGORIES[transaction_type])
        amount = st.number_input("Amount (₹)", min_value=1.0, step=100.0)

    with col2:
        transaction_date = st.date_input("Date", value=date.today())
        note = st.text_input("Description")

    submitted = st.form_submit_button("Add Transaction")

if submitted:
    conn.execute("""
        INSERT INTO transactions
        (date, type, category, amount, note)
        VALUES (?, ?, ?, ?, ?)
    """, (
        str(transaction_date),
        transaction_type,
        category,
        amount,
        note
    ))
    conn.commit()
    st.session_state["added"] = True
    st.rerun()

st.divider()

# CHARTS
st.subheader("📊 Financial Analysis")

col1, col2 = st.columns(2)

with col1:
    st.write("Expense by Category")

    expense_df = df[df["type"] == "Expense"]

    if not expense_df.empty:
        fig = px.pie(
            expense_df,
            names="category",
            values="amount",
            hole=0.5,
            title="Expense Distribution"
        )
        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#0e1117",
            font_color="white"
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No expense data available.")

with col2:
    st.write("Monthly Income vs Expenses")

    if not df.empty:
        monthly = df.copy()
        monthly["date"] = pd.to_datetime(monthly["date"])
        monthly["Month"] = monthly["date"].dt.to_period("M")

        summary = monthly.pivot_table(
            index="Month",
            columns="type",
            values="amount",
            aggfunc="sum",
            fill_value=0
        ).sort_index().reset_index()

        # Label like "Dec 2026"
        summary["Month"] = summary["Month"].dt.strftime("%b %Y")

        for col in ["Income", "Expense"]:
            if col not in summary.columns:
                summary[col] = 0

        chart_data = summary.melt(
            id_vars="Month",
            value_vars=["Income", "Expense"],
            var_name="Type",
            value_name="Amount"
        )

        fig2 = px.bar(
            chart_data,
            x="Month",
            y="Amount",
            color="Type",
            barmode="group",
            title="Monthly Comparison"
        )

        # Treat month as text, so no 00:00:00 is shown
        fig2.update_xaxes(type="category")

        fig2.update_layout(
            template="plotly_dark",
            paper_bgcolor="#0e1117",
            font_color="white"
        )

        st.plotly_chart(fig2, use_container_width=True)
    else:
        st.info("No transaction data available.")

st.divider()

# TRANSACTION HISTORY
st.subheader("📋 Transaction History")

if not df.empty:
    st.dataframe(df, use_container_width=True, hide_index=True)

    confirm = st.checkbox("I want to delete all transactions")

    if st.button("🗑️ Delete All Transactions", disabled=not confirm):
        conn.execute("DELETE FROM transactions")
        conn.commit()
        st.rerun()
else:
    st.info("No transactions yet. Add your first transaction!")

st.divider()

st.caption(
    "Personal Finance Dashboard | Built with Python, SQL, Pandas & Streamlit"
)

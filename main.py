
import streamlit as st
import pandas as pd
import sqlite3

# Page Setup
st.set_page_config(
    page_title="Personal Finance Dashboard",
    page_icon="💰",
    layout="wide"
)

# Database
conn = sqlite3.connect("finance.db")

conn.execute("""
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT,
    category TEXT,
    type TEXT,
    amount REAL,
    description TEXT
)
""")
conn.commit()

# Title
st.title("💰 Personal Finance Dashboard")
st.caption("Manage your money. Track your future.")

# Add Transaction
st.sidebar.header("➕ Add Transaction")

date = st.sidebar.date_input("Date")

category = st.sidebar.selectbox(
    "Category",
    ["Food", "Travel", "Education",
     "Shopping", "Salary", "Other"]
)

t_type = st.sidebar.selectbox(
    "Transaction Type",
    ["Income", "Expense"]
)

amount = st.sidebar.number_input(
    "Amount (₹)", min_value=0.0
)

description = st.sidebar.text_input(
    "Description"
)

if st.sidebar.button("Save Transaction"):
    if amount > 0:
        conn.execute("""
        INSERT INTO transactions
        (date, category, type, amount, description)
        VALUES (?, ?, ?, ?, ?)
        """, (
            str(date), category,
            t_type, amount, description
        ))
        conn.commit()
        st.sidebar.success("Transaction Saved!")
    else:
        st.sidebar.error("Enter valid amount")

# Load Data
df = pd.read_sql_query(
    "SELECT * FROM transactions", conn
)

# Dashboard
if not df.empty:

    income = df[df["type"] == "Income"]["amount"].sum()

    expense = df[df["type"] == "Expense"]["amount"].sum()

    balance = income - expense

    st.divider()
    st.subheader("📊 Financial Overview")

    c1, c2, c3 = st.columns(3)

    c1.metric("Total Income", f"₹{income:,.2f}")
    c2.metric("Total Expense", f"₹{expense:,.2f}")
    c3.metric("Net Balance", f"₹{balance:,.2f}")

    # Expense Analysis
    st.divider()
    st.subheader("📈 Expense Analysis")

    expense_data = df[
        df["type"] == "Expense"
    ]

    if not expense_data.empty:
        chart = expense_data.groupby(
            "category"
        )["amount"].sum()

        st.bar_chart(chart)

    # Transaction History
    st.divider()
    st.subheader("📋 Transaction History")

    st.dataframe(
        df,
        use_container_width=True
    )

    # Download
    csv = df.to_csv(index=False).encode("utf-8")

    st.download_button(
        "⬇️ Download CSV",
        data=csv,
        file_name="finance_report.csv",
        mime="text/csv"
    )

else:
    st.info("No transactions yet. Add your first transaction!")

conn.close()

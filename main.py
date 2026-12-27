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

# DESIGN (yellow + green)
st.markdown("""
<style>
.stApp { background-color: #f7f7f2; }
[data-testid="stSidebar"] { background-color: #ffd91a; }
[data-testid="stMetric"] {
    background: linear-gradient(90deg, #2e7d32, #f4d03f);
    padding: 14px;
    border-radius: 10px;
}
[data-testid="stMetric"] * { color: white !important; }
h1, h2, h3 { color: #1b5e20; }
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

# SIDEBAR FILTERS
st.sidebar.header("🔎 Filters")
months = pd.to_datetime(df["date"]).dt.to_period("M")
month_names = [m.strftime("%b %Y") for m in sorted(months.unique())]
month_filter = st.sidebar.selectbox("Month", ["All"] + month_names)
type_filter = st.sidebar.selectbox("Type", ["All", "Income", "Expense"])
category_filter = st.sidebar.selectbox(
    "Category", ["All"] + sorted(df["category"].unique().tolist())
)

view = df.copy()
if month_filter != "All":
    view = view[months.dt.strftime("%b %Y") == month_filter]
if type_filter != "All":
    view = view[view["type"] == type_filter]
if category_filter != "All":
    view = view[view["category"] == category_filter]

# KPI CARDS
income = view[view["type"] == "Income"]["amount"].sum()
expenses = view[view["type"] == "Expense"]["amount"].sum()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Income", f"₹{income:,.0f}")
c2.metric("Total Expenses", f"₹{expenses:,.0f}")
c3.metric("Balance", f"₹{income - expenses:,.0f}")
c4.metric("Transactions", len(view))

# SAMPLE DATA (only when database is empty)
if df.empty and st.button("Load sample data"):
    sample = []
    for month, extra in [(10, 0), (11, 500), (12, 900)]:
        day = f"2026-{month:02d}-"
        sample += [
            (day + "01", "Income", "Salary", 25000),
            (day + "05", "Income", "Other", 2000 + extra),
            (day + "06", "Expense", "Food", 4000 + extra),
            (day + "08", "Expense", "Travel", 1500 + extra),
            (day + "10", "Expense", "Bills", 3000),
            (day + "12", "Expense", "Education", 3500),
            (day + "15", "Expense", "Shopping", 2000 + extra),
        ]
    conn.executemany(
        "INSERT INTO transactions (date, type, category, amount, note) "
        "VALUES (?, ?, ?, ?, 'sample')", sample
    )
    conn.commit()
    st.rerun()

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

COLORS = ["#2e7d32", "#f4d03f", "#e8825a", "#66bb6a", "#f9a825", "#8d6e63"]


def show(fig):
    fig.update_layout(template="plotly_white", height=350)
    st.plotly_chart(fig, use_container_width=True, theme=None)


if view.empty:
    st.info("No data for these filters.")
else:
    col1, col2, col3 = st.columns(3)

    for col, kind in [(col1, "Expense"), (col2, "Income")]:
        part = view[view["type"] == kind]
        with col:
            if part.empty:
                st.info(f"No {kind.lower()} data.")
            else:
                show(px.pie(part, names="category", values="amount", hole=0.6,
                            title=f"{kind} by Category",
                            color_discrete_sequence=COLORS))

    with col3:
        totals = view.groupby(["category", "type"], as_index=False)["amount"].sum()
        show(px.bar(totals.sort_values("amount"), x="amount", y="category",
                    color="type", orientation="h", text_auto=True,
                    title="Amount by Category",
                    color_discrete_map={"Income": "#2e7d32", "Expense": "#f4d03f"}))

    monthly = view.copy()
    monthly["period"] = pd.to_datetime(monthly["date"]).dt.to_period("M")
    summary = (monthly.groupby(["period", "type"], as_index=False)["amount"]
               .sum().sort_values("period"))
    summary["Month"] = summary["period"].dt.strftime("%b %Y")
    fig = px.bar(summary.drop(columns="period"), x="Month", y="amount",
                 color="type", barmode="group", text_auto=True,
                 title="Monthly Income vs Expenses",
                 color_discrete_map={"Income": "#2e7d32", "Expense": "#f4d03f"})
    fig.update_xaxes(type="category")
    show(fig)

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

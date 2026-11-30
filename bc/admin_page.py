import time
import streamlit as st
from app import clear_leaderboard, get_sorted_leaderboard, render_leaderboard_rows

ADMIN_PASSCODE = "ASB2026"

st.markdown(
    """<style>
#MainMenu {visibility: hidden;}
header {visibility: hidden;}
footer {visibility: hidden;}
.block-container {max-width: 1120px; padding-top: 0.75rem !important; padding-bottom: 1rem !important;}
.lb-row {display: flex; justify-content: space-between; align-items: center; padding: 9px 14px; border-radius: 9px; border: 1px solid rgba(128, 128, 128, 0.24); margin-bottom: 7px; font-size: 0.9rem;}
.lb-row-me {border: 2px solid #ea580c; background: rgba(234, 88, 12, 0.10); font-weight: 600;}
.lb-row-top {border-left: 5px solid #16a34a;}
</style>""",
    unsafe_allow_html=True,
)

if "admin_unlocked" not in st.session_state:
    st.session_state.admin_unlocked = False

if not st.session_state.admin_unlocked:
    st.title("🔒 Admin Leaderboard")
    pin = st.text_input("Enter Admin Passcode", type="password")
    if st.button("Unlock", type="primary"):
        if pin == ADMIN_PASSCODE:
            st.session_state.admin_unlocked = True
            st.rerun()
        else:
            st.error("Invalid passcode.")
else:
    st.title("📊 Live Admin Leaderboard — Apex Floor")
    lb_rows = get_sorted_leaderboard()

    c1, c2, c3 = st.columns([1.2, 1.0, 1.0])
    c1.metric("Total Players", len(lb_rows))
    c2.metric("Top Profit", f"+${lb_rows[0]['pnl']:.2f}" if lb_rows else "$0.00")
    c3.metric("Current #1", lb_rows[0]["name"] if lb_rows else "—")

    render_leaderboard_rows(lb_rows)

    if lb_rows:
        csv_lines = ["Rank,Player,PnL,FinalFund,Shocks,Status,UpdatedAt"]
        for i, r in enumerate(lb_rows, start=1):
            safe_name = r["name"].replace('"', '""')
            csv_lines.append(f'{i},"{safe_name}",{r["pnl"]},{r["fund"]},{r["shocks"]},{r["status"]},{r["updated_at"]}')
        st.download_button(
            "Download Leaderboard CSV",
            data="\n".join(csv_lines),
            file_name="apex_floor_leaderboard.csv",
            mime="text/csv",
        )

    col_l, col_r = st.columns([1.0, 1.0])
    if col_l.button("Clear Leaderboard"):
        clear_leaderboard()
        st.rerun()
    if col_r.button("Lock Admin View"):
        st.session_state.admin_unlocked = False
        st.rerun()

    time.sleep(2)
    st.rerun()
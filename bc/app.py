import random
import threading
import time
from datetime import datetime
import streamlit as st

GAME_TITLE = "Apex Floor"

st.set_page_config(
    page_title=GAME_TITLE,
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """<style>
#MainMenu {visibility: hidden;}
header {visibility: hidden;}
footer {visibility: hidden;}
[data-testid="stSidebarNav"] {display: none;}
.block-container {max-width: 1120px; padding-top: 0.75rem !important; padding-bottom: 1rem !important;}
.timer-box {display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 10px; padding: 9px 14px; border: 1px solid rgba(128, 128, 128, 0.3); border-radius: 10px; margin-bottom: 12px; font-size: 0.9rem;}
.clock-pill {background: #111827; color: #f9fafb; padding: 3px 9px; border-radius: 7px; font-weight: 700; font-variant-numeric: tabular-nums;}
.shock-banner {padding: 8px 14px; border-radius: 10px; border-left: 4px solid #ea580c; background: rgba(234, 88, 12, 0.14); margin-top: 4px; margin-bottom: 14px; font-size: 0.86rem; line-height: 1.35;}
.prod-card {border: 1px solid rgba(128, 128, 128, 0.28); border-radius: 12px; padding: 14px; margin-top: 10px; margin-bottom: 10px; min-height: 215px; display: flex; flex-direction: column; justify-content: space-between;}
.prod-card-active {border: 2px solid #ea580c; box-shadow: 0 0 0 2px rgba(234, 88, 12, 0.18);}
.prod-title {font-size: 1rem; font-weight: 700; margin: 0; line-height: 1.25;}
.prod-tag {font-size: 0.76rem; opacity: 0.75; margin-bottom: 10px;}
.metric-row {display: flex; justify-content: space-between; align-items: center; font-size: 0.85rem; padding: 5px 0; border-bottom: 1px dashed rgba(128, 128, 128, 0.2);}
.metric-row:last-child {border-bottom: none;}
.delta-up {color: #16a34a; font-weight: 600; font-size: 0.76rem;}
.delta-down {color: #dc2626; font-weight: 600; font-size: 0.76rem;}
.badge-live {background: #ea580c; color: #fff; font-size: 0.68rem; font-weight: 700; padding: 2px 8px; border-radius: 999px; display: inline-block; margin-bottom: 5px;}
.rules-box {border: 1px solid rgba(128, 128, 128, 0.28); border-radius: 12px; padding: 16px 18px; margin-bottom: 14px; background: rgba(128, 128, 128, 0.05);}
.lb-row {display: flex; justify-content: space-between; align-items: center; padding: 9px 14px; border-radius: 9px; border: 1px solid rgba(128, 128, 128, 0.24); margin-bottom: 7px; font-size: 0.9rem;}
.lb-row-me {border: 2px solid #ea580c; background: rgba(234, 88, 12, 0.10); font-weight: 600;}
.lb-row-top {border-left: 5px solid #16a34a;}
.footer-spacer {margin-top: 12px;}
@media (max-width: 768px) {
.block-container {padding-left: 0.9rem !important; padding-right: 0.9rem !important;}
.timer-box {font-size: 0.82rem; gap: 6px; padding: 8px 10px;}
.prod-card {min-height: 185px; margin-top: 12px; margin-bottom: 8px;}
}
</style>""",
    unsafe_allow_html=True,
)

# --- GAME SETTINGS ---
STARTING_FUND = 100.0
BASELINE_HEALTH = 55.0
GAME_DURATION_SEC = 4 * 60
SHOCK_INTERVAL_SEC = 55
ANIM_TOTAL_STEPS = 6
SIGNAL_HIGHLIGHT_SEC = 8
TOTAL_SHOCKS = 3

MISSING_SHOCK_PENALTY = {
    1: 30.0,
    2: 20.0,
    3: 10.0,
}

BASE_PRODUCTS = [
    {
        "id": "necklace",
        "name": "Aurelia Goldcraft",
        "tag": "Women's Necklace",
        "share": 30.0,
        "churn": 9.0,
        "rating": 4.6,
    },
    {
        "id": "bag",
        "name": "Vervain Atelier",
        "tag": "Luxury Bag",
        "share": 24.0,
        "churn": 8.0,
        "rating": 4.7,
    },
    {
        "id": "cake",
        "name": "Crème & Crumb",
        "tag": "Bakery Cakes",
        "share": 34.0,
        "churn": 13.0,
        "rating": 4.4,
    },
]


@st.cache_resource
def get_shared_store() -> dict:
    return {
        "lock": threading.Lock(),
        "entries": {},
    }


def record_leaderboard(
    run_id: str,
    player_name: str,
    fund: float,
    shocks_done: int,
    status: str,
):
    store = get_shared_store()
    pnl = round(fund - STARTING_FUND, 2)
    with store["lock"]:
        store["entries"][run_id] = {
            "run_id": run_id,
            "name": player_name.strip() or "Anonymous",
            "pnl": pnl,
            "fund": round(fund, 2),
            "shocks": f"{shocks_done}/{TOTAL_SHOCKS}",
            "status": status,
            "updated_at": datetime.now().strftime("%H:%M:%S"),
            "ts": time.time(),
        }


def get_sorted_leaderboard() -> list[dict]:
    store = get_shared_store()
    with store["lock"]:
        rows = list(store["entries"].values())
    rows.sort(key=lambda r: (-r["pnl"], -r["fund"], r["ts"]))
    return rows


def clear_leaderboard():
    store = get_shared_store()
    with store["lock"]:
        store["entries"].clear()


def _build_shock_pool() -> list[dict]:
    # 10 balanced shocks across Supply Chain (Strait of Hormuz), GST, and Celebrity Wedding
    templates = [
        (
            "Hormuz Transit Delay",
            "Strait of Hormuz shipping slows imported bag hardware; Crème & Crumb cakes see steady local orders.",
            "Avoiding delayed luxury bag shipments while watching local demand helped protect your fund.",
            (+2.0, -1.0, +0.1, +4.0),
            (-4.0, +5.0, -0.3, -8.0),
            (+3.0, -1.0, +0.1, +5.0),
        ),
        (
            "Hormuz Insurance & Fuel Tick",
            "Strait of Hormuz transit costs nudge up; Aurelia Goldcraft and Vervain Atelier adjust pricing while cakes stay calm.",
            "Reading churn and rating shifts across all three lines kept portfolio swings balanced.",
            (-3.0, +3.0, -0.1, -5.0),
            (-4.0, +4.0, -0.2, -7.0),
            (+4.0, -2.0, +0.1, +6.0),
        ),
        (
            "Hormuz Express Restock",
            "Delayed Gulf shipments clear through the Strait of Hormuz, lifting Vervain Atelier bags and Aurelia necklaces.",
            "Backing lines recovering from shipping delays captured balanced round upside.",
            (+5.0, -2.0, +0.2, +8.0),
            (+5.0, -2.0, +0.1, +8.0),
            (-2.0, +2.0, -0.1, -4.0),
        ),
        (
            "Hormuz Ingredient & Clasp Lag",
            "Strait of Hormuz bottlenecks slow imported cake trimmings and bag clasps; Aurelia necklaces hold steady.",
            "Staying clear of lines facing temporary supply friction prevented losses.",
            (+4.0, -2.0, +0.1, +6.0),
            (-4.0, +4.0, -0.2, -7.0),
            (-3.0, +4.0, -0.2, -6.0),
        ),
        (
            "GST Festive Slab Update",
            "GST adjustments on festive goods favor Aurelia Goldcraft necklaces while luxury bags face tighter billing.",
            "Shifting toward lower-churn categories after the GST update improved returns.",
            (+6.0, -3.0, +0.2, +9.0),
            (-5.0, +5.0, -0.2, -8.0),
            (+2.0, -1.0, 0.0, +3.0),
        ),
        (
            "GST Input Credit & Cake Rule",
            "Updated GST rules boost Crème & Crumb bakery margins while Vervain Atelier adjusts invoice terms.",
            "Tracking rating and share shifts after the GST rule change paid off.",
            (-2.0, +2.0, -0.1, -3.0),
            (-3.0, +3.0, -0.1, -5.0),
            (+6.0, -3.0, +0.2, +9.0),
        ),
        (
            "GST Compliance & Luxury Check",
            "Routine GST checks trim Vervain Atelier bag momentum while Aurelia Goldcraft and Crème & Crumb stay active.",
            "Limiting exposure to higher-churn lines during GST checks kept your fund steady.",
            (+3.0, -1.0, +0.1, +5.0),
            (-5.0, +6.0, -0.3, -9.0),
            (+3.0, -1.0, +0.1, +5.0),
        ),
        (
            "Celebrity Wedding Necklace Spotlight",
            "A celebrity bride wears an Aurelia Goldcraft necklace at a star wedding, lifting necklace demand.",
            "Backing Aurelia Goldcraft during the celebrity wedding spotlight generated solid gains.",
            (+7.0, -3.0, +0.2, +11.0),
            (+2.0, -1.0, +0.1, +3.0),
            (-3.0, +2.0, -0.1, -5.0),
        ),
        (
            "Celebrity Wedding Bag & Cake Buzz",
            "Wedding photos feature a Vervain Atelier bag and a Crème & Crumb wedding cake, boosting both brands.",
            "Capturing momentum in the featured wedding bag and cake lines boosted P&L.",
            (-2.0, +2.0, -0.1, -4.0),
            (+6.0, -3.0, +0.2, +10.0),
            (+6.0, -3.0, +0.2, +9.0),
        ),
        (
            "Celebrity Bridal Hamper Moment",
            "A star wedding hamper pairs Aurelia Goldcraft charms, Vervain Atelier pouches, and Crème & Crumb mini-cakes.",
            "Balanced allocation across all three featured wedding products captured steady gains.",
            (+5.0, -2.0, +0.1, +8.0),
            (+4.0, -2.0, +0.1, +7.0),
            (+4.0, -2.0, +0.1, +7.0),
        ),
    ]

    events = []
    for title, news, reason, d_neck, d_bag, d_cake in templates:
        events.append({
            "title": title,
            "news": news,
            "reason": reason,
            "deltas": {
                "necklace": {"share": d_neck[0], "churn": d_neck[1], "rating": d_neck[2], "impact": d_neck[3]},
                "bag": {"share": d_bag[0], "churn": d_bag[1], "rating": d_bag[2], "impact": d_bag[3]},
                "cake": {"share": d_cake[0], "churn": d_cake[1], "rating": d_cake[2], "impact": d_cake[3]},
            },
        })
    return events


SHOCK_POOL = _build_shock_pool()


def _compute_health(share: float, churn: float, rating: float) -> float:
    rating_score = (rating / 5.0) * 100.0
    return round((0.35 * share) + (0.40 * rating_score) + (0.25 * (100.0 - churn)), 2)


def _compute_return_pct(health: float, event_impact: float) -> float:
    raw = 0.25 * (health - BASELINE_HEALTH) + event_impact
    return round(max(-25.0, min(25.0, raw)), 2)


def _compute_live_profit(products: list[dict], allocations: dict[str, float], event_idx: int) -> float:
    session_events = st.session_state.get("session_events", [])
    if event_idx < 0 or event_idx >= len(session_events):
        return 0.0
    ev = session_events[event_idx]
    profit = 0.0
    for prod in products:
        pid = prod["id"]
        d = ev["deltas"][pid]
        health = _compute_health(prod["share"], prod["churn"], prod["rating"])
        ret_pct = _compute_return_pct(health, d["impact"])
        invested = float(allocations.get(pid, 0.0))
        profit += round(invested * (ret_pct / 100.0), 2)
    return round(profit, 2)


def _fmt_delta(val: float, suffix: str = "", invert_good: bool = False) -> str:
    if not val:
        return ""
    is_good = (val < 0) if invert_good else (val > 0)
    cls = "delta-up" if is_good else "delta-down"
    if suffix == "★":
        return f'<span class="{cls}">({val:+.1f}★)</span>'
    return f'<span class="{cls}">({val:+.0f}{suffix})</span>'


def _fmt_clock(seconds: int) -> str:
    mins, secs = divmod(max(0, seconds), 60)
    return f"{mins:02d}:{secs:02d}"


def _alloc_key(pid: str, epoch: int | None = None) -> str:
    ep = st.session_state.alloc_epoch if epoch is None else epoch
    return f"alloc_ep{ep}_{pid}"


def _on_alloc_change(pid: str, w_key: str):
    raw_val = st.session_state.get(w_key, 0.0)
    val = round(max(0.0, float(raw_val if raw_val is not None else 0.0)), 2)
    st.session_state.committed_allocs[pid] = val


def _sync_committed_to_new_epoch(allocs: dict[str, float], clamp_to_fund: bool = True):
    st.session_state.alloc_epoch += 1
    max_allowed = round(float(st.session_state.fund), 2)
    running = 0.0
    next_committed: dict[str, float] = {}
    for prod in st.session_state.products:
        pid = prod["id"]
        val = round(max(0.0, float(allocs.get(pid, 0.0))), 2)
        if clamp_to_fund and round(running + val, 2) > max_allowed:
            val = round(max(0.0, max_allowed - running), 2)
        running = round(running + val, 2)
        next_committed[pid] = val
        st.session_state[_alloc_key(pid)] = val
    st.session_state.committed_allocs = next_committed


def reset_allocations_only():
    zero_map = {p["id"]: 0.0 for p in st.session_state.products}
    _sync_committed_to_new_epoch(zero_map, clamp_to_fund=False)


def init_state():
    defaults = {
        "page": "home",
        "player_name": "",
        "run_id": "",
        "game_start_time": 0.0,
        "last_shock_time": 0.0,
        "shock_index": 0,
        "alloc_epoch": 0,
        "fund": STARTING_FUND,
        "penalty_applied": 0.0,
        "missing_shocks": [],
        "products": [],
        "session_events": [],
        "committed_allocs": {},
        "last_deltas": {},
        "triggered_reasons": [],
        "anim": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def start_game(player_name: str):
    now = time.time()
    clean_name = player_name.strip()
    run_id = f"{clean_name}_{int(now * 1000)}_{random.randint(100, 999)}"
    picked_events = random.sample(SHOCK_POOL, k=min(TOTAL_SHOCKS, len(SHOCK_POOL)))

    st.session_state.player_name = clean_name
    st.session_state.run_id = run_id
    st.session_state.game_start_time = now
    st.session_state.last_shock_time = now
    st.session_state.shock_index = 0
    st.session_state.alloc_epoch = 0
    st.session_state.fund = STARTING_FUND
    st.session_state.penalty_applied = 0.0
    st.session_state.missing_shocks = []
    st.session_state.products = [dict(p) for p in BASE_PRODUCTS]
    st.session_state.session_events = picked_events
    st.session_state.committed_allocs = {p["id"]: 0.0 for p in st.session_state.products}
    for p in st.session_state.products:
        st.session_state[_alloc_key(p["id"], 0)] = 0.0
    st.session_state.last_deltas = {}
    st.session_state.triggered_reasons = []
    st.session_state.anim = None
    st.session_state.page = "play"

    record_leaderboard(run_id, clean_name, STARTING_FUND, 0, "Playing")


def _settle_shock(event_idx: int, allocations: dict[str, float], target_metrics: dict[str, dict[str, float]]):
    ev = st.session_state.session_events[event_idx]
    settled_products = []
    for prod in st.session_state.products:
        pid = prod["id"]
        tgt = target_metrics[pid]
        prod["share"] = tgt["share"]
        prod["churn"] = tgt["churn"]
        prod["rating"] = tgt["rating"]
        settled_products.append(prod)

    round_profit = _compute_live_profit(settled_products, allocations, event_idx)
    st.session_state.last_deltas = ev["deltas"]
    st.session_state.fund = round(max(0.0, st.session_state.fund + round_profit), 2)
    st.session_state.triggered_reasons.append(ev["reason"])
    st.session_state.shock_index += 1
    st.session_state.last_shock_time = time.time()
    st.session_state.anim = None
    _sync_committed_to_new_epoch(allocations, clamp_to_fund=True)

    record_leaderboard(
        st.session_state.run_id,
        st.session_state.player_name,
        st.session_state.fund,
        st.session_state.shock_index,
        "Playing",
    )


def begin_shock_animation(allocations: dict[str, float]):
    idx = st.session_state.shock_index
    if idx >= TOTAL_SHOCKS or st.session_state.anim is not None:
        return

    ev = st.session_state.session_events[idx]
    total_a = round(sum(allocations.values()), 2)
    safe_allocs = (
        dict(allocations)
        if total_a <= round(float(st.session_state.fund), 2) + 1e-6
        else {p["id"]: 0.0 for p in st.session_state.products}
    )

    start_metrics = {}
    target_metrics = {}
    for prod in st.session_state.products:
        pid = prod["id"]
        d = ev["deltas"][pid]
        start_metrics[pid] = {
            "share": prod["share"],
            "churn": prod["churn"],
            "rating": prod["rating"],
        }
        target_metrics[pid] = {
            "share": round(max(1.0, min(95.0, prod["share"] + d["share"])), 1),
            "churn": round(max(1.0, min(90.0, prod["churn"] + d["churn"])), 1),
            "rating": round(max(1.0, min(5.0, prod["rating"] + d["rating"])), 1),
        }

    st.session_state.anim = {
        "event_idx": idx,
        "step": 0,
        "total_steps": ANIM_TOTAL_STEPS,
        "allocations": safe_allocs,
        "start": start_metrics,
        "target": target_metrics,
    }


def step_shock_animation(current_allocations: dict[str, float]):
    anim = st.session_state.anim
    if not anim:
        return

    total_live = round(sum(current_allocations.values()), 2)
    if total_live <= round(float(st.session_state.fund), 2) + 1e-6:
        anim["allocations"] = dict(current_allocations)

    next_step = anim["step"] + 1
    total_steps = anim["total_steps"]

    if next_step >= total_steps:
        _settle_shock(anim["event_idx"], anim["allocations"], anim["target"])
        return

    frac = next_step / total_steps
    for prod in st.session_state.products:
        pid = prod["id"]
        s_val = anim["start"][pid]
        t_val = anim["target"][pid]
        prod["share"] = round(s_val["share"] + (t_val["share"] - s_val["share"]) * frac, 1)
        prod["churn"] = round(s_val["churn"] + (t_val["churn"] - s_val["churn"]) * frac, 1)
        prod["rating"] = round(s_val["rating"] + (t_val["rating"] - s_val["rating"]) * frac, 1)

    anim["step"] = next_step


def finalize_submission(allocations: dict[str, float], early: bool = False):
    if st.session_state.anim is not None:
        anim = st.session_state.anim
        total_live = round(sum(allocations.values()), 2)
        active_allocs = (
            allocations if total_live <= round(float(st.session_state.fund), 2) + 1e-6 else anim["allocations"]
        )
        _settle_shock(anim["event_idx"], active_allocs, anim["target"])

    safe_allocs = (
        allocations
        if round(sum(allocations.values()), 2) <= round(float(st.session_state.fund), 2) + 1e-6
        else {p["id"]: 0.0 for p in st.session_state.products}
    )

    if early and st.session_state.shock_index < TOTAL_SHOCKS:
        missed = [s_num for s_num in range(st.session_state.shock_index + 1, TOTAL_SHOCKS + 1)]
        penalty = sum(MISSING_SHOCK_PENALTY[s_num] for s_num in missed)
        st.session_state.missing_shocks = missed
        st.session_state.penalty_applied = round(penalty, 2)
        st.session_state.fund = round(max(0.0, st.session_state.fund - penalty), 2)
    else:
        while st.session_state.shock_index < TOTAL_SHOCKS:
            begin_shock_animation(safe_allocs)
            anim = st.session_state.anim
            _settle_shock(anim["event_idx"], anim["allocations"], anim["target"])

    record_leaderboard(
        st.session_state.run_id,
        st.session_state.player_name,
        st.session_state.fund,
        st.session_state.shock_index,
        "Finished",
    )
    st.session_state.page = "results"


def render_leaderboard_rows(rows: list[dict], highlight_run_id: str | None = None):
    if not rows:
        st.info("No entries on the leaderboard yet.")
        return

    for idx, row in enumerate(rows, start=1):
        is_me = bool(highlight_run_id and row["run_id"] == highlight_run_id)
        row_cls = "lb-row"
        if idx == 1:
            row_cls += " lb-row-top"
        if is_me:
            row_cls += " lb-row-me"

        medal = "🥇 " if idx == 1 else ("🥈 " if idx == 2 else ("🥉 " if idx == 3 else f"#{idx} "))
        pnl_txt = f"+${row['pnl']:.2f}" if row["pnl"] >= 0 else f"-${abs(row['pnl']):.2f}"
        me_tag = " *(You)*" if is_me else ""
        st.markdown(
            f'<div class="{row_cls}">'
            f'<span><strong>{medal}{row["name"]}</strong>{me_tag} · <small>{row["status"]} ({row["shocks"]})</small></span>'
            f'<span><strong>P&amp;L: {pnl_txt}</strong> · Fund: ${row["fund"]:.2f}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )


init_state()

# ==========================================
# PAGE 1: RULES & REGULATIONS + PLAYER NAME
# ==========================================
if st.session_state.page == "home":
    st.title(f"⚡ {GAME_TITLE}")
    st.markdown(
        """
        <div class="rules-box">
            <h4 style="margin-top:0;">Rules &amp; Regulations</h4>
            <ul style="margin-bottom:0; line-height:1.6;">
                <li><strong>Starting Fund &amp; Timer:</strong> You start with <strong>$100.00</strong> for a <strong>4-minute</strong> session with <strong>3 randomized market shocks</strong>.</li>
                <li><strong>Products:</strong> Allocate across <strong>Aurelia Goldcraft</strong> (Women's Necklace), <strong>Vervain Atelier</strong> (Luxury Bag), and <strong>Crème &amp; Crumb</strong> (Bakery Cakes).</li>
                <li><strong>Reset &amp; Early Submit:</strong> <strong>Reset</strong> clears your allocations to <code>$0.00</code> without restarting the game. Submitting early applies penalties (<code>-$30</code> / <code>-$20</code> / <code>-$10</code>) for unplayed shocks.</li>
                <li><strong>Winning Rule:</strong> There is no fixed target—<strong>the highest profit on the leaderboard wins</strong>.</li>
            </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )

    entered_name = st.text_input(
        "Enter Your Name",
        value=st.session_state.player_name,
        placeholder="Type your name to start...",
    )
    if st.button("Start Game", type="primary"):
        if not entered_name.strip():
            st.warning("Please enter your name before starting.")
        else:
            start_game(entered_name)
            st.rerun()

# ==========================================
# PAGE 2: 3 CARDS + 4-MIN TIMER + LIVE SHOCK PROFIT
# ==========================================
elif st.session_state.page == "play":
    session_events = st.session_state.session_events
    now = time.time()

    current_allocs = {
        p["id"]: round(max(0.0, float(st.session_state.committed_allocs.get(p["id"], 0.0))), 2)
        for p in st.session_state.products
    }

    game_left = max(0, int(GAME_DURATION_SEC - (now - st.session_state.game_start_time)))
    if game_left == 0:
        finalize_submission(current_allocs, early=False)
        st.rerun()

    since_shock = now - st.session_state.last_shock_time
    shock_left = max(0, int(SHOCK_INTERVAL_SEC - since_shock))

    if st.session_state.anim is None and shock_left == 0 and st.session_state.shock_index < TOTAL_SHOCKS:
        begin_shock_animation(current_allocs)
        st.rerun()

    is_settling = st.session_state.anim is not None
    shock_flash = is_settling or (st.session_state.shock_index > 0 and since_shock <= SIGNAL_HIGHLIGHT_SEC)
    pnl_now = round(st.session_state.fund - STARTING_FUND, 2)

    if is_settling:
        next_shock_txt = f"Settling ({st.session_state.anim['step']}/{st.session_state.anim['total_steps']})"
    elif st.session_state.shock_index < TOTAL_SHOCKS:
        next_shock_txt = f"{shock_left}s"
    else:
        next_shock_txt = "Done"

    timer_html = (
        f'<div class="timer-box">'
        f'<span><strong>{st.session_state.player_name}</strong></span>'
        f'<span>Fund: <strong>${st.session_state.fund:.2f}</strong> ({pnl_now:+.2f})</span>'
        f'<span>Shocks: <strong>{st.session_state.shock_index}/{TOTAL_SHOCKS}</strong> (next: {next_shock_txt})</span>'
        f'<span>Timer: <span class="clock-pill">⏱ {_fmt_clock(game_left)}</span></span>'
        f'</div>'
    )
    st.markdown(timer_html, unsafe_allow_html=True)

    active_ev_idx = st.session_state.anim["event_idx"] if is_settling else (st.session_state.shock_index - 1)
    if 0 <= active_ev_idx < len(session_events):
        ev = session_events[active_ev_idx]
        if is_settling:
            tag_txt = "🔄 SHOCK IN PROGRESS — METRICS SHIFTING LIVE"
        elif shock_flash:
            tag_txt = "🚨 LIVE SHOCK SIGNAL — METRICS SETTLED"
        else:
            tag_txt = "⚡ LATEST SHOCK"
        st.markdown(
            f'<div class="shock-banner"><strong>{tag_txt}:</strong> {ev["title"]} — {ev["news"]}</div>',
            unsafe_allow_html=True,
        )

    active_deltas = session_events[active_ev_idx]["deltas"] if 0 <= active_ev_idx < len(session_events) else {}
    live_allocations: dict[str, float] = {}

    card_cols = st.columns(3)
    for col, prod in zip(card_cols, st.session_state.products):
        pid = prod["id"]
        d = active_deltas.get(pid, {})
        changed = bool(shock_flash and (d.get("share") or d.get("churn") or d.get("rating")))

        with col:
            if is_settling and changed:
                badge_html = '<span class="badge-live">🔄 SHIFTING</span>'
            elif changed:
                badge_html = '<span class="badge-live">⚡ SETTLED</span>'
            else:
                badge_html = ""
            active_cls = "prod-card prod-card-active" if changed else "prod-card"
            card_html = (
                f'<div class="{active_cls}">'
                f'<div>{badge_html}<div class="prod-title">{prod["name"]}</div><div class="prod-tag">{prod["tag"]}</div></div>'
                f'<div>'
                f'<div class="metric-row"><span>Share</span><span><strong>{prod["share"]:.1f}%</strong> {_fmt_delta(d.get("share", 0.0), "%")}</span></div>'
                f'<div class="metric-row"><span>Churn</span><span><strong>{prod["churn"]:.1f}%</strong> {_fmt_delta(d.get("churn", 0.0), "%", invert_good=True)}</span></div>'
                f'<div class="metric-row"><span>Rating</span><span><strong>{prod["rating"]:.1f}★</strong> {_fmt_delta(d.get("rating", 0.0), "★")}</span></div>'
                f'</div>'
                f'</div>'
            )
            st.markdown(card_html, unsafe_allow_html=True)

            w_key = _alloc_key(pid)
            entered = st.number_input(
                f"{prod['name']} ($)",
                min_value=0.0,
                step=1.0,
                key=w_key,
                on_change=_on_alloc_change,
                args=(pid, w_key),
                label_visibility="collapsed",
            )
            val_now = round(max(0.0, float(entered if entered is not None else 0.0)), 2)
            st.session_state.committed_allocs[pid] = val_now
            live_allocations[pid] = val_now

    total_alloc = round(sum(live_allocations.values()), 2)
    fund_rounded = round(float(st.session_state.fund), 2)
    cash_left = round(fund_rounded - total_alloc, 2)
    over_limit = cash_left < -0.005

    calc_allocs = live_allocations if not over_limit else {p["id"]: 0.0 for p in st.session_state.products}
    live_shock_profit = _compute_live_profit(st.session_state.products, calc_allocs, active_ev_idx)
    projected_fund = round(max(0.0, fund_rounded + live_shock_profit), 2)

    st.markdown('<div class="footer-spacer"></div>', unsafe_allow_html=True)
    foot_l, foot_mid, foot_r = st.columns([2.5, 1.0, 0.7])
    foot_l.markdown(
        f"Allocated: **\\${total_alloc:.2f}** · Cash Left: **\\${cash_left:.2f}** · "
        f"Live Shock P&L: **\\${live_shock_profit:+.2f}** (Proj. Fund: **\\${projected_fund:.2f}**)"
    )
    if foot_mid.button("Submit Early", type="primary", use_container_width=True):
        finalize_submission(live_allocations, early=True)
        st.rerun()
    if foot_r.button("Reset", use_container_width=True):
        reset_allocations_only()
        st.rerun()

    err_slot = st.empty()
    if over_limit:
        err_slot.error("Total allocation exceeds available fund.")
    else:
        err_slot.empty()

    if st.session_state.page == "play":
        time.sleep(1)
        if st.session_state.anim is not None:
            step_shock_animation(live_allocations)
        st.rerun()

# ==========================================
# PAGE 3: FINAL P&L + PLAYER LEADERBOARD (AFTER GAME COMPLETES)
# ==========================================
elif st.session_state.page == "results":
    pnl = round(st.session_state.fund - STARTING_FUND, 2)
    lb_rows = get_sorted_leaderboard()
    leader_name = lb_rows[0]["name"] if lb_rows else st.session_state.player_name

    st.title("🏁 Game Complete — Leaderboard")
    if pnl >= 0:
        st.subheader(f"{st.session_state.player_name} · Profit: +${pnl:.2f} (Final Fund: ${st.session_state.fund:.2f})")
    else:
        st.subheader(f"{st.session_state.player_name} · Loss: -${abs(pnl):.2f} (Final Fund: ${st.session_state.fund:.2f})")

    st.info(f"Highest profit wins — current #1: **{leader_name}**.")

    if st.session_state.penalty_applied > 0:
        missed_str = ", ".join(f"Shock {s}" for s in st.session_state.missing_shocks)
        st.markdown(f"* Early submission penalty of **-${st.session_state.penalty_applied:.0f}** applied for missing {missed_str}.")

    for r in st.session_state.triggered_reasons[:2]:
        st.markdown(f"* {r}")

    st.markdown("### 🏆 Standings")
    render_leaderboard_rows(lb_rows, highlight_run_id=st.session_state.run_id)

    if st.button("New Player", type="primary"):
        st.session_state.page = "home"
        st.rerun()
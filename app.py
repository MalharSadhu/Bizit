import random
import time
import streamlit as st

st.set_page_config(
    page_title="Market Signal Game",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """<style>
#MainMenu {visibility: hidden;}
header {visibility: hidden;}
footer {visibility: hidden;}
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
.footer-spacer {margin-top: 12px;}
@media (max-width: 768px) {
.block-container {padding-left: 0.9rem !important; padding-right: 0.9rem !important;}
.timer-box {font-size: 0.82rem; gap: 6px; padding: 8px 10px;}
.prod-card {min-height: 185px; margin-top: 12px; margin-bottom: 8px;}
}
</style>""",
    unsafe_allow_html=True,
)

# --- GAME SETTINGS (HIDDEN FROM PLAYERS) ---
STARTING_FUND = 100.0
WINNING_PROFIT = 38.0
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


def _build_fnb_pool() -> list[dict]:
    # 30 distinct shocks for Food & Beverages: fizzlite, crispbites, dailyoat
    templates = [
        ("Heatwave Surge", "Hot weather spikes cold drink demand while salty snacks dip.", "Backing lower-churn, rising-demand products captured the heatwave lift.", (+6.0, -3.0, +0.2, +10.0), (-4.0, +5.0, -0.3, -8.0), (+2.0, -1.0, +0.1, +4.0)),
        ("Batch Recall Buzz", "Freshness complaints hit salted snacks; shoppers shift to plant milk.", "Higher churn and rating drops hurt snack positions, while low-churn lines held stronger.", (0.0, 0.0, 0.0, 0.0), (-7.0, +11.0, -0.7, -13.0), (+6.0, -3.0, +0.2, +10.0)),
        ("Cafe Menu Rollout", "Cafes expand plant-milk options; cola growth cools slightly.", "Tracking shifting market share and ratings helped capture late-round gains.", (-3.0, +3.0, -0.1, -5.0), (+2.0, -2.0, +0.1, +3.0), (+7.0, -4.0, +0.2, +12.0)),
        ("Sugar Tax Rumor", "Policy talk targets sugary sodas; zero-sugar cola holds better.", "Lower-churn and steady-rating products weathered regulatory noise better.", (-5.0, +6.0, -0.3, -9.0), (-3.0, +4.0, -0.2, -6.0), (+5.0, -2.0, +0.2, +9.0)),
        ("Festival Weekend Rush", "Weekend gatherings lift snacks and zero-sugar drinks together.", "Allocating to rising share with controlled churn boosted returns.", (+5.0, -2.0, +0.1, +8.0), (+5.0, -2.0, +0.1, +7.0), (-2.0, +2.0, -0.1, -3.0)),
        ("Packaging Seal Glitch", "Minor lid leak complaints hit plant milk; cola stays strong.", "Reacting to churn/rating shifts prevented overexposure to affected lines.", (+4.0, -2.0, +0.1, +7.0), (+1.0, 0.0, 0.0, +2.0), (-6.0, +9.0, -0.5, -11.0)),
        ("Fitness Influencer Trend", "Creators spotlight plant milk and light drinks for morning routines.", "Following positive rating and share momentum captured trend upside.", (+4.0, -2.0, +0.2, +7.0), (-5.0, +6.0, -0.3, -9.0), (+6.0, -3.0, +0.2, +11.0)),
        ("Corn Syrup Price Spike", "Corn cost jumps pressure snack margins; plant milk gains ground.", "Avoiding high-churn products under cost pressure protected your fund.", (-2.0, +2.0, -0.1, -4.0), (-6.0, +8.0, -0.4, -11.0), (+5.0, -2.0, +0.1, +9.0)),
        ("Convenience Store Promo", "End-cap promos boost cola and snack impulse buys.", "Backing lines with rising demand and solid ratings drove gains.", (+7.0, -3.0, +0.2, +11.0), (+4.0, -2.0, +0.1, +6.0), (-3.0, +2.0, -0.1, -4.0)),
        ("Dairy Supply Tightening", "Farm supply tightens for dairy-adjacent lines; cola edges ahead.", "Shifting funds toward lower churn and higher share improved outcomes.", (+5.0, -2.0, +0.1, +8.0), (-2.0, +2.0, -0.1, -3.0), (-5.0, +7.0, -0.4, -9.0)),
        ("Cold Brew Crossover", "Iced coffee fans test plant milk and zero-sugar fizz.", "Spotting rating gains early helped capture mid-round upside.", (+3.0, -1.0, +0.1, +6.0), (-4.0, +4.0, -0.2, -7.0), (+6.0, -3.0, +0.2, +10.0)),
        ("Crunch Texture Praise", "Reviews praise extra-crunchy snack batches while drinks stay flat.", "Tracking rating and share upgrades pointed to the strongest mover.", (-1.0, +1.0, 0.0, -2.0), (+7.0, -4.0, +0.3, +12.0), (-2.0, +2.0, -0.1, -3.0)),
        ("Monsoon Humidity Dip", "Rainy weather trims cold soda impulse buys temporarily.", "Cutting exposure to dipping share and rising churn reduced downside.", (-5.0, +5.0, -0.2, -8.0), (+3.0, -1.0, +0.1, +5.0), (+2.0, -1.0, +0.1, +4.0)),
        ("Grocery Loyalty Drop", "Supermarket app discounts favor plant milk and snacks.", "Allocating to rising market share and lower churn paid off.", (+1.0, 0.0, 0.0, +1.0), (+5.0, -2.0, +0.1, +8.0), (+6.0, -3.0, +0.2, +10.0)),
        ("Carbonation Shortage", "CO2 supply bottleneck slows fizzy drink bottling.", "Moving away from supply-constrained share drops kept funds safer.", (-7.0, +9.0, -0.5, -12.0), (+4.0, -2.0, +0.1, +7.0), (+5.0, -2.0, +0.1, +8.0)),
        ("Late-Night Study Spree", "Exam week drives snack and light-drink orders.", "Backing lower-churn, higher-rating picks captured steady gains.", (+5.0, -2.0, +0.1, +8.0), (+4.0, -2.0, +0.1, +6.0), (-2.0, +1.0, 0.0, -3.0)),
        ("Organic Label Scrutiny", "Labeling debate hits plant milk; cola and snacks stay calm.", "Protecting capital from rating and churn hits kept returns positive.", (+3.0, -1.0, +0.1, +5.0), (+2.0, -1.0, 0.0, +4.0), (-6.0, +8.0, -0.4, -10.0)),
        ("Sports Match Surge", "Big match broadcasts boost snack bowls and cold beverages.", "Concentrating on rising demand lines lifted round performance.", (+6.0, -3.0, +0.2, +10.0), (+6.0, -3.0, +0.2, +9.0), (-3.0, +2.0, -0.1, -5.0)),
        ("Retail Shelf Audit", "Low-selling SKUs lose prime shelf spots in one category.", "Reading share and churn signals accurately avoided laggards.", (+2.0, -1.0, +0.1, +3.0), (-6.0, +8.0, -0.4, -10.0), (+5.0, -2.0, +0.2, +9.0)),
        ("Clean Ingredient Push", "Shoppers favor minimal-ingredient plant milk over snacks.", "Favoring strong ratings and falling churn drove gains.", (+2.0, -1.0, 0.0, +3.0), (-5.0, +6.0, -0.3, -8.0), (+7.0, -3.0, +0.2, +12.0)),
        ("Summer Roadtrip Wave", "Highway travel lifts grab-and-go drinks and snacks.", "Backing rising market share with low churn captured the wave.", (+6.0, -2.0, +0.2, +9.0), (+5.0, -2.0, +0.1, +8.0), (-3.0, +2.0, -0.1, -4.0)),
        ("Flavor Fatigue Dip", "Repeat buyers pause on one snack line; plant milk rises.", "Adjusting allocations after rating drops avoided drag.", (-1.0, +1.0, 0.0, -1.0), (-5.0, +7.0, -0.3, -9.0), (+6.0, -2.0, +0.2, +10.0)),
        ("Vending Machine Upgrade", "Smart vending rollout favors fast-turning zero-sugar drinks.", "Tracking share and rating gains helped capture the upside.", (+7.0, -3.0, +0.2, +11.0), (-2.0, +2.0, -0.1, -3.0), (+2.0, -1.0, +0.1, +4.0)),
        ("Spice Blend Backlash", "New seasoning gets mixed reviews; drinks gain share.", "Stepping clear of rising churn and rating dips protected funds.", (+4.0, -2.0, +0.1, +7.0), (-7.0, +10.0, -0.6, -12.0), (+3.0, -1.0, +0.1, +5.0)),
        ("Brunch Trend Boom", "Weekend brunch demand lifts plant milk and light drinks.", "Following positive momentum across share and ratings paid off.", (+4.0, -1.0, +0.1, +7.0), (-3.0, +3.0, -0.2, -5.0), (+6.0, -3.0, +0.2, +10.0)),
        ("Freight Rate Hike", "Higher trucking rates squeeze high-volume snack margins.", "Avoiding high-churn lines facing cost headwinds kept returns strong.", (-1.0, +1.0, 0.0, -2.0), (-6.0, +9.0, -0.5, -11.0), (+4.0, -2.0, +0.1, +7.0)),
        ("Zero-Sugar Buzz", "Health-conscious buyers try zero-sugar cola in droves.", "Backing strong rating and share momentum captured solid profit.", (+8.0, -4.0, +0.3, +12.0), (-3.0, +3.0, -0.2, -5.0), (+1.0, -1.0, +0.1, +2.0)),
        ("Regional Co-op Deal", "Regional co-ops feature plant milk and snacks on flyers.", "Allocating to rising demand lines boosted round returns.", (+1.0, 0.0, 0.0, +2.0), (+4.0, -2.0, +0.1, +6.0), (+6.0, -3.0, +0.2, +9.0)),
        ("Heat Index Spike", "Sudden afternoon heat drives cold beverage replenishment.", "Moving into rising-share, lower-churn products lifted P&L.", (+7.0, -3.0, +0.2, +11.0), (-4.0, +5.0, -0.3, -8.0), (+2.0, -1.0, +0.1, +4.0)),
        ("Shelf-Life Praise", "Longer-lasting batches boost buyer confidence in plant milk.", "Reading churn and rating improvements accurately drove gains.", (+1.0, -1.0, 0.0, +2.0), (-3.0, +3.0, -0.2, -5.0), (+7.0, -4.0, +0.2, +12.0)),
    ]

    events = []
    for title, news, reason, d1, d2, d3 in templates:
        events.append({
            "title": title,
            "news": news,
            "reason": reason,
            "deltas": {
                "fizzlite": {"share": d1[0], "churn": d1[1], "rating": d1[2], "impact": d1[3]},
                "crispbites": {"share": d2[0], "churn": d2[1], "rating": d2[2], "impact": d2[3]},
                "dailyoat": {"share": d3[0], "churn": d3[1], "rating": d3[2], "impact": d3[3]},
            },
        })
    return events


def _build_electronics_pool() -> list[dict]:
    # 30 distinct shocks for Electronics: pulsephone, soundpods, notetab
    templates = [
        ("Freight Bottleneck", "Shipping delays slow phones and tablets; compact earbuds move fast.", "Backing lower-churn hardware with positive momentum outperformed delayed lines.", (-3.0, +4.0, -0.2, -6.0), (+4.0, -2.0, +0.1, +8.0), (-5.0, +6.0, -0.3, -10.0)),
        ("Battery Drain Patch", "A phone firmware bug raises churn; earbuds and tablets stay steady.", "Avoiding high-churn products after rating drops protected your fund from losses.", (-6.0, +10.0, -0.6, -12.0), (+3.0, -2.0, +0.1, +6.0), (+3.0, -2.0, +0.2, +5.0)),
        ("Campus Tech Wave", "Student demand lifts tablets and earbuds ahead of term.", "Allocating toward rising market share and strong ratings drove final-round returns.", (+1.0, -1.0, +0.1, +2.0), (+4.0, -2.0, +0.1, +7.0), (+8.0, -4.0, +0.3, +13.0)),
        ("Audio Codec Review", "Tech reviewers praise low-latency earbuds; phone demand stays flat.", "Capturing rating and share upgrades on earbuds boosted returns.", (-1.0, +1.0, 0.0, -2.0), (+7.0, -3.0, +0.2, +12.0), (-2.0, +2.0, -0.1, -3.0)),
        ("Display Panel Shortage", "Large screen panels tighten supply; earbuds surge ahead.", "Shifting away from share drops and higher churn kept funds protected.", (-4.0, +5.0, -0.2, -7.0), (+6.0, -3.0, +0.2, +10.0), (-6.0, +8.0, -0.4, -11.0)),
        ("Stylus Update Buzz", "Note-taking tablet update sparks strong buyer interest.", "Backing rising market share with solid ratings paid off.", (-2.0, +2.0, -0.1, -3.0), (+2.0, -1.0, +0.1, +4.0), (+7.0, -3.0, +0.2, +11.0)),
        ("Pocket Gear Craze", "Lightweight everyday carry gadgets trend across social feeds.", "Tracking lower churn and rising share captured momentum.", (+2.0, -1.0, +0.1, +3.0), (+7.0, -4.0, +0.3, +12.0), (-3.0, +3.0, -0.2, -5.0)),
        ("Overheat Complaint", "Thermal complaints hit flagship phones; tablets and earbuds gain.", "Reacting to rating drops and rising churn prevented losses.", (-7.0, +10.0, -0.6, -12.0), (+4.0, -2.0, +0.1, +7.0), (+3.0, -2.0, +0.1, +5.0)),
        ("Remote Work Bundle", "Hybrid workers pick up study tablets and wireless earbuds.", "Allocating to rising demand lines lifted round performance.", (+1.0, -1.0, 0.0, +1.0), (+5.0, -2.0, +0.2, +8.0), (+6.0, -3.0, +0.2, +10.0)),
        ("Charging Case Recall", "Minor case defect slows one earbud line while phones steady.", "Avoiding churn spikes and rating dips protected your capital.", (+3.0, -1.0, +0.1, +5.0), (-6.0, +9.0, -0.5, -11.0), (+2.0, -1.0, +0.1, +4.0)),
        ("Flash Sale Surge", "Weekend online deals lift phones and earbuds together.", "Backing rising share with controlled churn drove gains.", (+6.0, -2.0, +0.2, +9.0), (+5.0, -2.0, +0.1, +8.0), (-2.0, +2.0, -0.1, -3.0)),
        ("Split-Screen Praise", "Productivity reviewers highlight multitasking on tablets.", "Following rating and share gains captured strong returns.", (-2.0, +2.0, -0.1, -3.0), (+2.0, -1.0, 0.0, +3.0), (+7.0, -3.0, +0.2, +12.0)),
        ("Chip Wafer Allocation", "Semiconductor fab shift favors high-margin mobile chips.", "Reading share and churn shifts accurately improved outcomes.", (+6.0, -3.0, +0.2, +10.0), (-2.0, +2.0, -0.1, -3.0), (-4.0, +5.0, -0.2, -7.0)),
        ("Commuter Noise Buzz", "Active noise cancellation lifts earbud adoption on transit.", "Backing lower-churn, higher-rating hardware boosted P&L.", (-1.0, +1.0, 0.0, -1.0), (+7.0, -3.0, +0.2, +12.0), (-2.0, +2.0, -0.1, -3.0)),
        ("App Compatibility Lag", "Some productivity apps lag on tablets; earbuds stay brisk.", "Cutting exposure to rising churn and rating dips paid off.", (-1.0, +1.0, 0.0, +1.0), (+4.0, -2.0, +0.1, +7.0), (-6.0, +8.0, -0.4, -10.0)),
        ("Trade-In Bonus Week", "Carrier trade-in perks boost smartphone upgrades.", "Allocating toward rising market share captured the surge.", (+7.0, -3.0, +0.2, +11.0), (-2.0, +2.0, -0.1, -3.0), (-2.0, +2.0, -0.1, -4.0)),
        ("Longer Battery Life Tip", "Users highlight multi-day endurance on compact gear.", "Tracking churn and rating strength drove positive returns.", (+2.0, -1.0, +0.1, +3.0), (+6.0, -3.0, +0.2, +10.0), (+3.0, -1.0, +0.1, +5.0)),
        ("Accessory Bundle Deal", "Bundle offers pair tablets with audio gear for students.", "Backing rising share lines lifted round results.", (+1.0, 0.0, 0.0, +2.0), (+5.0, -2.0, +0.1, +8.0), (+6.0, -3.0, +0.2, +10.0)),
        ("Glare Screen Critique", "Outdoor glare feedback slows tablet pickups briefly.", "Moving clear of rating and churn headwinds protected funds.", (+2.0, -1.0, +0.1, +4.0), (+3.0, -1.0, +0.1, +5.0), (-6.0, +8.0, -0.4, -10.0)),
        ("Fast-Charge Hype", "Rapid-charge demos draw crowd interest to phones.", "Following share and rating momentum paid off.", (+6.0, -3.0, +0.2, +10.0), (-2.0, +1.0, 0.0, -2.0), (-2.0, +2.0, -0.1, -3.0)),
        ("Lightweight Form Factor", "Slimmer tablet chassis wins back mobile buyers.", "Capturing share and rating improvements boosted returns.", (-2.0, +2.0, -0.1, -3.0), (+2.0, -1.0, 0.0, +3.0), (+7.0, -3.0, +0.2, +11.0)),
        ("Bluetooth Stability Hit", "Pairing hiccups hit earbuds; phones and tablets hold.", "Avoiding high-churn products after rating drops kept funds safe.", (+3.0, -1.0, +0.1, +5.0), (-6.0, +9.0, -0.5, -11.0), (+3.0, -1.0, +0.1, +5.0)),
        ("Creator Studio Push", "Digital sketchers adopt tablets for note and design work.", "Backing rising demand and strong ratings drove gains.", (-2.0, +2.0, -0.1, -3.0), (+2.0, -1.0, 0.0, +3.0), (+8.0, -4.0, +0.3, +12.0)),
        ("Pocket Audio Boom", "Compact earbuds lead gift and impulse tech buys.", "Allocating to lower churn and rising share lifted P&L.", (-1.0, +1.0, 0.0, -2.0), (+7.0, -3.0, +0.2, +12.0), (-2.0, +2.0, -0.1, -3.0)),
        ("Carrier Stock Delay", "Retail carrier restock lags slow phone sales.", "Shifting away from share drops protected your fund.", (-6.0, +8.0, -0.4, -10.0), (+4.0, -2.0, +0.1, +7.0), (+3.0, -2.0, +0.1, +6.0)),
        ("Exam Prep Demand", "Students buy tablets and earbuds ahead of finals.", "Tracking rising share and ratings captured late gains.", (+1.0, -1.0, 0.0, +1.0), (+4.0, -2.0, +0.1, +7.0), (+7.0, -3.0, +0.2, +11.0)),
        ("Camera Upgrade Buzz", "Low-light camera upgrades lift smartphone interest.", "Backing positive momentum and lower churn paid off.", (+7.0, -3.0, +0.2, +11.0), (-2.0, +2.0, -0.1, -3.0), (-2.0, +2.0, -0.1, -3.0)),
        ("Fit Tip Upgrade", "New ear-tip sizes improve comfort and cut returns.", "Following churn reduction and rating gains boosted returns.", (-1.0, +1.0, 0.0, -1.0), (+6.0, -3.0, +0.2, +10.0), (-1.0, +1.0, 0.0, -2.0)),
        ("Desk Setup Trend", "Clean desk setups boost tablets and wireless audio.", "Allocating toward rising market share lifted round P&L.", (+1.0, 0.0, 0.0, +2.0), (+5.0, -2.0, +0.1, +8.0), (+6.0, -3.0, +0.2, +9.0)),
        ("Firmware Polish Wave", "Smooth software update lifts ratings across tablets.", "Reading rating and churn shifts accurately drove returns.", (-1.0, +1.0, 0.0, -2.0), (+2.0, -1.0, +0.1, +4.0), (+7.0, -3.0, +0.2, +11.0)),
    ]

    events = []
    for title, news, reason, d1, d2, d3 in templates:
        events.append({
            "title": title,
            "news": news,
            "reason": reason,
            "deltas": {
                "pulsephone": {"share": d1[0], "churn": d1[1], "rating": d1[2], "impact": d1[3]},
                "soundpods": {"share": d2[0], "churn": d2[1], "rating": d2[2], "impact": d2[3]},
                "notetab": {"share": d3[0], "churn": d3[1], "rating": d3[2], "impact": d3[3]},
            },
        })
    return events


INDUSTRIES = {
    "Food & Beverages": {
        "products": [
            {"id": "fizzlite", "name": "FizzLite Cola", "tag": "Zero-Sugar Drink", "share": 28.0, "churn": 9.0, "rating": 4.5},
            {"id": "crispbites", "name": "CrispBites Chips", "tag": "Salted Snacks", "share": 36.0, "churn": 15.0, "rating": 4.1},
            {"id": "dailyoat", "name": "DailyOat Milk", "tag": "Plant Milk", "share": 18.0, "churn": 8.0, "rating": 4.7},
        ],
        "shock_pool": _build_fnb_pool(),
    },
    "Electronics": {
        "products": [
            {"id": "pulsephone", "name": "PulsePhone 5G", "tag": "Smartphone", "share": 34.0, "churn": 13.0, "rating": 4.3},
            {"id": "soundpods", "name": "SoundPods Pro", "tag": "Wireless Earbuds", "share": 24.0, "churn": 7.0, "rating": 4.7},
            {"id": "notetab", "name": "NoteTab Air", "tag": "Study Tablet", "share": 20.0, "churn": 11.0, "rating": 4.4},
        ],
        "shock_pool": _build_electronics_pool(),
    },
}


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
        "industry": "Food & Beverages",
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


def start_game(industry_name: str):
    now = time.time()
    pool = INDUSTRIES[industry_name]["shock_pool"]
    picked_events = random.sample(pool, k=min(TOTAL_SHOCKS, len(pool)))

    st.session_state.industry = industry_name
    st.session_state.game_start_time = now
    st.session_state.last_shock_time = now
    st.session_state.shock_index = 0
    st.session_state.alloc_epoch = 0
    st.session_state.fund = STARTING_FUND
    st.session_state.penalty_applied = 0.0
    st.session_state.missing_shocks = []
    st.session_state.products = [dict(p) for p in INDUSTRIES[industry_name]["products"]]
    st.session_state.session_events = picked_events
    st.session_state.committed_allocs = {p["id"]: 0.0 for p in st.session_state.products}
    for p in st.session_state.products:
        st.session_state[_alloc_key(p["id"], 0)] = 0.0
    st.session_state.last_deltas = {}
    st.session_state.triggered_reasons = []
    st.session_state.anim = None
    st.session_state.page = "play"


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

    st.session_state.page = "results"


init_state()

# ==========================================
# PAGE 1: INDUSTRY DROPDOWN ONLY
# ==========================================
if st.session_state.page == "home":
    st.title("⚡ Market Signal Game")
    chosen = st.selectbox(
        "Select Industry",
        options=list(INDUSTRIES.keys()),
        index=list(INDUSTRIES.keys()).index(st.session_state.industry),
    )
    if st.button("Start 4-Min Game", type="primary"):
        start_game(chosen)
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
        f'<span><strong>{st.session_state.industry}</strong></span>'
        f'<span>Fund: <strong>${st.session_state.fund:.2f}</strong> ({pnl_now:+.2f})</span>'
        f'<span>Shocks: <strong>{st.session_state.shock_index}/{TOTAL_SHOCKS}</strong> (next: {next_shock_txt})</span>'
        f'<span>Timer: <span class="clock-pill">⏱ {_fmt_clock(game_left)}</span></span>'
        f'</div>'
    )
    st.markdown(timer_html, unsafe_allow_html=True)

    active_ev_idx = st.session_state.anim["event_idx"] if is_settling else (st.session_state.shock_index - 1)
    if active_ev_idx >= 0 and active_ev_idx < len(session_events):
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
# PAGE 3: FINAL P&L + 1-2 REASONS (NO TABLE)
# ==========================================
elif st.session_state.page == "results":
    pnl = round(st.session_state.fund - STARTING_FUND, 2)
    won = pnl >= WINNING_PROFIT

    st.title("🏁 Final Result")
    if pnl >= 0:
        st.subheader(f"Profit: +${pnl:.2f} (Final Fund: ${st.session_state.fund:.2f})")
    else:
        st.subheader(f"Loss: -${abs(pnl):.2f} (Final Fund: ${st.session_state.fund:.2f})")

    if won:
        st.success(f"Coupon Unlocked! Threshold reached (+${WINNING_PROFIT:.0f}).")
    else:
        st.info(f"Threshold was +${WINNING_PROFIT:.0f} (Final Fund ${STARTING_FUND + WINNING_PROFIT:.0f}).")

    reasons = []
    if st.session_state.penalty_applied > 0:
        missed_str = ", ".join(f"Shock {s}" for s in st.session_state.missing_shocks)
        reasons.append(
            f"Early submission penalty of **-${st.session_state.penalty_applied:.0f}** applied for missing {missed_str}."
        )

    for r in st.session_state.triggered_reasons:
        if len(reasons) >= 2:
            break
        reasons.append(r)

    if not reasons:
        reasons.append("Dynamic market shocks adjusted product metrics across the session.")

    for r in reasons[:2]:
        st.markdown(f"* {r}")

    if st.button("Play Again", type="primary"):
        start_game(st.session_state.industry)
        st.rerun()
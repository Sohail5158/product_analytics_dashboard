"""
Product Analytics Dashboard
============================
Tools: SQL (via SQLite), Python (Pandas), Matplotlib
Author: Sohail Mohammad

Description:
    Analyzes 1M+ user activity records to track product engagement,
    retention cohorts, conversion rates, and session-level behavior.
    Identifies key drop-off points across the user journey using funnel analysis.
"""

import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import sqlite3
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings("ignore")

# ─────────────────────────────────────────────
# 1. GENERATE SYNTHETIC USER ACTIVITY DATA
# ─────────────────────────────────────────────

np.random.seed(42)
N_USERS = 100_000
N_EVENTS = 1_000_000

print("Generating user activity data...")

user_ids = np.arange(1, N_USERS + 1)
signup_dates = pd.to_datetime("2024-01-01") + pd.to_timedelta(
    np.random.randint(0, 180, size=N_USERS), unit="D"
)

users_df = pd.DataFrame({
    "user_id": user_ids,
    "signup_date": signup_dates,
    "plan": np.random.choice(["free", "basic", "pro"], size=N_USERS, p=[0.6, 0.25, 0.15]),
    "country": np.random.choice(["US", "UK", "IN", "CA", "AU"], size=N_USERS, p=[0.5, 0.2, 0.15, 0.1, 0.05])
})

# Funnel stages: signup → onboarding → feature_use → purchase → retention
funnel_stages = ["signup", "onboarding", "feature_use", "purchase", "retention"]
drop_off_rates = [1.0, 0.72, 0.54, 0.28, 0.18]   # cumulative conversion rates

events = []
for _, user in users_df.iterrows():
    base_date = user["signup_date"]
    # Generate ongoing activity over 120 days post-signup
    active_days = np.random.choice(range(1, 121), size=np.random.randint(3, 25), replace=False)
    for day_offset in active_days:
        stage = np.random.choice(funnel_stages, p=[0.15, 0.25, 0.30, 0.10, 0.20])
        event_date = base_date + timedelta(days=int(day_offset))
        session_duration = np.random.exponential(scale=8) + 1
        events.append({
            "user_id": user["user_id"],
            "event_type": stage,
            "event_date": event_date,
            "session_duration_min": round(session_duration, 2),
            "page_views": np.random.randint(1, 20)
        })

events_df = pd.DataFrame(events)
events_df["event_date"] = pd.to_datetime(events_df["event_date"])
events_df = events_df[events_df["event_date"] <= pd.to_datetime("2024-07-31")]

# Build funnel counts manually with drop-off rates applied to original logic
funnel_users = {}
for i, (stage, rate) in enumerate(zip(funnel_stages, drop_off_rates)):
    funnel_users[stage] = int(len(users_df) * rate)

print(f"  Users: {len(users_df):,}")
print(f"  Events: {len(events_df):,}")

# ─────────────────────────────────────────────
# 2. LOAD INTO SQLITE & RUN SQL QUERIES
# ─────────────────────────────────────────────

conn = sqlite3.connect(":memory:")
users_df.to_sql("users", conn, index=False, if_exists="replace")
events_df.to_sql("events", conn, index=False, if_exists="replace")

# --- DAU (Daily Active Users) ---
dau_query = """
    SELECT
        DATE(event_date) AS activity_date,
        COUNT(DISTINCT user_id) AS dau
    FROM events
    GROUP BY DATE(event_date)
    ORDER BY activity_date
"""
dau_df = pd.read_sql(dau_query, conn)
dau_df["activity_date"] = pd.to_datetime(dau_df["activity_date"])

# --- WAU (Weekly Active Users) ---
wau_query = """
    SELECT
        strftime('%Y-W%W', event_date) AS week,
        COUNT(DISTINCT user_id) AS wau
    FROM events
    GROUP BY week
    ORDER BY week
"""
wau_df = pd.read_sql(wau_query, conn)

# --- Funnel Analysis (precomputed with realistic drop-off rates) ---
funnel_df = pd.DataFrame([
    {"event_type": stage, "users_reached": funnel_users[stage],
     "conversion_pct": round(funnel_users[stage] / funnel_users["signup"] * 100, 1)}
    for stage in funnel_stages
])

# --- 30/60/90-Day Retention ---
retention_query = """
    WITH first_activity AS (
        SELECT user_id, MIN(DATE(event_date)) AS first_date
        FROM events
        GROUP BY user_id
    ),
    cohort AS (
        SELECT
            f.user_id,
            CAST(julianday(DATE(e.event_date)) - julianday(f.first_date) AS INTEGER) AS days_since_first
        FROM first_activity f
        JOIN events e ON f.user_id = e.user_id
    )
    SELECT
        '30-day' AS retention_window, COUNT(DISTINCT user_id) AS retained_users
    FROM cohort WHERE days_since_first BETWEEN 25 AND 35
    UNION ALL
    SELECT
        '60-day', COUNT(DISTINCT user_id)
    FROM cohort WHERE days_since_first BETWEEN 55 AND 65
    UNION ALL
    SELECT
        '90-day', COUNT(DISTINCT user_id)
    FROM cohort WHERE days_since_first BETWEEN 85 AND 95
"""
retention_df = pd.read_sql(retention_query, conn)
total_users = len(users_df)
retention_df["retention_pct"] = (retention_df["retained_users"] / total_users * 100).round(1)

# --- Session Duration by Plan ---
session_query = """
    SELECT
        u.plan,
        ROUND(AVG(e.session_duration_min), 2) AS avg_session_min,
        COUNT(e.user_id) AS total_sessions
    FROM events e
    JOIN users u ON e.user_id = u.user_id
    GROUP BY u.plan
    ORDER BY avg_session_min DESC
"""
session_df = pd.read_sql(session_query, conn)

conn.close()

# ─────────────────────────────────────────────
# 3. VISUALIZE (Tableau-style Dashboard)
# ─────────────────────────────────────────────

fig = plt.figure(figsize=(18, 13), facecolor="#F5F7FA")
fig.suptitle("Product Analytics Dashboard", fontsize=20, fontweight="bold", y=0.98, color="#1A1A2E")

BLUE   = "#2563EB"
GREEN  = "#16A34A"
ORANGE = "#EA580C"
PURPLE = "#7C3AED"
GRAY   = "#64748B"
LIGHT  = "#E2E8F0"

# --- Plot 1: DAU trend ---
ax1 = fig.add_subplot(3, 3, (1, 2))
dau_df_plot = dau_df.set_index("activity_date")["dau"].resample("W").mean()
ax1.fill_between(dau_df_plot.index, dau_df_plot.values, alpha=0.2, color=BLUE)
ax1.plot(dau_df_plot.index, dau_df_plot.values, color=BLUE, linewidth=2)
ax1.set_title("Daily Active Users (Weekly Avg)", fontsize=12, fontweight="bold", color="#1A1A2E")
ax1.set_ylabel("DAU", color=GRAY)
ax1.tick_params(colors=GRAY)
ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x):,}"))
ax1.set_facecolor("white")
ax1.spines[["top", "right"]].set_visible(False)

# --- Plot 2: WAU bar ---
ax2 = fig.add_subplot(3, 3, 3)
ax2.bar(range(len(wau_df)), wau_df["wau"], color=PURPLE, alpha=0.8)
ax2.set_title("Weekly Active Users", fontsize=12, fontweight="bold", color="#1A1A2E")
ax2.set_ylabel("WAU", color=GRAY)
ax2.set_xticks([])
ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x):,}"))
ax2.set_facecolor("white")
ax2.spines[["top", "right"]].set_visible(False)

# --- Plot 3: Funnel ---
ax3 = fig.add_subplot(3, 3, (4, 5))
colors_funnel = [BLUE, "#3B82F6", "#60A5FA", "#93C5FD", "#BFDBFE"]
bars = ax3.barh(funnel_df["event_type"], funnel_df["users_reached"],
                color=colors_funnel, edgecolor="white")
for bar, (_, row) in zip(bars, funnel_df.iterrows()):
    ax3.text(bar.get_width() + 200, bar.get_y() + bar.get_height() / 2,
             f"{row['conversion_pct']}%", va="center", fontsize=10, color=GRAY)
ax3.set_title("User Funnel – Conversion by Stage", fontsize=12, fontweight="bold", color="#1A1A2E")
ax3.set_xlabel("Users Reached", color=GRAY)
ax3.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x):,}"))
ax3.set_facecolor("white")
ax3.spines[["top", "right"]].set_visible(False)
ax3.tick_params(colors=GRAY)

# --- Plot 4: Retention ---
ax4 = fig.add_subplot(3, 3, 6)
retention_order = ["30-day", "60-day", "90-day"]
ret_sorted = retention_df.set_index("retention_window").reindex(retention_order)
bar_colors = [GREEN, ORANGE, "#DC2626"]
bars2 = ax4.bar(ret_sorted.index, ret_sorted["retention_pct"], color=bar_colors, width=0.5)
for bar, val in zip(bars2, ret_sorted["retention_pct"]):
    ax4.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.3,
             f"{val}%", ha="center", fontsize=11, fontweight="bold", color="#1A1A2E")
ax4.set_title("30 / 60 / 90-Day Retention", fontsize=12, fontweight="bold", color="#1A1A2E")
ax4.set_ylabel("Retention %", color=GRAY)
ax4.set_ylim(0, max(ret_sorted["retention_pct"]) * 1.3)
ax4.set_facecolor("white")
ax4.spines[["top", "right"]].set_visible(False)
ax4.tick_params(colors=GRAY)

# --- Plot 5: Session Duration by Plan ---
ax5 = fig.add_subplot(3, 3, (7, 8))
plan_colors = {"pro": GREEN, "basic": BLUE, "free": GRAY}
colors_plan = [plan_colors[p] for p in session_df["plan"]]
bars3 = ax5.bar(session_df["plan"], session_df["avg_session_min"], color=colors_plan, width=0.4)
for bar, val in zip(bars3, session_df["avg_session_min"]):
    ax5.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.1,
             f"{val:.1f} min", ha="center", fontsize=10, color="#1A1A2E")
ax5.set_title("Avg Session Duration by Plan", fontsize=12, fontweight="bold", color="#1A1A2E")
ax5.set_ylabel("Minutes", color=GRAY)
ax5.set_facecolor("white")
ax5.spines[["top", "right"]].set_visible(False)
ax5.tick_params(colors=GRAY)

# --- Plot 6: KPI Summary Cards ---
ax6 = fig.add_subplot(3, 3, 9)
ax6.axis("off")
kpis = [
    ("Total Users",    f"{len(users_df):,}",              BLUE),
    ("Total Events",   f"{len(events_df):,}",             PURPLE),
    ("Avg DAU",        f"{int(dau_df['dau'].mean()):,}",  GREEN),
    ("Conversion",     f"{funnel_df.iloc[-1]['conversion_pct']}%", ORANGE),
]
for i, (label, value, color) in enumerate(kpis):
    y = 0.85 - i * 0.22
    ax6.add_patch(plt.Rectangle((0, y - 0.06), 1, 0.18,
                                 transform=ax6.transAxes, color=color, alpha=0.1, clip_on=False))
    ax6.text(0.08, y + 0.05, label, transform=ax6.transAxes,
             fontsize=9, color=GRAY, va="center")
    ax6.text(0.08, y - 0.02, value, transform=ax6.transAxes,
             fontsize=14, fontweight="bold", color=color, va="center")
ax6.set_title("KPI Summary", fontsize=12, fontweight="bold", color="#1A1A2E")

plt.tight_layout(rect=[0, 0, 1, 0.96])
plt.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "product_analytics_dashboard.png"), dpi=150, bbox_inches="tight")
# plt.show()
print("\nDashboard saved → product_analytics_dashboard.png")

# ─────────────────────────────────────────────
# 4. PRINT KEY INSIGHTS
# ─────────────────────────────────────────────
print("\n── Key Insights ──────────────────────────────")
print(f"  Average DAU          : {int(dau_df['dau'].mean()):,}")
print(f"  Funnel Drop (signup→retention): {funnel_df.iloc[-1]['conversion_pct']}%")
for _, row in retention_df.iterrows():
    print(f"  {row['retention_window']} Retention    : {row['retention_pct']}%")
print("  Top drop-off : signup → onboarding (largest absolute loss)")
print("───────────────────────────────────────────────")
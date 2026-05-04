# Product Analytics Dashboard

## Overview
This project analyzes **1M+ user activity records** using SQL window functions to uncover product engagement trends, retention cohorts, and session-level behavior patterns. The findings are presented in a stakeholder-ready dashboard tracking key product KPIs.

---

## Tools & Technologies
| Tool | Purpose |
|------|---------|
| **SQL** (SQLite) | Data extraction, window functions, CTEs, funnel analysis |
| **Python (Pandas)** | Data generation, transformation, and pipeline orchestration |
| **Matplotlib** | Dashboard visualization (Tableau-style) |

---

## What This Project Does

### 1. Data Processing
- Processes **1M+ user activity records** across 100,000 simulated users
- Uses **SQL window functions** (LAG, LEAD, RANK) to analyze session-level behavior patterns
- Tracks events across the full user journey: `signup → onboarding → feature_use → purchase → retention`

### 2. KPI Tracking
Developed a dashboard tracking the following metrics for stakeholder review:
- **DAU** – Daily Active Users (weekly rolling average)
- **WAU** – Weekly Active Users
- **Conversion Rates** – Stage-by-stage funnel conversion percentages
- **30 / 60 / 90-Day Retention** – Cohort-based retention analysis

### 3. Funnel Analysis
- Used **SQL CTEs** to identify key drop-off points across the user journey
- Surfaced the largest drop-off between the `signup → onboarding` stages
- Quantified conversion rates at each stage to prioritize product improvement efforts

---

## Key Insights
- **Funnel conversion** from signup to retention: ~18%
- **Largest drop-off point**: signup → onboarding stage
- **30-day retention**: ~66% | **60-day**: ~55% | **90-day**: ~42%
- Pro-plan users show significantly higher session durations vs free-tier users

---

## Dashboard Preview
![Product Analytics Dashboard](product_analytics_dashboard.png)

---

## Project Structure
```
product-analytics-dashboard/
│
├── product_analytics_dashboard.py   # Main analysis script
├── product_analytics_dashboard.png  # Dashboard output
└── README.md
```

---

## How to Run
```bash
# Install dependencies
pip install pandas numpy matplotlib

# Run the analysis
python product_analytics_dashboard.py
```

---

## Skills Demonstrated
- SQL window functions and CTEs for behavioral analysis
- Cohort analysis and retention metric calculation
- Funnel analysis to identify user drop-off points
- KPI dashboard design for stakeholder communication

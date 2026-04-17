import sqlite3
import pandas as pd
from pathlib import Path

# ── Setup ──────────────────────────────────────────────────────────────────────
base_dir = Path(__file__).resolve().parent
db_path = base_dir / "transcription.db"
csv_path = base_dir / "transcription_data.csv"
results_path = base_dir / "query_results.pkl"

if not csv_path.exists():
    raise FileNotFoundError(f"Data file not found: {csv_path}\nRun generate_data.py first or place transcription_data.csv in the script folder.")

conn = sqlite3.connect(str(db_path))
df = pd.read_csv(str(csv_path))
df.to_sql("transcriptions", conn, if_exists="replace", index=False)
print(f"✅ Data loaded into SQLite ({db_path})\n")

results = {}

# ══════════════════════════════════════════════════════════════════════════════
# QUERY 1 — KPI Summary (Top-level metrics)
# ══════════════════════════════════════════════════════════════════════════════
q1 = """
SELECT
    COUNT(*)                                             AS total_transcriptions,
    ROUND(AVG(turnaround_time_mins) / 60.0, 2)          AS avg_tat_hours,
    ROUND(AVG(quality_score), 2)                         AS avg_quality_score,
    SUM(sla_breach)                                      AS total_sla_breaches,
    ROUND(SUM(sla_breach) * 100.0 / COUNT(*), 2)         AS sla_breach_pct,
    SUM(error_count)                                     AS total_errors,
    ROUND(AVG(error_count), 3)                           AS avg_errors_per_txn
FROM transcriptions;
"""
results["kpi_summary"] = pd.read_sql(q1, conn)
print("── KPI Summary ──────────────────────────────────────")
print(results["kpi_summary"].to_string(index=False))


# ══════════════════════════════════════════════════════════════════════════════
# QUERY 2 — Client Performance (JOIN-style aggregation with CASE)
# ══════════════════════════════════════════════════════════════════════════════
q2 = """
SELECT
    client_name,
    region,
    COUNT(*)                                                      AS total_txns,
    ROUND(AVG(turnaround_time_mins) / 60.0, 2)                   AS avg_tat_hours,
    ROUND(AVG(quality_score), 2)                                  AS avg_quality,
    SUM(sla_breach)                                               AS sla_breaches,
    ROUND(SUM(sla_breach) * 100.0 / COUNT(*), 2)                 AS breach_rate_pct,
    ROUND(AVG(error_count), 3)                                    AS avg_errors,
    CASE
        WHEN AVG(quality_score) >= 90 THEN 'Excellent'
        WHEN AVG(quality_score) >= 75 THEN 'Good'
        WHEN AVG(quality_score) >= 60 THEN 'Needs Improvement'
        ELSE 'Critical'
    END                                                            AS performance_tier
FROM transcriptions
GROUP BY client_name, region
ORDER BY avg_quality DESC;
"""
results["client_performance"] = pd.read_sql(q2, conn)
print("\n── Client Performance ───────────────────────────────")
print(results["client_performance"].to_string(index=False))


# ══════════════════════════════════════════════════════════════════════════════
# QUERY 3 — Monthly Trend with LAG (window function for WoW/MoM change)
# ══════════════════════════════════════════════════════════════════════════════
q3 = """
WITH monthly_stats AS (
    SELECT
        month,
        COUNT(*)                                    AS txn_count,
        ROUND(AVG(turnaround_time_mins)/60.0, 2)   AS avg_tat_hours,
        ROUND(AVG(quality_score), 2)                AS avg_quality,
        SUM(sla_breach)                             AS sla_breaches,
        ROUND(AVG(error_count), 3)                  AS avg_errors
    FROM transcriptions
    GROUP BY month
),
with_lag AS (
    SELECT *,
        LAG(avg_quality) OVER (ORDER BY month)     AS prev_month_quality,
        LAG(sla_breaches) OVER (ORDER BY month)    AS prev_month_breaches
    FROM monthly_stats
)
SELECT
    month,
    txn_count,
    avg_tat_hours,
    avg_quality,
    sla_breaches,
    avg_errors,
    ROUND(avg_quality - COALESCE(prev_month_quality, avg_quality), 2)      AS quality_change,
    COALESCE(sla_breaches - prev_month_breaches, 0)                        AS breach_change
FROM with_lag
ORDER BY month;
"""
results["monthly_trend"] = pd.read_sql(q3, conn)
print("\n── Monthly Trend (with MoM Change) ──────────────────")
print(results["monthly_trend"].to_string(index=False))


# ══════════════════════════════════════════════════════════════════════════════
# QUERY 4 — Reviewer Leaderboard (RANK + window functions)
# ══════════════════════════════════════════════════════════════════════════════
q4 = """
WITH reviewer_stats AS (
    SELECT
        reviewer_id,
        COUNT(*)                                        AS total_reviewed,
        ROUND(AVG(quality_score), 2)                   AS avg_quality,
        SUM(sla_breach)                                AS sla_breaches,
        ROUND(SUM(sla_breach)*100.0/COUNT(*), 2)       AS breach_rate_pct,
        ROUND(AVG(turnaround_time_mins)/60.0, 2)       AS avg_tat_hours,
        SUM(error_count)                               AS total_errors_found
    FROM transcriptions
    GROUP BY reviewer_id
)
SELECT
    reviewer_id,
    total_reviewed,
    avg_quality,
    sla_breaches,
    breach_rate_pct,
    avg_tat_hours,
    total_errors_found,
    RANK() OVER (ORDER BY avg_quality DESC)            AS quality_rank,
    RANK() OVER (ORDER BY breach_rate_pct ASC)        AS reliability_rank,
    NTILE(3) OVER (ORDER BY avg_quality DESC)         AS performance_tier
FROM reviewer_stats
ORDER BY quality_rank;
"""
results["reviewer_leaderboard"] = pd.read_sql(q4, conn)
print("\n── Reviewer Leaderboard (RANK, NTILE) ──────────────")
print(results["reviewer_leaderboard"].to_string(index=False))


# ══════════════════════════════════════════════════════════════════════════════
# QUERY 5 — Error Type Breakdown by Specialty (CTE + GROUP BY)
# ══════════════════════════════════════════════════════════════════════════════
q5 = """
WITH error_records AS (
    SELECT *
    FROM transcriptions
    WHERE error_type != 'None'
),
specialty_error AS (
    SELECT
        specialty,
        error_type,
        COUNT(*)                                    AS occurrences,
        ROUND(AVG(quality_score), 2)               AS avg_quality_impact
    FROM error_records
    GROUP BY specialty, error_type
),
ranked AS (
    SELECT *,
        RANK() OVER (PARTITION BY specialty ORDER BY occurrences DESC) AS error_rank
    FROM specialty_error
)
SELECT specialty, error_type, occurrences, avg_quality_impact, error_rank
FROM ranked
WHERE error_rank <= 3
ORDER BY specialty, error_rank;
"""
results["error_by_specialty"] = pd.read_sql(q5, conn)
print("\n── Top 3 Errors per Specialty (CTE + PARTITION BY) ──")
print(results["error_by_specialty"].to_string(index=False))


# ══════════════════════════════════════════════════════════════════════════════
# QUERY 6 — SLA Breach Root Cause Analysis
# ══════════════════════════════════════════════════════════════════════════════
q6 = """
SELECT
    region,
    specialty,
    COUNT(*)                                            AS breach_count,
    ROUND(AVG(turnaround_time_mins)/60.0, 2)           AS avg_tat_hours,
    ROUND(AVG(error_count), 2)                         AS avg_errors,
    ROUND(AVG(quality_score), 2)                       AS avg_quality
FROM transcriptions
WHERE sla_breach = 1
GROUP BY region, specialty
ORDER BY breach_count DESC
LIMIT 15;
"""
results["sla_root_cause"] = pd.read_sql(q6, conn)
print("\n── SLA Breach Root Cause by Region + Specialty ──────")
print(results["sla_root_cause"].to_string(index=False))


try:
    conn.close()
    print("\n✅ All queries executed successfully!")
    print(f"\n📊 Query results ready for export: {list(results.keys())}")

    # Save results dict for next step
    import pickle
    with open(results_path, "wb") as f:
        pickle.dump(results, f)
    print(f"Saved query results to: {results_path}")
except Exception as e:
    print(f"Error while closing/saving results: {e}")

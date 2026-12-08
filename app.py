
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

DB_PATH = Path(__file__).resolve().parent / "railsense.db"
COMPARISON_PATH = Path(__file__).resolve().parent.parent / "railsense_edge_cloud_comparison.csv"

st.set_page_config(
    page_title="RailSense",
    page_icon="🚆",
    layout="wide"
)

st.title("🚆 RailSense")
st.subheader("ML-Based Railway Track Monitoring")
st.caption("Edge–Cloud Simulation | Random Forest | Synthetic Dataset")


# Load predictions from SQLite
def load_data():
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(
            "SELECT * FROM predictions ORDER BY id",
            conn
        )





if not DB_PATH.exists():
    st.error("Database not found. Run the API and Java client first.")
    st.stop()

df = load_data()

if df.empty:
    st.warning("No predictions found. Run RailSenseMLClient.java first.")
    st.stop()


# Sidebar
st.sidebar.header("Filters")

sections = sorted(df["section_id"].unique().tolist())

selected_sections = st.sidebar.multiselect(
    "Railway sections",
    options=sections,
    default=sections
)

statuses = ["Normal", "Warning", "Anomaly"]

selected_statuses = st.sidebar.multiselect(
    "Prediction status",
    options=statuses,
    default=statuses
)

filtered = df[
    df["section_id"].isin(selected_sections)
    & df["prediction"].isin(selected_statuses)
].copy()


# Summary metrics
st.header("System Overview")

total = len(filtered)
normal = (filtered["prediction"] == "Normal").sum()
warning = (filtered["prediction"] == "Warning").sum()
anomaly = (filtered["prediction"] == "Anomaly").sum()

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Records", total)
col2.metric("Normal", int(normal))
col3.metric("Warnings", int(warning))
col4.metric("Anomalies", int(anomaly))


if filtered.empty:
    st.info("No records match the selected filters.")
    st.stop()


# Prediction distribution
st.header("Prediction Analysis")

left, right = st.columns(2)

with left:
    counts = (
        filtered["prediction"]
        .value_counts()
        .reindex(statuses, fill_value=0)
        .reset_index()
    )
    counts.columns = ["Status", "Count"]

    fig = px.pie(
        counts,
        names="Status",
        values="Count",
        title="Track Condition Distribution",
        color="Status",
        color_discrete_map={
            "Normal": "#22c55e",
            "Warning": "#f59e0b",
            "Anomaly": "#ef4444"
        }
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    section_counts = (
        filtered.groupby(["section_id", "prediction"])
        .size()
        .reset_index(name="Count")
    )

    fig = px.bar(
        section_counts,
        x="section_id",
        y="Count",
        color="prediction",
        barmode="group",
        title="Predictions by Railway Section",
        labels={
            "section_id": "Railway Section",
            "prediction": "Status"
        },
        color_discrete_map={
            "Normal": "#22c55e",
            "Warning": "#f59e0b",
            "Anomaly": "#ef4444"
        }
    )
    fig.update_xaxes(type="category")
    st.plotly_chart(fig, use_container_width=True)


# Sensor readings
st.header("Sensor Data Analysis")

sensor_col = st.selectbox(
    "Select sensor measurement",
    ["temperature", "vibration", "strain"]
)

labels = {
    "temperature": "Temperature (°C)",
    "vibration": "Vibration RMS (g)",
    "strain": "Strain (microstrain)"
}

chart_data = filtered.sort_values("id")

fig = px.scatter(
    chart_data,
    x="id",
    y=sensor_col,
    color="prediction",
    hover_data=["section_id", "timestamp", "confidence"],
    title=labels[sensor_col] + " by Record",
    labels={"id": "Prediction Record ID"},
    color_discrete_map={
        "Normal": "#22c55e",
        "Warning": "#f59e0b",
        "Anomaly": "#ef4444"
    }
)

st.plotly_chart(fig, use_container_width=True)


# Section health
st.header("Railway Section Health")

selected_section_data = df[df["section_id"].isin(selected_sections)].copy()
latest_per_section = (
    selected_section_data.sort_values("id")
    .groupby("section_id", as_index=False)
    .tail(1)
)

for _, latest in latest_per_section.sort_values("section_id").iterrows():
    section = latest["section_id"]
    status = str(latest["prediction"])

    if status == "Normal":
        symbol = "🟢"
    elif status == "Warning":
        symbol = "🟡"
    else:
        symbol = "🔴"

    st.write(
        f"{symbol} **Section {section}** — "
        f"Latest recorded prediction: **{status}**"
    )

# Persistent maintenance-alert lifecycle.
# Every prediction flagged by the API is inserted once. A later Normal reading
# does NOT close an earlier alert; only an explicit Resolve action closes it.
def initialize_alert_state():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS maintenance_alert_status (
                prediction_id INTEGER PRIMARY KEY,
                status TEXT NOT NULL DEFAULT 'OPEN',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (prediction_id) REFERENCES predictions(id)
            )
            """
        )
        flagged_ids = pd.read_sql_query(
            "SELECT id FROM predictions WHERE maintenance_alert = 1",
            conn
        )["id"].tolist()
        conn.executemany(
            "INSERT OR IGNORE INTO maintenance_alert_status (prediction_id, status) VALUES (?, 'OPEN')",
            [(int(record_id),) for record_id in flagged_ids]
        )
        conn.commit()


def load_alert_records():
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(
            """
            SELECT p.*, s.status AS alert_status,
                   s.created_at AS alert_created_at,
                   s.updated_at AS alert_updated_at
            FROM predictions p
            JOIN maintenance_alert_status s ON s.prediction_id = p.id
            WHERE p.maintenance_alert = 1
            ORDER BY p.id DESC
            """,
            conn
        )


def set_alert_status(prediction_id, new_status):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "UPDATE maintenance_alert_status SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE prediction_id = ?",
            (new_status, int(prediction_id))
        )
        conn.commit()


initialize_alert_state()
all_alert_records = load_alert_records()
section_alert_records = all_alert_records[
    all_alert_records["section_id"].isin(selected_sections)
].copy()

st.header("Current Maintenance Alerts")
active_alerts = section_alert_records[
    section_alert_records["alert_status"].isin(["OPEN", "ACKNOWLEDGED"])
].copy()

if active_alerts.empty:
    st.success("No unresolved maintenance alerts. All previously flagged alerts are resolved.")
else:
    open_count = int((active_alerts["alert_status"] == "OPEN").sum())
    acknowledged_count = int((active_alerts["alert_status"] == "ACKNOWLEDGED").sum())
    alert_metric1, alert_metric2, alert_metric3 = st.columns(3)
    alert_metric1.metric("Unresolved alerts", len(active_alerts))
    alert_metric2.metric("Open", open_count)
    alert_metric3.metric("Acknowledged", acknowledged_count)

    active_columns = [
        "id", "timestamp", "section_id", "temperature", "vibration",
        "strain", "prediction", "confidence", "alert_status"
    ]
    st.dataframe(
        active_alerts[active_columns].sort_values("id", ascending=False),
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Alerts remain here even if a later reading becomes Normal. "
        "Acknowledge records that someone has reviewed an alert; Resolve removes it from the active list."
    )
    alert_ids = active_alerts["id"].astype(int).tolist()
    selected_alert_id = st.selectbox(
        "Select an alert to update",
        options=alert_ids,
        format_func=lambda record_id: (
            f"Record {record_id} · Section "
            f"{int(active_alerts.loc[active_alerts['id'] == record_id, 'section_id'].iloc[0])} · "
            f"{active_alerts.loc[active_alerts['id'] == record_id, 'prediction'].iloc[0]} · "
            f"{active_alerts.loc[active_alerts['id'] == record_id, 'alert_status'].iloc[0]}"
        )
    )
    selected_status = active_alerts.loc[
        active_alerts["id"] == selected_alert_id, "alert_status"
    ].iloc[0]
    action_col1, action_col2 = st.columns(2)
    with action_col1:
        if selected_status == "OPEN":
            if st.button("Acknowledge selected alert", use_container_width=True):
                set_alert_status(selected_alert_id, "ACKNOWLEDGED")
                st.rerun()
        else:
            st.button("Already acknowledged", disabled=True, use_container_width=True)
    with action_col2:
        if st.button("Resolve selected alert", type="primary", use_container_width=True):
            set_alert_status(selected_alert_id, "RESOLVED")
            st.rerun()

st.header("Historical Maintenance Alerts")
historical_alerts = section_alert_records.copy()
if historical_alerts.empty:
    st.info("No Warning or Anomaly predictions have been recorded for the selected sections.")
else:
    warning_count = int((historical_alerts["prediction"] == "Warning").sum())
    anomaly_count = int((historical_alerts["prediction"] == "Anomaly").sum())
    resolved_count = int((historical_alerts["alert_status"] == "RESOLVED").sum())
    hist_col1, hist_col2, hist_col3, hist_col4 = st.columns(4)
    hist_col1.metric("Total flagged records", len(historical_alerts))
    hist_col2.metric("Warnings", warning_count)
    hist_col3.metric("Anomalies", anomaly_count)
    hist_col4.metric("Resolved", resolved_count)

    history_columns = [
        "id", "timestamp", "section_id", "temperature", "vibration",
        "strain", "prediction", "confidence", "alert_status",
        "alert_created_at", "alert_updated_at"
    ]
    st.dataframe(
        historical_alerts[history_columns].sort_values("id", ascending=False),
        use_container_width=True,
        hide_index=True
    )

# Historical records
st.header("Prediction History")

st.dataframe(
    filtered.sort_values("id", ascending=False),
    use_container_width=True
)

st.download_button(
    "Download Prediction History",
    data=filtered.to_csv(index=False),
    file_name="railsense_predictions.csv",
    mime="text/csv"
)

st.caption(
    "Prototype using synthetic railway sensor records. "
    "Predictions are not validated railway safety assessments."
)


# Edge vs Cloud simulation results (written automatically by RailSenseML.java)
st.header("Edge vs Cloud Comparison")
st.caption("Latest iFogSim run · Results are refreshed when the Java simulation completes.")

refresh_col, status_col = st.columns([1, 3])
with refresh_col:
    if st.button("🔄 Refresh simulation results"):
        st.rerun()

if COMPARISON_PATH.exists():
    try:
        comparison = pd.read_csv(COMPARISON_PATH)
        if not comparison.empty and {"architecture", "latency_ms", "network_usage"}.issubset(comparison.columns):
            comparison["architecture"] = comparison["architecture"].astype(str).str.upper()
            comparison = comparison[comparison["architecture"].isin(["EDGE", "CLOUD"])].copy()
            comparison = comparison.drop_duplicates(subset=["architecture"], keep="last")
            comparison = comparison.set_index("architecture").reindex(["EDGE", "CLOUD"]).dropna(
                subset=["latency_ms", "network_usage"], how="any"
            ).reset_index()

            if not comparison.empty:
                edge_row = comparison[comparison["architecture"] == "EDGE"]
                cloud_row = comparison[comparison["architecture"] == "CLOUD"]

                if not edge_row.empty and not cloud_row.empty:
                    edge_latency = float(edge_row.iloc[0]["latency_ms"])
                    cloud_latency = float(cloud_row.iloc[0]["latency_ms"])
                    edge_network = float(edge_row.iloc[0]["network_usage"])
                    cloud_network = float(cloud_row.iloc[0]["network_usage"])

                    m1, m2, m3, m4 = st.columns(4)
                    m1.metric("Edge latency", f"{edge_latency:,.2f} ms")
                    m2.metric("Cloud latency", f"{cloud_latency:,.2f} ms")
                    m3.metric("Edge network usage", f"{edge_network:,.3f}")
                    m4.metric("Cloud network usage", f"{cloud_network:,.3f}")

                    chart_left, chart_right = st.columns(2)
                    with chart_left:
                        latency_fig = px.bar(
                            comparison,
                            x="architecture",
                            y="latency_ms",
                            color="architecture",
                            title="Measured application-loop latency",
                            labels={"architecture": "Architecture", "latency_ms": "Latency (ms)"},
                            color_discrete_map={"EDGE": "#16a34a", "CLOUD": "#2563eb"},
                            text_auto=".2f"
                        )
                        latency_fig.update_layout(showlegend=False)
                        st.plotly_chart(latency_fig, use_container_width=True)

                    with chart_right:
                        network_fig = px.bar(
                            comparison,
                            x="architecture",
                            y="network_usage",
                            color="architecture",
                            title="Network usage",
                            labels={"architecture": "Architecture", "network_usage": "iFogSim network usage"},
                            color_discrete_map={"EDGE": "#16a34a", "CLOUD": "#2563eb"},
                            text_auto=".3f"
                        )
                        network_fig.update_layout(showlegend=False)
                        st.plotly_chart(network_fig, use_container_width=True)

                    if edge_latency < cloud_latency:
                        st.success(f"Edge has lower measured application-loop latency by {(cloud_latency-edge_latency)/cloud_latency*100:.2f}%.")
                    elif cloud_latency < edge_latency:
                        st.info(f"Cloud has lower measured application-loop latency by {(edge_latency-cloud_latency)/edge_latency*100:.2f}%.")
                    else:
                        st.info("Both architectures have equal measured application-loop latency.")

                    st.dataframe(comparison, use_container_width=True, hide_index=True)
                    if "run_timestamp" in comparison.columns:
                        st.caption(f"Simulation run timestamp: {comparison['run_timestamp'].iloc[0]}")
                    st.caption(
                        "Latency is the iFogSim TimeKeeper average for the configured application loop ending at the maintenance-alert actuator. It is a simulation metric, not a physical sensor-to-person measurement. Network usage is the raw iFogSim metric; "
                        "no KB/MB unit is assumed."
                    )
                else:
                    st.warning("The comparison CSV must contain one EDGE row and one CLOUD row. Run RailSenseML.java again.")
            else:
                st.warning("No valid EDGE/CLOUD rows found in the comparison CSV.")
        else:
            st.warning("Comparison CSV is empty or missing required columns. Run RailSenseML.java again.")
    except Exception as exc:
        st.error(f"Could not read Edge vs Cloud comparison results: {exc}")
else:
    st.info("No Edge vs Cloud simulation results yet. Run RailSenseML.java to generate the comparison CSV.")


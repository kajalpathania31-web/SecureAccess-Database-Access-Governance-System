
import streamlit as st
import pandas as pd
from datetime import date
from db_connection import get_connection

st.set_page_config(page_title="Audit Trail", layout="wide")

st.title("📜 Audit Trail")
st.caption("Review, search and monitor recorded governance activities.")


def fetch_audit_logs():

    conn = get_connection()

    query = """
        SELECT
            al.log_id AS Log_ID,
            al.actor_id AS Actor_ID,
            COALESCE(u.full_name, 'Unknown Actor') AS Actor_Name,
            al.action AS Action,
            al.target_type AS Target_Type,
            al.target_id AS Target_ID,
            al.details AS Details,
            al.action_time AS Action_Time
        FROM audit_logs al
        LEFT JOIN users u ON al.actor_id = u.user_id
        ORDER BY al.action_time DESC, al.log_id DESC
    """

    df = pd.read_sql(query, conn)
    conn.close()
    return df


logs_df = fetch_audit_logs()
filtered_df = logs_df.copy()

if not logs_df.empty:

    logs_df["Action_Time"] = pd.to_datetime(
        logs_df["Action_Time"],
        errors="coerce"
    )


st.header("📊 Activity Overview")

if not logs_df.empty:

    total_logs = len(logs_df)

    unique_actors = logs_df["Actor_ID"].nunique()

    unique_actions = logs_df["Action"].nunique()

    latest_action = logs_df["Action_Time"].max()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Audit Records", total_logs)
    col2.metric("Unique Actors", unique_actors)
    col3.metric("Recorded Action Types", unique_actions)

    if pd.notna(latest_action):
        col4.metric(
            "Latest Activity",
            latest_action.strftime("%d %b %Y")
        )
    else:
        col4.metric("Latest Activity", "N/A")

else:

    st.info("No audit records available yet.")


st.markdown("---")
st.header("🔎 Search and Filter Audit Records")

if not logs_df.empty:

    action_values = sorted(
        logs_df["Action"].dropna().unique().tolist()
    )

    target_values = sorted(
        logs_df["Target_Type"].dropna().unique().tolist()
    )

    col1, col2 = st.columns(2)

    with col1:

        selected_actions = st.multiselect(
            "Filter by Action",
            action_values,
            default=action_values
        )

    with col2:

        selected_targets = st.multiselect(
            "Filter by Target Type",
            target_values,
            default=target_values
        )

    search_text = st.text_input(
        "Search by actor, action, target ID or details",
        placeholder="Type a name, action or keyword..."
    )

    # Date filter
    valid_dates = logs_df["Action_Time"].dropna()

    if not valid_dates.empty:

        min_date = valid_dates.min().date()
        max_date = valid_dates.max().date()

        col1, col2 = st.columns(2)

        with col1:

            start_date = st.date_input(
                "Start Date",
                value=min_date,
                min_value=min_date,
                max_value=max_date,
                key="audit_start_date"
            )

        with col2:

            end_date = st.date_input(
                "End Date",
                value=max_date,
                min_value=min_date,
                max_value=max_date,
                key="audit_end_date"
            )

    else:

        start_date = None
        end_date = None


if not logs_df.empty:

    filtered_df = logs_df.copy()


    filtered_df = filtered_df[
        filtered_df["Action"].isin(selected_actions)
    ]

    
    filtered_df = filtered_df[
        filtered_df["Target_Type"].isin(selected_targets)
    ]

    
    if search_text.strip():

        search = search_text.strip().lower()

        searchable_columns = [
            "Actor_Name",
            "Action",
            "Target_Type",
            "Target_ID",
            "Details"
        ]

        mask = pd.Series(
            False,
            index=filtered_df.index
        )

        for column in searchable_columns:

            mask |= (
                filtered_df[column]
                .astype(str)
                .str.lower()
                .str.contains(
                    search,
                    na=False,
                    regex=False
                )
            )

        filtered_df = filtered_df[mask]

    
    if start_date is not None and end_date is not None:

        filtered_df = filtered_df[
            filtered_df["Action_Time"].dt.date
            .between(start_date, end_date)
        ]

    st.markdown("---")
    st.subheader("📋 Audit Records")

    st.caption(
        f"Showing {len(filtered_df)} record(s) "
        "after applying filters."
    )

    display_df = filtered_df.copy()

    display_df["Action_Time"] = (
        display_df["Action_Time"]
        .dt.strftime("%Y-%m-%d %H:%M:%S")
    )

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True
    )



st.markdown("---")
st.header("📈 Action Summary")

if not filtered_df.empty:

    action_summary = (
        filtered_df["Action"]
        .value_counts()
        .reset_index()
    )

    action_summary.columns = [
        "Action",
        "Count"
    ]

    st.bar_chart(
        action_summary.set_index("Action")
    )

else:

    st.info("No records available for the selected filters.")


st.markdown("---")
st.header("🎯 Target Type Summary")

if not filtered_df.empty:

    target_summary = (
        filtered_df["Target_Type"]
        .value_counts()
        .reset_index()
    )

    target_summary.columns = [
        "Target_Type",
        "Count"
    ]

    st.bar_chart(
        target_summary.set_index("Target_Type")
    )

else:

    st.info("No target activity to display.")


st.markdown("---")
st.header("📥 Export Audit Report")

if not filtered_df.empty:

    export_df = filtered_df.copy()

    export_df["Action_Time"] = (
        export_df["Action_Time"]
        .dt.strftime("%Y-%m-%d %H:%M:%S")
    )

    csv_data = export_df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="⬇️ Download Audit Report (CSV)",
        data=csv_data,
        file_name="secureaccess_audit_report.csv",
        mime="text/csv"
    )

else:

    st.info("No records available to export.")

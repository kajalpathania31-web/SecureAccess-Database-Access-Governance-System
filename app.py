import streamlit as st
import pandas as pd
import plotly.express as px
from db_connection import get_connection

st.set_page_config(
    page_title="SecureAccess Dashboard",
    page_icon="🔐",
    layout="wide"
)

st.title("🔐 SecureAccess")
st.caption("Database Access Governance System")
st.markdown("---")


def fetch_data(query):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(query)

    rows = cursor.fetchall()
    columns = [column[0] for column in cursor.description]

    df = pd.DataFrame(rows, columns=columns)

    cursor.close()
    conn.close()

    return df


try:
    
    users_df = fetch_data("SELECT * FROM users")
    resources_df = fetch_data("SELECT * FROM database_resources")
    access_df = fetch_data("SELECT * FROM user_roles")

    pending_df = fetch_data("""
        SELECT * FROM access_requests
        WHERE request_status = 'Pending'
    """)

    risky_df = fetch_data("""
        SELECT u.full_name, u.status, r.role_name,
               db.resource_name
        FROM user_roles ur
        JOIN users u ON ur.user_id = u.user_id
        JOIN roles r ON ur.role_id = r.role_id
        JOIN database_resources db
            ON ur.resource_id = db.resource_id
        WHERE u.status = 'Inactive'
    """)

    
    total_users = len(users_df)

    active_users = len(
        users_df[users_df["status"] == "Active"]
    )

    total_databases = len(resources_df)
    total_assignments = len(access_df)
    pending_requests = len(pending_df)
    risky_access = len(risky_df)

    
    col1, col2, col3 = st.columns(3)

    col1.metric("Total Users", total_users)
    col2.metric("Active Users", active_users)
    col3.metric("Registered Databases", total_databases)

    col4, col5, col6 = st.columns(3)

    col4.metric("Access Assignments", total_assignments)
    col5.metric("Pending Requests", pending_requests)
    col6.metric("Inactive Users with Access", risky_access)

    st.markdown("---")

    
    st.subheader("Database Sensitivity Overview")

    sensitivity_df = resources_df["sensitivity"].value_counts().reset_index()
    sensitivity_df.columns = ["Sensitivity", "Count"]

    fig = px.bar(
        sensitivity_df,
        x="Sensitivity",
        y="Count",
        title="Databases by Sensitivity Level"
    )

    st.plotly_chart(fig, use_container_width=True)


    st.markdown("---")
    st.subheader("⚠️ Risk Overview")

    if risky_df.empty:
        st.success("No inactive users with access detected.")
    else:
        st.warning(
            f"{risky_access} inactive user(s) still have access."
        )

        st.dataframe(
            risky_df,
            use_container_width=True,
            hide_index=True
        )

    
    st.markdown("---")
    st.subheader("Database Inventory")

    st.dataframe(
        resources_df,
        use_container_width=True,
        hide_index=True
    )

    
    st.markdown("---")
    st.subheader("User Overview")

    st.dataframe(
        users_df,
        use_container_width=True,
        hide_index=True
    )

except Exception as e:
    st.error(f"Dashboard error: {e}")
    
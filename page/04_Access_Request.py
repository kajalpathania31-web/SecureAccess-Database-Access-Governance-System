import streamlit as st
import pandas as pd
from db_connection import get_connection

st.set_page_config(page_title="Access Request", layout="wide")

st.title("📝 Access Request System")
st.caption("Request access to database resources with a specific role.")


def fetch_users():
    conn = get_connection()

    query = """
        SELECT user_id, full_name, email, status
        FROM users
        WHERE status = 'Active'
        ORDER BY full_name
    """

    df = pd.read_sql(query, conn)
    conn.close()
    return df




def fetch_resources():
    conn = get_connection()

    query = """
        SELECT resource_id, resource_name, engine, sensitivity
        FROM database_resources
        ORDER BY resource_name
    """

    df = pd.read_sql(query, conn)
    conn.close()
    return df



def fetch_roles():
    conn = get_connection()

    query = """
        SELECT role_id, role_name, description
        FROM roles
        ORDER BY role_name
    """

    df = pd.read_sql(query, conn)
    conn.close()
    return df



def fetch_requests():
    conn = get_connection()

    query = """
        SELECT
            ar.request_id AS Request_ID,
            u.full_name AS User_Name,
            db.resource_name AS Database_Name,
            r.role_name AS Requested_Role,
            ar.request_reason AS Justification,
            ar.request_status AS Request_Status,
            ar.requested_at AS Request_Date
        FROM access_requests ar
        JOIN users u ON ar.user_id = u.user_id
        JOIN database_resources db
            ON ar.resource_id = db.resource_id
        JOIN roles r ON ar.role_id = r.role_id
        ORDER BY ar.request_id DESC
    """

    df = pd.read_sql(query, conn)
    conn.close()
    return df


st.header("➕ Submit a New Access Request")

users_df = fetch_users()
resources_df = fetch_resources()
roles_df = fetch_roles()

if not users_df.empty and not resources_df.empty and not roles_df.empty:

    with st.form("access_request_form"):

        selected_user = st.selectbox(
            "Select Requesting User",
            users_df["full_name"].tolist()
        )

        selected_resource = st.selectbox(
            "Select Database Resource",
            resources_df["resource_name"].tolist()
        )

        selected_role = st.selectbox(
            "Select Requested Role",
            roles_df["role_name"].tolist()
        )

        justification = st.text_area(
            "Business Justification",
            placeholder="Explain why you need access to this database and role."
            
)
        requested_duration_hours = st.number_input(
    "Requested Access Duration (Hours)",
    min_value=1,
    max_value=720,
    value=24,
    step=1
)


        submitted = st.form_submit_button(
            "Submit Access Request"
        )

        if submitted:

            if not justification.strip():

                st.warning(
                    "Please provide a justification for your request."
                )

            else:

                user_id = users_df.loc[
                    users_df["full_name"] == selected_user,
                    "user_id"
                ].iloc[0]

                resource_id = resources_df.loc[
                    resources_df["resource_name"] == selected_resource,
                    "resource_id"
                ].iloc[0]

                role_id = roles_df.loc[
                    roles_df["role_name"] == selected_role,
                    "role_id"
                ].iloc[0]

                try:

                    conn = get_connection()
                    cursor = conn.cursor()

                    cursor.execute("""
                        
    
                    INSERT INTO access_requests
             (
                    user_id,
                    resource_id,
                    role_id,
                    request_reason,
                    requested_duration_hours,
                    request_status
             )
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    int(user_id),
                    int(resource_id),
                    int(role_id),
                    justification.strip(),
                    int(requested_duration_hours),
                    "Pending"
             ))


                    conn.commit()

                    cursor.close()
                    conn.close()

                    st.success(
                        "Access request submitted successfully!"
                    )

                    st.rerun()

                except Exception as e:

                    st.error(
                        f"Unable to submit request: {e}"
                    )

else:

    st.warning(
        "Users, resources or roles are missing. "
        "Please add the required records first."
    )



st.markdown("---")
st.header("📋 Access Request History")

requests_df = fetch_requests()

if not requests_df.empty:

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Total Requests",
            len(requests_df)
        )

    with col2:
        pending_count = (
            requests_df["Request_Status"] == "Pending"
        ).sum()

        st.metric(
            "Pending Requests",
            int(pending_count)
        )

    with col3:
        approved_count = (
            requests_df["Request_Status"] == "Approved"
        ).sum()

        st.metric(
            "Approved Requests",
            int(approved_count)
        )

    

    status_filter = st.selectbox(
        "Filter Requests by Status",
        ["All", "Pending", "Approved", "Rejected"]
    )

    filtered_df = requests_df.copy()

    if status_filter != "All":

        filtered_df = filtered_df[
            filtered_df["Request_Status"] == status_filter
        ]

    st.dataframe(
        filtered_df,
        use_container_width=True,
        hide_index=True
    )

else:

    st.info("No access requests have been submitted yet.")

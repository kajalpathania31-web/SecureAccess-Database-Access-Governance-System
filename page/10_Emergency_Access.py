
import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from db_connection import get_connection

st.set_page_config(page_title="Emergency Access", layout="wide")

st.title("🚨 Emergency Access (Break-Glass)")
st.caption(
    "Simulate emergency database access with mandatory justification, "
    "limited duration and audit tracking."
)


def fetch_users():

    conn = get_connection()

    query = """
        SELECT user_id, full_name, status
        FROM users
        ORDER BY full_name
    """

    df = pd.read_sql(query, conn)
    conn.close()
    return df



def fetch_resources():

    conn = get_connection()

    query = """
        SELECT resource_id, resource_name, sensitivity
        FROM database_resources
        ORDER BY resource_name
    """

    df = pd.read_sql(query, conn)
    conn.close()
    return df


def fetch_roles():

    conn = get_connection()

    query = """
        SELECT role_id, role_name
        FROM roles
        ORDER BY role_name
    """

    df = pd.read_sql(query, conn)
    conn.close()
    return df


def fetch_emergency_grants():

    conn = get_connection()

    query = """
        SELECT
            ag.grant_id AS Grant_ID,
            ag.request_id AS Request_ID,
            u.full_name AS User_Name,
            u.status AS User_Status,
            db.resource_name AS Database_Name,
            db.sensitivity AS Sensitivity,
            r.role_name AS Role,
            reviewer.full_name AS Granted_By,
            ag.granted_at AS Granted_At,
            ag.expires_at AS Expires_At,
            ag.grant_status AS Grant_Status,
            ar.request_reason AS Emergency_Reason
        FROM access_grants ag
        JOIN access_requests ar
            ON ag.request_id = ar.request_id
        JOIN users u
            ON ag.user_id = u.user_id
        JOIN database_resources db
            ON ag.resource_id = db.resource_id
        JOIN roles r
            ON ag.role_id = r.role_id
        JOIN users reviewer
            ON ag.granted_by = reviewer.user_id
        WHERE ar.request_reason LIKE 'EMERGENCY:%'
        ORDER BY ag.grant_id DESC
    """

    df = pd.read_sql(query, conn)
    conn.close()
    return df


def create_emergency_grant(
    user_id,
    resource_id,
    role_id,
    actor_id,
    duration_hours,
    reason
):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        
        cursor.execute("""
            SELECT status
            FROM users
            WHERE user_id = %s
        """, (user_id,))

        user_record = cursor.fetchone()

        if user_record is None:
            raise Exception("User not found.")

        if user_record[0] != "Active":
            raise Exception(
                "Emergency access cannot be granted "
                "to an inactive user."
            )

        
        expiry_time = datetime.now() + timedelta(
            hours=int(duration_hours)
        )

        emergency_reason = "EMERGENCY: " + reason.strip()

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
            user_id,
            resource_id,
            role_id,
            emergency_reason,
            duration_hours,
            "Approved"
        ))

        request_id = cursor.lastrowid

        
        cursor.execute("""
            INSERT INTO access_grants
            (
                request_id,
                user_id,
                resource_id,
                role_id,
                granted_by,
                expires_at,
                grant_status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            request_id,
            user_id,
            resource_id,
            role_id,
            actor_id,
            expiry_time,
            "Active"
        ))

        grant_id = cursor.lastrowid

        
        cursor.execute("""
            INSERT INTO audit_logs
            (
                actor_id,
                action,
                target_type,
                target_id,
                details
            )
            VALUES (%s, %s, %s, %s, %s)
        """, (
            actor_id,
            "Emergency Access Granted",
            "access_grant",
            grant_id,
            f"Emergency access granted. "
            f"Request ID: {request_id}. "
            f"User ID: {user_id}. "
            f"Duration: {duration_hours} hours. "
            f"Reason: {reason.strip()}"
        ))

        conn.commit()

        return request_id, grant_id

    except Exception:

        conn.rollback()
        raise

    finally:

        cursor.close()
        conn.close()


def revoke_emergency_grant(
    grant_id,
    actor_id,
    reason
):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        
        cursor.execute("""
            SELECT grant_status
            FROM access_grants
            WHERE grant_id = %s
            FOR UPDATE
        """, (grant_id,))

        grant_record = cursor.fetchone()

        if grant_record is None:
            raise Exception("Grant not found.")

        if grant_record[0] != "Active":
            raise Exception(
                "Only active grants can be revoked."
            )

        
        cursor.execute("""
            UPDATE access_grants
            SET grant_status = 'Revoked'
            WHERE grant_id = %s
        """, (grant_id,))

        
        cursor.execute("""
            INSERT INTO audit_logs
            (
                actor_id,
                action,
                target_type,
                target_id,
                details
            )
            VALUES (%s, %s, %s, %s, %s)
        """, (
            actor_id,
            "Emergency Access Revoked",
            "access_grant",
            grant_id,
            reason.strip()
        ))

        conn.commit()

    except Exception:

        conn.rollback()
        raise

    finally:

        cursor.close()
        conn.close()


def expire_emergency_grants():

    conn = get_connection()
    cursor = conn.cursor()

    try:

        cursor.execute("""
            UPDATE access_grants ag
            JOIN access_requests ar
                ON ag.request_id = ar.request_id
            SET ag.grant_status = 'Expired'
            WHERE ar.request_reason LIKE 'EMERGENCY:%'
              AND ag.grant_status = 'Active'
              AND ag.expires_at <= NOW()
        """)

        conn.commit()

    except Exception:

        conn.rollback()
        raise

    finally:

        cursor.close()
        conn.close()


try:

    expire_emergency_grants()

except Exception as e:

    st.error(f"Unable to update expired grants: {e}")


users_df = fetch_users()
resources_df = fetch_resources()
roles_df = fetch_roles()

try:

    emergency_df = fetch_emergency_grants()

except Exception as e:

    emergency_df = pd.DataFrame()
    st.error(f"Unable to load emergency grants: {e}")


st.header("📊 Emergency Access Overview")

total_emergency_grants = len(emergency_df)

active_emergency_count = (
    emergency_df["Grant_Status"] == "Active"
).sum() if not emergency_df.empty else 0

expired_emergency_count = (
    emergency_df["Grant_Status"] == "Expired"
).sum() if not emergency_df.empty else 0

revoked_emergency_count = (
    emergency_df["Grant_Status"] == "Revoked"
).sum() if not emergency_df.empty else 0

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Emergency Grants", total_emergency_grants)
col2.metric("Active Emergency Grants", int(active_emergency_count))
col3.metric("Expired Grants", int(expired_emergency_count))
col4.metric("Revoked Grants", int(revoked_emergency_count))


st.markdown("---")
st.header("🆘 Initiate Emergency Access")

st.warning(
    "Emergency access bypasses the normal approval workflow "
    "in this simulation. A justification and short duration "
    "are mandatory."
)

active_users_df = users_df[
    users_df["status"] == "Active"
].copy()

if (
    not active_users_df.empty
    and not resources_df.empty
    and not roles_df.empty
):

    user_options = {
        f"{row['full_name']} (ID: {row['user_id']})":
        int(row["user_id"])
        for _, row in active_users_df.iterrows()
    }

    resource_options = {
        f"{row['resource_name']} ({row['sensitivity']})":
        int(row["resource_id"])
        for _, row in resources_df.iterrows()
    }

    role_options = {
        row["role_name"]: int(row["role_id"])
        for _, row in roles_df.iterrows()
    }

    with st.form("emergency_access_form"):

        selected_user_label = st.selectbox(
            "Select Active User",
            list(user_options.keys())
        )

        selected_resource_label = st.selectbox(
            "Select Database",
            list(resource_options.keys())
        )

        selected_role_name = st.selectbox(
            "Select Role",
            list(role_options.keys())
        )

        duration_hours = st.selectbox(
            "Emergency Duration",
            [1, 2, 4, 8, 12, 24]
        )

        emergency_reason = st.text_area(
            "Emergency Justification",
            placeholder=(
                "Describe the incident, operational problem "
                "and why normal approval cannot be followed."
            )
        )

        st.markdown("### Emergency Operator")

        operator_name = st.selectbox(
            "Select Operator",
            list(user_options.keys()),
            key="emergency_operator"
        )

        confirm_emergency = st.checkbox(
            "I confirm that this is an emergency "
            "and access must be recorded."
        )

        submitted = st.form_submit_button(
            "🚨 Initiate Emergency Access"
        )

    if submitted:

        if not confirm_emergency:

            st.warning(
                "Please confirm the emergency action."
            )

        elif len(emergency_reason.strip()) < 15:

            st.warning(
                "Please provide a detailed justification "
                "of at least 15 characters."
            )

        else:

            try:

                user_id = user_options[
                    selected_user_label
                ]

                resource_id = resource_options[
                    selected_resource_label
                ]

                role_id = role_options[
                    selected_role_name
                ]

                actor_id = user_options[
                    operator_name
                ]

                request_id, grant_id = (
                    create_emergency_grant(
                        user_id=int(user_id),
                        resource_id=int(resource_id),
                        role_id=int(role_id),
                        actor_id=int(actor_id),
                        duration_hours=int(duration_hours),
                        reason=emergency_reason.strip()
                    )
                )

                st.success(
                    f"Emergency access recorded successfully! "
                    f"Request ID: {request_id}, "
                    f"Grant ID: {grant_id}"
                )

                st.rerun()

            except Exception as e:

                st.error(
                    f"Unable to initiate emergency access: {e}"
                )

else:

    st.info(
        "Active users, databases and roles "
        "are required to initiate emergency access."
    )


st.markdown("---")
st.header("📋 Emergency Access Inventory")

if not emergency_df.empty:

    st.dataframe(
        emergency_df,
        use_container_width=True,
        hide_index=True
    )

else:

    st.info("No emergency access records found.")

st.markdown("---")
st.header("🚫 Revoke Emergency Access")

if not emergency_df.empty:

    active_emergency_df = emergency_df[
        emergency_df["Grant_Status"] == "Active"
    ].copy()

else:

    active_emergency_df = pd.DataFrame()


if not active_emergency_df.empty and not active_users_df.empty:

    active_operator_options = {
        f"{row['full_name']} (ID: {row['user_id']})":
        int(row["user_id"])
        for _, row in active_users_df.iterrows()
    }

    operator_label = st.selectbox(
        "Revoking Operator",
        list(active_operator_options.keys()),
        key="revoke_emergency_operator"
    )

    revoke_actor_id = active_operator_options[
        operator_label
    ]

    grant_options = {
        f"Grant #{row['Grant_ID']} | "
        f"{row['User_Name']} | "
        f"{row['Database_Name']} | "
        f"{row['Role']}":
        int(row["Grant_ID"])
        for _, row in active_emergency_df.iterrows()
    }

    selected_grant_label = st.selectbox(
        "Select Emergency Grant",
        list(grant_options.keys())
    )

    selected_grant_id = grant_options[
        selected_grant_label
    ]

    revoke_reason = st.text_area(
        "Revocation Justification",
        placeholder=(
            "Explain why emergency access "
            "is being revoked."
        )
    )

    confirm_revoke = st.checkbox(
        "I confirm that I want to revoke "
        "the selected emergency grant."
    )

    if st.button("🚫 Revoke Emergency Grant"):

        if not confirm_revoke:

            st.warning(
                "Please confirm revocation."
            )

        elif not revoke_reason.strip():

            st.warning(
                "Please enter a revocation reason."
            )

        else:

            try:

                revoke_emergency_grant(
                    grant_id=int(selected_grant_id),
                    actor_id=int(revoke_actor_id),
                    reason=revoke_reason.strip()
                )

                st.success(
                    "Emergency grant revoked successfully!"
                )

                st.rerun()

            except Exception as e:

                st.error(
                    f"Revocation failed: {e}"
                )

else:

    st.info(
        "No active emergency grants to revoke."
    )

st.markdown("---")
st.header("📜 Emergency Access History")

if not emergency_df.empty:

    history_df = emergency_df.copy()

    search = st.text_input(
        "Search by user, database or role",
        key="emergency_history_search"
    )

    if search.strip():

        search_text = search.strip()

        mask = (
            history_df["User_Name"].str.contains(
                search_text, case=False, na=False
            )
            |
            history_df["Database_Name"].str.contains(
                search_text, case=False, na=False
            )
            |
            history_df["Role"].str.contains(
                search_text, case=False, na=False
            )
        )

        history_df = history_df[mask]

    st.dataframe(
        history_df,
        use_container_width=True,
        hide_index=True
    )

    csv_data = history_df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        "⬇️ Download Emergency Access Report",
        data=csv_data,
        file_name="secureaccess_emergency_report.csv",
        mime="text/csv"
    )

else:

    st.info("No emergency access history to display.")

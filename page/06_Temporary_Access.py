
import streamlit as st
import pandas as pd
from db_connection import get_connection

st.set_page_config(page_title="Temporary Access", layout="wide")

st.title("⏳ Temporary Access Management")
st.caption("Monitor, expire and revoke database access grants.")


def expire_grants():

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            UPDATE access_grants
            SET grant_status = 'Expired'
            WHERE grant_status = 'Active'
              AND expires_at <= NOW()
        """)

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()


def fetch_grants():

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
            ag.grant_status AS Grant_Status
        FROM access_grants ag
        JOIN users u ON ag.user_id = u.user_id
        JOIN database_resources db
            ON ag.resource_id = db.resource_id
        JOIN roles r ON ag.role_id = r.role_id
        JOIN users reviewer
            ON ag.granted_by = reviewer.user_id
        ORDER BY ag.grant_id DESC
    """

    df = pd.read_sql(query, conn)
    conn.close()
    return df


def fetch_reviewers():

    conn = get_connection()

    query = """
        SELECT user_id, full_name
        FROM users
        WHERE status = 'Active'
        ORDER BY full_name
    """

    df = pd.read_sql(query, conn)
    conn.close()
    return df


def revoke_grant(grant_id, actor_id, comments):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        
        cursor.execute("""
            SELECT grant_status
            FROM access_grants
            WHERE grant_id = %s
            FOR UPDATE
        """, (grant_id,))

        record = cursor.fetchone()

        if record is None:
            raise Exception("Grant not found.")

        if record[0] != "Active":
            raise Exception("Only active grants can be revoked.")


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
            "Access Revoked",
            "access_grant",
            grant_id,
            comments
        ))

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()



try:
    expire_grants()
except Exception as e:
    st.error(f"Unable to update expired grants: {e}")


grants_df = fetch_grants()

if not grants_df.empty:

    total_grants = len(grants_df)

    active_count = (
        grants_df["Grant_Status"] == "Active"
    ).sum()

    expired_count = (
        grants_df["Grant_Status"] == "Expired"
    ).sum()

    revoked_count = (
        grants_df["Grant_Status"] == "Revoked"
    ).sum()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Grants", total_grants)
    col2.metric("Active Grants", int(active_count))
    col3.metric("Expired Grants", int(expired_count))
    col4.metric("Revoked Grants", int(revoked_count))

else:

    st.info("No access grants found.")


st.markdown("---")
st.header("📋 Access Grant Inventory")

if not grants_df.empty:

    search = st.text_input(
        "Search by user, database or role"
    )

    filtered_df = grants_df.copy()

    if search:

        mask = (
            filtered_df["User_Name"].str.contains(
                search, case=False, na=False
            )
            |
            filtered_df["Database_Name"].str.contains(
                search, case=False, na=False
            )
            |
            filtered_df["Role"].str.contains(
                search, case=False, na=False
            )
        )

        filtered_df = filtered_df[mask]

    status_filter = st.selectbox(
        "Filter by Grant Status",
        ["All", "Active", "Expired", "Revoked"]
    )

    if status_filter != "All":

        filtered_df = filtered_df[
            filtered_df["Grant_Status"] == status_filter
        ]

    st.dataframe(
        filtered_df,
        use_container_width=True,
        hide_index=True
    )


st.markdown("---")
st.header("🚫 Revoke Active Access")

active_grants = grants_df[
    grants_df["Grant_Status"] == "Active"
].copy() if not grants_df.empty else pd.DataFrame()

reviewers_df = fetch_reviewers()

if not active_grants.empty and not reviewers_df.empty:

    reviewer_options = {
        row["full_name"]: int(row["user_id"])
        for _, row in reviewers_df.iterrows()
    }

    reviewer_name = st.selectbox(
        "Select Revoking Administrator",
        list(reviewer_options.keys()),
        key="revoke_reviewer"
    )

    actor_id = reviewer_options[reviewer_name]

    grant_options = {
        f"Grant #{row['Grant_ID']} | "
        f"{row['User_Name']} | "
        f"{row['Database_Name']} | "
        f"{row['Role']}":
        int(row["Grant_ID"])
        for _, row in active_grants.iterrows()
    }

    selected_grant_label = st.selectbox(
        "Select an active grant to revoke",
        list(grant_options.keys())
    )

    selected_grant_id = grant_options[
        selected_grant_label
    ]

    revoke_comments = st.text_area(
        "Revocation Reason",
        placeholder="Explain why this access is being revoked."
    )

    confirm_revoke = st.checkbox(
        "I confirm that I want to revoke this grant."
    )

    if st.button("Revoke Selected Access"):

        if not confirm_revoke:

            st.warning(
                "Please confirm revocation before proceeding."
            )

        elif not revoke_comments.strip():

            st.warning(
                "Please enter a revocation reason."
            )

        else:

            try:

                revoke_grant(
                    grant_id=int(selected_grant_id),
                    actor_id=int(actor_id),
                    comments=revoke_comments.strip()
                )

                st.success(
                    f"Grant #{selected_grant_id} revoked successfully!"
                )

                st.rerun()

            except Exception as e:

                st.error(
                    f"Unable to revoke grant: {e}"
                )

else:

    st.info(
        "No active grants or active reviewers available."
    )


st.markdown("---")
st.header("📅 Expiry Overview")

if not grants_df.empty:

    active_grants = grants_df[
        grants_df["Grant_Status"] == "Active"
    ].copy()

    if not active_grants.empty:

        active_grants["Expires_At"] = pd.to_datetime(
            active_grants["Expires_At"]
        )

        active_grants = active_grants.sort_values(
            "Expires_At"
        )

        st.dataframe(
            active_grants[
                [
                    "Grant_ID",
                    "User_Name",
                    "Database_Name",
                    "Role",
                    "Expires_At"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No active grants to monitor.")

else:

    st.info("No grants available.")

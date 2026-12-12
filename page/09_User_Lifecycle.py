
import streamlit as st
import pandas as pd
from db_connection import get_connection

st.set_page_config(page_title="User Lifecycle", layout="wide")

st.title("👤 User Lifecycle Management")
st.caption("Monitor user status and manage access during account lifecycle changes.")


def fetch_users():

    conn = get_connection()

    query = """
        SELECT
            u.user_id AS User_ID,
            u.full_name AS Full_Name,
            u.email AS Email,
            u.status AS User_Status,
            d.department_name AS Department
        FROM users u
        LEFT JOIN departments d
            ON u.department_id = d.department_id
        ORDER BY u.full_name
    """

    df = pd.read_sql(query, conn)
    conn.close()
    return df


def fetch_user_access():

    conn = get_connection()

    query = """
        SELECT
            ag.grant_id AS Grant_ID,
            ag.user_id AS User_ID,
            u.full_name AS Full_Name,
            u.email AS Email,
            u.status AS User_Status,
            d.department_name AS Department,
            db.resource_name AS Database_Name,
            db.sensitivity AS Sensitivity,
            r.role_name AS Role,
            ag.granted_at AS Granted_At,
            ag.expires_at AS Expires_At,
            ag.grant_status AS Grant_Status
        FROM access_grants ag
        JOIN users u ON ag.user_id = u.user_id
        LEFT JOIN departments d
            ON u.department_id = d.department_id
        JOIN database_resources db
            ON ag.resource_id = db.resource_id
        JOIN roles r ON ag.role_id = r.role_id
        ORDER BY u.full_name, ag.grant_id DESC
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


def cleanup_inactive_user_grants(
    user_id,
    actor_id,
    reason
):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        
        cursor.execute("""
            SELECT grant_id
            FROM access_grants
            WHERE user_id = %s
              AND grant_status = 'Active'
            FOR UPDATE
        """, (user_id,))

        grant_records = cursor.fetchall()

        
        cursor.execute("""
            SELECT status
            FROM users
            WHERE user_id = %s
        """, (user_id,))

        user_record = cursor.fetchone()

        if user_record is None:
            raise Exception("User not found.")

        if user_record[0] != "Inactive":
            raise Exception(
                "Cleanup is permitted only for inactive users."
            )

        if not grant_records:
            raise Exception(
                "This user has no active grants to clean up."
            )

        
        for grant_record in grant_records:

            grant_id = int(grant_record[0])

            cursor.execute("""
                UPDATE access_grants
                SET grant_status = 'Revoked'
                WHERE grant_id = %s
                  AND grant_status = 'Active'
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
                "Inactive User Access Cleanup",
                "access_grant",
                grant_id,
                f"Grant revoked for inactive user ID {user_id}. "
                f"Reason: {reason}"
            ))

        conn.commit()

        return len(grant_records)

    except Exception:

        conn.rollback()
        raise

    finally:

        cursor.close()
        conn.close()


users_df = fetch_users()
access_df = fetch_user_access()
reviewers_df = fetch_reviewers()


st.header("📊 User Overview")

total_users = len(users_df)

active_users_count = (
    users_df["User_Status"] == "Active"
).sum()

inactive_users_count = (
    users_df["User_Status"] == "Inactive"
).sum()

active_grant_count = (
    access_df["Grant_Status"] == "Active"
).sum() if not access_df.empty else 0

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Users", total_users)
col2.metric("Active Users", int(active_users_count))
col3.metric("Inactive Users", int(inactive_users_count))
col4.metric("Active Grants", int(active_grant_count))


st.markdown("---")
st.header("📋 User Directory")

if not users_df.empty:

    user_search = st.text_input(
        "Search user by name, email or department"
    )

    filtered_users = users_df.copy()

    if user_search.strip():

        search = user_search.strip()

        mask = (
            filtered_users["Full_Name"].str.contains(
                search, case=False, na=False
            )
            |
            filtered_users["Email"].str.contains(
                search, case=False, na=False
            )
            |
            filtered_users["Department"].str.contains(
                search, case=False, na=False
            )
        )

        filtered_users = filtered_users[mask]

    status_filter = st.selectbox(
        "Filter by User Status",
        ["All", "Active", "Inactive"]
    )

    if status_filter != "All":

        filtered_users = filtered_users[
            filtered_users["User_Status"] == status_filter
        ]

    st.dataframe(
        filtered_users,
        use_container_width=True,
        hide_index=True
    )


st.markdown("---")
st.header("🚨 Inactive Users with Active Grants")

if not access_df.empty:

    inactive_access_df = access_df[
        (access_df["User_Status"] == "Inactive")
        &
        (access_df["Grant_Status"] == "Active")
    ].copy()

else:

    inactive_access_df = pd.DataFrame()


if not inactive_access_df.empty:

    st.warning(
        f"{len(inactive_access_df)} active grant(s) "
        "are assigned to inactive users."
    )

    st.dataframe(
        inactive_access_df[
            [
                "Grant_ID",
                "User_ID",
                "Full_Name",
                "Department",
                "Database_Name",
                "Sensitivity",
                "Role",
                "Expires_At"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )

else:

    st.success(
        "No inactive users currently hold active grants."
    )


st.markdown("---")
st.header("🔍 Individual User Access Summary")

if not users_df.empty:

    user_options = {
        f"{row['Full_Name']} (ID: {row['User_ID']})":
        int(row["User_ID"])
        for _, row in users_df.iterrows()
    }

    selected_user_label = st.selectbox(
        "Select a user",
        list(user_options.keys()),
        key="lifecycle_user"
    )

    selected_user_id = user_options[
        selected_user_label
    ]

    selected_user_access = access_df[
        access_df["User_ID"] == selected_user_id
    ].copy() if not access_df.empty else pd.DataFrame()

    selected_user_record = users_df[
        users_df["User_ID"] == selected_user_id
    ].iloc[0]

    st.write(
        "**User Status:**",
        selected_user_record["User_Status"]
    )

    st.write(
        "**Department:**",
        selected_user_record["Department"]
    )

    if not selected_user_access.empty:

        st.dataframe(
            selected_user_access[
                [
                    "Grant_ID",
                    "Database_Name",
                    "Sensitivity",
                    "Role",
                    "Granted_At",
                    "Expires_At",
                    "Grant_Status"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No access grant records for this user.")



st.markdown("---")
st.header("🧹 Inactive Account Access Cleanup")

if not inactive_access_df.empty and not reviewers_df.empty:

    
    cleanup_users = (
        inactive_access_df[
            ["User_ID", "Full_Name", "Department"]
        ]
        .drop_duplicates(subset=["User_ID"])
        .sort_values("Full_Name")
    )

    cleanup_user_options = {
        f"{row['Full_Name']} (ID: {row['User_ID']})":
        int(row["User_ID"])
        for _, row in cleanup_users.iterrows()
    }

    reviewer_options = {
        row["full_name"]: int(row["user_id"])
        for _, row in reviewers_df.iterrows()
    }

    cleanup_reviewer_name = st.selectbox(
        "Cleanup Reviewer",
        list(reviewer_options.keys()),
        key="cleanup_reviewer"
    )

    cleanup_actor_id = reviewer_options[
        cleanup_reviewer_name
    ]

    selected_cleanup_label = st.selectbox(
        "Select inactive user for cleanup",
        list(cleanup_user_options.keys())
    )

    cleanup_user_id = cleanup_user_options[
        selected_cleanup_label
    ]

    
    selected_cleanup_grants = inactive_access_df[
        inactive_access_df["User_ID"] == cleanup_user_id
    ].copy()

    st.write("**Active grants that will be revoked:**")

    st.dataframe(
        selected_cleanup_grants[
            [
                "Grant_ID",
                "Database_Name",
                "Sensitivity",
                "Role",
                "Expires_At"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )

    cleanup_reason = st.text_area(
        "Cleanup Reason",
        placeholder=(
            "Explain why access is being revoked "
            "for this inactive user."
        )
    )

    confirm_cleanup = st.checkbox(
        "I confirm that I want to revoke all active grants "
        "for this inactive user."
    )

    if st.button("🧹 Revoke All Active Grants"):

        if not confirm_cleanup:

            st.warning(
                "Please confirm the cleanup action."
            )

        elif not cleanup_reason.strip():

            st.warning(
                "Please enter a cleanup reason."
            )

        else:

            try:

                revoked_count = cleanup_inactive_user_grants(
                    user_id=int(cleanup_user_id),
                    actor_id=int(cleanup_actor_id),
                    reason=cleanup_reason.strip()
                )

                st.success(
                    f"{revoked_count} active grant(s) "
                    "revoked successfully."
                )

                st.rerun()

            except Exception as e:

                st.error(
                    f"Cleanup failed: {e}"
                )

else:

    st.info(
        "No inactive users with active grants, "
        "or no active reviewers are available."
    )

st.markdown("---")
st.header("📥 Lifecycle Report")

if not users_df.empty:

    report_df = users_df.copy()

    if not access_df.empty:

        grant_counts = (
            access_df.groupby("User_ID")
            .size()
            .reset_index(name="Total_Grant_Records")
        )

        active_counts = (
            access_df[
                access_df["Grant_Status"] == "Active"
            ]
            .groupby("User_ID")
            .size()
            .reset_index(name="Active_Grant_Count")
        )

        report_df = report_df.merge(
            grant_counts,
            on="User_ID",
            how="left"
        )

        report_df = report_df.merge(
            active_counts,
            on="User_ID",
            how="left"
        )

    else:

        report_df["Total_Grant_Records"] = 0
        report_df["Active_Grant_Count"] = 0

    report_df["Total_Grant_Records"] = (
        report_df["Total_Grant_Records"]
        .fillna(0)
        .astype(int)
    )

    report_df["Active_Grant_Count"] = (
        report_df["Active_Grant_Count"]
        .fillna(0)
        .astype(int)
    )

    csv_data = report_df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        "⬇️ Download User Lifecycle Report",
        data=csv_data,
        file_name="secureaccess_user_lifecycle.csv",
        mime="text/csv"
    )

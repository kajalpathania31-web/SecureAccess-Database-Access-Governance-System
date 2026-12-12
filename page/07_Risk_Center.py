
import streamlit as st
import pandas as pd
from db_connection import get_connection

st.set_page_config(page_title="Risk Center", layout="wide")

st.title("⚠️ Risk Center")
st.caption("Identify potentially risky database access and governance issues.")


def fetch_active_grants():

    conn = get_connection()

    query = """
        SELECT
            ag.grant_id AS Grant_ID,
            ag.user_id AS User_ID,
            u.full_name AS User_Name,
            u.email AS Email,
            u.status AS User_Status,
            d.department_name AS Department,
            ag.resource_id AS Resource_ID,
            db.resource_name AS Database_Name,
            db.sensitivity AS Sensitivity,
            ag.role_id AS Role_ID,
            r.role_name AS Role,
            ag.granted_by AS Granted_By_ID,
            ag.granted_at AS Granted_At,
            ag.expires_at AS Expires_At,
            ag.grant_status AS Grant_Status
        FROM access_grants ag
        JOIN users u ON ag.user_id = u.user_id
        JOIN departments d ON u.department_id = d.department_id
        JOIN database_resources db
            ON ag.resource_id = db.resource_id
        JOIN roles r ON ag.role_id = r.role_id
        WHERE ag.grant_status = 'Active'
        ORDER BY ag.grant_id DESC
    """

    df = pd.read_sql(query, conn)
    conn.close()
    return df


def fetch_all_grants():

    conn = get_connection()

    query = """
        SELECT
            ag.grant_id AS Grant_ID,
            u.full_name AS User_Name,
            u.status AS User_Status,
            db.resource_name AS Database_Name,
            db.sensitivity AS Sensitivity,
            r.role_name AS Role,
            ag.granted_at AS Granted_At,
            ag.expires_at AS Expires_At,
            ag.grant_status AS Grant_Status
        FROM access_grants ag
        JOIN users u ON ag.user_id = u.user_id
        JOIN database_resources db
            ON ag.resource_id = db.resource_id
        JOIN roles r ON ag.role_id = r.role_id
        ORDER BY ag.grant_id DESC
    """

    df = pd.read_sql(query, conn)
    conn.close()
    return df


def fetch_resources():

    conn = get_connection()

    query = """
        SELECT
            resource_id,
            resource_name,
            sensitivity,
            engine
        FROM database_resources
    """

    df = pd.read_sql(query, conn)
    conn.close()
    return df


def fetch_users():

    conn = get_connection()

    query = """
        SELECT
            user_id,
            full_name,
            status,
            department_id
        FROM users
    """

    df = pd.read_sql(query, conn)
    conn.close()
    return df




active_grants = fetch_active_grants()
all_grants = fetch_all_grants()
resources_df = fetch_resources()
users_df = fetch_users()

inactive_risks = active_grants[
    active_grants["User_Status"] == "Inactive"
].copy()



admin_risks = active_grants[
    active_grants["Role"].str.contains(
        "Admin", case=False, na=False
    )
].copy()




critical_risks = active_grants[
    active_grants["Sensitivity"].str.contains(
        "Critical", case=False, na=False
    )
].copy()




high_risks = active_grants[
    active_grants["Sensitivity"].str.contains(
        "High", case=False, na=False
    )
].copy()


active_grants_copy = active_grants.copy()

active_grants_copy["Expires_At"] = pd.to_datetime(
    active_grants_copy["Expires_At"]
)

expired_active_risks = active_grants_copy[
    active_grants_copy["Expires_At"] <= pd.Timestamp.now()
].copy()




inactive_users = users_df[
    users_df["status"] == "Inactive"
].copy()


st.header("📊 Security Risk Summary")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Inactive Users with Access",
    len(inactive_risks)
)

col2.metric(
    "Administrative Grants",
    len(admin_risks)
)

col3.metric(
    "Critical Database Grants",
    len(critical_risks)
)

col4.metric(
    "Expired but Active Grants",
    len(expired_active_risks)
)


st.markdown("---")
st.header("🚨 Inactive Users with Active Access")

if not inactive_risks.empty:

    st.warning(
        f"{len(inactive_risks)} active grant(s) "
        "belong to inactive user accounts."
    )

    st.dataframe(
        inactive_risks[
            [
                "Grant_ID",
                "User_Name",
                "Email",
                "Department",
                "Database_Name",
                "Role",
                "Expires_At"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )

else:

    st.success("No inactive users with active grants found.")


st.markdown("---")
st.header("🔑 Administrative Access")

if not admin_risks.empty:

    st.warning(
        f"{len(admin_risks)} administrative grant(s) found."
    )

    st.dataframe(
        admin_risks[
            [
                "Grant_ID",
                "User_Name",
                "User_Status",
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

    st.success("No active administrative grants found.")



st.markdown("---")
st.header("🔴 Critical Database Access")

if not critical_risks.empty:

    st.warning(
        f"{len(critical_risks)} active grant(s) "
        "on critical databases found."
    )

    st.dataframe(
        critical_risks[
            [
                "Grant_ID",
                "User_Name",
                "User_Status",
                "Database_Name",
                "Role",
                "Expires_At"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )

else:

    st.success("No active grants on critical databases found.")



st.markdown("---")
st.header("🟠 High-Sensitivity Database Access")

if not high_risks.empty:

    st.info(
        f"{len(high_risks)} active grant(s) "
        "on high-sensitivity databases found."
    )

    st.dataframe(
        high_risks[
            [
                "Grant_ID",
                "User_Name",
                "Database_Name",
                "Role",
                "Sensitivity",
                "Expires_At"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )

else:

    st.success("No active grants on high-sensitivity databases found.")



st.markdown("---")
st.header("⏰ Expired Grants Still Marked Active")

if not expired_active_risks.empty:

    st.error(
        f"{len(expired_active_risks)} grant(s) "
        "have passed their expiry date but remain Active."
    )

    st.dataframe(
        expired_active_risks[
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

    st.success("No expired grants still marked Active.")



st.markdown("---")
st.header("👤 Inactive Account Overview")

if not inactive_users.empty:

    st.info(
        f"{len(inactive_users)} inactive user account(s) "
        "exist in the system."
    )

    st.dataframe(
        inactive_users,
        use_container_width=True,
        hide_index=True
    )

else:

    st.success("All user accounts are active.")


st.markdown("---")
st.header("🗄️ Database Sensitivity Overview")

if not resources_df.empty:

    sensitivity_counts = (
        resources_df["sensitivity"]
        .value_counts()
        .reset_index()
    )

    sensitivity_counts.columns = [
        "Sensitivity",
        "Database_Count"
    ]

    st.bar_chart(
        sensitivity_counts.set_index("Sensitivity")
    )


st.markdown("---")
st.header("📋 Complete Grant Inventory")

if not all_grants.empty:

    st.dataframe(
        all_grants,
        use_container_width=True,
        hide_index=True
    )

else:

    st.info("No grant records available.")

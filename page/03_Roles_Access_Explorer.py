
import streamlit as st
import pandas as pd
from db_connection import get_connection

st.set_page_config(page_title="Roles & Access Explorer", layout="wide")

st.title("🔐 Roles & Access Explorer")
st.caption("Explore user access assignments and role-based permissions.")


def fetch_access_assignments():

    conn = get_connection()

    query = """
        SELECT
            u.full_name AS User_Name,
            u.email AS Email,
            u.status AS User_Status,
            d.department_name AS Department,
            r.role_name AS Role,
            db.resource_name AS Database_Name,
            db.engine AS Database_Engine,
            db.sensitivity AS Sensitivity,
            ur.assignment_source AS Access_Source
        FROM user_roles ur
        JOIN users u ON ur.user_id = u.user_id
        JOIN departments d ON u.department_id = d.department_id
        JOIN roles r ON ur.role_id = r.role_id
        JOIN database_resources db
            ON ur.resource_id = db.resource_id
        ORDER BY u.full_name
    """

    df = pd.read_sql(query, conn)
    conn.close()

    return df



def fetch_role_permissions():

    conn = get_connection()

    query = """
        SELECT
            r.role_name AS Role,
            p.permission_name AS Permission,
            p.description AS Description
        FROM role_permissions rp
        JOIN roles r ON rp.role_id = r.role_id
        JOIN permissions p ON rp.permission_id = p.permission_id
        ORDER BY r.role_name, p.permission_name
    """

    df = pd.read_sql(query, conn)
    conn.close()

    return df



st.header("👥 User Access Assignments")

access_df = fetch_access_assignments()

if not access_df.empty:

    st.metric("Total Access Assignments", len(access_df))

    # Search
    search = st.text_input(
        "Search by user, role or database"
    )

    filtered_df = access_df.copy()

    if search:

        mask = (
            filtered_df["User_Name"].str.contains(
                search, case=False, na=False
            )
            |
            filtered_df["Role"].str.contains(
                search, case=False, na=False
            )
            |
            filtered_df["Database_Name"].str.contains(
                search, case=False, na=False
            )
        )

        filtered_df = filtered_df[mask]

    # Status filter
    status_filter = st.selectbox(
        "Filter by User Status",
        ["All", "Active", "Inactive"]
    )

    if status_filter != "All":

        filtered_df = filtered_df[
            filtered_df["User_Status"] == status_filter
        ]

    # Role filter
    role_filter = st.selectbox(
        "Filter by Role",
        ["All"] + sorted(access_df["Role"].unique().tolist())
    )

    if role_filter != "All":

        filtered_df = filtered_df[
            filtered_df["Role"] == role_filter
        ]

    st.dataframe(
        filtered_df,
        use_container_width=True,
        hide_index=True
    )

else:

    st.info("No access assignments found.")



st.markdown("---")
st.header("🛡️ Role Permission Explorer")

permissions_df = fetch_role_permissions()

if not permissions_df.empty:

    available_roles = sorted(
        permissions_df["Role"].unique().tolist()
    )

    selected_role = st.selectbox(
        "Select a role to explore its permissions",
        available_roles
    )

    role_df = permissions_df[
        permissions_df["Role"] == selected_role
    ]

    st.subheader(f"Permissions for {selected_role}")

    st.dataframe(
        role_df,
        use_container_width=True,
        hide_index=True
    )

    st.metric(
        "Number of Permissions",
        len(role_df)
    )

else:

    st.warning("No role permissions found.")



st.markdown("---")
st.header("📊 Role-Permission Matrix")

if not permissions_df.empty:

    matrix = pd.crosstab(
        permissions_df["Role"],
        permissions_df["Permission"]
    )

    matrix = matrix.clip(upper=1)

    st.dataframe(
        matrix,
        use_container_width=True
    )

    st.caption(
        "1 = Permission assigned | 0 = Permission not assigned"
    )



st.markdown("---")
st.header("⚠️ Access Risk Highlights")

if not access_df.empty:

    inactive_access = access_df[
        access_df["User_Status"] == "Inactive"
    ]

    admin_access = access_df[
        access_df["Role"].str.contains(
            "Admin", case=False, na=False
        )
    ]

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("Inactive Users with Access")

        if not inactive_access.empty:

            st.warning(
                f"{len(inactive_access)} inactive access assignment(s) found."
            )

            st.dataframe(
                inactive_access,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.success("No inactive users with access.")

    with col2:

        st.subheader("Administrative Access")

        if not admin_access.empty:

            st.info(
                f"{len(admin_access)} administrative assignment(s) found."
            )

            st.dataframe(
                admin_access,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info("No administrative assignments found.")


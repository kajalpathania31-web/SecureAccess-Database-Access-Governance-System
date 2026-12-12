import streamlit as st
import pandas as pd
from db_connection import get_connection

st.set_page_config(page_title="User Management", layout="wide")

st.title("👥 User Management")
st.caption("Add, view, search and manage organization users.")


def fetch_users():
    conn = get_connection()

    query = """
        SELECT u.user_id, u.full_name, u.email,
               d.department_name, u.status, u.last_login,
               u.created_at
        FROM users u
        LEFT JOIN departments d
            ON u.department_id = d.department_id
        ORDER BY u.user_id
    """

    df = pd.read_sql(query, conn)
    conn.close()
    return df



def fetch_departments():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT department_id, department_name
        FROM departments
        ORDER BY department_name
    """)

    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    return rows


st.subheader("➕ Add New User")

departments = fetch_departments()

with st.form("add_user_form"):
    full_name = st.text_input("Full Name")
    email = st.text_input("Email Address")

    department_names = [d[1] for d in departments]

    department_name = st.selectbox(
        "Department",
        department_names
    )

    submitted = st.form_submit_button("Add User")

    if submitted:
        if not full_name.strip() or not email.strip():
            st.warning("Please enter both name and email.")
        elif "@" not in email or "." not in email:
            st.warning("Please enter a valid email address.")
        else:
            department_id = next(
                d[0] for d in departments
                if d[1] == department_name
            )

            try:
                conn = get_connection()
                cursor = conn.cursor()

                cursor.execute("""
                    INSERT INTO users
                    (full_name, email, department_id, status)
                    VALUES (%s, %s, %s, 'Active')
                """, (full_name.strip(), email.strip(), department_id))

                conn.commit()

                cursor.close()
                conn.close()

                st.success("User added successfully!")
                st.rerun()

            except Exception as e:
                st.error(f"Unable to add user: {e}")


st.markdown("---")
st.subheader("📋 Registered Users")

users_df = fetch_users()

search = st.text_input("Search by name or email")

if search:
    users_df = users_df[
        users_df["full_name"].str.contains(
            search, case=False, na=False
        )
        | users_df["email"].str.contains(
            search, case=False, na=False
        )
    ]

st.dataframe(
    users_df,
    use_container_width=True,
    hide_index=True
)



st.markdown("---")
st.subheader("🔄 Update User Status")

all_users = fetch_users()

if not all_users.empty:
    user_options = {
        f"{row['full_name']} (ID: {row['user_id']})": row["user_id"]
        for _, row in all_users.iterrows()
    }

    selected_user = st.selectbox(
        "Select User",
        list(user_options.keys())
    )

    selected_id = user_options[selected_user]

    current_status = all_users.loc[
        all_users["user_id"] == selected_id,
        "status"
    ].iloc[0]

    new_status = st.selectbox(
        "New Status",
        ["Active", "Inactive"],
        index=0 if current_status == "Active" else 1
    )

    if st.button("Update User Status"):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE users
            SET status = %s
            WHERE user_id = %s
        """, (new_status, selected_id))

        conn.commit()
        cursor.close()
        conn.close()

        st.success("User status updated successfully!")
        st.rerun()
else:
    st.info("No users available.")
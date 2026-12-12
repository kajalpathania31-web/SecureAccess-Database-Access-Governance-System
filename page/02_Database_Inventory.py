import streamlit as st
import pandas as pd
from db_connection import get_connection

st.set_page_config(page_title="Database Inventory", layout="wide")

st.title("🗄️ Database Inventory")
st.caption("Register, view, search and manage database resources.")


def fetch_resources():
    conn = get_connection()

    query = """
        SELECT resource_id, resource_name, engine,
               sensitivity, description
        FROM database_resources
        ORDER BY resource_id
    """

    df = pd.read_sql(query, conn)
    conn.close()
    return df



st.subheader("➕ Register a Database")

with st.form("add_database_form"):
    resource_name = st.text_input("Database Name")

    engine = st.selectbox(
        "Database Engine",
        ["MySQL", "PostgreSQL", "SQL Server", "Oracle", "SQLite", "Other"]
    )

    sensitivity = st.selectbox(
        "Sensitivity Level",
        ["Low", "Medium", "High", "Critical"]
    )

    description = st.text_area("Description")

    submitted = st.form_submit_button("Register Database")

    if submitted:
        if not resource_name.strip():
            st.warning("Please enter a database name.")
        else:
            try:
                conn = get_connection()
                cursor = conn.cursor()

                cursor.execute("""
                    INSERT INTO database_resources
                    (resource_name, engine, sensitivity, description)
                    VALUES (%s, %s, %s, %s)
                """, (
                    resource_name.strip(),
                    engine,
                    sensitivity,
                    description.strip()
                ))

                conn.commit()
                cursor.close()
                conn.close()

                st.success("Database registered successfully!")
                st.rerun()

            except Exception as e:
                st.error(f"Unable to register database: {e}")



st.markdown("---")
st.subheader("📋 Registered Databases")

resources_df = fetch_resources()

search = st.text_input("Search database by name or engine")

if search:
    resources_df = resources_df[
        resources_df["resource_name"].str.contains(
            search, case=False, na=False
        )
        | resources_df["engine"].str.contains(
            search, case=False, na=False
        )
    ]

st.dataframe(
    resources_df,
    use_container_width=True,
    hide_index=True
)



st.markdown("---")
st.subheader("📊 Sensitivity Overview")

all_resources = fetch_resources()

if not all_resources.empty:
    sensitivity_counts = (
        all_resources["sensitivity"]
        .value_counts()
        .reset_index()
    )

    sensitivity_counts.columns = ["Sensitivity", "Count"]

    st.bar_chart(
        sensitivity_counts.set_index("Sensitivity")
    )
else:
    st.info("No database resources registered yet.")



st.markdown("---")
st.subheader("🗑️ Remove Database Resource")

all_resources = fetch_resources()

if not all_resources.empty:

    resource_options = {
        f"{row['resource_name']} (ID: {row['resource_id']})":
        row["resource_id"]
        for _, row in all_resources.iterrows()
    }

    selected_resource = st.selectbox(
        "Select a database resource to remove",
        list(resource_options.keys())
    )

    selected_id = resource_options[selected_resource]

    if st.button("Check Deletion Eligibility"):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                (SELECT COUNT(*) FROM user_roles
                 WHERE resource_id = %s)
                +
                (SELECT COUNT(*) FROM access_requests
                 WHERE resource_id = %s)
                +
                (SELECT COUNT(*) FROM access_grants
                 WHERE resource_id = %s)
        """, (selected_id, selected_id, selected_id))

        usage_count = cursor.fetchone()[0]

        cursor.close()
        conn.close()

        if usage_count == 0:
            st.session_state["deletable_resource"] = selected_id
            st.success("This resource can be deleted.")
        else:
            st.session_state.pop("deletable_resource", None)
            st.warning(
                "This resource is linked to access records or requests. "
                "It cannot be deleted safely."
            )

    if st.session_state.get("deletable_resource") == selected_id:

        confirm_delete = st.checkbox(
            "I confirm that I want to delete this database resource."
        )

        if confirm_delete:
            if st.button("Confirm Delete"):
                try:
                    conn = get_connection()
                    cursor = conn.cursor()

                    cursor.execute("""
                        DELETE FROM database_resources
                        WHERE resource_id = %s
                    """, (selected_id,))

                    conn.commit()
                    cursor.close()
                    conn.close()

                    st.session_state.pop("deletable_resource", None)

                    st.success("Database resource deleted.")
                    st.rerun()

                except Exception as e:
                    st.error(f"Deletion failed: {e}")
else:
    st.info("No database resources available.")
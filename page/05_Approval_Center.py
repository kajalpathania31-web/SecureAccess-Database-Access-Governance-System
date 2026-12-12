
import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from db_connection import get_connection

st.set_page_config(page_title="Approval Center", layout="wide")

st.title("✅ Approval Center")
st.caption("Review, approve or reject database access requests.")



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




def fetch_pending_requests():
    conn = get_connection()

    query = """
        SELECT
            ar.request_id AS Request_ID,
            u.user_id AS User_ID,
            u.full_name AS User_Name,
            u.status AS User_Status,
            d.department_name AS Department,
            db.resource_id AS Resource_ID,
            db.resource_name AS Database_Name,
            db.sensitivity AS Sensitivity,
            r.role_id AS Role_ID,
            r.role_name AS Requested_Role,
            ar.request_reason AS Justification,
            ar.requested_duration_hours AS Duration_Hours,
            ar.requested_at AS Request_Date
        FROM access_requests ar
        JOIN users u ON ar.user_id = u.user_id
        JOIN departments d ON u.department_id = d.department_id
        JOIN database_resources db
            ON ar.resource_id = db.resource_id
        JOIN roles r ON ar.role_id = r.role_id
        WHERE ar.request_status = 'Pending'
        ORDER BY ar.request_id DESC
    """

    df = pd.read_sql(query, conn)
    conn.close()
    return df




def fetch_all_requests():
    conn = get_connection()

    query = """
        SELECT
            ar.request_id AS Request_ID,
            u.full_name AS User_Name,
            db.resource_name AS Database_Name,
            r.role_name AS Requested_Role,
            ar.request_reason AS Justification,
            ar.requested_duration_hours AS Duration_Hours,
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



def process_request(
    request_id,
    user_id,
    resource_id,
    role_id,
    duration_hours,
    reviewer_id,
    decision,
    comments
):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        
        cursor.execute("""
            SELECT request_status
            FROM access_requests
            WHERE request_id = %s
            FOR UPDATE
        """, (request_id,))

        request_record = cursor.fetchone()

        if request_record is None:
            raise Exception("Request not found.")

        if request_record[0] != "Pending":
            raise Exception("This request has already been processed.")

        
        cursor.execute("""
            SELECT status
            FROM users
            WHERE user_id = %s
        """, (user_id,))

        user_record = cursor.fetchone()

        if user_record is None:
            raise Exception("Requesting user not found.")

        if decision == "Approved" and user_record[0] != "Active":
            raise Exception("Cannot approve access for an inactive user.")

        
        cursor.execute("""
            INSERT INTO request_approvals
            (
                request_id,
                approver_id,
                decision,
                comments
            )
            VALUES (%s, %s, %s, %s)
        """, (
            request_id,
            reviewer_id,
            decision,
            comments
        ))

        
        cursor.execute("""
            UPDATE access_requests
            SET request_status = %s
            WHERE request_id = %s
        """, (
            decision,
            request_id
        ))

        
        if decision == "Approved":

            if duration_hours is None or int(duration_hours) <= 0:
                raise Exception("Invalid requested access duration.")

            expiry_time = datetime.now() + timedelta(
                hours=int(duration_hours)
            )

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
                reviewer_id,
                expiry_time,
                "Active"
            ))

        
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
            reviewer_id,
            f"Access Request {decision}",
            "access_request",
            request_id,
            f"Request {request_id} was {decision.lower()}. "
            f"Reviewer comments: {comments}"
        ))

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()


st.header("📋 Pending Requests")

pending_df = fetch_pending_requests()
reviewers_df = fetch_reviewers()

col1, col2 = st.columns(2)

with col1:
    st.metric("Pending Requests", len(pending_df))

with col2:
    st.metric("Available Reviewers", len(reviewers_df))




reviewer_id = None

if not reviewers_df.empty:

    reviewer_options = {
        row["full_name"]: int(row["user_id"])
        for _, row in reviewers_df.iterrows()
    }

    reviewer_name = st.selectbox(
        "Select Reviewing Administrator",
        list(reviewer_options.keys())
    )

    reviewer_id = reviewer_options[reviewer_name]

else:
    st.warning("No active reviewers available.")




if not pending_df.empty and reviewer_id is not None:

    st.dataframe(
        pending_df[
            [
                "Request_ID",
                "User_Name",
                "User_Status",
                "Department",
                "Database_Name",
                "Sensitivity",
                "Requested_Role",
                "Duration_Hours",
                "Justification"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )

    request_options = {
        f"Request #{row['Request_ID']} | "
        f"{row['User_Name']} | "
        f"{row['Database_Name']} | "
        f"{row['Requested_Role']}":
        int(row["Request_ID"])
        for _, row in pending_df.iterrows()
    }

    selected_label = st.selectbox(
        "Select a request to review",
        list(request_options.keys())
    )

    selected_request_id = request_options[selected_label]

    selected_row = pending_df[
        pending_df["Request_ID"] == selected_request_id
    ].iloc[0]

    st.markdown("---")
    st.subheader("🔍 Request Details")

    col1, col2 = st.columns(2)

    with col1:
        st.write("**Request ID:**", selected_request_id)
        st.write("**User:**", selected_row["User_Name"])
        st.write("**Department:**", selected_row["Department"])
        st.write("**User Status:**", selected_row["User_Status"])

    with col2:
        st.write("**Database:**", selected_row["Database_Name"])
        st.write("**Sensitivity:**", selected_row["Sensitivity"])
        st.write("**Role:**", selected_row["Requested_Role"])
        st.write("**Requested Duration:**",
                 selected_row["Duration_Hours"], "hours")

    st.markdown("**Justification:**")
    st.info(selected_row["Justification"])

    if selected_row["User_Status"] != "Active":
        st.warning("This user is inactive. Approval is blocked.")

    comments = st.text_area(
        "Reviewer Comments",
        placeholder="Enter review comments..."
    )

    col_approve, col_reject = st.columns(2)

    with col_approve:
        approve_clicked = st.button(
            "✅ Approve Request",
            use_container_width=True
        )

    with col_reject:
        reject_clicked = st.button(
            "❌ Reject Request",
            use_container_width=True
        )

    if approve_clicked or reject_clicked:

        decision = "Approved" if approve_clicked else "Rejected"

        try:

            process_request(
                request_id=int(selected_request_id),
                user_id=int(selected_row["User_ID"]),
                resource_id=int(selected_row["Resource_ID"]),
                role_id=int(selected_row["Role_ID"]),
                duration_hours=int(selected_row["Duration_Hours"]),
                reviewer_id=int(reviewer_id),
                decision=decision,
                comments=comments.strip()
            )

            st.success(
                f"Request #{selected_request_id} "
                f"{decision.lower()} successfully!"
            )

            st.rerun()

        except Exception as e:

            st.error(f"Unable to process request: {e}")

else:

    st.info("No pending requests available for review.")



st.markdown("---")
st.header("📜 Request History")

history_df = fetch_all_requests()

if not history_df.empty:

    st.dataframe(
        history_df,
        use_container_width=True,
        hide_index=True
    )

else:

    st.info("No request history available.")


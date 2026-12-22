import os
import requests
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
TASKS_URL = f"{API_BASE_URL}/api/tasks"

st.set_page_config(
    page_title="Ubuntu Task Manager",
    page_icon="✅",
    layout="wide",
)

st.title("✅ Task Manager")
st.caption("Streamlit frontend + FastAPI backend + SQLite database")
st.divider()


def api_request(method, url, **kwargs):
    try:
        response = requests.request(method, url, timeout=5, **kwargs)
        response.raise_for_status()
        if response.content:
            return response.json(), None
        return None, None
    except requests.exceptions.ConnectionError:
        return None, (
            f"Cannot connect to FastAPI at {API_BASE_URL}. "
            "Start the backend first and try again."
        )
    except requests.exceptions.Timeout:
        return None, "The API request timed out. Check whether FastAPI is running."
    except requests.exceptions.HTTPError as exc:
        try:
            detail = response.json().get("detail", str(exc))
        except Exception:
            detail = str(exc)
        return None, f"API error: {detail}"
    except requests.exceptions.RequestException as exc:
        return None, f"Request failed: {exc}"


with st.sidebar:
    st.header("Server information")
    st.write("Frontend: Streamlit")
    st.write("Backend: FastAPI")
    st.write("Database: SQLite")
    st.code(API_BASE_URL, language="text")
    if st.button("Check API health", use_container_width=True):
        health, error = api_request("GET", f"{API_BASE_URL}/health")
        if error:
            st.error(error)
        else:
            st.success(f"API status: {health['status']}")

st.subheader("Add a new task")
with st.form("create_task_form", clear_on_submit=True):
    title = st.text_input("Task title", placeholder="Example: Complete Ubuntu deployment")
    description = st.text_area("Description", placeholder="Add task details (optional)")
    submitted = st.form_submit_button("Add task", type="primary")

if submitted:
    if not title.strip():
        st.warning("Please enter a task title.")
    else:
        created, error = api_request(
            "POST",
            TASKS_URL,
            json={"title": title, "description": description},
        )
        if error:
            st.error(error)
        else:
            st.success(f"Task #{created['id']} added successfully.")
            st.rerun()

st.divider()
st.subheader("Your tasks")

tasks, error = api_request("GET", TASKS_URL)
if error:
    st.error(error)
    st.info("Make sure the FastAPI backend is running in another terminal.")
elif not tasks:
    st.info("No tasks yet. Add your first task above.")
else:
    total = len(tasks)
    completed_count = sum(1 for task in tasks if task["completed"])
    col1, col2, col3 = st.columns(3)
    col1.metric("Total tasks", total)
    col2.metric("Completed", completed_count)
    col3.metric("Pending", total - completed_count)

    for task in tasks:
        with st.container(border=True):
            left, right = st.columns([5, 1])
            with left:
                prefix = "✅" if task["completed"] else "🕒"
                st.markdown(f"**{prefix} {task['title']}**")
                if task["description"]:
                    st.write(task["description"])
                st.caption(f"Task ID: {task['id']} · Created: {task['created_at']}")
            with right:
                new_status = st.checkbox(
                    "Completed",
                    value=task["completed"],
                    key=f"completed_{task['id']}",
                )
                if new_status != task["completed"]:
                    _, update_error = api_request(
                        "PATCH",
                        f"{TASKS_URL}/{task['id']}/status",
                        json={"completed": new_status},
                    )
                    if update_error:
                        st.error(update_error)
                    else:
                        st.rerun()

            with st.expander("Edit or delete this task"):
                with st.form(f"edit_form_{task['id']}"):
                    edited_title = st.text_input(
                        "Title", value=task["title"], key=f"title_{task['id']}"
                    )
                    edited_description = st.text_area(
                        "Description",
                        value=task["description"],
                        key=f"description_{task['id']}",
                    )
                    edited_completed = st.checkbox(
                        "Mark as completed",
                        value=task["completed"],
                        key=f"edit_completed_{task['id']}",
                    )
                    save = st.form_submit_button("Save changes")
                    delete = st.form_submit_button("Delete task")

                if save:
                    _, update_error = api_request(
                        "PUT",
                        f"{TASKS_URL}/{task['id']}",
                        json={
                            "title": edited_title,
                            "description": edited_description,
                            "completed": edited_completed,
                        },
                    )
                    if update_error:
                        st.error(update_error)
                    else:
                        st.success("Task updated.")
                        st.rerun()

                if delete:
                    _, delete_error = api_request(
                        "DELETE", f"{TASKS_URL}/{task['id']}"
                    )
                    if delete_error:
                        st.error(delete_error)
                    else:
                        st.success("Task deleted.")
                        st.rerun()

st.divider()
st.caption("Learning project — use on a trusted local network only.")

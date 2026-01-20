import streamlit as st
from langgraph_tool_backend import chatbot
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
import uuid
from pydantic import BaseModel, Field
from langgraph_tool_backend import llm, generate_thread_title
from sqlite_utils.db_utils import (
    create_threads_table,
    get_thread_title,
    insert_thread_metadata,
    get_threads_by_userid,
    update_thread_title,
    touch_thread,
    get_thread_updated_at
)
from sqlite_utils.auth_db import init_db, register_user_db, is_valid_user_db
import pprint

init_db()
create_threads_table()

def is_valid_user(username, password):
    return is_valid_user_db(username, password)

def register_user(username, password):
    return register_user_db(username, password)

def login_signup_ui():
    st.title("🔐 Welcome to LangGraph Chatbot")

    tab1, tab2 = st.tabs(["Login", "Sign Up"])

    with tab1:
        st.subheader("Login")
        username = st.text_input("Username", key="login_username")
        password = st.text_input("Password", type="password", key="login_password")
        if st.button("Login"):
            if is_valid_user(username, password):
                st.session_state["user_id"] = username
                st.success(f"Welcome back, {username}!")
                st.rerun()
            else:
                st.error("Invalid username or password")

    with tab2:
        st.subheader("Sign Up")
        new_username = st.text_input("New Username", key="signup_username")
        new_password = st.text_input("New Password", type="password", key="signup_password")
        if st.button("Sign Up"):
            if not new_username or not new_password:
                st.warning("Please fill out both fields")
            elif register_user(new_username, new_password):
                st.success(f"Registration successful! Welcome, {new_username}.")
                st.session_state["user_id"] = new_username  # Auto-login after signup
                st.rerun()
            else:
                st.error("Username already exists")


# ========================= Authentication Gate =========================
if "user_id" not in st.session_state:
    login_signup_ui()
    st.stop()

user_id = st.session_state["user_id"]  # Logged in user ID

# ========================= Utilities =========================
def generate_thread_id():
    return str(uuid.uuid4())

def reset_chat():
    print("Clicked on reset chat")
    thread_id = generate_thread_id()
    st.session_state["thread_id"] = thread_id
    st.session_state["message_history"] = []
    st.session_state["chat_threads"] = get_threads_by_userid(user_id)
    st.session_state["is_first_query"] = True
    add_thread(thread_id)
    
    

def add_thread(thread_id):
    insert_thread_metadata(thread_id, st.session_state["user_id"])
    if thread_id not in st.session_state["chat_threads"]:
        st.session_state["chat_threads"].append(thread_id)
        print(f"Added {thread_id} to chat_threads")
        

def load_conversation(thread_id):
    print(f"load_conversation called for thread_id : {thread_id}")
    state = chatbot.get_state(config={"configurable": {"thread_id": thread_id}})
    pprint.pprint(state)
    print("Printed state.")
    return state.values.get("messages", [])

# ========================= Session Initialization =========================
if "message_history" not in st.session_state:
    st.session_state["message_history"] = []

if "thread_id" not in st.session_state:
    print("Initializing thread_id to empty string")
    st.session_state["thread_id"] = ""

if "chat_threads" not in st.session_state:
    st.session_state["chat_threads"] = get_threads_by_userid(user_id)

if "is_first_query" not in st.session_state:
    st.session_state["is_first_query"] = False

# add_thread(st.session_state["thread_id"])

# ========================= Sidebar =========================
st.sidebar.title("LangGraph Chatbot")

if st.sidebar.button("New Chat"):
    reset_chat()

if st.sidebar.button("Logout"):
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.rerun()

st.sidebar.header("My Conversations")

# Create a container in the sidebar for conversations
conversation_container = st.sidebar.container()

def display_conversations(container):
    print("🔄 Displaying Conversations...")
    print("🔍 Length of Chat Threads: ", len(st.session_state["chat_threads"]))
    current_thread_id = st.session_state.get("thread_id")

    # Sort thread_ids by updated_at descending
    sorted_threads = sorted(
        st.session_state["chat_threads"],
        key=lambda tid: get_thread_updated_at(tid),
        reverse=True,
    )

    with container:
        for idx, thread_id in enumerate(sorted_threads):

            # 🔍 Skip rendering current thread if it has no messages
            if thread_id == current_thread_id:
                messages = load_conversation(thread_id)
                if len(messages) == 0:
                    print("Skipping current thread as it has no messages yet.")
                    continue  # skip this one

            thread_title = get_thread_title(thread_id)

            if st.button(thread_title, key=f"chat_button_{idx}_{thread_id}"):
                messages = load_conversation(thread_id)
                temp_messages = []
                for msg in messages:
                    if isinstance(msg, HumanMessage):
                        temp_messages.append({"role": "user", "content": msg.content})
                    elif isinstance(msg, AIMessage) and not msg.tool_calls:
                        temp_messages.append({"role": "assistant", "content": msg.content})

                st.session_state["thread_id"] = thread_id
                st.session_state["message_history"] = temp_messages

# To display or update conversations, call:
display_conversations(conversation_container)



# ========================= Main Chat UI =========================
# Render chat history
for message in st.session_state["message_history"]:
    with st.chat_message(message["role"]):
        st.text(message["content"])

user_input = st.chat_input("Type here")

if user_input:

    st.session_state["message_history"].append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.text(user_input)

    print("Current thread_id:", repr(st.session_state["thread_id"]))
    if not st.session_state["thread_id"]:
        st.session_state["is_first_query"] = True
        print("🆕 Generating new Thread Id")
        new_id = generate_thread_id()
        print(f"New thread_id: {new_id}")
        st.session_state["thread_id"] = new_id
        add_thread(new_id)

    if st.session_state["is_first_query"] :
        thread_title = generate_thread_title(st.session_state["thread_id"], user_input)
        print("Thread Title: ", thread_title)
        update_thread_title(st.session_state["thread_id"], thread_title)
        st.session_state["is_first_query"] = False

    CONFIG = {
        "configurable": {"thread_id": st.session_state["thread_id"]},
        "metadata": {
            "thread_id": st.session_state["thread_id"],
            "user_id": st.session_state["user_id"]
        },
        "run_name": "chat_turn",
    }

    # Assistant streaming block
    with st.chat_message("assistant"):
        status_holder = {"box": None}

        def ai_only_stream():
            for message_chunk, metadata in chatbot.stream(
                {"messages": [HumanMessage(content=user_input)]},
                config=CONFIG,
                stream_mode="messages"
            ):
                if isinstance(message_chunk, ToolMessage):
                    tool_name = getattr(message_chunk, "name", "tool")
                    if status_holder["box"] is None:
                        status_holder["box"] = st.status(
                            f"🔧 Using `{tool_name}` …", expanded=True
                        )
                    else:
                        status_holder["box"].update(
                            label=f"🔧 Using `{tool_name}` …",
                            state="running",
                            expanded=True,
                        )

                if isinstance(message_chunk, AIMessage):
                    yield message_chunk.content

        ai_message = st.write_stream(ai_only_stream())

        if status_holder["box"] is not None:
            status_holder["box"].update(
                label="✅ Tool finished", state="complete", expanded=False
            )

    # Save assistant message
    st.session_state["message_history"].append(
        {"role": "assistant", "content": ai_message}
    )

    touch_thread(thread_id=st.session_state["thread_id"])




    
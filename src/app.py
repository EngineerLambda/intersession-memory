import streamlit as st
import requests
from src.utils.agent import generate_title_llm
from dotenv import load_dotenv; load_dotenv()
import os

st.title("Intersession memory with semantic search")

BASE_URL = os.getenv("BASE_URL")

def get_all_sessions():
    response = requests.get(f"{BASE_URL}/sessions")
    if response.status_code == 200:
        return response.json()
    else:
        return []

def create_session():
    response = requests.post(f"{BASE_URL}/create_chat")
    if response.status_code == 201:
        return response.json()
    else:
        return None

def switch_session(session_name, sessions_id):
    st.session_state["session_id"] = sessions_id
    st.session_state["session_name"] = session_name
    st.rerun()

def load_session(session_id):
    response = requests.get(f"{BASE_URL}/sessions/{session_id}")
    if response.status_code == 200:
        return response.json()
    else:
        return None

def delete_session(session_id):
    response = requests.delete(f"{BASE_URL}/sessions/{session_id}")
    if response.status_code == 204:
        st.error("Session deleted successfully")
    else:
        st.error("Failed to delete session")

def generate_response(prompt, session_id):
    response = requests.post(
        f"{BASE_URL}/agent",
        params={"session_id": session_id},
        json={"content": prompt, "kind": "user"}
    )
    if response.status_code in [200, 201]:
        return response.json()["content"]
    else:
        st.error(f"Failed: {response.status_code}, {response.text}")

def update_session_name(session_id, new_name):
    params = {"session_id": session_id, "new_name": new_name}
    response = requests.put(f"{BASE_URL}/update_session", params=params)
    if response.status_code == 200:
        return response.json()
    else:
        st.error("Error changing session name")

sessions = get_all_sessions() # Ensure 'sessions' is always defined
if not "session_id" in st.session_state:
    if sessions:
        st.session_state["session_id"], st.session_state["session_name"] = sessions[0]
    else:
        session_json = create_session()
        if session_json:
            st.session_state["session_id"] = session_json.get("session_id")
            st.session_state["session_name"] = session_json.get("session_name")
            st.rerun()
        else:
            st.session_state["session_id"] = None
            st.session_state["session_name"] = "No Active Chat"

with st.sidebar:
    new_session_button = st.button("Create New Chat", type="primary", use_container_width=True)
    if new_session_button:
        session_json = create_session()
        if session_json:
            switch_session(session_json.get("session_name"), session_json.get("session_id"))
            st.rerun()

    # all chats
    st.subheader("All Chat")
    if sessions:
        for session in sessions:
            with st.container(horizontal=True, gap="small"):
                session_id = session[0]
                session_name = session[1]
                if st.button(session_name, key=f"switch_{session_id}", type="secondary", use_container_width=True):
                    switch_session(session_name, session_id)
                st.button("🗑️", key=f"delete_{session_id}", on_click=delete_session, args=(session_id,), type="primary", help="Delete session")

# chat interface
st.subheader(f"Chat: {st.session_state['session_name']}")
if "session_id" in st.session_state:
    session_id = st.session_state["session_id"]
    session_name = st.session_state["session_name"]
    messages = load_session(session_id)
    if messages:
        for message in messages:
            with st.chat_message(message.get("type")):
                st.markdown(message.get("content"))

    prompt = st.chat_input("Type your message here...")
    if prompt:
        st.chat_message("user").markdown(prompt)
        with st.status("Generating response..."):
            # new name
            if st.session_state["session_name"] in ["New Chat", "Chat Session"]:
                title =  generate_title_llm(prompt)
                update_session_name(session_id=st.session_state["session_id"], new_name=title)
                st.session_state["session_name"] = title
            ai_message = generate_response(prompt, st.session_state["session_id"])
            if ai_message:
                with st.chat_message("assistant"):
                    st.markdown(ai_message)
                    st.rerun()
else:
    st.write("No messages yet")

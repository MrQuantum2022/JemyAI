import streamlit as st
from langchain.memory import ConversationBufferMemory
# --- THIS IS A NEW IMPORT ---
from langchain_core.messages import HumanMessage, AIMessage, messages_from_dict
from database import append_message_to_history, load_messages_from_file, get_today_chat_file

def get_memory():
    """
    Gets the ConversationBufferMemory object, loading from file on first run.
    """
    if "memory" not in st.session_state:
        # On first run, create memory and load today's history if it exists
        st.session_state.memory = ConversationBufferMemory(
            memory_key="chat_history", 
            return_messages=True
        )
        # Load existing messages
        chat_file = get_today_chat_file()
        loaded_messages_dict = load_messages_from_file(chat_file)
        if loaded_messages_dict:
            # Convert dictionaries back to LangChain message objects
            loaded_messages = messages_from_dict(loaded_messages_dict)
            st.session_state.memory.chat_memory.messages = loaded_messages
            print(f"Loaded {len(loaded_messages)} messages from history.")
    return st.session_state.memory

# The redundant save_message function has been removed.

def load_messages_from_history():
    """Loads and displays messages from the conversation memory."""
    for message in get_memory().chat_memory.messages:
        with st.chat_message(message.type):
            st.markdown(message.content)

# In memory.py

def get_chat_history_as_string():
    """
    Retrieves the chat history and formats it into a single, readable string.
    """
    # Get the list of message objects from the memory
    messages = get_memory().chat_memory.messages
    
    # Create an empty string to hold the formatted chat
    formatted_chat = ""
    
    # Loop through each message and format it
    for message in messages:
        # Check the type of the message and label it accordingly
        if message.type == "human":
            formatted_chat += f"Human: {message.content}\n\n"
        elif message.type == "ai":
            formatted_chat += f"Assistant: {message.content}\n\n"
            
    return formatted_chat
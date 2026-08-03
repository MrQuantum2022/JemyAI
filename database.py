import os
import json
from datetime import datetime
# --- THIS IS THE NEW, CRITICAL IMPORT ---
from langchain_core.messages import message_to_dict

# --- CONFIGURATION ---
HISTORY_DIR = "chat_history"
SUMMARIES_DIR = "summaries"
os.makedirs(HISTORY_DIR, exist_ok=True)
os.makedirs(SUMMARIES_DIR, exist_ok=True)

def get_today_chat_file():
    """Returns the path to today's chat history file."""
    today_str = datetime.now().strftime("%Y-%m-%d")
    return os.path.join(HISTORY_DIR, f"{today_str}.jsonl")

def append_message_to_history(message):
    """Appends a single message object to today's chat history file in the correct format."""
    file_path = get_today_chat_file()
    with open(file_path, "a") as f:
        # --- THIS IS THE KEY CHANGE ---
        # We now use LangChain's `message_to_dict` utility.
        # This correctly creates the {'type': 'human', 'data': {'content': '...'}} structure
        # that the `messages_from_dict` function expects upon loading.
        message_dict = message_to_dict(message)
        f.write(json.dumps(message_dict) + "\n")
        # --- END OF CHANGE ---

def load_messages_from_file(file_path):
    """Loads all messages from a given .jsonl file."""
    messages = []
    if os.path.exists(file_path):
        with open(file_path, "r") as f:
            for line in f:
                try: # Added a try-except block for robustness against malformed lines
                    messages.append(json.loads(line))
                except json.JSONDecodeError:
                    print(f"Warning: Could not decode a line in {file_path}. Skipping.")
    return messages

def get_all_summaries():
    """Loads the content of all summary files."""
    summaries = []
    if os.path.exists(SUMMARIES_DIR):
        for filename in os.listdir(SUMMARIES_DIR):
            if filename.endswith(".txt"):
                with open(os.path.join(SUMMARIES_DIR, filename), "r") as f:
                    summaries.append(f.read())
    return summaries

def save_summary(summary_content, episode_date_str):
    """Saves a summary to a text file."""
    file_path = os.path.join(SUMMARIES_DIR, f"summary_{episode_date_str}.txt")
    with open(file_path, "w") as f:
        f.write(summary_content)
    print(f"Saved summary to {file_path}")


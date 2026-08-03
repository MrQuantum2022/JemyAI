import streamlit as st
import subprocess
import os
import tempfile
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.memory import ConversationBufferMemory
from langchain_core.prompts import ChatPromptTemplate

# --- CONFIGURATION & SESSION STATE ---
st.set_page_config(page_title="AI Blender Co-Pilot", layout="wide")

# IMPORTANT: The user must configure this path correctly.
BLENDER_EXECUTABLE_PATH = "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe"
CWD = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(CWD, "output")
SESSION_BLEND_PATH = os.path.join(OUTPUT_DIR, "playground.blend").replace("\\", "/")

# Initialize session state
if "memory" not in st.session_state:
    st.session_state.memory = ConversationBufferMemory(memory_key="chat_history", return_messages=True)
if "session_active" not in st.session_state:
    st.session_state.session_active = os.path.exists(SESSION_BLEND_PATH)

# --- AI SCRIPT GENERATION ---

def generate_blender_script(user_request, chat_history):
    """
    Generates a bpy script based on the user's request, chat history,
    and whether a session file already exists.
    """
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", google_api_key=st.secrets["GEMINI_API_KEY"])

    # --- THIS IS THE KEY CHANGE: PROMPTS ARE SIMPLIFIED ---
    if not st.session_state.session_active:
        # The AI is no longer responsible for the save command.
        template = """
        You are an expert in Blender's Python API (bpy). Your task is to generate a self-contained Python script to CREATE a 3D scene from scratch.
        USER'S REQUEST: {input}
        CRITICAL INSTRUCTIONS:
        1. Your output MUST be ONLY valid Python code for generating the scene. Do not include explanations or markdown.
        2. Start with `import bpy` and clear the default scene.
        3. Create the geometry, materials, and lighting as described.
        4. DO NOT add any file saving commands.
        """
        prompt = ChatPromptTemplate.from_template(template)
        chain = prompt | llm
        response = chain.invoke({"input": user_request})
        
        # We manually add the correct save command after generation.
        script_body = response.content.strip().replace("```python", "").replace("```", "")
        final_script = (
            script_body
            + f"\nbpy.ops.wm.save_as_mainfile(filepath='{SESSION_BLEND_PATH}')"
            + "\nprint('Script finished successfully.')"
        )

    else:
        # The AI is no longer responsible for opening or saving the file.
        template = """
        You are an expert in Blender's Python API (bpy). Your task is to generate a script to MODIFY an existing 3D scene.
        CONVERSATION HISTORY: {chat_history}
        USER'S REQUEST: {input}
        CRITICAL INSTRUCTIONS:
        1. Your output MUST be ONLY valid Python code for modifying the scene. Do not include explanations or markdown.
        2. **DO NOT** add any commands to open or save files. Your script will be run in the context of the already-opened scene.
        3. Use the conversation history to understand context (e.g., what "it" or "the sphere" refers to).
        """
        prompt = ChatPromptTemplate.from_template(template)
        chain = prompt | llm
        response = chain.invoke({"chat_history": chat_history, "input": user_request})
        
        # We manually add the correct open and save commands around the AI's creative code.
        script_body = response.content.strip().replace("```python", "").replace("```", "")
        final_script = (
            "import bpy\n"
            + f"bpy.ops.wm.open_mainfile(filepath='{SESSION_BLEND_PATH}')\n"
            + script_body
            + "\nbpy.ops.wm.save_mainfile()"
            + "\nprint('Script finished successfully.')"
        )
        
    return final_script
    # --- END OF CHANGE ---

def run_blender_script(script_code):
    """Saves the script to a temporary file and executes it in Blender."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as temp_script:
        temp_script.write(script_code)
        temp_script_path = temp_script.name
    
    try:
        command = [BLENDER_EXECUTABLE_PATH, "--background", "--python", temp_script_path]
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        os.unlink(temp_script_path)
        st.session_state.session_active = True
        return f"Success! Blender scene updated.\n\nBlender Output:\n{result.stdout}"
    except subprocess.CalledProcessError as e:
        os.unlink(temp_script_path)
        return f"Error executing script in Blender.\n\nError:\n{e.stderr}"
    except Exception as e:
        if os.path.exists(temp_script_path):
            os.unlink(temp_script_path)
        return f"An unexpected error occurred: {e}"

# --- UI ---
st.set_page_config(page_title="AI Blender Co-Pilot (Live)", layout="wide")
st.title("🤖 AI Blender Co-Pilot (Live)")
st.header("Project Chimera: The Live Hybrid Model")

try:
    GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]
except (FileNotFoundError, KeyError):
    st.error("GEMINI_API_KEY not found in .streamlit/secrets.toml", icon="🚨")
    st.stop()

# --- SIDEBAR ---
with st.sidebar:
    st.header("Session Control")
    st.info(
        "**To see live updates:** Install and enable the `file_watcher_addon.py` in Blender. "
        "It will automatically refresh your scene when this app updates the `session.blend` file."
    )
    if st.session_state.session_active:
        st.success("Active session found (`session.blend`)")
    else:
        st.info("No active session. Your first command will create a new scene.")
    
    if st.button("🗑️ Delete Session"):
        if os.path.exists(SESSION_BLEND_PATH):
            os.remove(SESSION_BLEND_PATH)
            st.session_state.session_active = False
            st.session_state.memory.clear()
            st.success("Session deleted. The next command will start a new scene.")
            st.rerun()
        else:
            st.warning("No session file to delete.")

# --- MAIN CHAT INTERFACE ---
for message in st.session_state.memory.chat_memory.messages:
    with st.chat_message(message.type):
        st.markdown(message.content)

if user_question := st.chat_input("Describe your scene or the changes you want..."):
    with st.chat_message("human"):
        st.markdown(user_question)
    
    with st.spinner("AI is generating script and running Blender..."):
        script = generate_blender_script(user_question, st.session_state.memory.chat_memory.messages)
        st.info("Generated Script:")
        st.code(script, language='python')
        
        result = run_blender_script(script)
        
        with st.chat_message("ai"):
            st.markdown(result)
        
        st.session_state.memory.save_context({"input": user_question}, {"output": result})


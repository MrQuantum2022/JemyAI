import streamlit as st
import webbrowser
import os
import json
from agent import create_agent_executor
from memory import get_memory, load_messages_from_history
from tools import (
    get_document_qa_tool, get_web_search_tool, get_memory_search_tool, 
    create_vector_store, get_text_from_file, get_description_from_image, 
    get_text_chunks, get_docs_from_csv, update_mermaid_file,get_prompt_manager_chain,
    get_diagrammer_chain ,get_list_files_tool,
    get_read_file_tool,get_create_folder_tool ,get_create_file_tool,
    get_list_sandbox_files_tool, get_read_sandbox_file_tool,
    get_write_sandbox_file_tool, get_run_sandbox_python_tool,
    get_install_sandbox_python_packages_tool,
)
from database import append_message_to_history, save_summary
from summarizer import summarize_conversation
from voice import get_spoken_summary, text_to_audio
from datetime import datetime
from file_manager import setup_library, save_file_to_library

setup_library()

# --- CONFIGURATION & SESSION STATE ---
st.set_page_config(page_title="Jemy", layout="wide")
VISUALIZER_URL = "http://127.0.0.1:5500/landingPage/mermaid.html"
SUMMARIZATION_THRESHOLD = 50
MODEL_OPTIONS = {
    "Gemini 3.5 Flash": "gemini",
    "Groq · GPT-OSS 120B": "groq",
}

# Initialize session state
if "view" not in st.session_state: st.session_state.view = "chat"
if "mermaid_code" not in st.session_state: st.session_state.mermaid_code = "" 
if "memory" not in st.session_state: st.session_state.memory = get_memory()
if "agent_executor" not in st.session_state: st.session_state.agent_executor = None
if "vector_store" not in st.session_state: st.session_state.vector_store = None
if "is_diagram_ready" not in st.session_state: st.session_state.is_diagram_ready = False
if "selected_model" not in st.session_state: st.session_state.selected_model = "Gemini 3.5 Flash"
if "active_model" not in st.session_state: st.session_state.active_model = None
# --- API KEY HANDLING ---
try:
    GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]
    TAVILY_API_KEY = st.secrets["TAVILY_API_KEY"]
except (FileNotFoundError, KeyError):
    st.error("API Keys not found in .streamlit/secrets.toml", icon="🚨")
    st.stop()
GROQ_API_KEY = st.secrets.get("GROQ_API_KEY", "")

# --- AGENT AND SPECIALIST CHAIN CREATION ---
def initialize_or_upgrade_agent():
    """Initializes/upgrades the main conversational agent."""
    tools = [
        get_web_search_tool(TAVILY_API_KEY),
        get_memory_search_tool(),
        get_list_files_tool(),
        get_read_file_tool(),
        get_create_folder_tool(),
        get_create_file_tool(),
        get_list_sandbox_files_tool(),
        get_read_sandbox_file_tool(),
        get_write_sandbox_file_tool(),
        get_run_sandbox_python_tool(),
        get_install_sandbox_python_packages_tool(),
    ]
    if st.session_state.vector_store:
        tools.append(get_document_qa_tool(GEMINI_API_KEY, st.session_state.vector_store))
    selected_label = st.session_state.selected_model
    selected_provider = MODEL_OPTIONS[selected_label]
    if selected_provider == "groq" and not GROQ_API_KEY:
        st.error("GROQ_API_KEY is missing from .streamlit/secrets.toml.", icon="🚨")
        st.stop()
    st.session_state.agent_executor = create_agent_executor(
        GEMINI_API_KEY,
        tools,
        provider=selected_provider,
        groq_api_key=GROQ_API_KEY,
    )
    st.session_state.active_model = selected_label

if st.session_state.agent_executor is None:
    initialize_or_upgrade_agent()

# Create the dedicated diagrammer chain
prompt_manager_chain = get_prompt_manager_chain(GEMINI_API_KEY)
diagrammer_chain = get_diagrammer_chain(GEMINI_API_KEY)
# --- UI ---
st.title("🧠 Jemy: Your AI Ideation Partner")

# --- SIDEBAR ---
with st.sidebar:
    st.header("Document Processing")
    uploaded_files = st.file_uploader(
        "Upload your PDFs, DOCX, TXT, CSV, or Images",
        accept_multiple_files=True,
        type=["pdf", "docx", "txt", "csv", "jpg", "jpeg", "png", "py", "html", "blend", "apk"]
    )
    if st.button("Save Files to Library"):
        if uploaded_files:
            success_count = 0
            error_count = 0
            with st.spinner("Processing documents..."):
                all_docs = []
                text_files = [f for f in uploaded_files if f.type in ["application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "text/plain"]]
                image_files = [f for f in uploaded_files if f.type in ["image/jpeg", "image/png", "image/jpg"]]
                csv_files = [f for f in uploaded_files if f.type == "text/csv"]
                
                unstructured_text = ""
                if text_files: unstructured_text += get_text_from_file(text_files) + "\n\n"
                for img in image_files: 
                    desc = get_description_from_image(img, GEMINI_API_KEY)
                    if desc: unstructured_text += f"--- Image Description: {img.name} ---\n{desc}\n\n"
                
                if unstructured_text: all_docs.extend(get_text_chunks(unstructured_text))
                if csv_files: all_docs.extend(get_docs_from_csv(csv_files))
                
                if all_docs:
                    st.session_state.vector_store = create_vector_store(all_docs)
                    if st.session_state.vector_store:
                        st.success(f"Knowledge base created with {len(all_docs)} entries.")
                        initialize_or_upgrade_agent()
                else: 
                    st.warning("Could not extract content.")

            with st.spinner("Saving files to the JemyOS Vault..."):
                for uploaded_file in uploaded_files:
                    saved_path, message = save_file_to_library(uploaded_file)
                    if saved_path:
                        success_count += 1
                    else:
                        error_count += 1
                        st.error(message)
            
            if success_count > 0:
                st.success(f"{success_count} file(s) successfully saved to the library to {saved_path}")
            if error_count > 0:
                st.warning(f"Failed to save {error_count} file(s).")
                
        else:
            st.warning("Please select at least one file to save.")
            
    
    st.divider()
    st.header("Visualizer")
    if st.button("🚀 Open Visualizer Window"):
        webbrowser.open_new_tab(VISUALIZER_URL)


# --- MAIN CHAT INTERFACE ---
load_messages_from_history()

with st.form("chat_composer", clear_on_submit=True, border=False):
    model_column, prompt_column, send_column = st.columns([1.8, 5, 0.9])
    with model_column:
        st.selectbox("Model", options=list(MODEL_OPTIONS), key="selected_model", label_visibility="collapsed")
    with prompt_column:
        user_question = st.text_input("Ask Jemy", placeholder="Ask a question...", label_visibility="collapsed")
    with send_column:
        send_prompt = st.form_submit_button("Send", use_container_width=True)

if send_prompt and user_question.strip():
    if st.session_state.active_model != st.session_state.selected_model:
        initialize_or_upgrade_agent()
    with st.chat_message("human"):
        st.markdown(user_question)
        
    
    agent_output = ""
     # --- THIS IS THE NEW DISPATCHER LOGIC ---
    visualization_keywords = ["visualize", "diagram", "flowchart", "show me a chart", "draw", "workflow","chart","graph","Flowchart","sequence diagram","class diagram","state diagram","entity relationship diagram","user journey","gantt","pie chart","quadrant chart","requirement diagram","gitgraph","c4 diagram","mind map","timeline","zenuml","sankey","xy chart","block diagram","packet","kanban","architecture","radar","treemap"]
    if any(keyword in user_question.lower() for keyword in visualization_keywords):
        st.info("Visualization request detected. Engaging specialist pipeline...")
        
        with st.spinner("Creative Thinker is analyzing context..."):
            # Step 1: Call the main agent (Model S) to get the creative brief
            response = st.session_state.agent_executor.invoke({"input": user_question})
            creative_brief = response["output"]
            
            # Display the agent's conversational response
            with st.chat_message("ai"):
                st.markdown(creative_brief)
                
            agent_output = creative_brief # For voice and memory

        with st.spinner("Prompt Manager is translating..."):
            # Step 2: Call the Prompt Manager (Model PM)
            instructional_prompt = prompt_manager_chain.invoke({"creative_brief": creative_brief})

        with st.spinner("Diagrammer is coding..."):
            # Step 3: Call the Diagrammer (Model D)
            mermaid_code = diagrammer_chain.invoke({"instructional_prompt": instructional_prompt})

        with st.spinner("Updating visualizer file..."):
            # Step 4: Update the file
            cleaned_mermaid_code = mermaid_code.replace("(", "").replace(")", "")
            update_mermaid_file(cleaned_mermaid_code)
            st.success("Visualization complete! Please refresh your visualizer tab.")

    else:
        # If not a diagram request, use the main conversational agent as usual
        with st.spinner("Agent is thinking..."):
            response = st.session_state.agent_executor.invoke({"input": user_question})
            print("response received:", response)
            agent_output = response["output"]  # Adjusted key based on agent's response structure
            
            with st.chat_message("ai"):
                 # Voice and Memory logic
                with st.spinner("..."):
                    spoken_summary = get_spoken_summary(agent_output, GEMINI_API_KEY)
                    audio_data = text_to_audio(spoken_summary, GEMINI_API_KEY)
                    if audio_data: 
                        st.audio(audio_data, format='audio/wav', autoplay=True)
                st.markdown(agent_output)
    
    st.session_state.memory.save_context({"input": user_question}, {"output": agent_output})
    latest_messages = get_memory().chat_memory.messages[-2:] 
    for msg in latest_messages:
        append_message_to_history(msg)
    

    # Memory Crawler Logic
    current_memory_length = len(get_memory().chat_memory.messages)
    if current_memory_length > SUMMARIZATION_THRESHOLD:
        st.info("Memory threshold reached. Generating a summary...")
        with st.spinner("Crawling memory..."):
            messages_to_summarize = get_memory().chat_memory.messages
            messages_dict = [msg.model_dump() for msg in messages_to_summarize]
            summary = summarize_conversation(messages_dict, GEMINI_API_KEY)
            today_str = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            save_summary(summary, today_str)
            st.session_state.memory.chat_memory.messages = messages_to_summarize[-4:]
            st.success("Memory crawled and summary saved!")
            st.cache_resource.clear()


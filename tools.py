import streamlit as st
from langchain.tools import Tool
from langchain_core.prompts import PromptTemplate
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from langchain_community.tools.tavily_search import TavilySearchResults
from database import get_summary_records
import PyPDF2 as pdf
import docx
import io
import json
import os
from PIL import Image
from langchain_core.messages import HumanMessage
import base64
from pathlib import Path
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
import pandas as pd
from datetime import datetime
from pydantic.v1 import BaseModel, Field, validator
from langchain.tools import StructuredTool, Tool
from langchain_core.output_parsers import JsonOutputParser
from memory import get_memory
from file_manager import (
    list_library_contents,
    read_file_content,
    create_folder_in_library,
    create_file_in_library,
    LIBRARY_ROOT
)
from sandbox import (
    install_python_packages,
    list_sandbox_files,
    read_sandbox_file,
    run_python_file,
    setup_sandbox,
    write_sandbox_file,
)


HISTORY_DIR = "chat_history"
SUMMARIES_DIR = "summaries"
EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
SUMMARY_INDEX_DIR = Path(SUMMARIES_DIR) / "summary_vector_index"
SUMMARY_INDEX_MANIFEST = SUMMARY_INDEX_DIR / "manifest.json"
setup_sandbox()
@st.cache_resource
def get_summary_vector_store():
    """
    Loads a persisted summary index, incrementally adding new summaries when
    possible. A full rebuild is only needed when an existing summary changes.
    """
    records = get_summary_records()
    if not records:
        return None

    try:
        embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL_NAME)
        current_digests = {record["filename"]: record["digest"] for record in records}
        vector_store = None

        if SUMMARY_INDEX_MANIFEST.is_file():
            manifest = json.loads(SUMMARY_INDEX_MANIFEST.read_text(encoding="utf-8"))
            saved_digests = manifest.get("summary_digests", {})
            if manifest.get("embedding_model") == EMBEDDING_MODEL_NAME and set(saved_digests).issubset(current_digests):
                unchanged = all(current_digests[name] == digest for name, digest in saved_digests.items())
                if unchanged:
                    vector_store = FAISS.load_local(
                        str(SUMMARY_INDEX_DIR),
                        embeddings,
                        allow_dangerous_deserialization=True,
                    )
                    new_records = [record for record in records if record["filename"] not in saved_digests]
                    if new_records:
                        vector_store.add_texts([record["content"] for record in new_records])
                        vector_store.save_local(str(SUMMARY_INDEX_DIR))
                        saved_digests.update({record["filename"]: record["digest"] for record in new_records})
                        SUMMARY_INDEX_MANIFEST.write_text(
                            json.dumps({
                                "embedding_model": EMBEDDING_MODEL_NAME,
                                "summary_digests": saved_digests,
                            }, indent=2),
                            encoding="utf-8",
                        )
                        print(f"Added {len(new_records)} new summary record(s) to the persistent index.")

        if vector_store is None:
            vector_store = FAISS.from_texts([record["content"] for record in records], embedding=embeddings)
            SUMMARY_INDEX_DIR.mkdir(parents=True, exist_ok=True)
            vector_store.save_local(str(SUMMARY_INDEX_DIR))
            SUMMARY_INDEX_MANIFEST.write_text(
                json.dumps({
                    "embedding_model": EMBEDDING_MODEL_NAME,
                    "summary_digests": current_digests,
                }, indent=2),
                encoding="utf-8",
            )
            print("Built persistent summary vector store.")
        return vector_store
    except Exception as e:
        st.error(f"Error loading summary vector store: {e}")
        return None

def get_memory_search_tool():
    """
    Creates the tool that allows the agent to search its own long-term memory.
    """
    summary_vector_store = None

    def search_memory(query: str):
        """The actual function the tool will run."""
        nonlocal summary_vector_store
        if summary_vector_store is None:
            summary_vector_store = get_summary_vector_store()
        if summary_vector_store is None:
            return "No past conversation summaries are available to search."
        # Search for the most relevant summary
        relevant_summaries = summary_vector_store.similarity_search(query, k=2) # Get top 2
        return "\n\n".join([doc.page_content for doc in relevant_summaries])

    return Tool(
        name="Search_Past_Conversations",
        func=search_memory,
        description="Use this tool if the user asks a question about a past conversation, project, or topic that is not in the immediate chat history. Use it to recall past information."
    )

def get_text_from_file(uploaded_files):
    """
    Extracts text from a list of unstructured files (PDF, DOCX, or TXT).
    CSV logic has been removed from this function.
    """
    text = ""
    for uploaded_file in uploaded_files:
        try:
            file_type = uploaded_file.type
            if file_type == "application/pdf":
                pdf_reader = pdf.PdfReader(uploaded_file)
                for page in pdf_reader.pages:
                    text += page.extract_text() or ""
            elif file_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
                document = docx.Document(uploaded_file)
                for para in document.paragraphs:
                    text += para.text + "\n"
            elif file_type == "text/plain":
                stringio = io.StringIO(uploaded_file.getvalue().decode("utf-8"))
                text += stringio.read()
        except Exception as e:
            st.error(f"Error reading file {uploaded_file.name}: {e}", icon="🚨")
    return text

# --- THIS IS THE NEW, EFFICIENT CSV PROCESSING FUNCTION ---
def get_docs_from_csv(uploaded_files):
    """
    Reads CSV files and converts each row into a descriptive string document.
    This is the "Row-as-Document" approach.
    """
    documents = []
    for uploaded_file in uploaded_files:
        try:
            df = pd.read_csv(uploaded_file)
            # Iterate through each row of the DataFrame
            for index, row in df.iterrows():
                # Convert the row to a string format, e.g., "Column1: Value1, Column2: Value2, ..."
                row_string = ", ".join([f"{col}: {val}" for col, val in row.items()])
                # Create a document for each row
                documents.append(f"Row {index}: {row_string}")
        except Exception as e:
            st.error(f"Error reading CSV file {uploaded_file.name}: {e}", icon="🚨")
    return documents
# --- END OF NEW FUNCTION ---

def get_description_from_image(uploaded_file, api_key):

    try:
        llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash", google_api_key=api_key)
        image = Image.open(uploaded_file)
        if image.mode != "RGB":
            image = image.convert("RGB")
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG")
        image_b64 = base64.b64encode(buffer.getvalue()).decode("utf-8")

        prompt = "Describe this image in detail. What are the key elements, objects, and concepts shown? If there is any text visible, transcribe it. Provide a comprehensive summary that can be used to answer questions about its content."
        message = HumanMessage(content=[
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": f"data:image/jpeg;base64,{image_b64}"},
        ])
        response = llm.invoke([message])
        return response.content
    except Exception as e:
        st.error(f"Error processing image {uploaded_file.name}: {e}", icon="🚨")
        return ""

def get_text_chunks(text):
   
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=10000, chunk_overlap=1000)
    chunks = text_splitter.split_text(text)
    return chunks

def create_vector_store(text_chunks):
   
    try:
        embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL_NAME)
        vector_store = FAISS.from_texts(text_chunks, embedding=embeddings)
        return vector_store
    except Exception as e:
        st.error(f"Error creating vector store: {e}", icon="🚨")
        return None

class WorkflowVisualizerInput(BaseModel):
    user_request: str = Field(description="The user's direct query or request for a workflow visualization. This must be a simple, clear string.")


# --- FILE WRITING UTILITY ---
def update_mermaid_file(mermaid_code):
    """Reads the template, injects new code, and overwrites the mermaid.html file."""
    try:
        template_path = 'mermaid_template.html'
        output_path = 'landingPage/mermaid.html'
        with open(template_path, 'r') as f:
            template_content = f.read()
        
        # We need to escape backticks, backslashes, and newlines for JavaScript
        escaped_code = mermaid_code.replace('\\', '\\\\').replace('`', '\\`')
        
        new_content = template_content.replace('<!-- MERMAID_CODE_PLACEHOLDER -->', escaped_code)
        with open(output_path, 'w') as f:
            f.write(new_content)
        st.success("Success! The visualizer file has been updated. Please refresh the visualizer browser tab to see the changes.")
        return "Success! The visualizer file has been updated. Please refresh the visualizer browser tab to see the changes."
    except Exception as e:
        return f"Error writing to visualizer file: {e}"


def get_prompt_manager_chain(gemini_api_key):
    """
    This chain acts as a translator. It takes a high-level creative brief
    and converts it into a set of hyper-specific, step-by-step instructions
    for a code-generating AI.
    """
    llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash", temperature=0.0, google_api_key=gemini_api_key)
    
    prompt_template = """
    You are a Prompt Manager. Your input is a high-level creative brief from another AI. 
    Your job is to convert this brief into a hyper-specific, instructional, step-by-step prompt that a code-generating AI (the Diagrammer) can follow without any ambiguity. 
    Extract all key nodes, relationships, and structural information. The final output should be a clear set of instructions for the Diagrammer.

    CREATIVE BRIEF:
    {creative_brief}

    INSTRUCTIONAL PROMPT FOR DIAGRAMMER:
    """
    prompt = ChatPromptTemplate.from_template(prompt_template)
    return prompt | llm | StrOutputParser()

# --- SPECIALIST CHAIN 2: The "Diagrammer" (Model D) ---
def get_diagrammer_chain(gemini_api_key):
    """
    This is a strict, memoryless code generator. It takes a specific set of
    instructions and its ONLY output is raw Mermaid.js code.
    """
    llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash", temperature=0.0, google_api_key=gemini_api_key)
    prompt_template = """
    You are a Mermaid.js code generator. Your input is a detailed, instructional prompt. 
    Your output MUST be ONLY the raw, valid Mermaid.js code based on those instructions.
    CRITICAL: Mermaid code must not contain any () brackets or "" or notes or title or any styling, anywhere in the code, as they break the visualizer.
    Do not add any explanations, markdown formatting, or any other text.

    INSTRUCTIONS:
    {instructional_prompt}
    """
    prompt = ChatPromptTemplate.from_template(prompt_template)
    return prompt | llm | StrOutputParser()


# --- TOOL DEFINITIONS ---
# (The get_document_qa_tool and get_web_search_tool functions remain unchanged)
def get_document_qa_tool(gemini_api_key, vector_store):
    """
    Creates and returns the Document Question Answering tool.
    This tool now REQUIRES the vector_store to be passed to it.
    """
    llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash", temperature=0, google_api_key=gemini_api_key)
    retriever = vector_store.as_retriever()
    
    prompt_template = """
    Answer the question as detailed as possible from the provided context. Make sure to provide all the details.
    If the answer is not in the provided context, just say, "The answer is not available in your documents."
    Do not provide a wrong answer.

    Context:
    {context}

    Question:
    {question}

    Answer:
    """
    prompt = PromptTemplate(template=prompt_template, input_variables=["context", "question"])

    rag_chain = (
        {"context": retriever, "question": RunnablePassthrough()}
        | prompt
        | llm
        | StrOutputParser()
    )

    return Tool(
        name="Document_Question_Answering",
        func=rag_chain.invoke,
        description="CRITICAL: Use this tool for ANY question that refers to 'the document', 'the file', or 'the context'. This includes requests to 'describe an image', as you will be working from a text description of the image that has already been processed. DO NOT use your general knowledge for these questions."
    )

def get_web_search_tool(tavily_api_key):
    """Creates and returns the Tavily Web Search tool."""
    search = TavilySearchResults(k=3, tavily_api_key=tavily_api_key)
    return Tool(
        name="Web_Search",
        func=search.invoke,
        description="Use this tool when the user asks for real-time information, current events, prices, or information about topics not covered in their documents."
    )

# Schema for the list_files tool
class ListFilesInput(BaseModel):
    subdirectory: str = Field(default=".", description="The relative path of the folder within the library to list. Defaults to the library root.")

def get_list_files_tool():
    """Creates a tool for the agent to list files in the library."""
    
    def list_files_wrapper(subdirectory: str = "."):
        """Safely lists contents of a library subdirectory."""
        items,message = list_library_contents(subdirectory)
        if items is not None:
            if not items:
                return "The specified folder is empty."
            # Format the output nicely for the agent
            # folders = [f"[Folder] {item}" for item in items if os.path.isdir(os.path.join(LIBRARY_ROOT, subdirectory, item))]
            # files = [f"[File] {item}" for item in items if os.path.isfile(os.path.join(LIBRARY_ROOT, subdirectory, item))]
            return "Contents:\n" + "\n".join(items)
        else:
            return f"Error occurred in finding the directory :- {message}" # Return the error message from file_manager

    return StructuredTool.from_function(
        func=list_files_wrapper,
        name="List_Library_Files",
        description="Lists all files and folders within a specified subdirectory of the user's persistent file library. Use this to explore the library's contents.",
        args_schema=ListFilesInput
    )

# Schema for the read_file tool
class ReadFileInput(BaseModel):
    filepath: str = Field(..., description="The relative path to the file within the library (e.g., 'notes.txt' or 'project_alpha/report.pdf').")

def get_read_file_tool():
    """Creates a tool for the agent to read text-based files from the library."""
    
    def read_file_wrapper(filepath: str):
        """Safely reads the content of a text-based file from the library."""
        # For now, only allow reading specific text-based types for safety/simplicity
        allowed_extensions = ['.txt', '.py', '.md', '.html', '.css', '.js', '.json', '.csv', '.jsonl']
        file_extension = os.path.splitext(filepath)[1].lower()
        
        if file_extension not in allowed_extensions:
            return f"Error: Reading files of type '{file_extension}' is not currently supported by this tool. Supported types are: {', '.join(allowed_extensions)}."
            
        content, message = read_file_content(filepath)
        if content is not None:
            # Return only the first N characters to prevent overloading context window
            max_chars = 4000
            if len(content) > max_chars:
                return f"File Content (first {max_chars} chars):\n{content[:max_chars]}"
            else:
                 # If the content is not too long, return the whole thing
                 return f"File Content:\n```\n{content}\n```"
        else:
            # Handle the case where read_file_content returned an error
            return f"Error reading file: {message}"

    return StructuredTool.from_function(
        func=read_file_wrapper, name="Read_Library_File",
        description="Reads the content of a specified text-based file from the library.",
        args_schema=ReadFileInput
    )
        
class CreateFolderInput(BaseModel):
    relative_folder_path: str = Field(..., description="The relative path for the new folder within the library (e.g., 'new_project' or 'project_alpha/data'). Parent directories will be created if they don't exist.")

def get_create_folder_tool():
    """Creates a tool for the agent to create folders in the library."""
    
    def create_folder_wrapper(relative_folder_path: str):
        """Safely creates a new folder within the library."""
        success, message = create_folder_in_library(relative_folder_path)
        if success:
            return message # Return the success message from file_manager
        else:
            return f"Error creating folder: {message}" # Return the error message

    return StructuredTool.from_function(
        func=create_folder_wrapper,
        name="Create_Library_Folder",
        description="Creates a new folder (and any necessary parent folders) within the JemyOS library at the specified relative path. Use this to organize files.",
        args_schema=CreateFolderInput
    )

class CreateFileInput(BaseModel):
    relative_filepath: str = Field(..., description="The relative path for the new file within the library (e.g., 'notes.txt' or 'project_alpha/main.py'). Include the file extension.")
    # Make content optional with a default empty string
    content: str = Field(default="", description="The text content to write into the new file. Defaults to empty if not provided.")

def get_create_file_tool():
    """Creates a tool for the agent to create text files in the library."""
    
    def create_file_wrapper(input_json_string: str):
        """Safely creates a text file from a ReAct-compatible JSON input string."""
        try:
            input_data = json.loads(input_json_string)
            validated_input = CreateFileInput(
                **input_data,
            )
            success, message = create_file_in_library(
                validated_input.relative_filepath,
                validated_input.content,
            )
            return message if success else f"Error creating file: {message}"
        except json.JSONDecodeError:
            return (
                'Error: Input must be valid JSON, for example '
                '{"relative_filepath": "notes.txt", "content": "My note."}.'
            )
        except Exception as e:
            return f"Error processing request: {e}"
    tool_description = (
        "Creates a new text file (or overwrites an existing one) within the JemyOS library. "
        "Its input MUST be a JSON object with 'relative_filepath' (required) and "
        "'content' (optional; defaults to empty), for example: "
        '{"relative_filepath": "my_folder/my_notes.txt", "content": "This is my note."}'
    )
    return Tool(
        func=create_file_wrapper,
        name="Create_Library_File",
        description=tool_description,
    )


# --- RESTRICTED CODING SANDBOX TOOLS ---
def get_list_sandbox_files_tool():
    """List the agent's isolated coding workspace."""
    def list_files(subdirectory: str = "."):
        try:
            items = list_sandbox_files(subdirectory or ".")
            return "Sandbox is empty." if not items else "Sandbox contents:\n" + "\n".join(items)
        except ValueError as exc:
            return f"Sandbox error: {exc}"

    return Tool(
        name="List_Sandbox_Files",
        func=list_files,
        description="Lists files in the isolated coding sandbox. Input is an optional relative folder path, or '.' for its root.",
    )


def get_read_sandbox_file_tool():
    """Read a text file in the isolated coding workspace."""
    def read_file(relative_filepath: str):
        try:
            return "Sandbox file content:\n" + read_sandbox_file(relative_filepath)
        except ValueError as exc:
            return f"Sandbox error: {exc}"

    return Tool(
        name="Read_Sandbox_File",
        func=read_file,
        description="Reads a text file from the isolated coding sandbox. Input must be its relative path.",
    )


def get_write_sandbox_file_tool():
    """Write agent-authored source or test code to the coding sandbox."""
    def write_file(input_json_string: str):
        try:
            payload = json.loads(input_json_string)
            filepath = payload["relative_filepath"]
            content = payload.get("content", "")
            return write_sandbox_file(filepath, content)
        except json.JSONDecodeError:
            return "Sandbox error: input must be valid JSON."
        except (KeyError, TypeError):
            return "Sandbox error: JSON must include 'relative_filepath' and optional 'content'."
        except ValueError as exc:
            return f"Sandbox error: {exc}"

    return Tool(
        name="Write_Sandbox_File",
        func=write_file,
        description=(
            "Writes a text file in the isolated coding sandbox. Its input MUST be JSON with "
            "'relative_filepath' and 'content', for example: "
            '{"relative_filepath": "tests/check.py", "content": "assert 2 + 2 == 4"}'
        ),
    )


def get_run_sandbox_python_tool():
    """Run a self-contained sandbox Python file as a test."""
    def run_file(relative_filepath: str):
        try:
            return run_python_file(relative_filepath)
        except ValueError as exc:
            return f"Sandbox error: {exc}"

    return Tool(
        name="Run_Sandbox_Python",
        func=run_file,
        description=(
            "Runs one self-contained .py file from the isolated coding sandbox and reports output. "
            "It has a 5-second limit and blocks imports, file/network/process APIs, and dunder access. "
            "Input must be the relative .py path."
        ),
    )


def get_install_sandbox_python_packages_tool():
    """Install user-requested Python packages only in the sandbox virtual environment."""
    def install_packages(input_json_string: str):
        try:
            payload = json.loads(input_json_string)
            packages = payload["packages"]
            import_names = payload.get("import_names", [])
            if not isinstance(packages, list) or not isinstance(import_names, list):
                return "Sandbox error: 'packages' and 'import_names' must be JSON arrays."
            return install_python_packages(packages, import_names)
        except json.JSONDecodeError:
            return "Sandbox error: input must be valid JSON."
        except (KeyError, TypeError):
            return "Sandbox error: JSON must include a 'packages' array."
        except ValueError as exc:
            return f"Sandbox error: {exc}"

    return Tool(
        name="Install_Sandbox_Python_Packages",
        func=install_packages,
        description=(
            "Installs Python packages only into the sandbox's separate virtual environment. "
            "Use ONLY after the user explicitly asks to install a library. Input MUST be JSON with "
            "a 'packages' array of normal PyPI specs and optional 'import_names' array, for example: "
            '{"packages": ["requests==2.32.3"], "import_names": ["requests"]}. '
            "URLs, local paths, shell flags, and non-Python installers are rejected."
        ),
    )

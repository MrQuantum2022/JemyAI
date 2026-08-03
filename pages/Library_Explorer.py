import streamlit as st
import os
# Ensure file_manager is importable (might need to adjust sys.path if needed, but usually works with pages structure)
try:
    from file_manager import list_library_contents, save_file_to_library, read_file_content, LIBRARY_ROOT
except ImportError:
    st.error("Could not import file_manager. Ensure it's in the project root.")
    st.stop()
import pandas as pd
from pathlib import Path # Import Path for robust checking

st.set_page_config(page_title="JemyOS Library", layout="wide")

st.title("📚 JemyOS Library Explorer")
st.write("Manage and preview the files in your persistent AI vault.")

# --- FILE UPLOAD LOGIC ---
st.header("Upload Files to Library")
uploaded_files = st.file_uploader(
    "Select files to add to your JemyOS Vault",
    accept_multiple_files=True,
    type=None # Allow any file type
)

if uploaded_files:
    if st.button("💾 Save Uploaded Files"):
        with st.spinner("Saving files..."):
            success_count = 0
            error_count = 0
            for uploaded_file in uploaded_files:
                saved_path, message = save_file_to_library(uploaded_file)
                if saved_path:
                    st.success(f"Saved '{Path(uploaded_file.name).name}'")
                    success_count += 1
                else:
                    st.error(f"Failed to save '{Path(uploaded_file.name).name}': {message}")
                    error_count += 1
        if success_count > 0: st.info(f"Successfully saved {success_count} file(s).")
        if error_count > 0: st.warning(f"Failed to save {error_count} file(s).")
        # st.rerun() # Rerun might clear success/error messages too quickly

st.divider()

# --- FILE BROWSER UI ---
st.header("Vault Contents")

# --- PREVIEW AREA ---
if "preview_file" in st.session_state and st.session_state.preview_file:
    file_to_preview = st.session_state.preview_file
    st.subheader(f"👁️ Previewing: `{file_to_preview}`")
    
    file_extension = os.path.splitext(file_to_preview)[1].lower()
    # Construct full path robustly using LIBRARY_ROOT from file_manager
    full_path = LIBRARY_ROOT / file_to_preview 

    try:
        if not full_path.exists():
             st.error(f"Error: Preview file not found at '{full_path}'.")
        elif file_extension in [".jpg", ".jpeg", ".png", ".gif"]:
            st.image(str(full_path))
        elif file_extension == ".csv":
            df = pd.read_csv(full_path)
            st.dataframe(df)
        elif file_extension in [".txt", ".py", ".md", ".html", ".css", ".js", ".jsonl", ".json"]: # Added json
            content, message = read_file_content(file_to_preview) # Use relative path here
            if content is not None:
                st.code(content, language=file_extension.strip('.'))
            else:
                st.error(f"Could not read file content: {message}")
        else:
            st.info(f"Inline preview is not available for '{file_extension}' files.")

        # Download button
        if full_path.exists() and full_path.is_file():
            try:
                with open(full_path, "rb") as fp:
                    st.download_button(
                        label="📥 Download File",
                        data=fp,
                        file_name=os.path.basename(file_to_preview)
                    )
            except Exception as e:
                 st.error(f"Could not prepare file for download: {e}")

    except Exception as e:
        st.error(f"Could not read or preview file: {e}")

    if st.button("Close Preview"):
        st.session_state.preview_file = None
        st.rerun()
    st.divider()

# --- FILE TREE ---
def render_file_tree(base_directory, path_prefix="."):
    """Recursively renders the file tree, handling empty lists and errors."""
    
    # Use '.' for the root call, ensure it's treated correctly by list_library_contents
    effective_prefix = path_prefix if path_prefix != "." else "."
    
    items, message = list_library_contents(effective_prefix)

    # --- THIS IS THE KEY CHANGE ---
    # Handle the different return possibilities explicitly
    if items is None:
        # An error occurred
        st.error(f"Error listing contents of '{effective_prefix}': {message}")
        return
    elif not items:
        # Directory is empty, show the message but don't error out
        # Indent the message slightly if it's not the root
        if path_prefix != ".":
             st.caption("_(empty)_")
        else:
             st.info("The library vault is currently empty. Upload some files!")
        return
    # --- END OF CHANGE ---

    # Separate folders and files based on the prefix returned by list_library_contents
    folders = sorted([item for item in items if item.startswith("[Folder]")])
    files = sorted([item for item in items if item.startswith("[File]")])

    # Display folders first
    for folder_str in folders:
        # Extract the relative path from the string "[Folder] path/to/folder"
        relative_folder_path = folder_str.replace("[Folder] ", "").strip()
        folder_name = Path(relative_folder_path).name # Get just the last part for display
        with st.expander(f"📁 {folder_name}"):
            # Recursive call using the full relative path
            render_file_tree(LIBRARY_ROOT / relative_folder_path, relative_folder_path)

    # Display files
    for file_str in files:
        # Extract the relative path from the string "[File] path/to/file.txt"
        relative_file_path = file_str.replace("[File] ", "").strip()
        file_name = Path(relative_file_path).name # Get just the last part for display
        
        # Prevent showing preview button if this file is already being previewed
        if st.session_state.get("preview_file") != relative_file_path:
            col1, col2 = st.columns([4, 1])
            with col1:
                st.text(f"📄 {file_name}")
            with col2:
                # Use the full relative path as the unique key
                if st.button("👁️ Preview", key=f"preview_{relative_file_path}"):
                    st.session_state.preview_file = relative_file_path
                    st.rerun()

# --- MAIN RENDER CALL ---
st.subheader("Files in Vault Root:")
render_file_tree(LIBRARY_ROOT, path_prefix=".") # Start rendering from the root


import os
import shutil
from pathlib import Path
import streamlit as st

# --- CONFIGURATION ---
# --- NEW PATH DEFINITION ---
# Assume file_manager.py is in the project root directory.
# Define LIBRARY_ROOT relative to this file's location.
_script_dir = Path(__file__).parent
LIBRARY_ROOT = (_script_dir / "library").resolve()
# --- END NEW PATH DEFINITION ---

# --- SECURITY ---
def _is_path_in_library(path: Path) -> bool:
    """Security check to ensure a resolved path is safely within the library."""
    try:
        # Resolve the path to make it absolute and canonical
        resolved_path = path.resolve(strict=True) # strict=True ensures path exists
        # Check if the resolved library root is one of the parents or the path itself
        return LIBRARY_ROOT in resolved_path.parents or resolved_path == LIBRARY_ROOT
    except FileNotFoundError:
        # If the path doesn't exist yet (e.g., for creating a folder), check its parent
        try:
            resolved_parent = path.parent.resolve(strict=True)
            return LIBRARY_ROOT in resolved_parent.parents or resolved_parent == LIBRARY_ROOT
        except FileNotFoundError:
             # If even the parent doesn't exist but is within the library conceptually
             potential_parent = path.parent.resolve()
             return LIBRARY_ROOT in potential_parent.parents or potential_parent == LIBRARY_ROOT
        except Exception:
            return False # Fallback on error during parent check
    except Exception as e:
        print(f"Error during path security check for {path}: {e}")
        return False # Deny access if any error occurs during check

def _get_safe_path(relative_filepath: str) -> Path:
    """
    Converts a relative string path to a safe Path object within the library.
    Raises PermissionError if the path tries to escape the library.
    """
    # Clean the input path (remove leading/trailing whitespace, handle empty)
    clean_relative_path = relative_filepath.strip()
    if not clean_relative_path:
        clean_relative_path = "." # Default to root if empty

    target_path = LIBRARY_ROOT / clean_relative_path

    # Crucial security check using resolved paths before any file operations
    if not _is_path_in_library(target_path):
        raise PermissionError(f"Access denied: Path '{relative_filepath}' resolves outside the library.")

    return target_path

# --- CORE FUNCTIONS ---

def setup_library():
    """Creates the library directory if it doesn't exist."""
    try:
        LIBRARY_ROOT.mkdir(exist_ok=True)
        print(f"Library vault ensured at: {LIBRARY_ROOT}")
    except Exception as e:
        # Use st.error only if Streamlit context is available, otherwise print
        error_message = f"Failed to create/access library directory at {LIBRARY_ROOT}: {e}"
        try:
            st.error(error_message)
        except Exception: # Catch potential Streamlit errors if run outside app
            print(f"ERROR: {error_message}")


def save_file_to_library(uploaded_file):
    """Saves a Streamlit UploadedFile object to the library."""
    try:
        safe_filename = Path(uploaded_file.name).name
        if not safe_filename:
            return None, "Error: Invalid filename."
        target_path = _get_safe_path(safe_filename)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        with open(target_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        print(f"Saved file to library: {target_path}")
        return str(target_path.relative_to(LIBRARY_ROOT)), f"Saved '{safe_filename}'."
    except PermissionError as e:
        return None, str(e)
    except Exception as e:
        return None, f"Error saving file '{uploaded_file.name}': {e}"

def list_library_contents(subdirectory: str = "."):
    """Lists files and folders in a given subdirectory of the library."""
    print(f"Attempting to list contents of subdirectory: '{subdirectory}' relative to {LIBRARY_ROOT}") # Debug print
    try:
        safe_subdir_path = _get_safe_path(subdirectory)
        print(f"Resolved safe path to: {safe_subdir_path}") # Debug print

        # Resolve *without* strict=True first to check existence robustly
        resolved_path = safe_subdir_path.resolve()
        
        if not resolved_path.exists():
            print(f"Directory does not exist: {resolved_path}") # Debug print
            return None, f"Error: Directory '{subdirectory}' does not exist within the library ({resolved_path})."
        if not resolved_path.is_dir():
            print(f"Path is not a directory: {resolved_path}") # Debug print
            return None, f"Error: '{subdirectory}' is not a directory."

        print(f"Listing items in: {resolved_path}") # Debug print
        items = []
        # Use pathlib consistently and handle potential permission errors during iteration
        try:
            for item in resolved_path.iterdir():
                try:
                    relative_path = item.relative_to(LIBRARY_ROOT)
                    if item.is_dir():
                        items.append(f"[Folder] {relative_path}")
                    else:
                        items.append(f"[File] {relative_path}")
                except Exception as item_e: # Catch errors accessing individual items
                     print(f"Skipping item {item.name}: {item_e}")
        except PermissionError as iter_e:
             print(f"Permission error iterating directory: {resolved_path}: {iter_e}")
             return None, f"Permission Error: Cannot access contents of '{subdirectory}'."


        if not items:
            print(f"Directory '{subdirectory}' is empty.") # Debug print
            # Return empty list, but indicate success
            return [], f"Directory '{subdirectory}' is empty."

        print(f"Found items: {items}") # Debug print
        return items, f"Listed contents of '{subdirectory}'."
    except PermissionError as e:
        print(f"PermissionError in list_library_contents: {e}") # Debug print
        return None, str(e)
    except Exception as e:
        print(f"Generic Exception in list_library_contents for '{subdirectory}': {e}") # Debug print
        return None, f"Error listing contents: {e}"


def read_file_content(relative_filepath: str):
    """Reads and returns the content of a text-based file from the library."""
    try:
        safe_path = _get_safe_path(relative_filepath)
        resolved_path = safe_path.resolve(strict=True) # Ensure it exists before reading

        if not resolved_path.is_file():
            return None, f"Error: '{relative_filepath}' is not a file."

        allowed_extensions = ['.txt', '.py', '.md', '.html', '.css', '.js', '.json', '.csv', '.jsonl']
        if resolved_path.suffix.lower() not in allowed_extensions:
             return None, f"Error: Cannot read non-text file type ({resolved_path.suffix})."

        with open(resolved_path, "r", encoding='utf-8', errors='ignore') as f:
            content = f.read()

        return content, f"Read content from '{relative_filepath}'."

    except FileNotFoundError:
         return None, f"Error: File '{relative_filepath}' does not exist within the library."
    except PermissionError as e:
        return None, str(e)
    except Exception as e:
        return None, f"Error reading file: {e}"
    


def create_folder_in_library(relative_folder_path: str):
    """Creates a new folder (including parent directories) within the library."""
    try:
        safe_path = _get_safe_path(relative_folder_path)
        safe_path.mkdir(parents=True, exist_ok=True)
        print(f"Ensured folder exists at: {safe_path}")
        return True, f"Successfully created/ensured folder '{relative_folder_path}'."
    except PermissionError as e:
        return False, str(e)
    except Exception as e:
        return False, f"Error creating folder: {e}"

def create_file_in_library(relative_filepath: str, content: str):
    """Creates a new text file (or overwrites an existing one) within the library."""
    try:
        # Use _get_safe_path for security and path construction
        safe_path = _get_safe_path(relative_filepath)
        print(f"Creating/updating file at: {safe_path}!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!") # Debug print
        # cleaned_relative_path = safe_path.replace("relative_filepath", "")
        # cleaned_relative_path = cleaned_relative_path.replace("relative_folder_path", "")
        # cleaned_relative_path = cleaned_relative_path.replace("'", "")
        # cleaned_relative_path = cleaned_relative_path.replace(":", "")
        # cleaned_relative_path = cleaned_relative_path.replace("'", "")
        

        
        # Ensure parent directories exist
        safe_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write the content to the file
        with open(safe_path, "w", encoding='utf-8') as f:
            f.write(content)
            
        print(f"Successfully wrote content to: {safe_path}")
        return True, f"Successfully created/updated file '{relative_filepath}'."
        
    except PermissionError as e:
        return False, str(e)
    except IsADirectoryError: # Catch specific error if trying to overwrite a directory
        return False, f"Error: Cannot create file. '{relative_filepath}' already exists as a directory."
    except Exception as e:
        return False, f"An unexpected error occurred while creating the file: {e}"
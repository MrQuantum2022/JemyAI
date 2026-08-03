bl_info = {
    "name": "IntelliChat File Watcher",
    "author": "AI Co-Pilot Project",
    "version": (1, 2), # Version Bump
    "blender": (4, 0, 0),
    "location": "View3D > Sidebar > IntelliChat Tab",
    "description": "Automatically reloads the session.blend file when it's updated by the AI Co-Pilot.",
    "category": "Development",
}

import bpy
import os

# --- Global variables to track file state ---
LAST_MODIFIED_TIME = 0.0
WATCHER_IS_RUNNING = False
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SESSION_FILE_PATH = os.path.join(PROJECT_ROOT, "output", "playground.blend") # Updated to playground

def check_file_for_updates():
    """
    This function runs on a timer and checks the session file's timestamp.
    """
    global LAST_MODIFIED_TIME
    
    if os.path.exists(SESSION_FILE_PATH):
        try:
            current_mod_time = os.path.getmtime(SESSION_FILE_PATH)
            
            if LAST_MODIFIED_TIME == 0.0:
                LAST_MODIFIED_TIME = current_mod_time
                return 1.0 
            
            if current_mod_time > LAST_MODIFIED_TIME:
                print(f"File Watcher: Detected update to {SESSION_FILE_PATH}. Reverting...")
                
                if bpy.data.filepath:
                    bpy.ops.wm.revert_mainfile()
                else:
                    bpy.ops.wm.open_mainfile(filepath=SESSION_FILE_PATH)

                LAST_MODIFIED_TIME = current_mod_time
                bpy.context.workspace.status_text_set("IntelliChat: Scene Updated!")
                
        except Exception as e:
            print(f"File Watcher: Error checking file - {e}")
            
    return 1.0 # Check again in 1 second

# --- Main Operator to control the watcher ---
class WM_OT_ToggleFileWatcher(bpy.types.Operator):
    """Toggles the file watcher"""
    bl_idname = "wm.toggle_file_watcher"
    bl_label = "Toggle File Watcher"

    def execute(self, context):
        global WATCHER_IS_RUNNING
        
        if not WATCHER_IS_RUNNING:
            # --- THIS IS THE KEY CHANGE ---
            # Disable Blender's backup file creation to prevent .blend1 files
            context.preferences.filepaths.save_version = 0
            self.report({'INFO'}, "Set 'Save Versions' to 0 to prevent .blend1 files.")
            # --- END OF CHANGE ---

            if not bpy.app.timers.is_registered(check_file_for_updates):
                bpy.app.timers.register(check_file_for_updates)
                WATCHER_IS_RUNNING = True
                self.report({'INFO'}, f"File Watcher Started. Watching: {SESSION_FILE_PATH}")
                print(f"File Watcher: Started. Watching: {SESSION_FILE_PATH}")
        else:
            if bpy.app.timers.is_registered(check_file_for_updates):
                bpy.app.timers.unregister(check_file_for_updates)
                WATCHER_IS_RUNNING = False
                self.report({'INFO'}, "File Watcher Stopped.")
                print("File Watcher: Stopped.")
        
        return {'FINISHED'}

# --- UI Panel in Blender's Sidebar ---
class VIEW3D_PT_IntelliChatWatcherPanel(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'IntelliChat'
    bl_label = "IntelliChat Watcher"

    def draw(self, context):
        layout = self.layout
        
        if not WATCHER_IS_RUNNING:
            layout.operator("wm.toggle_file_watcher", text="Start Live Sync", icon='PLAY')
        else:
            layout.operator("wm.toggle_file_watcher", text="Stop Live Sync", icon='PAUSE')
            layout.label(text="Status: Watching for updates...")

# --- Registration ---
def register():
    bpy.utils.register_class(WM_OT_ToggleFileWatcher)
    bpy.utils.register_class(VIEW3D_PT_IntelliChatWatcherPanel)

def unregister():
    if bpy.app.timers.is_registered(check_file_for_updates):
        bpy.app.timers.unregister(check_file_for_updates)
    bpy.utils.unregister_class(WM_OT_ToggleFileWatcher)
    bpy.utils.unregister_class(VIEW3D_PT_IntelliChatWatcherPanel)

if __name__ == "__main__":
    register()


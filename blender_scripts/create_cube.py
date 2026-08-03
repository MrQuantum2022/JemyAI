import bpy
import os
import sys

# --- SCENE SETUP ---
# Clear existing objects in the scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

# Add a cube to the scene
bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 1))
cube = bpy.context.active_object
cube.name = "MyCube"

# Add a simple plane to act as a floor
bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, 0))
plane = bpy.context.active_object
plane.name = "Floor"

# Add a light source
bpy.ops.object.light_add(type='SUN', align='WORLD', location=(5, -5, 10))
sun = bpy.context.active_object
sun.data.energy = 3.0

# --- CAMERA SETUP ---
# Add a camera and position it
bpy.ops.object.camera_add(location=(7, -7, 5), rotation=(1.1, 0, 0.8))
camera = bpy.context.active_object
bpy.context.scene.camera = camera

# --- RENDER AND SAVE ---
# Define the output directory relative to the blend file location
output_dir = os.path.join(os.path.dirname(bpy.data.filepath), "..", "output")
if not os.path.exists(output_dir):
    os.makedirs(output_dir)

# Set the render output path
render_path = os.path.join(output_dir, "render.png")
bpy.context.scene.render.filepath = render_path
bpy.context.scene.render.image_settings.file_format = 'PNG'
bpy.context.scene.render.engine = 'CYCLES' # Using Cycles for better quality
bpy.context.scene.cycles.samples = 128 # Lower samples for speed
bpy.context.scene.render.resolution_x = 1024
bpy.context.scene.render.resolution_y = 768

# Render the image
bpy.ops.render.render(write_still=True)

# Save the .blend file in the output directory
blend_file_path = os.path.join(output_dir, "scene.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_file_path)

print(f"Render and blend file saved to {os.path.abspath(output_dir)}")

# Exit Blender gracefully
sys.exit(0)

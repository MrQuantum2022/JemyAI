import streamlit as st
import streamlit.components.v1 as components
import json

def get_mermaid_playground_html(initial_code=""):
    """
    Returns the full HTML for the playground, now accepting an initial code string.
    """
    html_code = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>AI Workflow Visualizer</title>
        <script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
        <script src="https://cdn.jsdelivr.net/npm/svg-pan-zoom@3.6.1/dist/svg-pan-zoom.min.js"></script>
        <link href="https://fonts.googleapis.com/css2?family=Roboto+Mono:wght@300;400&display=swap" rel="stylesheet">
        <style>
            body {{
                font-family: 'Roboto Mono', monospace;
                background-color: #0a0a0a;
                color: #e0e0e0;
                margin: 0; padding: 0;
                height: 100vh; overflow: hidden;
            }}
            .viewport {{
                width: 100%; height: 100%;
                background-image:
                    linear-gradient(rgba(255, 255, 255, 0.05) 1px, transparent 1px),
                    linear-gradient(90deg, rgba(255, 255, 255, 0.05) 1px, transparent 1px);
                background-size: 20px 20px;
                cursor: grab;
            }}
            #mermaid-output {{ width: 100%; height: 100%; }}
            #mermaid-output svg {{ display: block; width: 100%; height: 100%; }}
        </style>
    </head>
    <body>
        <div class="viewport">
            <div id="mermaid-output">
            </div>
        </div>

        <script>
            let panZoomInstance = null;

            const renderDiagram = async (mermaidCode) => {{
                const outputContainer = document.getElementById('mermaid-output');
                outputContainer.innerHTML = '';
                if (!mermaidCode) {{
                    outputContainer.innerHTML = `<div style="padding: 20px; font-size: 14px; color: #888;">Awaiting workflow generation...</div>`;
                    return;
                }}
                try {{
                    const tempDiv = document.createElement('div');
                    tempDiv.className = 'mermaid';
                    tempDiv.textContent = mermaidCode;
                    outputContainer.appendChild(tempDiv);
                    
                    await mermaid.run({{ nodes: [tempDiv] }});

                    const svgElement = outputContainer.querySelector('svg');
                    if (svgElement) {{
                        svgElement.style.maxWidth = '100%';

                        panZoomInstance = svgPanZoom(svgElement, {{
                            panEnabled: true, zoomEnabled: true, controlIconsEnabled: false,
                            dblClickZoomEnabled: true, mouseWheelZoomEnabled: true,
                            fit: true, center: true, minZoom: 0.1, maxZoom: 20,
                        }});
                    }}
                }} catch (e) {{
                    // Handle errors
                }}
            }};
            
            // Render the initial diagram passed from Python
            renderDiagram({json.dumps(initial_code)});

            // Listen for resize events to keep the diagram centered
            window.addEventListener('resize', () => {{
                if (panZoomInstance) {{
                    panZoomInstance.resize();
                    panZoomInstance.fit();
                    panZoomInstance.center();
                }}
            }});
        </script>
    </body>
    </html>
    """
    return html_code

def mermaid_visualizer(code=""):
    """Renders the Mermaid playground, passing the diagram code to it."""
    html_code = get_mermaid_playground_html(initial_code=code)
    # The key is a unique identifier. Changing it forces Streamlit to reload the component.
    components.html(html_code, height=700, scrolling=False)
    print("Rendered Mermaid Visualizer with code:")


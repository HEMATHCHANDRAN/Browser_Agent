import gradio as gr
import os
from agent.core import BrowserAgent
from dotenv import load_dotenv
import time

# Load API key
load_dotenv()

# Global agent instance
agent = None

def start_agent():
    global agent
    if agent is None:
        try:
            agent = BrowserAgent(headless=False)
            agent.start()
            return "✅ Agent started! Using Groq Llama 3.3 - 500 tokens/sec FREE!"
        except Exception as e:
            return f"❌ Failed to start: {str(e)}"
    return "⚠️ Agent already running."

def stop_agent():
    global agent
    if agent:
        try:
            agent.stop()
            agent = None
            return "🛑 Agent stopped."
        except Exception as e:
            return f"❌ Error stopping agent: {str(e)}"
    return "⚠️ Agent not running."

def process_command(command):
    global agent
    if not agent:
        return "❌ Start the agent first!", None
    
    if not agent.is_browser_alive():
        return "❌ Browser is closed. Please click 'Start Agent' again.", None
    
    try:
        result = agent.process_command(command)
        
        # Wait a bit for page to stabilize
        time.sleep(1)
        
        # Take screenshot only if page is still open
        if agent.is_browser_alive():
            # Ensure recordings directory exists
            os.makedirs("recordings", exist_ok=True)
            screenshot_path = "recordings/latest.png"
            agent.page.screenshot(path=screenshot_path)
            return result, screenshot_path
        else:
            return result, None
            
    except Exception as e:
        return f"❌ Error: {str(e)}", None

# Create Gradio interface
with gr.Blocks(title="AI Browser Agent") as app:
    gr.Markdown("""
    # 🤖 AI-Powered Browser Navigation Agent
    ### ⚡ Powered by Groq Llama 3.3 - 500 tokens/sec FREE!
    
    **Examples:**
    - "Go to amazon.com"
    - "Search for Samsung Galaxy S23"
    - "Click add to cart"
    - "Go to google.com and search for Python books"
    - "Type machine learning in search box"
    """)
    
    with gr.Row():
        start_btn = gr.Button("🚀 Start Agent", variant="primary", size="lg")
        stop_btn = gr.Button("🛑 Stop Agent", variant="stop", size="lg")
        status = gr.Textbox(label="Status", value="⚡ Agent not started", interactive=False)
    
    start_btn.click(fn=start_agent, outputs=status)
    stop_btn.click(fn=stop_agent, outputs=status)
    
    with gr.Row():
        command_input = gr.Textbox(
            label="📝 Enter your command",
            placeholder="e.g., Go to amazon.com and search for iPhone",
            lines=2,
            scale=4
        )
        submit_btn = gr.Button("🚀 Execute", variant="primary", scale=1)
    
    with gr.Row():
        result_output = gr.Textbox(label="📋 Result", lines=4, scale=1)
    
    with gr.Row():
        screenshot_output = gr.Image(label="📸 Current Page", height=400)
    
    submit_btn.click(
        fn=process_command,
        inputs=command_input,
        outputs=[result_output, screenshot_output]
    )
    
    # Also allow Enter key to submit
    command_input.submit(
        fn=process_command,
        inputs=command_input,
        outputs=[result_output, screenshot_output]
    )
    
    gr.Markdown("""
    ---
    ### 💯 Completely FREE - No credit card required
    ### 🎯 Features:
    - Natural language understanding with Groq Llama 3.3
    - Self-healing selectors that adapt to website changes
    - Multi-step task execution
    - Screenshot capture of every action
    - Works on Amazon, Google, Wikipedia, and more!
    """)

if __name__ == "__main__":
    # Create recordings directory
    os.makedirs("recordings", exist_ok=True)
    app.launch(share=False, server_name="127.0.0.1", server_port=7860)
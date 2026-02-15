import streamlit as st
import asyncio
import os
import json
import google.generativeai as genai
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Page Config
st.set_page_config(page_title="Unreal Aura AI", page_icon="🎮", layout="wide")

st.title("🎮 Unreal Aura AI")
st.caption("Powered by Gemini Pro & MCP")

# --- Sidebar Configuration ---
with st.sidebar:
    st.header("Configuration")
    
    api_key = st.text_input(
        "Gemini API Key", 
        type="password", 
        value=os.getenv("GEMINI_API_KEY", ""),
        help="Get one at aistudio.google.com"
    )
    
    project_path = st.text_input(
        "Unreal Project Path",
        value=r"D:\Unreal Projects\Chronos",
        help="Absolute path to the folder containing your .uproject file"
    )
    
    st.divider()
    st.markdown("### Status")
    if os.path.exists("unreal_server.py"):
        st.success("✅ Server script found")
    else:
        st.error("❌ 'unreal_server.py' missing in this folder!")

# --- Session State Management ---
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Hello! Point me to an Unreal Engine project in the sidebar and ask me anything about your code or assets."}
    ]

# --- Core Logic: Async Interaction with MCP Server ---
async def process_chat(user_input, history, api_key, project_path):
    """
    Connects to the local MCP server, sets up Gemini, and handles the tool loop.
    """
    # 1. Setup Server Parameters
    server_script = "unreal_server.py"
    if not os.path.exists(server_script):
        return "Error: unreal_server.py not found in the current directory."

    server_params = StdioServerParameters(
        command="python",
        args=[server_script],
        env=os.environ.copy()
    )

    # 2. Configure Gemini
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-pro")

    # 3. Connect to MCP Server
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            # Fetch tools
            mcp_tools = await session.list_tools()
            tool_list = mcp_tools.tools
            
            # Construct Tool Context for Gemini
            tool_descriptions = "\n".join([f"- {t.name}: {t.description}" for t in tool_list])
            
            system_instruction = (
                f"You are an Unreal Engine Assistant. You have access to a project at: {project_path}\n"
                f"AVAILABLE TOOLS:\n{tool_descriptions}\n\n"
                "IMPORTANT: To use a tool, you MUST reply with valid JSON ONLY in this format:\n"
                '{"tool": "tool_name", "args": {"arg_name": "value"}}\n'
                "Do not add markdown formatting (like ```json) around the tool call.\n"
                "If no tool is needed, just reply with text."
            )

            # Build Chat History
            gemini_history = []
            for msg in history:
                role = "user" if msg["role"] == "user" else "model"
                gemini_history.append({"role": role, "parts": [msg["content"]]})

            chat = model.start_chat(history=gemini_history)
            
            full_prompt = f"{system_instruction}\n\nUser Query: {user_input}"
            
            response = chat.send_message(full_prompt)
            resp_text = response.text.strip()

            # --- Tool Calling Loop ---
            try:
                if resp_text.startswith("{") and '"tool":' in resp_text:
                    tool_data = json.loads(resp_text)
                    tool_name = tool_data.get("tool")
                    tool_args = tool_data.get("args", {})
                    
                    if "project_root" not in tool_args:
                        tool_args["project_root"] = project_path

                    with st.status(f"🛠️ Scanning Project: {tool_name}...", expanded=True) as status:
                        result = await session.call_tool(tool_name, arguments=tool_args)
                        tool_output = result.content[0].text
                        status.write("Data received.")
                        status.update(label="Project Context Retrieved", state="complete", expanded=False)

                    final_prompt = (
                        f"Tool '{tool_name}' Output:\n{tool_output}\n\n"
                        "Using this information, provide a helpful answer to the user."
                    )
                    final_response = chat.send_message(final_prompt)
                    return final_response.text

                else:
                    return resp_text

            except json.JSONDecodeError:
                return resp_text
            except Exception as e:
                return f"Error during processing: {str(e)}"

# --- UI Render Loop ---
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Ask about your Unreal project..."):
    
    if not api_key:
        st.error("Please enter your Gemini API Key in the sidebar.")
        st.stop()
        
    if not os.path.exists(project_path):
        st.error(f"Project path not found: {project_path}")
        st.stop()

    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Analyzing project..."):
            response_text = asyncio.run(process_chat(
                prompt, 
                st.session_state.messages[:-1], 
                api_key, 
                project_path
            ))
            st.markdown(response_text)
    
    st.session_state.messages.append({"role": "assistant", "content": response_text})

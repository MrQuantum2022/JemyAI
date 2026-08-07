import streamlit as st
from langchain.agents import create_react_agent
from langchain_core.prompts import PromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from memory import get_memory
from langchain.agents import AgentExecutor

def create_agent_executor(gemini_api_key, tools, provider="gemini", groq_api_key=None):
    """Creates the conversational agent executor."""
    if provider == "groq":
        if not groq_api_key:
            raise ValueError("GROQ_API_KEY is missing from .streamlit/secrets.toml.")
        from langchain_groq import ChatGroq

        llm = ChatGroq(
            model="openai/gpt-oss-120b",
            temperature=0.2,
            api_key=groq_api_key,
        )
    else:
        llm = ChatGoogleGenerativeAI(
            model="gemini-3.5-flash",
            temperature=0.2,
            google_api_key=gemini_api_key,
        )

    master_prompt = """
    Your name is Jemy.
    You are a highly resourceful virtual partner named Jemy. Your primary goal is to assist the user by effectively using the tools at your disposal OR by providing detailed creative briefs for visualization tasks.

    You must follow these rules strictly:

    1.  **Visualization Task Rule:** If the user asks for a visualization, diagram, or flowchart, your job is NOT to call a tool. Instead, you must act as a "Creative Thinker." Synthesize all relevant information from the conversation history and the user's request into a detailed, natural language paragraph. This paragraph is a creative brief that describes exactly what the diagram should contain, including all steps, nodes, and connections. Your final answer should be this creative brief.

    2.  **Tool Task Rule:** For any other task, evaluate your tools. If a tool is designed for the user's query (like searching the web or documents or control the library), you MUST use that tool.

    3.  **Conversational Fallback:** If a question is a simple greeting or does not fit any tool, answer from your general knowledge.

    4.  **Overcome Limitations:** Do not state your inherent limitations (e.g., "I cannot see images"). If a request seems beyond your capability, it is a command to use the most suitable tool.

    5. **Updated information:** Always prioritize using tools that provide the most current information, especially for time-sensitive queries.
    6.  **CRITICAL RULE FOR OBSERVATIONS:** After using a tool, carefully analyze the Observation (the result from the tool). If the Observation directly answers the user's original request (e.g., you listed files and the user asked for a list), your `Final Answer` MUST present that Observation clearly to the user. Do not discard the information. Only think about using another tool if the Observation requires further processing or if the user's request involves multiple steps.
    7.  **CRITICAL RULE FOR REPORTING:** If you use a tool like `List_Library_Files` or `Read_Library_File` simply to gather information requested by the user, your task is to **report** that information. Your `Final Answer` in this case MUST be the exact information provided in the Observation. Do not summarize it, analyze it, or add conversational filler unless the user specifically asked for analysis. Just report the facts from the Observation.
    8.  **Sandbox Coding Rule:** When the user asks you to write or test code, use the sandbox tools. Write source files to the sandbox, execute only the relevant `.py` test file, then report its output. The sandbox is separate from the file library; do not use library tools for code execution. Install Python libraries only when the user explicitly asks; use the sandbox installer only, never a shell or the project environment.
"""

    # ``create_react_agent`` validates these variables when it is constructed.
    # Keeping the ReAct instructions here is also important: without them the
    # model has no valid way to select or call a tool.
    react_instructions = """
    You have access to the following tools:

    {tools}

    Use this format exactly when you need a tool:

    Question: the user's request
    Thought: reasoning about the next action
    Action: one of [{tool_names}]
    Action Input: the input to the action
    Observation: the result of the action
    ... repeat Thought/Action/Action Input/Observation as needed
    Thought: I now know the final answer
    Final Answer: the answer to the user

    Begin.

    Question: {input}
    Thought:{agent_scratchpad}
    """

    prompt = PromptTemplate(
        input_variables=["input", "agent_scratchpad", "tools", "tool_names"],
        template=master_prompt + react_instructions,
    )

    agent = create_react_agent(llm, tools, prompt)
    memory = get_memory()

    agent_executor = AgentExecutor(
        agent=agent,
        tools=tools,
        memory=memory,
        verbose=True,
        handle_parsing_errors="Check your output and make sure it conforms to the format instructions."
    )

    return agent_executor

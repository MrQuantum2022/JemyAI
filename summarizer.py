from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

def summarize_conversation(chat_history_messages, gemini_api_key):
    """
    Uses an LLM to generate a concise, structured summary of a conversation.
    """
    llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash", temperature=0, google_api_key=gemini_api_key)

    prompt_template = """
    Please provide a concise, structured summary of the following conversation.
    Identify the key topics discussed, any important entities mentioned (like names, places, or products), and the main outcomes or conclusions.
    Format the output clearly.

    CONVERSATION HISTORY:
    {conversation}
    
    SUMMARY:
    """
    prompt = ChatPromptTemplate.from_template(prompt_template)
    
    # Accept both LangChain message objects and their serialized forms.  The
    # latter stores content either at the top level or under ``data``.
    def format_message(message):
        if isinstance(message, dict):
            message_type = message.get("type", "message")
            content = message.get("content", message.get("data", {}).get("content", ""))
        else:
            message_type = getattr(message, "type", "message")
            content = getattr(message, "content", "")
        return f"{message_type}: {content}"

    formatted_conversation = "\n".join(format_message(msg) for msg in chat_history_messages)

    chain = prompt | llm | StrOutputParser()

    summary = chain.invoke({"conversation": formatted_conversation})
    
    return summary

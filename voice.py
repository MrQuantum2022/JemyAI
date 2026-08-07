import streamlit as st
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

def get_spoken_summary(detailed_text, gemini_api_key):
    """
    Takes a detailed text block and uses an LLM to create a short,
    natural-sounding sentence suitable for voice output.
    """
    try:
        llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash", temperature=0.2, google_api_key=gemini_api_key)

        prompt_template = """
        You are a companion with etiquettes of butler and have a deep voice of charming old man. Your job is to convert the following detailed text into a single, short, and natural-sounding sentence.
        
        ** If the detailed text is some about explaining any topic or concept, then make generate full sentence.** 

        ** Make sure the summary is something that can be spoken out loud naturally.**

        Do not add any conversational filler like "Sure!" or "Here is...". reply in a casual tone.
        Keep it concise and clear.
        

        DETAILED TEXT:
        "{detailed_answer}"

        SPOKEN SUMMARY:
        """
        prompt = ChatPromptTemplate.from_template(prompt_template)
        
        chain = prompt | llm | StrOutputParser()

        spoken_summary = chain.invoke({"detailed_answer": detailed_text})
        print(f"Generated Spoken Summary: {spoken_summary}")
        return spoken_summary

    except Exception as e:
        print(f"Error generating spoken summary: {e}")
        return None

def text_to_audio(text_to_speak, gemini_api_key):
    """
    Server-side audio output is disabled.

    Gemini 3.5 Flash supports text output but not audio generation. This stub
    deliberately avoids falling back to the removed legacy TTS model.
    """
    return None

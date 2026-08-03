import streamlit as st
import google.generativeai as genai
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
import base64
import wave
import struct
import io

def get_spoken_summary(detailed_text, gemini_api_key):
    """
    Takes a detailed text block and uses an LLM to create a short,
    natural-sounding sentence suitable for voice output.
    """
    try:
        llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.2, google_api_key=gemini_api_key)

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
    Converts a text string to audio data using the Gemini TTS API and returns it as WAV bytes.
    """
    if not text_to_speak:
        return None

    try:
        # The Gemini TTS API is not yet in the Python SDK, so we use a direct REST call.
        import requests
        import json

        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-tts:generateContent?key={gemini_api_key}"
        
        headers = {'Content-Type': 'application/json'}
        
        # We can choose different voices. 'Puck' is a clear, upbeat voice.
        payload = json.dumps({
            "model": "gemini-2.5-flash-preview-tts",
            "contents": [{
                "parts": [{"text": text_to_speak}]
            }],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {
                    "voiceConfig": { "prebuiltVoiceConfig": { "voiceName": "Puck" } }
                }
            }
        })

        response = requests.post(url, headers=headers, data=payload)
        response.raise_for_status() # Will raise an exception for HTTP error codes

        response_data = response.json()
        
        audio_part = response_data['candidates'][0]['content']['parts'][0]
        base64_audio = audio_part['inlineData']['data']
        mime_type = audio_part['inlineData']['mimeType']
        sample_rate = int(mime_type.split("rate=")[1])

        # Decode the Base64 audio data
        pcm_data = base64.b64decode(base64_audio)
        
        # Convert raw PCM16 audio to a WAV file in memory
        wav_buffer = io.BytesIO()
        with wave.open(wav_buffer, 'wb') as wf:
            wf.setnchannels(1)  # Mono
            wf.setsampwidth(2)  # 16-bit
            wf.setframerate(sample_rate)
            wf.writeframes(pcm_data)
        
        wav_buffer.seek(0)
        print("Successfully converted text to WAV audio.")
        return wav_buffer.getvalue()

    except Exception as e:
        print(f"Error converting text to audio: {e}")
        return None

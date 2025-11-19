import openai
import base64

class SpeechToText:
    def __init__(self, api_key):
        openai.api_key = api_key

    def transcribe(self, audio_bytes):
        # audio_bytes is raw audio buffer from frontend
        response = openai.audio.transcriptions.create(
            file=audio_bytes,
            model="gpt-4o-mini-tts", 
        )
        return response.text

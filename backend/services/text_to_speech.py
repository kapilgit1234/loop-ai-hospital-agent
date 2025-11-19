import openai

class TextToSpeech:
    def __init__(self, api_key):
        openai.api_key = api_key

    def synthesize(self, text):
        response = openai.audio.speech.create(
            model="gpt-4o-mini-tts",
            voice="alloy",
            input=text
        )
        return response.read()   # return audio bytes

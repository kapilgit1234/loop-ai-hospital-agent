from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
import os

# Load environment variables from backend/.env if present (safe local development)
# This avoids adding a dependency like python-dotenv while allowing a .env file.
env_path = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(env_path):
    try:
        with open(env_path, "r", encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    k, v = line.split("=", 1)
                    k = k.strip()
                    v = v.strip().strip('"').strip("'")
                    # don't overwrite existing environment variables
                    os.environ.setdefault(k, v)
    except Exception:
        # if .env can't be read for any reason, continue without failing
        pass

# voice services
from services.speech_to_text import SpeechToText
from services.text_to_speech import TextToSpeech

# Import our logic modules
from services.rag_engine import HospitalSearchEngine
from services.query_handler import QueryHandler

# Create FastAPI app
app = FastAPI()

# Enable CORS so frontend can call backend without issues
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load CSV and query handler
search_engine = HospitalSearchEngine("hospital_data/hospitals.csv")
query_handler = QueryHandler()
openai_api_key = os.environ.get("OPENAI_API_KEY", "")
speech_to_text = SpeechToText(openai_api_key)
text_to_speech = TextToSpeech(openai_api_key)


# --------------------------
# Home route (check server)
# --------------------------
@app.get("/")
def home():
    return {"status": "Backend running"}


# --------------------------
# Query Route
# --------------------------
@app.get("/query")
def handle_query(q: str):
    # Parse the user's natural language query
    parsed = query_handler.parse(q)

    # -------------------------
    # CASE 1: Search by city
    # -------------------------
    if parsed["action"] == "search_city":
        city = parsed["city"]
        limit = parsed["limit"]

        results = search_engine.search_by_city(city, limit)

        return {
            "query": q,
            "action": "search_city",
            "city": city,
            "limit": limit,
            "results": results.to_dict(orient="records")
        }

    # -------------------------
    # CASE 2: Exact hospital check
    # -------------------------
    if parsed["action"] == "check_hospital":
        hospital = parsed["hospital"]
        city = parsed["city"]

        results = search_engine.search_exact_hospital(hospital, city)

        return {
            "query": q,
            "action": "check_hospital",
            "hospital": hospital,
            "city": city,
            "results": results.to_dict(orient="records")
        }

    # -------------------------
    # CASE 3: Out of scope
    # -------------------------
    return {
        "query": q,
        "action": "unknown",
        "results": [],
        "message": "I'm sorry, I can't help with that. Forwarding to a human agent."
    }


# --------------------------
# Voice route (recorded audio -> transcript -> query handling)
# --------------------------
@app.post("/voice")
async def handle_voice(file: UploadFile = File(...)):
    # Clear configuration check
    if not openai_api_key:
        raise HTTPException(status_code=500, detail=(
            "OPENAI_API_KEY environment variable is not set. "
            "Set $env:OPENAI_API_KEY in PowerShell and restart the server."))

    try:
        audio_bytes = await file.read()

        # Transcribe audio to text
        transcript = speech_to_text.transcribe(audio_bytes)

        # Parse the transcript and handle same cases as /query
        parsed = query_handler.parse(transcript)

        if parsed.get("action") == "search_city":
            city = parsed["city"]
            limit = parsed.get("limit", 3)

            results = search_engine.search_by_city(city, limit)

            return JSONResponse({
                "transcript": transcript,
                "action": "search_city",
                "city": city,
                "limit": limit,
                "results": results.to_dict(orient="records")
            })

        if parsed.get("action") == "check_hospital":
            hospital = parsed.get("hospital")
            city = parsed.get("city")

            results = search_engine.search_exact_hospital(hospital, city)

            return JSONResponse({
                "transcript": transcript,
                "action": "check_hospital",
                "hospital": hospital,
                "city": city,
                "results": results.to_dict(orient="records")
            })

        # Out of scope
        return JSONResponse({
            "transcript": transcript,
            "action": "unknown",
            "results": [],
            "message": "I'm sorry, I can't help with that. Forwarding to a human agent."
        })

    except Exception as e:
        # Print full traceback to server console for debugging
        import traceback
        traceback.print_exc()

        # Return JSON error to the caller to make debugging easier in development
        return JSONResponse({"error": str(e)}, status_code=500)

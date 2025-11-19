// Simple frontend that records audio via MediaRecorder and POSTs to /voice
// Also allows typed queries via /query?q=...

const micButton = document.getElementById("micButton");
const micLabel = document.getElementById("micLabel");
const micIcon = document.getElementById("micIcon");
const transcriptEl = document.getElementById("transcript");
const responseEl = document.getElementById("response");
const responseAudio = document.getElementById("responseAudio");

const textInput = document.getElementById("textQuery");
const sendTextBtn = document.getElementById("sendText");

let mediaRecorder = null;
let audioChunks = [];
let recording = false;

const BACKEND_BASE = window.location.origin.replace(/:\d+$/, ":8000"); 
// If you're opening index.html directly (file://) or serving from different port,
// you can change BACKEND_BASE to "http://127.0.0.1:8000"

function setRecordingUI(isRec) {
  recording = isRec;
  if (isRec) {
    micButton.classList.add("recording");
    micLabel.textContent = "Recording... click to stop";
    micIcon.textContent = "⏺️";
  } else {
    micButton.classList.remove("recording");
    micLabel.textContent = "Start Conversation";
    micIcon.textContent = "🎤";
  }
}

// REQUEST microphone permission and start MediaRecorder
async function startRecording() {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    mediaRecorder = new MediaRecorder(stream);
    audioChunks = [];

    mediaRecorder.ondataavailable = (e) => {
      if (e.data && e.data.size > 0) audioChunks.push(e.data);
    };

    mediaRecorder.onstop = async () => {
      const blob = new Blob(audioChunks, { type: "audio/webm" });
      // Try sending to /voice endpoint
      await sendAudioToBackend(blob);
    };

    mediaRecorder.start();
    setRecordingUI(true);
  } catch (err) {
    console.error("Could not start recording:", err);
    alert("Cannot access microphone. Make sure you allowed microphone permission.");
  }
}

function stopRecording() {
  if (!mediaRecorder) return;
  mediaRecorder.stop();
  setRecordingUI(false);
}

// send recorded audio to backend /voice (expects audio/wav or audio file and returns audio)
async function sendAudioToBackend(blob) {
  transcriptEl.textContent = "Processing audio...";
  responseEl.textContent = "Waiting for response...";

  const form = new FormData();
  // Name the file field "file" (backend expects UploadFile field named 'file')
  form.append("file", blob, "recording.webm");

  try {
    const res = await fetch(`${BACKEND_BASE}/voice`, {
      method: "POST",
      body: form
    });

    if (!res.ok) {
      // Fallback: if /voice not implemented on backend, inform user
      const txt = await res.text();
      transcriptEl.textContent = "Backend /voice returned error. Use text query or implement /voice.";
      responseEl.textContent = txt || "No response";
      return;
    }

    // Try parse headers for returned JSON or handle audio blob
    const contentType = res.headers.get("content-type") || "";

    if (contentType.includes("audio")) {
      const audioBlob = await res.blob();

      // Play audio
      const url = URL.createObjectURL(audioBlob);
      responseAudio.src = url;
      responseAudio.style.display = "block";
      responseAudio.play().catch(()=>{});

      // If backend included a transcript header or JSON, show transcript; otherwise show placeholder
      transcriptEl.textContent = "Audio response received (played).";
      responseEl.textContent = "Spoken reply received and played.";
    } else {
      // If backend returned JSON text (for example we send back transcript & reply)
      const data = await res.json();
      if (data.transcript) transcriptEl.textContent = data.transcript;
      if (data.reply) responseEl.textContent = data.reply;
      if (data.results) responseEl.textContent = JSON.stringify(data.results, null, 2);
    }
  } catch (err) {
    console.error("Error sending audio:", err);
    transcriptEl.textContent = "Error sending audio to backend. See console.";
    responseEl.textContent = String(err);
  }
}

// TEXT query handler (fallback / easier testing)
async function sendTextQuery() {
  const q = textInput.value.trim();
  if (!q) {
    alert("Type a question first.");
    return;
  }

  transcriptEl.textContent = q;
  responseEl.textContent = "Fetching...";

  try {
    const url = new URL(`${BACKEND_BASE}/query`);
    url.searchParams.set("q", q);

    const res = await fetch(url.toString());
    if (!res.ok) {
      responseEl.textContent = "Text query failed: " + res.statusText;
      return;
    }

    const data = await res.json();
    // Prefer 'results' field or entire JSON pretty printing
    if (data.results) {
      responseEl.textContent = JSON.stringify(data.results, null, 2);
    } else {
      responseEl.textContent = JSON.stringify(data, null, 2);
    }
  } catch (err) {
    responseEl.textContent = "Error: " + String(err);
  }
}

// Hook UI
micButton.addEventListener("click", () => {
  if (!recording) startRecording();
  else stopRecording();
});

sendTextBtn.addEventListener("click", sendTextQuery);

// allow enter key
textInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") sendTextQuery();
});

// adjust BACKEND_BASE if the frontend is being served separately
console.log("Frontend initialized. Backend base:", BACKEND_BASE);

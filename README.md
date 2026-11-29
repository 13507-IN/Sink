# ClipForge — Zero-LLM Video Studio

An automatic, **zero-LLM / zero-API-cost** video generation web service built with FastAPI, Pillow, NumPy, Windows offline TTS, and FFmpeg.

## How It Works (Zero Paid APIs)
1. **Deterministic Ingestion (`app/extractor.py`)**: Scrapes product pages (`BeautifulSoup`) or parses pasted README/bullet points using rule-based heuristics.
2. **Template Storyboard Planner (`app/planner.py`)**: Compiles structured product specs into a timed Storyboard IR (`hook` -> `showcase` -> `feature` cards -> `cta`). Built on a template registry so new video types (`listicle_short`, `changelog_reel`, etc.) can plug into the same renderer.
3. **Offline Audio Engine (`app/tts.py`)**:
   - Synthesizes voiceovers per scene using built-in Windows `System.Speech.Synthesis` (`SpeechSynthesizer`).
   - Generates royalty-free procedural chord & beat tracks in pure NumPy and ducks music automatically under speech.
4. **Motion-Graphics Renderer (`app/renderer.py`)**: Renders 30fps eased typography, rounded screenshot cards with Ken Burns zoom, burned-in captions, and scene transitions via Pillow/NumPy, piped directly to FFmpeg (`imageio-ffmpeg`) to output H.264/AAC `.mp4`.

## Run Locally
```powershell
cd "d:\My Code\Tech\video"
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```
Open `http://127.0.0.1:8000` in your browser.

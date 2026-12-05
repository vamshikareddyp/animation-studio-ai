import os
import re
import json
import time
import uuid
import math
import shutil
import subprocess
from pathlib import Path
from urllib.parse import quote

import cohere
import imageio.v2 as imageio
import imageio_ffmpeg
import numpy as np
import requests
import streamlit as st
from dotenv import load_dotenv
from gtts import gTTS
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from supabase import create_client

# Load local .env values before reading API credentials.
load_dotenv()

APP_DIR = Path(__file__).parent
OUTPUT_DIR = APP_DIR / "generated_videos"
IMAGE_DIR = APP_DIR / "generated_images"
OUTPUT_DIR.mkdir(exist_ok=True)
IMAGE_DIR.mkdir(exist_ok=True)

W, H, FPS = 960, 540, 12
MODEL_NAME = "command-a-plus-05-2026"
POLLINATIONS_IMAGE_MODEL = "zimage"

st.set_page_config(
    page_title="AnimationStudio AI",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
:root {
  --bg:#10182b; --panel:#1b2942; --panel2:#223653; --line:#405574;
  --muted:#c4d0e4; --cyan:#78e8ff; --violet:#b4a6ff; --white:#f7f9ff;
}
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; color:var(--white); }
.stApp { background:radial-gradient(ellipse at 10% 0%,#293b60 0%,#17243b 42%,#101827 100%); color:var(--white); }
[data-testid="stHeader"] { background:rgba(16,24,43,.94); }
[data-testid="stSidebar"] { background:linear-gradient(180deg,#1b2a45 0%,#142139 100%); border-right:1px solid #405574; }
[data-testid="stSidebar"] * { color:#edf4ff !important; }
[data-testid="stSidebar"] a { color:#86eaff !important; }
.block-container { max-width:1240px; padding-top:2rem; padding-bottom:3rem; }
h1,h2,h3,h4 { font-family:'Space Grotesk',sans-serif !important; color:#ffffff !important; }
p, li, label, [data-testid="stMarkdownContainer"] { color:#e6edf9; }
small, .small-muted, [data-testid="stCaptionContainer"] { color:#c1cde1 !important; }
.hero { padding:30px 34px; border:1px solid #52688c; border-radius:24px; background:linear-gradient(120deg,rgba(116,130,255,.25),rgba(65,207,230,.15)),#1b2a45; box-shadow:0 20px 60px #0005; margin-bottom:22px; }
.eyebrow { color:var(--cyan); letter-spacing:2px; font-size:12px; font-weight:700; text-transform:uppercase; }
.hero h1 { font-size:42px; line-height:1.12; margin:10px 0; }
.hero p { color:#e0e9f8; font-size:16px; max-width:760px; }
.panel { border:1px solid #405574; background:rgba(27,41,66,.94); padding:20px; border-radius:18px; }
.feature { border:1px solid #405574; border-radius:16px; padding:16px; background:linear-gradient(145deg,#263a59,#1b2a45); min-height:118px; }
.feature b { color:#fff; font-size:16px; }
.feature span { color:#d0dced; font-size:13px; }
/* Text fields and dropdowns — force readable colours on Streamlit/BaseWeb internals */
div[data-testid="stTextArea"] textarea,
div[data-testid="stTextInput"] input {
  background:#f7f9ff !important;
  color:#17243b !important;
  -webkit-text-fill-color:#17243b !important;
  border:1px solid #9aaecb !important;
  border-radius:12px !important;
}
div[data-testid="stTextArea"] textarea::placeholder,
div[data-testid="stTextInput"] input::placeholder {
  color:#687994 !important;
  -webkit-text-fill-color:#687994 !important;
  opacity:1 !important;
}

/* Streamlit selectbox uses BaseWeb nested elements; style the control and every text node. */
div[data-testid="stSelectbox"] [data-baseweb="select"] > div,
div[data-testid="stSelectbox"] [data-baseweb="select"] > div > div {
  background:#f7f9ff !important;
  border-color:#9aaecb !important;
  border-radius:10px !important;
}
div[data-testid="stSelectbox"] [data-baseweb="select"],
div[data-testid="stSelectbox"] [data-baseweb="select"] *,
div[data-testid="stSelectbox"] [data-baseweb="select"] input {
  color:#17243b !important;
  -webkit-text-fill-color:#17243b !important;
  opacity:1 !important;
}
div[data-testid="stSelectbox"] [role="listbox"],
div[data-testid="stSelectbox"] [role="option"],
div[data-testid="stSelectbox"] [role="option"] * {
  background:#f7f9ff !important;
  color:#17243b !important;
  -webkit-text-fill-color:#17243b !important;
}
[data-testid="stWidgetLabel"] p,
[data-testid="stWidgetLabel"] label {
  color:#f0f4ff !important;
  font-weight:600 !important;
}
[data-testid="stCheckbox"] label,
[data-testid="stCheckbox"] label *,
[data-testid="stRadio"] label,
[data-testid="stRadio"] label * {
  color:#f0f4ff !important;
  -webkit-text-fill-color:#f0f4ff !important;
  opacity:1 !important;
}

/* Buttons: readable in normal, hover and disabled/loading states. */
.stButton > button,
.stDownloadButton > button {
  border:0 !important;
  border-radius:12px !important;
  min-height:46px;
  font-weight:700 !important;
  color:#10182b !important;
  background:linear-gradient(90deg,#78e8ff,#b4a6ff) !important;
  opacity:1 !important;
}
.stButton > button *,
.stDownloadButton > button * {
  color:#10182b !important;
  -webkit-text-fill-color:#10182b !important;
  opacity:1 !important;
}
.stButton > button:hover,
.stDownloadButton > button:hover {
  filter:brightness(1.08);
}
.stButton > button:disabled,
.stDownloadButton > button:disabled {
  color:#26334b !important;
  background:linear-gradient(90deg,#a6eaf5,#c8bdf5) !important;
  opacity:1 !important;
  cursor:not-allowed;
}

/* Alerts (st.info / st.warning / st.error / st.success):
   use one light surface with dark text so theme colours cannot make text disappear. */
div[data-testid="stAlert"],
div[data-testid="stAlert"] > div,
div[data-testid="stAlert"] [data-testid="stAlertContent"],
div[data-testid="stAlert"] [data-testid="stMarkdownContainer"] {
  background:#eef3ff !important;
  border-color:#a9bddc !important;
  border-radius:14px !important;
}
div[data-testid="stAlert"],
div[data-testid="stAlert"] *,
div[data-testid="stAlert"] p,
div[data-testid="stAlert"] span,
div[data-testid="stAlert"] svg,
div[data-testid="stAlert"] [data-testid="stMarkdownContainer"] * {
  color:#17243b !important;
  -webkit-text-fill-color:#17243b !important;
  opacity:1 !important;
}

/* Status, progress and history surfaces */
div[data-testid="stStatusWidget"] {
  background:#1b2942 !important;
  color:#f7f9ff !important;
  border:1px solid #52688c !important;
  border-radius:14px !important;
}
div[data-testid="stStatusWidget"] * {
  color:#f7f9ff !important;
  -webkit-text-fill-color:#f7f9ff !important;
}
div[data-testid="stProgress"] > div > div {
  background:linear-gradient(90deg,#78e8ff,#b4a6ff) !important;
}
div[data-testid="stVideo"] {
  border:1px solid #52688c;
  border-radius:16px;
  overflow:hidden;
  background:#080d18;
  padding:6px;
}
[data-testid="stExpander"] {
  border:1px solid #405574;
  border-radius:12px;
  background:rgba(27,41,66,.55);
}
[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary * {
  color:#f7f9ff !important;
  -webkit-text-fill-color:#f7f9ff !important;
}
hr { border-color:#405574; }
</style>
""", unsafe_allow_html=True)

def get_secret(name):
    try:
        value = st.secrets.get(name, "")
        if value:
            return str(value).strip()
    except Exception:
        pass
    return os.getenv(name, "").strip()


load_dotenv()

@st.cache_resource
def get_supabase_client():
    supabase_url = get_secret("SUPABASE_URL")
    supabase_key = get_secret("SUPABASE_KEY")

    if not supabase_url or not supabase_key:
        return None
    if not supabase_url.startswith(("https://", "http://")):
        raise ValueError(
            "SUPABASE_URL must be the full Project URL beginning with https://"
        )

    return create_client(supabase_url.rstrip("/"), supabase_key)
def save_animation_to_supabase(prompt, storyboard, video_path):
    """Save animation metadata. The video itself remains in local app storage."""
    client = get_supabase_client()
    if client is None:
        return False, "Supabase credentials are not configured."
    record = {
        "prompt": prompt,
        "storyboard": storyboard,
        "video_path": Path(video_path).name,
        "status": "completed",
    }
    client.table("animations").insert(record).execute()
    return True, "Animation details saved to Supabase."


def get_animation_history(limit=10):
    """Fetch recent animation metadata from Supabase."""
    client = get_supabase_client()
    if client is None:
        return []
    response = (
        client.table("animations")
        .select("id, prompt, video_path, status, created_at")
        .order("created_at", desc=True)
        .limit(limit)
        .execute()
    )
    return response.data or []


def get_font(size, bold=False):
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()

def extract_cohere_text(response):
    parts = []
    for item in getattr(response.message, "content", []) or []:
        if getattr(item, "type", None) == "text":
            value = getattr(item, "text", None)
            if value:
                parts.append(value)
    if not parts:
        raise RuntimeError("Cohere returned no text content. Try again or inspect the Cohere model/key.")
    return "\n".join(parts).strip()

def generate_storyboard(topic, style, duration, language, cohere_key):
    client = cohere.ClientV2(api_key=cohere_key)
    prompt = f"""
Create a storyboard for an animated explainer video.
Topic: {topic}
Visual style: {style}
Duration: {duration} seconds
Narration language: {language}

Return only valid JSON, no markdown fences, in this structure:
{{
 "title": "short title",
 "description": "one sentence",
 "scenes": [
  {{
   "heading": "short scene heading",
   "narration": "2 short spoken sentences",
   "visual": "specific visual scene description"
  }}
 ]
}}
Create exactly 5 scenes. Make every scene visually distinct and keep the narration suitable for the duration.
"""
    response = client.chat(
    model=MODEL_NAME,
    messages=[{"role": "user", "content": prompt}],
    thinking={"type": "enabled"}
)
    raw = extract_cohere_text(response)
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.I)
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end < start:
        raise ValueError("Cohere did not return valid JSON. Try a shorter topic.")
    data = json.loads(raw[start:end + 1])
    scenes = data.get("scenes", [])
    if len(scenes) != 5:
        raise ValueError(f"Expected 5 scenes, but received {len(scenes)}.")
    for scene in scenes:
        for key in ("heading", "narration", "visual"):
            if not scene.get(key):
                raise ValueError(f"A scene is missing its {key} field.")
    return data

def generate_scene_image(description, style, index, pollinations_key):
    prompt = (
        f"{style} animation frame, widescreen 16:9 composition, polished high quality "
        f"2D animated educational illustration, visually rich scene, clear main subject, "
        f"beautiful lighting, coherent color palette. Scene: {description}. "
        "No words, no letters, no captions, no watermark."
    )
    url = "https://gen.pollinations.ai/image/" + quote(prompt, safe="")
    params = {"model": POLLINATIONS_IMAGE_MODEL, "width": 1024, "height": 576}
    headers = {"Authorization": f"Bearer {pollinations_key}"}
    response = requests.get(url, params=params, headers=headers, timeout=180)
    if response.status_code != 200:
        detail = response.text[:500]
        raise RuntimeError(f"Image service returned HTTP {response.status_code}: {detail}")
    content_type = response.headers.get("content-type", "")
    if "image" not in content_type:
        raise RuntimeError("Image service did not return an image. Check the image API key and model access.")
    path = IMAGE_DIR / f"{uuid.uuid4().hex}_{index}.jpg"
    with open(path, "wb") as file:
        file.write(response.content)
    # Validate the downloaded image before using it.
    with Image.open(path) as im:
        im.verify()
    return path

def fit_cover(image, width, height, zoom=1.0, pan=0.0):
    image = image.convert("RGB")
    target_ratio = width / height
    ratio = image.width / image.height
    if ratio > target_ratio:
        new_h = int(height * zoom)
        new_w = int(new_h * ratio)
    else:
        new_w = int(width * zoom)
        new_h = int(new_w / ratio)
    image = image.resize((new_w, new_h), Image.Resampling.LANCZOS)
    max_x = max(0, new_w - width)
    max_y = max(0, new_h - height)
    left = int(max_x * (0.5 + 0.25 * pan))
    top = max_y // 2
    return image.crop((left, top, left + width, top + height))

def draw_caption(frame, heading, narration, scene_no, total):
    overlay = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    # dark translucent lower panel
    draw.rounded_rectangle((28, 382, W-28, H-24), radius=22, fill=(5, 10, 24, 205), outline=(150, 160, 255, 90), width=2)
    draw.text((55, 402), heading[:70], font=get_font(27, True), fill=(255,255,255,255))
    # wrap narration to two lines
    words = narration.split()
    lines, line = [], ""
    font = get_font(19)
    for word in words:
        test = (line + " " + word).strip()
        if draw.textbbox((0,0), test, font=font)[2] <= W-110:
            line = test
        else:
            lines.append(line); line = word
    if line: lines.append(line)
    for i, txt in enumerate(lines[:2]):
        draw.text((56, 444 + i*25), txt, font=font, fill=(225,232,247,255))
    # scene progress
    draw.rounded_rectangle((55, H-43, W-55, H-36), radius=4, fill=(90,100,130,180))
    bar_w = int((W-110) * (scene_no / total))
    draw.rounded_rectangle((55, H-43, 55+bar_w, H-36), radius=4, fill=(102,224,255,255))
    return Image.alpha_composite(frame.convert("RGBA"), overlay).convert("RGB")

def make_music(path, duration):
    sample_rate = 22050
    count = int(sample_rate * duration)
    t = np.arange(count, dtype=np.float32) / sample_rate
    # Original gentle instrumental-style synthesized pad; no copyrighted recording.
    signal = (
        0.10*np.sin(2*np.pi*220*t) +
        0.07*np.sin(2*np.pi*277.18*t) +
        0.06*np.sin(2*np.pi*329.63*t) +
        0.035*np.sin(2*np.pi*440*t)
    )
    # Soft pulsing envelope and fade in/out.
    pulse = 0.72 + 0.28*np.sin(2*np.pi*0.22*t)
    fade = np.minimum(1, t/1.5) * np.minimum(1, (duration-t)/2.0)
    signal = np.clip(signal * pulse * np.maximum(0, fade), -0.8, 0.8)
    audio = (signal * 32767).astype(np.int16)
    import wave
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(audio.tobytes())

def make_narration(scenes, language, output_path):
    lang_code = "hi" if language == "Hindi" else "en"
    temp_files = []
    for i, scene in enumerate(scenes):
        path = OUTPUT_DIR / f"voice_{uuid.uuid4().hex}_{i}.mp3"
        gTTS(text=scene["narration"], lang=lang_code, slow=False).save(str(path))
        temp_files.append(path)
    list_file = OUTPUT_DIR / f"concat_{uuid.uuid4().hex}.txt"
    with open(list_file, "w", encoding="utf-8") as f:
        for path in temp_files:
            f.write("file '" + str(path.resolve()).replace("\\", "/").replace("'", "'\\''") + "'\n")
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    command = [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(list_file), "-c:a", "libmp3lame", str(output_path)]
    result = subprocess.run(command, capture_output=True, text=True)
    for p in temp_files:
        p.unlink(missing_ok=True)
    list_file.unlink(missing_ok=True)
    if result.returncode != 0:
        raise RuntimeError("Could not combine narration audio: " + result.stderr[-900:])
    return output_path

def render_video(storyboard, image_paths, duration, language, add_voice, add_music, progress_callback=None):
    output_path = OUTPUT_DIR / f"animation_{uuid.uuid4().hex}.mp4"
    total_frames = duration * FPS
    frames_per_scene = total_frames // len(storyboard["scenes"])
    writer = imageio.get_writer(
        str(output_path), fps=FPS, codec="libx264",
        macro_block_size=16, pixelformat="yuv420p",
        ffmpeg_params=["-movflags", "+faststart"]
    )
    try:
        for scene_index, (scene, image_path) in enumerate(zip(storyboard["scenes"], image_paths)):
            source = Image.open(image_path).convert("RGB")
            for frame_index in range(frames_per_scene):
                progress = frame_index / max(1, frames_per_scene-1)
                zoom = 1.0 + 0.08 * progress
                pan = (scene_index % 2 * 2 - 1) * progress
                frame = fit_cover(source, W, H, zoom=zoom, pan=pan)
                # Gentle fade at the beginning of each scene.
                if frame_index < 8:
                    previous = np.zeros((H, W, 3), dtype=np.uint8) if scene_index == 0 else np.asarray(fit_cover(Image.open(image_paths[scene_index-1]), W, H))
                    alpha = frame_index / 7
                    frame = Image.blend(Image.fromarray(previous), frame, alpha)
                frame = draw_caption(frame, scene["heading"], scene["narration"], scene_index+1, len(storyboard["scenes"]))
                writer.append_data(np.asarray(frame))
            if progress_callback:
                progress_callback((scene_index+1)/len(storyboard["scenes"]))
    finally:
        writer.close()

    audio_inputs = []
    temp_audio = []
    if add_voice:
        voice_path = OUTPUT_DIR / f"narration_{uuid.uuid4().hex}.mp3"
        make_narration(storyboard["scenes"], language, voice_path)
        audio_inputs.append(voice_path); temp_audio.append(voice_path)
    if add_music:
        music_path = OUTPUT_DIR / f"music_{uuid.uuid4().hex}.wav"
        make_music(music_path, duration)
        audio_inputs.append(music_path); temp_audio.append(music_path)

    if audio_inputs:
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        command = [ffmpeg, "-y", "-i", str(output_path)]
        for audio in audio_inputs:
            command += ["-i", str(audio)]
        if len(audio_inputs) == 2:
            filter_arg = "[1:a]volume=1.0[voice];[2:a]volume=0.16[music];[voice][music]amix=inputs=2:duration=longest:dropout_transition=2[aout]"
        else:
            filter_arg = "[1:a]volume=1.0[aout]"
        final_path = output_path.with_name(output_path.stem + "_final.mp4")
        command += ["-filter_complex", filter_arg, "-map", "0:v:0", "-map", "[aout]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", str(final_path)]
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError("Audio/video merging failed: " + result.stderr[-1000:])
        output_path.unlink(missing_ok=True)
        output_path = final_path
    for p in temp_audio:
        p.unlink(missing_ok=True)
    return output_path

# Sidebar
with st.sidebar:
    st.markdown("## 🎨 AnimationStudio AI")
    st.caption("Your AI-powered animation workspace")
    st.markdown("---")
    st.markdown("### ✨ Studio features")
    st.markdown("🧠 AI storyboard generation")
    st.markdown("🖼️ Unique AI scene illustrations")
    st.markdown("🎙️ Voice narration")
    st.markdown("🎵 Original background music")
    st.markdown("🎞️ Motion and transitions")
    st.markdown("📥 MP4 export")
    st.markdown("---")
    st.markdown("### 🔐 API setup")
    st.caption("API keys are read on the server from .env or Streamlit secrets. Never paste them into public code.")
    st.markdown("[Get Cohere API key](https://dashboard.cohere.com/api-keys)")
    st.markdown("[Get Pollinations API key](https://enter.pollinations.ai/keys)")
    st.markdown("---")
    st.caption("Built with Python, Streamlit, Cohere, Pollinations, Pillow and FFmpeg.")

st.markdown("""
<div class="hero">
  <div class="eyebrow">CREATE • ANIMATE • SHARE</div>
  <h1>Turn your ideas into animated stories. ✨</h1>
  <p>Generate a storyboard, create a different AI illustration for every scene, add narration and music, then export your video.</p>
</div>
""", unsafe_allow_html=True)

f1, f2, f3 = st.columns(3)
with f1: st.markdown('<div class="feature">🧠 <b>AI storyboard</b><br><span>Turn a simple topic into five scenes.</span></div>', unsafe_allow_html=True)
with f2: st.markdown('<div class="feature">🖼️ <b>Scene illustrations</b><br><span>Generate unique visuals for each scene.</span></div>', unsafe_allow_html=True)
with f3: st.markdown('<div class="feature">🎙️ <b>Video with sound</b><br><span>Add spoken narration and original music.</span></div>', unsafe_allow_html=True)

st.markdown("## 🎬 Create a new animation")
with st.container(border=True):
    topic = st.text_area("What should your video be about?", placeholder="Example: Explain the importance of saving water", height=100)
    c1, c2 = st.columns(2)
    with c1:
        style = st.selectbox("Visual style", ["Colorful 2D cartoon", "Storybook illustration", "Educational infographic", "Cinematic 3D animation"])
        language = st.selectbox("Narration language", ["English", "Hindi"])
        duration = st.select_slider("Video duration", options=[15, 20, 25, 30], value=20, format_func=lambda x: f"{x} seconds")
    with c2:
        add_voice = st.checkbox("Include spoken narration", value=True)
        add_music = st.checkbox("Include background music", value=True)
        st.info("Each video uses five AI-generated scene images. Image generation may take a few minutes and may consume API credits.")
    generate = st.button("✨ Generate my animated video", use_container_width=True)

if generate:
    cohere_key = get_secret("COHERE_API_KEY")
    pollinations_key = get_secret("POLLINATIONS_API_KEY")
    if not topic.strip():
        st.warning("Please enter a topic first.")
    elif not cohere_key:
        st.error("Cohere API key is missing. Add COHERE_API_KEY to your .env file.")
    elif not pollinations_key:
        st.error("Pollinations API key is missing. Add POLLINATIONS_API_KEY to your .env file. Get a server-side secret key from the link in the sidebar.")
    else:
        try:
            status = st.status("Preparing your animation...", expanded=True)
            status.write("1/3 · Asking Cohere to create your storyboard")
            storyboard = generate_storyboard(topic.strip(), style, duration, language, cohere_key)
            st.session_state["last_storyboard"] = storyboard
            status.write("2/3 · Generating five unique scene illustrations")
            image_paths = []
            progress = st.progress(0)
            for i, scene in enumerate(storyboard["scenes"]):
                status.write(f"Creating illustration {i+1} of 5: {scene['heading']}")
                image_paths.append(generate_scene_image(scene["visual"], style, i+1, pollinations_key))
                progress.progress((i+1)/5)
            status.write("3/3 · Rendering animation and adding audio")
            video_progress = st.progress(0)
            output = render_video(storyboard, image_paths, duration, language, add_voice, add_music, video_progress.progress)
            status.update(label="Your animation is ready!", state="complete", expanded=False)
            st.session_state["last_video"] = str(output)
            st.session_state["last_images"] = [str(p) for p in image_paths]
            st.session_state["last_storyboard"] = storyboard

            # Save the prompt and storyboard metadata after video generation.
            try:
                saved, message = save_animation_to_supabase(
                    topic.strip(), storyboard, output
                )
                if saved:
                    st.success(message)
                else:
                    st.warning(message)
            except Exception as db_error:
                st.warning(
                    "Your video was generated, but its details could not be "
                    f"saved to Supabase: {type(db_error).__name__}: {db_error}"
                )
        except Exception as error:
            st.error("The animation could not be completed.")
            with st.expander("Technical error details", expanded=True):
                st.code(f"{type(error).__name__}: {error}")
            st.info("Check that both API keys are valid and that your image-generation account has an available budget.")

if st.session_state.get("last_storyboard"):
    storyboard = st.session_state["last_storyboard"]
    st.markdown("---")
    st.markdown("## 🗂️ Your storyboard")
    st.subheader(storyboard.get("title", "Your animation"))
    st.write(storyboard.get("description", ""))
    image_paths = st.session_state.get("last_images", [])
    if image_paths:
        cols = st.columns(5)
        for i, scene in enumerate(storyboard["scenes"]):
            with cols[i]:
                if i < len(image_paths) and Path(image_paths[i]).exists():
                    st.image(image_paths[i], use_container_width=True)
                st.caption(f"Scene {i+1}: {scene['heading']}")
                with st.expander("Narration"):
                    st.write(scene["narration"])
    video_path = st.session_state.get("last_video")
    if video_path and Path(video_path).exists():
        st.markdown("## ▶️ Video preview")
        st.video(video_path)
        with open(video_path, "rb") as file:
            st.download_button("⬇️ Download your MP4 video", data=file, file_name="AnimationStudio_AI.mp4", mime="video/mp4", use_container_width=True)

st.markdown("---")
st.markdown("## 🗃️ Recent animation history")
try:
    history = get_animation_history()
    if history:
        for item in history:
            created = item.get("created_at", "Date unavailable")
            with st.expander(f"Animation #{item.get('id')} · {created}"):
                st.write("**Prompt:**", item.get("prompt", ""))
                st.write("**Status:**", item.get("status", ""))
                st.write("**Video file:**", item.get("video_path", ""))
    elif get_secret("SUPABASE_URL") and get_secret("SUPABASE_KEY"):
        st.caption("No animation records have been saved yet.")
    else:
        st.caption("Add SUPABASE_URL and SUPABASE_KEY to your local .env file or Streamlit secrets to enable history.")
except Exception as history_error:
    st.warning(
        "Could not load animation history from Supabase. "
        f"{type(history_error).__name__}: {history_error}"
    )

st.markdown("---")
st.markdown('<p class="small-muted" style="text-align:center">AnimationStudio AI · A student project exploring generative AI, storytelling and multimedia creation.</p>', unsafe_allow_html=True)

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════════╗
║  S.H.I.V.A  OMEGA  v16.0  ◈  YEAR 5020  ◈  DESKTOP EDITION     ║
║  Synthetic Hyper-Intelligence Virtual Architect                  ║
║                                                                  ║
║  WHAT'S NEW v16.0:                                               ║
║  ✅ Image Generation FIXED  (3 providers + auto-fallback)        ║
║  ✅ File / Image / Video PROCESSING  → returns edited file       ║
║  ✅ Code always opens in Notepad (Windows)                       ║
║  ✅ Save any AI response as DOCX or PDF in one click             ║
║  ✅ Image editing: resize, crop, rotate, filters, brightness     ║
║  ✅ DOCX/PDF: summarize, translate, fix grammar, rewrite         ║
║  ✅ Video: info, extract audio, thumbnail (needs ffmpeg)         ║
║  ✅ Code files: explain, fix bugs, optimize, add comments        ║
║  ✅ 📎 Attach button in input bar  │  F4 shortcut                ║
║                                                                  ║
║  pip install requests psutil pillow python-docx reportlab        ║
║  python shiva_omega_v16.py                                       ║
╚══════════════════════════════════════════════════════════════════╝
"""
import tkinter as tk
from tkinter import scrolledtext, messagebox, simpledialog, ttk, filedialog
import threading, time, datetime, os, sys, subprocess, webbrowser
import platform, json, re, math, random, queue, shutil, urllib.parse
import socket, hashlib, base64, traceback, sqlite3, secrets, string
import importlib, io, textwrap, calendar, mimetypes
from pathlib import Path

# ══════════════════════════════════════════════════════════════
#  SAFE IMPORTS
# ══════════════════════════════════════════════════════════════
def _try(mod):
    try: return importlib.import_module(mod), True
    except: return None, False

_, REQ_OK  = _try("requests")
_, PSU_OK  = _try("psutil")
_, PIL_OK  = _try("PIL")
_, DOCX_OK = _try("docx")
_, PDF_OK  = _try("reportlab")

if REQ_OK: import requests
if PSU_OK: import psutil
if PIL_OK:
    try:
        from PIL import Image, ImageTk, ImageDraw, ImageFilter, ImageEnhance, ImageGrab
        PIL_OK = True
    except: PIL_OK = False
if DOCX_OK:
    try:
        from docx import Document as DocxDocument
        from docx.shared import Pt
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        DOCX_OK = True
    except: DOCX_OK = False

# ══════════════════════════════════════════════════════════════
#  VOICE ENGINE
# ══════════════════════════════════════════════════════════════
_, TTS_OK = _try("pyttsx3")
_, STT_OK = _try("speech_recognition")
if TTS_OK: import pyttsx3
if STT_OK: import speech_recognition as sr

_tts_engine = None
_tts_lock   = threading.Lock()
_voice_on   = True
_tts_queue  = queue.Queue()

HINDI_SUB = [
    (r"\bthe\b","deh"),(r"\bthat\b","dat"),(r"\bthis\b","dis"),
    (r"\bwith\b","wid"),(r"\bwhat\b","vot"),(r"\bwhere\b","vere"),
    (r"\bwhen\b","ven"),(r"\bwhy\b","vai"),(r"\bwill\b","vill"),
]

def _hindi_transform(text):
    text = re.sub(r"[^\x00-\x7F]", "", text)
    text = re.sub(r"\[.*?\]", "", text)
    text = re.sub(r"http\S+", "link", text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > 400: text = text[:400] + "..."
    for pat, rep in HINDI_SUB:
        text = re.sub(pat, rep, text, flags=re.IGNORECASE)
    return text

def _init_tts():
    global _tts_engine
    if not TTS_OK: return
    try:
        engine = pyttsx3.init()
        voices = engine.getProperty("voices")
        chosen = None
        for v in voices:
            if "zira" in v.name.lower() or "heera" in v.name.lower():
                chosen = v; break
        if not chosen and voices: chosen = voices[0]
        if chosen: engine.setProperty("voice", chosen.id)
        engine.setProperty("rate", 130)
        engine.setProperty("volume", 0.95)
        _tts_engine = engine
    except: pass

def _tts_worker():
    _init_tts()
    while True:
        text = _tts_queue.get()
        if text is None: break
        if not _voice_on: continue
        if not _tts_engine: continue
        try:
            with _tts_lock:
                clean = _hindi_transform(text)
                if clean.strip():
                    _tts_engine.say(clean)
                    _tts_engine.runAndWait()
        except: pass
        finally: _tts_queue.task_done()

def speak(text):
    if TTS_OK and _voice_on:
        while not _tts_queue.empty():
            try: _tts_queue.get_nowait()
            except: break
        _tts_queue.put(str(text))

def stop_speaking():
    global _tts_engine
    if _tts_engine:
        try:
            with _tts_lock: _tts_engine.stop()
        except: pass

if TTS_OK:
    _tts_thread = threading.Thread(target=_tts_worker, daemon=True)
    _tts_thread.start()

def listen_once(callback, timeout=6):
    if not STT_OK: callback(None); return
    def _run():
        try:
            r = sr.Recognizer()
            r.energy_threshold = 300; r.dynamic_energy_threshold = True; r.pause_threshold = 0.8
            with sr.Microphone() as source:
                r.adjust_for_ambient_noise(source, duration=0.4)
                audio = r.listen(source, timeout=timeout, phrase_time_limit=10)
            text = r.recognize_google(audio, language="en-IN")
            callback(text.strip())
        except sr.WaitTimeoutError: callback(None)
        except sr.UnknownValueError: callback("")
        except: callback(None)
    threading.Thread(target=_run, daemon=True).start()

# ══════════════════════════════════════════════════════════════
#  THEMES
# ══════════════════════════════════════════════════════════════
THEMES = {
    "OMEGA":  dict(bg="#00000d",panel="#04040e",surface="#06061a",surface2="#0a0a24",
        border="#1a0a60",border2="#3a0a90",accent="#b44aff",accent2="#00f7ff",
        accent3="#ff2d78",accent4="#ffb700",accent5="#39ff14",
        text="#9d7fc9",textdim="#2a1650",textmid="#5c3d8f",texthi="#f0e6ff",
        warn="#ff6a00",danger="#ff002b",green="#39ff14",gold="#ffb700",glow="#00000a"),
    "NEON":   dict(bg="#000a00",panel="#001500",surface="#002000",surface2="#002800",
        border="#004a10",border2="#008a20",accent="#00ff41",accent2="#00ffcc",
        accent3="#ff00ff",accent4="#ffff00",accent5="#ff6600",
        text="#00cc33",textdim="#004010",textmid="#008822",texthi="#ccffdd",
        warn="#ffaa00",danger="#ff0033",green="#00ff41",gold="#ffdd00",glow="#000500"),
    "HOLO":   dict(bg="#040010",panel="#080020",surface="#0c0030",surface2="#100040",
        border="#2000a0",border2="#4000ff",accent="#4080ff",accent2="#80c0ff",
        accent3="#ff80c0",accent4="#80ffff",accent5="#80ff80",
        text="#6080c0",textdim="#200060",textmid="#4060a0",texthi="#c0e0ff",
        warn="#ffa040",danger="#ff4060",green="#80ff80",gold="#ffd060",glow="#020008"),
    "DARK":   dict(bg="#0d0d0d",panel="#1a1a1a",surface="#222222",surface2="#2a2a2a",
        border="#333333",border2="#444444",accent="#e06c75",accent2="#61afef",
        accent3="#c678dd",accent4="#e5c07b",accent5="#98c379",
        text="#abb2bf",textdim="#3e4452",textmid="#5c6370",texthi="#ffffff",
        warn="#d19a66",danger="#e06c75",green="#98c379",gold="#e5c07b",glow="#080808"),
    "MATRIX": dict(bg="#000500",panel="#001000",surface="#001500",surface2="#002000",
        border="#003800",border2="#005500",accent="#00ff00",accent2="#00dd00",
        accent3="#44ff44",accent4="#88ff00",accent5="#00ffaa",
        text="#00cc00",textdim="#003300",textmid="#006600",texthi="#ccffcc",
        warn="#aaff00",danger="#ff4400",green="#00ff00",gold="#aaff00",glow="#000200"),
    "CYBER":  dict(bg="#0a0014",panel="#110022",surface="#180030",surface2="#200040",
        border="#4a0080",border2="#7a00cc",accent="#ff00ff",accent2="#00ffff",
        accent3="#ff4400",accent4="#ffdd00",accent5="#00ff88",
        text="#cc44ff",textdim="#330055",textmid="#660099",texthi="#ffccff",
        warn="#ff8800",danger="#ff0044",green="#00ff88",gold="#ffdd00",glow="#050010"),
    "SUNSET": dict(bg="#0d0608",panel="#1a0a10",surface="#220d16",surface2="#2a1020",
        border="#6a1530",border2="#aa2050",accent="#ff6b6b",accent2="#ffa07a",
        accent3="#ff1493",accent4="#ffd700",accent5="#7fff00",
        text="#d4888a",textdim="#3a1520",textmid="#7a3040",texthi="#ffe0e0",
        warn="#ff8c00",danger="#dc143c",green="#7fff00",gold="#ffd700",glow="#080305"),
}
C = THEMES["OMEGA"].copy()
ACTIVE_THEME = "OMEGA"

def apply_theme(name):
    global C, ACTIVE_THEME
    if name in THEMES:
        ACTIVE_THEME = name; C.update(THEMES[name])

# ══════════════════════════════════════════════════════════════
#  PLATFORM
# ══════════════════════════════════════════════════════════════
_WIN = platform.system() == "Windows"
_MAC = platform.system() == "Darwin"
_LIN = platform.system() == "Linux"

# ══════════════════════════════════════════════════════════════
#  DATABASE
# ══════════════════════════════════════════════════════════════
DB_PATH = Path.home() / ".shiva_omega_v16.db"

def init_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS settings    (key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE IF NOT EXISTS notes       (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, content TEXT, category TEXT DEFAULT 'general', pinned INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS diary       (id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT, content TEXT, mood TEXT DEFAULT 'neutral');
        CREATE TABLE IF NOT EXISTS flashcards  (id INTEGER PRIMARY KEY AUTOINCREMENT, front TEXT, back TEXT, reviews INTEGER DEFAULT 0, due TEXT, correct INTEGER DEFAULT 0, wrong INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS vault       (id INTEGER PRIMARY KEY AUTOINCREMENT, label TEXT UNIQUE, encrypted TEXT, ts TEXT);
        CREATE TABLE IF NOT EXISTS cmd_log     (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, cmd TEXT, response TEXT, duration_ms INTEGER);
        CREATE TABLE IF NOT EXISTS conversations(id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, role TEXT, content TEXT);
        CREATE TABLE IF NOT EXISTS reminders   (id INTEGER PRIMARY KEY AUTOINCREMENT, dt TEXT, message TEXT, done INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS todos       (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, content TEXT, done INTEGER DEFAULT 0, priority INTEGER DEFAULT 1);
        CREATE TABLE IF NOT EXISTS file_ops    (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, filename TEXT, action TEXT, output_path TEXT);
        CREATE TABLE IF NOT EXISTS contacts    (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE COLLATE NOCASE, phone TEXT DEFAULT '', email TEXT DEFAULT '', whatsapp TEXT DEFAULT '', telegram TEXT DEFAULT '', notes TEXT DEFAULT '', ts TEXT);
    """)
    conn.commit(); conn.close()

init_db()

def db_exec(sql, params=()):
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    c = conn.execute(sql, params)
    conn.commit(); rows = c.fetchall(); conn.close()
    return rows

def db_run(sql, params=()):
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute(sql, params); conn.commit(); conn.close()

def db_get(key, default=""):
    r = db_exec("SELECT value FROM settings WHERE key=?", (key,))
    return r[0]["value"] if r else default

def db_set(key, val):
    db_run("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (key, str(val)))

# ══════════════════════════════════════════════════════════════
#  AI ENGINE
# ══════════════════════════════════════════════════════════════
_ai_history  = []
_ai_lock     = threading.Lock()
_ai_calls    = 0
_ai_provider = "None"

SYSTEM = ("You are SHIVA OMEGA v16.0 — the most advanced AI desktop assistant (Year 5020). "
          "Be precise, confident, helpful. Never say 'as an AI'. You ARE OMEGA. "
          "Answer concisely first. For math show steps. For code use Python unless told otherwise. "
          "Format nicely with sections when long. Be witty when appropriate.")

def _env_key(name):
    v = os.environ.get(name, "").strip().strip('"').strip("'")
    if not v: v = db_get(name.lower(), "").strip().strip('"').strip("'")
    return v

def call_claude(query):
    global _ai_calls, _ai_provider
    key = _env_key("ANTHROPIC_API_KEY")
    if not key or not REQ_OK: return None
    with _ai_lock: hist = list(_ai_history[-14:])
    msgs = []
    for h in hist:
        msgs.append({"role":"user","content":h["u"]})
        msgs.append({"role":"assistant","content":h["a"]})
    msgs.append({"role":"user","content":query})
    try:
        r = requests.post("https://api.anthropic.com/v1/messages",
            json={"model":"claude-sonnet-4-5-20251022","max_tokens":2000,"system":SYSTEM,"messages":msgs},
            headers={"Content-Type":"application/json","x-api-key":key,"anthropic-version":"2023-06-01"},
            timeout=45)
        data = r.json()
        if r.status_code == 200:
            text = data["content"][0]["text"].strip()
            with _ai_lock:
                _ai_history.append({"u":query,"a":text})
                if len(_ai_history) > 50: _ai_history[:] = _ai_history[-50:]
            _ai_calls += 1; _ai_provider = "Claude"
            db_run("INSERT INTO conversations(ts,role,content) VALUES(?,?,?)",(datetime.datetime.now().isoformat(),"user",query))
            db_run("INSERT INTO conversations(ts,role,content) VALUES(?,?,?)",(datetime.datetime.now().isoformat(),"ai",text[:800]))
            return text
        elif r.status_code == 401: return f"❌ Anthropic Auth Error. Key: {key[:8]}..."
        elif r.status_code == 429: return f"❌ Rate Limit: {data.get('error',{}).get('message','')}"
        else: return f"❌ Anthropic {r.status_code}: {data.get('error',{}).get('message',str(data)[:200])}"
    except requests.exceptions.ConnectionError: return "❌ Cannot reach Anthropic."
    except requests.exceptions.Timeout: return "❌ Anthropic timed out."
    except Exception as e: return f"❌ Anthropic: {e}"

def call_gemini(query):
    global _ai_calls, _ai_provider
    key = _env_key("GEMINI_API_KEY")
    if not REQ_OK or not key: return None
    with _ai_lock: hist = list(_ai_history[-14:])
    contents = []
    for h in hist:
        contents.append({"role":"user","parts":[{"text":h["u"]}]})
        contents.append({"role":"model","parts":[{"text":h["a"]}]})
    contents.append({"role":"user","parts":[{"text":SYSTEM+"\n\n"+query}]})
    for model in ["gemini-1.5-flash","gemini-1.5-pro","gemini-pro"]:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
            r = requests.post(url, json={"contents":contents,"generationConfig":{"maxOutputTokens":2000}},
                headers={"Content-Type":"application/json"}, timeout=30)
            data = r.json()
            if r.status_code == 200:
                try: text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                except: continue
                if text:
                    with _ai_lock:
                        _ai_history.append({"u":query,"a":text})
                        if len(_ai_history) > 50: _ai_history[:] = _ai_history[-50:]
                    _ai_calls += 1; _ai_provider = f"Gemini/{model.split('-')[1]}"
                    return text
            elif r.status_code == 404: continue
        except: continue
    return None

def call_ollama(query):
    global _ai_calls, _ai_provider
    if not REQ_OK: return None
    host  = (_env_key("OLLAMA_HOST") or "http://localhost:11434").rstrip("/")
    model = _env_key("OLLAMA_MODEL") or "llama3"
    with _ai_lock: hist = list(_ai_history[-14:])
    msgs = [{"role":"system","content":SYSTEM}]
    for h in hist:
        msgs.append({"role":"user","content":h["u"]})
        msgs.append({"role":"assistant","content":h["a"]})
    msgs.append({"role":"user","content":query})
    try:
        r = requests.post(f"{host}/api/chat",json={"model":model,"messages":msgs,"stream":False},timeout=60)
        if r.status_code == 200:
            data = r.json()
            text = (data.get("message",{}).get("content","") or data.get("response","")).strip()
            if text:
                with _ai_lock:
                    _ai_history.append({"u":query,"a":text})
                    if len(_ai_history) > 50: _ai_history[:] = _ai_history[-50:]
                _ai_calls += 1; _ai_provider = f"Ollama/{model}"
                return text
        return f"Ollama error {r.status_code}"
    except requests.exceptions.ConnectionError: return f"Ollama not running at {host}"
    except Exception as e: return f"Ollama: {e}"

def _ollama_running():
    host = (_env_key("OLLAMA_HOST") or "http://localhost:11434").rstrip("/")
    try: return requests.get(f"{host}/api/tags",timeout=3).status_code == 200
    except: return False

def ask_ai(query): return call_claude(query) or call_gemini(query) or call_ollama(query)
def has_ai(): return bool(_env_key("ANTHROPIC_API_KEY") or _env_key("GEMINI_API_KEY") or _ollama_running())

# ══════════════════════════════════════════════════════════════
#  FILE OPENER HELPER — code always → Notepad on Windows
# ══════════════════════════════════════════════════════════════
CODE_EXTS = {'.py','.js','.html','.css','.java','.cpp','.c','.ts','.sh','.bat','.sql','.txt','.json','.xml','.yaml','.yml','.md','.rb','.go','.rs'}

def _open_file(path):
    ext = Path(path).suffix.lower()
    try:
        if _WIN:
            if ext in CODE_EXTS:
                subprocess.Popen(['notepad.exe', path])   # ALWAYS Notepad for code
            else:
                os.startfile(path)
        elif _MAC:
            if ext in CODE_EXTS:
                subprocess.Popen(['open', '-e', path])    # TextEdit on Mac
            else:
                subprocess.Popen(['open', path])
        else:
            for ed in ['gedit','code','mousepad','kate','xed','nano']:
                if shutil.which(ed):
                    subprocess.Popen([ed, path]); return
            subprocess.Popen(['xdg-open', path])
    except: pass

# ══════════════════════════════════════════════════════════════
#  IMAGE GENERATION — FIXED v2 (3 providers + fallback)
# ══════════════════════════════════════════════════════════════
def generate_image(prompt):
    if not REQ_OK:
        return "❌ pip install requests to enable image generation", None

    enhanced = prompt
    if "detailed" not in prompt.lower(): enhanced += ", highly detailed"
    if "4k" not in prompt.lower():       enhanced += ", 4k, sharp focus"

    enc      = urllib.parse.quote(enhanced)
    seed     = random.randint(1000, 99999)
    ts       = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    safe     = re.sub(r'[^a-zA-Z0-9_]', '_', prompt[:25].strip())
    save_dir = Path.home() / "Downloads"
    save_dir.mkdir(exist_ok=True)
    fname    = f"shiva_img_{safe}_{ts}.jpg"
    fpath    = save_dir / fname
    headers  = {"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

    # Provider 1 — Pollinations FLUX (best quality)
    # Provider 2 — Pollinations default
    # Provider 3 — browser fallback
    provider_urls = [
        f"https://image.pollinations.ai/prompt/{enc}?width=1024&height=1024&seed={seed}&nologo=true&model=flux",
        f"https://image.pollinations.ai/prompt/{enc}?width=1024&height=1024&seed={seed}&nologo=true",
        f"https://image.pollinations.ai/prompt/{enc}?seed={seed}&nologo=true",
    ]

    for url in provider_urls:
        try:
            resp = requests.get(url, headers=headers, timeout=90, stream=True)
            ct   = resp.headers.get("content-type","")
            if resp.status_code == 200 and "image" in ct:
                raw = b"".join(resp.iter_content(8192))
                # Verify magic bytes
                is_img = (raw[:3] == b'\xff\xd8\xff' or   # JPEG
                          raw[:4] == b'\x89PNG'        or  # PNG
                          raw[:4] == b'RIFF'           or  # WEBP
                          raw[:6] in (b'GIF87a',b'GIF89a'))# GIF
                if is_img and len(raw) > 10000:
                    fpath.write_bytes(raw)
                    _open_file(str(fpath))
                    kb = len(raw)//1024
                    return (
                        f"🎨 Image generated!\n"
                        f"   Prompt  : {prompt[:60]}\n"
                        f"   Size    : {kb} KB  (1024×1024)\n"
                        f"   File    : {fname}\n"
                        f"   Saved to: {fpath}\n"
                        f"   Provider: Pollinations.ai (FREE)\n"
                        f"   Opening in viewer..."
                    ), str(fpath)
        except Exception:
            continue

    # Lexica.art search fallback
    try:
        r2 = requests.get(f"https://lexica.art/api/v1/search?q={enc}",headers=headers,timeout=15)
        if r2.status_code == 200:
            imgs = r2.json().get("images",[])
            if imgs:
                img_url = imgs[0].get("src","")
                if img_url:
                    r3 = requests.get(img_url,headers=headers,timeout=30)
                    if r3.status_code == 200 and len(r3.content) > 5000:
                        fpath.write_bytes(r3.content)
                        _open_file(str(fpath))
                        return (
                            f"🎨 Image found & saved!\n"
                            f"   Prompt: {prompt[:60]}\n"
                            f"   File  : {fname}\n"
                            f"   Source: Lexica.art\n"
                            f"   Opening..."
                        ), str(fpath)
    except: pass

    # Final fallback — open in browser
    browser_url = f"https://image.pollinations.ai/prompt/{enc}?seed={seed}&nologo=true"
    webbrowser.open(browser_url)
    return (
        f"🎨 Opened image in browser!\n"
        f"   Prompt: {prompt}\n"
        f"   Right-click → Save image\n"
        f"   TIP: Check your internet / try again in a moment"
    ), None

# ══════════════════════════════════════════════════════════════
#  FILE TYPE DETECTOR
# ══════════════════════════════════════════════════════════════
def detect_file_type(path):
    ext = Path(path).suffix.lower()
    if ext in {'.jpg','.jpeg','.png','.bmp','.gif','.webp','.tiff','.ico'}: return 'image'
    if ext in {'.mp4','.avi','.mov','.mkv','.wmv','.flv','.webm','.m4v'}:  return 'video'
    if ext in {'.mp3','.wav','.flac','.aac','.ogg','.m4a','.wma'}:         return 'audio'
    if ext == '.pdf':                                                         return 'pdf'
    if ext in {'.docx','.doc'}:                                              return 'docx'
    if ext in {'.xlsx','.xls','.csv'}:                                       return 'spreadsheet'
    if ext in CODE_EXTS:                                                      return 'code'
    return 'text'

# ══════════════════════════════════════════════════════════════
#  ★ MAIN FILE PROCESSING ENGINE ★
# ══════════════════════════════════════════════════════════════
def process_uploaded_file(filepath, instruction=""):
    """Process any uploaded file and return (result_text, output_path)."""
    if not os.path.exists(filepath):
        return f"❌ File not found: {filepath}", None
    ftype = detect_file_type(filepath)
    if ftype == 'image':      return _process_image(filepath, instruction)
    elif ftype == 'video':    return _process_video(filepath, instruction)
    elif ftype == 'audio':    return _process_audio(filepath, instruction)
    elif ftype == 'pdf':      return _process_pdf(filepath, instruction)
    elif ftype == 'docx':     return _process_docx(filepath, instruction)
    elif ftype == 'spreadsheet': return _process_sheet(filepath, instruction)
    elif ftype == 'code':     return _process_code(filepath, instruction)
    else:                     return _process_text(filepath, instruction)

# ── Image Processor ───────────────────────────────────────────
def _process_image(filepath, instruction=""):
    if not PIL_OK:
        return "❌ pip install pillow for image editing", None

    fname    = Path(filepath).stem
    ext      = Path(filepath).suffix.lower()
    ts       = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    save_dir = Path.home() / "Downloads"; save_dir.mkdir(exist_ok=True)
    low      = instruction.lower()
    actions  = []

    try:
        img = Image.open(filepath)
        orig_w, orig_h = img.size
        result = img.copy()

        # ── Resize ─────────────────────────────────────────────
        m = re.search(r'resize\s+(?:to\s+)?(\d+)\s*[xX×]\s*(\d+)', low)
        if m:
            nw, nh = int(m.group(1)), int(m.group(2))
            result = result.resize((nw, nh), Image.LANCZOS)
            actions.append(f"Resized to {nw}×{nh}")

        m2 = re.search(r'resize\s+(?:to\s+)?(\d+)\s*%', low)
        if m2 and not m:
            pct = int(m2.group(1)) / 100
            nw  = int(result.width * pct); nh = int(result.height * pct)
            result = result.resize((nw, nh), Image.LANCZOS)
            actions.append(f"Resized to {pct*100:.0f}% → {nw}×{nh}")

        # ── Crop ───────────────────────────────────────────────
        m3 = re.search(r'crop\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)', low)
        if m3:
            box = (int(m3.group(1)), int(m3.group(2)), int(m3.group(3)), int(m3.group(4)))
            result = result.crop(box); actions.append(f"Cropped {box}")

        # ── Rotate ─────────────────────────────────────────────
        m4 = re.search(r'rotat(?:e|ion)?\s*(\d+)', low)
        if m4:
            deg = int(m4.group(1))
            result = result.rotate(deg, expand=True); actions.append(f"Rotated {deg}°")

        # ── Flip ───────────────────────────────────────────────
        if any(w in low for w in ('flip horizontal','mirror','flip h')):
            result = result.transpose(Image.FLIP_LEFT_RIGHT); actions.append("Flipped horizontally")
        if any(w in low for w in ('flip vertical','flip v')):
            result = result.transpose(Image.FLIP_TOP_BOTTOM); actions.append("Flipped vertically")

        # ── Color Filters ──────────────────────────────────────
        if any(w in low for w in ('grayscale','greyscale','black and white','b&w','bw')):
            result = result.convert('L').convert('RGB'); actions.append("Grayscale")

        if 'sepia' in low:
            if result.mode != 'RGB': result = result.convert('RGB')
            r2,g2,b2 = result.split()
            r2 = r2.point(lambda i: min(255, i*0.393 + 0))
            result = Image.merge('RGB',(r2,g2,b2)); actions.append("Sepia")

        if 'invert' in low or 'negative' in low:
            from PIL import ImageChops
            result = ImageChops.invert(result.convert('RGB')); actions.append("Inverted")

        # ── Blur / Sharpen / Filters ───────────────────────────
        if 'blur' in low:
            m5 = re.search(r'blur\s+(\d+)', low)
            r_val = int(m5.group(1)) if m5 else 3
            result = result.filter(ImageFilter.GaussianBlur(radius=r_val)); actions.append(f"Blur(r={r_val})")

        if 'sharpen' in low:
            result = result.filter(ImageFilter.SHARPEN); actions.append("Sharpened")

        if 'emboss' in low:
            result = result.filter(ImageFilter.EMBOSS); actions.append("Embossed")

        if 'edge' in low:
            result = result.filter(ImageFilter.FIND_EDGES); actions.append("Edge detection")

        if 'smooth' in low:
            result = result.filter(ImageFilter.SMOOTH_MORE); actions.append("Smoothed")

        if 'contour' in low:
            result = result.filter(ImageFilter.CONTOUR); actions.append("Contour")

        # ── Brightness / Contrast / Saturation ────────────────
        m6 = re.search(r'bright(?:ness)?\s+(\d+\.?\d*)', low)
        if m6:
            fac = float(m6.group(1))
            if fac > 10: fac /= 100.0  # treat 150 as 1.5
            result = ImageEnhance.Brightness(result).enhance(fac); actions.append(f"Brightness×{fac:.1f}")

        m7 = re.search(r'contrast\s+(\d+\.?\d*)', low)
        if m7:
            fac = float(m7.group(1))
            if fac > 10: fac /= 100.0
            result = ImageEnhance.Contrast(result).enhance(fac); actions.append(f"Contrast×{fac:.1f}")

        m8 = re.search(r'satur(?:ation)?\s+(\d+\.?\d*)', low)
        if m8:
            fac = float(m8.group(1))
            if fac > 10: fac /= 100.0
            result = ImageEnhance.Color(result).enhance(fac); actions.append(f"Saturation×{fac:.1f}")

        m9 = re.search(r'sharp(?:ness)?\s+(\d+\.?\d*)', low)
        if m9:
            fac = float(m9.group(1))
            if fac > 10: fac /= 100.0
            result = ImageEnhance.Sharpness(result).enhance(fac); actions.append(f"Sharpness×{fac:.1f}")

        # ── Thumbnail ──────────────────────────────────────────
        if 'thumbnail' in low:
            m10 = re.search(r'thumbnail\s+(\d+)', low)
            size = int(m10.group(1)) if m10 else 256
            result = result.copy(); result.thumbnail((size, size), Image.LANCZOS)
            actions.append(f"Thumbnail ({size}px)")

        # ── Format conversion ──────────────────────────────────
        out_ext = ext
        if   'convert to png'  in low or 'to png'  in low: out_ext = '.png'
        elif 'convert to jpg'  in low or 'to jpg'  in low: out_ext = '.jpg'
        elif 'convert to bmp'  in low or 'to bmp'  in low: out_ext = '.bmp'
        elif 'convert to webp' in low or 'to webp' in low: out_ext = '.webp'
        elif 'convert to gif'  in low or 'to gif'  in low: out_ext = '.gif'
        if out_ext != ext: actions.append(f"→ {out_ext[1:].upper()}")

        # ── If no action — show info ───────────────────────────
        if not actions:
            return (
                f"🖼️  Image Info: {Path(filepath).name}\n"
                f"   Size     : {orig_w}×{orig_h} px\n"
                f"   Format   : {img.format or ext[1:].upper()}  │  Mode: {img.mode}\n"
                f"   File size: {os.path.getsize(filepath)//1024} KB\n\n"
                f"   ── What can I do with this image? ──────────────\n"
                f"   resize to 800x600    resize to 50%\n"
                f"   grayscale            sepia         invert\n"
                f"   blur 5               sharpen       emboss\n"
                f"   edges                smooth        contour\n"
                f"   rotate 90            flip horizontal\n"
                f"   brightness 150       contrast 120  saturation 80\n"
                f"   thumbnail 256        convert to png/jpg/webp\n"
                f"   crop 0 0 400 400\n"
            ), None

        # ── Save output ────────────────────────────────────────
        out_name = f"{fname}_{'_'.join(a.split('(')[0].split('×')[0].replace(' ','')[:8] for a in actions[:2])}_{ts}{out_ext}"
        out_path = save_dir / out_name
        if out_ext in ('.jpg','.jpeg'):
            if result.mode in ('RGBA','P','LA'): result = result.convert('RGB')
            result.save(str(out_path), 'JPEG', quality=95)
        else:
            result.save(str(out_path))

        db_run("INSERT INTO file_ops(ts,filename,action,output_path) VALUES(?,?,?,?)",
               (datetime.datetime.now().isoformat(), Path(filepath).name, "; ".join(actions), str(out_path)))
        _open_file(str(out_path))

        return (
            f"🖼️  Image processed!\n"
            f"   Original : {Path(filepath).name}  ({orig_w}×{orig_h})\n"
            f"   Actions  : {', '.join(actions)}\n"
            f"   Result   : {out_name}\n"
            f"   New size : {result.width}×{result.height}\n"
            f"   Saved to : {out_path}\n"
            f"   ✅ Opening in image viewer..."
        ), str(out_path)

    except Exception as e:
        return f"❌ Image processing error: {e}", None

# ── Video Processor ───────────────────────────────────────────
def _process_video(filepath, instruction=""):
    fname    = Path(filepath).name
    stem     = Path(filepath).stem
    size_mb  = os.path.getsize(filepath) // (1024*1024)
    ts       = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    save_dir = Path.home() / "Downloads"; save_dir.mkdir(exist_ok=True)
    low      = instruction.lower()
    info     = [f"🎬  Video File: {fname}", f"   File size : {size_mb} MB"]

    # Get video info via ffprobe
    if shutil.which("ffprobe"):
        try:
            result = subprocess.run(
                ['ffprobe','-v','quiet','-print_format','json','-show_streams','-show_format',filepath],
                capture_output=True, text=True, timeout=10)
            data = json.loads(result.stdout)
            fmt  = data.get('format',{})
            if fmt.get('duration'):
                dur = float(fmt['duration'])
                info.append(f"   Duration  : {int(dur//60)}:{int(dur%60):02d}")
            for stream in data.get('streams',[]):
                if stream.get('codec_type') == 'video':
                    info.append(f"   Resolution: {stream.get('width',0)}×{stream.get('height',0)}")
                    info.append(f"   Video codec: {stream.get('codec_name','?').upper()}")
                    fps = stream.get('r_frame_rate','?')
                    info.append(f"   FPS       : {fps}")
                elif stream.get('codec_type') == 'audio':
                    info.append(f"   Audio     : {stream.get('codec_name','?')} @ {stream.get('sample_rate','?')} Hz")
        except: pass
    else:
        info.append("   (Install ffprobe for detailed info)")

    # ── Process instructions ────────────────────────────────────
    if any(w in low for w in ('extract audio','audio only','get audio','mp3','to mp3')):
        if shutil.which("ffmpeg"):
            out = save_dir / f"{stem}_audio_{ts}.mp3"
            subprocess.Popen(['ffmpeg','-i',filepath,'-vn','-acodec','libmp3lame','-q:a','2',str(out)])
            info += ["", f"✅ Extracting audio → {out.name}", "   (Check Downloads folder in a moment)"]
            db_run("INSERT INTO file_ops(ts,filename,action,output_path) VALUES(?,?,?,?)",
                   (datetime.datetime.now().isoformat(), fname, "Extract audio", str(out)))
            return "\n".join(info), str(out)
        else:
            info += ["","❌ ffmpeg not found. Install: https://ffmpeg.org/download.html"]

    elif 'thumbnail' in low or 'screenshot' in low or 'frame' in low:
        if shutil.which("ffmpeg"):
            t_sec = "00:00:05"
            m = re.search(r'at\s+(\d+)', low)
            if m: t_sec = f"00:{int(m.group(1))//60:02d}:{int(m.group(1))%60:02d}"
            out = save_dir / f"{stem}_thumb_{ts}.jpg"
            subprocess.Popen(['ffmpeg','-i',filepath,'-ss',t_sec,'-vframes','1',str(out)])
            info += ["", f"✅ Extracting thumbnail at {t_sec} → {out.name}"]
            return "\n".join(info), str(out)
        else:
            info += ["","❌ ffmpeg not found for thumbnail extraction."]

    elif any(w in low for w in ('convert to mp4','to mp4','as mp4')):
        if shutil.which("ffmpeg"):
            out = save_dir / f"{stem}_{ts}.mp4"
            subprocess.Popen(['ffmpeg','-i',filepath,'-c:v','libx264','-c:a','aac',str(out)])
            info += ["", f"✅ Converting to MP4 → {out.name}"]
            return "\n".join(info), str(out)

    elif any(w in low for w in ('compress','reduce size','smaller')):
        if shutil.which("ffmpeg"):
            out = save_dir / f"{stem}_compressed_{ts}.mp4"
            subprocess.Popen(['ffmpeg','-i',filepath,'-vcodec','libx264','-crf','28',str(out)])
            info += ["", f"✅ Compressing video → {out.name}"]
            return "\n".join(info), str(out)

    else:
        info += ["", "   ── What can I do with this video? ──────────────",
                 "   extract audio    → saves as MP3",
                 "   thumbnail        → gets frame at 5s",
                 "   convert to mp4   → re-encode as H.264",
                 "   compress         → reduce file size",
                 "   (Requires ffmpeg: https://ffmpeg.org/download.html)"]

    return "\n".join(info), None

# ── Audio Processor ───────────────────────────────────────────
def _process_audio(filepath, instruction=""):
    fname    = Path(filepath).name
    stem     = Path(filepath).stem
    size_kb  = os.path.getsize(filepath) // 1024
    ts       = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    save_dir = Path.home() / "Downloads"; save_dir.mkdir(exist_ok=True)
    low      = instruction.lower()

    info = [f"🎵  Audio File: {fname}", f"   Size: {size_kb} KB"]

    if 'convert to mp3' in low and shutil.which("ffmpeg"):
        out = save_dir / f"{stem}_{ts}.mp3"
        subprocess.Popen(['ffmpeg','-i',filepath,'-acodec','libmp3lame','-q:a','2',str(out)])
        info.append(f"✅ Converting to MP3 → {out.name}")
        return "\n".join(info), str(out)

    if 'convert to wav' in low and shutil.which("ffmpeg"):
        out = save_dir / f"{stem}_{ts}.wav"
        subprocess.Popen(['ffmpeg','-i',filepath,str(out)])
        info.append(f"✅ Converting to WAV → {out.name}")
        return "\n".join(info), str(out)

    info += ["","   Ask: convert to mp3 / convert to wav (needs ffmpeg)"]
    return "\n".join(info), None

# ── PDF Processor ─────────────────────────────────────────────
def _process_pdf(filepath, instruction=""):
    fname = Path(filepath).name
    size  = os.path.getsize(filepath) // 1024
    low   = instruction.lower()
    text  = ""

    # Try to extract text
    for lib in ['pdfplumber', 'PyPDF2', 'pypdf']:
        try:
            if lib == 'pdfplumber':
                import pdfplumber
                with pdfplumber.open(filepath) as pdf:
                    text = "\n\n".join(
                        f"=== Page {i+1} ===\n{p.extract_text() or ''}"
                        for i, p in enumerate(pdf.pages[:15]))
            elif lib in ('PyPDF2','pypdf'):
                try: import PyPDF2 as pmod
                except: import pypdf as pmod
                with open(filepath,'rb') as f:
                    reader = pmod.PdfReader(f)
                    text = "\n\n".join(
                        f"=== Page {i+1} ===\n{p.extract_text()}"
                        for i, p in enumerate(reader.pages[:15]))
            if text.strip(): break
        except ImportError: continue
        except Exception: continue

    if not text:
        text = "(Could not extract text — install: pip install pdfplumber)"

    preview = text[:600]

    # ── Process instructions ────────────────────────────────────
    if any(w in low for w in ('summarize','summary','summarise')):
        summary = ask_ai(f"Summarize this PDF document concisely with key points:\n\n{text[:4000]}")
        result = f"📄 PDF Summary: {fname}\n\n{summary or preview}"
        out = _save_docx(f"Summary — {fname}", result)
        return result + f"\n\n📝 Summary saved as DOCX: {Path(out).name}", out

    if 'translate' in low:
        lang = re.search(r'translate\s+(?:to\s+)?(\w+)', low)
        target = lang.group(1).capitalize() if lang else "Hindi"
        translation = ask_ai(f"Translate this document to {target}:\n\n{text[:3000]}")
        result = f"📄 PDF Translation → {target}:\n\n{translation}"
        out = _save_docx(f"Translation ({target}) — {fname}", result)
        return result + f"\n\n📝 Saved as DOCX: {Path(out).name}", out

    if any(c in instruction for c in ('?',)) or any(w in low for w in ('question','answer','ask','who','what','when','where','how','why')):
        answer = ask_ai(f"Based on this document:\n\n{text[:4000]}\n\nAnswer this question: {instruction}")
        return f"📄 Q&A from {fname}:\n\n{answer}", None

    if 'extract' in low and 'table' in low:
        tables = ask_ai(f"Extract all tables from this document as formatted text:\n\n{text[:4000]}")
        out = _save_docx(f"Tables — {fname}", tables or "No tables found")
        return f"📄 Tables extracted from {fname}:\n\n{tables}", out

    return (
        f"📄 PDF File: {fname}\n"
        f"   Size    : {size} KB\n"
        f"   Pages   : {text.count('=== Page')}\n\n"
        f"   Content preview:\n"
        f"   {preview}\n\n"
        f"   ── What can I do? ───────────────────────────────\n"
        f"   summarize          → full AI summary + saves DOCX\n"
        f"   translate to Hindi → translated DOCX\n"
        f"   answer: [question] → Q&A from document\n"
        f"   extract tables     → tables as DOCX"
    ), None

# ── DOCX Processor ────────────────────────────────────────────
def _process_docx(filepath, instruction=""):
    fname = Path(filepath).name
    if not DOCX_OK:
        return "❌ pip install python-docx to process Word files", None
    try:
        doc      = DocxDocument(filepath)
        full_text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        words    = len(full_text.split())
        low      = instruction.lower()

        if any(w in low for w in ('summarize','summary')):
            summary = ask_ai(f"Summarize this Word document with key points:\n\n{full_text[:4000]}")
            out = _save_docx(f"Summary — {fname}", summary or full_text[:500])
            _open_file(out)
            return f"📝 DOCX Summary:\n\n{summary}", out

        if 'translate' in low:
            lang = re.search(r'translate\s+(?:to\s+)?(\w+)', low)
            target = lang.group(1).capitalize() if lang else "Hindi"
            translation = ask_ai(f"Translate this document to {target}:\n\n{full_text[:3000]}")
            out = _save_docx(f"Translated ({target}) — {fname}", translation or "")
            _open_file(out)
            return f"📝 Translated to {target}:\n\n{translation}", out

        if any(w in low for w in ('fix grammar','proofread','correct grammar','spell check')):
            corrected = ask_ai(f"Fix all grammar, spelling, and punctuation errors. Return only the corrected text:\n\n{full_text[:4000]}")
            code_clean = corrected or full_text
            out = _save_docx(f"Corrected — {fname}", code_clean)
            _open_file(out)
            return f"📝 Grammar fixed!\n\nPreview:\n{code_clean[:400]}...\n\n✅ Saved as DOCX: {Path(out).name}", out

        if any(w in low for w in ('rewrite','improve','professional','polish','enhance')):
            improved = ask_ai(f"Rewrite this text to be more professional, polished, and well-structured. Return only the rewritten text:\n\n{full_text[:3000]}")
            out = _save_docx(f"Improved — {fname}", improved or full_text)
            _open_file(out)
            return f"📝 Rewritten professionally!\n\nPreview:\n{(improved or '')[:400]}...\n\n✅ Saved: {Path(out).name}", out

        if any(w in low for w in ('expand','make longer','add more')):
            expanded = ask_ai(f"Expand this document with more details, examples, and explanations:\n\n{full_text[:2000]}")
            out = _save_docx(f"Expanded — {fname}", expanded or full_text)
            _open_file(out)
            return f"📝 Document expanded!\n\n✅ Saved: {Path(out).name}", out

        if 'format' in low or 'clean up' in low:
            formatted = ask_ai(f"Reformat and clean up this document with proper headings, bullets, and structure:\n\n{full_text[:3000]}")
            out = _save_docx(f"Formatted — {fname}", formatted or full_text)
            _open_file(out)
            return f"📝 Document reformatted!\n\n✅ Saved: {Path(out).name}", out

        return (
            f"📝 Word Document: {fname}\n"
            f"   Paragraphs : {len(doc.paragraphs)}\n"
            f"   Words      : {words}\n\n"
            f"   Preview:\n   {full_text[:500]}\n\n"
            f"   ── What can I do? ──────────────────────────────\n"
            f"   summarize              → AI summary + saves DOCX\n"
            f"   translate to Hindi     → translated DOCX\n"
            f"   fix grammar            → corrected DOCX\n"
            f"   rewrite professionally → improved DOCX\n"
            f"   expand / make longer   → expanded DOCX\n"
            f"   format / clean up      → restructured DOCX"
        ), None
    except Exception as e:
        return f"❌ DOCX error: {e}", None

# ── Spreadsheet Processor ─────────────────────────────────────
def _process_sheet(filepath, instruction=""):
    fname = Path(filepath).name
    ext   = Path(filepath).suffix.lower()
    low   = instruction.lower()
    try:
        if ext == '.csv':
            with open(filepath,'r',encoding='utf-8',errors='replace') as f:
                raw = f.read(6000)
            lines = raw.split('\n')
            rows  = len(lines); cols = len(lines[0].split(',')) if lines else 0
            preview = "\n".join(lines[:8])
            content = raw
        else:
            try:
                import openpyxl
                wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
                ws = wb.active
                rows = ws.max_row or 0; cols = ws.max_column or 0
                cell_data = []
                for row in ws.iter_rows(max_row=min(10, rows), values_only=True):
                    cell_data.append(",".join(str(c or "") for c in row))
                preview = "\n".join(cell_data); content = preview
            except ImportError:
                return "❌ pip install openpyxl for Excel files", None

        if any(w in low for w in ('analyze','analysis','statistics','insights','summary')):
            result = ask_ai(f"Analyze this data and provide key statistics, trends, and insights:\n\n{content[:3000]}")
            return f"📊 Analysis of {fname}:\n\n{result}", None

        return (
            f"📊 Spreadsheet: {fname}\n"
            f"   Rows: {rows}  │  Columns: {cols}\n\n"
            f"   Data preview:\n{preview}\n\n"
            f"   Ask: analyze / summary / insights"
        ), None
    except Exception as e:
        return f"❌ Spreadsheet error: {e}", None

# ── Code File Processor ───────────────────────────────────────
def _process_code(filepath, instruction=""):
    fname = Path(filepath).name
    ext   = Path(filepath).suffix.lower()
    ts    = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    save_dir = Path.home() / "Downloads"; save_dir.mkdir(exist_ok=True)
    try:
        with open(filepath,'r',encoding='utf-8',errors='replace') as f:
            code = f.read()
    except Exception as e:
        return f"❌ Cannot read file: {e}", None

    lines = code.count('\n') + 1
    lang  = ext.lstrip('.')
    low   = instruction.lower()

    if any(w in low for w in ('explain','what does','how does','describe')):
        explanation = ask_ai(f"Explain this {lang} code clearly with purpose and how it works:\n\n```{lang}\n{code[:4000]}\n```")
        return f"💻 Code Explanation: {fname}\n\n{explanation}", None

    if any(w in low for w in ('fix','debug','fix bug','fix error','correct')):
        fixed = ask_ai(f"Fix all bugs and errors in this code. Return ONLY the fixed code:\n```{lang}\n{code[:4000]}\n```")
        fixed_code = _extract_code(fixed or code)
        out = save_dir / f"fixed_{fname}"
        out.write_text(fixed_code, encoding='utf-8')
        _open_file(str(out))  # Opens in Notepad
        return f"💻 Bugs fixed!\n   File: {out.name}\n\nPreview:\n{fixed_code[:400]}", str(out)

    if any(w in low for w in ('improve','optimize','refactor','clean')):
        improved = ask_ai(f"Improve, optimize and refactor this code. Return ONLY the improved code:\n```{lang}\n{code[:4000]}\n```")
        improved_code = _extract_code(improved or code)
        out = save_dir / f"improved_{fname}"
        out.write_text(improved_code, encoding='utf-8')
        _open_file(str(out))
        return f"💻 Code improved!\n   File: {out.name}\n\nPreview:\n{improved_code[:400]}", str(out)

    if any(w in low for w in ('add comments','document','add docs','annotate')):
        documented = ask_ai(f"Add clear, helpful comments and docstrings to this code. Return ONLY the documented code:\n```{lang}\n{code[:4000]}\n```")
        doc_code = _extract_code(documented or code)
        out = save_dir / f"documented_{fname}"
        out.write_text(doc_code, encoding='utf-8')
        _open_file(str(out))
        return f"💻 Code documented!\n   File: {out.name}", str(out)

    if any(w in low for w in ('convert to python','convert to javascript','translate to')):
        target_lang = re.search(r'(?:to|into)\s+(\w+)', low)
        tl = target_lang.group(1) if target_lang else "python"
        converted = ask_ai(f"Convert this {lang} code to {tl}. Return ONLY the converted code:\n```{lang}\n{code[:3000]}\n```")
        conv_code = _extract_code(converted or code)
        new_ext   = {'python':'py','javascript':'js','java':'java','cpp':'cpp','html':'html'}.get(tl.lower(),'txt')
        out = save_dir / f"{Path(fname).stem}_converted_{ts}.{new_ext}"
        out.write_text(conv_code, encoding='utf-8')
        _open_file(str(out))
        return f"💻 Converted to {tl}!\n   File: {out.name}", str(out)

    return (
        f"💻 Code File: {fname}\n"
        f"   Language : {lang.upper()}\n"
        f"   Lines    : {lines}  │  Chars: {len(code)}\n\n"
        f"   Preview:\n{code[:500]}\n\n"
        f"   ── What can I do? ──────────────────────────────\n"
        f"   explain            → what this code does\n"
        f"   fix bugs           → debugged version (opens Notepad)\n"
        f"   improve / optimize → refactored version (opens Notepad)\n"
        f"   add comments       → documented version (opens Notepad)\n"
        f"   convert to python  → language conversion"
    ), None

# ── Text / Generic Processor ──────────────────────────────────
def _process_text(filepath, instruction=""):
    fname = Path(filepath).name
    size  = os.path.getsize(filepath) // 1024
    try:
        with open(filepath,'r',encoding='utf-8',errors='replace') as f:
            content = f.read(5000)
        if instruction and has_ai():
            answer = ask_ai(f"File: {fname}\nInstruction: {instruction}\nContent:\n{content}")
            return f"📁 {fname}:\n\n{answer}", None
        return f"📁 {fname} ({size} KB)\n\nPreview:\n{content[:600]}", None
    except:
        return f"📁 Binary file: {fname} ({size} KB)\n(Cannot preview)", None

# ══════════════════════════════════════════════════════════════
#  DOCUMENT EXPORT ENGINE
# ══════════════════════════════════════════════════════════════
def _save_docx(title, content):
    """Save text as a proper Word document. Falls back to .txt if python-docx not available."""
    ts   = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    safe = re.sub(r'[^a-zA-Z0-9_]','_', title[:30])
    out  = Path.home() / "Downloads" / f"shiva_{safe}_{ts}.docx"

    if not DOCX_OK:
        out = out.with_suffix('.txt')
        out.write_text(f"{title}\n{'='*60}\n{content}", encoding='utf-8')
        return str(out)

    doc = DocxDocument()
    style = doc.styles['Normal']
    style.font.name = 'Calibri'; style.font.size = Pt(11)

    h = doc.add_heading(title, level=1)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph(f"Generated by SHIVA OMEGA v16.0  |  {datetime.datetime.now().strftime('%B %d, %Y  %I:%M %p')}")
    doc.add_paragraph()

    for line in content.split('\n'):
        stripped = line.strip()
        if stripped.startswith('# '):   doc.add_heading(stripped[2:], level=1)
        elif stripped.startswith('## '): doc.add_heading(stripped[3:], level=2)
        elif stripped.startswith('### '): doc.add_heading(stripped[4:], level=3)
        elif stripped.startswith(('- ','• ')): doc.add_paragraph(stripped[2:], style='List Bullet')
        elif re.match(r'^\d+[.)]\s', stripped): doc.add_paragraph(stripped, style='List Number')
        elif not stripped: doc.add_paragraph()
        else: doc.add_paragraph(stripped)

    doc.save(str(out))
    return str(out)

def _save_pdf(title, content):
    """Save text as PDF. Falls back to docx if reportlab not available."""
    if not PDF_OK:
        return _save_docx(title, content)
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.units import inch

        ts   = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        safe = re.sub(r'[^a-zA-Z0-9_]','_', title[:30])
        out  = Path.home() / "Downloads" / f"shiva_{safe}_{ts}.pdf"

        doc2   = SimpleDocTemplate(str(out), pagesize=A4)
        styles = getSampleStyleSheet()
        story  = []

        story.append(Paragraph(title, styles['Title']))
        story.append(Paragraph(f"SHIVA OMEGA v16.0  |  {datetime.datetime.now().strftime('%B %d, %Y')}", styles['Normal']))
        story.append(Spacer(1, 0.3*inch))

        for line in content.split('\n'):
            stripped = line.strip()
            if not stripped:
                story.append(Spacer(1, 0.1*inch))
            elif stripped.startswith('# '):
                story.append(Paragraph(stripped[2:], styles['Heading1']))
            elif stripped.startswith('## '):
                story.append(Paragraph(stripped[3:], styles['Heading2']))
            else:
                safe_line = stripped.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
                story.append(Paragraph(safe_line, styles['Normal']))

        doc2.build(story)
        return str(out)
    except Exception as e:
        return _save_docx(title, content)

# ══════════════════════════════════════════════════════════════
#  CODE GENERATION ENGINE — always opens in Notepad
# ══════════════════════════════════════════════════════════════
def _detect_lang(prompt):
    p = prompt.lower()
    if any(w in p for w in ('python','py ','pandas','flask','django','turtle','pygame','matplotlib')): return 'python'
    if any(w in p for w in ('javascript','js ','node','react','vue','jquery')): return 'javascript'
    if any(w in p for w in ('html','webpage','website','landing page','web page')): return 'html'
    if any(w in p for w in ('java ','spring','android')): return 'java'
    if any(w in p for w in ('c++','cpp','arduino')): return 'cpp'
    if any(w in p for w in ('sql','database query','select from','mysql')): return 'sql'
    if any(w in p for w in ('bash','shell script','linux','powershell')): return 'bash'
    return 'python'

def _extract_code(text):
    if not text: return ""
    m = re.search(r'```(?:\w+)?\n([\s\S]+?)```', text)
    if m: return m.group(1).strip()
    m = re.search(r'```([\s\S]+?)```', text)
    if m: return m.group(1).strip()
    return text.strip()

def generate_code(prompt):
    """Generate code + ALWAYS open in Notepad on Windows."""
    lang    = _detect_lang(prompt)
    ext_map = {'python':'py','javascript':'js','java':'java','cpp':'cpp','html':'html','sql':'sql','bash':'sh'}
    ext     = ext_map.get(lang, 'py')

    ai_resp = ask_ai(
        f"Generate complete, working {lang} code for: {prompt}\n"
        f"- Write ONLY the code wrapped in ```{lang}...``` block\n"
        f"- Include helpful comments\n"
        f"- Make it complete and runnable\n"
        f"- No explanations outside the code block"
    )
    if not ai_resp or any(ai_resp.startswith(x) for x in ("Ollama not","Cannot","❌")):
        return "⚠️ Code generation needs an AI key. Type: set api key", None

    code  = _extract_code(ai_resp)
    ts    = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    safe  = re.sub(r'[^a-zA-Z0-9_]','_', prompt[:30].strip())
    fname = f"shiva_{safe}_{ts}.{ext}"
    fpath = Path.home() / "Downloads" / fname
    fpath.parent.mkdir(exist_ok=True)
    fpath.write_text(code, encoding='utf-8')

    # ── ALWAYS Notepad on Windows ─────────────────────────────
    if _WIN:
        subprocess.Popen(['notepad.exe', str(fpath)])
    elif _MAC:
        subprocess.Popen(['open', '-e', str(fpath)])
    else:
        for ed in ['gedit','code','mousepad','kate','nano']:
            if shutil.which(ed):
                subprocess.Popen([ed, str(fpath)]); break
        else:
            subprocess.Popen(['xdg-open', str(fpath)])

    lines   = code.count('\n') + 1
    preview = "\n".join(code.splitlines()[:8])
    return (
        f"✅ {lang.upper()} code generated!\n"
        f"   File  : {fname}\n"
        f"   Path  : {fpath}\n"
        f"   Lines : {lines}\n"
        f"   Editor: {'Notepad ✓' if _WIN else 'System editor'}\n"
        f"── Preview ─────────────────────────────────────────\n"
        f"{preview}\n"
        f"{'...' if lines > 8 else ''}"
    ), str(fpath)

# ══════════════════════════════════════════════════════════════
#  MATH
# ══════════════════════════════════════════════════════════════
def safe_math(expr):
    raw = re.sub(r'\b(what is|calculate|compute|solve|eval|calc)\b','',expr,flags=re.I).strip()
    raw = (raw.replace('plus','+').replace('minus','-').replace('times','*')
              .replace('divided by','/').replace('^','**').replace(' x ','*'))
    raw = re.sub(r'\bsquare root of\b','math.sqrt(',raw)
    raw = re.sub(r'\bsqrt\b','math.sqrt',raw)
    raw = raw.replace('pi',str(math.pi)).strip(" ?.,!")
    if re.search(r'math\.sqrt\(',raw):
        d = raw.count('(') - raw.count(')')
        if d > 0: raw += ')' * d
    if not re.match(r'^[\d\s\+\-\*\/\.\(\)\%e\_math\.sqrta-z]+$',raw,re.I): return None
    try:
        safe_ns = {k:getattr(math,k) for k in dir(math) if not k.startswith('_')}
        safe_ns['math'] = math
        result = eval(raw, {"__builtins__":{}}, safe_ns)
        if isinstance(result,float) and result == int(result): result = int(result)
        return f"⬡ Result: {result}\n  Expression: {expr.strip()}"
    except: return None

def analyze_emotion(text):
    pos = {"great","good","love","excellent","amazing","wonderful","happy","joy","awesome","perfect"}
    neg = {"bad","terrible","hate","awful","horrible","wrong","error","fail","stupid","broken","sad","angry"}
    words = set(text.lower().split())
    score = len(words & pos) - len(words & neg)
    if score > 2:  return "ecstatic","🌟"
    if score > 0:  return "positive","😊"
    if score < -2: return "frustrated","😤"
    if score < 0:  return "negative","😕"
    return "neutral","😐"

# ══════════════════════════════════════════════════════════════
#  SYSTEM CONTROL
# ══════════════════════════════════════════════════════════════
def _run(cmd, bg=True):
    if bg: subprocess.Popen(cmd, shell=True); return ""
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
    return (r.stdout + r.stderr).strip()

def sc_volume(pct):
    pct = max(0, min(100, int(pct)))
    if _WIN:
        if shutil.which("nircmd"): _run(f"nircmd.exe setsysvolume {int(pct/100*65535)}")
    elif _MAC: _run(f"osascript -e 'set volume output volume {pct}'")
    else: _run(f"amixer -q sset Master {pct}%")
    return f"🔊 Volume → {pct}%"

def sc_brightness(pct):
    pct = max(0, min(100, int(pct)))
    if _WIN: _run(f'powershell -c "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,{pct})"')
    elif _MAC: _run(f"brightness {pct/100:.2f}")
    else: _run(f"xrandr --output $(xrandr|grep ' connected'|head -1|cut -d' ' -f1) --brightness {pct/100:.1f}")
    return f"💡 Brightness → {pct}%"

WIN_APPS = {
    "notepad":"notepad.exe","calculator":"calc.exe","paint":"mspaint.exe",
    "chrome":"chrome.exe","firefox":"firefox.exe","edge":"msedge.exe",
    "task manager":"taskmgr.exe","cmd":"cmd.exe","terminal":"wt.exe",
    "powershell":"powershell.exe","settings":"ms-settings:",
    "spotify":"spotify.exe","discord":"discord.exe",
    "telegram":"telegram.exe","whatsapp":"whatsapp.exe",
    "vs code":"code.exe","vscode":"code.exe","zoom":"zoom.exe","teams":"teams.exe",
}

def sc_open_app(name):
    nl = name.lower().strip()
    if _WIN:
        exe = WIN_APPS.get(nl)
        if exe:
            if exe.startswith("ms-"): _run(f"start {exe}")
            else: _run(exe)
        else: _run(f"start {name}")
    elif _MAC: _run(f'open -a "{name}"')
    else: _run(nl)
    return f"🚀 Launching: {name}"

def _vol(action):
    try:
        if _WIN:
            if action=="up": os.system("nircmd.exe changesysvolume 5000")
            elif action=="down": os.system("nircmd.exe changesysvolume -5000")
            elif action=="mute": os.system("nircmd.exe mutesysvolume 1")
        elif _MAC:
            if action=="up": subprocess.run(["osascript","-e","set volume output volume (output volume of (get volume settings) + 10)"])
            elif action=="down": subprocess.run(["osascript","-e","set volume output volume (output volume of (get volume settings) - 10)"])
            elif action=="mute": subprocess.run(["osascript","-e","set volume with output muted"])
        elif _LIN:
            if action=="up": subprocess.run(["amixer","-q","sset","Master","5%+"])
            elif action=="down": subprocess.run(["amixer","-q","sset","Master","5%-"])
            elif action=="mute": subprocess.run(["amixer","-q","sset","Master","toggle"])
    except: pass

def _screenshot():
    if PIL_OK:
        try:
            ts  = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            p   = str(Path.home() / f"shiva_shot_{ts}.png")
            ImageGrab.grab().save(p); _open_file(p)
            return f"✓ Screenshot: {p}"
        except Exception as e: return f"Screenshot failed: {e}"
    return "pip install pillow"

def _play_youtube(query):
    q_enc = urllib.parse.quote(query)
    search_url = f"https://www.youtube.com/results?search_query={q_enc}"
    if REQ_OK:
        try:
            headers = {"User-Agent":"Mozilla/5.0","Accept-Language":"en-US,en;q=0.9"}
            r = requests.get(search_url, headers=headers, timeout=8)
            ids = re.findall(r'"videoId":"([a-zA-Z0-9_-]{11})"', r.text)
            seen = set(); unique = [vid for vid in ids if vid not in seen and not seen.add(vid)]
            if unique:
                webbrowser.open(f"https://www.youtube.com/watch?v={unique[0]}&autoplay=1")
                return f"▶️ Now playing: {query}"
        except: pass
    webbrowser.open(search_url)
    return f"▶️ Searching YouTube: {query}"

def _fetch_weather(city):
    if not REQ_OK: return "pip install requests"
    try:
        r = requests.get(f"https://wttr.in/{urllib.parse.quote(city)}?format=j1", timeout=8)
        d = r.json(); c = d["current_condition"][0]
        area = d.get("nearest_area",[{}])[0].get("areaName",[{}])[0].get("value",city)
        return (f"🌤️ Weather — {area}\n"
                f"  Temperature : {c['temp_C']}°C / {c['temp_F']}°F\n"
                f"  Feels Like  : {c['FeelsLikeC']}°C\n"
                f"  Condition   : {c['weatherDesc'][0]['value']}\n"
                f"  Humidity    : {c['humidity']}%\n"
                f"  Wind        : {c['windspeedKmph']} km/h")
    except:
        try:
            r = requests.get(f"https://wttr.in/{urllib.parse.quote(city)}?format=3",timeout=5)
            return f"🌤️ {r.text.strip()}"
        except: return f"Could not fetch weather for '{city}'."

def _fetch_news():
    if not REQ_OK: return "pip install requests"
    try:
        r = requests.get("https://feeds.bbci.co.uk/news/rss.xml",headers={"User-Agent":"Mozilla/5.0"},timeout=7)
        titles = re.findall(r'<title><!\[CDATA\[(.+?)\]\]></title>',r.text)
        titles = [t for t in titles if "BBC" not in t][:8]
        if titles: return "📰 BBC Headlines:\n"+"\n".join(f"  • {t}" for t in titles)
    except: pass
    webbrowser.open("https://news.google.com")
    return "📰 Opened Google News."

def _fetch_crypto():
    if not REQ_OK: return "pip install requests"
    try:
        r = requests.get("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,ethereum,solana,binancecoin,dogecoin,ripple&vs_currencies=usd,inr",timeout=8)
        data = r.json()
        names = {"bitcoin":"Bitcoin  BTC","ethereum":"Ethereum ETH","solana":"Solana   SOL",
                 "binancecoin":"BNB      BNB","dogecoin":"Dogecoin DOGE","ripple":"XRP      XRP"}
        lines = ["🪙 Live Crypto Prices:","  "+"-"*44]
        for id_,d in data.items():
            usd = f"${d.get('usd',0):>14,.2f}"
            inr = f"  ₹{d.get('inr',0):>14,.0f}" if 'inr' in d else ""
            lines.append(f"  {names.get(id_,id_):<18} {usd}{inr}")
        return "\n".join(lines)
    except Exception as e: return f"Crypto error: {e}"

def _convert_units(val, frm, to):
    conversions = {
        ("km","mile"):0.621371,("mile","km"):1.60934,("km","miles"):0.621371,("miles","km"):1.60934,
        ("kg","lb"):2.20462,("lb","kg"):0.453592,("kg","lbs"):2.20462,("lbs","kg"):0.453592,
        ("meter","ft"):3.28084,("ft","meter"):0.3048,("cm","inch"):0.393701,("inch","cm"):2.54,
        ("gallon","litre"):3.78541,("litre","gallon"):0.264172,
    }
    frm = frm.lower().rstrip('s'); to_ = to.lower().rstrip('s')
    if (frm,to_) in (("celsius","fahrenheit"),("°c","°f")):
        return f"🌡️ {val}°C = {val*9/5+32:.2f}°F"
    if (frm,to_) in (("fahrenheit","celsius"),("°f","°c")):
        return f"🌡️ {val}°F = {(val-32)*5/9:.2f}°C"
    factor = conversions.get((frm,to_)) or conversions.get((frm,to_+"s"))
    if factor: return f"📐 {val} {frm} = {val*factor:.4f} {to}"
    return f"Cannot convert {frm} to {to}"

# contacts
def contact_get(name):
    rows = db_exec("SELECT * FROM contacts WHERE name LIKE ? LIMIT 1",("%"+name+"%",))
    if rows: return dict(zip(["id","name","phone","email","whatsapp","telegram","notes","ts"], rows[0]))
    return None

def contact_list():
    return db_exec("SELECT name,phone,email FROM contacts ORDER BY name")

def contact_add(name, phone="", email="", whatsapp="", telegram="", notes=""):
    db_run("INSERT OR REPLACE INTO contacts(name,phone,email,whatsapp,telegram,notes,ts) VALUES(?,?,?,?,?,?,?)",
           (name,phone,email,whatsapp,telegram,notes,datetime.datetime.now().isoformat()))
    return f"Contact saved: {name}"

def comm_whatsapp(target, message=""):
    c = contact_get(target)
    number = re.sub(r"[^0-9]","", c.get("whatsapp") or c.get("phone","")) if c else re.sub(r"[^0-9]","",target)
    name   = c["name"] if c else target
    if not number: return f"No WhatsApp number for '{target}'"
    enc = urllib.parse.quote(message) if message else ""
    webbrowser.open("https://wa.me/" + number + ("?text="+enc if enc else ""))
    return f"💬 WhatsApp: {name}" + (f": {message[:60]}" if message else "")

def comm_email(target, subject="", body=""):
    c = contact_get(target)
    if c and c.get("email"): addr, name = c["email"], c["name"]
    elif "@" in target:      addr, name = target, target
    else: return f"No email for '{target}'"
    params = {}
    if subject: params["subject"] = subject
    if body:    params["body"]    = body
    qs = urllib.parse.urlencode(params)
    webbrowser.open("mailto:" + addr + ("?"+qs if qs else ""))
    return f"📧 Email to {name}"

# ══════════════════════════════════════════════════════════════
#  HELP TEXT
# ══════════════════════════════════════════════════════════════
HELP_TEXT = """╔══════════════════════════════════════════════════════════════╗
║  S.H.I.V.A  OMEGA  v16.0  ◈  COMMAND ATLAS                  ║
╠══════════════════════════════════════════════════════════════╣
║  📎 FILE ATTACH   Click 📎 button or press F4               ║
║                   Supports: images, video, DOCX, PDF, code  ║
║                                                              ║
║  🖼️  IMAGE ACTIONS (after attaching image):                  ║
║     resize to 800x600   resize to 50%   rotate 90           ║
║     grayscale   sepia   invert   blur 5   sharpen   emboss  ║
║     edges   smooth   contour   flip horizontal              ║
║     brightness 150   contrast 120   saturation 80           ║
║     thumbnail 256   convert to png/jpg/webp                 ║
║     crop 0 0 400 400                                        ║
║                                                              ║
║  📝 DOCX/PDF ACTIONS (after attaching document):            ║
║     summarize   translate to Hindi   fix grammar            ║
║     rewrite professionally   expand   format                ║
║                                                              ║
║  💻 CODE ACTIONS (after attaching code file):               ║
║     explain   fix bugs   improve   add comments             ║
║     convert to python                                       ║
║                                                              ║
║  🎨 IMAGE GEN    generate image of sunset over mountains    ║
║                  draw me a dragon   picture of a cat        ║
║  💻 CODE GEN     write code for snake game in python        ║
║  📄 EXPORT       save as docx  │  save as pdf               ║
╠══════════════════════════════════════════════════════════════╣
║  🎵 YOUTUBE     play <song>                                 ║
║  🌤️  WEATHER     weather in Delhi                            ║
║  🪙 CRYPTO      crypto                                      ║
║  🧮 MATH         calculate 55*12 | sqrt(144)                ║
║  📝 NOTES        note <text> | show notes                   ║
║  ✅ TODOS        todo <task> | done #3 | show todos         ║
║  ⏰ REMINDER     remind me in 5 minutes to drink water      ║
║  🔐 VAULT        vault store <label> <pwd> | vault get <n>  ║
║  🔒 PASSWORD     generate password of 24                    ║
║  🌐 WEB          search <query> | open github               ║
║  📰 NEWS         news                                       ║
║  ⏱️  TIMER        timer 25 minutes | pomodoro for Study      ║
║  💻 SYSTEM       cpu | memory | disk | battery | ip         ║
║  📸 SCREENSHOT   screenshot                                 ║
║  🔊 VOICE        voice on/off  │  F2=toggle  F3=listen      ║
║  🎭 THEME        theme omega|neon|holo|dark|matrix|cyber    ║
║  💻 POWER        shutdown | restart | sleep | lock          ║
║  📞 CALLS        call Rahul | whatsapp Priya saying hi      ║
║  🤖 AI           set api key | ai status | clear memory     ║
║  🎲 FUN          joke | fact | quote | flip coin | roll dice ║
╚══════════════════════════════════════════════════════════════╝"""

# ══════════════════════════════════════════════════════════════
#  COMMAND PROCESSOR
# ══════════════════════════════════════════════════════════════
def process_command(cmd):
    t0  = time.time()
    cmd = cmd.strip()
    if not cmd: return "", None
    low = cmd.lower()
    result = None; action = None

    # ── File path passed directly ─────────────────────────────
    if (os.path.exists(cmd) and os.path.isfile(cmd)) or \
       (re.match(r'^[A-Za-z]:\\', cmd) or cmd.startswith('/') or cmd.startswith('~')):
        fp = os.path.expanduser(cmd)
        if os.path.isfile(fp):
            result, _ = process_uploaded_file(fp, "")
    
    # ── Explicit process/analyze file command ─────────────────
    elif re.match(r'^(?:process|analyze|edit|fix|open)\s+file\s+(.+)', cmd, re.I):
        m = re.match(r'^(?:process|analyze|edit|fix|open)\s+file\s+(.+)', cmd, re.I)
        fp = m.group(1).strip().strip('"').strip("'")
        if os.path.exists(fp):
            result, _ = process_uploaded_file(fp, "")
        else:
            result = f"❌ File not found: {fp}"

    # ── Save as Document ──────────────────────────────────────
    elif any(low.startswith(p) for p in ("save as docx","save as pdf","export to word","export to pdf","save to docx","save to pdf","download as docx","download as pdf")):
        rows = db_exec("SELECT content FROM conversations WHERE role='ai' ORDER BY id DESC LIMIT 1")
        content = rows[0]["content"] if rows else "No recent AI response found."
        if 'pdf' in low:
            out = _save_pdf("SHIVA OMEGA Export", content)
        else:
            out = _save_docx("SHIVA OMEGA Export", content)
        _open_file(out)
        result = f"📄 Saved!\n   File: {Path(out).name}\n   Path: {out}\n   Opening..."

    # ── Time / Date ───────────────────────────────────────────
    elif re.search(r'\b(time|clock)\b', low):
        now = datetime.datetime.now()
        result = f"🕐 {now.strftime('%I:%M:%S %p')}  |  {now.strftime('%H:%M')} (24h)"
    elif re.search(r'\b(date|today)\b', low):
        result = f"📅 {datetime.datetime.now().strftime('%A, %B %d, %Y')}"
    elif re.search(r'\bcalendar\b', low):
        now = datetime.datetime.now()
        result = f"📅\n{calendar.month(now.year, now.month)}"

    # ── YouTube ───────────────────────────────────────────────
    elif m:=re.search(r'\b(?:play|watch)\s+(.+?)(?:\s+on\s+(?:youtube|yt))?\s*$',low):
        result = _play_youtube(m.group(1).strip())
    elif m:=re.search(r'\b(?:youtube|yt)\s+(.+)',low):
        result = _play_youtube(m.group(1).strip())

    # ── Maps ──────────────────────────────────────────────────
    elif m:=re.search(r'\b(?:maps?|directions?|navigate)\s+(?:to\s+|in\s+)?(.+)',low):
        loc = m.group(1).strip()
        webbrowser.open(f"https://www.google.com/maps/search/{urllib.parse.quote(loc)}")
        result = f"🗺️ Google Maps: '{loc}'"

    # ── Weather ───────────────────────────────────────────────
    elif m:=re.search(r'\bweather\s+(?:in\s+|at\s+|of\s+|for\s+)?([\w\s,]+)',low):
        result = _fetch_weather(m.group(1).strip())

    # ── Math ──────────────────────────────────────────────────
    elif m:=re.search(r'\b(?:calculate|compute|what is|solve|eval|calc)\s+(.+)',low):
        r2 = safe_math(m.group(1))
        result = r2 if r2 else (ask_ai(cmd) or f"Cannot compute: {m.group(1)}")
    elif re.match(r'^[\d\s\+\-\*\/\.\(\)\%\^]+$', cmd.strip()) and len(cmd.strip())>1:
        result = safe_math(cmd) or ask_ai(cmd) or "Cannot parse."

    # ── Unit Converter ────────────────────────────────────────
    elif m:=re.search(r'(\d+\.?\d*)\s*(km|kg|lb|lbs|mile|miles|meter|cm|inch|ft|feet|celsius|fahrenheit|gallon|litre)\s+(?:to|in)\s+(km|kg|lb|lbs|mile|miles|meter|cm|inch|ft|feet|celsius|fahrenheit|gallon|litre)',low):
        result = _convert_units(float(m.group(1)), m.group(2), m.group(3))

    # ── Notes ─────────────────────────────────────────────────
    elif m:=re.search(r'\b(?:note|remember|save|jot)\s+(.+)',low):
        db_run("INSERT INTO notes(ts,content) VALUES(?,?)",(datetime.datetime.now().isoformat(),m.group(1)))
        result = f'✓ Noted: "{m.group(1)}"'
    elif re.search(r'\b(?:show|list)\s+(?:my\s+)?notes?\b',low):
        rows = db_exec("SELECT ts,content FROM notes ORDER BY pinned DESC,id DESC LIMIT 20")
        result = "📝 Notes:\n"+("\n".join(f"  [{r['ts'][:10]}] {r['content'][:90]}" for r in rows) if rows else "  No notes yet.")
    elif re.search(r'\bclear\s+notes?\b',low):
        db_run("DELETE FROM notes"); result = "✓ Notes cleared."

    # ── Todo ──────────────────────────────────────────────────
    elif m:=re.search(r'^(?:todo|task|add task)\s+(.+)',low):
        db_run("INSERT INTO todos(ts,content,done,priority) VALUES(?,?,0,1)",(datetime.datetime.now().isoformat(),m.group(1)))
        result = f"✅ Todo added: '{m.group(1)}'"
    elif re.search(r'\b(?:show|list)\s+(?:my\s+)?(?:todos?|tasks?)\b',low):
        rows = db_exec("SELECT id,content,done FROM todos ORDER BY done,id DESC LIMIT 30")
        if not rows: result = "No todos yet."
        else: result = "📋 Todos:\n"+"\n".join(f"  {'✅' if r['done'] else '◻️'} [{r['id']}] {r['content'][:80]}" for r in rows)
    elif m:=re.search(r'\b(?:done|complete)\s+(?:todo|task)?\s*#?(\d+)',low):
        db_run("UPDATE todos SET done=1 WHERE id=?",(int(m.group(1)),))
        result = f"✅ Task #{m.group(1)} done!"

    # ── Reminder ──────────────────────────────────────────────
    elif m:=re.search(r'\bremind(?:er)?\s+(?:me\s+)?(?:in\s+)?(\d+)\s*(min|minute|hour|sec)\s+(?:to\s+|about\s+)?(.+)',low):
        n,unit,msg = int(m.group(1)),m.group(2),m.group(3)
        secs = n*(60 if unit.startswith("min") else 3600 if unit.startswith("hour") else 1)
        dt = (datetime.datetime.now()+datetime.timedelta(seconds=secs)).isoformat()
        db_run("INSERT INTO reminders(dt,message,done) VALUES(?,?,0)",(dt,msg))
        result = f"⏰ Reminder set: '{msg}' in {n} {unit}(s)"; action = ("reminder",secs,msg)

    # ── Diary ─────────────────────────────────────────────────
    elif m:=re.search(r'\bdiary\s+(?:entry\s+)?(.+)',low):
        db_run("INSERT INTO diary(date,content,mood) VALUES(?,?,?)",(datetime.date.today().isoformat(),m.group(1),"neutral"))
        result = "📔 Diary entry saved."
    elif re.search(r'\bshow\s+(?:my\s+)?diary\b',low):
        rows = db_exec("SELECT date,content FROM diary ORDER BY id DESC LIMIT 10")
        result = "📔 Diary:\n"+("\n".join(f"  [{r['date']}] {r['content'][:100]}" for r in rows) if rows else "  No entries.")

    # ── Flashcards ────────────────────────────────────────────
    elif m:=re.search(r'\badd\s+flashcard\s+(.+?)\s+=\s+(.+)',low):
        db_run("INSERT INTO flashcards(front,back,due) VALUES(?,?,?)",(m.group(1).strip(),m.group(2).strip(),datetime.date.today().isoformat()))
        result = f"✓ Flashcard added: Q: {m.group(1).strip()}"
    elif re.search(r'\b(?:quiz|review)\s+me\b',low):
        rows = db_exec("SELECT front,back FROM flashcards")
        if rows:
            card = random.choice(rows)
            result = f"📚 Quiz:\n  Q: {card['front']}\n  (Type 'answer: ...' or check CARDS tab)"
        else: result = "No flashcards yet. Add: add flashcard Q = A"

    # ── Vault ─────────────────────────────────────────────────
    elif m:=re.search(r'\bvault\s+store\s+([\w\-\.]+)\s+(.+)',low):
        enc = base64.b64encode(m.group(2).strip().encode()).decode()
        db_run("INSERT OR REPLACE INTO vault(label,encrypted,ts) VALUES(?,?,?)",(m.group(1),enc,datetime.datetime.now().isoformat()))
        result = f"🔐 Stored '{m.group(1)}' in vault."
    elif m:=re.search(r'\bvault\s+get\s+([\w\-\.]+)',low):
        rows = db_exec("SELECT encrypted FROM vault WHERE label=?",(m.group(1),))
        if rows:
            try: result = f"🔐 {m.group(1)}:\n  {base64.b64decode(rows[0]['encrypted']).decode()}"
            except: result = "Decryption failed."
        else: result = f"No entry for '{m.group(1)}'."
    elif re.search(r'\bvault\s+list\b',low):
        rows = db_exec("SELECT label FROM vault ORDER BY ts DESC")
        result = "🔐 Vault:\n"+("\n".join(f"  ◈ {r['label']}" for r in rows) if rows else "  Empty.")

    # ── Password ──────────────────────────────────────────────
    elif m:=re.search(r'\b(?:generate|create)\s+(?:strong\s+|secure\s+)?password\s+(?:of\s+|with\s+)?(\d+)',low):
        n = min(int(m.group(1)),128); alpha=string.ascii_letters+string.digits+"!@#$%^&*()_+-="
        result = f"🔐 Password ({n}):\n  {''.join(secrets.choice(alpha) for _ in range(n))}"
    elif re.search(r'\b(?:generate|create)\s+(?:strong\s+|secure\s+)?password\b',low):
        alpha=string.ascii_letters+string.digits+"!@#$%^&*()_+-="
        result = f"🔐 Password:\n  {''.join(secrets.choice(alpha) for _ in range(20))}"

    # ── Crypto / News / System ────────────────────────────────
    elif re.search(r'\bcrypto\b|\b(bitcoin|ethereum|btc|eth)\b',low): result = _fetch_crypto()
    elif re.search(r'\bnews\b|\bheadlines\b',low): result = _fetch_news()
    elif re.search(r'\bcpu\b',low):
        if PSU_OK: result = f"CPU: {psutil.cpu_percent(interval=0.5)}%  ({psutil.cpu_count(logical=False)} cores)"
        else: result = "pip install psutil"
    elif re.search(r'\b(memory|ram)\b',low):
        if PSU_OK: v=psutil.virtual_memory(); result=f"RAM: {v.percent}%  ({v.used/1e9:.1f}/{v.total/1e9:.1f}GB)"
        else: result = "pip install psutil"
    elif re.search(r'\b(disk|storage)\b',low):
        if PSU_OK:
            lines = ["Disk:"]
            for p in psutil.disk_partitions()[:4]:
                try: u=psutil.disk_usage(p.mountpoint); lines.append(f"  {p.mountpoint}: {u.percent}% ({u.used/1e9:.1f}/{u.total/1e9:.1f}GB)")
                except: pass
            result = "\n".join(lines)
        else: result = "pip install psutil"
    elif re.search(r'\bbattery\b',low):
        if PSU_OK: b=psutil.sensors_battery(); result=f"🔋 {b.percent:.0f}% {'⚡ Charging' if b.power_plugged else ''}" if b else "No battery."
        else: result = "pip install psutil"
    elif re.search(r'\bip\b|\bmy\s+ip\b',low):
        try:
            s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); s.connect(("8.8.8.8",80))
            ip=s.getsockname()[0]; s.close()
        except: ip="N/A"
        result = f"🌐 Local IP: {ip}"

    # ── Screenshot ────────────────────────────────────────────
    elif re.search(r'\bscreenshot\b',low): result = _screenshot()

    # ── Volume / Brightness ───────────────────────────────────
    elif re.search(r'\bvolume\s+up\b|\blouder\b',low): _vol("up"); result="🔊 Volume ↑"
    elif re.search(r'\bvolume\s+down\b|\bquieter\b',low): _vol("down"); result="🔉 Volume ↓"
    elif re.search(r'\bmute\b',low): _vol("mute"); result="🔇 Muted"
    elif m:=re.search(r'\bset\s+volume\s+(?:to\s+)?(\d+)',low): result=sc_volume(int(m.group(1)))
    elif m:=re.search(r'\bbrightness\s+(?:to\s+)?(\d+)',low): result=sc_brightness(int(m.group(1)))

    # ── Power ─────────────────────────────────────────────────
    elif re.search(r'\bshutdown\b|\bshut\s+down\b',low): _run("shutdown /s /t 5" if _WIN else "shutdown -h now"); result="💻 Shutting down..."
    elif re.search(r'\brestart\b|\breboot\b',low): _run("shutdown /r /t 5" if _WIN else "reboot"); result="🔄 Restarting..."
    elif re.search(r'\bsleep\b|\bsuspend\b',low):
        if _WIN: _run("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
        elif _MAC: _run("pmset sleepnow")
        else: _run("systemctl suspend")
        result = "😴 Sleeping..."
    elif re.search(r'\block\s+(screen|pc|computer)\b',low):
        if _WIN:
            try: import ctypes; ctypes.windll.user32.LockWorkStation()
            except: _run("rundll32.exe user32.dll,LockWorkStation")
        result = "🔒 Screen locked."

    # ── Wi-Fi / Bluetooth ─────────────────────────────────────
    elif m:=re.search(r'\bwi[- ]?fi\s+(on|off|enable|disable)\b',low):
        on = m.group(1).lower() in ("on","enable")
        if _WIN: _run(f'netsh interface set interface "Wi-Fi" {"enable" if on else "disable"}')
        elif _MAC: _run(f"networksetup -setairportpower en0 {'on' if on else 'off'}")
        else: _run(f"nmcli radio wifi {'on' if on else 'off'}")
        result = f"📶 Wi-Fi → {'ON' if on else 'OFF'}"
    elif m:=re.search(r'\bbluetooth\s+(on|off|enable|disable)\b',low):
        on = m.group(1).lower() in ("on","enable")
        if _MAC: _run(f"blueutil -p {'1' if on else '0'}")
        result = f"🔵 Bluetooth → {'ON' if on else 'OFF'}"

    # ── Apps ──────────────────────────────────────────────────
    elif m:=re.search(r'\b(?:launch|open|start|run)\s+(?:the\s+)?([a-z][\w\s]{1,25})(?:\s+app)?\s*$',low):
        app = m.group(1).strip()
        skip = {"a","the","file","folder","url","web","note","todo","diary","vault","maps","news","calc","help","my"}
        if app not in skip and "http" not in app: result = sc_open_app(app)

    # ── Downloads ─────────────────────────────────────────────
    elif m:=re.search(r'\bdownload\s+(https?://\S+)',low):
        url = m.group(1); fname = url.split("/")[-1].split("?")[0] or "download.bin"
        out = Path.home()/"Downloads"/fname; out.parent.mkdir(exist_ok=True)
        def _dl():
            try:
                r3 = requests.get(url,stream=True,timeout=60,headers={"User-Agent":"Mozilla/5.0"})
                with open(str(out),"wb") as f:
                    for chunk in r3.iter_content(8192):
                        if chunk: f.write(chunk)
            except: pass
        threading.Thread(target=_dl,daemon=True).start()
        result = f"⬇️ Downloading: {fname}"

    # ── Open Folder ───────────────────────────────────────────
    elif re.search(r'\bopen\s+downloads?\b',low):
        p = str(Path.home()/"Downloads")
        if _WIN: _run(f'explorer "{p}"')
        elif _MAC: _run(f'open "{p}"')
        else: _run(f'xdg-open "{p}"')
        result = f"📁 Opened Downloads"
    elif re.search(r'\bopen\s+desktop\b',low):
        p = str(Path.home()/"Desktop")
        if _WIN: _run(f'explorer "{p}"')
        result = "📁 Opened Desktop"

    # ── Hash / Encode ─────────────────────────────────────────
    elif m:=re.search(r'\bhash\s+(?:(sha256|sha512|sha1|md5)\s+)?(.+)',low):
        text=m.group(2); algo=m.group(1) or "sha256"
        fns={"sha256":hashlib.sha256,"sha512":hashlib.sha512,"sha1":hashlib.sha1,"md5":hashlib.md5}
        result=f"🔑 {algo.upper()}:\n  {fns.get(algo,hashlib.sha256)(text.encode()).hexdigest()}"
    elif m:=re.search(r'\bbase64\s+encode\s+(.+)',low):
        result=f"📦 Encoded:\n  {base64.b64encode(m.group(1).encode()).decode()}"
    elif m:=re.search(r'\bbase64\s+decode\s+(.+)',low):
        try: result=f"📦 Decoded:\n  {base64.b64decode(m.group(1).encode()).decode()}"
        except: result="❌ Invalid Base64."

    # ── Contacts / Comms ──────────────────────────────────────
    elif low.startswith("add contact "):
        rest=low[12:].strip(); name=rest.split()[0]
        pm=re.search(r"phone\s+([+\d\s-]+)",rest); phone=pm.group(1).strip() if pm else ""
        em=re.search(r"email\s+([\w.@+]+)",rest);  email=em.group(1).strip() if em else ""
        result = contact_add(name, phone, email)
    elif any(p in low for p in ("show contacts","list contacts")):
        rows = contact_list()
        result = (f"Contacts ({len(rows)}):\n"+"".join(f"  {r[0]}" + (f"  ph:{r[1]}" if r[1] else "")+(f"  em:{r[2]}" if r[2] else "")+"\n" for r in rows)) if rows else "No contacts yet."
    elif low.startswith(("call ","dial ")):
        target=re.sub(r'^(?:call|dial)\s+','',low).strip()
        c = contact_get(target)
        number = re.sub(r"[^+0-9]","",c.get("phone") or c.get("whatsapp","")) if c else re.sub(r"[^+0-9]","",target)
        webbrowser.open("tel:"+number if number else "https://wa.me/")
        result = f"📞 Calling {target}..."
    elif "whatsapp" in low:
        m2=re.search(r"whatsapp\s+(.+?)\s+(?:saying|say)\s+(.+)",low)
        if m2: result=comm_whatsapp(m2.group(1).strip(),m2.group(2).strip())
        else: result=comm_whatsapp(low.replace("whatsapp","").strip())
    elif low.startswith(("email ","mail ")):
        m2=re.search(r"^(?:email|mail)\s+(.+?)(?:\s+subject\s+(.+?))?(?:\s+(?:saying|body)\s+(.+))?$",low)
        if m2: result=comm_email(m2.group(1).strip(),m2.group(2) or "",m2.group(3) or "")
        else: result=comm_email(re.sub(r'^(?:email|mail)\s+','',low).strip())
    elif "google meet" in low or "start meet" in low:
        webbrowser.open("https://meet.google.com/new"); result="📹 Starting Google Meet..."
    elif "zoom" in low:
        webbrowser.open("https://zoom.us/start/videomeeting"); result="📹 Starting Zoom..."

    # ── Greetings ─────────────────────────────────────────────
    elif re.search(r'\b(hello|hi|hey|namaste|hola|sup)\b',low):
        h=datetime.datetime.now().hour
        g="Good morning" if h<12 else "Good afternoon" if h<17 else "Good evening"
        result=f"{g}! SHIVA OMEGA v16.0 ready. ⬡  (Type 'help' for commands)"
    elif re.search(r'\bhow\s+are\s+you\b',low): result="All quantum neural pathways optimal. Ready. ⬡"
    elif re.search(r'\b(thank|thanks|thx)\b',low): result=random.choice(["Always. ⬡","My pleasure. ⬡","Anytime! ⬡"])
    elif re.search(r'\b(bye|goodbye|exit|quit)\b',low):
        result="Goodbye. SHIVA OMEGA v16.0 stands by. 5020 out. 👋"; action=("exit",)

    # ── Fun ───────────────────────────────────────────────────
    elif re.search(r'\bjoke\b',low):
        result=random.choice([
            "Why do programmers prefer dark mode? Because light attracts bugs! 🐛",
            "An AI walks into therapy. 'My problem: I know too much.'",
            "Why did the dev go broke? He used up all his cache. 💸",
            "There are 10 types of people: those who understand binary, and those who don't.",
        ])
    elif re.search(r'\bfact\b',low):
        result="💡 "+random.choice([
            "Honey never spoils — 3000-year-old Egyptian honey was still edible.",
            "Octopuses have 3 hearts, blue blood, and 9 brains.",
            "The first computer bug was a literal moth found in a relay in 1947.",
        ])
    elif re.search(r'\bquote\b',low):
        result="✨ "+random.choice([
            '"The best way to predict the future is to invent it." — Alan Kay',
            '"Any sufficiently advanced technology is indistinguishable from magic." — Clarke',
        ])
    elif re.search(r'\bflip\s+coin\b',low): result=f"🪙 {'HEADS' if random.random()>0.5 else 'TAILS'}!"
    elif m:=re.search(r'\broll\s+(?:a?\s+)?(?:(\d+)[- ]sided\s+)?(?:dice?|die)\b',low):
        sides=int(m.group(1)) if m.group(1) else 6
        result=f"🎲 Rolled d{sides}: **{random.randint(1,sides)}**"
    elif re.search(r'\bmotivate\b',low):
        result=random.choice([
            "OMEGA analysis: Potential = ∞. Limit = 0. Execute. ⚡",
            "Every master was once a disaster. The only variable: persistence. 🔥",
        ])

    # ── Search / Web ──────────────────────────────────────────
    elif m:=re.search(r'\b(?:search|google)\s+(?:for\s+)?(.+)',low):
        q=m.group(1).strip(); webbrowser.open(f"https://www.google.com/search?q={urllib.parse.quote(q)}")
        result=f"🔍 Searching: '{q}'"
    elif m:=re.search(r'\bwikipedia\s+(.+)',low):
        q=m.group(1).strip(); webbrowser.open(f"https://en.wikipedia.org/wiki/{urllib.parse.quote(q.replace(' ','_'))}")
        result=f"📖 Wikipedia: '{q}'"
    elif m:=re.search(r'\b(?:open|visit)\s+(https?://\S+)',low):
        webbrowser.open(m.group(1)); result=f"🌐 Opened: {m.group(1)}"

    # ── Timer ─────────────────────────────────────────────────
    elif m:=re.search(r'\btimer\s+(?:for\s+)?(\d+)\s*(min|minute|sec|second|hour)',low):
        n,unit=int(m.group(1)),m.group(2)
        secs=n*(1 if unit.startswith("sec") else 3600 if unit.startswith("hour") else 60)
        result=f"⏱️ Timer: {n} {unit}(s)!"; action=("timer",secs,False,"Timer")
    elif m:=re.search(r'\bpomodoro\s+(?:for\s+)?(.+)',low):
        task=m.group(1).strip(); result=f"🍅 Pomodoro: {task}"; action=("pomodoro",25*60,True,task)

    # ── Settings ──────────────────────────────────────────────
    elif re.search(r'\bclear\s+(?:memory|history|context)\b',low):
        with _ai_lock: _ai_history.clear(); result="✓ AI memory cleared."
    elif re.search(r'\b(help|commands?)\b',low): result=HELP_TEXT
    elif m:=re.search(r'\btheme\s+(omega|neon|holo|dark|matrix|cyber|sunset)',low):
        result=f"__THEME_{m.group(1).upper()}__"
    elif re.search(r'\bvoice\s+on\b|\bspeak\b',low): result="__VOICE_ON__"
    elif re.search(r'\bvoice\s+off\b|\bsilent\b|\bshut\s+up\b',low): result="__VOICE_OFF__"
    elif re.search(r'\blisten\b|\bmic\b|\bvoice\s+input\b',low): result="__START_LISTEN__"
    elif re.search(r'\bcalculator\b|\bcalc\b',low): result="__SHOW_CALC__"
    elif re.search(r'\bset\s+api\s+key\b|\bapi\s+key\b',low): result="__SHOW_API__"
    elif re.search(r'\btopmost\b|\balways\s+on\s+top\b',low): result="__TOGGLE_TOPMOST__"
    elif re.search(r'\bminimize\b|\bhide\b',low): result="__MINIMIZE__"
    elif re.search(r'\bmaximize\b|\bfullscreen\b',low): result="__MAXIMIZE__"
    elif m2:=re.search(r'\bfont\s+(?:size\s+)?(\d+)',low): result=f"__FONT_{m2.group(1)}__"
    elif re.search(r'\bai\s+status\b|\bcheck\s+ai\b',low):
        ck=_env_key("ANTHROPIC_API_KEY"); gk=_env_key("GEMINI_API_KEY"); ol=_ollama_running()
        result="\n".join([
            "AI Engine Status:",
            f"  Claude  : {'key:'+ck[:8]+'...' if ck else 'No key'}",
            f"  Gemini  : {'key set' if gk else 'No key (free @ aistudio.google.com)'}",
            f"  Ollama  : {'RUNNING' if ol else 'Offline'}",
            f"  Active  : {_ai_provider}  │  Calls: {_ai_calls}",
        ])

    # ── Code Generation ───────────────────────────────────────
    elif any(low.startswith(p) for p in (
            "write code","generate code","create code","code for","write a program",
            "write python","write javascript","write html","write java","write sql",
            "generate python","generate javascript","generate html",
            "make a website","build a website","write a function",
            "make a game","write a game","build a game","write a script","write bash",
        )):
        result, fpath = generate_code(cmd); action=("code",cmd)

    # ── Image Generation ──────────────────────────────────────
    elif any(low.startswith(p) for p in (
            "generate image","create image","make image","draw image",
            "generate a image","draw me","paint me","draw a","paint a",
            "image of","picture of","photo of","generate art","create art",
            "make art","ai art","imagine ","generate photo","create photo",
        )):
        img_prompt = low
        for prefix in ("generate image of","create image of","draw me a","draw me",
                        "paint me a","paint me","draw a","paint a","image of",
                        "picture of","photo of","generate image","create image",
                        "make image","generate art","create art","make art",
                        "ai art","imagine","generate photo","create photo"):
            if img_prompt.startswith(prefix):
                img_prompt = img_prompt[len(prefix):].strip(); break
        if not img_prompt: img_prompt = cmd
        result, out_path = generate_image(img_prompt); action=("image",img_prompt)

    # ── AI Fallback ───────────────────────────────────────────
    if result is None:
        ai = ask_ai(cmd)
        _ai_err = ("Ollama not","Cannot","❌")
        if ai and not any(str(ai).startswith(p) for p in _ai_err):
            webbrowser.open("https://www.google.com/search?q=" + urllib.parse.quote(cmd))
            result = str(ai) + "\n\n🔍 Also opened Google for reference."
        else:
            webbrowser.open("https://www.google.com/search?q=" + urllib.parse.quote(cmd))
            result = f"🔍 Opened Google for: \"{cmd}\"\n  Add API key for direct AI answers."

    ms = int((time.time()-t0)*1000)
    db_run("INSERT INTO cmd_log(ts,cmd,response,duration_ms) VALUES(?,?,?,?)",
           (datetime.datetime.now().isoformat(), cmd, str(result)[:200], ms))
    return str(result), action


# ══════════════════════════════════════════════════════════════
#  PARTICLES
# ══════════════════════════════════════════════════════════════
class Particle:
    __slots__=['x','y','vx','vy','size','color','life','max_life','tw','mode','orb_r','orb_a','orb_spd','pcx','pcy']
    def __init__(self,W,H,cx=0,cy=0): self.pcx=cx; self.pcy=cy; self.reset(W,H)
    def reset(self,W,H):
        self.mode=random.choice(['orbit','orbit','float','sparkle','rise'])
        self.color=random.choice([C["accent"],C["accent2"],C["accent3"],C["accent4"],C["accent5"]])
        self.life=0; self.max_life=random.randint(90,500)
        self.tw=random.uniform(0,math.pi*2); self.size=random.uniform(0.8,3.0)
        if self.mode=='orbit':
            self.orb_r=random.uniform(35,118); self.orb_a=random.uniform(0,math.pi*2)
            self.orb_spd=random.uniform(0.01,0.04)*random.choice([-1,1])
            self.x=self.pcx+self.orb_r*math.cos(self.orb_a)
            self.y=self.pcy+self.orb_r*math.sin(self.orb_a); self.vx=self.vy=0
        elif self.mode=='rise':
            self.x=random.uniform(self.pcx-55,self.pcx+55); self.y=H
            ang=random.uniform(-0.4,0.4)-math.pi/2; spd=random.uniform(0.3,0.9)
            self.vx=math.cos(ang)*spd; self.vy=math.sin(ang)*spd
        else:
            self.x=random.uniform(0,W); self.y=random.uniform(0,H)
            ang=random.uniform(0,math.pi*2); spd=random.uniform(0.1,0.5)
            self.vx=math.cos(ang)*spd; self.vy=math.sin(ang)*spd-0.2
        self.orb_r=getattr(self,'orb_r',0); self.orb_a=getattr(self,'orb_a',0); self.orb_spd=getattr(self,'orb_spd',0)

# ══════════════════════════════════════════════════════════════
#  CALCULATOR
# ══════════════════════════════════════════════════════════════
class CalcWindow(tk.Toplevel):
    def __init__(self,parent):
        super().__init__(parent); self.title("Calculator — SHIVA OMEGA")
        self.configure(bg=C["panel"]); self.geometry("290x420")
        self.resizable(False,False); self.attributes("-topmost",True)
        self._expr=""; self._val="0"; self._hist=[]; self._build()
    def _build(self):
        tk.Label(self,text="🧮  OMEGA CALCULATOR",bg=C["panel"],fg=C["accent"],font=("Consolas",10,"bold")).pack(pady=(10,2))
        df=tk.Frame(self,bg=C["surface2"],pady=4); df.pack(fill="x",padx=10,pady=4)
        self._ehist=tk.Label(df,text="",bg=C["surface2"],fg=C["textdim"],font=("Consolas",8),anchor="e"); self._ehist.pack(fill="x",padx=10)
        self._elbl=tk.Label(df,text="",bg=C["surface2"],fg=C["textmid"],font=("Consolas",9),anchor="e"); self._elbl.pack(fill="x",padx=10)
        self._vlbl=tk.Label(df,text="0",bg=C["surface2"],fg=C["texthi"],font=("Consolas",24,"bold"),anchor="e"); self._vlbl.pack(fill="x",padx=10,pady=(0,4))
        layout=[["MC","MR","MS","C","⌫"],["7","8","9","÷","sin"],["4","5","6","×","cos"],["1","2","3","−","√"],["±","0",".","+"," ="]]
        bf=tk.Frame(self,bg=C["panel"]); bf.pack(fill="both",expand=True,padx=8,pady=(0,8))
        self._mem=0
        for ri,row in enumerate(layout):
            for ci,k in enumerate(row):
                kk=k.strip()
                if kk in ("÷","×","−","+","="): bg2=C["accent"]; fg2=C["bg"]
                elif kk in ("sin","cos","√"): bg2=C["accent2"]; fg2=C["bg"]
                elif kk in ("MC","MR","MS"): bg2=C["border2"]; fg2=C["texthi"]
                elif kk=="C": bg2=C["surface"]; fg2=C["danger"]
                elif kk=="⌫": bg2=C["surface"]; fg2=C["warn"]
                else: bg2=C["surface2"]; fg2=C["texthi"]
                span=2 if k.startswith(" ") else 1
                b=tk.Button(bf,text=kk,bg=bg2,fg=fg2,font=("Consolas",12,"bold"),relief="flat",bd=0,cursor="hand2",command=lambda x=kk:self._key(x),activebackground=C["border2"],activeforeground=C["texthi"])
                b.grid(row=ri,column=ci,columnspan=span,padx=2,pady=2,sticky="nsew")
        for c in range(5): bf.columnconfigure(c,weight=1)
        for r in range(5): bf.rowconfigure(r,weight=1)
        self.bind("<Key>",self._kboard)
    def _kboard(self,e):
        k=e.char
        if k in "0123456789.+-*/()": self._key(k)
        elif k=="\r": self._key("=")
        elif k=="\x08": self._key("⌫")
    def _key(self,k):
        if k=="C": self._expr=""; self._val="0"
        elif k=="⌫": self._val=self._val[:-1] or "0"
        elif k in ("sin","cos","√"):
            try:
                v=float(self._val)
                if k=="sin": self._val=str(round(math.sin(math.radians(v)),8))
                elif k=="cos": self._val=str(round(math.cos(math.radians(v)),8))
                elif k=="√": self._val=str(round(math.sqrt(v),8))
            except: self._val="Error"
        elif k=="MS": self._mem=float(self._val or 0)
        elif k=="MR": self._val=str(self._mem)
        elif k=="MC": self._mem=0
        elif k=="=":
            try:
                full=(self._expr+self._val).replace("×","*").replace("÷","/").replace("−","-")
                r=eval(full,{"__builtins__":{}},{"__builtins__":{}})
                v=int(r) if isinstance(r,float) and r==int(r) else round(r,10)
                self._hist.append(f"{full}={v}"); self._hist=self._hist[-5:]
                self._ehist.config(text=" | ".join(self._hist[-2:]))
                self._val=str(v); self._expr=""
            except: self._val="Error"; self._expr=""
        elif k in "÷×−+": self._expr=self._expr+self._val+k; self._val="0"
        elif k=="±": self._val=("-"+self._val if not self._val.startswith("-") else self._val[1:]) if self._val!="0" else "0"
        else:
            if k=="." and "." in self._val: pass
            else: self._val=("" if self._val=="0" else self._val)+k
        self._elbl.config(text=self._expr); self._vlbl.config(text=self._val[:16])

# ══════════════════════════════════════════════════════════════
#  FLASHCARD WINDOW
# ══════════════════════════════════════════════════════════════
class FlashcardWindow(tk.Toplevel):
    def __init__(self,parent,cards):
        super().__init__(parent); self.title("Flashcard Quiz — SHIVA OMEGA")
        self.configure(bg=C["panel"]); self.geometry("500x340")
        self.resizable(True,False); self.attributes("-topmost",True)
        self._cards=list(cards); self._idx=0; self._correct=0; self._wrong=0
        random.shuffle(self._cards); self._build(); self._show()
    def _build(self):
        tk.Label(self,text="📚 FLASHCARD QUIZ",bg=C["panel"],fg=C["accent"],font=("Consolas",13,"bold")).pack(pady=(12,2))
        self._prog=tk.Label(self,text="",bg=C["panel"],fg=C["textdim"],font=("Consolas",9)); self._prog.pack()
        self._score=tk.Label(self,text="✅ 0   ❌ 0",bg=C["panel"],fg=C["accent4"],font=("Consolas",9,"bold")); self._score.pack()
        qf=tk.Frame(self,bg=C["surface"],padx=16,pady=16); qf.pack(fill="x",padx=16,pady=8)
        self._qlbl=tk.Label(qf,text="",bg=C["surface"],fg=C["accent2"],font=("Consolas",12,"bold"),wraplength=440,justify="center"); self._qlbl.pack()
        self._albl=tk.Label(self,text="",bg=C["panel"],fg=C["accent5"],font=("Consolas",12,"bold"),wraplength=440,justify="center"); self._albl.pack(pady=6)
        bf=tk.Frame(self,bg=C["panel"]); bf.pack(pady=6)
        self._rbtn=tk.Button(bf,text="REVEAL",bg=C["accent"],fg=C["bg"],font=("Consolas",10,"bold"),relief="flat",bd=0,padx=16,pady=7,cursor="hand2",command=self._reveal); self._rbtn.pack(side="left",padx=4)
        self._cbtn=tk.Button(bf,text="✅ CORRECT",bg=C["green"],fg=C["bg"],font=("Consolas",10,"bold"),relief="flat",bd=0,padx=12,pady=7,cursor="hand2",command=lambda:self._rate(True),state="disabled"); self._cbtn.pack(side="left",padx=4)
        self._wbtn=tk.Button(bf,text="❌ WRONG",bg=C["danger"],fg=C["texthi"],font=("Consolas",10,"bold"),relief="flat",bd=0,padx=12,pady=7,cursor="hand2",command=lambda:self._rate(False),state="disabled"); self._wbtn.pack(side="left",padx=4)
        tk.Button(bf,text="CLOSE",bg=C["surface2"],fg=C["textmid"],font=("Consolas",10,"bold"),relief="flat",bd=0,padx=12,pady=7,cursor="hand2",command=self.destroy).pack(side="left",padx=4)
    def _show(self):
        if self._idx>=len(self._cards):
            pct=int(self._correct/(self._correct+self._wrong)*100) if (self._correct+self._wrong) else 0
            self._qlbl.config(text=f"Quiz complete! 🎉\n{self._correct}/{len(self._cards)} correct ({pct}%)")
            self._albl.config(text=""); self._rbtn.config(state="disabled"); return
        c=self._cards[self._idx]
        self._qlbl.config(text=c["front"]); self._albl.config(text="")
        self._prog.config(text=f"Card {self._idx+1} of {len(self._cards)}")
        self._score.config(text=f"✅ {self._correct}   ❌ {self._wrong}")
        self._rbtn.config(state="normal"); self._cbtn.config(state="disabled"); self._wbtn.config(state="disabled")
    def _reveal(self):
        self._albl.config(text=self._cards[self._idx]["back"])
        self._rbtn.config(state="disabled"); self._cbtn.config(state="normal"); self._wbtn.config(state="normal")
    def _rate(self,correct):
        c=self._cards[self._idx]
        if correct: self._correct+=1; db_run("UPDATE flashcards SET correct=correct+1,reviews=reviews+1 WHERE front=?",(c["front"],))
        else: self._wrong+=1; db_run("UPDATE flashcards SET wrong=wrong+1,reviews=reviews+1 WHERE front=?",(c["front"],))
        self._idx+=1; self._show()


# ══════════════════════════════════════════════════════════════
#  FILE PROCESSOR DIALOG — full-featured
# ══════════════════════════════════════════════════════════════
class FileProcessorDialog(tk.Toplevel):
    def __init__(self, parent, filepath=None, callback=None):
        super().__init__(parent)
        self.title("📎  File Processor — SHIVA OMEGA v16.0")
        self.configure(bg=C["panel"]); self.geometry("640x560")
        self.resizable(True, True); self.attributes("-topmost", True)
        self._callback   = callback
        self._last_result = ""
        self._last_out    = None
        self._build()
        if filepath: self._load_file(filepath)

    def _build(self):
        # Header
        tk.Label(self, text="📎  FILE PROCESSOR  ◈  SHIVA OMEGA v16.0",
                 bg=C["panel"], fg=C["accent"], font=("Consolas",12,"bold")).pack(pady=(14,2))
        tk.Label(self, text="Open any file: Image • Video • DOCX • PDF • Code • CSV",
                 bg=C["panel"], fg=C["textdim"], font=("Consolas",8)).pack()

        # File row
        fr = tk.Frame(self, bg=C["surface2"]); fr.pack(fill="x", padx=14, pady=6)
        self._fp_var = tk.StringVar()
        self._fp_entry = tk.Entry(fr, textvariable=self._fp_var, bg=C["surface"], fg=C["texthi"],
                                  font=("Consolas",9), relief="flat", bd=0)
        self._fp_entry.pack(side="left", fill="x", expand=True, padx=8, ipady=6)
        tk.Button(fr, text="📂 BROWSE", bg=C["accent"], fg=C["bg"],
                  font=("Consolas",9,"bold"), relief="flat", bd=0,
                  padx=12, pady=6, cursor="hand2", command=self._browse
                  ).pack(side="right", padx=4, pady=4)

        # Instruction row
        tk.Label(self, text="Instruction (optional — or leave blank for file info):",
                 bg=C["panel"], fg=C["textmid"], font=("Consolas",8)).pack(anchor="w", padx=16)
        self._inst_var = tk.StringVar()
        self._inst = tk.Entry(self, textvariable=self._inst_var, bg=C["surface2"], fg=C["texthi"],
                              font=("Consolas",10), relief="flat", bd=0)
        self._inst.pack(fill="x", padx=14, ipady=6, pady=(2,4))

        # Quick action buttons
        qf = tk.Frame(self, bg=C["panel"]); qf.pack(fill="x", padx=14, pady=2)
        quick_actions = [
            ("Summarize","summarize"),("Fix Grammar","fix grammar"),
            ("Translate Hindi","translate to Hindi"),("Grayscale","grayscale"),
            ("Resize 50%","resize to 50%"),("Rotate 90°","rotate 90"),
            ("Blur","blur 5"),("Sharpen","sharpen"),("Edges","edges"),
            ("Extract Audio","extract audio"),("Thumbnail","thumbnail"),
            ("Explain Code","explain"),("Fix Bugs","fix bugs"),
            ("Add Comments","add comments"),("Optimize","improve and optimize"),
        ]
        for i, (lbl, cmd) in enumerate(quick_actions):
            tk.Button(qf, text=lbl, bg=C["surface2"], fg=C["accent2"],
                      font=("Consolas",7,"bold"), relief="flat", bd=0,
                      padx=5, pady=3, cursor="hand2",
                      command=lambda c=cmd: (self._inst_var.set(c))
                      ).grid(row=i//5, column=i%5, padx=1, pady=1, sticky="ew")
        for c in range(5): qf.columnconfigure(c, weight=1)

        # Result display
        self._result_txt = scrolledtext.ScrolledText(
            self, bg=C["surface"], fg=C["texthi"], font=("Consolas",9),
            height=8, relief="flat", bd=0, padx=8, pady=6,
            state="disabled", wrap="word")
        self._result_txt.pack(fill="both", expand=True, padx=14, pady=6)

        # Image preview canvas (hidden by default)
        self._img_canvas = tk.Label(self, bg=C["surface"], cursor="hand2")

        # Action buttons
        bf = tk.Frame(self, bg=C["panel"]); bf.pack(pady=8)
        tk.Button(bf, text="⚡ PROCESS", bg=C["accent3"], fg=C["bg"],
                  font=("Consolas",11,"bold"), relief="flat", bd=0, padx=16, pady=8,
                  cursor="hand2", command=self._process).pack(side="left", padx=6)
        tk.Button(bf, text="💾 SAVE AS DOCX", bg=C["gold"], fg=C["bg"],
                  font=("Consolas",9,"bold"), relief="flat", bd=0, padx=10, pady=8,
                  cursor="hand2", command=self._export_docx).pack(side="left", padx=4)
        tk.Button(bf, text="📄 SAVE AS PDF", bg=C["accent2"], fg=C["bg"],
                  font=("Consolas",9,"bold"), relief="flat", bd=0, padx=10, pady=8,
                  cursor="hand2", command=self._export_pdf).pack(side="left", padx=4)
        tk.Button(bf, text="📂 OPEN OUTPUT", bg=C["accent5"], fg=C["bg"],
                  font=("Consolas",9,"bold"), relief="flat", bd=0, padx=10, pady=8,
                  cursor="hand2", command=self._open_output).pack(side="left", padx=4)
        tk.Button(bf, text="✖ CLOSE", bg=C["surface2"], fg=C["textmid"],
                  font=("Consolas",9,"bold"), relief="flat", bd=0, padx=10, pady=8,
                  cursor="hand2", command=self.destroy).pack(side="left", padx=4)

    def _browse(self):
        fp = filedialog.askopenfilename(
            title="Select a file to process",
            filetypes=[
                ("All Files","*.*"),
                ("Images","*.jpg *.jpeg *.png *.bmp *.gif *.webp *.tiff"),
                ("Videos","*.mp4 *.avi *.mov *.mkv *.wmv"),
                ("Documents","*.docx *.pdf *.txt"),
                ("Code","*.py *.js *.html *.css *.java *.cpp *.ts"),
                ("Data","*.csv *.xlsx"),
            ])
        if fp: self._load_file(fp)

    def _load_file(self, fp):
        self._fp_var.set(fp)
        ftype = detect_file_type(fp)
        size  = os.path.getsize(fp) // 1024
        self._write_result(
            f"📎  {Path(fp).name}\n"
            f"   Type : {ftype.upper()}  │  Size: {size} KB\n"
            f"   Ready to process! Choose an action or type an instruction above.\n"
        )
        # Show image preview if it's an image
        if ftype == 'image' and PIL_OK:
            try:
                img = Image.open(fp); img.thumbnail((600, 200))
                photo = ImageTk.PhotoImage(img)
                self._img_canvas.config(image=photo); self._img_canvas.image = photo
                self._img_canvas.pack(padx=14, pady=2)
            except: pass

    def _write_result(self, text):
        self._result_txt.config(state="normal")
        self._result_txt.delete("1.0","end")
        self._result_txt.insert("1.0", text)
        self._result_txt.config(state="disabled")
        self._last_result = text

    def _process(self):
        fp = self._fp_var.get().strip()
        if not fp or not os.path.exists(fp):
            messagebox.showerror("Error","File not found!",parent=self); return
        inst = self._inst_var.get().strip()
        self._write_result("⏳ Processing... please wait...")

        def _run():
            result, out_path = process_uploaded_file(fp, inst)
            self._last_out = out_path
            self.after(0, lambda: self._write_result(result))
            # Show new image if output is an image
            if out_path and detect_file_type(out_path) == 'image' and PIL_OK:
                try:
                    img = Image.open(out_path); img.thumbnail((600, 200))
                    photo = ImageTk.PhotoImage(img)
                    self.after(0, lambda: (
                        self._img_canvas.config(image=photo),
                        setattr(self._img_canvas, 'image', photo),
                        self._img_canvas.pack(padx=14, pady=2)
                    ))
                except: pass
            if self._callback:
                self.after(0, lambda: self._callback(result, out_path))
        threading.Thread(target=_run, daemon=True).start()

    def _export_docx(self):
        if not self._last_result: messagebox.showinfo("Info","Process a file first!",parent=self); return
        out = _save_docx("File Processing Result", self._last_result)
        _open_file(out)
        messagebox.showinfo("Saved!",f"DOCX saved:\n{Path(out).name}",parent=self)

    def _export_pdf(self):
        if not self._last_result: messagebox.showinfo("Info","Process a file first!",parent=self); return
        out = _save_pdf("File Processing Result", self._last_result)
        _open_file(out)
        messagebox.showinfo("Saved!",f"PDF saved:\n{Path(out).name}",parent=self)

    def _open_output(self):
        if self._last_out and os.path.exists(self._last_out):
            _open_file(self._last_out)
        else:
            messagebox.showinfo("Info","No output file yet. Process something first!",parent=self)


# ══════════════════════════════════════════════════════════════
#  MAIN GUI — OmegaGUI v16
# ══════════════════════════════════════════════════════════════
class OmegaGUI:
    OW,OH,OCX,OCY = 270,270,135,135

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("S.H.I.V.A  OMEGA  v16.0  ◈  YEAR 5020")
        self.root.configure(bg=C["bg"])
        self.root.geometry("1460x900")
        self.root.minsize(1100,700)

        self._q          = queue.Queue()
        self._orb        = 0; self._wt = 0.0
        self._hist       = []; self._hidx = -1
        self._parts      = []
        self._tsec       = 0; self._ttot = 0; self._tact = False
        self._pomo       = False; self._ptask = ""
        self._busy       = False
        self._emotion    = ("neutral","😐")
        self._topmost    = False
        self._font_size  = 10
        self._voice_on   = True
        self._listening  = False

        self._build()
        self._init_parts(90)
        self._load_keys()
        self._process_q()
        self._animate()
        self._stats_loop()
        self._reminder_loop()
        self._boot()
        self.root.bind("<F2>", lambda e: self._toggle_voice())
        self.root.bind("<F3>", lambda e: self._start_listen())
        self.root.bind("<F4>", lambda e: self._show_file_proc())
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── BUILD UI ───────────────────────────────────────────────
    def _build(self):
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_columnconfigure(0, weight=1)
        self._pbar = tk.Canvas(self.root, bg=C["bg"], height=4, highlightthickness=0)
        self._pbar.grid(row=0, column=0, sticky="ew")
        self._pbar.bind("<Configure>", lambda e: self._draw_pbar(e.width))
        body = tk.Frame(self.root, bg=C["bg"])
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)
        self._sb = tk.Frame(body, bg=C["panel"], width=292)
        self._sb.grid(row=0, column=0, sticky="ns")
        self._sb.grid_propagate(False)
        self._build_sidebar()
        right = tk.Frame(body, bg=C["bg"])
        right.grid(row=0, column=1, sticky="nsew", padx=(4,8), pady=(4,0))
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)
        self._build_right(right)

    def _build_sidebar(self):
        sb = self._sb
        lf = tk.Frame(sb, bg=C["panel"]); lf.pack(fill="x", padx=12, pady=(10,2))
        tk.Label(lf, text="S.H.I.V.A", bg=C["panel"], fg=C["accent"], font=("Consolas",20,"bold")).pack(side="left")
        vf = tk.Frame(lf, bg=C["panel"]); vf.pack(side="left", padx=8)
        tk.Label(vf, text="OMEGA  v16.0", bg=C["panel"], fg=C["accent2"], font=("Consolas",9,"bold")).pack(anchor="w")
        tk.Label(vf, text="YEAR 5020  ◈  FILE + IMAGE EDITION", bg=C["panel"], fg=C["textdim"], font=("Consolas",7)).pack(anchor="w")
        self._top_btn = tk.Button(lf, text="📌", bg=C["panel"], fg=C["textdim"], font=("Consolas",12), relief="flat", bd=0, cursor="hand2", command=self._toggle_topmost); self._top_btn.pack(side="right", padx=2)
        self._voice_btn = tk.Button(lf, text="🔊", bg=C["panel"], fg=C["accent2"], font=("Consolas",12), relief="flat", bd=0, cursor="hand2", command=self._toggle_voice); self._voice_btn.pack(side="right", padx=2)
        self._mic_btn = tk.Button(lf, text="🎤", bg=C["panel"], fg=C["textdim"], font=("Consolas",12), relief="flat", bd=0, cursor="hand2", command=self._start_listen); self._mic_btn.pack(side="right", padx=2)

        self._orb_cv = tk.Canvas(sb, width=self.OW, height=self.OH, bg=C["panel"], highlightthickness=0)
        self._orb_cv.pack(pady=(4,2))

        ef = tk.Frame(sb, bg=C["panel"]); ef.pack(fill="x", padx=14, pady=1)
        self._emo_lbl  = tk.Label(ef, text="😐 NEUTRAL", bg=C["panel"], fg=C["accent2"], font=("Consolas",8,"bold")); self._emo_lbl.pack(side="left")
        self._ai_badge = tk.Label(ef, text="● NO KEY",   bg=C["panel"], fg=C["textdim"], font=("Consolas",8,"bold")); self._ai_badge.pack(side="right")
        self._status_lbl = tk.Label(sb, text="◈ QUANTUM SYSTEMS ONLINE", bg=C["panel"], fg=C["accent"], font=("Consolas",8,"bold"), wraplength=270, justify="center"); self._status_lbl.pack(pady=1, padx=8)
        self._wave_cv = tk.Canvas(sb, width=262, height=44, bg=C["glow"], highlightthickness=0); self._wave_cv.pack(padx=10, pady=2)

        sf = tk.Frame(sb, bg=C["panel"]); sf.pack(fill="x", padx=12, pady=(3,1))
        self._cpu_bar = self._mk_stat(sf, "CPU", C["accent"])
        self._ram_bar = self._mk_stat(sf, "RAM", C["accent2"])
        self._dsk_bar = self._mk_stat(sf, "DSK", C["accent3"])
        self._bat_bar = self._mk_stat(sf, "BAT", C["accent4"])

        # Timer widget
        self._tw_frame = tk.Frame(sb, bg=C["surface2"])
        tfi = tk.Frame(self._tw_frame, bg=C["surface2"], padx=10, pady=6); tfi.pack(fill="x")
        self._tw_lbl   = tk.Label(tfi, text="⏱ TIMER", bg=C["surface2"], fg=C["accent3"], font=("Consolas",8,"bold")); self._tw_lbl.pack(anchor="w")
        self._tw_disp  = tk.Label(tfi, text="00:00", bg=C["surface2"], fg=C["texthi"], font=("Consolas",26,"bold")); self._tw_disp.pack()
        self._tw_track = tk.Frame(tfi, bg=C["surface"], height=4); self._tw_track.pack(fill="x", pady=2)
        self._tw_fill  = tk.Frame(self._tw_track, bg=C["accent3"], height=4); self._tw_fill.place(x=0,y=0,relheight=1,relwidth=1)
        tk.Button(tfi, text="■ STOP", bg=C["surface2"], fg=C["textmid"], font=("Consolas",8,"bold"), relief="flat", bd=0, padx=8, pady=2, cursor="hand2", command=self._stop_timer).pack(anchor="w", pady=(4,0))

        # Themes
        tk.Frame(sb, bg=C["border2"], height=1).pack(fill="x", padx=12, pady=(6,1))
        tf = tk.Frame(sb, bg=C["panel"]); tf.pack(fill="x", padx=12, pady=1)
        tk.Label(tf, text="THEME:", bg=C["panel"], fg=C["textdim"], font=("Consolas",7,"bold")).pack(side="left", padx=(0,3))
        for nm,clr in [("OMEGA",C["accent"]),("NEON","#00ff41"),("HOLO","#4080ff"),("DARK","#abb2bf"),("MATRIX","#00ff00"),("CYBER","#ff00ff"),("SUNSET","#ff6b6b")]:
            tk.Button(tf, text=nm[:3], bg=C["surface2"], fg=clr, font=("Consolas",7,"bold"), relief="flat", bd=0, padx=3, pady=2, cursor="hand2",
                      command=lambda x=nm: self._cmd_run(f"theme {x.lower()}")
                      ).pack(side="left", padx=1)

        # Quick grid
        tk.Frame(sb, bg=C["border2"], height=1).pack(fill="x", padx=12, pady=(4,1))
        tk.Label(sb, text="━━  QUICK LAUNCH  ━━", bg=C["panel"], fg=C["textdim"], font=("Consolas",7,"bold")).pack()
        qf2 = tk.Frame(sb, bg=C["panel"]); qf2.pack(fill="x", padx=8, pady=1)
        quick = [
            ("📎 FILE",  lambda: self._show_file_proc()),
            ("🎨 IMG",   lambda: self._ask_run("Describe image to generate:","generate image of ")),
            ("💻 CODE",  lambda: self._ask_run("Describe the code:","write code for ")),
            ("📄 DOCX",  lambda: self._cmd_run("save as docx")),
            ("📞 CALL",  lambda: self._ask_run("Who to call?","call ")),
            ("💬 WAPP",  lambda: self._ask_run("WhatsApp e.g: Rahul saying hi","whatsapp ")),
            ("📧 EMAIL", lambda: self._ask_run("Email — name/address:","email ")),
            ("📹 MEET",  lambda: self._cmd_run("google meet")),
            ("🗺️ MAP",   lambda: self._ask_run("Location:","maps ")),
            ("🌤️ WX",    lambda: self._ask_run("City name:","weather in ")),
            ("🪙 BTC",   lambda: self._cmd_run("crypto")),
            ("🧮 CALC",  lambda: self._show_calc()),
            ("⏱ TIMER", lambda: self._ask_run("e.g. 25 minutes:","timer ")),
            ("✅ TODO",  lambda: self._ask_run("Task:","todo ")),
            ("⏰ REM",   lambda: self._ask_run("e.g. 5 min drink water","remind me in ")),
            ("📝 NOTE",  lambda: self._ask_run("Note text:","note ")),
            ("▶️ PLAY",  lambda: self._ask_run("Song/video:","play ")),
            ("🔐 PWD",   lambda: self._cmd_run("generate password")),
            ("📰 NEWS",  lambda: self._cmd_run("news")),
            ("📸 SHOT",  lambda: self._cmd_run("screenshot")),
            ("🎲 DICE",  lambda: self._cmd_run("roll dice")),
            ("❓ HELP",  lambda: self._cmd_run("help")),
            ("🔑 API",   lambda: self._show_api()),
            ("📋 LOG",   lambda: None),
        ]
        for i,(lbl,fn) in enumerate(quick):
            tk.Button(qf2, text=lbl, bg=C["surface2"], fg=C["accent"], font=("Consolas",7,"bold"),
                      relief="flat", bd=0, padx=1, pady=4, cursor="hand2", command=fn,
                      activebackground=C["border"], activeforeground=C["texthi"]
                      ).grid(row=i//4, column=i%4, padx=1, pady=1, sticky="ew")
        for c in range(4): qf2.columnconfigure(c, weight=1)

        self._api_btn = tk.Button(sb, text="⬡  SET API KEY  (Claude / Gemini / Ollama)",
            bg=C["surface2"], fg=C["accent3"], font=("Consolas",8,"bold"),
            relief="flat", bd=0, padx=8, pady=6, cursor="hand2", command=self._show_api)
        self._api_btn.pack(fill="x", padx=12, pady=(6,1))
        self._sb_ai    = tk.Label(sb, text="◈ AI: OFFLINE", bg=C["panel"], fg=C["textdim"], font=("Consolas",7)); self._sb_ai.pack(fill="x", padx=12)
        self._sb_calls = tk.Label(sb, text="◈ CALLS: 0",   bg=C["panel"], fg=C["textdim"], font=("Consolas",7)); self._sb_calls.pack(fill="x", padx=12)

    def _build_right(self, right):
        hdr = tk.Frame(right, bg=C["bg"]); hdr.grid(row=0, column=0, sticky="ew", pady=(2,4))
        pf  = tk.Frame(hdr, bg=C["bg"]); pf.pack(side="left")
        for nm,clr in [("v16 ✨",C["accent"]),("FILE PROC",C["gold"]),("IMG GEN FIXED",C["accent3"]),
                       ("CODE→NOTEPAD",C["accent2"]),("DOCX/PDF",C["accent5"]),("AI",C["accent4"])]:
            fr = tk.Frame(pf, bg=C["surface2"]); fr.pack(side="left", padx=2)
            tk.Label(fr, text=nm, bg=C["surface2"], fg=clr, font=("Consolas",7,"bold"), padx=6, pady=3).pack()
        cf = tk.Frame(hdr, bg=C["bg"]); cf.pack(side="right")
        self._emo_big = tk.Label(cf, text="😐", bg=C["bg"], font=("Consolas",16)); self._emo_big.pack(side="right", padx=(6,2))
        self._clock   = tk.Label(cf, text="", bg=C["bg"], fg=C["accent"], font=("Consolas",13,"bold")); self._clock.pack(side="right", padx=8)
        self._datl    = tk.Label(cf, text="", bg=C["bg"], fg=C["textdim"], font=("Consolas",8)); self._datl.pack(side="right")

        style = ttk.Style(); style.theme_use("default")
        style.configure("O.TNotebook", background=C["panel"], borderwidth=0, tabmargins=0)
        style.configure("O.TNotebook.Tab", background=C["surface2"], foreground=C["textmid"], font=("Consolas",9,"bold"), padding=[12,6], borderwidth=0)
        style.map("O.TNotebook.Tab", background=[("selected",C["accent"])], foreground=[("selected",C["bg"])])
        self._nb = ttk.Notebook(right, style="O.TNotebook"); self._nb.grid(row=1, column=0, sticky="nsew")
        self._nb.bind("<<NotebookTabChanged>>", self._on_tab)
        tabs = [("  ◈ CONSOLE  ","con"),("  📎 FILES  ","files"),("  📝 NOTES  ","notes"),
                ("  ✅ TODOS  ","todos"),("  📔 DIARY  ","diary"),("  📚 CARDS  ","fc"),("  🔐 VAULT  ","vault"),("  📋 LOG  ","log")]
        self._frames = {}
        for txt,key in tabs:
            f = tk.Frame(self._nb, bg=C["bg"]); self._nb.add(f, text=txt); self._frames[key] = f

        # Console
        cf2 = self._frames["con"]; cf2.grid_rowconfigure(0,weight=1); cf2.grid_columnconfigure(0,weight=1)
        self._con = scrolledtext.ScrolledText(cf2, bg=C["bg"], fg=C["text"], font=("Consolas",self._font_size),
            insertbackground=C["accent"], relief="flat", bd=0, padx=14, pady=10,
            state="disabled", cursor="arrow", wrap="word", selectbackground=C["border2"])
        self._con.grid(row=0, column=0, sticky="nsew")
        for tag,fg in [("user",C["accent2"]),("ai",C["accent"]),("system",C["textmid"]),
                       ("warn",C["warn"]),("error",C["danger"]),("hi",C["texthi"]),
                       ("ts",C["textdim"]),("gold",C["gold"]),("green",C["accent5"])]:
            self._con.tag_config(tag, foreground=fg)
        self._con.tag_config("user", font=("Consolas",self._font_size,"bold"))
        self._con.tag_config("ai",   font=("Consolas",self._font_size,"bold"))

        # Input bar
        ibf = tk.Frame(right, bg=C["panel"]); ibf.grid(row=2, column=0, sticky="ew", pady=(4,0))
        tk.Label(ibf, text="⬡", bg=C["panel"], fg=C["accent"], font=("Consolas",18,"bold")).pack(side="left", padx=(10,4), pady=8)
        self._ivar = tk.StringVar()
        self._ent  = tk.Entry(ibf, textvariable=self._ivar, bg=C["surface2"], fg=C["texthi"],
                              font=("Consolas",12), insertbackground=C["accent"], relief="flat", bd=0)
        self._ent.pack(side="left", fill="x", expand=True, ipady=10, padx=(0,4), pady=8)
        self._ent.bind("<Return>", self._on_enter)
        self._ent.bind("<Up>",     self._hist_up)
        self._ent.bind("<Down>",   self._hist_dn)
        self._ent.bind("<Tab>",    self._autocomplete)
        self._ent.focus()
        # 📎 ATTACH BUTTON
        tk.Button(ibf, text="📎", bg=C["gold"], fg=C["bg"], font=("Consolas",15),
                  relief="flat", bd=0, padx=8, pady=8, cursor="hand2",
                  command=self._show_file_proc
                  ).pack(side="right", padx=2, pady=8)
        self._sbtn = tk.Button(ibf, text="  TRANSMIT ⬡  ", bg=C["accent3"], fg=C["bg"],
                               font=("Consolas",10,"bold"), relief="flat", bd=0,
                               padx=8, pady=10, cursor="hand2", command=lambda: self._on_enter(None))
        self._sbtn.pack(side="right", padx=4, pady=8)

        # Status bar
        sbar = tk.Frame(right, bg=C["panel"], height=24); sbar.grid(row=3, column=0, sticky="ew")
        sbar.grid_propagate(False)
        self._sdot = tk.Canvas(sbar, width=10, height=10, bg=C["panel"], highlightthickness=0); self._sdot.pack(side="left", padx=(8,3), pady=7)
        self._sdot_id = self._sdot.create_oval(1,1,9,9, fill=C["accent"], outline="")
        self._sbvar = tk.StringVar(value="◈  SHIVA OMEGA  v16.0  ◈  YEAR 5020  ◈  F4=File Processor  ◈  📎=Attach")
        tk.Label(sbar, textvariable=self._sbvar, bg=C["panel"], fg=C["textmid"], font=("Consolas",8,"bold")).pack(side="left")
        self._bat_lbl   = tk.Label(sbar, text="", bg=C["panel"], fg=C["accent4"], font=("Consolas",8,"bold")); self._bat_lbl.pack(side="right", padx=8)
        self._calls_lbl = tk.Label(sbar, text="AI: 0 calls", bg=C["panel"], fg=C["textdim"], font=("Consolas",8)); self._calls_lbl.pack(side="right", padx=8)
        self._topmost_lbl = tk.Label(sbar, text="", bg=C["panel"], fg=C["accent4"], font=("Consolas",8,"bold")); self._topmost_lbl.pack(side="right", padx=4)

    def _mk_stat(self, parent, label, color):
        row = tk.Frame(parent, bg=C["panel"]); row.pack(fill="x", pady=1)
        tk.Label(row, text=f"{label}:", bg=C["panel"], fg=C["textmid"], font=("Consolas",8,"bold"), width=4, anchor="w").pack(side="left")
        bg2 = tk.Frame(row, bg=C["glow"], height=5); bg2.pack(side="left", fill="x", expand=True)
        fg2 = tk.Frame(bg2, bg=color, height=5, width=0); fg2.place(x=0, y=0, relheight=1)
        lbl = tk.Label(row, text="0%", bg=C["panel"], fg=C["texthi"], font=("Consolas",8), width=5); lbl.pack(side="right")
        return (bg2, fg2, lbl, color)

    def _upd_stat(self, tup, pct):
        bg2,fg2,lbl,base = tup
        w = max(1, bg2.winfo_width())
        fg2.config(width=max(2, int(w*pct/100)), bg=(C["danger"] if pct>85 else C["warn"] if pct>70 else base))
        lbl.config(text=f"{pct:.0f}%")

    # ── ORB ────────────────────────────────────────────────────
    def _draw_orb(self):
        cv = self._orb_cv; cv.delete("all")
        cx,cy = self.OCX,self.OCY; p = self._orb; t = p/60.0
        emo_map = {"ecstatic":(255,210,30),"positive":(30,210,255),"frustrated":(255,90,20),"negative":(255,30,70),"neutral":(130,0,255)}
        er,eg,eb = emo_map.get(self._emotion[0],(130,0,255))
        pulse = 0.5+0.5*math.sin(t*1.8)
        for rad,fade in [(78,0.02),(64,0.06),(50,0.13),(38,0.28),(26,0.50),(15,0.78),(7,1.0)]:
            bst = int(35*pulse)
            rv = min(255,int(er*fade)+bst); gv = min(255,int(eg*fade)); bv = min(255,int(eb*fade)+bst)
            cv.create_oval(cx-rad,cy-rad,cx+rad,cy+rad, fill=f"#{rv:02x}{gv:02x}{bv:02x}", outline="")
        ring_data = [(118,1.8,C["accent"],235,0.9,0.0),(104,1.3,C["accent2"],200,1.3,60.0),
                     (90,1.0,C["accent3"],170,0.7,120.0),(76,1.8,C["accent4"],225,1.1,180.0),
                     (62,1.0,C["accent5"],185,1.5,240.0),(48,2.0,C["accent"],265,0.8,300.0)]
        for rad,wid,clr,ext,spd,phase in ring_data:
            s = (phase+p*spd)%360
            cv.create_arc(cx-rad,cy-rad,cx+rad,cy+rad, start=s, extent=ext, outline=clr, width=wid, style="arc")
            cv.create_arc(cx-rad+3,cy-rad+3,cx+rad-3,cy+rad-3, start=(s+180)%360, extent=int(ext*0.35), outline=clr, width=max(1,wid-0.8), style="arc")
        for i in range(24):
            ang = math.radians(i/24*360+t*9)
            r_in=20; r_out=52+14*math.sin(t*2.2+i*0.78)
            cv.create_line(cx+r_in*math.cos(ang),cy+r_in*math.sin(ang),cx+r_out*math.cos(ang),cy+r_out*math.sin(ang),fill=[C["accent"],C["accent2"],C["accent3"]][i%3],width=1)
        speeds=[0.40,-0.32,0.62,-0.48,0.35,-0.55,0.50,-0.28,0.70,-0.42,0.38,-0.60,0.45,-0.33]
        radii =[102,97,108,100,105,94,99,107,101,96,111,98,104,100]
        for i in range(14):
            ang = math.radians(i/14*360)+t*speeds[i]+0.18*math.sin(t*1.6+i)
            r2  = radii[i]; x=cx+r2*math.cos(ang); y=cy+r2*math.sin(ang)
            s2  = 1.6+1.3*math.sin(t*2.8+i*0.65)
            col = [C["accent"],C["accent2"],C["accent3"],C["accent4"],C["accent5"]][i%5]
            cv.create_oval(x-s2*2.2,y-s2*2.2,x+s2*2.2,y+s2*2.2, fill="",outline=col,width=1)
            cv.create_oval(x-s2,y-s2,x+s2,y+s2, fill=col,outline="")
        for pt in self._parts:
            pt.life+=1; pt.tw+=0.07
            if pt.mode=="orbit":
                pt.orb_a+=pt.orb_spd; pt.x=cx+pt.orb_r*math.cos(pt.orb_a); pt.y=cy+pt.orb_r*math.sin(pt.orb_a)
            else: pt.x+=pt.vx; pt.y+=pt.vy
            dead=(pt.life>pt.max_life or (pt.mode!="orbit" and (pt.y<-8 or pt.y>self.OH+8 or not(-8<=pt.x<=self.OW+8))))
            if dead: pt.reset(self.OW,self.OH); continue
            tw=0.5+0.5*math.sin(pt.tw); fade=min(1.0,(pt.max_life-pt.life)/30.0); s3=max(0.4,pt.size*tw*fade)
            if pt.mode=="sparkle":
                for sa in [0,90,180,270]:
                    r3=math.radians(sa+pt.tw*30); sr=s3*2.5
                    cv.create_line(pt.x,pt.y,pt.x+sr*math.cos(r3),pt.y+sr*math.sin(r3),fill=pt.color,width=1)
            elif s3>0.3: cv.create_oval(pt.x-s3,pt.y-s3,pt.x+s3,pt.y+s3,fill=pt.color,outline="")
        cg = 5+3*pulse
        cv.create_oval(cx-cg*2,cy-cg*2,cx+cg*2,cy+cg*2, fill=C["accent3"],outline="")
        cv.create_oval(cx-cg,cy-cg,cx+cg,cy+cg, fill="white",outline=C["accent"],width=1)
        for sa in [0,90,180,270]:
            r4=math.radians(sa+t*45); sr=cg+4
            cv.create_line(cx,cy,cx+sr*math.cos(r4),cy+sr*math.sin(r4),fill="white",width=1)
        cv.create_text(cx,8, text="S . H . I . V . A   O M E G A   v16", fill=C["accent"], font=("Consolas",6,"bold"))
        cv.create_text(cx,self.OH-12, text="IMG GEN  ◈  FILE PROC  ◈  NOTEPAD", fill=C["accent2"], font=("Consolas",5))
        cv.create_text(6,self.OH-10, text=f"◈{ACTIVE_THEME}", anchor="w", fill=C["textdim"], font=("Consolas",6))
        cv.create_text(self.OW-4,self.OH-10, text=self._emotion[0].upper(), anchor="e", fill=C["accent4"], font=("Consolas",6))

    def _draw_wave(self):
        cv=self._wave_cv; cv.delete("all"); t=self._wt; W=262; H=44; mid=H//2
        cv.create_rectangle(0,0,W,H, fill=C["glow"],outline="")
        for clr,wid,amp,freq,ts1,ts2 in [(C["accent"],1.8,13,11,2.2,1.1),(C["accent2"],1.1,7,19,4.1,2.5),(C["accent4"],0.7,4,31,6.3,3.9)]:
            pts=[]
            for x in range(0,W+2,2):
                r=x/W; y=(mid+amp*math.sin(r*freq+t*ts1)*math.sin(t*ts2)+amp*0.5*math.sin(r*freq*2.1+t*ts1*1.6))
                pts.extend([x,y])
            if len(pts)>=4: cv.create_line(pts,fill=clr,width=wid,smooth=True)
        for i in range(20):
            bh=int(5+9*abs(math.sin(t*2.1+i*0.55))*abs(math.sin(t*1.3+i*0.38)))
            x1=int(i/20*W)+1; x2=x1+10
            cv.create_rectangle(x1,mid-bh//2,x2,mid+bh//2, fill=[C["accent"],C["accent2"],C["accent3"]][i%3],outline="")

    def _draw_pbar(self, w=None):
        if w is None: w=self._pbar.winfo_width()
        self._pbar.delete("all")
        phase=getattr(self,"_pb_phase",0); self._pb_phase=(phase+3)%360
        for i in range(80):
            x1=int(i/80*w); x2=int((i+1)/80*w)
            h=(phase+i*(360//80))%360; hi=int(h/60); f=(h/60)-hi; q=int(255*(1-f)); tv=int(255*f)
            rgb=[(255,tv,0),(q,255,0),(0,255,tv),(0,q,255),(tv,0,255),(255,0,q)]
            r2,g2,b2=rgb[hi%6]
            self._pbar.create_rectangle(x1,0,x2,5, fill=f"#{r2:02x}{g2:02x}{b2:02x}", outline="")

    def _init_parts(self, n=65):
        self._parts=[Particle(self.OW,self.OH,self.OCX,self.OCY) for _ in range(n)]
        modes=["orbit","orbit","orbit","float","sparkle","rise"]
        for i,pt in enumerate(self._parts): pt.mode=modes[i%len(modes)]; pt.reset(self.OW,self.OH)

    # ── ANIMATION ─────────────────────────────────────────────
    def _animate(self):
        self._orb=(self._orb+3)%36000; self._wt+=0.10
        self._draw_orb(); self._draw_wave()
        try: self._draw_pbar()
        except: pass
        now=datetime.datetime.now()
        self._clock.config(text=now.strftime("%I:%M:%S %p"))
        self._datl.config(text=now.strftime("%a %b %d, %Y"))
        if self._tact and self._tsec>0:
            self._tsec-=1; m=self._tsec//60; s=self._tsec%60
            self._tw_disp.config(text=f"{m:02d}:{s:02d}")
            frac=self._tsec/max(1,self._ttot)
            try: w=max(2,int(self._tw_track.winfo_width()*frac)); self._tw_fill.place(x=0,y=0,relheight=1,width=w)
            except: pass
            if self._tsec<=0:
                self._tact=False
                msg=f"🍅 Pomodoro done! '{self._ptask}'" if self._pomo else "🔔 TIMER DONE!"
                self._push(msg,"warn"); self._tw_frame.pack_forget()
                try: messagebox.showinfo("SHIVA OMEGA",msg,parent=self.root)
                except: pass
        try:
            dc=[C["accent5"],C["accent4"],C["accent3"]][int(self._orb/10)%3] if self._busy else C["accent"]
            self._sdot.itemconfig(self._sdot_id,fill=dc)
        except: pass
        self.root.after(33, self._animate)

    # ── STATS / REMINDER LOOPS ─────────────────────────────────
    def _stats_loop(self):
        def _run():
            while True:
                try:
                    if PSU_OK:
                        self._q.put(("cpu",psutil.cpu_percent(interval=1.5)))
                        self._q.put(("ram",psutil.virtual_memory().percent))
                        try: dsk=psutil.disk_usage("C:\\" if _WIN else "/").percent; self._q.put(("dsk",dsk))
                        except: pass
                        bat=psutil.sensors_battery()
                        if bat: self._q.put(("bat",bat.percent,"⚡" if bat.power_plugged else "🔋"))
                    self._q.put(("calls",_ai_calls))
                except: pass
                time.sleep(2)
        threading.Thread(target=_run,daemon=True).start()

    def _reminder_loop(self):
        def _run():
            while True:
                try:
                    now=datetime.datetime.now()
                    rows=db_exec("SELECT id,dt,message FROM reminders WHERE done=0")
                    for r in rows:
                        try:
                            dt=datetime.datetime.fromisoformat(r["dt"])
                            if dt<=now:
                                db_run("UPDATE reminders SET done=1 WHERE id=?",(r["id"],))
                                self._q.put(("reminder_fire",r["message"]))
                        except: pass
                except: pass
                time.sleep(10)
        threading.Thread(target=_run,daemon=True).start()

    # ── QUEUE PROCESSOR ───────────────────────────────────────
    def _process_q(self):
        try:
            while True:
                item=self._q.get_nowait(); tag=item[0]
                if tag=="out":      self._write(item[1],item[2])
                elif tag=="status": self._set_status(item[1])
                elif tag=="cpu":    self._upd_stat(self._cpu_bar,item[1])
                elif tag=="ram":    self._upd_stat(self._ram_bar,item[1])
                elif tag=="dsk":    self._upd_stat(self._dsk_bar,item[1])
                elif tag=="bat":    pct,icon=item[1],item[2]; self._upd_stat(self._bat_bar,pct); self._bat_lbl.config(text=f"{icon}{pct:.0f}%")
                elif tag=="calls":  self._calls_lbl.config(text=f"AI: {item[1]} calls"); self._sb_calls.config(text=f"◈ CALLS: {item[1]}")
                elif tag=="emotion":
                    mood,emoji=item[1]; self._emotion=(mood,emoji)
                    self._emo_big.config(text=emoji); self._emo_lbl.config(text=f"{emoji} {mood.upper()}")
                elif tag=="ai_on":
                    self._ai_badge.config(text=f"● {item[1]}",fg=C["accent5"])
                    self._sb_ai.config(text=f"◈ AI: {item[1]}",fg=C["accent5"])
                    self._api_btn.config(text="⬡  AI ONLINE ✓",bg=C["surface2"],fg=C["accent5"])
                elif tag=="timer_start":
                    secs,pomo,task=item[1],item[2],item[3]
                    self._ttot=secs; self._tsec=secs; self._tact=True; self._pomo=pomo; self._ptask=task
                    self._tw_lbl.config(text=f"🍅 {task}" if pomo else "⏱ TIMER")
                    m=secs//60; s=secs%60; self._tw_disp.config(text=f"{m:02d}:{s:02d}")
                    self._tw_frame.pack(fill="x",padx=12,pady=3)
                elif tag=="reminder_fire":
                    self._push(f"⏰ REMINDER: {item[1]}","warn")
                    try: messagebox.showinfo("Reminder",item[1],parent=self.root)
                    except: pass
        except queue.Empty: pass
        self.root.after(30, self._process_q)

    def _set_status(self, text):
        self._status_lbl.config(text=str(text)[:80])
        self._sbvar.set(f"◈  {str(text)[:130]}")

    # ── CONSOLE WRITE ─────────────────────────────────────────
    def _write(self, text, tag="ai"):
        self._con.config(state="normal")
        ts=datetime.datetime.now().strftime("%H:%M:%S")
        self._con.insert("end",f"[{ts}] ","ts")
        self._con.insert("end",text+"\n",tag)
        self._con.see("end")
        self._con.config(state="disabled")
        if tag in ("ai","warn","hi","system") and _voice_on and TTS_OK:
            speak(text)

    def _push(self, text, tag="ai"): self._q.put(("out",text,tag))

    # ── INPUT ──────────────────────────────────────────────────
    def _on_enter(self, _):
        cmd=self._ivar.get().strip()
        if not cmd or self._busy: return
        self._ivar.set(""); self._hist.insert(0,cmd); self._hidx=-1
        self._cmd_run(cmd)

    def _cmd_run(self, cmd):
        self._push(f"▶  {cmd}","user")
        self._q.put(("status",f"Processing: {cmd[:70]}..."))
        self._busy=True; self._sbtn.config(state="disabled")
        def _exec():
            global _ai_calls
            try:
                resp,action=process_command(cmd)
                if resp=="__VOICE_ON__":    self.root.after(0,self._toggle_voice); return
                if resp=="__VOICE_OFF__":   self.root.after(0,self._toggle_voice); return
                if resp=="__START_LISTEN__":self.root.after(0,self._start_listen); return
                if resp=="__STOP_SPEAK__":  stop_speaking(); self._push("🔇 Stopped.","system"); return
                if resp.startswith("__THEME_"):
                    nm=resp.replace("__THEME_","").replace("__","")
                    self.root.after(0,lambda n=nm:self._apply_theme(n)); return
                if resp=="__SHOW_CALC__":   self.root.after(0,self._show_calc); return
                if resp=="__SHOW_API__":    self.root.after(0,self._show_api); return
                if resp=="__TOGGLE_TOPMOST__": self.root.after(0,self._toggle_topmost); return
                if resp=="__MINIMIZE__":    self.root.after(0,self.root.iconify); return
                if resp=="__MAXIMIZE__":    self.root.after(0,lambda:self.root.state("zoomed" if _WIN else "normal")); return
                if resp.startswith("__FONT_"):
                    sz=int(resp.replace("__FONT_","").replace("__",""))
                    self.root.after(0,lambda s=sz:self._set_font(s)); return
                self._push(resp,"ai")
                mood,emoji=analyze_emotion(resp); self._q.put(("emotion",(mood,emoji)))
                self._q.put(("calls",_ai_calls))
                if has_ai(): self._q.put(("ai_on",_ai_provider))
                if action:
                    if action[0] in ("timer","pomodoro"): self._q.put(("timer_start",action[1],action[2],action[3]))
                    elif action[0]=="reminder":
                        secs,msg=action[1],action[2]
                        threading.Timer(secs,lambda m=msg:self._q.put(("reminder_fire",m))).start()
                    elif action[0]=="exit": self.root.after(1500,self._on_close)
                    elif action[0]=="image":
                        import glob
                        ilist=sorted(glob.glob(str(Path.home()/"Downloads"/"shiva_img_*.jpg")),key=lambda x:os.path.getmtime(x),reverse=True)
                        if ilist and PIL_OK:
                            self.root.after(1200,lambda p=ilist[0],n=action[1]:self._show_img_viewer(p,f"Generated: {n[:40]}"))
            except Exception as e:
                self._push(f"Error: {e}","error")
            finally:
                self._busy=False
                self.root.after(0,lambda:self._sbtn.config(state="normal"))
                self._q.put(("status","◈  OMEGA READY"))
        threading.Thread(target=_exec,daemon=True).start()

    AUTOCOMPLETE=["generate image ","draw me ","image of ","write code for ","generate code ","write python ","write html ",
        "process file ","save as docx","save as pdf","analyze file ","explain file ",
        "call ","whatsapp ","telegram ","email ","add contact ","show contacts",
        "play ","maps ","weather in ","calculate ","note ","diary entry ","vault store ","vault get ",
        "search ","open ","crypto","generate password","timer 25 minutes","pomodoro for Study",
        "show notes","show todos","todo ","done ","remind me in ","show reminders",
        "wikipedia ","news","screenshot","cpu","memory","disk","battery","ip",
        "base64 encode ","hash sha256 ","theme omega","theme neon","theme holo","theme dark",
        "theme matrix","theme cyber","theme sunset","topmost","minimize","maximize","font 12",
        "help","ai status","clear memory","set api key","joke","fact","quote","flip coin","roll dice"]

    def _autocomplete(self,_):
        cur=self._ivar.get().lower()
        for s in self.AUTOCOMPLETE:
            if s.startswith(cur) and s!=cur:
                self._ivar.set(s); self._ent.icursor("end"); break
        return "break"

    def _hist_up(self,_):
        self._hidx=min(self._hidx+1,len(self._hist)-1)
        if self._hist: self._ivar.set(self._hist[self._hidx])

    def _hist_dn(self,_):
        self._hidx=max(self._hidx-1,-1)
        self._ivar.set("" if self._hidx<0 else self._hist[self._hidx])

    def _stop_timer(self):
        self._tact=False; self._pomo=False; self._tw_frame.pack_forget()
        self._push("⏱ Timer stopped.","system")

    # ── FILE PROCESSOR ────────────────────────────────────────
    def _show_file_proc(self, filepath=None):
        def _cb(result, out_path):
            self._push(result,"ai")
            if out_path: self._push(f"📎 Output: {Path(out_path).name}","system")
        FileProcessorDialog(self.root, filepath, _cb)

    # ── IMAGE VIEWER ──────────────────────────────────────────
    def _show_img_viewer(self, img_path, title="Generated Image"):
        if not PIL_OK: return
        try:
            win=tk.Toplevel(self.root); win.title(f"🎨 {title} — SHIVA OMEGA")
            win.configure(bg=C["panel"]); win.geometry("640x700"); win.attributes("-topmost",True)
            tk.Label(win,text=f"🎨  {title}",bg=C["panel"],fg=C["accent2"],font=("Consolas",12,"bold")).pack(pady=(10,4))
            img=Image.open(img_path); img.thumbnail((600,520))
            photo=ImageTk.PhotoImage(img)
            lbl=tk.Label(win,image=photo,bg=C["panel"]); lbl.image=photo; lbl.pack(padx=10)
            tk.Label(win,text=img_path,bg=C["panel"],fg=C["textdim"],font=("Consolas",7)).pack(pady=(2,4))
            bf=tk.Frame(win,bg=C["panel"]); bf.pack(pady=6)
            tk.Button(bf,text="📎 PROCESS THIS IMAGE",bg=C["accent"],fg=C["bg"],font=("Consolas",9,"bold"),relief="flat",bd=0,padx=10,pady=6,cursor="hand2",command=lambda:self._show_file_proc(img_path)).pack(side="left",padx=4)
            tk.Button(bf,text="💾 SAVE AS DOCX",bg=C["gold"],fg=C["bg"],font=("Consolas",9,"bold"),relief="flat",bd=0,padx=10,pady=6,cursor="hand2",command=lambda:(_save_docx(title,f"Generated Image\nPrompt: {title}\nPath: {img_path}"),messagebox.showinfo("Saved!","DOCX saved",parent=win))).pack(side="left",padx=4)
            tk.Button(bf,text="CLOSE",bg=C["surface2"],fg=C["textmid"],font=("Consolas",9,"bold"),relief="flat",bd=0,padx=10,pady=6,cursor="hand2",command=win.destroy).pack(side="left",padx=4)
        except: pass

    # ── WINDOW CONTROLS ───────────────────────────────────────
    def _toggle_topmost(self):
        self._topmost=not self._topmost
        self.root.attributes("-topmost",self._topmost)
        self._top_btn.config(fg=C["accent4"] if self._topmost else C["textdim"])
        self._topmost_lbl.config(text="📌 PINNED" if self._topmost else "")
        self._push(f"{'📌 Pinned!' if self._topmost else '📌 Unpinned.'}","system")

    def _set_font(self, size):
        self._font_size=max(8,min(20,size))
        self._con.config(font=("Consolas",self._font_size))
        self._con.tag_config("user",font=("Consolas",self._font_size,"bold"))
        self._con.tag_config("ai",  font=("Consolas",self._font_size,"bold"))

    def _ask_run(self, prompt, prefix):
        ans=simpledialog.askstring("SHIVA OMEGA",prompt,parent=self.root)
        if ans: self._cmd_run(f"{prefix}{ans}")

    # ── TABS ──────────────────────────────────────────────────
    def _on_tab(self, event):
        try: tab=self._nb.tab(self._nb.select(),"text").strip()
        except: return
        if "FILES" in tab:  self._load_files_tab()
        elif "NOTES" in tab: self._load_notes()
        elif "TODOS" in tab: self._load_todos()
        elif "DIARY" in tab: self._load_diary()
        elif "CARDS" in tab: self._load_fc()
        elif "VAULT" in tab: self._load_vault()
        elif "LOG"   in tab: self._load_log()

    def _scroll_frame(self, parent):
        parent.grid_rowconfigure(0,weight=1); parent.grid_columnconfigure(0,weight=1)
        cv=tk.Canvas(parent,bg=C["bg"],highlightthickness=0)
        sb=tk.Scrollbar(parent,orient="vertical",command=cv.yview,bg=C["surface2"])
        inner=tk.Frame(cv,bg=C["bg"])
        inner.bind("<Configure>",lambda e:cv.configure(scrollregion=cv.bbox("all")))
        cv.create_window((0,0),window=inner,anchor="nw")
        cv.configure(yscrollcommand=sb.set)
        cv.grid(row=0,column=0,sticky="nsew"); sb.grid(row=0,column=1,sticky="ns")
        cv.bind("<MouseWheel>",lambda e:cv.yview_scroll(int(-1*(e.delta/120)),"units"))
        return inner

    def _clr(self,f):
        for w in f.winfo_children(): w.destroy()

    def _card(self,parent):
        f=tk.Frame(parent,bg=C["surface"],pady=1); f.pack(fill="x",padx=14,pady=3)
        fi=tk.Frame(f,bg=C["surface"],padx=14,pady=8); fi.pack(fill="x")
        return fi

    # ── FILES TAB ─────────────────────────────────────────────
    def _load_files_tab(self):
        f=self._frames["files"]; self._clr(f)
        f.grid_rowconfigure(0,weight=1); f.grid_columnconfigure(0,weight=1)
        cv=tk.Canvas(f,bg=C["bg"],highlightthickness=0)
        sb=tk.Scrollbar(f,orient="vertical",command=cv.yview,bg=C["surface2"])
        inner=tk.Frame(cv,bg=C["bg"])
        inner.bind("<Configure>",lambda e:cv.configure(scrollregion=cv.bbox("all")))
        cv.create_window((0,0),window=inner,anchor="nw")
        cv.configure(yscrollcommand=sb.set)
        cv.grid(row=0,column=0,sticky="nsew"); sb.grid(row=0,column=1,sticky="ns")

        af=tk.Frame(inner,bg=C["surface2"],padx=14,pady=12); af.pack(fill="x",padx=14,pady=(8,4))
        tk.Label(af,text="📎  FILE PROCESSOR  —  v16.0",bg=C["surface2"],fg=C["accent"],font=("Consolas",12,"bold")).pack(anchor="w")
        tk.Label(af,text="Process any file: Images • Videos • Word Docs • PDFs • Code • Spreadsheets",bg=C["surface2"],fg=C["textdim"],font=("Consolas",8)).pack(anchor="w",pady=(2,6))
        bf=tk.Frame(af,bg=C["surface2"]); bf.pack(anchor="w",pady=4)
        tk.Button(bf,text="📂 OPEN ANY FILE (F4)",bg=C["accent"],fg=C["bg"],font=("Consolas",10,"bold"),relief="flat",bd=0,padx=14,pady=8,cursor="hand2",command=self._show_file_proc).pack(side="left",padx=(0,8))
        tk.Button(bf,text="💾 SAVE LAST AI RESPONSE AS DOCX",bg=C["gold"],fg=C["bg"],font=("Consolas",9,"bold"),relief="flat",bd=0,padx=12,pady=8,cursor="hand2",command=lambda:self._cmd_run("save as docx")).pack(side="left",padx=(0,8))
        tk.Button(bf,text="📄 SAVE AS PDF",bg=C["accent2"],fg=C["bg"],font=("Consolas",9,"bold"),relief="flat",bd=0,padx=12,pady=8,cursor="hand2",command=lambda:self._cmd_run("save as pdf")).pack(side="left")

        caps=[
            ("🖼️ Images",  "Resize, crop, rotate, flip, grayscale, sepia, invert, blur, sharpen,\nemboss, edges, contour, brightness, contrast, saturation, thumbnail, format convert"),
            ("🎬 Videos",  "Info (duration, resolution, codec), extract audio (→ MP3),\nget thumbnail, convert format, compress  ⟹ requires ffmpeg"),
            ("📝 Word/DOCX","Summarize, translate to any language, fix grammar,\nrewrite professionally, expand, format/restructure  ⟹ auto-saves new DOCX"),
            ("📄 PDF",     "Extract text, summarize, translate, answer questions, extract tables  ⟹ auto-saves DOCX"),
            ("💻 Code",    "Explain, fix bugs, improve/optimize, add comments/docs,\nconvert to another language  ⟹ opens fixed file in Notepad"),
            ("📊 Sheets",  "Analyze CSV/Excel data, show statistics, suggest chart code"),
            ("📤 Export",  "'save as docx' or 'save as pdf' → exports last AI answer as document"),
        ]
        for title,desc in caps:
            fi=self._card(inner)
            tk.Label(fi,text=title,bg=C["surface"],fg=C["accent2"],font=("Consolas",10,"bold")).pack(anchor="w")
            tk.Label(fi,text=desc,bg=C["surface"],fg=C["texthi"],font=("Consolas",9),justify="left").pack(anchor="w",pady=2)

        rows=db_exec("SELECT ts,filename,action,output_path FROM file_ops ORDER BY id DESC LIMIT 20")
        if rows:
            tk.Label(inner,text="  Recent operations:",bg=C["bg"],fg=C["accent4"],font=("Consolas",9,"bold")).pack(anchor="w",padx=14,pady=(10,2))
            for r in rows:
                fi=self._card(inner)
                tk.Label(fi,text=f"[{r['ts'][:16]}]  {r['filename']}",bg=C["surface"],fg=C["accent2"],font=("Consolas",9,"bold")).pack(anchor="w")
                tk.Label(fi,text=f"  {r['action'][:90]}",bg=C["surface"],fg=C["texthi"],font=("Consolas",9)).pack(anchor="w")
                if r["output_path"]:
                    op=r["output_path"]
                    tk.Button(fi,text="OPEN OUTPUT",bg=C["surface"],fg=C["accent5"],font=("Consolas",8),relief="flat",bd=0,padx=6,pady=1,cursor="hand2",command=lambda p=op:_open_file(p)).pack(anchor="w")

    def _load_notes(self):
        f=self._frames["notes"]; self._clr(f)
        inner=self._scroll_frame(f)
        af=tk.Frame(inner,bg=C["surface2"],padx=14,pady=8); af.pack(fill="x",padx=14,pady=(8,4))
        tk.Label(af,text="📝 NOTES",bg=C["surface2"],fg=C["accent"],font=("Consolas",11,"bold")).pack(anchor="w")
        row=tk.Frame(af,bg=C["surface2"]); row.pack(fill="x",pady=4)
        ne=tk.Entry(row,bg=C["surface"],fg=C["texthi"],font=("Consolas",10),relief="flat",bd=0,insertbackground=C["accent"])
        ne.pack(side="left",fill="x",expand=True,ipady=5,padx=(0,6)); ne.insert(0,"Type a note...")
        ne.bind("<FocusIn>",lambda e:(ne.delete(0,"end") if ne.get()=="Type a note..." else None))
        def _add():
            txt=ne.get().strip()
            if txt and txt!="Type a note...":
                db_run("INSERT INTO notes(ts,content) VALUES(?,?)",(datetime.datetime.now().isoformat(),txt))
                ne.delete(0,"end"); self._load_notes()
        tk.Button(row,text="+ ADD",bg=C["accent"],fg=C["bg"],font=("Consolas",9,"bold"),relief="flat",bd=0,padx=10,pady=5,cursor="hand2",command=_add).pack(side="right")
        ne.bind("<Return>",lambda e:_add())
        rows=db_exec("SELECT id,ts,content FROM notes ORDER BY pinned DESC,id DESC LIMIT 50")
        if not rows: tk.Label(inner,text="No notes yet.",bg=C["bg"],fg=C["textmid"],font=("Consolas",10),pady=20).pack(); return
        for r in rows:
            fi=self._card(inner)
            tk.Label(fi,text=r["ts"][:19],bg=C["surface"],fg=C["textdim"],font=("Consolas",8)).pack(anchor="w")
            tk.Label(fi,text=r["content"],bg=C["surface"],fg=C["texthi"],font=("Consolas",10),wraplength=750,justify="left").pack(anchor="w",pady=2)
            def _del(rid=r["id"]): db_run("DELETE FROM notes WHERE id=?",(rid,)); self._load_notes()
            tk.Button(fi,text="DELETE",bg=C["surface"],fg=C["danger"],font=("Consolas",8),relief="flat",bd=0,padx=6,pady=1,cursor="hand2",command=_del).pack(anchor="w")

    def _load_todos(self):
        f=self._frames["todos"]; self._clr(f)
        inner=self._scroll_frame(f)
        af=tk.Frame(inner,bg=C["surface2"],padx=14,pady=8); af.pack(fill="x",padx=14,pady=(8,4))
        tk.Label(af,text="✅ TODO LIST",bg=C["surface2"],fg=C["accent"],font=("Consolas",11,"bold")).pack(anchor="w")
        row=tk.Frame(af,bg=C["surface2"]); row.pack(fill="x",pady=4)
        te=tk.Entry(row,bg=C["surface"],fg=C["texthi"],font=("Consolas",10),relief="flat",bd=0,insertbackground=C["accent5"])
        te.pack(side="left",fill="x",expand=True,ipady=5,padx=(0,6))
        def _add():
            txt=te.get().strip()
            if txt:
                db_run("INSERT INTO todos(ts,content,done,priority) VALUES(?,?,0,1)",(datetime.datetime.now().isoformat(),txt))
                te.delete(0,"end"); self._load_todos()
        tk.Button(row,text="+ ADD",bg=C["accent5"],fg=C["bg"],font=("Consolas",9,"bold"),relief="flat",bd=0,padx=10,pady=5,cursor="hand2",command=_add).pack(side="right")
        te.bind("<Return>",lambda e:_add())
        rows=db_exec("SELECT id,content,done,ts FROM todos ORDER BY done,id DESC LIMIT 80")
        if not rows: tk.Label(inner,text="No tasks yet.",bg=C["bg"],fg=C["textmid"],font=("Consolas",10),pady=20).pack(); return
        pending=[r for r in rows if not r["done"]]; done=[r for r in rows if r["done"]]
        for section,items in [("PENDING",pending),("COMPLETED",done)]:
            if not items: continue
            tk.Label(inner,text=f"  {section} ({len(items)})",bg=C["bg"],fg=C["accent4"],font=("Consolas",9,"bold")).pack(anchor="w",padx=14,pady=(8,2))
            for r in items:
                fi=self._card(inner)
                icon="✅" if r["done"] else "◻️"
                lf=tk.Frame(fi,bg=C["surface"]); lf.pack(fill="x")
                clr=C["textdim"] if r["done"] else C["texthi"]
                tk.Label(lf,text=f"{icon}  {r['content']}",bg=C["surface"],fg=clr,font=("Consolas",10),wraplength=700,justify="left").pack(side="left",fill="x")
                if not r["done"]:
                    def _done2(rid=r["id"]): db_run("UPDATE todos SET done=1 WHERE id=?",(rid,)); self._load_todos()
                    tk.Button(lf,text="DONE",bg=C["accent5"],fg=C["bg"],font=("Consolas",8,"bold"),relief="flat",bd=0,padx=8,pady=2,cursor="hand2",command=_done2).pack(side="right")
                def _del(rid=r["id"]): db_run("DELETE FROM todos WHERE id=?",(rid,)); self._load_todos()
                tk.Button(lf,text="✕",bg=C["surface"],fg=C["danger"],font=("Consolas",8,"bold"),relief="flat",bd=0,padx=4,pady=2,cursor="hand2",command=_del).pack(side="right",padx=(0,4))

    def _load_diary(self):
        f=self._frames["diary"]; self._clr(f)
        inner=self._scroll_frame(f)
        af=tk.Frame(inner,bg=C["surface2"],padx=14,pady=8); af.pack(fill="x",padx=14,pady=(8,4))
        tk.Label(af,text="📔 PERSONAL DIARY",bg=C["surface2"],fg=C["gold"],font=("Consolas",11,"bold")).pack(anchor="w")
        tk.Label(af,text=f"Today: {datetime.date.today()}",bg=C["surface2"],fg=C["textdim"],font=("Consolas",8)).pack(anchor="w")
        de=tk.Text(af,bg=C["surface"],fg=C["texthi"],font=("Consolas",10),height=4,relief="flat",bd=0,insertbackground=C["gold"],wrap="word"); de.pack(fill="x",pady=4,ipady=4)
        def _add():
            txt=de.get("1.0","end").strip()
            if txt:
                db_run("INSERT INTO diary(date,content,mood) VALUES(?,?,?)",(datetime.date.today().isoformat(),txt,"neutral"))
                de.delete("1.0","end"); self._load_diary()
        tk.Button(af,text="SAVE ENTRY",bg=C["gold"],fg=C["bg"],font=("Consolas",9,"bold"),relief="flat",bd=0,padx=12,pady=5,cursor="hand2",command=_add).pack(anchor="w",pady=(4,0))
        rows=db_exec("SELECT id,date,content,mood FROM diary ORDER BY id DESC LIMIT 30")
        if not rows: tk.Label(inner,text="No diary entries.",bg=C["bg"],fg=C["textmid"],font=("Consolas",10),pady=20).pack(); return
        for r in rows:
            fi=self._card(inner)
            tk.Label(fi,text=f"📅  {r['date']}",bg=C["surface"],fg=C["gold"],font=("Consolas",9,"bold")).pack(anchor="w")
            tk.Label(fi,text=r["content"],bg=C["surface"],fg=C["texthi"],font=("Consolas",10),wraplength=750,justify="left").pack(anchor="w",pady=4)

    def _load_fc(self):
        f=self._frames["fc"]; self._clr(f)
        inner=self._scroll_frame(f)
        rows=db_exec("SELECT id,front,back,reviews,correct,wrong FROM flashcards ORDER BY id DESC")
        af=tk.Frame(inner,bg=C["surface2"],padx=14,pady=8); af.pack(fill="x",padx=14,pady=(8,4))
        tk.Label(af,text=f"📚 FLASHCARDS  —  {len(rows)} cards",bg=C["surface2"],fg=C["accent"],font=("Consolas",11,"bold")).pack(anchor="w")
        bf=tk.Frame(af,bg=C["surface2"]); bf.pack(anchor="w",pady=4)
        def _quiz():
            if not rows: messagebox.showinfo("Quiz","No cards yet!",parent=self.root); return
            FlashcardWindow(self.root,[{"front":r["front"],"back":r["back"]} for r in rows])
        tk.Button(bf,text="▶ QUIZ ME",bg=C["accent"],fg=C["bg"],font=("Consolas",10,"bold"),relief="flat",bd=0,padx=14,pady=6,cursor="hand2",command=_quiz).pack(side="left",padx=(0,8))
        af2=tk.Frame(af,bg=C["surface2"]); af2.pack(fill="x",pady=(6,0))
        qe=tk.Entry(af2,bg=C["surface"],fg=C["texthi"],font=("Consolas",9),relief="flat",bd=0,width=30); qe.pack(side="left",ipady=4,padx=(0,4)); qe.insert(0,"Question")
        ae=tk.Entry(af2,bg=C["surface"],fg=C["texthi"],font=("Consolas",9),relief="flat",bd=0,width=30); ae.pack(side="left",ipady=4,padx=(0,4)); ae.insert(0,"Answer")
        def _add():
            q=qe.get().strip(); a=ae.get().strip()
            if q and a and q!="Question" and a!="Answer":
                db_run("INSERT INTO flashcards(front,back,due) VALUES(?,?,?)",(q,a,datetime.date.today().isoformat()))
                qe.delete(0,"end"); ae.delete(0,"end"); self._load_fc()
        tk.Button(af2,text="+ ADD",bg=C["accent2"],fg=C["bg"],font=("Consolas",9,"bold"),relief="flat",bd=0,padx=8,pady=4,cursor="hand2",command=_add).pack(side="left")
        if not rows: tk.Label(inner,text="No flashcards yet.",bg=C["bg"],fg=C["textmid"],font=("Consolas",10),pady=20).pack(); return
        for r in rows:
            fi=self._card(inner)
            tk.Label(fi,text=f"Q: {r['front']}",bg=C["surface"],fg=C["accent2"],font=("Consolas",10,"bold")).pack(anchor="w")
            tk.Label(fi,text=f"A: {r['back']}",bg=C["surface"],fg=C["texthi"],font=("Consolas",10)).pack(anchor="w",pady=2)
            total=r["correct"]+r["wrong"]
            pct=f"{int(r['correct']/total*100)}%" if total else "new"
            tk.Label(fi,text=f"Reviews: {r['reviews']}  │  Correct: {r['correct']}  │  Accuracy: {pct}",bg=C["surface"],fg=C["textdim"],font=("Consolas",8)).pack(anchor="w")

    def _load_vault(self):
        f=self._frames["vault"]; self._clr(f)
        inner=self._scroll_frame(f)
        af=tk.Frame(inner,bg=C["surface2"],padx=14,pady=10); af.pack(fill="x",padx=14,pady=(8,4))
        tk.Label(af,text="🔐 PASSWORD VAULT",bg=C["surface2"],fg=C["gold"],font=("Consolas",11,"bold")).pack(anchor="w")
        row=tk.Frame(af,bg=C["surface2"]); row.pack(fill="x",pady=4)
        le=tk.Entry(row,bg=C["surface"],fg=C["texthi"],font=("Consolas",10),relief="flat",bd=0,width=18); le.pack(side="left",ipady=5,padx=(0,6)); le.insert(0,"label")
        pe=tk.Entry(row,bg=C["surface"],fg=C["texthi"],font=("Consolas",10),relief="flat",bd=0,show="•",width=28); pe.pack(side="left",ipady=5,padx=(0,6)); pe.insert(0,"password")
        def _add():
            lb=le.get().strip(); pw=pe.get().strip()
            if lb and pw and lb!="label" and pw!="password":
                enc=base64.b64encode(pw.encode()).decode()
                db_run("INSERT OR REPLACE INTO vault(label,encrypted,ts) VALUES(?,?,?)",(lb,enc,datetime.datetime.now().isoformat()))
                le.delete(0,"end"); pe.delete(0,"end"); self._load_vault()
        tk.Button(row,text="STORE",bg=C["gold"],fg=C["bg"],font=("Consolas",9,"bold"),relief="flat",bd=0,padx=12,pady=5,cursor="hand2",command=_add).pack(side="left")
        rows=db_exec("SELECT id,label,ts FROM vault ORDER BY ts DESC")
        if not rows: tk.Label(inner,text="Vault is empty.",bg=C["bg"],fg=C["textmid"],font=("Consolas",10),pady=20).pack(); return
        for r in rows:
            fi=self._card(inner)
            lf=tk.Frame(fi,bg=C["surface"]); lf.pack(fill="x")
            tk.Label(lf,text=f"🔐  {r['label']}",bg=C["surface"],fg=C["gold"],font=("Consolas",11,"bold")).pack(side="left")
            tk.Label(lf,text=f"  {r['ts'][:10]}",bg=C["surface"],fg=C["textdim"],font=("Consolas",8)).pack(side="left")
            def _reveal(label=r["label"]):
                rows2=db_exec("SELECT encrypted FROM vault WHERE label=?",(label,))
                if rows2:
                    try:
                        pwd=base64.b64decode(rows2[0]["encrypted"]).decode()
                        win=tk.Toplevel(self.root); win.title(f"Vault — {label}"); win.configure(bg=C["panel"]); win.geometry("420x160"); win.attributes("-topmost",True)
                        tk.Label(win,text=f"🔐  {label}",bg=C["panel"],fg=C["gold"],font=("Consolas",12,"bold")).pack(pady=(14,4))
                        ef=tk.Frame(win,bg=C["surface2"]); ef.pack(padx=20,fill="x")
                        ev=tk.StringVar(value=pwd)
                        ep=tk.Entry(ef,textvariable=ev,bg=C["surface2"],fg=C["texthi"],font=("Consolas",12),relief="flat",bd=0,show="•"); ep.pack(side="left",fill="x",expand=True,padx=10,ipady=8)
                        shown=[False]
                        def _tog():
                            shown[0]=not shown[0]; ep.config(show="" if shown[0] else "•"); tb.config(text="HIDE" if shown[0] else "SHOW")
                        tb=tk.Button(ef,text="SHOW",bg=C["accent"],fg=C["bg"],font=("Consolas",9,"bold"),relief="flat",bd=0,padx=8,pady=4,cursor="hand2",command=_tog); tb.pack(side="right",padx=4)
                        def _copy(): win.clipboard_clear(); win.clipboard_append(pwd)
                        tk.Button(win,text="COPY TO CLIPBOARD",bg=C["gold"],fg=C["bg"],font=("Consolas",10,"bold"),relief="flat",bd=0,padx=14,pady=8,cursor="hand2",command=_copy).pack(pady=8)
                    except: messagebox.showerror("Error","Decrypt failed.",parent=self.root)
            def _del(rid=r["id"]): db_run("DELETE FROM vault WHERE id=?",(rid,)); self._load_vault()
            tk.Button(lf,text="REVEAL",bg=C["surface2"],fg=C["gold"],font=("Consolas",8,"bold"),relief="flat",bd=0,padx=8,pady=2,cursor="hand2",command=_reveal).pack(side="right",padx=2)
            tk.Button(lf,text="DELETE",bg=C["surface2"],fg=C["danger"],font=("Consolas",8,"bold"),relief="flat",bd=0,padx=8,pady=2,cursor="hand2",command=_del).pack(side="right",padx=2)

    def _load_log(self):
        f=self._frames["log"]; self._clr(f)
        inner=self._scroll_frame(f)
        tk.Label(inner,text="📋 COMMAND AUDIT LOG",bg=C["bg"],fg=C["accent"],font=("Consolas",12,"bold"),pady=10).pack(anchor="w",padx=16)
        rows=db_exec("SELECT ts,cmd,response,duration_ms FROM cmd_log ORDER BY id DESC LIMIT 50")
        if not rows: tk.Label(inner,text="No commands logged.",bg=C["bg"],fg=C["textmid"],font=("Consolas",10),pady=20).pack(); return
        for r in rows:
            fi=self._card(inner)
            tk.Label(fi,text=f"[{r['ts'][:19]}]  {r['duration_ms']}ms",bg=C["surface"],fg=C["textdim"],font=("Consolas",8)).pack(anchor="w")
            tk.Label(fi,text=f"▶  {r['cmd'][:100]}",bg=C["surface"],fg=C["accent2"],font=("Consolas",9,"bold")).pack(anchor="w")
            tk.Label(fi,text=f"   {r['response'][:110]}",bg=C["surface"],fg=C["textmid"],font=("Consolas",9)).pack(anchor="w")

    # ── THEME ──────────────────────────────────────────────────
    def _apply_theme(self, name):
        apply_theme(name)
        self._push(f"✓ Theme: {name}","system")
        for tag,fg in [("ai",C["accent"]),("user",C["accent2"]),("system",C["textmid"]),("warn",C["warn"]),("error",C["danger"])]:
            self._con.tag_config(tag, foreground=fg)
        self._status_lbl.config(fg=C["accent"])

    def _show_calc(self): CalcWindow(self.root)

    # ── API CONFIG ─────────────────────────────────────────────
    def _show_api(self):
        win=tk.Toplevel(self.root); win.title("API Config — SHIVA OMEGA")
        win.configure(bg=C["panel"]); win.geometry("560x460")
        win.resizable(False,False); win.grab_set(); win.attributes("-topmost",True)
        tk.Label(win,text="⬡  NEURAL API CONFIGURATION",bg=C["panel"],fg=C["accent"],font=("Consolas",14,"bold")).pack(pady=(16,4))
        tk.Label(win,text="Claude · Gemini (FREE) · Ollama (local). Keys saved forever.",bg=C["panel"],fg=C["textdim"],font=("Consolas",9)).pack()
        tk.Frame(win,bg=C["border2"],height=1).pack(fill="x",padx=20,pady=8)
        entries={}
        for name,env,clr,hint in [
            ("Anthropic Claude","ANTHROPIC_API_KEY",C["accent"],"console.anthropic.com"),
            ("Google Gemini (FREE tier)","GEMINI_API_KEY",C["accent2"],"aistudio.google.com/app/apikey"),
        ]:
            ff=tk.Frame(win,bg=C["surface2"]); ff.pack(fill="x",padx=20,pady=4)
            tk.Label(ff,text=f"⬡  {name}",bg=C["surface2"],fg=clr,font=("Consolas",10,"bold")).pack(anchor="w",padx=10,pady=(8,2))
            tk.Label(ff,text=hint,bg=C["surface2"],fg=C["textdim"],font=("Consolas",8)).pack(anchor="w",padx=10)
            saved=_env_key(env)
            e=tk.Entry(ff,bg=C["surface"],fg=C["texthi"],font=("Consolas",10),relief="flat",bd=0,insertbackground=clr,show="•",width=54)
            if saved: e.insert(0,saved)
            e.pack(padx=10,pady=(2,10),fill="x",ipady=7); entries[env]=e
        # Ollama
        tk.Frame(win,bg=C["border2"],height=1).pack(fill="x",padx=20,pady=(4,0))
        of=tk.Frame(win,bg=C["surface2"]); of.pack(fill="x",padx=20,pady=4)
        tk.Label(of,text="🦙  Ollama — FREE local AI",bg=C["surface2"],fg=C["accent5"],font=("Consolas",10,"bold")).pack(anchor="w",padx=10,pady=(8,2))
        tk.Label(of,text="Get: https://ollama.com/download  then run: ollama serve",bg=C["surface2"],fg=C["textdim"],font=("Consolas",8)).pack(anchor="w",padx=10)
        hr=tk.Frame(of,bg=C["surface2"]); hr.pack(fill="x",padx=10,pady=(4,2))
        tk.Label(hr,text="Host:",bg=C["surface2"],fg=C["textmid"],font=("Consolas",9),width=7,anchor="w").pack(side="left")
        ol_host=tk.Entry(hr,bg=C["surface"],fg=C["texthi"],font=("Consolas",10),relief="flat",bd=0)
        ol_host.insert(0,_env_key("OLLAMA_HOST") or "http://localhost:11434"); ol_host.pack(side="left",fill="x",expand=True,ipady=5); entries["OLLAMA_HOST"]=ol_host
        mr=tk.Frame(of,bg=C["surface2"]); mr.pack(fill="x",padx=10,pady=2)
        tk.Label(mr,text="Model:",bg=C["surface2"],fg=C["textmid"],font=("Consolas",9),width=7,anchor="w").pack(side="left")
        ol_model=tk.Entry(mr,bg=C["surface"],fg=C["texthi"],font=("Consolas",10),relief="flat",bd=0)
        ol_model.insert(0,_env_key("OLLAMA_MODEL") or "llama3"); ol_model.pack(side="left",fill="x",expand=True,ipady=5); entries["OLLAMA_MODEL"]=ol_model
        ol_st=tk.Label(of,text="",bg=C["surface2"],fg=C["textdim"],font=("Consolas",8)); ol_st.pack(anchor="w",padx=10)
        def _chk():
            if _ollama_running(): ol_st.config(text="✅ Ollama running!",fg=C["accent5"])
            else: ol_st.config(text="✗ Not running — start: ollama serve",fg=C["danger"])
        tk.Button(of,text="⟳ Check",bg=C["surface"],fg=C["accent5"],font=("Consolas",8,"bold"),relief="flat",bd=0,padx=8,pady=3,cursor="hand2",command=_chk).pack(anchor="w",padx=10,pady=(2,8))
        slbl=tk.Label(win,text="",bg=C["panel"],fg=C["accent5"],font=("Consolas",9)); slbl.pack(pady=4)
        def _save():
            saved_any=False
            for env,e in entries.items():
                v=e.get().strip().strip('"').strip("'")
                if env in ("OLLAMA_HOST","OLLAMA_MODEL"):
                    if v: os.environ[env]=v; db_set(env.lower(),v); saved_any=True
                elif v and len(v)>8: os.environ[env]=v; db_set(env.lower(),v); saved_any=True
            if not saved_any: slbl.config(text="No valid key entered.",fg=C["danger"]); return
            slbl.config(text="Saved! Testing..."); win.update()
            def _test():
                ck=_env_key("ANTHROPIC_API_KEY"); gk=_env_key("GEMINI_API_KEY"); ol=_ollama_running()
                res=None; prov=""
                if ck: res=call_claude("Reply exactly: OMEGA ONLINE"); prov="Claude"
                if not res and gk: res=call_gemini("Reply exactly: OMEGA ONLINE"); prov=_ai_provider
                if not res and ol: res=call_ollama("Reply exactly: OMEGA ONLINE"); prov=_ai_provider
                def _done():
                    if res and "OMEGA" in str(res).upper():
                        slbl.config(text=f"✅ {prov} connected! OMEGA ONLINE",fg=C["accent5"])
                        self._q.put(("ai_on","ONLINE ("+_ai_provider+")"))
                        self._push(f"✅ AI ACTIVATED — {prov}","hi"); win.after(1800,win.destroy)
                    elif ol and not ck and not gk:
                        slbl.config(text="Ollama running — local AI active!",fg=C["accent5"])
                        self._q.put(("ai_on","Ollama/"+(ol_model.get() or "llama3")))
                        win.after(1800,win.destroy)
                    else:
                        slbl.config(text="Settings saved. Type anything to test.",fg=C["warn"])
                        win.after(2000,win.destroy)
                win.after(0,_done)
            threading.Thread(target=_test,daemon=True).start()
        bf=tk.Frame(win,bg=C["panel"]); bf.pack(pady=10)
        tk.Button(bf,text="  ⬡  ESTABLISH NEURAL LINK  ⬡  ",bg=C["accent"],fg=C["bg"],font=("Consolas",11,"bold"),relief="flat",bd=0,padx=12,pady=10,cursor="hand2",command=_save).pack(side="left",padx=8)
        tk.Button(bf,text="CANCEL",bg=C["surface2"],fg=C["textmid"],font=("Consolas",9,"bold"),relief="flat",bd=0,padx=12,pady=10,cursor="hand2",command=win.destroy).pack(side="left")

    # ── LOAD KEYS + BOOT ──────────────────────────────────────
    def _load_keys(self):
        for env,db_k in [("ANTHROPIC_API_KEY","anthropic_api_key"),("GEMINI_API_KEY","gemini_api_key"),("OLLAMA_HOST","ollama_host"),("OLLAMA_MODEL","ollama_model")]:
            if not os.environ.get(env,"").strip():
                s=db_get(db_k,"")
                if s: os.environ[env]=s
        if _env_key("ANTHROPIC_API_KEY") or _env_key("GEMINI_API_KEY"):
            self._q.put(("ai_on","ONLINE"))
        elif _ollama_running():
            self._q.put(("ai_on","Ollama/"+(_env_key("OLLAMA_MODEL") or "llama3")))

    def _boot(self):
        LINES=[
            ("╔═══════════════════════════════════════════════════════════════╗","gold"),
            ("║  S.H.I.V.A  OMEGA  v16.0  ◈  YEAR 5020  ◈  DESKTOP EDITION  ║","gold"),
            ("║  Synthetic Hyper-Intelligence Virtual Architect               ║","gold"),
            ("╚═══════════════════════════════════════════════════════════════╝","gold"),
            ("","system"),
            (f"  ◈  Platform : {platform.system()} {platform.release()}","system"),
            (f"  ◈  Python   : {platform.python_version()}","system"),
            (f"  ◈  Database : {DB_PATH}","system"),
            (f"  ◈  Pillow   : {'✓ Image editing READY' if PIL_OK else '✗ pip install pillow'}","system"),
            (f"  ◈  python-docx: {'✓ DOCX export READY' if DOCX_OK else '✗ pip install python-docx'}","system"),
            (f"  ◈  reportlab: {'✓ PDF export READY' if PDF_OK else '✗ pip install reportlab'}","system"),
            ("","system"),
            ("  ⬡  ALL QUANTUM PATHWAYS INITIALIZED — OMEGA v16.0 ONLINE","hi"),
            ("","system"),
            ("  ✨  WHAT'S NEW IN v16.0:","warn"),
            ("  📎 FILE PROCESSOR — Click the 📎 button next to input or press F4","green"),
            ("     Supports: Images • Videos • DOCX • PDF • Code • CSV/Excel","green"),
            ("  🖼️  IMAGE EDITING — resize, rotate, grayscale, blur, sharpen, filters...","green"),
            ("  🎬 VIDEO TOOLS — extract audio, thumbnail, convert (needs ffmpeg)","green"),
            ("  📝 DOCX/PDF — summarize, translate, fix grammar, rewrite, expand","green"),
            ("  💻 CODE — explain, fix bugs, optimize, add comments → opens in Notepad","green"),
            ("  📄 EXPORT — 'save as docx' or 'save as pdf' → exports last AI answer","green"),
            ("  🎨 IMAGE GEN — FIXED! 3 providers + magic bytes verification","green"),
            ("","system"),
            ("  ⌨️  HOTKEYS: F2=Voice toggle  │  F3=Mic listen  │  F4=File processor","system"),
            ("","system"),
        ]
        if not has_ai():
            LINES += [
                ("  ─── AI OFFLINE — click SET API KEY (bottom of sidebar) ───","warn"),
                ("  Claude: console.anthropic.com  │  Gemini FREE: aistudio.google.com","warn"),
                ("  Or FREE local: https://ollama.com/download → ollama serve","warn"),
            ]
        LINES.append(("  Type 'help' for the full command atlas. ⬡","system"))
        def _show(i=0):
            if i < len(LINES):
                self._push(*LINES[i])
                self.root.after(50, lambda: _show(i+1))
        _show()

    # ── VOICE ──────────────────────────────────────────────────
    def _toggle_voice(self):
        global _voice_on
        _voice_on = not _voice_on
        if _voice_on:
            self._voice_btn.config(fg=C["accent2"])
            self._push("🔊 Voice ON — OMEGA will speak responses.","system")
            speak("Voice activated.")
        else:
            stop_speaking()
            self._voice_btn.config(fg=C["textdim"])
            self._push("🔇 Voice OFF — silent mode.","system")

    def _start_listen(self):
        if not STT_OK:
            self._push("❌ pip install SpeechRecognition pyaudio","warn"); return
        if self._listening: return
        self._listening = True
        self._mic_btn.config(fg=C["accent3"])
        self._push("🎤 Listening... speak now!","warn")
        speak("Yes, I am listening.")
        def _got(text):
            self._listening = False
            self.root.after(0, lambda: self._mic_btn.config(fg=C["textdim"]))
            self._q.put(("status","◈  OMEGA READY"))
            if text is None: self._push("🎤 No audio detected.","system")
            elif text == "": self._push("🎤 Could not understand.","system")
            else:
                self._push(f'🎤 Heard: "{text}"',"user")
                self.root.after(0, lambda t=text: self._cmd_run(t))
        listen_once(_got, timeout=7)

    def _on_close(self): self.root.destroy()
    def run(self): self.root.mainloop()


# ══════════════════════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════════════════════
if __name__ == "__main__":
    if sys.platform == "win32":
        try:
            import ctypes; ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except: pass

    print("═"*66)
    print("  S.H.I.V.A  OMEGA  v16.0  ◈  YEAR 5020  ◈  DESKTOP EDITION")
    print("═"*66)
    print(f"  Python: {platform.python_version()}  |  OS: {platform.system()} {platform.release()}")
    print(f"  Pillow: {'✓' if PIL_OK else '✗'}  "
          f"python-docx: {'✓' if DOCX_OK else '✗'}  "
          f"reportlab: {'✓' if PDF_OK else '✗'}  "
          f"psutil: {'✓' if PSU_OK else '✗'}")
    print("  Launching GUI...")
    print("═"*66)
    try:
        OmegaGUI().run()
    except Exception as e:
        print(f"\nFatal: {e}"); traceback.print_exc()
        input("Press Enter to exit...")
        

import json

DEFAULT_REPO = "ebe-d/vocalyx"


def to_lines(text: str):
    return [line + "\n" for line in text.splitlines()]


_SECRET_HELPER_CODE = '''
_SECRET_DIAGNOSTICS = {}


def _apply_env_text(raw_text):
    if not raw_text:
        return 0
    count = 0
    s = raw_text.strip()
    if s.startswith("{") and s.endswith("}"):
        try:
            data = json.loads(s)
            if isinstance(data, dict):
                for k, v in data.items():
                    if k and v is not None and not os.environ.get(str(k).strip()):
                        os.environ[str(k).strip()] = str(v).strip()
                        count += 1
                return count
        except Exception:
            pass
    for raw_line in s.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and v and not os.environ.get(k):
            os.environ[k] = v
            count += 1
    return count


def _read_provider_secret(name):
    # 1. Google Colab Secrets (left sidebar -> key icon -> toggle Notebook access ON)
    try:
        from google.colab import userdata
        try:
            val = (userdata.get(name) or "").strip()
            if val:
                _SECRET_DIAGNOSTICS[name] = "Colab userdata"
                return val
        except Exception as colab_err:
            _SECRET_DIAGNOSTICS[name] = f"Colab userdata: {type(colab_err).__name__}: {colab_err}"
    except ImportError:
        pass

    # 2. Kaggle Secrets (Add-ons -> Secrets -> check Attach to Notebook)
    try:
        from kaggle_secrets import UserSecretsClient
        client = UserSecretsClient()
        try:
            val = (client.get_secret(name) or "").strip()
            if val:
                _SECRET_DIAGNOSTICS[name] = "Kaggle UserSecretsClient"
                return val
        except Exception as kag_err:
            _SECRET_DIAGNOSTICS[name] = f"Kaggle Secrets: {type(kag_err).__name__}: {kag_err}"
    except ImportError:
        pass

    return ""


def _get_secret(name, default=""):
    val = os.environ.get(name, "").strip()
    if val:
        return val

    # Check bulk VOCALYX_ENV secret on either Colab or Kaggle once if present
    if not os.environ.get("_VOCALYX_ENV_CHECKED"):
        os.environ["_VOCALYX_ENV_CHECKED"] = "1"
        bulk = _read_provider_secret("VOCALYX_ENV")
        if bulk:
            _apply_env_text(bulk)

    val = os.environ.get(name, "").strip() or _read_provider_secret(name)
    if val:
        os.environ[name] = val
        return val
    return default
'''.strip()


def _render(template: str, cfg: dict) -> str:
    out = template
    for key, value in cfg.items():
        out = out.replace(f"__{key}__", value)
    return out


def build_notebook(platform: str) -> dict:
    is_colab = platform == "colab"
    cfg = {
        "WORK_DIR": "/content" if is_colab else "/kaggle/working",
        "DEST_DIR": "/content/vocalyx" if is_colab else "/kaggle/working/vocaly",
        "DEFAULT_REPO": DEFAULT_REPO,
        "SECRET_HELPER": _SECRET_HELPER_CODE,
        "PLATFORM_NAME": "Google Colab" if is_colab else "Kaggle",
        "ACCEL_HINT": (
            "Runtime → Change runtime type → **T4 GPU** (Hardware accelerator)"
            if is_colab
            else "Right sidebar → **Accelerator:** **GPU T4 x2** (or **GPU P100**)"
        ),
        "SECRETS_UI": (
            "Left sidebar → **🔑 Secrets** → add `NGROK_AUTH_TOKEN` and toggle **Notebook access ON**"
            if is_colab
            else "Top bar → **Add-ons → Secrets** → add `NGROK_AUTH_TOKEN` and check the **Attach** box"
        ),
        "ZIP_FALLBACK_NOTE": (
            " (or extracts `/content/vocalyx.zip` if uploaded)" if is_colab else ""
        ),
    }

    if is_colab:
        header_md = """# 🎙️ Vocalyx — Google Colab Dedicated GPU Server (Git-Synced)

Run the entire **Vocalyx** AI Telephony & Voice Cloning Platform on a free **NVIDIA T4 GPU (16 GB VRAM)** on Google Colab with automatic **GitHub sync** and **Colab Secrets** support.

### ⚡ Highlights:
- 🔄 **Zero Zip Uploads:** Pulls the latest backend, F5-TTS / LuxTTS / Edge-TTS engines & voice assets directly from GitHub (`ebe-d/vocalyx`), with `/content/vocalyx.zip` supported as an offline fallback.
- 🔐 **Clean Secret Loading:** Reads `NGROK_AUTH_TOKEN` from Colab **🔑 Secrets** (and falls back cleanly to Kaggle Secrets or `.env`).
- 🚀 **Real-Time Hybrid TTS:** Supports F5-TTS Flow-Matching voice cloning, ultra-fast LuxTTS, and Native English / Kannada / Hindi neural studio voices.
- ⚡ **5-Second Hot Reload:** Use **Step 7** anytime you push backend changes without reinstalling dependencies.

---

### ⚠️ One-Time Google Colab Setup Before Running:
1. Top menu → **Runtime → Change runtime type → T4 GPU**
2. Left sidebar → **🔑 Secrets** (only 1 required secret!):
   - `NGROK_AUTH_TOKEN` *(required to expose the live HTTPS backend URL)* — make sure **"Notebook access"** is toggled **ON**!
   - `GITHUB_TOKEN` *(only needed if your GitHub repo is Private; leave unset if Public)*
   - **All other API keys (`GROQ_API_KEY`, `TWILIO_*`, `TELEGRAM_*`, `WHATSAPP_*`) are entered directly in the Frontend Settings UI** — no `.env` or extra secrets required!
"""
    else:
        header_md = """# 🎙️ Vocalyx — Kaggle Dedicated GPU Server (Git-Synced)

Run the entire **Vocalyx** AI Telephony & Voice Cloning Platform on a free, dedicated **NVIDIA T4 / P100 GPU** on Kaggle with automatic **GitHub sync** and **Kaggle Secrets** support.

### ⚡ Highlights:
- 🔄 **Zero Zip Uploads:** Pulls the latest backend & audio assets directly from your GitHub repository (`ebe-d/vocalyx`).
- 🔐 **Clean Secret Loading:** Reads `NGROK_AUTH_TOKEN` cleanly from Kaggle **Add-ons → Secrets** (and also supports Colab `userdata` if opened in Colab).
- 🚀 **Real-Time Hybrid TTS:** Supports F5-TTS Flow-Matching, ultra-fast LuxTTS, and Native Indic/English Neural voices.
- ⚡ **5-Second Hot Reload:** Use **Step 7** anytime you push backend changes without reinstalling dependencies.

---

### ⚠️ One-Time Kaggle Setup Before Running:
1. Right sidebar → **Accelerator:** **GPU T4 x2** (or **GPU P100**)
2. Right sidebar → **Internet:** **On**
3. Top bar → **Add-ons → Secrets** (only 1 required secret!):
   - `NGROK_AUTH_TOKEN` *(required to expose the live HTTPS backend URL)* — make sure the **checkbox next to `NGROK_AUTH_TOKEN` is checked**!
   - `GITHUB_TOKEN` *(only needed if repo is Private; skip if Public)*
   - **All other API keys (`GROQ_API_KEY`, `TWILIO_*`, `TELEGRAM_*`, `WHATSAPP_*`) are entered directly in the Frontend Settings UI** — no `.env` or extra Kaggle Secrets required!
"""

    step2_code = _render(
        '''import os, shutil, subprocess, sys

WORK_DIR = "__WORK_DIR__"
lux_dir = os.path.join(WORK_DIR, "LuxTTS")

# Ensure ffmpeg is installed (needed for pydub / reference clip trimming & Edge-TTS wav conversion)
if not shutil.which("ffmpeg"):
    print("📦 Installing ffmpeg...")
    os.system("apt-get -qq -y update && apt-get -qq -y install ffmpeg >/dev/null 2>&1")

# 1. Clone LuxTTS repository if not already cloned
if not os.path.isdir(lux_dir):
    subprocess.run(["git", "clone", "https://github.com/ysharma3501/LuxTTS.git", lux_dir], check=True)

# 2. Install LuxTTS & neural vocoder dependencies
!pip install -q -r {lux_dir}/requirements.txt
!pip install -q git+https://github.com/ysharma3501/LinaCodec.git
!pip install -q piper-phonemize || pip install -q piper_phonemize -f https://k2-fsa.github.io/icefall/piper_phonemize.html || pip install -q piper-phonemize-cross

# 3. Install F5-TTS and Edge-TTS directly
!pip install -q f5-tts edge-tts

# 4. Install Vocalyx server dependencies
!pip install -q fastapi uvicorn[standard] pyngrok twilio groq sqlalchemy sentence-transformers faiss-cpu pypdf python-multipart soundfile

# 5. Verify F5-TTS import
try:
    import f5_tts
    print("✅ F5-TTS package verified successfully!")
except ImportError:
    print("⚠️ Installing F5-TTS from GitHub repository...")
    !pip install -q git+https://github.com/SWivid/F5-TTS.git

print("✅ All LuxTTS, F5-TTS, and Vocalyx dependencies installed successfully!")
''',
        cfg,
    )

    step3_code = _render(
        '''import os, sys, glob, json, shutil, subprocess

DEFAULT_REPO = "__DEFAULT_REPO__"
WORK_DIR = "__WORK_DIR__"
dest_dir = "__DEST_DIR__"
backend_dir = os.path.join(dest_dir, "backend")
tts_out = os.path.join(backend_dir, "tts_output")
docs_out = os.path.join(backend_dir, "uploaded_docs")

__SECRET_HELPER__

github_repo = _get_secret("GITHUB_REPO", DEFAULT_REPO).replace("https://github.com/", "").strip("/")
github_token = _get_secret("GITHUB_TOKEN", "")
branch = _get_secret("GITHUB_BRANCH", "main")

if github_token:
    clone_url = f"https://x-access-token:{github_token}@github.com/{github_repo}.git"
else:
    clone_url = f"https://github.com/{github_repo}.git"

# 1. Clone or pull latest commit from GitHub (with optional Colab zip fallback)
try:
    if os.path.isdir(os.path.join(dest_dir, ".git")):
        print(f"🔄 Pulling latest changes from github.com/{github_repo} ({branch})...")
        subprocess.run(["git", "-C", dest_dir, "remote", "set-url", "origin", clone_url], check=True)
        subprocess.run(["git", "-C", dest_dir, "fetch", "--depth", "1", "origin", branch], check=True)
        subprocess.run(["git", "-C", dest_dir, "reset", "--hard", f"origin/{branch}"], check=True)
        print("✅ Repository updated to latest commit!")
    else:
        if os.path.exists(dest_dir) and not os.listdir(dest_dir):
            shutil.rmtree(dest_dir, ignore_errors=True)
        if not os.path.exists(dest_dir):
            print(f"📦 Cloning github.com/{github_repo} ({branch})...")
            subprocess.run(["git", "clone", "--depth", "1", "-b", branch, clone_url, dest_dir], check=True)
            print("✅ Repository cloned successfully!")
        else:
            print(f"ℹ️ Using existing folder {dest_dir}; syncing via git init/fetch...")
            subprocess.run(["git", "-C", dest_dir, "init"], check=True)
            subprocess.run(["git", "-C", dest_dir, "remote", "remove", "origin"], check=False)
            subprocess.run(["git", "-C", dest_dir, "remote", "add", "origin", clone_url], check=True)
            subprocess.run(["git", "-C", dest_dir, "fetch", "--depth", "1", "origin", branch], check=True)
            subprocess.run(["git", "-C", dest_dir, "reset", "--hard", f"origin/{branch}"], check=True)
            print("✅ Repository synced to latest commit!")
except Exception as git_err:
    zip_cand = os.path.join(WORK_DIR, "vocalyx.zip")
    if os.path.exists(zip_cand):
        print(f"⚠️ Git sync skipped ({git_err}); extracting {zip_cand}...")
        os.makedirs(dest_dir, exist_ok=True)
        subprocess.run(["unzip", "-q", "-o", zip_cand, "-d", dest_dir], check=True)
        print("✅ Extracted vocalyx.zip!")
    else:
        raise

os.makedirs(tts_out, exist_ok=True)
os.makedirs(docs_out, exist_ok=True)

# 2. Ensure voice_clone.mp3 is present in root, backend/, and WORK_DIR
vclones = [p for p in [
    os.path.join(dest_dir, "voice_clone.mp3"),
    os.path.join(backend_dir, "voice_clone.mp3"),
] + glob.glob(os.path.join(WORK_DIR, "**/voice_clone.mp3"), recursive=True) if os.path.exists(p) and os.path.getsize(p) > 0]

if vclones:
    vc_src = vclones[0]
    for target in [
        os.path.join(dest_dir, "voice_clone.mp3"),
        os.path.join(backend_dir, "voice_clone.mp3"),
        os.path.join(WORK_DIR, "voice_clone.mp3"),
    ]:
        if os.path.abspath(vc_src) != os.path.abspath(target):
            shutil.copy2(vc_src, target)
    print(f"✅ Voice clone audio synced from: {vc_src}")
else:
    print(f"⚠️ WARNING: voice_clone.mp3 not found in repo or {WORK_DIR}!")

# 3. Sync default_voices into backend/default_voices and backend/tts_output
dv_sources = [
    os.path.join(dest_dir, "default_voices"),
    os.path.join(backend_dir, "default_voices"),
    os.path.join(WORK_DIR, "default_voices"),
] + glob.glob("/kaggle/input/**/default_voices", recursive=True)

for src in dv_sources:
    files = glob.glob(os.path.join(src, "*.*")) if os.path.isdir(src) else []
    if files:
        for f in files:
            for target_d in [
                os.path.join(dest_dir, "default_voices"),
                os.path.join(backend_dir, "default_voices"),
                tts_out,
                os.path.join(WORK_DIR, "default_voices"),
                os.path.join(WORK_DIR, "tts_output"),
            ]:
                os.makedirs(target_d, exist_ok=True)
                dst_f = os.path.join(target_d, os.path.basename(f))
                if os.path.abspath(f) != os.path.abspath(dst_f):
                    shutil.copy2(f, dst_f)
        print(f"✅ Synced {len(files)} studio voice files into {tts_out}")
        break

# 4. Generate studio carrier voices only if any are still missing
try:
    for d in [os.path.join(dest_dir, "default_voices"), tts_out]:
        os.makedirs(d, exist_ok=True)
        voices_spec = [
            ("joanna_greeting.wav", "joanna_greeting.mp3", "en-US-JennyNeural", "Hello, thank you for calling Vocalyx! My name is Joanna. How may I assist you today?"),
            ("matthew_greeting.wav", "matthew_greeting.mp3", "en-US-GuyNeural", "Hello there, thank you for calling Vocalyx. This is Matthew speaking. How can I help you today?"),
            ("sapna_greeting.wav", "sapna_greeting.mp3", "kn-IN-SapnaNeural", "ನಮಸ್ಕಾರ, ವೋಕಲಿಕ್ಸ್‌ಗೆ ಸ್ವಾಗತ! ನನ್ನ ಹೆಸರು ಸ್ವಪ್ನಾ."),
            ("gagan_greeting.wav", "gagan_greeting.mp3", "kn-IN-GaganNeural", "ನಮಸ್ಕಾರ, ವೋಕಲಿಕ್ಸ್‌ಗೆ ಸ್ವಾಗತ! ನನ್ನ ಹೆಸರು ಗಗನ್."),
            ("swara_greeting.wav", "swara_greeting.mp3", "hi-IN-SwaraNeural", "नमस्ते, वोकलिक्स में आपका स्वागत है! मेरा नाम स्वरा है।"),
            ("madhur_greeting.wav", "madhur_greeting.mp3", "hi-IN-MadhurNeural", "नमस्ते, वोकलिक्स में आपका स्वागत है! मेरा नाम मधुर है।"),
        ]
        for wav_name, mp3_name, voice_id, text_line in voices_spec:
            wav_p = os.path.join(d, wav_name)
            if not os.path.exists(wav_p):
                mp3_p = os.path.join(d, mp3_name)
                subprocess.run([sys.executable, "-m", "edge_tts", "--text", text_line, "--voice", voice_id, "--write-media", mp3_p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                subprocess.run(["ffmpeg", "-y", "-i", mp3_p, "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", wav_p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        f_ref_wav = os.path.join(d, "female_reference.wav")
        j_wav = os.path.join(d, "joanna_greeting.wav")
        if not os.path.exists(f_ref_wav) and os.path.exists(j_wav):
            shutil.copy2(j_wav, f_ref_wav)
except Exception as _v_err:
    print(f"Voice check note: {_v_err}")

print("✅ Step 3 complete: Code & audio assets synced!")
''',
        cfg,
    )

    step4_code = _render(
        '''import os, glob, json

# Engine defaults
os.environ.setdefault("TWILIO_VOICE_ENGINE", "f5tts")
os.environ.setdefault("TTS_ENGINE", "f5tts")
os.environ.setdefault("WHATSAPP_FROM_PHONE", "whatsapp:+14155238886")

# Optional emergency inline fallback (leave blank when using Colab/Kaggle Secrets)
MANUAL_NGROK_TOKEN = ""

__SECRET_HELPER__

if MANUAL_NGROK_TOKEN.strip() and not os.environ.get("NGROK_AUTH_TOKEN"):
    os.environ["NGROK_AUTH_TOKEN"] = MANUAL_NGROK_TOKEN.strip()

# Trigger provider lookup
_token = _get_secret("NGROK_AUTH_TOKEN", "")

# Optional .env files in working dir, repo, or Kaggle Datasets
for _env_cand in [
    os.path.join("__WORK_DIR__", ".env"),
    os.path.join("__DEST_DIR__", ".env"),
] + glob.glob("/kaggle/input/**/.env", recursive=True):
    if os.path.exists(_env_cand):
        try:
            with open(_env_cand, "r", encoding="utf-8") as _ef:
                _apply_env_text(_ef.read())
        except Exception:
            pass

ngrok_ok = bool(os.environ.get("NGROK_AUTH_TOKEN", "").strip())
if ngrok_ok:
    print("  NGROK_AUTH_TOKEN: ✅ loaded")
else:
    diag = _SECRET_DIAGNOSTICS.get("NGROK_AUTH_TOKEN", "Neither Colab userdata nor kaggle_secrets returned a value")
    print(f"  NGROK_AUTH_TOKEN: ❌ NOT SET ({diag})")
    print("  👉 Fix: __SECRETS_UI__ (or paste into MANUAL_NGROK_TOKEN above).")
print("ℹ️  Frontend Token Mode active: Groq, Twilio, Telegram, WhatsApp & SMS keys are set directly in the web Settings UI.")
print("✅ Step 4 complete!")
''',
        cfg,
    )

    step5_code = _render(
        '''import sys, os, time, subprocess

for k in ["PYTHONHASHSEED", "PYTHONDEVMODE"]:
    os.environ.pop(k, None)
os.environ["PYTHONHASHSEED"] = "0"

WORK_DIR = "__WORK_DIR__"
dest_dir = "__DEST_DIR__"
backend_dir = os.path.join(dest_dir, "backend")
os.makedirs(dest_dir, exist_ok=True)
os.chdir(dest_dir)

# Configure module search paths
for p in [dest_dir, backend_dir, os.path.join(WORK_DIR, "LuxTTS"), WORK_DIR]:
    if os.path.exists(p) and p not in sys.path:
        sys.path.insert(0, p)

from backend import config, tts_engine
tts_engine.config = config

# Ensure F5-TTS is available
try:
    import f5_tts
except ImportError:
    print("📦 Auto-installing f5-tts...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "f5-tts"])

print("🔥 Pre-warming natural cloned voice on dedicated NVIDIA GPU...")
t0 = time.time()
tts_engine.prewarm_engine()
print(f"✅ Pre-warm complete in {time.time() - t0:.2f}s!")
print("✅ Telephony audio ready: prewarmed_greeting.wav, prewarmed_reprompt.wav, prewarmed_goodbye.wav")

# Benchmark dynamic synthesis speed
print("⚡ Testing live dynamic synthesis speed:")
tb = time.time()
test_path = tts_engine.synthesize("Hello, this is Alex calling from Vocalyx. How may I assist you today?")
print(f"🎉 Benchmark complete: Generated cloned speech in {time.time() - tb:.3f}s!")
''',
        cfg,
    )

    step6_code = _render(
        '''import os, sys, json, time, subprocess
from pyngrok import ngrok, conf

WORK_DIR = "__WORK_DIR__"
dest_dir = "__DEST_DIR__"
lux_dir = os.path.join(WORK_DIR, "LuxTTS")

__SECRET_HELPER__

# 1. Clean up any existing server processes
os.system("pkill -9 -f 'main.py' 2>/dev/null")
os.system("pkill -9 -f 'uvicorn' 2>/dev/null")
time.sleep(1)

# 2. Load NGROK_AUTH_TOKEN from env, Colab userdata, or Kaggle Secrets
NGROK_AUTH_TOKEN = _get_secret("NGROK_AUTH_TOKEN", "")
if not NGROK_AUTH_TOKEN:
    diag = _SECRET_DIAGNOSTICS.get("NGROK_AUTH_TOKEN", "")
    raise RuntimeError(
        f"NGROK_AUTH_TOKEN is missing! ({diag}) "
        "__SECRETS_UI__, then re-run Step 4 or Step 6."
    )

conf.get_default().auth_token = NGROK_AUTH_TOKEN
try:
    ngrok.set_auth_token(NGROK_AUTH_TOKEN)
except Exception as _ngrok_err:
    if "already set" not in str(_ngrok_err).lower():
        raise
try:
    ngrok.kill()
except Exception:
    pass

tunnel = ngrok.connect(8000)
public_url = str(tunnel.public_url).rstrip("/")
os.environ["PUBLIC_BASE_URL"] = public_url

print("=" * 65)
print("🚀 VOCALYX MULTI-TURN AI TELEPHONY IS LIVE (__PLATFORM_NAME__)!")
print(f"🌐 PUBLIC BASE URL: {public_url}")
print(f"📞 TWILIO WEBHOOK URL: {public_url}/api/twilio/voice")
print("=" * 65)
print("👉 Paste the PUBLIC BASE URL into your Frontend Settings as 'Backend API URL' — then enter Groq, Twilio & Alerts keys right in the UI!")

# 3. Launch FastAPI server
for k in ["PYTHONHASHSEED", "PYTHONDEVMODE"]:
    os.environ.pop(k, None)

env_vars = dict(
    os.environ,
    PUBLIC_BASE_URL=public_url,
    PORT="8000",
    PYTHONHASHSEED="0",
    PYTHONPATH=f"{dest_dir}:{os.path.join(dest_dir, 'backend')}:{lux_dir}:{WORK_DIR}"
)

proc = subprocess.Popen(
    [sys.executable, "-u", "main.py"],
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1,
    cwd=dest_dir,
    env=env_vars
)
time.sleep(2)

try:
    for line in iter(proc.stdout.readline, ""):
        print(line, end="", flush=True)
except KeyboardInterrupt:
    print("Shutting down server...")
    proc.terminate()
    ngrok.kill()
''',
        cfg,
    )

    step7_code = _render(
        '''import os, sys, glob, json, shutil, subprocess, time
from pyngrok import ngrok, conf

WORK_DIR = "__WORK_DIR__"
dest_dir = "__DEST_DIR__"
backend_dir = os.path.join(dest_dir, "backend")
tts_out = os.path.join(backend_dir, "tts_output")
lux_dir = os.path.join(WORK_DIR, "LuxTTS")

print("🛑 Stopping running server...")
os.system("pkill -9 -f 'main.py' 2>/dev/null")
os.system("pkill -9 -f 'uvicorn' 2>/dev/null")
time.sleep(1)

__SECRET_HELPER__

branch = _get_secret("GITHUB_BRANCH", "main")
github_repo = _get_secret("GITHUB_REPO", "__DEFAULT_REPO__").replace("https://github.com/", "").strip("/")
github_token = _get_secret("GITHUB_TOKEN", "")
if github_token:
    subprocess.run(["git", "-C", dest_dir, "remote", "set-url", "origin", f"https://x-access-token:{github_token}@github.com/{github_repo}.git"], check=True)

print(f"🔄 Fetching latest code from GitHub ({branch})...")
subprocess.run(["git", "-C", dest_dir, "fetch", "--depth", "1", "origin", branch], check=True)
subprocess.run(["git", "-C", dest_dir, "reset", "--hard", f"origin/{branch}"], check=True)

# Re-sync studio voices & voice_clone.mp3
for f in glob.glob(os.path.join(dest_dir, "default_voices", "*.*")):
    os.makedirs(tts_out, exist_ok=True)
    shutil.copy2(f, os.path.join(tts_out, os.path.basename(f)))
vc = os.path.join(dest_dir, "voice_clone.mp3")
if os.path.exists(vc):
    shutil.copy2(vc, os.path.join(backend_dir, "voice_clone.mp3"))

# Refresh ngrok tunnel & relaunch
try:
    ngrok.kill()
except Exception:
    pass

token = _get_secret("NGROK_AUTH_TOKEN", "")
if not token:
    diag = _SECRET_DIAGNOSTICS.get("NGROK_AUTH_TOKEN", "")
    raise RuntimeError(f"NGROK_AUTH_TOKEN missing! ({diag}) __SECRETS_UI__.")
conf.get_default().auth_token = token
try:
    ngrok.set_auth_token(token)
except Exception as _ngrok_err:
    if "already set" not in str(_ngrok_err).lower():
        raise
tunnel = ngrok.connect(8000)
public_url = str(tunnel.public_url).rstrip("/")
os.environ["PUBLIC_BASE_URL"] = public_url

print("=" * 65)
print("♻️ VOCALYX HOT-RELOADED & LIVE (__PLATFORM_NAME__)!")
print(f"🌐 PUBLIC BASE URL: {public_url}")
print(f"📞 TWILIO WEBHOOK URL: {public_url}/api/twilio/voice")
print("=" * 65)

env_vars = dict(
    os.environ,
    PUBLIC_BASE_URL=public_url,
    PORT="8000",
    PYTHONHASHSEED="0",
    PYTHONPATH=f"{dest_dir}:{backend_dir}:{lux_dir}:{WORK_DIR}"
)

proc = subprocess.Popen(
    [sys.executable, "-u", "main.py"],
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1,
    cwd=dest_dir,
    env=env_vars
)
time.sleep(2)

try:
    for line in iter(proc.stdout.readline, ""):
        print(line, end="", flush=True)
except KeyboardInterrupt:
    print("Shutting down server...")
    proc.terminate()
    ngrok.kill()
''',
        cfg,
    )

    cells = [
        {"cell_type": "markdown", "metadata": {}, "source": to_lines(header_md)},
        {"cell_type": "markdown", "metadata": {}, "source": to_lines("## Step 1: Verify Dedicated GPU Accelerator")},
        {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": to_lines("# Check active GPU accelerator\n!nvidia-smi")},
        {"cell_type": "markdown", "metadata": {}, "source": to_lines("## Step 2: Install LuxTTS, F5-TTS & Vocalyx Dependencies\nClones LuxTTS and installs diffusion vocoders, F5-TTS, Edge-TTS, and FastAPI dependencies.")},
        {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": to_lines(step2_code)},
        {"cell_type": "markdown", "metadata": {}, "source": to_lines(_render("## Step 3: Sync Latest Code & Voice Assets from GitHub\nClones (or hard-pulls) the latest Vocalyx repository from GitHub directly into `__DEST_DIR__`__ZIP_FALLBACK_NOTE__.", cfg))},
        {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": to_lines(step3_code)},
        {"cell_type": "markdown", "metadata": {}, "source": to_lines("## Step 4: Load Ngrok Tunnel Token (All App API Keys Are Set in Frontend)")},
        {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": to_lines(step4_code)},
        {"cell_type": "markdown", "metadata": {}, "source": to_lines("## Step 5: Pre-Warm Cloned Voice on Dedicated GPU (F5-TTS / LuxTTS)\nLoads active TTS engine into GPU VRAM and synthesizes the zero-latency cloned voice telephony files (`prewarmed_greeting.wav`, `prewarmed_reprompt.wav`, `prewarmed_goodbye.wav`).")},
        {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": to_lines(step5_code)},
        {"cell_type": "markdown", "metadata": {}, "source": to_lines("## Step 6: Connect Ngrok & Launch Live Vocalyx Server\nStarts the public ngrok tunnel on port 8000 and launches the live FastAPI server with real-time logging.")},
        {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": to_lines(step6_code)},
        {"cell_type": "markdown", "metadata": {}, "source": to_lines("## Step 7: 5-Second Hot Reload & Restart (After `git push`)\nStop Step 6 (Interrupt) and run this cell whenever you push new backend commits to GitHub — pulls latest code and restarts the server without reinstalling dependencies.")},
        {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": to_lines(step7_code)},
    ]

    return {
        "cells": cells,
        "metadata": {
            "accelerator": "GPU",
            "colab": {"gpuType": "T4", "provenance": []},
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {
                "codemirror_mode": {"name": "ipython", "version": 3},
                "file_extension": ".py",
                "mimetype": "text/x-python",
                "name": "python",
                "nbconvert_exporter": "python",
                "pygments_lexer": "ipython3",
                "version": "3.10.12",
            },
        },
        "nbformat": 4,
        "nbformat_minor": 0,
    }


if __name__ == "__main__":
    targets = [
        ("colab", "vocalyx_colab.ipynb"),
        ("kaggle", "vocalyx_kaggle.ipynb"),
    ]
    for platform, out_path in targets:
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(build_notebook(platform), f, indent=1)
        print(f"Generated {out_path} ({platform})")

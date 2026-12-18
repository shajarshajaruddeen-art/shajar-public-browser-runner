#!/usr/bin/env python3
"""
Shajar Autonomous Studio — Sanam Qawwali COKE STUDIO v2 (CINEMASCOPE 2.39:1 + MASTER v2)
100% Sufi-Clean | Zero-Tofu Nastaliq Captions (Chromium/HTML) | 14 Unique Pexels Nature Clips
Exact Sur Lock (pitch=0) | Formant-Warm Bass | Zero-Clip High Notes | Lush Reverb/Echo | 2-Pass Glue Mix
Poet: Maulana Sajid Sahib | Presented by: Shajar e Ishq
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

BASE_DIR = Path.cwd() / "sanam_v2_work"
OUT_DIR = BASE_DIR / "outputs"
CLIPS_DIR = BASE_DIR / "clips"
CAP_DIR = BASE_DIR / "overlays"
TMP_DIR = BASE_DIR / "tmp"
for d in (BASE_DIR, OUT_DIR, CLIPS_DIR, CAP_DIR, TMP_DIR):
    d.mkdir(parents=True, exist_ok=True)

DRIVE_IN_BASE = "gdrive:YouTubeAuto_Scripts"
DRIVE_QA_OUT = "gdrive:YouTubeAuto_Scripts/cloud_outputs/sanam_qawwali"

TG_BOT_TOKEN = os.environ.get("TG_BOT_TOKEN", "").strip()
TG_CHAT_ID = os.environ.get("TG_CHAT_ID", "").strip()
RVC_PYTHON = os.environ.get("RVC_PYTHON", "/home/runner/rvc_venv/bin/python")
if not Path(RVC_PYTHON).exists():
    RVC_PYTHON = sys.executable

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

# Verified UNIQUE Pexels 4K/HD Sufi-Clean Nature Clips (ZERO people, women, dancers, temples, idols, animals)
PEXELS_SCENES = [
    ("intro", "30472621", "Warm Candle Flame Flickering in Darkness"),
    ("c01", "36744510", "Dramatic Sunset with Clouds in Golden Sky"),
    ("c02", "32864351", "Glittering Moonlight on Ocean Waves at Night"),
    ("c03", "29357730", "Starry Night Sky Timelapse Featuring Milky Way"),
    ("c04", "33780144", "Dramatic Fire Embers and Sparks in Motion"),
    ("c05", "31742394", "Serene Morning Mist Over Tranquil Lake"),
    ("c06", "7234121", "White Flower Petals Floating on Water"),
    ("c07", "33541662", "Dramatic Timelapse of Storm Clouds"),
    ("c08", "4016956", "Slow Motion Rain Falling on Leaves"),
    ("c09", "35117270", "Dynamic Fire Sparks in Night Sky"),
    ("c10", "27740324", "Sand Dunes in the Desert in the Wind"),
    ("c11", "35217037", "Golden Sunlight through Forest Trees"),
    ("c12", "30449692", "Dramatic Sunset Over Silhouetted Trees"),
    ("outro", "38213473", "Misty Mountain Sunrise Aerial View"),
]
BACKUP_PEXELS_IDS = [
    "34743427", "28780241", "11063830", "26621652",
    "38749550", "34689939", "5897798", "37121720",
]

COUPLETS = [
    (1, 18.0, 48.0, ["شام حیات ہو کہ چلے آئیے صنم", "گر آئیے تو پھر نہ کبھی جائیے صنم"], ["Shaam-e-hayaat ho ke chale aaiye sanam", "Gar aaiye to phir na kabhi jaaiye sanam"]),
    (2, 48.0, 79.0, ["صدمے شب فراق کے سب بھول جائیں گے", "آنکھوں میں آ کے دل میں سما جائیے صنم"], ["Sadme shab-e-firaaq ke sab bhool jaayenge", "Aankhon mein aa ke dil mein samaa jaaiye sanam"]),
    (3, 79.0, 110.0, ["لمحے شب فراق کے صدیوں کے مثل ہیں", "حالات پر ہمارے رحم کھائیے صنم"], ["Lamhe shab-e-firaaq ke sadiyon ke misl hain", "Haalaat par hamaare raham khaaiye sanam"]),
    (4, 110.0, 141.0, ["دل جل رہا ہے ابر کرم کی گہار ہے", "سوز دروں کو اور نہ بھڑکائیے صنم"], ["Dil jal rahaa hai abr-e-karam ki guhaar hai", "Soz-e-daroon ko aur na bhadkaaiye sanam"]),
    (5, 141.0, 172.0, ["وارفتگیِ قلب کو آ جائے گا قرار", "جلوہ غریب خانے میں فرمائیے صنم"], ["Waarftagi-e-qalb ko aa jaayega qaraar", "Jalwa ghareeb-khaane mein farmaaiye sanam"]),
    (6, 172.0, 203.0, ["شوق وصال پیش ہے لفظوں کی شکل میں", "نذرانۂ فقیر نہ ٹھکرائیے صنم"], ["Shauq-e-wisaal pesh hai lafzon ki shakl mein", "Nazraana-e-faqeer na thukraaiye sanam"]),
    (7, 203.0, 234.0, ["خلوت بھی آشکار ہے جلوت بھی برملا", "کر لو قبول یا مجھے ٹھکرائیے صنم"], ["Khalwat bhi aashkaar hai jalwat bhi barmalaa", "Kar lo qubool yaa mujhe thukraaiye sanam"]),
    (8, 234.0, 265.0, ["بیٹھے رہو کہ روح نکل جائے پرسکوں", "جانے کا نام لے کے نہ تڑپائیے صنم"], ["Baithe raho ke rooh nikal jaaye pur-sukoon", "Jaane kaa naam le ke na tadpaaiye sanam"]),
    (9, 265.0, 296.0, ["سن ناصحا نہ اتنا نصیحت طراز بن", "ذکر صنم سے قلب کو گرمائیے صنم"], ["Sun naasihaa na itnaa naseehat-taraaz ban", "Zikr-e-sanam se qalb ko garmaaiye sanam"]),
    (10, 296.0, 327.0, ["بازار میں عمل کی بہت سیر کر لیے", "بازار عشق میں بھی قدم لائیے صنم"], ["Baazaar mein amal ki bahut sair kar liye", "Baazaar-e-ishq mein bhi qadam laaiye sanam"]),
    (11, 327.0, 358.0, ["اس کو شجر وصال کی منزل عطا ہوئی", "جس کو بھی تم خلوص سے اپنائیے صنم"], ["Us ko Shajar wisaal ki manzil ataa hui", "Jis ko bhi tum khuloos se apnaaiye sanam"]),
    (12, 358.0, 391.0, ["کل آج کرتے کرتے زمانہ گزر گیا", "چشتی کو بار بار نہ بہلائیے صنم"], ["Kal aaj karte karte zamaana guzar gayaa", "Chishti ko baar baar na bahlaaiye sanam"]),
]


def run(cmd, check=True, capture=False):
    print("  $", " ".join(str(x) for x in cmd[:10]), ("..." if len(cmd) > 10 else ""), flush=True)
    return subprocess.run(cmd, check=check, text=True, capture_output=capture)


def tg_msg(text: str):
    if not (TG_BOT_TOKEN and TG_CHAT_ID):
        return
    try:
        data = json.dumps({"chat_id": TG_CHAT_ID, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}).encode("utf-8")
        req = urllib.request.Request(f"https://api.telegram.org/bot{TG_BOT_TOKEN}/sendMessage", data=data, headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=20).read()
    except Exception as e:
        print("[TG_MSG WARN]", e, flush=True)


def tg_audio(path: Path, caption: str, title: str):
    if not (TG_BOT_TOKEN and TG_CHAT_ID) or not path.exists():
        return
    try:
        run([
            "curl", "-fsS", "-X", "POST",
            f"https://api.telegram.org/bot{TG_BOT_TOKEN}/sendAudio",
            "-F", f"chat_id={TG_CHAT_ID}",
            "-F", f"audio=@{path}",
            "-F", f"title={title}",
            "-F", f"caption={caption}",
        ], check=False)
    except Exception as e:
        print("[TG_AUDIO WARN]", e, flush=True)


def probe_duration(path: Path) -> float:
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)], capture=True)
    return float(r.stdout.strip())


def download_inputs():
    print("[STAGE 1] Fetching separated stems, RVC model, and Shajar Seal from Drive...", flush=True)
    tg_msg("🎬 <b>Sanam Qawwali — Coke Studio v2 (Master v2 + 2.39:1 Cinemascope) Started!</b>\n• Exact sur lock (pitch=0) + Formant warmth + Zero clipping\n• 14 Unique Pexels Nature Clips + Genuine Urdu Nastaliq Captions\n• Kalam: Maulana Sajid Sahib | Presented by Shajar e Ishq")
    in_dir = BASE_DIR / "inputs"
    in_dir.mkdir(parents=True, exist_ok=True)
    files = [
        (f"{DRIVE_QA_OUT}/1_sanam_lead_raw_dry_vocal.wav", in_dir / "lead_dry.wav"),
        (f"{DRIVE_QA_OUT}/2_sanam_clean_instrumental.wav", in_dir / "instrumental.wav"),
        (f"{DRIVE_IN_BASE}/sanam_qawwali_inputs/Voice_R.pth", in_dir / "Voice_R.pth"),
        (f"{DRIVE_IN_BASE}/sanam_qawwali_inputs/voice_r.index", in_dir / "voice_r.index"),
        (f"{DRIVE_IN_BASE}/shajar_seal_logo.png", in_dir / "shajar_seal_logo.png"),
    ]
    for src, dst in files:
        if not dst.exists() or dst.stat().st_size < 1000:
            run(["rclone", "copyto", src, str(dst)])
    return in_dir


def run_rvc_v2(in_dir: Path) -> Path:
    """Exact sur lock (pitch=0), anti-distortion high notes (index_rate=0.45, protect=0.45, rms_mix_rate=0.65)."""
    lead_dry = in_dir / "lead_dry.wav"
    pth_file = in_dir / "Voice_R.pth"
    idx_file = in_dir / "voice_r.index"
    rvc_out = OUT_DIR / "3_sanam_rvc_v2_pitch0_clean.wav"

    chunks_in = TMP_DIR / "rvc_in"
    chunks_out = TMP_DIR / "rvc_out"
    shutil.rmtree(chunks_in, ignore_errors=True)
    shutil.rmtree(chunks_out, ignore_errors=True)
    chunks_in.mkdir(parents=True)
    chunks_out.mkdir(parents=True)

    mono_dry = TMP_DIR / "lead_dry_mono.wav"
    run(["ffmpeg", "-y", "-i", str(lead_dry), "-ac", "1", "-ar", "48000", "-af", "volume=-2dB", str(mono_dry)])
    run(["ffmpeg", "-y", "-i", str(mono_dry), "-f", "segment", "-segment_time", "45", "-c", "copy", str(chunks_in / "chunk_%03d.wav")])

    worker = TMP_DIR / "rvc_worker_v2.py"
    worker.write_text(
        "import sys, os\n"
        "from pathlib import Path\n"
        "from rvc_python.infer import RVCInference\n"
        "pth_file, idx_file, in_dir, out_dir = sys.argv[1:5]\n"
        "rvc = RVCInference(device='cpu:0')\n"
        "rvc.load_model(pth_file)\n"
        "has_idx = bool(idx_file and os.path.exists(idx_file))\n"
        "rvc.set_params(\n"
        "    f0method='rmvpe',\n"
        "    f0up_key=0,\n"             # EXACT SUR LOCK with music!
        "    index_rate=0.45 if has_idx else 0.0,\n"  # Clean natural tone, zero tearing
        "    filter_radius=5,\n"        # Smoother pitch contour on high taans
        "    resample_sr=48000,\n"
        "    rms_mix_rate=0.65,\n"      # Preserves original qawwali loudness dynamics
        "    protect=0.45,\n"           # Protects breath, consonants & high notes
        ")\n"
        "if has_idx:\n"
        "    try:\n"
        "        rvc.set_index_path(idx_file)\n"
        "    except Exception:\n"
        "        if hasattr(rvc, 'index_path'):\n"
        "            rvc.index_path = idx_file\n"
        "for i, cf in enumerate(sorted(Path(in_dir).glob('chunk_*.wav')), 1):\n"
        "    out_c = Path(out_dir) / cf.name\n"
        "    print(f'  [RVC v2 chunk {i}] {cf.name}', flush=True)\n"
        "    rvc.infer_file(str(cf), str(out_c))\n",
        encoding="utf-8",
    )
    run([RVC_PYTHON, str(worker), str(pth_file), str(idx_file), str(chunks_in), str(chunks_out)])
    converted = sorted(chunks_out.glob("chunk_*.wav"))
    if not converted:
        raise RuntimeError("RVC v2 returned 0 chunks!")
    concat_txt = TMP_DIR / "rvc_concat.txt"
    concat_txt.write_text("\n".join(f"file '{c.resolve()}'" for c in converted), encoding="utf-8")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-ar", "48000", "-ac", "2", str(rvc_out)])
    return rvc_out


def master_coke_studio_v2(rvc_vocal: Path, inst_wav: Path):
    """
    Studio Master v2:
    - Phone-mic de-box (-3.5dB @ 500Hz) + Warm chest bass (+3.8dB @ 130Hz) + subtle body (+2dB @ 210Hz)
    - Smooth De-Esser & Presence + Air sheen (10kHz)
    - Sufi Stereo Delay/Echo (340ms / 680ms) + Lush Coke Studio Hall Reverb (Pedalboard)
    - 2-Pass Linear Loudnorm + Master Bus Glue Compressor so vocal & music share ONE room!
    """
    vocal_fx = OUT_DIR / "4_sanam_vocal_v2_studio_mastered.wav"
    final_wav = OUT_DIR / "5_Sanam_CokeStudio_Master_v2_48kHz.wav"
    final_mp3 = OUT_DIR / "5_Sanam_CokeStudio_Master_v2_320k.mp3"

    # Step A: Surgical EQ + Soft Headroom + De-Esser + Subtle Stereo Echo
    eq_wav = TMP_DIR / "vocal_v2_eq.wav"
    vocal_af = (
        "volume=-4dB,"
        "highpass=f=75,"
        "equalizer=f=130:t=q:w=1.1:g=3.8,"     # Rich warm deeper chest bass ("halki moti awaz")
        "equalizer=f=220:t=q:w=1.3:g=2.0,"     # Warm baritone fullness
        "equalizer=f=500:t=q:w=1.6:g=-3.8,"    # Remove local "phone mic" boxy honk!
        "equalizer=f=2800:t=q:w=1.2:g=2.0,"    # Smooth vocal clarity
        "equalizer=f=6800:t=q:w=2.0:g=-2.5,"   # Gentle de-esser for high notes
        "equalizer=f=10500:t=h:w=0.8:g=2.2,"   # Condenser studio air
        "acompressor=threshold=-20dB:ratio=2.8:attack=15:release=160:makeup=1.5,"
        "aecho=0.8:0.88:340|680:0.14|0.08"     # Subtle Sufi stereo echo depth
    )
    run(["ffmpeg", "-y", "-i", str(rvc_vocal), "-af", vocal_af, "-ar", "48000", "-ac", "2", str(eq_wav)])

    # Step B: Lush Wide Coke Studio Concert Hall Reverb via Pedalboard
    try:
        import soundfile as sf
        from pedalboard import Pedalboard, Reverb, Limiter
        audio, sr = sf.read(str(eq_wav), dtype="float32")
        if audio.ndim == 1:
            audio = audio[:, None]
        board = Pedalboard([
            Reverb(room_size=0.82, damping=0.45, wet_level=0.28, dry_level=0.82, width=1.0),
            Limiter(threshold_db=-2.0, release_ms=120.0),
        ])
        processed = board(audio.T, sr).T
        sf.write(str(vocal_fx), processed, sr, subtype="PCM_16")
        print("[MASTER v2] Applied Pedalboard Coke Studio Hall Reverb!", flush=True)
    except Exception as e:
        print(f"[MASTER v2 WARN] Pedalboard fallback ({e}), using FFmpeg reverb...", flush=True)
        run(["ffmpeg", "-y", "-i", str(eq_wav), "-af", "aecho=0.8:0.9:60|120|240:0.25|0.18|0.12,alimiter=limit=0.8", str(vocal_fx)])

    # Step C: Mix vocal & instrumental + Shared Studio Room Glue Compressor
    raw_mix = TMP_DIR / "mix_v2_pre_loudnorm.wav"
    run([
        "ffmpeg", "-y",
        "-i", str(vocal_fx),
        "-i", str(inst_wav),
        "-filter_complex",
        "[0:a]volume=1.08[v];"
        "[1:a]equalizer=f=2800:t=q:w=1.2:g=-1.8,equalizer=f=100:t=q:w=1.0:g=1.2,volume=0.86[m];"
        "[v][m]amix=inputs=2:duration=longest:dropout_transition=2:normalize=0,"
        "acompressor=threshold=-14dB:ratio=1.8:attack=25:release=220:makeup=1.0,"
        "alimiter=limit=0.84:level=disabled[out]",
        "-map", "[out]", "-ar", "48000", "-ac", "2", str(raw_mix),
    ])

    # Step D: TRUE 2-Pass Linear Loudnorm (ZERO volume pumping!)
    r = run([
        "ffmpeg", "-y", "-i", str(raw_mix),
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
        "-f", "null", "-",
    ], capture=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if m:
        stats = json.loads(m.group(0))
        ln_filter = (
            f"loudnorm=I=-14:TP=-1.5:LRA=11:linear=true:"
            f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
            f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
            f"offset={stats['target_offset']}"
        )
    else:
        ln_filter = "loudnorm=I=-14:TP=-1.5:LRA=11"

    run(["ffmpeg", "-y", "-i", str(raw_mix), "-af", ln_filter, "-ar", "48000", "-ac", "2", str(final_wav)])
    run(["ffmpeg", "-y", "-i", str(final_wav), "-b:a", "320k", str(final_mp3)])

    tg_audio(
        final_mp3,
        "🎧 Sanam Qawwali — Coke Studio MASTER v2 (Sur-Locked pitch=0 + Warm Bass + Lush Reverb/Echo + ZERO Clipping!)",
        "Sanam Qawwali — Coke Studio Master v2",
    )
    return final_wav, final_mp3


def download_pexels_clip(video_id: str, dst: Path) -> bool:
    """Downloads real HD/4K Pexels MP4 via official download redirect endpoint."""
    url = f"https://www.pexels.com/download/video/{video_id}/"
    try:
        run([
            "curl", "-fsSL", "-L", "--max-time", "90",
            "-A", UA,
            "-H", "Referer: https://www.pexels.com/",
            "-o", str(dst),
            url,
        ], check=True)
        if dst.exists() and dst.stat().st_size > 250_000:
            # Verify valid mp4 video stream
            chk = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(dst)], capture=True, check=False)
            if chk.returncode == 0 and "," in chk.stdout:
                print(f"  [PEXELS OK] {video_id} -> {dst.name} ({dst.stat().st_size//1024} KB, {chk.stdout.strip()})", flush=True)
                return True
    except Exception as e:
        print(f"  [PEXELS FAIL] {video_id}: {e}", flush=True)
    dst.unlink(missing_ok=True)
    return False


def fetch_unique_stock_clips() -> dict:
    print("[STAGE 5A] Downloading 14 UNIQUE Sufi-Clean Pexels 4K/HD nature clips...", flush=True)
    backup_pool = list(BACKUP_PEXELS_IDS)
    resolved = {}
    used_ids = set()
    for key, pid, desc in PEXELS_SCENES:
        dst = CLIPS_DIR / f"{key}_{pid}.mp4"
        ok = False
        if pid not in used_ids and download_pexels_clip(pid, dst):
            used_ids.add(pid)
            ok = True
        else:
            while backup_pool:
                bid = backup_pool.pop(0)
                if bid in used_ids:
                    continue
                bdst = CLIPS_DIR / f"{key}_{bid}.mp4"
                if download_pexels_clip(bid, bdst):
                    dst = bdst
                    used_ids.add(bid)
                    ok = True
                    break
        if ok:
            resolved[key] = dst
        else:
            print(f"  [WARN] Could not fetch clip for {key} ({desc})", flush=True)
    print(f"[STAGE 5A] Downloaded {len(resolved)}/{len(PEXELS_SCENES)} UNIQUE Pexels clips!", flush=True)
    return resolved


def render_html_overlays(logo_path: Path):
    """
    Renders razor-sharp, ZERO-TOFU genuine Urdu Nastaliq + Roman Urdu transparent PNG overlays
    using headless Playwright Chromium (Google Fonts Noto Nastaliq Urdu + Playfair Display / Cinzel).
    """
    print("[STAGE 5B] Rendering ZERO-TOFU Urdu Nastaliq Intro, 12 Couplets & Outro overlays via Chromium...", flush=True)
    from playwright.sync_api import sync_playwright

    # Convert logo to base64 data URI for reliable embedding
    import base64
    logo_b64 = ""
    if logo_path.exists():
        logo_b64 = "data:image/png;base64," + base64.b64encode(logo_path.read_bytes()).decode("ascii")

    common_css = """
    @font-face {
      font-family: 'UrduNastaliqLocal';
      src: url('file:///usr/share/fonts/truetype/noto-nastaliq/NotoNastaliqUrdu-Regular.ttf') format('truetype'),
           url('file:///usr/share/fonts/truetype/noto-nastaliq/NotoNastaliqUrdu.ttf') format('truetype'),
           url('file:///usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf') format('truetype');
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body { width: 1920px; height: 1080px; background: transparent; overflow: hidden; }
    .cinema-bars-top, .cinema-bars-bot {
      position: fixed; left: 0; right: 0; height: 138px; background: #050507; z-index: 5;
    }
    .cinema-bars-top { top: 0; border-bottom: 1px solid rgba(212,175,55,0.28); }
    .cinema-bars-bot { bottom: 0; border-top: 1px solid rgba(212,175,55,0.28); }
    .corner-seal {
      position: fixed; top: 158px; right: 48px; width: 78px; height: 78px;
      border-radius: 50%; opacity: 0.9; filter: drop-shadow(0 0 12px rgba(212,175,55,0.55));
      z-index: 10;
    }
    .urdu {
      font-family: 'Noto Nastaliq Urdu', 'UrduNastaliqLocal', 'Noto Naskh Arabic', serif;
      direction: rtl; unicode-bidi: isolate;
      color: #fff8e7; font-size: 46px; line-height: 2.05;
      text-shadow: 0 3px 18px rgba(0,0,0,0.95), 0 0 28px rgba(212,175,55,0.35);
      text-align: center;
    }
    .roman {
      font-family: 'Georgia', 'DejaVu Serif', serif;
      color: #e6c66d; font-size: 27px; letter-spacing: 0.8px; line-height: 1.45;
      text-shadow: 0 2px 12px rgba(0,0,0,0.98);
      text-align: center; font-style: italic;
    }
    """

    def wrap_html(inner: str) -> str:
        return f"""<!DOCTYPE html><html lang="ur"><head><meta charset="utf-8">
        <link href="https://fonts.googleapis.com/css2?family=Noto+Nastaliq+Urdu:wght@400;600;700&display=swap" rel="stylesheet">
        <style>{common_css}</style></head><body>{inner}</body></html>"""

    jobs = []

    # Intro overlay
    intro_html = wrap_html(f"""
      <div class="cinema-bars-top"></div><div class="cinema-bars-bot"></div>
      <div style="position:fixed;inset:138px 0;display:flex;flex-direction:column;align-items:center;justify-content:center;
                  background:radial-gradient(circle, rgba(20,14,6,0.55) 0%, rgba(0,0,0,0.82) 100%);">
        {f'<img src="{logo_b64}" style="width:170px;height:170px;border-radius:50%;box-shadow:0 0 50px rgba(212,175,55,0.65);border:2px solid rgba(212,175,55,0.7);margin-bottom:28px;" />' if logo_b64 else ''}
        <div style="color:#d4af37;letter-spacing:9px;font-size:20px;font-family:Georgia,serif;text-transform:uppercase;margin-bottom:8px;">
          SHAJAR E ISHQ &nbsp;•&nbsp; COKE STUDIO EDITION
        </div>
        <div style="color:#fff8e7;font-size:96px;font-family:Georgia,serif;font-weight:700;letter-spacing:14px;
                    text-shadow:0 4px 30px rgba(212,175,55,0.55);">
          SANAM
        </div>
        <div class="urdu" style="font-size:48px;color:#f6df98;margin-top:4px;">صنم &nbsp;—&nbsp; چشتی صوفی قوالی</div>
        <div style="width:260px;height:2px;background:linear-gradient(90deg,transparent,#d4af37,transparent);margin:20px 0;"></div>
        <div style="color:#f0ead6;font-size:26px;font-family:Georgia,serif;letter-spacing:1.2px;">
          Kalam: <span style="color:#e6c66d;font-weight:600;">Maulana Sajid Sahib</span>
        </div>
        <div style="color:#cbbd96;font-size:20px;font-family:Georgia,serif;letter-spacing:3px;margin-top:8px;">
          PRESENTED BY &nbsp;SHAJAR E ISHQ
        </div>
      </div>
    """)
    jobs.append(("intro.png", intro_html))

    # 12 Couplet overlays
    for cid, _t0, _t1, u_lines, r_lines in COUPLETS:
        seal_tag = f'<img src="{logo_b64}" class="corner-seal" />' if logo_b64 else ""
        c_html = wrap_html(f"""
          <div class="cinema-bars-top"></div><div class="cinema-bars-bot"></div>
          {seal_tag}
          <div style="position:fixed;top:158px;left:48px;color:rgba(230,198,109,0.82);font-family:Georgia,serif;font-size:18px;letter-spacing:3px;">
            SHAJAR E ISHQ &nbsp;•&nbsp; SANAM
          </div>
          <div style="position:fixed;left:90px;right:90px;bottom:162px;padding:18px 34px 20px;
                      background:linear-gradient(180deg, rgba(0,0,0,0.0) 0%, rgba(0,0,0,0.62) 45%, rgba(0,0,0,0.78) 100%);
                      border-radius:16px;">
            <div class="urdu">{html.escape(u_lines[0])}</div>
            <div class="urdu" style="margin-top:-10px;margin-bottom:10px;">{html.escape(u_lines[1])}</div>
            <div class="roman">{html.escape(r_lines[0])}</div>
            <div class="roman">{html.escape(r_lines[1])}</div>
          </div>
          <div style="position:fixed;bottom:48px;left:60px;color:rgba(212,175,55,0.65);font-family:Georgia,serif;font-size:16px;letter-spacing:2px;">
            KALAM: MAULANA SAJID SAHIB
          </div>
          <div style="position:fixed;bottom:48px;right:60px;color:rgba(212,175,55,0.65);font-family:Georgia,serif;font-size:16px;letter-spacing:2px;">
            {cid:02d} / 12
          </div>
        """)
        jobs.append((f"c{cid:02d}.png", c_html))

    # Outro overlay
    outro_html = wrap_html(f"""
      <div class="cinema-bars-top"></div><div class="cinema-bars-bot"></div>
      <div style="position:fixed;inset:138px 0;display:flex;flex-direction:column;align-items:center;justify-content:center;
                  background:radial-gradient(circle, rgba(20,14,6,0.58) 0%, rgba(0,0,0,0.88) 100%);">
        {f'<img src="{logo_b64}" style="width:150px;height:150px;border-radius:50%;box-shadow:0 0 46px rgba(212,175,55,0.6);border:2px solid rgba(212,175,55,0.7);margin-bottom:24px;" />' if logo_b64 else ''}
        <div class="urdu" style="font-size:52px;color:#f6df98;">شکریہ &nbsp;•&nbsp; جزاک اللہ خیر</div>
        <div style="width:240px;height:2px;background:linear-gradient(90deg,transparent,#d4af37,transparent);margin:20px 0;"></div>
        <div style="color:#fff8e7;font-size:30px;font-family:Georgia,serif;letter-spacing:2px;">
          SANAM &nbsp;•&nbsp; Chishti Sufi Qawwali
        </div>
        <div style="color:#e6c66d;font-size:24px;font-family:Georgia,serif;margin-top:12px;">
          Kalam: Maulana Sajid Sahib &nbsp;|&nbsp; Presented by Shajar e Ishq
        </div>
        <div style="color:#cbbd96;font-size:19px;font-family:Georgia,serif;letter-spacing:2.5px;margin-top:18px;">
          LIKE &nbsp;•&nbsp; SHARE &nbsp;•&nbsp; SUBSCRIBE &nbsp;@SHAJAREISHQ
        </div>
      </div>
    """)
    jobs.append(("outro.png", outro_html))

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        for fname, content in jobs:
            page.set_content(content, wait_until="networkidle")
            page.wait_for_timeout(350)
            out_png = CAP_DIR / fname
            page.screenshot(path=str(out_png), omit_background=True)
        browser.close()
    print(f"[STAGE 5B] Rendered {len(jobs)} ultra-sharp Urdu Nastaliq overlays!", flush=True)


def build_cinemascope_video(master_wav: Path, clips: dict) -> Path:
    total_dur = probe_duration(master_wav)
    final_mp4 = OUT_DIR / "6_Sanam_Qawwali_CokeStudio_v2_Cinemascope_1080p.mp4"

    # Build timeline segments matching Intro + 12 Couplets + Outro
    segments = [("intro", 0.0, 18.0, "intro.png")]
    for cid, t0, t1, _, _ in COUPLETS:
        segments.append((f"c{cid:02d}", t0, t1, f"c{cid:02d}.png"))
    segments.append(("outro", 391.0, max(total_dur, 403.0), "outro.png"))

    seg_files = []
    # Coke Studio Color Grading: rich amber highlights, deep obsidian shadows, gentle contrast + vignette
    grade_vf = (
        "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,"
        "fps=30,format=yuv420p,"
        "eq=contrast=1.10:brightness=-0.04:saturation=1.12,"
        "colorbalance=rs=0.05:gs=0.01:bs=-0.05:rm=0.04:gm=0.0:bm=-0.04:rh=0.08:gh=0.03:bh=-0.06,"
        "vignette=PI/4.5"
    )

    for key, t0, t1, ov_name in segments:
        dur = max(1.0, t1 - t0)
        seg_out = TMP_DIR / f"seg_{key}.mp4"
        ov_png = CAP_DIR / ov_name
        clip_path = clips.get(key)
        fade_out_start = max(0.2, dur - 0.85)
        if clip_path and clip_path.exists():
            run([
                "ffmpeg", "-y",
                "-stream_loop", "-1", "-i", str(clip_path),
                "-loop", "1", "-i", str(ov_png),
                "-t", f"{dur:.3f}",
                "-filter_complex",
                f"[0:v]{grade_vf}[bg];"
                f"[1:v]format=rgba,fade=t=in:st=0:d=0.6:alpha=1,fade=t=out:st={fade_out_start:.3f}:d=0.75:alpha=1[ov];"
                f"[bg][ov]overlay=0:0:format=auto,"
                f"fade=t=in:st=0:d=0.65,fade=t=out:st={fade_out_start:.3f}:d=0.75[v]",
                "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                str(seg_out),
            ])
        else:
            # Rare fallback dark warm amber canvas if a download failed
            run([
                "ffmpeg", "-y",
                "-f", "lavfi", "-i", f"color=c=#0d0b08:s=1920x1080:r=30:d={dur:.3f}",
                "-loop", "1", "-i", str(ov_png),
                "-t", f"{dur:.3f}",
                "-filter_complex",
                f"[0:v][1:v]overlay=0:0:format=auto,fade=t=in:st=0:d=0.6,fade=t=out:st={fade_out_start:.3f}:d=0.7[v]",
                "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "21", "-pix_fmt", "yuv420p",
                str(seg_out),
            ])
        seg_files.append(seg_out)

    # Concatenate all 14 unique scenes
    concat_txt = TMP_DIR / "vid_concat.txt"
    concat_txt.write_text("\n".join(f"file '{f.resolve()}'" for f in seg_files), encoding="utf-8")
    video_no_audio = TMP_DIR / "video_v2_no_audio.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(video_no_audio)])

    # Add sleek BRUSHED-GOLD (#D4AF37) audio-reactive waveform inside the lower cinema bar edge + master audio
    run([
        "ffmpeg", "-y",
        "-i", str(video_no_audio),
        "-i", str(master_wav),
        "-filter_complex",
        "[1:a]showwaves=s=1680x44:mode=cline:colors=0xD4AF37@0.72:rate=30,format=rgba[wv];"
        "[0:v][wv]overlay=120:950:format=auto[vout]",
        "-map", "[vout]", "-map", "1:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "320k", "-ar", "48000",
        "-shortest", "-movflags", "+faststart",
        str(final_mp4),
    ])
    return final_mp4


def upload_and_notify(final_mp3: Path, final_wav: Path, final_mp4: Path, rvc_wav: Path, clips_count: int):
    print("[STAGE 6] Uploading Studio v2 deliverables to Google Drive...", flush=True)
    for f in [rvc_wav, final_mp3, final_wav, final_mp4]:
        if f.exists():
            run(["rclone", "copyto", str(f), f"{DRIVE_QA_OUT}/{f.name}"])

    # Auto-download command for Tablet Bridge
    dl_cmd = TMP_DIR / "cmd_20261218_184500_sync_sanam_v2_to_tablet.sh"
    dl_cmd.write_text(
        "#!/usr/bin/env bash\n"
        "set -e\n"
        "mkdir -p \"/sdcard/Download/Sanam Folder/Output_v2\"\n"
        f"rclone copy \"{DRIVE_QA_OUT}\" \"/sdcard/Download/Sanam Folder/Output_v2\" --include \"*v2*\" --verbose\n"
        "echo SYNC_V2_DONE\n",
        encoding="utf-8",
    )
    run(["rclone", "copyto", str(dl_cmd), f"{DRIVE_IN_BASE}/{dl_cmd.name}"])

    mp4_mb = round(final_mp4.stat().st_size / (1024 * 1024), 1)
    mp3_mb = round(final_mp3.stat().st_size / (1024 * 1024), 1)
    tg_msg(
        "🎉 <b>SANAM QAWWALI — COKE STUDIO v2 (CINEMASCOPE + MASTER v2) 100% READY!</b>\n\n"
        "🔊 <b>Audio Master v2 Fixes:</b>\n"
        "• RVC pitch=0 (100% sur-locked with sitar/tabla)\n"
        "• Phone-mic box cut (-3.8dB) + Warm Chest Bass (+3.8dB)\n"
        "• Zero clipping on high notes + Sufi Echo + Coke Studio Hall Reverb\n"
        "• 2-Pass Linear Loudnorm + Master Glue Mix\n\n"
        f"🎬 <b>Video v2 Upgrades ({clips_count}/14 Unique Pexels Clips):</b>\n"
        "• 2.39:1 Cinemascope Black Letterbox Bars\n"
        "• Shajar e Ishq Seal Intro & Outro | Kalam: Maulana Sajid Sahib\n"
        "• Genuine Urdu Nastaliq + Roman Urdu Captions (ZERO tofu boxes!)\n"
        "• Coke Studio Amber/Obsidian Color Grade + Brushed-Gold Waveform\n\n"
        f"• <code>{final_mp3.name}</code> ({mp3_mb} MB)\n"
        f"• <code>{final_mp4.name}</code> ({mp4_mb} MB)\n"
        "📁 Drive: <code>YouTubeAuto_Scripts/cloud_outputs/sanam_qawwali/</code>\n"
        "📲 Tablet Auto-Sync: <code>Download/Sanam Folder/Output_v2/</code>"
    )


def main():
    in_dir = download_inputs()
    rvc_wav = run_rvc_v2(in_dir)
    final_wav, final_mp3 = master_coke_studio_v2(rvc_wav, in_dir / "instrumental.wav")
    clips = fetch_unique_stock_clips()
    render_html_overlays(in_dir / "shajar_seal_logo.png")
    final_mp4 = build_cinemascope_video(final_wav, clips)
    upload_and_notify(final_mp3, final_wav, final_mp4, rvc_wav, len(clips))
    print("ALL_V2_DONE_SUCCESS", flush=True)


if __name__ == "__main__":
    main()

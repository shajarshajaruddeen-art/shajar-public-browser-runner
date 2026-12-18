#!/usr/bin/env python3
"""
Shajar Autonomous Studio — Sanam Qawwali v3 (THEATRICAL CLEAN 2.39:1 EDITION)
Reuses finalized Master v2 audio from Drive (ZERO 20-min RVC re-run — finishes in ~6-8 min!)
Fixes:
- ZERO yellow circle/border/halo around Shajar Seal logo (pure floating calligraphy)
- ZERO dancing waveform bar (true theatrical film look)
- ZERO thin white/gold border lines on letterbox bars (pure matte #000000 Cinemascope)
- ZERO "Coke Studio" or "Sawad-e-Azam" text anywhere on screen
- Soft feathered dark gradient behind Intro text for crisp readability over candle flame
- Improved Urdu Nastaliq vertical spacing so dots/nuqtay never crowd
- 14 UNIQUE Pexels 4K/HD Sufi-Clean nature clips (ZERO repeats)
"""
import base64
import html
import json
import os
import subprocess
import urllib.request
from pathlib import Path

BASE_DIR = Path.cwd() / "sanam_v3_work"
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
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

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
        print("[TG WARN]", e, flush=True)


def probe_duration(path: Path) -> float:
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)], capture=True)
    return float(r.stdout.strip())


def download_assets():
    print("[v3] Fetching finalized Master v2 audio + Shajar Seal from Drive...", flush=True)
    tg_msg(
        "🎬 <b>Sanam Qawwali v3 (THEATRICAL CLEAN 2.39:1) Render Started!</b>\n"
        "• Zero yellow seal ring/glow | Zero waveform line | Zero bar borders\n"
        "• Pure matte black Cinemascope + Clean Intro/Outro gradient\n"
        "• Shajar e Ishq | Kalam: Maulana Sajid Sahib (FAST ~6-8 min build!)"
    )
    in_dir = BASE_DIR / "inputs"
    in_dir.mkdir(parents=True, exist_ok=True)
    master_wav = in_dir / "master_v2.wav"
    logo_path = in_dir / "shajar_seal_logo.png"
    run(["rclone", "copyto", f"{DRIVE_QA_OUT}/5_Sanam_CokeStudio_Master_v2_48kHz.wav", str(master_wav)])
    run(["rclone", "copyto", f"{DRIVE_IN_BASE}/shajar_seal_logo.png", str(logo_path)])
    return master_wav, logo_path


def download_pexels_clip(video_id: str, dst: Path) -> bool:
    url = f"https://www.pexels.com/download/video/{video_id}/"
    try:
        run(["curl", "-fsSL", "-L", "--max-time", "90", "-A", UA, "-H", "Referer: https://www.pexels.com/", "-o", str(dst), url], check=True)
        if dst.exists() and dst.stat().st_size > 250_000:
            chk = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(dst)], capture=True, check=False)
            if chk.returncode == 0 and "," in chk.stdout:
                print(f"  [PEXELS OK] {video_id} ({dst.stat().st_size//1024} KB)", flush=True)
                return True
    except Exception as e:
        print(f"  [PEXELS FAIL] {video_id}: {e}", flush=True)
    dst.unlink(missing_ok=True)
    return False


def fetch_clips():
    backup_pool = list(BACKUP_PEXELS_IDS)
    resolved = {}
    used = set()
    for key, pid, _desc in PEXELS_SCENES:
        dst = CLIPS_DIR / f"{key}_{pid}.mp4"
        if pid not in used and download_pexels_clip(pid, dst):
            used.add(pid)
            resolved[key] = dst
            continue
        while backup_pool:
            bid = backup_pool.pop(0)
            if bid in used:
                continue
            bdst = CLIPS_DIR / f"{key}_{bid}.mp4"
            if download_pexels_clip(bid, bdst):
                used.add(bid)
                resolved[key] = bdst
                break
    return resolved


def render_clean_theatrical_overlays(logo_path: Path):
    """Pure theatrical 2.39:1 matte black bars, zero borders, zero yellow halo, zero forbidden brand text."""
    from playwright.sync_api import sync_playwright
    logo_b64 = ""
    if logo_path.exists():
        logo_b64 = "data:image/png;base64," + base64.b64encode(logo_path.read_bytes()).decode("ascii")

    common_css = """
    @font-face {
      font-family: 'UrduNastaliqLocal';
      src: url('file:///usr/share/fonts/truetype/noto-nastaliq/NotoNastaliqUrdu-Regular.ttf') format('truetype'),
           url('file:///usr/share/fonts/truetype/noto-nastaliq/NotoNastaliqUrdu.ttf') format('truetype');
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body { width: 1920px; height: 1080px; background: transparent; overflow: hidden; }
    .cinema-bars-top, .cinema-bars-bot {
      position: fixed; left: 0; right: 0; height: 138px; background: #000000; z-index: 5;
      border: none;
    }
    .cinema-bars-top { top: 0; }
    .cinema-bars-bot { bottom: 0; }
    .corner-seal {
      position: fixed; top: 162px; right: 54px; width: 72px; height: 72px;
      opacity: 0.85; border: none; border-radius: 0; box-shadow: none;
      filter: drop-shadow(0 2px 10px rgba(0,0,0,0.85));
      z-index: 10;
    }
    .urdu {
      font-family: 'Noto Nastaliq Urdu', 'UrduNastaliqLocal', 'Noto Naskh Arabic', serif;
      direction: rtl; unicode-bidi: isolate;
      color: #fffbf2; font-size: 46px; line-height: 2.15;
      text-shadow: 0 3px 16px rgba(0,0,0,0.95), 0 1px 4px rgba(0,0,0,0.95);
      text-align: center;
    }
    .roman {
      font-family: 'Georgia', 'DejaVu Serif', serif;
      color: #e2c574; font-size: 26px; letter-spacing: 0.9px; line-height: 1.48;
      text-shadow: 0 2px 12px rgba(0,0,0,0.98);
      text-align: center; font-style: italic;
    }
    """

    def wrap_html(inner: str) -> str:
        return f"""<!DOCTYPE html><html lang="ur"><head><meta charset="utf-8">
        <link href="https://fonts.googleapis.com/css2?family=Noto+Nastaliq+Urdu:wght@400;600;700&display=swap" rel="stylesheet">
        <style>{common_css}</style></head><body>{inner}</body></html>"""

    jobs = []

    # Intro — pure floating seal, ZERO yellow border/ring/halo, soft dark scrim for crisp readability
    intro_html = wrap_html(f"""
      <div class="cinema-bars-top"></div><div class="cinema-bars-bot"></div>
      <div style="position:fixed;inset:138px 0;display:flex;flex-direction:column;align-items:center;justify-content:center;
                  background:radial-gradient(circle, rgba(0,0,0,0.72) 0%, rgba(0,0,0,0.48) 52%, rgba(0,0,0,0.78) 100%);">
        {f'<img src="{logo_b64}" style="width:162px;height:162px;border:none;box-shadow:none;filter:drop-shadow(0 4px 18px rgba(0,0,0,0.95));margin-bottom:26px;" />' if logo_b64 else ''}
        <div style="color:#d4b76a;letter-spacing:9px;font-size:19px;font-family:Georgia,serif;text-transform:uppercase;margin-bottom:10px;text-shadow:0 2px 12px rgba(0,0,0,0.95);">
          SHAJAR E ISHQ &nbsp;•&nbsp; SUFI QAWWALI PRESENTATION
        </div>
        <div style="color:#fffbf2;font-size:98px;font-family:Georgia,serif;font-weight:700;letter-spacing:16px;
                    text-shadow:0 4px 26px rgba(0,0,0,0.95);">
          SANAM
        </div>
        <div class="urdu" style="font-size:48px;color:#f5e1a4;margin-top:4px;">صنم &nbsp;—&nbsp; چشتی صوفی قوالی</div>
        <div style="width:210px;height:1px;background:linear-gradient(90deg,transparent,rgba(212,183,106,0.75),transparent);margin:22px 0;"></div>
        <div style="color:#f4efe2;font-size:26px;font-family:Georgia,serif;letter-spacing:1.2px;text-shadow:0 2px 12px rgba(0,0,0,0.98);">
          Kalam: <span style="color:#e2c574;font-weight:600;">Maulana Sajid Sahib</span>
        </div>
        <div style="color:#cfc5ab;font-size:19px;font-family:Georgia,serif;letter-spacing:3.2px;margin-top:8px;text-shadow:0 2px 10px rgba(0,0,0,0.98);">
          PRESENTED BY &nbsp;SHAJAR E ISHQ
        </div>
      </div>
    """)
    jobs.append(("intro.png", intro_html))

    # 12 Couplets — ultra-clean cinema typography, zero borders, zero waveform
    for cid, _t0, _t1, u_lines, r_lines in COUPLETS:
        seal_tag = f'<img src="{logo_b64}" class="corner-seal" />' if logo_b64 else ""
        c_html = wrap_html(f"""
          <div class="cinema-bars-top"></div><div class="cinema-bars-bot"></div>
          {seal_tag}
          <div style="position:fixed;top:164px;left:54px;color:rgba(240,226,184,0.68);font-family:Georgia,serif;font-size:17px;letter-spacing:3px;text-shadow:0 2px 8px rgba(0,0,0,0.9);">
            SHAJAR E ISHQ &nbsp;•&nbsp; SANAM
          </div>
          <div style="position:fixed;left:90px;right:90px;bottom:164px;padding:18px 36px 22px;
                      background:linear-gradient(180deg, rgba(0,0,0,0.0) 0%, rgba(0,0,0,0.52) 45%, rgba(0,0,0,0.72) 100%);
                      border-radius:14px;">
            <div class="urdu">{html.escape(u_lines[0])}</div>
            <div class="urdu" style="margin-top:2px;margin-bottom:12px;">{html.escape(u_lines[1])}</div>
            <div class="roman">{html.escape(r_lines[0])}</div>
            <div class="roman">{html.escape(r_lines[1])}</div>
          </div>
          <div style="position:fixed;bottom:56px;left:60px;color:rgba(220,202,152,0.55);font-family:Georgia,serif;font-size:15px;letter-spacing:2.4px;">
            KALAM: MAULANA SAJID SAHIB
          </div>
          <div style="position:fixed;bottom:56px;right:60px;color:rgba(220,202,152,0.55);font-family:Georgia,serif;font-size:15px;letter-spacing:2.4px;">
            {cid:02d} / 12
          </div>
        """)
        jobs.append((f"c{cid:02d}.png", c_html))

    # Outro — pure floating seal, ZERO yellow border/halo
    outro_html = wrap_html(f"""
      <div class="cinema-bars-top"></div><div class="cinema-bars-bot"></div>
      <div style="position:fixed;inset:138px 0;display:flex;flex-direction:column;align-items:center;justify-content:center;
                  background:radial-gradient(circle, rgba(0,0,0,0.68) 0%, rgba(0,0,0,0.84) 100%);">
        {f'<img src="{logo_b64}" style="width:146px;height:146px;border:none;box-shadow:none;filter:drop-shadow(0 4px 16px rgba(0,0,0,0.95));margin-bottom:24px;" />' if logo_b64 else ''}
        <div class="urdu" style="font-size:52px;color:#f5e1a4;">شکریہ &nbsp;•&nbsp; جزاک اللہ خیر</div>
        <div style="width:200px;height:1px;background:linear-gradient(90deg,transparent,rgba(212,183,106,0.72),transparent);margin:20px 0;"></div>
        <div style="color:#fffbf2;font-size:30px;font-family:Georgia,serif;letter-spacing:2.4px;">
          SANAM &nbsp;•&nbsp; Chishti Sufi Qawwali
        </div>
        <div style="color:#e2c574;font-size:23px;font-family:Georgia,serif;margin-top:12px;">
          Kalam: Maulana Sajid Sahib &nbsp;|&nbsp; Presented by Shajar e Ishq
        </div>
        <div style="color:#cfc5ab;font-size:18px;font-family:Georgia,serif;letter-spacing:2.8px;margin-top:18px;">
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
            page.wait_for_timeout(300)
            page.screenshot(path=str(CAP_DIR / fname), omit_background=True)
        browser.close()
    print(f"[v3] Rendered {len(jobs)} spotless theatrical overlays!", flush=True)


def build_final_theatrical_video(master_wav: Path, clips: dict) -> Path:
    total_dur = probe_duration(master_wav)
    final_mp4 = OUT_DIR / "Sanam_Qawwali_ShajarEIshq_v3_Theatrical_1080p.mp4"

    segments = [("intro", 0.0, 18.0, "intro.png")]
    for cid, t0, t1, _, _ in COUPLETS:
        segments.append((f"c{cid:02d}", t0, t1, f"c{cid:02d}.png"))
    segments.append(("outro", 391.0, max(total_dur, 403.0), "outro.png"))

    grade_vf = (
        "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,"
        "fps=30,format=yuv420p,"
        "eq=contrast=1.11:brightness=-0.04:saturation=1.10,"
        "colorbalance=rs=0.05:gs=0.01:bs=-0.05:rm=0.04:gm=0.0:bm=-0.04:rh=0.08:gh=0.03:bh=-0.06,"
        "vignette=PI/4.4"
    )

    seg_files = []
    for key, t0, t1, ov_name in segments:
        dur = max(1.0, t1 - t0)
        seg_out = TMP_DIR / f"seg_{key}.mp4"
        ov_png = CAP_DIR / ov_name
        clip_path = clips.get(key)
        fade_out_st = max(0.2, dur - 0.85)
        if clip_path and clip_path.exists():
            run([
                "ffmpeg", "-y",
                "-stream_loop", "-1", "-i", str(clip_path),
                "-loop", "1", "-i", str(ov_png),
                "-t", f"{dur:.3f}",
                "-filter_complex",
                f"[0:v]{grade_vf}[bg];"
                f"[1:v]format=rgba,fade=t=in:st=0:d=0.6:alpha=1,fade=t=out:st={fade_out_st:.3f}:d=0.75:alpha=1[ov];"
                f"[bg][ov]overlay=0:0:format=auto,"
                f"fade=t=in:st=0:d=0.65,fade=t=out:st={fade_out_st:.3f}:d=0.75[v]",
                "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
                str(seg_out),
            ])
        else:
            run([
                "ffmpeg", "-y",
                "-f", "lavfi", "-i", f"color=c=#000000:s=1920x1080:r=30:d={dur:.3f}",
                "-loop", "1", "-i", str(ov_png),
                "-t", f"{dur:.3f}",
                "-filter_complex",
                f"[0:v][1:v]overlay=0:0:format=auto,fade=t=in:st=0:d=0.6,fade=t=out:st={fade_out_st:.3f}:d=0.7[v]",
                "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
                str(seg_out),
            ])
        seg_files.append(seg_out)

    concat_txt = TMP_DIR / "vid_concat.txt"
    concat_txt.write_text("\n".join(f"file '{f.resolve()}'" for f in seg_files), encoding="utf-8")
    video_no_audio = TMP_DIR / "video_v3_no_audio.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(video_no_audio)])

    # Direct clean mux — ZERO dancing waveform bar!
    run([
        "ffmpeg", "-y",
        "-i", str(video_no_audio),
        "-i", str(master_wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "320k", "-ar", "48000",
        "-shortest", "-movflags", "+faststart",
        str(final_mp4),
    ])
    return final_mp4


def upload_and_notify(final_mp4: Path, clips_count: int):
    run(["rclone", "copyto", str(final_mp4), f"{DRIVE_QA_OUT}/{final_mp4.name}"])
    dl_cmd = TMP_DIR / "cmd_20261218_192600_sync_sanam_v3_to_tablet.sh"
    dl_cmd.write_text(
        "#!/usr/bin/env bash\n"
        "set -e\n"
        "mkdir -p \"/sdcard/Download/Sanam Folder/Output_v3\"\n"
        f"rclone copyto \"{DRIVE_QA_OUT}/{final_mp4.name}\" \"/sdcard/Download/Sanam Folder/Output_v3/{final_mp4.name}\" --verbose\n"
        "echo SYNC_V3_DONE\n",
        encoding="utf-8",
    )
    run(["rclone", "copyto", str(dl_cmd), f"{DRIVE_IN_BASE}/{dl_cmd.name}"])
    mp4_mb = round(final_mp4.stat().st_size / (1024 * 1024), 1)
    tg_msg(
        "🎉 <b>SANAM QAWWALI v3 (THEATRICAL CLEAN 2.39:1) 100% READY!</b>\n\n"
        "✨ <b>Every Polish Fix Applied:</b>\n"
        "• Zero yellow seal ring/glow (pure floating Shajar calligraphy)\n"
        "• Zero dancing waveform line\n"
        "• Zero white/gold border lines (pure matte #000000 Cinemascope)\n"
        "• Zero forbidden brand names (Shajar e Ishq | Kalam: Maulana Sajid Sahib)\n"
        f"• {clips_count}/14 Unique Pexels Nature Clips + Razor-Sharp Urdu Nastaliq\n"
        "• Soft dark scrim behind Intro for effortless readability\n\n"
        f"• <code>{final_mp4.name}</code> ({mp4_mb} MB)\n"
        "📲 Tablet Auto-Sync: <code>Download/Sanam Folder/Output_v3/</code>"
    )


def main():
    master_wav, logo_path = download_assets()
    clips = fetch_clips()
    render_clean_theatrical_overlays(logo_path)
    final_mp4 = build_final_theatrical_video(master_wav, clips)
    upload_and_notify(final_mp4, len(clips))
    print("ALL_V3_THEATRICAL_DONE", flush=True)


if __name__ == "__main__":
    main()

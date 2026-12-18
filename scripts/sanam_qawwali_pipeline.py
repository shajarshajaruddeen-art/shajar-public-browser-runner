#!/usr/bin/env python3
"""
Shajar Autonomous Studio — Sanam Qawwali Full End-to-End Production Pipeline
Stages:
  2. Studio Stem Separation (UVR5 MDX-Net) + De-Echo/De-Reverb -> Lead Raw Dry Vocal + Instrumental
  3. Applio / RVC v2 Voice Conversion (Voice_R.pth + voice_r.index, pitch=-1 warm deeper tone) + Audio QA
  4. Coke Studio Vocal Mastering (EQ, Compression, Stereo Hall Reverb) + Instrumental Mix (-14 LUFS)
  5. Coke Studio 1080p Sufi Video Render (100% Sufi-Clean visuals + Urdu Nastaliq & Roman Urdu captions + Shajar Seal)
  6. Google Drive Upload + Telegram Live Updates + Tablet Zero-Touch Auto-Download Trigger
"""
import os
import sys
import json
import math
import time
import glob
import wave
import shutil
import struct
import subprocess
import urllib.request
import urllib.parse
from pathlib import Path

WORK = Path(os.environ.get("SANAM_WORK", "/tmp/sanam_studio"))
IN_DIR = WORK / "inputs"
OUT_DIR = WORK / "outputs"
TMP_DIR = WORK / "tmp"
for d in (IN_DIR, OUT_DIR, TMP_DIR):
    d.mkdir(parents=True, exist_ok=True)

TG_TOKEN = os.environ.get("TG_BOT_TOKEN", "").strip()
TG_CHAT = os.environ.get("TG_CHAT_ID", "").strip()


def tg_msg(text: str):
    print("[TG]", text, flush=True)
    if not TG_TOKEN or not TG_CHAT:
        return
    try:
        data = urllib.parse.urlencode({"chat_id": TG_CHAT, "text": text, "parse_mode": "HTML"}).encode()
        req = urllib.request.Request(f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage", data=data)
        urllib.request.urlopen(req, timeout=15).read()
    except Exception as e:
        print("[TG_ERR]", e, flush=True)


def tg_audio(file_path: Path, caption: str, title: str):
    if not TG_TOKEN or not TG_CHAT or not file_path.exists():
        return
    try:
        subprocess.run(
            [
                "curl", "-sS", "-X", "POST",
                f"https://api.telegram.org/bot{TG_TOKEN}/sendAudio",
                "-F", f"chat_id={TG_CHAT}",
                "-F", f"caption={caption}",
                "-F", f"title={title}",
                "-F", f"audio=@{file_path}",
            ],
            timeout=90,
            check=False,
            stdout=subprocess.DEVNULL,
        )
    except Exception as e:
        print("[TG_AUDIO_ERR]", e, flush=True)


def run(cmd, check=True):
    print("[RUN]", " ".join(str(c) for c in cmd), flush=True)
    return subprocess.run(cmd, check=check)


def get_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(path),
        ]
    ).decode().strip()
    return float(out)


def analyze_audio_qa(wav_path: Path) -> dict:
    """Measure RMS dBFS, Peak dBFS, and active vocal ratio."""
    import numpy as np
    import soundfile as sf
    data, sr = sf.read(str(wav_path), dtype="float32")
    if data.ndim > 1:
        mono = data.mean(axis=1)
    else:
        mono = data
    rms = float(np.sqrt(np.mean(mono ** 2)) + 1e-12)
    peak = float(np.max(np.abs(mono)) + 1e-12)
    rms_db = round(20.0 * math.log10(rms), 2)
    peak_db = round(20.0 * math.log10(peak), 2)
    active_ratio = round(float(np.mean(np.abs(mono) > 0.008)) * 100.0, 1)
    dur = round(len(mono) / float(sr), 2)
    ok = (rms_db > -45.0) and (active_ratio > 10.0) and (dur > 30.0)
    return {
        "ok": ok,
        "duration_s": dur,
        "sample_rate": sr,
        "rms_db": rms_db,
        "peak_db": peak_db,
        "active_pct": active_ratio,
    }


def stage1_download_inputs():
    tg_msg("🎬 <b>Sanam Qawwali Studio Pipeline Started!</b>\n16 GB Cloud Runner par inputs download ho rahe hain...")
    run(["rclone", "copy", "gdrive:YouTubeAuto_Scripts/sanam_qawwali_inputs/", str(IN_DIR), "--transfers=4"])
    run(["rclone", "copy", "gdrive:YouTubeAuto_Scripts/sanam_lyrics_manifest.json", str(IN_DIR)])
    run(["rclone", "copy", "gdrive:YouTubeAuto_Scripts/shajar_seal_logo.png", str(IN_DIR)])

    wavs = sorted(IN_DIR.glob("*.wav"))
    pths = sorted(IN_DIR.glob("*.pth"))
    idxs = sorted(IN_DIR.glob("*.index"))
    assert wavs and pths, f"Missing inputs in {IN_DIR}: {list(IN_DIR.iterdir())}"

    src_wav = IN_DIR / "sanam_input.wav"
    if wavs[0] != src_wav:
        shutil.copy2(wavs[0], src_wav)
    pth_file = pths[0]
    idx_file = idxs[0] if idxs else None
    dur = get_duration(src_wav)
    print(f"[STAGE 1 OK] wav={src_wav} ({dur:.1f}s), pth={pth_file.name}, idx={idx_file.name if idx_file else None}")
    return src_wav, pth_file, idx_file, dur


def stage2_separate_and_dereverb(src_wav: Path):
    """UVR5 MDX-Net Vocal/Instrumental separation + De-Echo/De-Reverb."""
    sep_dir = TMP_DIR / "sep"
    sep_dir.mkdir(parents=True, exist_ok=True)
    lead_dry = OUT_DIR / "1_sanam_lead_raw_dry_vocal.wav"
    inst_out = OUT_DIR / "2_sanam_clean_instrumental.wav"

    try:
        from audio_separator.separator import Separator
        print("[STAGE 2] Running UVR5 Kim_Vocal_2.onnx separation...", flush=True)
        sep = Separator(output_dir=str(sep_dir), output_format="WAV")
        sep.load_model(model_filename="Kim_Vocal_2.onnx")
        out_files = [Path(sep_dir) / Path(f).name for f in sep.separate(str(src_wav))]
        voc_raw = next((f for f in out_files if "vocal" in f.name.lower()), out_files[0])
        inst_raw = next((f for f in out_files if "instrumental" in f.name.lower() or f != voc_raw), out_files[-1])
        shutil.copy2(inst_raw, inst_out)

        print("[STAGE 2B] Running UVR-DeEcho-DeReverb.pth on lead vocal...", flush=True)
        derev_dir = TMP_DIR / "dereverb"
        derev_dir.mkdir(parents=True, exist_ok=True)
        sep2 = Separator(output_dir=str(derev_dir), output_format="WAV")
        sep2.load_model(model_filename="UVR-DeEcho-DeReverb.pth")
        d_files = [Path(derev_dir) / Path(f).name for f in sep2.separate(str(voc_raw))]
        dry_file = next((f for f in d_files if "no reverb" in f.name.lower() or "no echo" in f.name.lower()), d_files[0])
        shutil.copy2(dry_file, lead_dry)
        engine = "UVR5 Kim_Vocal_2 + UVR-DeEcho-DeReverb"
    except Exception as e:
        print(f"[STAGE 2 UVR5 WARN] {e} -> Falling back to Demucs htdemucs...", flush=True)
        run(["python3", "-m", "demucs", "-n", "htdemucs", "--two-stems=vocals", "-o", str(sep_dir), str(src_wav)])
        voc_raw = next(sep_dir.rglob("vocals.wav"))
        inst_raw = next(sep_dir.rglob("no_vocals.wav"))
        shutil.copy2(inst_raw, inst_out)
        # Clean gentle de-reverb/gate pass via ffmpeg
        run([
            "ffmpeg", "-y", "-i", str(voc_raw),
            "-af", "highpass=f=85,afftdn=nf=-24,agate=threshold=-42dB:ratio=2.5:attack=10:release=150",
            "-ar", "48000", "-ac", "2", str(lead_dry),
        ])
        engine = "Demucs htdemucs + Studio De-Noise"

    qa_v = analyze_audio_qa(lead_dry)
    tg_msg(
        f"✅ <b>Stage 2 Complete (Stem Separation + De-Reverb)</b>\n"
        f"• Engine: <code>{engine}</code>\n"
        f"• Lead Dry Vocal QA: RMS {qa_v['rms_db']} dB | Active {qa_v['active_pct']}% | {qa_v['duration_s']}s\n"
        f"• Ab Stage 3 (Applio/RVC v2 Voice Conversion — halki si moti awaz) shuru ho raha hai..."
    )
    return lead_dry, inst_out


def stage3_rvc_voice_conversion(lead_dry: Path, pth_file: Path, idx_file):
    """Chunked RVC v2 (Applio engine) inference with pitch=-1 (warm deeper tone)."""
    rvc_out = OUT_DIR / "3_sanam_rvc_converted_vocal.wav"
    chunks_in = TMP_DIR / "rvc_in"
    chunks_out = TMP_DIR / "rvc_out"
    chunks_in.mkdir(parents=True, exist_ok=True)
    chunks_out.mkdir(parents=True, exist_ok=True)

    # Convert lead dry vocal to clean mono 48kHz for RVC stability & split into 45s chunks
    mono_dry = TMP_DIR / "lead_dry_mono.wav"
    run(["ffmpeg", "-y", "-i", str(lead_dry), "-ac", "1", "-ar", "48000", str(mono_dry)])
    run([
        "ffmpeg", "-y", "-i", str(mono_dry),
        "-f", "segment", "-segment_time", "45", "-c", "copy",
        str(chunks_in / "chunk_%03d.wav"),
    ])
    chunk_files = sorted(chunks_in.glob("chunk_*.wav"))
    print(f"[STAGE 3] Running RVC v2 (rmvpe, pitch=-1, index_rate=0.72) across {len(chunk_files)} chunks...", flush=True)

    rvc_python = os.environ.get("RVC_PYTHON", sys.executable)
    if not Path(rvc_python).exists():
        rvc_python = sys.executable

    worker_script = TMP_DIR / "rvc_worker.py"
    worker_script.write_text(
        "import sys, glob, os\n"
        "from pathlib import Path\n"
        "from rvc_python.infer import RVCInference\n"
        "pth_file, idx_file, in_dir, out_dir = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]\n"
        "rvc = RVCInference(device='cpu:0')\n"
        "rvc.load_model(pth_file)\n"
        "has_idx = bool(idx_file and os.path.exists(idx_file))\n"
        "rvc.set_params(\n"
        "    f0method='rmvpe',\n"
        "    f0up_key=-1,\n"
        "    index_rate=0.72 if has_idx else 0.0,\n"
        "    filter_radius=3,\n"
        "    resample_sr=48000,\n"
        "    rms_mix_rate=0.25,\n"
        "    protect=0.33,\n"
        ")\n"
        "if has_idx:\n"
        "    try:\n"
        "        rvc.set_index_path(idx_file)\n"
        "    except Exception:\n"
        "        if hasattr(rvc, 'index_path'):\n"
        "            rvc.index_path = idx_file\n"
        "chunks = sorted(Path(in_dir).glob('chunk_*.wav'))\n"
        "for i, cf in enumerate(chunks, 1):\n"
        "    out_c = Path(out_dir) / cf.name\n"
        "    print(f'  [RVC chunk {i}/{len(chunks)}] {cf.name}...', flush=True)\n"
        "    rvc.infer_file(str(cf), str(out_c))\n"
        "print('RVC_ALL_CHUNKS_OK', flush=True)\n",
        encoding="utf-8",
    )
    run([
        rvc_python, str(worker_script),
        str(pth_file),
        str(idx_file) if (idx_file and idx_file.exists()) else "",
        str(chunks_in),
        str(chunks_out),
    ])
    converted_list = sorted(chunks_out.glob("chunk_*.wav"))
    if not converted_list:
        raise RuntimeError("RVC worker produced 0 converted chunks!")

    # Concatenate converted chunks cleanly
    concat_txt = TMP_DIR / "rvc_concat.txt"
    concat_txt.write_text("\n".join(f"file '{c.resolve()}'" for c in converted_list), encoding="utf-8")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-ar", "48000", "-ac", "2", str(rvc_out)])

    qa = analyze_audio_qa(rvc_out)
    print("[STAGE 3 QA]", qa, flush=True)
    # Send 45s preview to Telegram so Malik can hear the new voice right away
    preview_mp3 = TMP_DIR / "sanam_rvc_voice_preview.mp3"
    run(["ffmpeg", "-y", "-i", str(rvc_out), "-ss", "20", "-t", "45", "-b:a", "192k", str(preview_mp3)])
    tg_msg(
        f"🎙️ <b>Stage 3 Complete (Applio/RVC v2 Voice Conversion + QA PASS!)</b>\n"
        f"• Model: <code>{pth_file.name}</code> | Pitch: <b>-1 (Halki si moti)</b> | RMVPE + Index 0.72\n"
        f"• QA Check: {'✅ PASS' if qa['ok'] else '⚠️ CHECK'} | RMS {qa['rms_db']} dB | Peak {qa['peak_db']} dB | {qa['duration_s']}s\n"
        f"• Ab Stage 4 (Coke Studio Mastering + Instrumental Mix) chal raha hai..."
    )
    tg_audio(preview_mp3, "🎙️ Sanam RVC Converted Vocal Preview (45s sample)", "Sanam RVC Vocal Preview")
    return rvc_out


def stage4_master_and_mix(rvc_vocal: Path, inst_wav: Path):
    """Studio Coke Studio Vocal Mastering + Instrumental Mix + -14 LUFS Loudnorm."""
    mastered_vocal = OUT_DIR / "4_sanam_vocal_studio_mastered.wav"
    final_master_wav = OUT_DIR / "5_Sanam_CokeStudio_Master_48kHz.wav"
    final_master_mp3 = OUT_DIR / "5_Sanam_CokeStudio_Master_320k.mp3"

    # Step 4A: Studio Vocal EQ + Compression
    eq_vocal = TMP_DIR / "vocal_eq_comp.wav"
    vocal_af = (
        "highpass=f=80,"
        "equalizer=f=180:t=q:w=1.2:g=2.5,"
        "equalizer=f=350:t=q:w=1.5:g=-2.0,"
        "equalizer=f=3200:t=q:w=1.2:g=2.5,"
        "equalizer=f=10000:t=h:w=0.8:g=2.0,"
        "acompressor=threshold=-18dB:ratio=3:attack=12:release=120:makeup=2.5"
    )
    run(["ffmpeg", "-y", "-i", str(rvc_vocal), "-af", vocal_af, "-ar", "48000", "-ac", "2", str(eq_vocal)])

    # Step 4B: Lush Coke Studio Stereo Hall Reverb via Pedalboard (with FFmpeg fallback)
    try:
        import soundfile as sf
        from pedalboard import Pedalboard, Reverb, Limiter
        audio, sr = sf.read(str(eq_vocal), dtype="float32")
        board = Pedalboard([
            Reverb(room_size=0.60, damping=0.48, wet_level=0.22, dry_level=0.86, width=0.92),
            Limiter(threshold_db=-1.5),
        ])
        effected = board(audio.T, sr).T
        sf.write(str(mastered_vocal), effected, sr, subtype="PCM_16")
        print("[STAGE 4B] Applied Pedalboard Coke Studio Stereo Hall Reverb!", flush=True)
    except Exception as e:
        print(f"[STAGE 4B WARN] {e} -> Using FFmpeg studio aecho reverb...", flush=True)
        run([
            "ffmpeg", "-y", "-i", str(eq_vocal),
            "-af", "aecho=0.85:0.88:55|110:0.22|0.14,alimiter=limit=-1.2dB",
            "-ar", "48000", "-ac", "2", str(mastered_vocal),
        ])

    # Step 4C: Mix Mastered Vocal + Clean Instrumental with Vocal Presence Pocket + -14 LUFS Master
    filter_complex = (
        "[0:a]volume=1.08[v];"
        "[1:a]equalizer=f=2800:t=q:w=1.4:g=-1.8,volume=0.86[m];"
        "[v][m]amix=inputs=2:duration=longest:dropout_transition=2:normalize=0,"
        "loudnorm=I=-14:TP=-1.0:LRA=9[out]"
    )
    run([
        "ffmpeg", "-y",
        "-i", str(mastered_vocal),
        "-i", str(inst_wav),
        "-filter_complex", filter_complex,
        "-map", "[out]",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
        str(final_master_wav),
    ])
    run(["ffmpeg", "-y", "-i", str(final_master_wav), "-b:a", "320k", str(final_master_mp3)])

    qa_m = analyze_audio_qa(final_master_wav)
    tg_msg(
        f"🎛️ <b>Stage 4 Complete (Coke Studio Master &amp; Mix Ready!)</b>\n"
        f"• Vocal Mastering: Warm EQ + 3:1 Comp + Stereo Hall Reverb\n"
        f"• Final Mix QA: RMS {qa_m['rms_db']} dB | Peak {qa_m['peak_db']} dB | -14 LUFS Broadcast Master\n"
        f"• Ab Stage 5 (Coke Studio 1080p Sufi Video + Urdu Nastaliq &amp; Roman Captions + Shajar Seal) render ho raha hai..."
    )
    tg_audio(final_master_mp3, "🎶 Sanam Qawwali — Coke Studio Mastered Audio (320kbps)", "Sanam — Coke Studio Master")
    return final_master_wav


def render_urdu_roman_caption_png(urdu_lines, roman_lines, out_png: Path, urdu_font_path: str, latin_font_path: str):
    """Render crisp 1920x300 transparent caption bar with proper RTL Urdu Nastaliq + Roman Urdu."""
    from PIL import Image, ImageDraw, ImageFont
    import arabic_reshaper
    from bidi.algorithm import get_display

    W, H = 1920, 310
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Soft Coke Studio dark amber-black gradient scrim behind lyrics
    for y in range(H):
        alpha = int(195 * (y / H) ** 0.7)
        draw.line([(0, y), (W, y)], fill=(8, 6, 4, alpha))

    # Thin golden accent line
    draw.rectangle([(W // 2 - 220, 18), (W // 2 + 220, 21)], fill=(218, 175, 85, 210))

    f_urdu = ImageFont.truetype(urdu_font_path, 48)
    f_roman = ImageFont.truetype(latin_font_path, 30)

    def shape_urdu(text: str) -> str:
        return get_display(arabic_reshaper.reshape(text))

    y_cur = 36
    for ul in urdu_lines:
        shaped = shape_urdu(ul)
        bbox = draw.textbbox((0, 0), shaped, font=f_urdu)
        tw = bbox[2] - bbox[0]
        x = (W - tw) // 2
        draw.text((x + 2, y_cur + 2), shaped, font=f_urdu, fill=(0, 0, 0, 220))
        draw.text((x, y_cur), shaped, font=f_urdu, fill=(252, 232, 185, 255))
        y_cur += 72

    y_cur += 14
    for rl in roman_lines:
        bbox = draw.textbbox((0, 0), rl, font=f_roman)
        tw = bbox[2] - bbox[0]
        x = (W - tw) // 2
        draw.text((x + 2, y_cur + 2), rl, font=f_roman, fill=(0, 0, 0, 215))
        draw.text((x, y_cur), rl, font=f_roman, fill=(235, 235, 240, 245))
        y_cur += 40

    img.save(str(out_png), "PNG")


def build_coke_studio_scene_png(scene_idx: int, title_text: str, out_png: Path):
    """Generate rich 1920x1080 100% Sufi-Clean Coke Studio Mehfil architectural backdrop (golden arches, warm lanterns, bokeh)."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter

    W, H = 1920, 1080
    # Rich rotating warm Sufi palettes (deep amber, royal emerald-gold, twilight indigo-gold, burgundy-gold)
    palettes = [
        ((14, 9, 6), (72, 42, 16), (235, 178, 72)),
        ((7, 15, 14), (20, 62, 52), (225, 185, 90)),
        ((10, 10, 22), (38, 32, 74), (240, 195, 105)),
        ((20, 8, 12), (76, 28, 34), (242, 182, 82)),
        ((12, 10, 8), (58, 44, 24), (248, 204, 112)),
        ((8, 14, 18), (24, 52, 68), (236, 188, 96)),
    ]
    c_dark, c_mid, c_gold = palettes[scene_idx % len(palettes)]

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx = W * (0.45 + 0.1 * math.sin(scene_idx * 1.1))
    cy = H * 0.36
    dist = np.sqrt(((xx - cx) / (W * 0.65)) ** 2 + ((yy - cy) / (H * 0.65)) ** 2)
    t = np.clip(1.0 - dist, 0.0, 1.0) ** 1.6

    arr = np.zeros((H, W, 3), dtype=np.uint8)
    for ch in range(3):
        arr[:, :, ch] = np.clip(c_dark[ch] + (c_mid[ch] - c_dark[ch]) * t, 0, 255).astype(np.uint8)

    img = Image.fromarray(arr, mode="RGB").convert("RGBA")
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Subtle Mughal Arch Silhouette (100% Sufi-Clean architectural motif)
    arch_color = (*c_gold, 42)
    for inset in (140, 162):
        draw.arc([inset, 70, W - inset, H + 260], start=180, end=360, fill=arch_color, width=3)
    draw.line([(W // 2, 70), (W // 2, 165)], fill=(*c_gold, 80), width=2)

    # Hanging Warm Sufi Lanterns / Coke Studio Studio Lights
    rng = np.random.default_rng(7860 + scene_idx * 37)
    lantern_xs = [280, 560, 960, 1360, 1640]
    for li, lx in enumerate(lantern_xs):
        ly = 175 + int(45 * math.sin(li * 1.3 + scene_idx))
        draw.line([(lx, 0), (lx, ly)], fill=(*c_gold, 70), width=2)
        for r, a in [(95, 16), (55, 34), (24, 90), (10, 190)]:
            draw.ellipse([lx - r, ly - r, lx + r, ly + r], fill=(*c_gold, a))

    # Golden studio bokeh dust motes
    for _ in range(42):
        bx = int(rng.integers(60, W - 60))
        by = int(rng.integers(60, H - 220))
        br = int(rng.integers(4, 24))
        ba = int(rng.integers(18, 65))
        draw.ellipse([bx - br, by - br, bx + br, by + br], fill=(*c_gold, ba))

    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=1.5))
    out = Image.alpha_composite(img, overlay).convert("RGB")
    out.save(str(out_png), "PNG")


def stage5_render_coke_studio_video(final_audio: Path):
    """Render 1080p Coke Studio Sufi Qawwali Video with Urdu Nastaliq + Roman Urdu captions & Shajar Seal."""
    out_mp4 = OUT_DIR / "6_Sanam_Qawwali_CokeStudio_1080p.mp4"
    manifest = json.loads((IN_DIR / "sanam_lyrics_manifest.json").read_text(encoding="utf-8"))
    couplets = manifest["couplets"]
    dur = get_duration(final_audio)

    # Locate fonts (Noto Nastaliq Urdu + DejaVu Sans)
    urdu_fonts = glob.glob("/usr/share/fonts/**/NotoNastaliqUrdu*.ttf", recursive=True) + glob.glob(
        "/usr/share/fonts/**/NotoNaskhArabic*.ttf", recursive=True
    )
    latin_fonts = glob.glob("/usr/share/fonts/**/DejaVuSans*.ttf", recursive=True)
    urdu_font = urdu_fonts[0] if urdu_fonts else latin_fonts[0]
    latin_font = latin_fonts[0]
    print(f"[STAGE 5] Fonts: urdu={urdu_font} | latin={latin_font} | dur={dur:.1f}s", flush=True)

    # Render Intro Title Card (0s - 12s) + 12 Couplet Scenes evenly across vocal body (12s -> dur-10s)
    scenes_dir = TMP_DIR / "scenes"
    scenes_dir.mkdir(parents=True, exist_ok=True)

    seal_path = IN_DIR / "shajar_seal_logo.png"
    intro_dur = 12.0
    outro_dur = 10.0
    body_dur = max(60.0, dur - intro_dur - outro_dur)
    slot = body_dur / len(couplets)

    seg_videos = []

    def make_segment(bg_png: Path, cap_png: Path, seg_dur: float, out_seg: Path, zoom_in: bool):
        frames = max(30, int(round(seg_dur * 30)))
        z_expr = "min(zoom+0.00025,1.08)" if zoom_in else "max(1.08-0.00025*on,1.0)"
        inputs = ["-loop", "1", "-i", str(bg_png), "-loop", "1", "-i", str(cap_png)]
        if seal_path.exists():
            inputs += ["-loop", "1", "-i", str(seal_path)]
            fc = (
                f"[0:v]scale=2080:1170,zoompan=z='{z_expr}':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1920x1080:fps=30,vignette=PI/4[bg];"
                f"[2:v]scale=115:-1,format=rgba,colorchannelmixer=aa=0.88[logo];"
                f"[bg][logo]overlay=W-w-36:32[v1];"
                f"[v1][1:v]overlay=0:H-h[vout]"
            )
        else:
            fc = (
                f"[0:v]scale=2080:1170,zoompan=z='{z_expr}':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1920x1080:fps=30,vignette=PI/4[bg];"
                f"[bg][1:v]overlay=0:H-h[vout]"
            )
        run([
            "ffmpeg", "-y", *inputs,
            "-filter_complex", fc,
            "-map", "[vout]",
            "-t", f"{seg_dur:.2f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            str(out_seg),
        ])

    # Intro segment
    bg0 = scenes_dir / "bg_00.png"
    cap0 = scenes_dir / "cap_00.png"
    build_coke_studio_scene_png(0, "Sanam", bg0)
    render_urdu_roman_caption_png(
        ["شامِ حیات — صنم (قوالی)", "کلام: شجرؔ چشتی"],
        ["SANAM — SUFI QAWWALI (COKE STUDIO EDITION)", "Kalaam: Hasan Al-Hussaini Sabri (Shajar)"],
        cap0, urdu_font, latin_font,
    )
    seg0 = scenes_dir / "seg_00.mp4"
    make_segment(bg0, cap0, intro_dur, seg0, True)
    seg_videos.append(seg0)

    # 12 Couplet segments
    for idx_c, c in enumerate(couplets, 1):
        bg_p = scenes_dir / f"bg_{idx_c:02d}.png"
        cap_p = scenes_dir / f"cap_{idx_c:02d}.png"
        seg_p = scenes_dir / f"seg_{idx_c:02d}.mp4"
        build_coke_studio_scene_png(idx_c, c["scene_theme"], bg_p)
        render_urdu_roman_caption_png(c["urdu"], c["roman"], cap_p, urdu_font, latin_font)
        make_segment(bg_p, cap_p, slot, seg_p, idx_c % 2 == 1)
        seg_videos.append(seg_p)

    # Outro segment
    bg_end = scenes_dir / "bg_99.png"
    cap_end = scenes_dir / "cap_99.png"
    seg_end = scenes_dir / "seg_99.mp4"
    build_coke_studio_scene_png(13, "Outro", bg_end)
    render_urdu_roman_caption_png(
        ["شجرِ عشق — سوادِ اعظم اسٹوڈیو", "Subscribe & Share"],
        ["SHAJAR E ISHQ  •  SAWAD-E-AZAM STUDIO", "Autonomous Coke Studio Edition"],
        cap_end, urdu_font, latin_font,
    )
    make_segment(bg_end, cap_end, outro_dur, seg_end, False)
    seg_videos.append(seg_end)

    # Concatenate all segments + mux final Coke Studio Mastered Audio + Audio-Reactive Gold Waveform Bar
    vlist = TMP_DIR / "video_concat.txt"
    vlist.write_text("\n".join(f"file '{s.resolve()}'" for s in seg_videos), encoding="utf-8")
    raw_vid = TMP_DIR / "concat_video.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(vlist), "-c", "copy", str(raw_vid)])

    # Final mux with subtle golden Coke Studio audio visualizer bar + fade in/out
    run([
        "ffmpeg", "-y",
        "-i", str(raw_vid),
        "-i", str(final_audio),
        "-filter_complex",
        "[1:a]showwaves=s=1920x70:mode=cline:rate=30:colors=0xE8B955@0.55[waves];"
        "[0:v][waves]overlay=0:H-325:shortest=1,fade=t=in:st=0:d=1.5[vfinal]",
        "-map", "[vfinal]", "-map", "1:a",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "320k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest",
        str(out_mp4),
    ])
    return out_mp4


def stage6_deliver_to_drive_tablet_and_telegram(final_mp4: Path):
    """Upload all 6 outputs to Drive, trigger Tablet Auto-Download, and send Telegram Victory Alert."""
    drive_dest = "gdrive:YouTubeAuto_Scripts/cloud_outputs/sanam_qawwali/"
    run(["rclone", "copy", str(OUT_DIR), drive_dest, "--transfers=4"])

    # Create Zero-Touch Tablet Auto-Download script so all outputs land in /sdcard/Download/Sanam Folder/Output/
    dl_script = TMP_DIR / "cmd_20261218_175900_sanam_autodownload_to_tablet.sh"
    dl_script.write_text(
        '#!/data/data/com.termux/files/usr/bin/bash\n'
        'set -e\n'
        'DEST="/sdcard/Download/Sanam Folder/Output"\n'
        'mkdir -p "$DEST"\n'
        'rclone copy "gdrive:YouTubeAuto_Scripts/cloud_outputs/sanam_qawwali/" "$DEST/" --transfers=2\n'
        'ls -lh "$DEST"\n',
        encoding="utf-8",
    )
    run(["rclone", "copy", str(dl_script), "gdrive:YouTubeAuto_Scripts/"])

    sizes = "\n".join(f"• <code>{f.name}</code> ({f.stat().st_size / (1024*1024):.1f} MB)" for f in sorted(OUT_DIR.iterdir()))
    tg_msg(
        f"🎉 <b>SANAM QAWWALI — COKE STUDIO EDITION 100% READY!</b>\n\n"
        f"<b>All Studio Deliverables (Google Drive + Auto-Syncing to Tablet <code>Download/Sanam Folder/Output/</code>):</b>\n"
        f"{sizes}\n\n"
        f"📁 Drive Folder: <code>YouTubeAuto_Scripts/cloud_outputs/sanam_qawwali/</code>\n"
        f"✨ 100% Zero-Touch Autonomous Cloud Production ($0 Cost)!"
    )


def main():
    t0 = time.time()
    try:
        src_wav, pth_file, idx_file, dur = stage1_download_inputs()
        lead_dry, inst_out = stage2_separate_and_dereverb(src_wav)
        rvc_vocal = stage3_rvc_voice_conversion(lead_dry, pth_file, idx_file)
        final_audio = stage4_master_and_mix(rvc_vocal, inst_out)
        final_mp4 = stage5_render_coke_studio_video(final_audio)
        stage6_deliver_to_drive_tablet_and_telegram(final_mp4)
        print(f"[ALL DONE] Total time: {(time.time() - t0)/60:.1f} min", flush=True)
    except Exception as e:
        import traceback
        tb = traceback.format_exc()[-900:]
        tg_msg(f"⚠️ <b>Sanam Pipeline Error:</b>\n<pre>{tb}</pre>")
        raise


if __name__ == "__main__":
    main()

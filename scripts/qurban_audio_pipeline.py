#!/usr/bin/env python3
"""
Shajar Autonomous Studio — Qurban Qawwali Audio Mastering Pipeline
3-Pass Studio Stem Separation (Music + Hamnawa/Backing + Lead Dry Vocal)
-> Sur-Locked RVC v2 Lead Vocal Conversion (.pth + .index, pitch=0)
-> Acoustic-Matched Hall Reverb + 3-Stem Glue Mix + 2-Pass Linear Loudnorm (-14 LUFS)
-> Drive Upload + Telegram Direct MP3 Delivery + Tablet Auto-Download Trigger
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

WORK = Path(os.environ.get("QURBAN_WORK", "/tmp/qurban_studio"))
IN_DIR = WORK / "inputs"
OUT_DIR = WORK / "outputs"
TMP_DIR = WORK / "tmp"
for d in (IN_DIR, OUT_DIR, TMP_DIR):
    d.mkdir(parents=True, exist_ok=True)

DRIVE_BASE = "gdrive:YouTubeAuto_Scripts"
DRIVE_IN = f"{DRIVE_BASE}/qurban_qawwali_inputs"
DRIVE_OUT = f"{DRIVE_BASE}/cloud_outputs/qurban_qawwali"

TG_TOKEN = os.environ.get("TG_BOT_TOKEN", "").strip()
TG_CHAT = os.environ.get("TG_CHAT_ID", "").strip()
RVC_PYTHON = os.environ.get("RVC_PYTHON", "/home/runner/rvc_venv/bin/python")
if not Path(RVC_PYTHON).exists():
    RVC_PYTHON = sys.executable


def run(cmd, check=True, capture=False):
    print("[RUN]", " ".join(str(c) for c in cmd[:12]), ("..." if len(cmd) > 12 else ""), flush=True)
    return subprocess.run(cmd, check=check, text=True, capture_output=capture)


def tg_msg(text: str):
    print("[TG]", text, flush=True)
    if not (TG_TOKEN and TG_CHAT):
        return
    try:
        data = json.dumps({
            "chat_id": TG_CHAT,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }).encode("utf-8")
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
            data=data,
            headers={"Content-Type": "application/json"},
        )
        urllib.request.urlopen(req, timeout=20).read()
    except Exception as e:
        print("[TG_WARN]", e, flush=True)


def tg_audio(file_path: Path, caption: str, title: str):
    if not (TG_TOKEN and TG_CHAT) or not file_path.exists():
        return
    try:
        subprocess.run([
            "curl", "-fsS", "-X", "POST",
            f"https://api.telegram.org/bot{TG_TOKEN}/sendAudio",
            "-F", f"chat_id={TG_CHAT}",
            "-F", f"title={title}",
            "-F", f"caption={caption}",
            "-F", f"audio=@{file_path}",
        ], timeout=120, check=False, stdout=subprocess.DEVNULL)
    except Exception as e:
        print("[TG_AUDIO_WARN]", e, flush=True)


def probe_duration(path: Path) -> float:
    r = run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ], capture=True)
    return float(r.stdout.strip())


def analyze_audio_qa(wav_path: Path) -> dict:
    import numpy as np
    import soundfile as sf
    data, sr = sf.read(str(wav_path), dtype="float32")
    mono = data.mean(axis=1) if data.ndim > 1 else data
    rms = float(np.sqrt(np.mean(mono ** 2)) + 1e-12)
    peak = float(np.max(np.abs(mono)) + 1e-12)
    return {
        "duration_s": round(len(mono) / float(sr), 2),
        "sample_rate": sr,
        "rms_db": round(20.0 * math.log10(rms), 2),
        "peak_db": round(20.0 * math.log10(peak), 2),
        "active_pct": round(float(np.mean(np.abs(mono) > 0.008)) * 100.0, 1),
    }


def stage1_download_inputs():
    tg_msg(
        "🎙️ <b>Qurban Qawwali — Studio Audio Pipeline Started!</b>\n"
        "• 3-Pass Separation: Music + Hamnawa (Chorus) + Lead Dry Vocal\n"
        "• RVC v2 Sur-Locked Conversion (.pth + .index, pitch=0)\n"
        "• Seamless Acoustic Glue Mix & Mastering (-14 LUFS)"
    )
    run(["rclone", "copy", f"{DRIVE_IN}/", str(IN_DIR), "--transfers=4"])
    all_files = sorted(IN_DIR.iterdir())
    print("[IN_DIR]", [f.name for f in all_files], flush=True)

    wavs = sorted([f for f in all_files if f.suffix.lower() == ".wav"])
    mp4s = sorted([f for f in all_files if f.suffix.lower() in (".mp4", ".mkv", ".mov", ".m4a", ".mp3")])
    pths = sorted([f for f in all_files if f.suffix.lower() == ".pth"])
    idxs = sorted([f for f in all_files if f.suffix.lower() == ".index"])

    assert pths, f"No .pth model found in {IN_DIR}: {[f.name for f in all_files]}"
    src_wav = IN_DIR / "qurban_input_48k.wav"

    if wavs:
        run(["ffmpeg", "-y", "-i", str(wavs[0]), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(src_wav)])
    elif mp4s:
        run(["ffmpeg", "-y", "-i", str(mp4s[0]), "-vn", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(src_wav)])
    else:
        raise RuntimeError(f"No audio/video source found in {IN_DIR}")

    pth_file = pths[0]
    idx_file = idxs[0] if idxs else None
    dur = probe_duration(src_wav)
    print(f"[STAGE 1 OK] src={src_wav.name} ({dur:.1f}s) | pth={pth_file.name} | idx={idx_file.name if idx_file else None}", flush=True)
    return src_wav, pth_file, idx_file, dur


def stage2_three_pass_separation(src_wav: Path):
    """
    Pass 2A: All Vocals vs. Music Instrumental (Kim_Vocal_2.onnx)
    Pass 2B: Lead Singer vs. Hamnawa/Backing Chorus (Karaoke model: 5_HP-Karaoke-UVR.pth / MDXNET_KARA_2)
    Pass 2C: Lead Vocal De-Echo & De-Reverb (UVR-DeEcho-DeReverb.pth) -> Pure Dry Lead Vocal
    """
    lead_dry = OUT_DIR / "1_qurban_lead_dry_vocal.wav"
    music_out = OUT_DIR / "2_qurban_music_instrumental.wav"
    hamnawa_out = OUT_DIR / "3_qurban_hamnawa_backing.wav"
    bed_out = OUT_DIR / "4_qurban_hamnawa_plus_music_bed.wav"

    has_hamnawa = False
    karaoke_engine = "none"

    try:
        from audio_separator.separator import Separator

        # Pass 2A: Vocals vs. Music
        p2a_dir = TMP_DIR / "sep_2a"
        p2a_dir.mkdir(parents=True, exist_ok=True)
        print("[STAGE 2A] Separating All Vocals vs. Music (Kim_Vocal_2.onnx)...", flush=True)
        sep1 = Separator(output_dir=str(p2a_dir), output_format="WAV")
        sep1.load_model(model_filename="Kim_Vocal_2.onnx")
        f2a = [p2a_dir / Path(f).name for f in sep1.separate(str(src_wav))]
        all_vocals = next((f for f in f2a if "vocal" in f.name.lower()), f2a[0])
        music_raw = next((f for f in f2a if "instrumental" in f.name.lower() or f != all_vocals), f2a[-1])
        run(["ffmpeg", "-y", "-i", str(music_raw), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(music_out)])

        # Pass 2B: Lead Singer vs. Hamnawa (Backing Chorus)
        lead_raw = all_vocals
        for kmodel in ("mel_band_roformer_karaoke_aufr33_viperx_sdr_10.1956.ckpt", "5_HP-Karaoke-UVR.pth", "UVR_MDXNET_KARA_2.onnx"):
            try:
                p2b_dir = TMP_DIR / f"sep_2b_{kmodel.split('.')[0]}"
                p2b_dir.mkdir(parents=True, exist_ok=True)
                print(f"[STAGE 2B] Separating Lead Vocal vs. Hamnawa/Chorus ({kmodel})...", flush=True)
                sep2 = Separator(output_dir=str(p2b_dir), output_format="WAV")
                sep2.load_model(model_filename=kmodel)
                f2b = [p2b_dir / Path(f).name for f in sep2.separate(str(all_vocals))]
                print("[STAGE 2B FILES]", [x.name for x in f2b], flush=True)
                # In karaoke models: "(Vocals)" = Lead Vocal, "(Instrumental)" = Backing/Hamnawa
                lead_cand = next((f for f in f2b if "(vocals)" in f.name.lower() or "lead" in f.name.lower()), None)
                back_cand = next((f for f in f2b if "(instrumental)" in f.name.lower() or "backing" in f.name.lower() or (lead_cand and f != lead_cand)), None)
                if lead_cand and back_cand:
                    lead_raw = lead_cand
                    run(["ffmpeg", "-y", "-i", str(back_cand), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(hamnawa_out)])
                    has_hamnawa = True
                    karaoke_engine = kmodel
                    break
            except Exception as ke:
                print(f"[STAGE 2B WARN] {kmodel} failed: {ke}", flush=True)

        # Pass 2C: De-Echo & De-Reverb on Lead Vocal
        p2c_dir = TMP_DIR / "sep_2c"
        p2c_dir.mkdir(parents=True, exist_ok=True)
        print("[STAGE 2C] De-Echo & De-Reverb on Lead Vocal (UVR-DeEcho-DeReverb.pth)...", flush=True)
        sep3 = Separator(output_dir=str(p2c_dir), output_format="WAV")
        sep3.load_model(model_filename="UVR-DeEcho-DeReverb.pth")
        f2c = [p2c_dir / Path(f).name for f in sep3.separate(str(lead_raw))]
        dry_cand = next((f for f in f2c if "no reverb" in f.name.lower() or "no echo" in f.name.lower()), f2c[0])
        run(["ffmpeg", "-y", "-i", str(dry_cand), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(lead_dry)])
        engine_summary = f"Kim_Vocal_2 + {karaoke_engine} + UVR-DeEcho-DeReverb"

    except Exception as e:
        print(f"[STAGE 2 UVR5 WARN] {e} -> Falling back to Demucs htdemucs...", flush=True)
        d_dir = TMP_DIR / "demucs_sep"
        run(["python3", "-m", "demucs", "-n", "htdemucs", "--two-stems=vocals", "-o", str(d_dir), str(src_wav)])
        voc_raw = next(d_dir.rglob("vocals.wav"))
        inst_raw = next(d_dir.rglob("no_vocals.wav"))
        run(["ffmpeg", "-y", "-i", str(inst_raw), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(music_out)])
        run([
            "ffmpeg", "-y", "-i", str(voc_raw),
            "-af", "highpass=f=85,afftdn=nf=-24,agate=threshold=-42dB:ratio=2.5:attack=10:release=150",
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(lead_dry),
        ])
        engine_summary = "Demucs htdemucs + Studio De-Noise"

    # Build combined Hamnawa + Music bed (phase-aligned, no normalization distortion)
    if has_hamnawa and hamnawa_out.exists():
        run([
            "ffmpeg", "-y",
            "-i", str(music_out),
            "-i", str(hamnawa_out),
            "-filter_complex", "[0:a][1:a]amix=inputs=2:duration=longest:dropout_transition=0:normalize=0[bed]",
            "-map", "[bed]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(bed_out),
        ])
    else:
        shutil.copy2(music_out, bed_out)

    qa_v = analyze_audio_qa(lead_dry)
    tg_msg(
        f"✅ <b>Stage 2 Complete (3-Pass Stem Separation)</b>\n"
        f"• Engine: <code>{engine_summary}</code>\n"
        f"• Hamnawa/Chorus Isolated: <b>{'YES' if has_hamnawa else 'Fallback (Music Only)'}</b>\n"
        f"• Lead Dry Vocal QA: RMS {qa_v['rms_db']} dB | Active {qa_v['active_pct']}% | {qa_v['duration_s']}s\n"
        f"• Ab Stage 3 (Sur-Locked RVC v2 Conversion) chal raha hai..."
    )
    return lead_dry, music_out, (hamnawa_out if has_hamnawa else None), bed_out


def stage3_rvc_v2_convert(lead_dry: Path, pth_file: Path, idx_file):
    """Exact sur lock (pitch=0), anti-distortion Qawwali taan protection."""
    rvc_out = OUT_DIR / "5_qurban_rvc_converted_lead_raw.wav"
    chunks_in = TMP_DIR / "rvc_in"
    chunks_out = TMP_DIR / "rvc_out"
    shutil.rmtree(chunks_in, ignore_errors=True)
    shutil.rmtree(chunks_out, ignore_errors=True)
    chunks_in.mkdir(parents=True)
    chunks_out.mkdir(parents=True)

    mono_dry = TMP_DIR / "lead_dry_mono.wav"
    run(["ffmpeg", "-y", "-i", str(lead_dry), "-ac", "1", "-ar", "48000", "-af", "volume=-2dB", str(mono_dry)])
    run(["ffmpeg", "-y", "-i", str(mono_dry), "-f", "segment", "-segment_time", "45", "-c", "copy", str(chunks_in / "chunk_%03d.wav")])

    worker = TMP_DIR / "rvc_worker.py"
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
        "    f0up_key=0,\n"
        "    index_rate=0.48 if has_idx else 0.0,\n"
        "    filter_radius=5,\n"
        "    resample_sr=48000,\n"
        "    rms_mix_rate=0.65,\n"
        "    protect=0.45,\n"
        ")\n"
        "if has_idx:\n"
        "    try:\n"
        "        rvc.set_index_path(idx_file)\n"
        "    except Exception:\n"
        "        if hasattr(rvc, 'index_path'):\n"
        "            rvc.index_path = idx_file\n"
        "for i, cf in enumerate(sorted(Path(in_dir).glob('chunk_*.wav')), 1):\n"
        "    out_c = Path(out_dir) / cf.name\n"
        "    print(f'  [RVC chunk {i}] {cf.name}', flush=True)\n"
        "    rvc.infer_file(str(cf), str(out_c))\n",
        encoding="utf-8",
    )
    run([RVC_PYTHON, str(worker), str(pth_file), str(idx_file or ""), str(chunks_in), str(chunks_out)])
    converted = sorted(chunks_out.glob("chunk_*.wav"))
    if not converted:
        raise RuntimeError("RVC v2 returned 0 chunks!")
    concat_txt = TMP_DIR / "rvc_concat.txt"
    concat_txt.write_text("\n".join(f"file '{c.resolve()}'" for c in converted), encoding="utf-8")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(rvc_out)])

    qa_r = analyze_audio_qa(rvc_out)
    tg_msg(
        f"✅ <b>Stage 3 Complete (RVC v2 Lead Conversion)</b>\n"
        f"• Model: <code>{pth_file.name}</code> | pitch=0 (exact sur lock)\n"
        f"• QA: RMS {qa_r['rms_db']} dB | Peak {qa_r['peak_db']} dB | {qa_r['duration_s']}s\n"
        f"• Ab Stage 4 (Acoustic Hall Glue Mix & Mastering) chal raha hai..."
    )
    return rvc_out


def stage4_glue_mix_and_master(rvc_lead: Path, music_wav: Path, hamnawa_wav):
    """
    Seamless Mehfil-e-Sama Acoustic Glue Mix:
    - Surgical Lead EQ + De-Box + De-Esser + Subtle Sufi Echo + Pedalboard Hall Reverb
    - Music pocket carve (-1.8dB @ 2.6kHz) + Tabla/Harmonium warmth (+1.2dB @ 100Hz)
    - Original Hamnawa preserved cleanly & blended into the exact same room
    - Shared Master Bus Glue (subtle room glue + 1.8:1 bus compressor + 2-pass linear -14 LUFS)
    """
    lead_fx = OUT_DIR / "6_qurban_lead_mastered_fx.wav"
    final_wav = OUT_DIR / "Qurban_Studio_Master_48kHz.wav"
    final_mp3 = OUT_DIR / "Qurban_Studio_Master_320kbps.mp3"

    # 4A: Lead Vocal Surgical EQ + Gentle Dynamics + Subtle Sufi Echo
    eq_lead = TMP_DIR / "lead_eq.wav"
    vocal_af = (
        "volume=-3.5dB,"
        "highpass=f=75,"
        "equalizer=f=130:t=q:w=1.1:g=3.2,"
        "equalizer=f=220:t=q:w=1.3:g=1.8,"
        "equalizer=f=500:t=q:w=1.6:g=-3.5,"
        "equalizer=f=2800:t=q:w=1.2:g=1.8,"
        "equalizer=f=6800:t=q:w=2.0:g=-2.5,"
        "equalizer=f=10500:t=h:w=0.8:g=2.0,"
        "acompressor=threshold=-20dB:ratio=2.8:attack=15:release=160:makeup=1.5,"
        "aecho=0.8:0.88:320|640:0.12|0.06"
    )
    run(["ffmpeg", "-y", "-i", str(rvc_lead), "-af", vocal_af, "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(eq_lead)])

    # 4B: Matched Mehfil Concert Hall Reverb on Lead Vocal
    try:
        import soundfile as sf
        from pedalboard import Pedalboard, Reverb, Limiter
        audio, sr = sf.read(str(eq_lead), dtype="float32")
        if audio.ndim == 1:
            audio = audio[:, None]
        board = Pedalboard([
            Reverb(room_size=0.78, damping=0.46, wet_level=0.22, dry_level=0.84, width=1.0),
            Limiter(threshold_db=-2.0, release_ms=120.0),
        ])
        processed = board(audio.T, sr).T
        sf.write(str(lead_fx), processed, sr, subtype="PCM_24")
        print("[STAGE 4B] Applied Pedalboard Mehfil Hall Reverb on Lead!", flush=True)
    except Exception as e:
        print(f"[STAGE 4B WARN] Pedalboard fallback ({e})", flush=True)
        run(["ffmpeg", "-y", "-i", str(eq_lead), "-af", "aecho=0.8:0.9:60|120|240:0.22|0.15|0.10,alimiter=limit=0.82", str(lead_fx)])

    # 4C: 3-Stem Cohesive Glue Mix (Lead + Original Hamnawa + Music)
    pre_glue = TMP_DIR / "mix_pre_glue.wav"
    if hamnawa_wav and hamnawa_wav.exists():
        run([
            "ffmpeg", "-y",
            "-i", str(lead_fx),
            "-i", str(hamnawa_wav),
            "-i", str(music_wav),
            "-filter_complex",
            "[0:a]volume=1.05[lead];"
            "[1:a]highpass=f=100,equalizer=f=500:t=q:w=1.5:g=-1.5,volume=0.96[ham];"
            "[2:a]equalizer=f=2600:t=q:w=1.2:g=-1.8,equalizer=f=100:t=q:w=1.0:g=1.2,volume=0.88[mus];"
            "[lead][ham][mus]amix=inputs=3:duration=longest:dropout_transition=2:normalize=0,"
            "acompressor=threshold=-14dB:ratio=1.8:attack=25:release=220:makeup=1.0,"
            "alimiter=limit=0.86:level=disabled[out]",
            "-map", "[out]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(pre_glue),
        ])
    else:
        run([
            "ffmpeg", "-y",
            "-i", str(lead_fx),
            "-i", str(music_wav),
            "-filter_complex",
            "[0:a]volume=1.06[lead];"
            "[1:a]equalizer=f=2600:t=q:w=1.2:g=-1.8,equalizer=f=100:t=q:w=1.0:g=1.2,volume=0.88[mus];"
            "[lead][mus]amix=inputs=2:duration=longest:dropout_transition=2:normalize=0,"
            "acompressor=threshold=-14dB:ratio=1.8:attack=25:release=220:makeup=1.0,"
            "alimiter=limit=0.86:level=disabled[out]",
            "-map", "[out]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(pre_glue),
        ])

    # 4D: Subtle Shared Room Glue (puts Lead + Hamnawa + Music inside ONE acoustic room!)
    raw_mix = TMP_DIR / "mix_glued_pre_loudnorm.wav"
    try:
        import soundfile as sf
        from pedalboard import Pedalboard, Reverb, Limiter
        audio, sr = sf.read(str(pre_glue), dtype="float32")
        if audio.ndim == 1:
            audio = audio[:, None]
        glue_board = Pedalboard([
            Reverb(room_size=0.42, damping=0.60, wet_level=0.05, dry_level=0.96, width=0.95),
            Limiter(threshold_db=-1.5, release_ms=100.0),
        ])
        glued = glue_board(audio.T, sr).T
        sf.write(str(raw_mix), glued, sr, subtype="PCM_24")
        print("[STAGE 4D] Applied Shared Acoustic Room Glue!", flush=True)
    except Exception:
        shutil.copy2(pre_glue, raw_mix)

    # 4E: TRUE 2-Pass Linear Loudnorm (-14 LUFS, -1.5 dBTP)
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

    run(["ffmpeg", "-y", "-i", str(raw_mix), "-af", ln_filter, "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(final_wav)])
    run(["ffmpeg", "-y", "-i", str(final_wav), "-b:a", "320k", str(final_mp3)])
    return final_wav, final_mp3


def stage5_upload_and_notify(final_wav: Path, final_mp3: Path):
    print("[STAGE 5] Uploading stems + final master to Google Drive...", flush=True)
    run(["rclone", "copy", str(OUT_DIR), f"{DRIVE_OUT}/", "--transfers=4"])

    # Drop Tablet auto-download bridge script so Master MP3 & WAV land straight in Download/Qurban/Output/
    sync_sh = TMP_DIR / "cmd_20261222_qurban_autodownload.sh"
    sync_sh.write_text(
        "#!/usr/bin/env bash\n"
        "set -e\n"
        'DEST=$(find /sdcard/Download -maxdepth 1 -iname "qurban" -type d | head -n 1)\n'
        '[ -z "$DEST" ] && DEST="/sdcard/Download/Qurban"\n'
        'mkdir -p "$DEST/Output"\n'
        f'rclone copy "{DRIVE_OUT}/" "$DEST/Output/" --include "Qurban_Studio_Master_*" --verbose\n'
        'echo "QURBAN_TABLET_SYNC_DONE -> $DEST/Output"\n',
        encoding="utf-8",
    )
    run(["rclone", "copyto", str(sync_sh), f"{DRIVE_BASE}/{sync_sh.name}"])

    qa_m = analyze_audio_qa(final_wav)
    mp3_mb = round(final_mp3.stat().st_size / (1024 * 1024), 1)
    tg_audio(
        final_mp3,
        f"🎧 Qurban Qawwali — Studio Master (320 kbps, {mp3_mb} MB)\n"
        f"• Lead Dry Vocal RVC v2 (pitch=0) + Original Hamnawa & Music Glued\n"
        f"• RMS {qa_m['rms_db']} dB | Peak {qa_m['peak_db']} dB | {qa_m['duration_s']}s\n"
        f"• Tablet auto-sync: Download/Qurban/Output/",
        "Qurban Qawwali — Studio Master (Shajar e Ishq)",
    )
    tg_msg(
        f"🎉 <b>Qurban Qawwali Audio Master 100% READY!</b>\n\n"
        f"• Master MP3: <code>{final_mp3.name}</code> ({mp3_mb} MB, 320 kbps)\n"
        f"• Master WAV: <code>{final_wav.name}</code> (48 kHz 24-bit)\n"
        f"• Saare stems (Lead Dry, Hamnawa, Music, RVC Raw) Drive mein safe hain: <code>YouTubeAuto_Scripts/cloud_outputs/qurban_qawwali/</code>\n"
        f"• Tablet par auto-download trigger ho gaya hai: <code>Download/Qurban/Output/</code>\n\n"
        f"Aap sun kar batayein — jaise hi audio approve hoga, hum **v3 Theatrical 2.39:1** video shuru kar denge!"
    )


def main():
    src_wav, pth_file, idx_file, _dur = stage1_download_inputs()
    lead_dry, music_out, hamnawa_out, _bed_out = stage2_three_pass_separation(src_wav)
    rvc_lead = stage3_rvc_v2_convert(lead_dry, pth_file, idx_file)
    final_wav, final_mp3 = stage4_glue_mix_and_master(rvc_lead, music_out, hamnawa_out)
    stage5_upload_and_notify(final_wav, final_mp3)
    print("ALL_QURBAN_AUDIO_DONE", flush=True)


if __name__ == "__main__":
    main()

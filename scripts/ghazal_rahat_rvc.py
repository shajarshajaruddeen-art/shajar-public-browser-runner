#!/usr/bin/env python3
"""
Shajar Autonomous Studio — Ghazal RVC v2 (rahat.pth + index) + Studio Mastering
1. Pulls Us_Ke_Siwa_Clean_Dry_For_RVC.wav, rahat.pth, added_IVF1583_Flat_nprobe_1_rahat_v2.index from Drive
2. Converts clean dry vocal using RVC v2 (RMVPE pitch extraction, protect=0.38, index_rate=0.65)
3. Exports TWO 48kHz 320kbps masters (ZERO fake music):
   - Us_Ke_Siwa_Rahat_RVC_Dry_Studio_320kbps.mp3 (pure dry .pth output)
   - Us_Ke_Siwa_Rahat_RVC_Mehfil_Reverb_Master_320kbps.mp3 (subtle studio Mehfil reverb + warm polish)
4. Uploads both + log to Drive Shared_Bridge_Outputs and sends directly to Telegram!
"""
import json, os, subprocess, sys, urllib.request
from pathlib import Path
import numpy as np
import soundfile as sf
from pedalboard import Pedalboard, HighpassFilter, Compressor, Reverb, Limiter

WORK = Path("/tmp/ghazal_rvc_work")
WORK.mkdir(parents=True, exist_ok=True)

IN_WAV = WORK / "Us_Ke_Siwa_Clean_Dry_For_RVC.wav"
PTH = WORK / "rahat.pth"
IDX = WORK / "added_IVF1583_Flat_nprobe_1_rahat_v2.index"
RVC_OUT = WORK / "rvc_converted_raw.wav"
DRY_MP3 = WORK / "Us_Ke_Siwa_Rahat_RVC_Dry_Studio_320kbps.mp3"
MASTER_MP3 = WORK / "Us_Ke_Siwa_Rahat_RVC_Mehfil_Reverb_Master_320kbps.mp3"

def run(cmd):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)

def tg_msg(text):
    tok = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    cid = os.environ.get("TELEGRAM_CHAT_ID", "")
    if not (tok and cid):
        return
    try:
        data = json.dumps({"chat_id": cid, "text": text, "parse_mode": "HTML"}).encode()
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{tok}/sendMessage",
            data=data, headers={"Content-Type": "application/json"}
        )
        urllib.request.urlopen(req, timeout=20).read()
    except Exception as e:
        print("TG msg warn:", e)

def tg_audio(path: Path, title: str, caption: str):
    tok = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    cid = os.environ.get("TELEGRAM_CHAT_ID", "")
    if not (tok and cid and path.exists()):
        return
    subprocess.run([
        "curl", "-sS", "-X", "POST",
        f"https://api.telegram.org/bot{tok}/sendAudio",
        "-F", f"chat_id={cid}",
        "-F", f"audio=@{path}",
        "-F", f"title={title}",
        "-F", "performer=Shajar Studio | RVC v2 (rahat.pth)",
        "-F", f"caption={caption}"
    ], check=False)

def main():
    print("=== 1. DOWNLOADING CLEAN DRY INPUT + RAHAT.PTH + INDEX ===", flush=True)
    IN_FLAC = WORK / "Us_Ke_Siwa_Clean_Dry_For_RVC.flac"
    run(["rclone", "copyto", "gdrive:YouTubeAuto_Scripts/qurban_qawwali_inputs/Us_Ke_Siwa_Clean_Dry_For_RVC.flac", str(IN_FLAC)])
    run(["ffmpeg", "-y", "-i", str(IN_FLAC), "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le", str(IN_WAV)])
    run(["rclone", "copyto", "gdrive:YouTubeAuto_Scripts/qurban_qawwali_inputs/rahat.pth", str(PTH)])
    run(["rclone", "copyto", "gdrive:YouTubeAuto_Scripts/qurban_qawwali_inputs/added_IVF1583_Flat_nprobe_1_rahat_v2.index", str(IDX)])

    print("=== 2. RUNNING RVC v2 (RMVPE, protect=0.38, index_rate=0.65) ===", flush=True)
    from rvc_python.infer import RVCInference
    rvc = RVCInference(device="cpu")
    rvc.load_model(str(PTH), version="v2", index_path=str(IDX))
    rvc.set_params(
        f0method="rmvpe",
        f0up_key=0,
        index_rate=0.65,
        filter_radius=3,
        resample_sr=48000,
        rms_mix_rate=0.25,
        protect=0.38,
    )
    rvc.infer_file(str(IN_WAV), str(RVC_OUT))
    if not RVC_OUT.exists() or RVC_OUT.stat().st_size < 10000:
        raise RuntimeError("RVC output missing or empty!")

    print("=== 3. MASTERING DRY & MEHFIL REVERB VERSIONS ===", flush=True)
    # Version 1: Pure Dry RVC output (-14 LUFS / -1.5 dBTP)
    run([
        "ffmpeg", "-y", "-i", str(RVC_OUT),
        "-ar", "48000", "-ac", "2",
        "-af", "highpass=f=75,loudnorm=I=-14:TP=-1.5:LRA=11",
        "-c:a", "libmp3lame", "-b:a", "320k", str(DRY_MP3)
    ])

    # Version 2: Subtle Studio Mehfil Hall Reverb (Spotify Pedalboard — zero metallic distortion)
    audio, sr = sf.read(str(RVC_OUT), always_2d=True)
    if audio.shape[1] == 1:
        audio = np.repeat(audio, 2, axis=1)
    audio = audio.T.astype(np.float32) # (channels, samples)
    board = Pedalboard([
        HighpassFilter(cutoff_frequency_hz=75.0),
        Compressor(threshold_db=-18.0, ratio=2.0, attack_ms=15.0, release_ms=150.0),
        Reverb(room_size=0.52, damping=0.68, wet_level=0.16, dry_level=0.88, width=0.82),
        Limiter(threshold_db=-1.5, release_ms=120.0),
    ])
    effected = board(audio, sr).T
    master_wav = WORK / "rvc_mehfil_master.wav"
    sf.write(str(master_wav), effected, sr, subtype="PCM_16")
    run([
        "ffmpeg", "-y", "-i", str(master_wav),
        "-ar", "48000", "-ac", "2",
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
        "-c:a", "libmp3lame", "-b:a", "320k", str(MASTER_MP3)
    ])

    print("=== 4. UPLOADING TO DRIVE & SENDING TO TELEGRAM ===", flush=True)
    for f in (DRY_MP3, MASTER_MP3):
        run(["rclone", "copyto", str(f), f"gdrive:YouTubeAuto_Scripts/Shared_Bridge_Outputs/{f.name}"])

    tg_audio(DRY_MP3, "Us Ke Siwa (rahat.pth Dry Studio)", "1/2 — Pure Dry RVC v2 (rahat.pth + index) bina reverb, bina music.")
    tg_audio(MASTER_MP3, "Us Ke Siwa (rahat.pth Mehfil Master)", "2/2 — RVC v2 (rahat.pth + index) + Halka Studio Mehfil Reverb (bina music).")
    print("ALL_DONE_OK", flush=True)

if __name__ == "__main__":
    main()

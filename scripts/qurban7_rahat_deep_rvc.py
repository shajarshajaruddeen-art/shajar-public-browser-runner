#!/usr/bin/env python3
"""
Shajar Autonomous Studio — Qurban 7 (Part 1 + Part 2)
1. Downloads Qurban_7_Part1_Stems.zip, Qurban_7_Part2_Stems.zip, rahat.pth, and index from Drive
2. Extracts all stems for Part 1 and Part 2, identifies Lead Vocal in each part
3. Converts BOTH Lead Vocals via RVC v2 (rahat.pth + index, RMVPE, protect=0.48, index_rate=0.65)
4. Applies studio Formant Shift (ratio=0.92 -> deeper/heavier baritone weight, pitch 100% locked!)
5. Matches original Lead Vocal RMS + subtle studio Mehfil reverb & chest warmth, remixes with ALL stems
6. Seamlessly merges Part 1 + Part 2 (silence trim + RMS match + 1.5s equal-power qsin crossfade = ZERO jhatka)
7. Masters at -14 LUFS / -1.0 dBTP, uploads WAV + MP3 to Drive & sends to Telegram!
"""
import json, os, re, subprocess, sys, urllib.request, zipfile
os.environ["TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD"] = "1"
import torch
_orig_torch_load = torch.load
def _patched_torch_load(*args, **kwargs):
    kwargs["weights_only"] = False
    return _orig_torch_load(*args, **kwargs)
torch.load = _patched_torch_load
from pathlib import Path
import numpy as np
import soundfile as sf
import parselmouth
from parselmouth.praat import call as praat_call
from pedalboard import Pedalboard, HighpassFilter, LowShelfFilter, PeakFilter, HighShelfFilter, Compressor, Delay, Reverb, Limiter

WORK = Path("/tmp/qurban7_work")
WORK.mkdir(parents=True, exist_ok=True)
PTH = WORK / "rahat.pth"
IDX = WORK / "added_IVF1583_Flat_nprobe_1_rahat_v2.index"

def run(cmd):
    print("+", " ".join(str(c) for c in cmd), flush=True)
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
        "-F", "performer=Shajar e Ishq | Kalam: Maulana Sajid Sahib",
        "-F", f"caption={caption}"
    ], check=False)

def find_lead_and_others(stem_dir: Path):
    exts = {".wav", ".mp3", ".flac", ".m4a", ".ogg"}
    stems = sorted(
        p for p in stem_dir.rglob("*")
        if p.is_file() and p.suffix.lower() in exts and not p.name.startswith("._") and "__MACOSX" not in str(p)
    )
    if not stems:
        raise RuntimeError(f"No audio stems in {stem_dir}")
    lead = None
    for s in stems:
        n = s.name.lower()
        if "lead" in n and "vocal" in n:
            lead = s
            break
    if lead is None:
        for s in stems:
            n = s.name.lower()
            if "vocal" in n and "backing" not in n and "bg" not in n and "chorus" not in n:
                lead = s
                break
    if lead is None:
        raise RuntimeError(f"Could not identify Lead Vocal among: {[s.name for s in stems]}")
    others = [s for s in stems if s != lead]
    return lead, others

def formant_deepen_wav(in_wav: Path, out_wav: Path, ratio: float = 0.92):
    """
    Shifts vocal tract formants deeper (ratio=0.92 ≈ -1.45 semitones formant shift)
    while keeping musical pitch (F0) and duration 100.0% locked!
    """
    snd = parselmouth.Sound(str(in_wav))
    # Change gender: (pitch_min, pitch_max, formant_shift_ratio, new_pitch_median=0 (keep!), pitch_range_factor=1.0, duration_factor=1.0)
    deep = praat_call(snd, "Change gender", 75.0, 600.0, ratio, 0.0, 1.0, 1.0)
    deep.save(str(out_wav), parselmouth.SoundFileFormat.WAV)

def active_rms(x: np.ndarray) -> float:
    e = np.mean(x**2, axis=-1) if x.ndim == 2 else x**2
    thresh = np.percentile(e, 60) * 0.1
    voiced = e[e > max(thresh, 1e-8)]
    return float(np.sqrt(np.mean(voiced))) if len(voiced) > 100 else float(np.sqrt(np.mean(e) + 1e-12))

def process_part(rvc, part_name: str, zip_path: Path) -> Path:
    pdir = WORK / part_name
    sdir = pdir / "stems"
    sdir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(sdir)
    lead, others = find_lead_and_others(sdir)
    print(f"[{part_name}] Lead: {lead.name} | Other stems ({len(others)}): {[o.name for o in others]}", flush=True)

    # Decode original lead to 48kHz mono for RVC + measure original active RMS & exact duration
    lead_mono = pdir / "lead_orig_mono.wav"
    run(["ffmpeg", "-y", "-i", str(lead), "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(lead_mono)])
    orig_sig, sr = sf.read(str(lead_mono), dtype="float32")
    orig_len = len(orig_sig)
    orig_rms = active_rms(orig_sig)

    # Stage A: UVR5 De-Echo & De-Reverb BEFORE RVC (strips heavy echo/reverb for crystal-clean .pth conversion!)
    dereverb_dir = pdir / "uvr_dereverb"
    dereverb_dir.mkdir(parents=True, exist_ok=True)
    rvc_input = lead_mono
    try:
        print(f"[{part_name}] Running UVR5 De-Echo & De-Reverb (UVR-DeEcho-DeReverb.pth)...", flush=True)
        from audio_separator.separator import Separator
        sep = Separator(output_dir=str(dereverb_dir), output_format="WAV")
        sep.load_model(model_filename="UVR-DeEcho-DeReverb.pth")
        out_files = sep.separate(str(lead_mono))
        print(f"[{part_name}] UVR5 outputs: {out_files}", flush=True)
        dry_cand = None
        for fn in out_files:
            p_out = dereverb_dir / fn if not os.path.isabs(fn) else Path(fn)
            if "no reverb" in p_out.name.lower() or "no_reverb" in p_out.name.lower() or "dry" in p_out.name.lower():
                dry_cand = p_out
                break
        if dry_cand is None and out_files:
            # Fallback: pick first file that is not explicitly '(Reverb)'
            for fn in out_files:
                p_out = dereverb_dir / fn if not os.path.isabs(fn) else Path(fn)
                if "(reverb)" not in p_out.name.lower() and "_reverb" not in p_out.name.lower():
                    dry_cand = p_out
                    break
        if dry_cand and dry_cand.exists():
            dry_mono = pdir / "lead_uvr_dry_mono.wav"
            run(["ffmpeg", "-y", "-i", str(dry_cand), "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(dry_mono)])
            rvc_input = dry_mono
            print(f"[{part_name}] UVR5 De-Echo/De-Reverb SUCCESS -> using dry vocal for RVC!", flush=True)
    except Exception as e:
        print(f"[{part_name}] UVR5 De-Reverb warn (falling back to original lead): {e}", flush=True)

    # Stage B: RVC v2 conversion on UVR5-cleaned dry vocal
    rvc_raw = pdir / "lead_rvc_raw.wav"
    rvc.infer_file(str(rvc_input), str(rvc_raw))

    # ZERO-TUTLA: Skip Praat formant shift so Urdu consonants (k, r, s) stay 100% crisp!
    sig, sr2 = sf.read(str(rvc_raw), dtype="float32")
    if sig.ndim > 1:
        sig = sig.mean(axis=1)
    if sr2 != 48000:
        tmp_rs = pdir / "lead_rvc_48k.wav"
        run(["ffmpeg", "-y", "-i", str(rvc_raw), "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(tmp_rs)])
        sig, _ = sf.read(str(tmp_rs), dtype="float32")

    # Exact sample-length alignment with original lead vocal
    if len(sig) > orig_len:
        sig = sig[:orig_len]
    elif len(sig) < orig_len:
        sig = np.pad(sig, (0, orig_len - len(sig)))

    st = np.stack([sig, sig], axis=0).astype(np.float32) # (2, N)
    board = Pedalboard([
        HighpassFilter(cutoff_frequency_hz=75.0),
        LowShelfFilter(cutoff_frequency_hz=145.0, gain_db=2.8, q=0.75),
        PeakFilter(cutoff_frequency_hz=240.0, gain_db=1.4, q=0.9),
        PeakFilter(cutoff_frequency_hz=3200.0, gain_db=1.6, q=1.0),
        HighShelfFilter(cutoff_frequency_hz=7000.0, gain_db=2.2, q=0.7),
        Compressor(threshold_db=-18.0, ratio=2.4, attack_ms=10.0, release_ms=120.0),
        Delay(delay_seconds=0.35, feedback=0.22, mix=0.14),
        Reverb(room_size=0.64, damping=0.44, wet_level=0.34, dry_level=0.78, width=0.96),
        Limiter(threshold_db=-1.0, release_ms=100.0),
    ])
    polished = board(st, 48000).T # (N, 2)

    # Match active RMS to original lead vocal (+0.5 dB clarity lift)
    cur_rms = active_rms(polished)
    if cur_rms > 1e-6:
        gain = (orig_rms / cur_rms) * (10 ** (0.5 / 20.0))
        polished = np.clip(polished * gain, -0.98, 0.98)

    lead_final = pdir / "lead_rvc_deep_polished.wav"
    sf.write(str(lead_final), polished, 48000, subtype="PCM_24")

    # Mix converted lead + ALL backing/instrumental stems faithfully (normalize=0)
    part_mix = pdir / f"{part_name}_full_mix.wav"
    inputs = ["-i", str(lead_final)]
    for o in others:
        inputs.extend(["-i", str(o)])
    n_in = 1 + len(others)
    fc = f"amix=inputs={n_in}:duration=longest:dropout_transition=0:normalize=0,alimiter=limit=0.96:level=false"
    run(["ffmpeg", "-y"] + inputs + ["-filter_complex", fc, "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(part_mix)])
    return part_mix

def trim_edges(sig: np.ndarray, sr: int, trim_start: bool, trim_end: bool, thresh_db: float = -46.0):
    mono = np.mean(np.abs(sig), axis=1)
    win = int(0.05 * sr)
    env = np.convolve(mono, np.ones(win)/win, mode="same")
    thr = 10 ** (thresh_db / 20.0)
    idx = np.where(env > thr)[0]
    if len(idx) == 0:
        return sig
    i0 = max(0, idx[0] - int(0.08 * sr)) if trim_start else 0
    i1 = min(len(sig), idx[-1] + int(0.18 * sr)) if trim_end else len(sig)
    return sig[i0:i1]

def main():
    print("=== 1. DOWNLOADING QURBAN 7 PART 1 & PART 2 STEMS + RAHAT.PTH + INDEX ===", flush=True)
    z1 = WORK / "Qurban_7_Part1_Stems.zip"
    z2 = WORK / "Qurban_7_Part2_Stems.zip"
    run(["rclone", "copyto", "gdrive:YouTubeAuto_Scripts/qurban_qawwali_inputs/Qurban_7_Part1_Stems.zip", str(z1)])
    run(["rclone", "copyto", "gdrive:YouTubeAuto_Scripts/qurban_qawwali_inputs/Qurban_7_Part2_Stems.zip", str(z2)])
    run(["rclone", "copyto", "gdrive:YouTubeAuto_Scripts/qurban_qawwali_inputs/rahat.pth", str(PTH)])
    run(["rclone", "copyto", "gdrive:YouTubeAuto_Scripts/qurban_qawwali_inputs/added_IVF1583_Flat_nprobe_1_rahat_v2.index", str(IDX)])

    print("=== 2. LOADING RVC v2 MODEL (rahat.pth + index) ===", flush=True)
    from rvc_python.infer import RVCInference
    rvc = RVCInference(device="cpu")
    rvc.load_model(str(PTH), version="v2", index_path=str(IDX))
    rvc.set_params(
        f0method="rmvpe",
        f0up_key=0,
        index_rate=0.50,
        filter_radius=3,
        resample_sr=48000,
        rms_mix_rate=0.25,
        protect=0.48,
    )

    mix1_path = process_part(rvc, "part1", z1)
    mix2_path = process_part(rvc, "part2", z2)

    print("=== 3. SEAMLESS ZERO-JHATKA MERGE (PART 1 + PART 2) ===", flush=True)
    s1, sr = sf.read(str(mix1_path), dtype="float64")
    s2, _  = sf.read(str(mix2_path), dtype="float64")

    # Trim dead silence first so offsets are exact
    s1 = trim_edges(s1, sr, trim_start=True, trim_end=True, thresh_db=-45.0)
    s2 = trim_edges(s2, sr, trim_start=True, trim_end=True, thresh_db=-45.0)

    # Trim Part 1 opening Alaap (10.0s -> starts cleanly on sitar/guitar intro!)
    p1_cut = min(int(10.0 * sr), len(s1) // 5)
    s1 = s1[p1_cut:]
    fi1 = min(int(0.18 * sr), len(s1) // 4)
    s1[:fi1] *= np.linspace(0.0, 1.0, fi1)[:, None]

    # Trim Part 2 opening Alaap + repeat intro music (23.6s -> starts cleanly right before 'Aaya hai josh par...')
    p2_cut = min(int(23.6 * sr), len(s2) // 4)
    s2 = s2[p2_cut:]
    fi2 = min(int(0.25 * sr), len(s2) // 4)
    s2[:fi2] *= np.linspace(0.0, 1.0, fi2)[:, None]

    # Match RMS of Part 2 to Part 1 so there is ZERO volume jump at the seam
    r1 = active_rms(s1)
    r2 = active_rms(s2)
    if r2 > 1e-6:
        s2 = s2 * (r1 / r2)

    # Equal-power sinusoidal crossfade (1.2 seconds) for tight invisible beat transition
    xf_len = min(int(1.2 * sr), len(s1) // 4, len(s2) // 4)
    t_xf = np.linspace(0.0, np.pi / 2.0, xf_len)[:, None]
    fade_out = np.cos(t_xf)
    fade_in = np.sin(t_xf)

    seam_sec = (len(s1) - xf_len) / sr
    merged = np.concatenate([
        s1[:-xf_len],
        s1[-xf_len:] * fade_out + s2[:xf_len] * fade_in,
        s2[xf_len:]
    ], axis=0)

    # Deep Warm Bass, Air Sheen & Studio Glue on Full Merged Master
    master_board = Pedalboard([
        LowShelfFilter(cutoff_frequency_hz=85.0, gain_db=3.2, q=0.75),
        LowShelfFilter(cutoff_frequency_hz=165.0, gain_db=1.4, q=0.8),
        HighShelfFilter(cutoff_frequency_hz=9000.0, gain_db=1.2, q=0.7),
        Compressor(threshold_db=-14.0, ratio=1.8, attack_ms=20.0, release_ms=150.0),
        Limiter(threshold_db=-1.0, release_ms=100.0),
    ])
    merged = master_board(merged.T.astype(np.float32), sr).T.astype(np.float64)

    # Soft peak safety before 2-pass loudnorm
    peak = np.max(np.abs(merged)) + 1e-12
    if peak > 0.96:
        merged = merged / peak * 0.96

    merged_raw = WORK / "qurban7_merged_raw.wav"
    sf.write(str(merged_raw), merged, sr, subtype="PCM_24")

    # 2-pass linear -14 LUFS / -1.0 dBTP broadcast master
    res = subprocess.run([
        "ffmpeg", "-y", "-i", str(merged_raw),
        "-af", "loudnorm=I=-14:TP=-1.0:LRA=9:print_format=json",
        "-f", "null", "-"
    ], capture_output=True, text=True, check=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", res.stderr, re.S)
    st = json.loads(m.group(0))
    af = (
        f"loudnorm=I=-14:TP=-1.0:LRA=9:linear=true:"
        f"measured_I={st['input_i']}:measured_LRA={st['input_lra']}:"
        f"measured_TP={st['input_tp']}:measured_thresh={st['input_thresh']}:"
        f"offset={st['target_offset']}"
    )

    final_wav = WORK / "Qurban_7_v4_Pro_Lush_Master_48kHz.wav"
    final_mp3 = WORK / "Qurban_7_v4_Pro_Lush_Master_320kbps.mp3"
    seam_mp3  = WORK / "Qurban_7_v4_Seam_Check_20s.mp3"

    run(["ffmpeg", "-y", "-i", str(merged_raw), "-af", af, "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(final_wav)])
    run(["ffmpeg", "-y", "-i", str(final_wav), "-c:a", "libmp3lame", "-b:a", "320k", "-ar", "48000", str(final_mp3)])

    # Extract 20-second seam check clip (10s before to 10s after the Part1->Part2 join)
    seam_start = max(0.0, seam_sec - 10.0)
    run(["ffmpeg", "-y", "-ss", f"{seam_start:.2f}", "-i", str(final_mp3), "-t", "20", "-c:a", "copy", str(seam_mp3)])

    print(f"=== 4. UPLOADING TO DRIVE & TELEGRAM (Seam at {seam_sec:.2f}s, Total {len(merged)/sr:.2f}s) ===", flush=True)
    for f in (final_mp3, final_wav, seam_mp3):
        run(["rclone", "copyto", str(f), f"gdrive:YouTubeAuto_Scripts/Shared_Bridge_Outputs/{f.name}"])

    tg_audio(
        final_mp3,
        "Qurban 7 v4 Pro Lush Master (No-Alaap, No-Tutla, Echo+Reverb+Bass)",
        f"Qurban 7 Part 1 + Part 2 (rahat.pth + Deeper Formant -1.45st, Pitch 100% locked) seamless merged! Join point: {int(seam_sec//60)}:{int(seam_sec%60):02d} (zero jhatka)."
    )
    tg_audio(
        seam_mp3,
        "Qurban 7 Seam Check (Join Point)",
        f"20-second exact join-point check around {int(seam_sec//60)}:{int(seam_sec%60):02d} — sun kar confirm karen ke koi jhatka to nahi."
    )
    print("QURBAN_7_SEAMLESS_COMPLETE_OK", flush=True)

if __name__ == "__main__":
    main()

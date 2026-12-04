"""錄音 → faster-whisper 本機轉逐字稿 → 建立會議筆記 .md"""

import argparse
import msvcrt
import os
import queue
import shutil
import subprocess
import sys
import time
import wave
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MEETINGS = ROOT / "meetings"
MODELS = ROOT / "models"
TEMPLATE = ROOT / "_template.md"

SAMPLE_RATE = 16000
PROMPT_ZH = "以下是繁體中文的會議記錄。"

# Windows 一般帳號不支援 symlink，HF 會改用複製檔案，警告訊息沒有意義
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")


def record(path: Path) -> None:
    """錄麥克風到 path（16kHz/16bit/單聲道），邊錄邊寫入檔案。Enter 停止、P 暫停。"""
    import sounddevice as sd

    q: queue.Queue[bytes] = queue.Queue()
    paused = False

    def on_audio(indata, frames, time_info, status):
        if not paused:
            q.put(bytes(indata))

    print(f"錄音中：{path.stem}   [Enter] 停止   [P] 暫停/繼續")
    elapsed = 0.0
    last = time.monotonic()
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        try:
            with sd.RawInputStream(samplerate=SAMPLE_RATE, channels=1, dtype="int16", callback=on_audio):
                while True:
                    while not q.empty():
                        wf.writeframes(q.get())
                    now = time.monotonic()
                    if not paused:
                        elapsed += now - last
                    last = now
                    if msvcrt.kbhit():
                        key = msvcrt.getwch()
                        if key == "\r":
                            break
                        if key.lower() == "p":
                            paused = not paused
                    state = "暫停" if paused else "錄音"
                    t = int(elapsed)
                    print(f"\r{state} {t // 3600:02d}:{t % 3600 // 60:02d}:{t % 60:02d}  ", end="", flush=True)
                    time.sleep(0.2)
        except KeyboardInterrupt:
            pass
        finally:
            # Ctrl+C 中斷也會把已錄的部分存下來
            while not q.empty():
                wf.writeframes(q.get())
            print()


def fmt_time(sec: float) -> str:
    s = int(sec)
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def transcribe(audio: Path, out: Path, model_name: str, lang: str) -> None:
    from faster_whisper import WhisperModel

    print(f"載入模型 {model_name}（第一次使用會先下載）...")
    MODELS.mkdir(exist_ok=True)
    model = WhisperModel(model_name, device="cpu", compute_type="int8", download_root=str(MODELS))
    segments, info = model.transcribe(
        str(audio),
        language=None if lang == "auto" else lang,
        initial_prompt=PROMPT_ZH if lang == "zh" else None,
        vad_filter=True,
    )
    print(f"轉逐字稿中，音檔長度 {fmt_time(info.duration)}（1 小時會議約需 10~30 分鐘）")
    with out.open("w", encoding="utf-8") as f:
        for seg in segments:
            line = f"[{fmt_time(seg.start)}] {seg.text.strip()}"
            print(line)
            f.write(line + "\n")
            f.flush()


def main() -> None:
    p = argparse.ArgumentParser(description="錄音並產生會議逐字稿")
    p.add_argument("-t", "--title", default="meeting", help="會議標題（用於檔名）")
    p.add_argument("-a", "--audio", type=Path, help="不錄音，直接轉現有的音檔（wav/mp3/m4a 皆可）")
    p.add_argument("-l", "--lang", default="zh", choices=["zh", "en", "auto"])
    p.add_argument("-m", "--model", default="large-v3-turbo", help="whisper 模型（預設 large-v3-turbo）")
    args = p.parse_args()

    now = datetime.now()
    folder = MEETINGS / now.strftime("%Y")
    folder.mkdir(parents=True, exist_ok=True)
    base = folder / f"{now:%Y-%m-%d}_{args.title}"
    if base.with_suffix(".md").exists():
        base = folder / f"{base.name}_{now:%H%M}"
    name = base.name

    if args.audio:
        if not args.audio.exists():
            sys.exit(f"找不到音檔：{args.audio}")
        audio = base.with_suffix(args.audio.suffix.lower())
        shutil.copyfile(args.audio, audio)
    else:
        audio = base.with_suffix(".wav")
        record(audio)
    print(f"音檔：{audio}")

    txt = base.with_suffix(".txt")
    transcribe(audio, txt, args.model, args.lang)

    md = base.with_suffix(".md")
    tpl = TEMPLATE.read_text(encoding="utf-8")
    tpl = tpl.replace("{{TITLE}}", args.title).replace("{{DATE}}", f"{now:%Y-%m-%d %H:%M}")
    tpl = tpl.replace("{{AUDIO}}", audio.name).replace("{{TRANSCRIPT}}", txt.name)
    md.write_text(tpl, encoding="utf-8")

    print()
    print(f"完成：{md}")
    print(f"在 Claude Code 說「整理會議 {name}」即可產生重點。")
    code = shutil.which("code")
    if code:
        subprocess.run([code, "-r", str(md)])

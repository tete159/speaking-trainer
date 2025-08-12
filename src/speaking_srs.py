import csv
from datetime import datetime
from pathlib import Path
import sys

# -------- Audio opcional --------
try:
    import sounddevice as sd
    import soundfile as sf
    HAVE_AUDIO = True
except Exception:
    HAVE_AUDIO = False

# -------- Rutas --------
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PROMPTS_CSV = DATA / "prompts.csv"
LOG_CSV = DATA / "sessions_log.csv"   # historial simple
RECORDINGS_DIR = DATA / "recordings"

# -------- Utilidades --------
def ensure_files():
    DATA.mkdir(parents=True, exist_ok=True)
    RECORDINGS_DIR.mkdir(parents=True, exist_ok=True)
    if not PROMPTS_CSV.exists():
        print(f"❌ No existe {PROMPTS_CSV}. Creá el CSV de prompts antes de correr.")
        sys.exit(1)
    if not LOG_CSV.exists():
        with LOG_CSV.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["timestamp", "prompt_id", "prompt", "filepath", "self_rate"])  # f/m/d

def read_prompts():
    rows = []
    with PROMPTS_CSV.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append(r)
    if not rows:
        print("⚠️ prompts.csv está vacío.")
        sys.exit(1)
    return rows

def slugify(text: str) -> str:
    return "".join(ch.lower() if ch.isalnum() else "-" for ch in text).strip("-")

def choose_prompt(prompts):
    # v1: elige secuencial o por número, sencillo.
    print("\n📋 PROMPTS DISPONIBLES:")
    for r in prompts:
        print(f" {r['id']}. {r['prompt']}")
    sel = input("\nElegí un prompt por número (Enter = 1): ").strip()
    if not sel:
        sel = "1"
    try:
        pid = sel
        prompt = next(p for p in prompts if p["id"] == pid)
    except StopIteration:
        print("❌ ID inválido.")
        sys.exit(1)
    return prompt

def record_answer(wav_path: Path, seconds: int = 30):
    if not HAVE_AUDIO:
        print("❌ Audio no disponible. Instalá dependencias:\n  pip install sounddevice soundfile")
        sys.exit(1)
    fs = 44100
    print(f"🎙️ Grabando {seconds}s... (hablá con naturalidad, Enter NO corta la grabación)")
    audio = sd.rec(int(seconds * fs), samplerate=fs, channels=1)
    sd.wait()
    sf.write(str(wav_path), audio, fs)
    print(f"✅ Guardado: {wav_path.name}")

def play_audio(wav_path: Path):
    if not HAVE_AUDIO:
        print("❌ Reproducción no disponible. Instalá dependencias:\n  pip install sounddevice soundfile")
        return
    audio, fs = sf.read(str(wav_path))
    print(f"▶️ Reproduciendo: {wav_path.name}")
    sd.play(audio, fs)
    sd.wait()

def append_log(prompt_id: str, prompt: str, wav_path: Path, self_rate: str):
    with LOG_CSV.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            datetime.now().isoformat(timespec="seconds"),
            prompt_id,
            prompt,
            str(wav_path),
            self_rate
        ])

def main():
    print("\n🗣️  SPEAKING TRAINER — v1")
    ensure_files()
    prompts = read_prompts()
    p = choose_prompt(prompts)

    # carpeta por prompt
    folder = RECORDINGS_DIR / f"{p['id']}-{slugify(p['prompt'][:40])}"
    folder.mkdir(parents=True, exist_ok=True)

    # nombre de archivo
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    wav_path = folder / f"{ts}.wav"

    # mostrar prompt y contar
    print("\n======================")
    print(f"❓ PROMPT [{p['id']}]: {p['prompt']}")
    print("======================\n")

    # duracion configurable
    dur_str = input("⏺️ ¿Cuántos segundos querés grabar? (default 30): ").strip()
    try:
        seconds = int(dur_str) if dur_str else 30
    except ValueError:
        seconds = 30

    record_answer(wav_path, seconds=seconds)

    # v1: reproducir la ÚLTIMA grabación (la que hiciste recién)
    play_now = input("▶️ ¿Reproducir la última grabación? (s/N): ").strip().lower()
    if play_now == "s":
        play_audio(wav_path)

    # autoevaluación simple
    rate = input("📝 ¿Cómo te fue? (f=fácil, m=medio, d=difícil): ").strip().lower()
    if rate not in ("f", "m", "d"):
        rate = "m"  # default
    append_log(p["id"], p["prompt"], wav_path, rate)

    print("\n✅ Sesión registrada en sessions_log.csv")
    print("¡Listo! (Próximo paso v2: comparación con intento anterior + SRS)")

if __name__ == "__main__":
    main()

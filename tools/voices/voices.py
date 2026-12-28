"""The chosen voices for Mira (mira-5) and Cael (cael-1). Qwen3-TTS, Apache-2.0, CPU, needs sox.

  pip install -r tools/voices/requirements.txt   (CPU torch: --extra-index-url https://download.pytorch.org/whl/cpu)
  python tools/voices/voices.py design           remake the two reference takes into the current folder
  python tools/voices/voices.py say mira "A new line." out.wav

New lines are cloned from art-source/voices/<who>-reference.wav so they stay the same voice.
VoiceDesign makes a new voice for new text, even with the same seed: never use it for new lines.
"""
import sys
from pathlib import Path

import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

REFS = Path(__file__).resolve().parents[2] / "art-source" / "voices"
DESIGN = ("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", "5ecdb67327fd37bb2e042aab12ff7391903235d3")
BASE = ("Qwen/Qwen3-TTS-12Hz-1.7B-Base", "fd4b254389122332181a7c3db7f27e918eec64e3")

VOICES = {
    "mira": {
        "seed": 11,
        "text": "She asked me to come with her, and I said, in a minute. I am not saying that to anyone again.",
        "instruct": "A mature adult British woman, clearly not a child or teenager. About thirty-five. Calm, velvety mezzo-low voice with gentle warmth, measured and composed like a thoughtful healer; soft sorrow, then firm and sure at the end.",
    },
    "cael": {
        "seed": 7,
        "text": "I wrote down the time. That's what I did. She was walking into it, and I wrote down the time.",
        "instruct": "A young man in his mid twenties, dry, quick baritone with a British accent. He is ashamed and trying to sound matter-of-fact; the voice tightens and cracks slightly on the last phrase. Quiet, natural film acting.",
    },
}


def load(model):
    torch.set_num_threads(4)  # the thread count the takes were made with
    return Qwen3TTSModel.from_pretrained(model[0], revision=model[1], device_map="cpu", dtype=torch.float32)


def main(args):
    if args == ["design"]:
        m = load(DESIGN)
        for who, v in VOICES.items():
            torch.manual_seed(v["seed"])
            wavs, rate = m.generate_voice_design(text=v["text"], language="English", instruct=v["instruct"])
            sf.write(f"{who}-reference.wav", wavs[0], rate)
    elif len(args) == 4 and args[0] == "say" and args[1] in VOICES:
        _, who, line, out = args
        torch.manual_seed(VOICES[who]["seed"])
        wavs, rate = load(BASE).generate_voice_clone(
            text=line, language="English", ref_audio=str(REFS / f"{who}-reference.wav"), ref_text=VOICES[who]["text"])
        sf.write(out, wavs[0], rate)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])

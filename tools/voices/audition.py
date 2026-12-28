"""Voice audition takes with Qwen3-TTS VoiceDesign (Apache-2.0). pip install qwen-tts soundfile; needs sox.
Runs on CPU in about a minute a line. Writes WAV files to the current folder."""
import time, soundfile as sf, torch
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(4)
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map="cpu", dtype=torch.float32)
MIRA = "She asked me to come with her, and I said, in a minute. I am not saying that to anyone again."
CAEL = "I wrote down the time. That's what I did. She was walking into it, and I wrote down the time."
jobs = {
 "mira1": (MIRA, "A young woman in her early twenties, soft, warm, low-pitched voice with a gentle British accent. She is holding back tears, speaks slowly and quietly, with a pause before 'in a minute', then firm and resolved on the last sentence."),
 "mira2": (MIRA, "A young British woman, light clear voice, a little breathy. Grief kept under control: her voice wavers and nearly breaks, intimate, close to the microphone, natural film acting, not theatrical."),
 "cael1": (CAEL, "A young man in his mid twenties, dry, quick baritone with a British accent. He is ashamed and trying to sound matter-of-fact; the voice tightens and cracks slightly on the last phrase. Quiet, natural film acting."),
 "cael2": (CAEL, "A young British man, soft tenor, clipped and precise, bitter with himself. Speaks low and fast at first, then slows down, barely audible and hollow at the end. Not theatrical."),
}
for k,(t,i) in jobs.items():
    torch.manual_seed(7)
    s=time.time()
    w,sr = m.generate_voice_design(text=t, language="English", instruct=i)
    sf.write(f"{k}.wav", w[0], sr)
    print(k, len(w[0])/sr, "s audio in", time.time()-s, flush=True)

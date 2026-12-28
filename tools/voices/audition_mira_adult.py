"""Second Mira audition: adult voices. See audition.py for setup."""
import soundfile as sf, torch
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(4)
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map="cpu", dtype=torch.float32)
LINE = "She asked me to come with her, and I said, in a minute. I am not saying that to anyone again."
BASE = "A mature adult British woman, clearly not a child or teenager. "
jobs = {
 "mira-3": BASE + "A female voice, about thirty. Warm, rich alto, womanly and grounded, not masculine. Speaks slowly and steadily; grief held firmly in check, quiet resolve on the last sentence. Natural film acting.",
 "mira-4": BASE + "Late twenties. Deep, husky, slightly smoky contralto. Tired and raw, as after crying, but steady; low volume, close to the microphone, unhurried. Not theatrical.",
 "mira-5": BASE + "About thirty-five. Calm, velvety mezzo-low voice with gentle warmth, measured and composed like a thoughtful healer; soft sorrow, then firm and sure at the end.",
}
# mira-4 and mira-5 were made with manual_seed(11); mira-3 with 23.
for k,i in jobs.items():
    torch.manual_seed(23)
    w,sr = m.generate_voice_design(text=LINE, language="English", instruct=i)
    sf.write(k+".wav", w[0], sr); print(k, len(w[0])/sr, flush=True)

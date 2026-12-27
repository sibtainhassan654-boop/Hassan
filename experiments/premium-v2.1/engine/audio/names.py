"""Place names spoken in their own language by the same narrator, to be joined to the end of an English sentence.
python names.py <out dir> <language> "<id>=<short sentence in that language, the name at the end>" ...
Three takes each; phonemes.py then shows which one is right."""
import sys, numpy as np, soundfile as sf, torch, librosa
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(4); out, lang = sys.argv[1:3]
M = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice', device_map='cpu', dtype=torch.bfloat16)
for q in list(M.model.parameters()) + list(M.model.buffers()): q.data = q.data.clone()
for x in sys.argv[3:]:
    k, t = x.split('=')
    for n in range(3):
        torch.manual_seed(20 + n); w, sr = M.generate_custom_voice(text=t, language=lang, speaker='ryan', instruct='Sprich ruhig, warm und deutlich, wie ein Erzähler.', max_new_tokens=int(12.5 * (len(t) / 6 + 4)))
        y = librosa.effects.trim(np.asarray(w[0], np.float32), top_db=40)[0]; sf.write(f'{out}/{k}.{n}.wav', y, sr); print(k, n, round(len(y) / sr, 2), flush=True)

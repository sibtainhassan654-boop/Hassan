"""Original instrumental score with ACE-Step 1.5 XL turbo (MIT), on the processor.
python music.py <model dir> <out dir> <seconds> <bpm> <name:seed,...> "<description>" [key]"""
import sys, time, numpy as np, soundfile as sf, torch
from diffusers import AceStepPipeline
model, out, sec, bpm, seed, prompt = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), sys.argv[5], sys.argv[6]
torch.set_num_threads(4); t = time.time()
p = AceStepPipeline.from_pretrained(model, torch_dtype=torch.bfloat16)
for part in p.components.values():
    if isinstance(part, torch.nn.Module):
        for q in list(part.parameters()) + list(part.buffers()): q.data = q.data.clone()
p.vae.to(torch.float32); dec = p.vae.decode
print('loaded', round(time.time() - t), flush=True)
todo = [o.split(':') for o in seed.split(',')]; lat = {}  # several takes from one description: "a:11,b:12"
for name, sd in todo:
    lat[name] = p(prompt=prompt, lyrics='[Instrumental]', audio_duration=sec, bpm=bpm, keyscale=sys.argv[7] if len(sys.argv) > 7 else 'D major', timesignature='4', num_inference_steps=8, generator=torch.Generator().manual_seed(int(sd)), output_type='latent').audios
    torch.save(lat[name], f'{out}/{name}.pt'); print('composed', name, tuple(lat[name].shape), round(time.time() - t), 's', flush=True)
vae = p.vae; del p; import gc; gc.collect()  # the sound decoder needs the room
hop = 25  # latent frames per second
for name, z in lat.items():
    if z.shape[1] < z.shape[2] or z.shape[1] == 64: pass
    else: z = z.transpose(1, 2)
    n, w, o = z.shape[-1], 10 * hop, hop; parts = []
    with torch.no_grad():
        for b in range(0, n, w):  # ten seconds at a time, one second of overlap on each side
            lo, hi = max(0, b - o), min(n, b + w + o); y = dec(z[..., lo:hi].float()).sample[0]; k = y.shape[-1] // (hi - lo)
            parts.append(y[:, (b - lo) * k:(min(n, b + w) - lo) * k])
    a = torch.cat(parts, -1).float().numpy().T; a = a / max(1e-6, abs(a).max()) * .9
    sf.write(f'{out}/{name}.wav', a, 48000); print('done', name, a.shape, round(time.time() - t), 's', flush=True)

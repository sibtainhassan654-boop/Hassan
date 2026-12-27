"""Stationwalk Cinematic Grade: the house look as a 3D LUT (.cube), plus a per-shot match that runs before it.

Match: brings every source to the same exposure and white balance.
Look:  deep but open shadows with a hint of navy, warm highlights, calm saturation, soft film shoulder.
"""
import numpy as np

SIZE = 33
LUMA = np.array([.2126, .7152, .0722])

def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def look(rgb):
    """rgb float 0..1 (display values), any shape (..., 3)"""
    x = np.clip(rgb, 0, 1).astype(np.float64)
    y = (x @ LUMA)[..., None]
    # contrast: gentle S around middle grey, black lifted a little, highlights rolled off
    s = y + .12 * (y - .40) * (1 - np.abs(2 * y - 1) ** 1.5)
    s = .024 + s * .962
    x = x * (np.maximum(s, 1e-4) / np.maximum(y, 1e-4))
    y = (x @ LUMA)[..., None]
    # split tone: navy in the shadows, gold in the highlights, skin and stone left alone
    sh, hi = 1 - smooth(y, .02, .42), smooth(y, .45, .95)
    x = x + sh * np.array([-.008, -.001, .016]) + hi * np.array([.028, .010, -.024])
    # saturation: overall a touch down, strong blues and greens calmed more than warm stone
    y = (x @ LUMA)[..., None]; c = x - y
    blue = smooth(x[..., 2:3] - x[..., 0:1], .05, .45); green = smooth(x[..., 1:2] - np.maximum(x[..., 0:1], x[..., 2:3]), .02, .25)
    warm = smooth(x[..., 0:1] - x[..., 2:3], .04, .35)
    x = y + c * (.94 - .16 * blue - .28 * green + .10 * warm)
    return np.clip(x, 0, 1)

def write_cube(path):
    g = np.linspace(0, 1, SIZE)
    b, gg, r = np.meshgrid(g, g, g, indexing='ij')
    out = look(np.stack([r, gg, b], -1)).reshape(-1, 3)
    with open(path, 'w') as f:
        f.write(f'TITLE "Stationwalk Cinematic Grade"\nLUT_3D_SIZE {SIZE}\n')
        f.writelines('%.6f %.6f %.6f\n' % tuple(v) for v in out)

def match_params(frame, exposure=.43, strength=.75, sat=1.0):
    """Gain per channel and gamma that bring a frame (rgb 0..1) to the house exposure. Sky and lamps are ignored."""
    p = frame.reshape(-1, 3); y = p @ LUMA
    mid = p[(y > np.quantile(y, .15)) & (y < np.quantile(y, .85))]
    # white balance: pull the middle tones half way to neutral
    m = mid.mean(0); wb = 1 + (m.mean() / np.maximum(m, .02) - 1) * .45 * strength
    lo, hi = np.quantile(y, .01), np.quantile(y, .985)
    gain = np.clip((.93 / max(hi, .2)) ** strength, .9, 1.55)
    med = np.clip((np.median(y) - lo) * gain, .03, .95)
    gamma = np.clip(np.log(exposure) / np.log(med), .62, 1.25) ** strength
    return dict(wb=np.clip(wb, .88, 1.14).tolist(), black=float(lo * .75), gain=float(gain), gamma=float(gamma), sat=sat)

def apply_match(x, p):
    x = np.clip((x - p['black']) * p['gain'] * np.array(p['wb'], np.float32), 0, 1) ** p['gamma']
    if p.get('sat', 1) != 1:
        y = (x @ LUMA)[..., None]; x = np.clip(y + (x - y) * p['sat'], 0, 1)
    return x

if __name__ == '__main__':
    import sys; write_cube(sys.argv[1])

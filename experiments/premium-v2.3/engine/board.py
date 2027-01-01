"""Makes a wide photo of a nameboard tall enough for the phone: the whole sign stays readable, above and below its own colours go on.
python engine/board.py <photo.jpg> <out.jpg> <left 0-1> <right 0-1>"""
import sys, cv2, numpy as np
im = cv2.imread(sys.argv[1]); h, w = im.shape[:2]; c = im[:, int(w * float(sys.argv[3])):int(w * float(sys.argv[4]))]; W = c.shape[1]; H = int(W * 16 / 9); t = (H - h) // 2; n = int(h * .1)
top = np.repeat(c[:n].mean(0, keepdims=True), t + n, 0).astype(np.float32); bot = np.repeat(c[-n:].mean(0, keepdims=True), H - h - t + n, 0).astype(np.float32)
s = np.zeros((H, W, 3), np.float32); s[:t + n] = top; s[H - bot.shape[0]:] = bot; s[t + n:H - bot.shape[0]] = c[n:n + H - bot.shape[0] - t - n]; s = cv2.resize(cv2.GaussianBlur(cv2.resize(s, (W // 8, H // 8), interpolation=cv2.INTER_AREA), (0, 0), 7), (W, H))
b = np.zeros_like(s); b[t:t + h] = c; y = np.arange(H); e = h * .17; m = np.clip(np.minimum((y - t) / e, (t + h - y) / e), 0, 1); m = (m * m * (3 - 2 * m))[:, None, None]; d = np.clip(1 - .5 * np.maximum(0, np.maximum(t - y, y - t - h)) / t, 0, 1)[:, None, None]
cv2.imwrite(sys.argv[2], cv2.resize((b * m + s * (1 - m)) * d, (2160, 3840), interpolation=cv2.INTER_AREA).astype(np.uint8), [1, 93])

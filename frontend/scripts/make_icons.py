"""Draw the BB Schedule icons with Pillow: a white planner page with two gold binder rings,
a plum header band and a 3x2 grid of pastel subject blocks, on a plum gradient.

Run from frontend/:  npm run icons   (writes public/icons/*.png)
"""

from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "public" / "icons"
TOP = (116, 66, 174)
BOTTOM = (55, 23, 84)
PLUM = (91, 42, 134)
GOLD = (249, 198, 35)
CELLS = [(249, 168, 212), (125, 211, 252), (190, 242, 100), (196, 181, 253), (253, 224, 71), (110, 231, 183)]


def gradient(s):
	img = Image.new("RGB", (1, 64))
	for y in range(64):
		t = y / 63
		img.putpixel((0, y), tuple(round(a + (b - a) * t) for a, b in zip(TOP, BOTTOM)))
	return img.resize((s, s), Image.BICUBIC)


def draw(size, padding=0.2, rounded=True, detail=True):
	k = 4
	s = size * k
	img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
	mask = Image.new("L", (s, s), 0)
	if rounded:
		ImageDraw.Draw(mask).rounded_rectangle((0, 0, s - 1, s - 1), radius=int(s * 0.22), fill=255)
	else:
		mask.paste(255, (0, 0, s, s))
	img.paste(gradient(s), (0, 0), mask)
	d = ImageDraw.Draw(img)
	pad = s * padding
	x0, y0, x1, y1 = pad, pad + s * 0.04, s - pad, s - pad + s * 0.02
	r = s * 0.06
	d.rounded_rectangle((x0, y0, x1, y1), radius=r, fill=(255, 255, 255))
	head = (y1 - y0) * 0.24
	d.rounded_rectangle((x0, y0, x1, y0 + head), radius=r, fill=GOLD if not detail else PLUM)
	d.rectangle((x0, y0 + head - r, x1, y0 + head), fill=GOLD if not detail else PLUM)
	# binder rings
	ring_w = (x1 - x0) * 0.07
	for cx in (x0 + (x1 - x0) * 0.3, x0 + (x1 - x0) * 0.7):
		d.rounded_rectangle((cx - ring_w / 2, y0 - s * 0.05, cx + ring_w / 2, y0 + head * 0.55), radius=ring_w / 2, fill=GOLD)
	if detail:
		gx0, gy0 = x0 + (x1 - x0) * 0.1, y0 + head + (y1 - y0) * 0.09
		gw, gh = (x1 - x0) * 0.8, (y1 - y0 - head) * 0.72
		gap = gw * 0.06
		cw, ch = (gw - 2 * gap) / 3, (gh - gap) / 2
		for i, c in enumerate(CELLS):
			cx, cy = gx0 + (i % 3) * (cw + gap), gy0 + (i // 3) * (ch + gap)
			d.rounded_rectangle((cx, cy, cx + cw, cy + ch), radius=cw * 0.18, fill=c)
		# today's tick on the first cell
		cx, cy = gx0, gy0
		d.line([(cx + cw * 0.25, cy + ch * 0.52), (cx + cw * 0.44, cy + ch * 0.72), (cx + cw * 0.78, cy + ch * 0.3)], fill=PLUM, width=int(cw * 0.13), joint="curve")
	return img.resize((size, size), Image.LANCZOS)


def main():
	OUT.mkdir(parents=True, exist_ok=True)
	draw(32, padding=0.12, detail=False).save(OUT / "favicon-32.png")
	draw(192).save(OUT / "icon-192.png")
	draw(512).save(OUT / "icon-512.png")
	draw(512, padding=0.27, rounded=False).save(OUT / "maskable-512.png")
	draw(180, rounded=False).convert("RGB").save(OUT / "apple-touch-icon.png")
	print(f"icons written to {OUT}")


if __name__ == "__main__":
	main()

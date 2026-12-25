"""Puts all pictures of a folder on one sheet, so that ten renders cost one look.

python contact_sheet.py FOLDER SHEET.jpg [columns] [width of one picture]     (needs Pillow)
"""
import os
import sys

from PIL import Image, ImageDraw

folder, out = sys.argv[1:3]
columns = int(sys.argv[3]) if len(sys.argv) > 3 else 3
width = int(sys.argv[4]) if len(sys.argv) > 4 else 700
names = sorted(n for n in os.listdir(folder) if n.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')))
if not names:
    sys.exit(f'no pictures in {folder}')
pictures = []
for n in names:
    with Image.open(os.path.join(folder, n)) as im:
        im = im.convert('RGB')
        pictures.append(im.resize((width, max(1, round(im.height * width / im.width)))))
rows = [pictures[i:i + columns] for i in range(0, len(pictures), columns)]
sheet = Image.new('RGB', (width * columns, sum(max(p.height for p in r) for r in rows)))
draw = ImageDraw.Draw(sheet)
y = k = 0
for r in rows:
    for i, p in enumerate(r):
        sheet.paste(p, (i * width, y))
        draw.rectangle((i * width, y, i * width + 7 * len(names[k]) + 8, y + 16), fill=(0, 0, 0))
        draw.text((i * width + 4, y + 2), names[k], fill=(255, 255, 255))
        k += 1
    y += max(p.height for p in r)
sheet.save(out, quality=88)
print(out, sheet.size, len(names), 'pictures')

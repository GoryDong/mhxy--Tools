"""用 Pillow 生成 assets/icon.ico（金币徽标，多尺寸，Windows 标准格式）"""

from pathlib import Path

from PIL import Image, ImageDraw

S = 256
OUT = Path(__file__).resolve().parents[1] / "assets" / "icon.ico"

img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)

# 深色圆角背景
d.rounded_rectangle([0, 0, S - 1, S - 1], radius=52,
                    fill=(23, 24, 29, 255), outline=(42, 45, 53, 255), width=6)

# 金币（外环 + 主体）
cx, cy, r = S // 2, S // 2, 88
d.ellipse([cx - r, cy - r, cx + r, cy + r],
          fill=(255, 207, 77, 255), outline=(232, 185, 60, 255), width=14)

# 方孔（古钱币样式）
hole = 46
d.rectangle([cx - hole // 2, cy - hole // 2, cx + hole // 2, cy + hole // 2],
            fill=(23, 24, 29, 255))

img.save(OUT, sizes=[(16, 16), (24, 24), (32, 32), (48, 48),
                     (64, 64), (128, 128), (256, 256)])
print("Icon written:", OUT)

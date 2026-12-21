#!/usr/bin/env python3
from PIL import Image, ImageDraw, ImageFont

img = Image.new("RGBA", (640, 160), (255, 255, 255, 0))
draw = ImageDraw.Draw(img)
draw.ellipse((16, 16, 144, 144), fill=(10, 22, 40, 255))
draw.ellipse((42, 46, 70, 74), fill=(77, 166, 255, 255))
draw.ellipse((96, 40, 120, 64), fill=(125, 211, 252, 255))
draw.ellipse((50, 96, 78, 124), fill=(56, 189, 248, 255))
draw.ellipse((92, 90, 124, 122), fill=(77, 166, 255, 255))
draw.line((56, 60, 108, 52), fill=(147, 197, 253, 255), width=3)
draw.line((56, 60, 64, 110), fill=(147, 197, 253, 255), width=3)
draw.line((108, 52, 108, 106), fill=(147, 197, 253, 255), width=3)
draw.line((64, 110, 108, 106), fill=(147, 197, 253, 255), width=3)

title = ImageFont.truetype("/usr/share/fonts/truetype/macos/Inter-Bold.ttf", 52)
sub = ImageFont.truetype("/usr/share/fonts/truetype/macos/Inter-SemiBold.ttf", 16)
draw.text((168, 38), "PepTide Pro", font=title, fill=(15, 39, 68, 255))
draw.text((170, 100), "GLOBAL B2B PEPTIDE SUPPLY", font=sub, fill=(77, 166, 255, 255))
img.save("/workspace/public/logo.png", "PNG")
print("wrote public/logo.png")

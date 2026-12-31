#!/usr/bin/env python3
"""
Create a simple .ico icon for the executable
Run: python create_icon.py
"""

from PIL import Image, ImageDraw
import os

def create_icon():
    # Create a 256x256 base image
    size = 256
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Background - slime green gradient circle
    center = size // 2
    radius = size // 2 - 10

    # Draw slime body (green circle)
    for r in range(radius, 0, -2):
        alpha = int(255 * (r / radius) * 0.9)
        color = (76, 175, 80, alpha)  # Material Green
        draw.ellipse([center - r, center - r, center + r, center + r], fill=color)

    # Draw slime face - two eyes
    eye_y = center - 30
    eye_offset = 45
    eye_radius = 20

    # Left eye
    draw.ellipse([center - eye_offset - eye_radius, eye_y - eye_radius,
                  center - eye_offset + eye_radius, eye_y + eye_radius],
                 fill=(255, 255, 255, 255))
    draw.ellipse([center - eye_offset - 8, eye_y - 8,
                  center - eye_offset + 8, eye_y + 8],
                 fill=(33, 33, 33, 255))

    # Right eye
    draw.ellipse([center + eye_offset - eye_radius, eye_y - eye_radius,
                  center + eye_offset + eye_radius, eye_y + eye_radius],
                 fill=(255, 255, 255, 255))
    draw.ellipse([center + eye_offset - 8, eye_y - 8,
                  center + eye_offset + 8, eye_y + 8],
                 fill=(33, 33, 33, 255))

    # Smile
    smile_y = center + 40
    draw.arc([center - 50, smile_y - 20, center + 50, smile_y + 30],
             start=0, end=180, fill=(33, 33, 33, 255), width=6)

    # Small antenna on top
    draw.ellipse([center - 8, center - radius - 20, center + 8, center - radius + 5],
                 fill=(76, 175, 80, 255))
    draw.ellipse([center - 4, center - radius - 28, center + 4, center - radius - 18],
                 fill=(255, 200, 100, 255))

    # Save as .ico with multiple sizes
    icon_sizes = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    img.save('icon.ico', format='ICO', sizes=icon_sizes)
    print("✅ icon.ico creado con tamaños:", icon_sizes)

if __name__ == "__main__":
    try:
        create_icon()
    except ImportError:
        print("❌ Pillow no instalado. Ejecuta: pip install pillow")
    except Exception as e:
        print(f"❌ Error: {e}")
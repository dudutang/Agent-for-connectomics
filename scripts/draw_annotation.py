import sys
from PIL import Image, ImageDraw

def draw_circle(input_path, output_path, center_x, center_y, radius, outline="red", width=5):
    """
    Utility script to draw a clear circle on an image, used for 
    annotating cell bodies (somata) or false merge cut locations.
    """
    try:
        img = Image.open(input_path).convert("RGBA")
        overlay = Image.new('RGBA', img.sizes if hasattr(img, 'sizes') else img.size, (255, 255, 255, 0))
        draw = ImageDraw.Draw(overlay)
        left = center_x - radius
        top = center_y - radius
        right = center_x + radius
        bottom = center_y + radius
        draw.ellipse([left, top, right, bottom], outline=outline, width=width)
        
        out = Image.alpha_composite(img, overlay)
        out.save(output_path, "PNG")
        print(f"Successfully modified: {output_path}")
    except Exception as e:
        print(f"Error processing {input_path}: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 6:
        print("Usage: python draw_annotation.py <input.png> <output.png> <x> <y> <radius>")
        sys.exit(1)
        
    draw_circle(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]))

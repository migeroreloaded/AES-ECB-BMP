import os, sys, math, random, struct
from collections import Counter
from PIL import Image
from Crypto.Cipher import AES


def read_file(path):
    with open(path, 'rb') as f:
        return f.read()

def decrypt_aes_ecb(data, key_bytes):
    """Decrypt data using AES-ECB mode (if key is provided)."""
    cipher = AES.new(key_bytes, AES.MODE_ECB)
    return cipher.decrypt(data)

def split_blocks(data, block_size=16):
    """Split binary data into 16-byte blocks."""
    return [data[i:i+block_size] for i in range(0, len(data), block_size)]

def make_random_palette(size=256, seed=0):
    """Generate a deterministic random RGB palette of N colors."""
    random.seed(seed)
    return [(random.randint(0,255), random.randint(0,255), random.randint(0,255)) for _ in range(size)]

def make_visualization(blocks, palette, outpath, width_blocks=128):
    """Create a visualization image using a palette-mapped color system."""
    unique_blocks = list(dict.fromkeys(blocks))
    block_to_idx = {blk: i % len(palette) for i, blk in enumerate(unique_blocks)}

    num_blocks = len(blocks)
    height = math.ceil(num_blocks / width_blocks)
    img = Image.new('RGB', (width_blocks, height))
    px = img.load()

    for i, blk in enumerate(blocks):
        x = i % width_blocks
        y = i // width_blocks
        color = palette[block_to_idx[blk]]
        px[x, y] = color

    img.save(outpath)
    return outpath

def auto_detect_width(blocks, min_w=32, max_w=1024, step=1):
    """Detect width with strongest vertical continuity (ECB pattern alignment)."""
    uniq = {}
    ids = []
    for b in blocks:
        if b not in uniq:
            uniq[b] = len(uniq)
        ids.append(uniq[b])

    num_blocks = len(ids)
    results = []
    for w in range(min_w, min(max_w, num_blocks)+1, step):
        h = math.ceil(num_blocks / w)
        matches = total = 0
        for y in range(h-1):
            for x in range(w):
                i1 = y*w + x
                i2 = (y+1)*w + x
                if i2 >= num_blocks: break
                total += 1
                if ids[i1] == ids[i2]:
                    matches += 1
        ratio = matches / (total + 1e-9)
        results.append((ratio, w))
    results.sort(reverse=True)
    return results

def reconstruct_bmp_from_bytes(data, width_px, bpp=24, out_bmp='reconstructed.bmp', out_preview='reconstructed_preview.png'):
    """Try to rebuild a BMP structure from raw bytes."""
    bytes_per_pixel = bpp // 8
    bytes_per_row = width_px * bytes_per_pixel
    row_size_padded = bytes_per_row + (4 - bytes_per_row % 4) if bytes_per_row % 4 != 0 else bytes_per_row

    height = math.ceil(len(data) / row_size_padded)
    pixel_array_size = row_size_padded * height
    file_size = 54 + pixel_array_size

    # File + DIB headers
    file_header = b'BM' + struct.pack('<IHHI', file_size, 0, 0, 54)
    dib = struct.pack('<IIIHHIIIIII',
                      40, width_px, height, 1, bpp, 0,
                      pixel_array_size, 2835, 2835, 0, 0)

    # Pad or trim
    if len(data) < pixel_array_size:
        pixel_data = data + b'\x00' * (pixel_array_size - len(data))
    else:
        pixel_data = data[:pixel_array_size]

    with open(out_bmp, 'wb') as f:
        f.write(file_header)
        f.write(dib)
        f.write(pixel_data)

    # Build preview (top-down)
    rows = []
    for row_idx in range(height):
        start = row_idx * row_size_padded
        rows.append(pixel_data[start:start+bytes_per_row])

    rows_top_down = list(reversed(rows))
    img = Image.new('RGB', (width_px, height))
    px = img.load()
    for y in range(height):
        row = rows_top_down[y]
        for x in range(width_px):
            i = x * bytes_per_pixel
            if i + 2 < len(row):
                b,g,r = row[i], row[i+1], row[i+2]
                px[x,y] = (r,g,b)
    img = img.transpose(Image.FLIP_TOP_BOTTOM)  # show upright
    img.save(out_preview)
    return out_bmp, out_preview, width_px, height

def main(argv):
    if len(argv) < 2:
        print("Usage: python3 aes_ecb_visualize_palette.py [input_file] [optional_hex_key]")
        return 1

    infile = argv[1]
    if not os.path.exists(infile):
        print("❌ Input file not found:", infile)
        return 1

    # Read file
    data = read_file(infile)
    print(f"Loaded {len(data)} bytes from {infile}")

    # Optional AES key (hex)
    if len(argv) >= 3:
        key_hex = argv[2]
        key = bytes.fromhex(key_hex)
        print("Decrypting with AES-ECB using key:", key_hex)
        data = decrypt_aes_ecb(data, key)
        print("Decryption complete.")
    else:
        print("⚠️ No AES key provided — assuming already decrypted or raw ciphertext.")

    # Split into 16-byte blocks
    blocks = split_blocks(data)
    total = len(blocks)
    unique = len(set(blocks))
    print(f"Total blocks: {total}, Unique: {unique}, Repeated: {total - unique}")

    # Generate palette
    palette = make_random_palette(256)

    # Autodetect width
    print("Detecting best visualization width...")
    widths = auto_detect_width(blocks, min_w=32, max_w=512, step=4)
    best_ratio, best_w = widths[0]
    print(f"Best width = {best_w} blocks, ratio={best_ratio:.6f}")

    # Create visualization
    viz_dir = os.path.join(os.path.dirname(infile) or ".", "aes_viz_outputs")
    os.makedirs(viz_dir, exist_ok=True)
    out_img = os.path.join(viz_dir, f"ecb_visualization_w{best_w}.png")
    make_visualization(blocks, palette, out_img, width_blocks=best_w)
    print("✅ Saved ECB visualization:", out_img)

    # Reconstruction
    try:
        suggested_px = int((best_w * 16) / 3)
        bmp_out = os.path.join(viz_dir, f"reconstructed_{suggested_px}px_24bpp.bmp")
        preview_out = os.path.join(viz_dir, f"reconstructed_{suggested_px}px_24bpp_preview.png")
        out_bmp, out_preview, w, h = reconstruct_bmp_from_bytes(data, suggested_px, out_bmp=bmp_out, out_preview=preview_out)
        print("BMP reconstructed:", out_bmp)
        print("Preview image:", out_preview)
        print(f"Image size: {w} x {h}")
    except Exception as e:
        print("⚠️ Reconstruction failed:", e)

    print("\nAll outputs saved in:", viz_dir)
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv))
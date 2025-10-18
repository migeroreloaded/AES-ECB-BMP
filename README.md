# AES-ECB BMP Visualization & Reconstruction

## Overview

This project analyzes an AES-ECB encrypted BMP file (`aes.bmp.enc`) to:

1. Visualize repeating 16-byte AES blocks (revealing ECB patterns).
2. Reconstruct a BMP image from the raw or decrypted bytes.

The methodology is summarized in the report; this README provides all details needed to reproduce the results.

---

## Requirements

- **Python 3.x**
- **Python Packages:**

```bash
    pip install pillow pycryptodome
```

## Files

- aes_ecb_visualize_palette.py — main script for visualization and reconstruction

- aes.bmp.enc — encrypted BMP file (input)

- aes_viz_outputs/ — output directory (created automatically)

  - ECB visualization PNG
  - Reconstructed BMP file
  - Reconstructed preview PNG

## Usage

- Without AES Key (visualize ciphertext patterns)

```bash
python3 aes_ecb_visualize_palette.py aes.bmp.enc
```

- With AES Key (hexadecimal)

```bash
python3 aes_ecb_visualize_palette.py aes.bmp.enc 00112233445566778899aabbccddeeff
```

- Replace ```00112233445566778899aabbccddeeff``` with your actual key.

## Script Workflow

1. Read & Split Blocks

    - Reads the input file in binary mode.
    - Splits data into 16-byte AES blocks.

2. Optional AES Decryption

    - If a key is provided, decrypts the file using AES-ECB.
    - If no key, proceeds with raw ciphertext.

3. Auto-Detect Visualization Width

    - Tests multiple widths to find the best alignment for repeating blocks.

4. ECB Visualization

    - Maps unique blocks to a 256-color RGB palette.
    - Identical blocks get the same color, highlighting ECB patterns.

5. BMP Reconstruction

    - Creates a valid BMP header and DIB header.
    - Estimates pixel dimensions, rebuilds pixel data, and saves:

        - .bmp file
        - .png preview

6. Output

    - All outputs saved in aes_viz_outputs/.

    - Console prints statistics: total blocks, unique blocks, repeated blocks, and detected width.

import os, pytesseract
from PIL import Image

def process_image(img_path, out_dir):
    # OCR image with tesseract
    ocr_chunks = {}
    try:
        with Image.open(img_path) as im:
            cfg = "--oem 1 --psm 6 -c preserve_interword_spaces=1"
            txt = pytesseract.image_to_string(im, lang="eng", config=cfg).strip()
            if txt:
                ocr_chunks[os.path.basename(img_path)] = txt
    except Exception as e:
        print(f"Error processing {img_path}: {e}")
        
    # save ocr text to file      
    if ocr_chunks:
        with open(os.path.join(out_dir, "images_ocr.txt"), "a", encoding="utf-8") as f:
            for key, value in ocr_chunks.items():
                f.write(f"---------- {key}\n {value}\n")
                f.write('\n')
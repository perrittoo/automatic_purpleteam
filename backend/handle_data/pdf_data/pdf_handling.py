import os, fitz, json, hashlib, pymupdf, io
from handle_data.pdf_data.cyobstract.cyobstract import extract


# ---------- Checksum image file with md5 ------------------
# Read file with each chunk to reduce memory usage
def md5_checksum(binary_stream, chunk_size=2 * 1024 * 1024) -> str:
    hasher = hashlib.md5()
    for chunk in iter(lambda: binary_stream.read(chunk_size), b""):
        hasher.update(chunk)
    return hasher.hexdigest()

# ---------- Extract text and image with pdfminer ----------
def pdf_handling(pdf_path: str, output_dir: str):
    md5_hash = {}
    if not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)

    # Extract text with pymupdf
    doc = pymupdf.open(pdf_path)
    write_file = open(os.path.join(output_dir, "content.txt"), "w", encoding="utf-8")
    for page in doc:
        text = page.get_text()
        write_file.write(text + "\n")
    write_file.close()    
    
    with open(os.path.join(output_dir, "content.txt"), "r", encoding="utf-8") as f:
        text = f.read()
    
    # Extract IoCs with cyobstract and remove them from text
    results, cleaned_text = extract.extract_observables(text)
    json_data = {observable: list(results[observable]) for observable in results}
    with open(os.path.join(output_dir, 'iocs.json'), 'w', encoding='utf-8') as outfile:
        outfile.write(json.dumps(json_data, indent=4))
    with open(os.path.join(output_dir, "raw_text.txt"), "w", encoding="utf-8") as f:
        f.write(cleaned_text)


    # Extract images 
    os.makedirs(os.path.join(output_dir, "images"), exist_ok=True)
    doc = fitz.open(pdf_path)
    for pno, page in enumerate(doc, start=1):
        for idx, img in enumerate(page.get_images(full=True), start=1):
            xref = img[0]
            pix = fitz.Pixmap(doc, xref)
            if pix.n - pix.alpha >= 4:  # CMYK -> convert
                pix = fitz.Pixmap(fitz.csRGB, pix)
            img_path = os.path.join(os.path.join(output_dir, "images"), f"page-{pno}-{idx}.png")


            # Check if image is duplicate
            image_checksum = md5_checksum(io.BytesIO(pix.tobytes("png")))
            if not md5_hash.get(image_checksum):
                md5_hash[image_checksum] = [img_path]
                pix.save(img_path)


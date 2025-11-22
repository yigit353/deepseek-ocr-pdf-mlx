# deepseek-ocr-pdf-mlx

This repo optimizes parsing of scientific PDFs page by page using MLX version of DeepSeek-OCR 8bit quantization

Start with `pip install -r requirements.txt` to install all the dependencies.

# Convert PDF to high-res PNG image(s)

Run `python pdf2image_ocr.py 2510.18234v1.pdf -p deepseek --first-page 5 --last-page 5` to get `deepseek5.png` as 500-dpi PNG retrieved form 5th page of the arXiv paper.

# Parse high-res PNG image to Markdown

After you generated the `deepseek5.png` with the command above now run:

```bash
python deepseek_ocr_mlx.py deepseek5.png
```
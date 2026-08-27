# WinOCR Local

Fast, offline Thai and English OCR for **local Windows 10/11 image files**. It uses OneOCR, the runtime installed with Snipping Tool, so it needs no GPU, API key, or network connection.

This is a command-line tool for one image or a folder of images. It returns clean text by default, or structured JSON with line, word, position, confidence, and angle data.

## What it is and is not

- Good for fast local OCR of PNG, JPG, TIFF, WEBP, BMP, and GIF.
- Good for batch work without using the GPU needed by ComfyUI.
- Not a PDF reader, document-layout parser, or cloud service.
- Not an official Microsoft API. Read [PROVENANCE.md](PROVENANCE.md) before using it beyond personal/local work.

## Install once

Open PowerShell in this folder and run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
.\scripts\install-runtime.ps1
python -m oneocr .\samples\thai-novel-page.png --check-runtime
```

`install-runtime.ps1` copies the three runtime files from the Snipping Tool already installed on **your own** Windows machine. They are deliberately excluded from Git.

If the script says that the runtime is unavailable, update/install Snipping Tool from Microsoft Store first. You can also point to a private runtime directory with `ONEOCR_RUNTIME_DIR`.

## Use it

Read one image and print text to the terminal:

```powershell
python -m oneocr .\samples\thai-novel-page.png
```

Read a folder. Results are written to `input-folder\winocr-output\` and original folder structure is preserved:

```powershell
python -m oneocr C:\Scans
```

Use JSON, scan subfolders, and explicitly replace prior output:

```powershell
python -m oneocr C:\Scans --recursive --format json --overwrite
```

Choose a separate output folder:

```powershell
python -m oneocr C:\Scans --output-dir C:\OCR-Results
```

The installed command is also available as `winocr` after `python -m pip install -e .`.

## Use from Python

```python
from PIL import Image
from oneocr import OcrEngine

with OcrEngine() as engine:
    result = engine.recognize_pil(Image.open('document.png'))
    print(result['text'])
```

## Optional local HTTP endpoint

The HTTP helper is optional and binds to `127.0.0.1` only. It must not be exposed to an untrusted network.

```powershell
python -m pip install -e '.[api]'
python -c "from oneocr.oneocr import serve; serve()"
```

The endpoint accepts `POST /` with image bytes and returns JSON. It caps requests at 20 MB.

## Limits and quality checks

- Supported dimensions are 50–10,000 pixels on each side.
- Verify names, numbers, tables, and legal/financial text against the source image.
- It is CPU-only. The included sample is an integration test, not a benchmark promise for every document.
- For PDF, handwriting, complex tables, or markdown reconstruction, use a separate OCR/document pipeline such as Thai OCR Hub.

## Development checks

```powershell
python -m unittest discover -s tests -v
python -m compileall -q oneocr
python -m pip wheel --no-deps --no-build-isolation . -w $env:TEMP\winocr-wheel
```

The test suite includes a real local OCR run of the supplied Thai sample when the private runtime is installed.

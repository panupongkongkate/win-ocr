# Runtime provenance and support boundary

This repository contains a Python wrapper and command-line workflow. Microsoft does not document or support the OneOCR native interface used by Snipping Tool.

The OneOCR DLL, model, and ONNX Runtime are not part of this project's source distribution. Install them only from the Snipping Tool already installed on the Windows device by running `scripts/install-runtime.ps1`. The `oneocr/runtime/` folder is intentionally ignored by Git.

The repository's older public history included runtime files. This change prevents new commits from distributing them; removing them from already-published history would require a separate, deliberate history rewrite.

Consequences:

- This tool is for local Windows 10/11 use. It is not a supported Microsoft API or an enterprise service.
- Do not expose the optional HTTP server to an untrusted network.
- Validate OCR results against the original document before using them in financial, legal, medical, or other high-impact work.
- The original wrapper work is acknowledged in `DISCOVERY.md`; this repository does not assert ownership over Microsoft runtime files.

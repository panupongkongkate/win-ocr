"""Local, CPU-only access to the Windows OneOCR runtime."""

from .oneocr import OcrEngine, runtime_directory, runtime_status

__all__ = ('OcrEngine', 'runtime_directory', 'runtime_status')

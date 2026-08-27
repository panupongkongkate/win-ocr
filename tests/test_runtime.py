import importlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

engine_module = importlib.import_module('oneocr.oneocr')


class RuntimeTests(unittest.TestCase):
    def test_missing_runtime_has_a_safe_diagnostic(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True), patch.object(
            engine_module, 'PACKAGE_DIR', Path(directory)
        ):
            status = engine_module.runtime_status()
        self.assertFalse(status['ready'])
        self.assertIn('install-runtime.ps1', status['error'])

    def test_non_windows_engine_fails_cleanly(self):
        with patch.object(engine_module.sys, 'platform', 'linux'):
            with self.assertRaisesRegex(RuntimeError, 'only runs on Windows'):
                engine_module.OcrEngine()


if __name__ == '__main__':
    unittest.main()

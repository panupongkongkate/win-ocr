import unittest
from pathlib import Path

from PIL import Image

from oneocr import OcrEngine, runtime_status


ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / 'samples' / 'thai-novel-page.png'


@unittest.skipUnless(runtime_status()['ready'], 'OneOCR runtime is not installed locally')
class LocalRuntimeIntegrationTests(unittest.TestCase):
    def test_thai_sample_returns_text_and_word_metadata(self):
        with Image.open(SAMPLE) as image, OcrEngine() as engine:
            result = engine.recognize_pil(image)

        self.assertNotIn('error', result)
        self.assertGreater(len(result['text']), 100)
        self.assertGreater(len(result['lines']), 5)
        self.assertTrue(result['lines'][0]['words'])


if __name__ == '__main__':
    unittest.main()

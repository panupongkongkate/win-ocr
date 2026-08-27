import tempfile
import unittest
from pathlib import Path

from PIL import Image

from oneocr.cli import destination_for, discover_images, process, serialize_result


class FakeEngine:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def recognize_pil(self, image):
        return {'text': f'{image.width}x{image.height}', 'lines': [], 'text_angle': 0.0}


class FailingEngine(FakeEngine):
    def recognize_pil(self, image):
        raise RuntimeError('native runtime failure')


class CliTests(unittest.TestCase):
    def create_image(self, path):
        Image.new('RGB', (100, 100), color='white').save(path)

    def test_discover_images_is_case_insensitive_and_sorted(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.create_image(root / 'b.JPG')
            self.create_image(root / 'a.png')
            (root / 'skip.txt').write_text('not an image', encoding='utf-8')
            self.assertEqual([path.name for path in discover_images(root)], ['a.png', 'b.JPG'])

    def test_destination_preserves_relative_structure(self):
        root = Path('input')
        destination = destination_for(root / 'nested' / 'page.PNG', root, Path('result'), 'json', True)
        self.assertEqual(destination, Path('result/nested/page.json'))

    def test_process_folder_writes_text_and_skips_existing_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'input'
            root.mkdir()
            self.create_image(root / 'page.png')
            output = Path(directory) / 'output'

            successes, failures = process(root, output, engine_factory=FakeEngine)
            self.assertEqual((successes, failures), (1, []))
            self.assertEqual((output / 'page.txt').read_text(encoding='utf-8'), '100x100')

            successes, failures = process(root, output, engine_factory=FakeEngine)
            self.assertEqual(successes, 0)
            self.assertEqual(len(failures), 1)
            self.assertIn('use --overwrite', failures[0])

    def test_json_serialization_keeps_thai_text(self):
        rendered = serialize_result({'text': 'ภาษาไทย', 'lines': []}, 'json')
        self.assertIn('ภาษาไทย', rendered)

    def test_process_keeps_going_when_the_native_runtime_rejects_an_image(self):
        with tempfile.TemporaryDirectory() as directory:
            image_path = Path(directory) / 'page.png'
            self.create_image(image_path)
            successes, failures = process(image_path, engine_factory=FailingEngine)
            self.assertEqual(successes, 0)
            self.assertEqual(len(failures), 1)
            self.assertIn('native runtime failure', failures[0])


if __name__ == '__main__':
    unittest.main()

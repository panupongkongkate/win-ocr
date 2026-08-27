"""Command-line workflow for OCRing one image or a folder of images."""

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from .oneocr import OcrEngine, runtime_status

SUPPORTED_SUFFIXES = frozenset({'.bmp', '.gif', '.jpeg', '.jpg', '.png', '.tif', '.tiff', '.webp'})


def discover_images(input_path, recursive=False):
    """Return supported images in stable order, or fail with a useful message."""
    if input_path.is_file():
        if input_path.suffix.lower() not in SUPPORTED_SUFFIXES:
            raise ValueError(f'Unsupported input type: {input_path.suffix or "no extension"}')
        return [input_path]
    if not input_path.is_dir():
        raise ValueError(f'Input does not exist: {input_path}')
    iterator = input_path.rglob('*') if recursive else input_path.glob('*')
    images = sorted(path for path in iterator if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES)
    if not images:
        raise ValueError(f'No supported images found in: {input_path}')
    return images


def destination_for(input_path, input_root, output_dir, output_format, preserve_relative=False):
    """Map an input image to its output without depending on disk state."""
    relative = input_path.relative_to(input_root) if preserve_relative else Path(input_path.name)
    suffix = '.json' if output_format == 'json' else '.txt'
    return output_dir / relative.with_suffix(suffix)


def read_image(path):
    try:
        with Image.open(path) as image:
            return image.copy()
    except (OSError, UnidentifiedImageError) as error:
        raise ValueError(f'Cannot read image {path}: {error}') from error


def serialize_result(result, output_format):
    return json.dumps(result, ensure_ascii=False, indent=2) if output_format == 'json' else result['text']


def process(input_path, output_dir=None, output_format='text', recursive=False, overwrite=False, engine_factory=OcrEngine):
    """OCR one file or a directory. Returns (success_count, failure_messages)."""
    input_is_directory = input_path.is_dir()
    images = discover_images(input_path, recursive)
    if input_is_directory and output_dir is None:
        output_dir = input_path / 'winocr-output'
    if len(images) > 1 and output_dir is None:
        raise ValueError('Use --output-dir when processing more than one image.')

    failures = []
    successes = 0
    with engine_factory() as engine:
        for image_path in images:
            try:
                destination = None if output_dir is None else destination_for(
                    image_path, input_path, output_dir, output_format, input_is_directory
                )
                if destination and destination.exists() and not overwrite:
                    raise ValueError(f'Output already exists: {destination} (use --overwrite)')
                result = engine.recognize_pil(read_image(image_path))
                if result.get('error'):
                    raise ValueError(result['error'])
                rendered = serialize_result(result, output_format)
                if destination:
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_text(rendered, encoding='utf-8')
                else:
                    print(rendered)
                successes += 1
            except (OSError, RuntimeError, ValueError) as error:
                failures.append(f'{image_path}: {error}')
    return successes, failures


def build_parser():
    parser = argparse.ArgumentParser(description='Local Thai/English OCR using the Windows OneOCR runtime.')
    parser.add_argument('input', type=Path, help='An image file or folder of images')
    parser.add_argument('--output-dir', type=Path, help='Folder for results; defaults to <input>/winocr-output for a folder')
    parser.add_argument('--format', choices=('text', 'json'), default='text', help='Result format (default: text)')
    parser.add_argument('--recursive', action='store_true', help='Include images in subfolders')
    parser.add_argument('--overwrite', action='store_true', help='Replace existing output files')
    parser.add_argument('--check-runtime', action='store_true', help='Show runtime readiness without processing an image')
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.check_runtime:
        status = runtime_status()
        print(json.dumps(status, ensure_ascii=False, indent=2))
        return 0 if status['ready'] else 2
    try:
        successes, failures = process(args.input, args.output_dir, args.format, args.recursive, args.overwrite)
    except (RuntimeError, ValueError) as error:
        print(f'ERROR: {error}', file=sys.stderr)
        return 2
    for failure in failures:
        print(f'ERROR: {failure}', file=sys.stderr)
    print(f'Processed {successes} image(s).', file=sys.stderr)
    return 1 if failures else 0

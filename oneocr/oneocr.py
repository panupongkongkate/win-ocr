import ctypes
import os
import copy
import sys
from pathlib import Path
from ctypes import Structure, byref, POINTER, c_int64, c_int32, c_float, c_ubyte, c_char, c_char_p
from PIL import Image
from contextlib import contextmanager

MODEL_NAME = 'oneocr.onemodel'
DLL_NAME = 'oneocr.dll'
RUNTIME_FILES = (DLL_NAME, MODEL_NAME, 'onnxruntime.dll')
PACKAGE_DIR = Path(__file__).resolve().parent


def runtime_directory(runtime_dir=None):
    """Return the first complete OneOCR runtime directory."""
    candidates = []
    if runtime_dir:
        candidates.append(Path(runtime_dir))
    if os.environ.get('ONEOCR_RUNTIME_DIR'):
        candidates.append(Path(os.environ['ONEOCR_RUNTIME_DIR']))
    candidates.extend((PACKAGE_DIR / 'runtime', PACKAGE_DIR))
    for candidate in candidates:
        if all((candidate / filename).is_file() for filename in RUNTIME_FILES):
            return candidate.resolve()
    searched = ', '.join(str(path) for path in candidates)
    raise RuntimeError(
        'OneOCR runtime files are missing. Run scripts/install-runtime.ps1 or '
        f'set ONEOCR_RUNTIME_DIR. Searched: {searched}'
    )


def runtime_status(runtime_dir=None):
    """Return a diagnostic-safe runtime status without loading a DLL."""
    try:
        directory = runtime_directory(runtime_dir)
    except RuntimeError as error:
        return {'ready': False, 'directory': None, 'error': str(error)}
    return {'ready': True, 'directory': str(directory), 'error': None}
MODEL_KEY = b"kj)TGtrK>f]b[Piow.gU+nC@s\"\"\"\"\"\"4"

c_int64_p = POINTER(c_int64)
c_float_p = POINTER(c_float)
c_ubyte_p = POINTER(c_ubyte)

class ImageStructure(Structure):
    '''Image data structure'''
    _fields_ = [
        ('type', c_int32),
        ('width', c_int32),      # Image width in pixels
        ('height', c_int32),     # Image height in pixels
        ('_reserved', c_int32),
        ('step_size', c_int64),  # Bytes per row
        ('data_ptr', c_ubyte_p)  # Pointer to image data
    ]

class BoundingBox(Structure):
    '''Text bounding box coordinates'''
    _fields_ = [
        ('x1', c_float),
        ('y1', c_float),
        ('x2', c_float),
        ('y2', c_float),
        ('x3', c_float),
        ('y3', c_float),
        ('x4', c_float),
        ('y4', c_float)
    ]

BoundingBox_p = POINTER(BoundingBox)

DLL_FUNCTIONS = [
    ('CreateOcrInitOptions', [c_int64_p], c_int64),
    ('OcrInitOptionsSetUseModelDelayLoad', [c_int64, c_char], c_int64),
    ('CreateOcrPipeline', [c_char_p, c_char_p, c_int64, c_int64_p], c_int64),
    ('CreateOcrProcessOptions', [c_int64_p], c_int64),
    ('OcrProcessOptionsSetMaxRecognitionLineCount', [c_int64, c_int64], c_int64),
    ('RunOcrPipeline', [c_int64, POINTER(ImageStructure), c_int64, c_int64_p], c_int64),

    ('GetImageAngle', [c_int64, c_float_p], c_int64),
    ('GetOcrLineCount', [c_int64, c_int64_p], c_int64),
    ('GetOcrLine', [c_int64, c_int64, c_int64_p], c_int64),
    ('GetOcrLineContent', [c_int64, POINTER(c_char_p)], c_int64),
    ('GetOcrLineBoundingBox', [c_int64, POINTER(BoundingBox_p)], c_int64),
    ('GetOcrLineWordCount', [c_int64, c_int64_p], c_int64),
    ('GetOcrWord', [c_int64, c_int64, c_int64_p], c_int64),
    ('GetOcrWordContent', [c_int64, POINTER(c_char_p)], c_int64),
    ('GetOcrWordBoundingBox', [c_int64, POINTER(BoundingBox_p)], c_int64),
    ('GetOcrWordConfidence', [c_int64, c_float_p], c_int64),

    ('ReleaseOcrResult', [c_int64], None),
    ('ReleaseOcrInitOptions', [c_int64], None),
    ('ReleaseOcrPipeline', [c_int64], None),
    ('ReleaseOcrProcessOptions', [c_int64], None)
]

@contextmanager
def suppress_output():
    '''Suppress stderr'''
    devnull = os.open(os.devnull, os.O_WRONLY)
    original_stderr = os.dup(2)
    os.dup2(devnull, 2)
    try:
        yield
    finally:
        os.dup2(original_stderr, 2)
        os.close(original_stderr)
        os.close(devnull)

class OcrEngine:
    def __init__(self, runtime_dir=None):
        self.ocr_dll = None
        self._dll_directory = None
        self.init_options = None
        self.pipeline = None
        self.process_options = None
        if sys.platform != 'win32':
            raise RuntimeError('OneOCR only runs on Windows 10/11.')
        self.runtime_dir = runtime_directory(runtime_dir)
        self._load_dll()
        self.init_options = self._create_init_options()
        self.pipeline = self._create_pipeline()
        self.process_options = self._create_process_options()
        self.empty_result = {
                'text': '',
                'text_angle': None,
                'lines': []
            }

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

    def __del__(self):
        self.close()

    def close(self):
        """Release native handles. Safe to call after a failed initialization."""
        if self.ocr_dll and self.process_options is not None:
            self.ocr_dll.ReleaseOcrProcessOptions(self.process_options)
        if self.ocr_dll and self.pipeline is not None:
            self.ocr_dll.ReleaseOcrPipeline(self.pipeline)
        if self.ocr_dll and self.init_options is not None:
            self.ocr_dll.ReleaseOcrInitOptions(self.init_options)
        self.process_options = None
        self.pipeline = None
        self.init_options = None
        self.ocr_dll = None
        if self._dll_directory is not None:
            self._dll_directory.close()
            self._dll_directory = None

    def _bind_dll_functions(self, dll, functions):
        '''Dynamically bind function specifications to DLL methods'''
        for name, argtypes, restype in functions:
            try:
                func = getattr(dll, name)
                func.argtypes = argtypes
                func.restype = restype
            except AttributeError as e:
                raise RuntimeError(f'Missing DLL function: {name}') from e

    def _load_dll(self):
        try:
            if hasattr(os, 'add_dll_directory'):
                self._dll_directory = os.add_dll_directory(str(self.runtime_dir))
            dll_path = self.runtime_dir / DLL_NAME
            ocr_dll = ctypes.WinDLL(dll_path)
            self._bind_dll_functions(ocr_dll, DLL_FUNCTIONS)
            self.ocr_dll = ocr_dll
        except (OSError, RuntimeError) as e:
            raise RuntimeError(f'DLL initialization failed: {e}') from e

    def _create_init_options(self):
        init_options = c_int64()
        self._check_dll_result(
            self.ocr_dll.CreateOcrInitOptions(byref(init_options)),
            'Init options creation failed'
        )
        
        self._check_dll_result(
            self.ocr_dll.OcrInitOptionsSetUseModelDelayLoad(init_options, 0),
            'Model loading config failed'
        )
        return init_options

    def _create_pipeline(self):
        model_path = self.runtime_dir / MODEL_NAME
        model_buf = ctypes.create_string_buffer(str(model_path).encode())
        key_buf = ctypes.create_string_buffer(MODEL_KEY)

        pipeline = c_int64()
        self._check_dll_result(
            self.ocr_dll.CreateOcrPipeline(
                model_buf,
                key_buf,
                self.init_options,
                byref(pipeline)
            ),
            'Pipeline creation failed'
        )
        return pipeline

    def _create_process_options(self):
        process_options = c_int64()
        self._check_dll_result(
            self.ocr_dll.CreateOcrProcessOptions(byref(process_options)),
            'Process options creation failed'
        )
        
        self._check_dll_result(
            self.ocr_dll.OcrProcessOptionsSetMaxRecognitionLineCount(
                process_options, 1000),
            'Line count config failed'
        )
        return process_options

    def recognize_pil(self, image):
        '''Process PIL Image object'''
        if any(x < 50 or x > 10000 for x in image.size):
            result = copy.deepcopy(self.empty_result)
            result['error'] = 'Unsupported image size'
            return result

        if image.mode != 'RGBA':
            image = image.convert('RGBA')
        
        # Convert to BGRA format expected by DLL
        b, g, r, a = image.split()
        bgra_image = Image.merge('RGBA', (b, g, r, a))

        return self._process_image(
            cols=bgra_image.width,
            rows=bgra_image.height,
            step=bgra_image.width * 4,
            data=bgra_image.tobytes()
        )

    def recognize_cv2(self, image_buffer):
        '''Process OpenCV image buffer'''
        import cv2
        import numpy as np

        # If image_buffer is already a numpy array use it directly
        if isinstance(image_buffer, np.ndarray):
            img = image_buffer
        else:
            # Otherwise, try to decode it as a compressed image buffer
            img = cv2.imdecode(image_buffer, cv2.IMREAD_UNCHANGED)
            if img is None:
                result = copy.deepcopy(self.empty_result)
                result['error'] = 'Failed to decode image'
                return result

        if any(x < 50 or x > 10000 for x in img.shape[:2]):
            result = copy.deepcopy(self.empty_result)
            result['error'] = 'Unsupported image size'
            return result

        # Convert to BGRA format expected by DLL
        channels = img.shape[2] if len(img.shape) == 3 else 1
        if channels == 1:
            img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGRA)
        elif channels == 3:
            img = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)

        return self._process_image(
            cols=img.shape[1],
            rows=img.shape[0],
            step=img.shape[1] * 4,
            data=img.ctypes.data
        )

    def _process_image(self, cols, rows, step, data):
        '''Create image structure'''
        if isinstance(data, bytes):
            data_ptr = (c_ubyte * len(data)).from_buffer_copy(data)
        else:
            data_ptr = ctypes.cast(ctypes.c_void_p(data), c_ubyte_p)
        
        img_struct = ImageStructure(
            type=3,
            width=cols,
            height=rows,
            _reserved=0,
            step_size=step,
            data_ptr=data_ptr
        )

        return self._perform_ocr(img_struct)

    def _perform_ocr(self, image_struct):
        '''Execute OCR pipeline and parse results'''
        ocr_result = c_int64()
        if self.ocr_dll.RunOcrPipeline(
                self.pipeline,
                byref(image_struct),
                self.process_options,
                byref(ocr_result)
            ) != 0:
            result = copy.deepcopy(self.empty_result)
            result['error'] = 'The OneOCR runtime rejected this image.'
            return result

        parsed_result = self._parse_ocr_results(ocr_result)
        self.ocr_dll.ReleaseOcrResult(ocr_result)
        return parsed_result

    def _parse_ocr_results(self, ocr_result):
        '''Extract and format OCR results from DLL'''
        line_count = c_int64()
        if self.ocr_dll.GetOcrLineCount(ocr_result, byref(line_count)) != 0:
            return self.empty_result

        lines = self._get_lines(ocr_result, line_count)
        return {
            'text': '\n'.join(line['text'] for line in lines),
            'text_angle': self._get_text_angle(ocr_result),
            'lines': lines
        }

    def _get_text_angle(self, ocr_result):
        '''Extract text angle'''
        text_angle = c_float()
        if self.ocr_dll.GetImageAngle(ocr_result, byref(text_angle)) != 0:
            return None
        return text_angle.value

    def _get_lines(self, ocr_result, line_count):
        '''Extract individual text lines'''
        return [self._process_line(ocr_result, idx) for idx in range(line_count.value)]

    def _process_line(self, ocr_result, line_index):
        '''Process a single text line'''
        line_handle = c_int64()
        if self.ocr_dll.GetOcrLine(ocr_result, line_index, byref(line_handle)) != 0:
            return {
                'text': None,
                'bounding_rect': None,
                'words': []
            }

        return {
            'text': self._get_text(line_handle, self.ocr_dll.GetOcrLineContent),
            'bounding_rect': self._get_bounding_box(line_handle, self.ocr_dll.GetOcrLineBoundingBox),
            'words': self._get_words(line_handle)
        }

    def _get_words(self, line_handle):
        '''Extract words from a text line'''
        word_count = c_int64()
        if self.ocr_dll.GetOcrLineWordCount(line_handle, byref(word_count)) != 0:
            return []

        return [self._process_word(line_handle, idx) for idx in range(word_count.value)]

    def _process_word(self, line_handle, word_index):
        '''Process individual word'''
        word_handle = c_int64()
        if self.ocr_dll.GetOcrWord(line_handle, word_index, byref(word_handle)) != 0:
            return {
                'text': None,
                'bounding_rect': None,
                'confidence': None
            }

        return {
            'text': self._get_text(word_handle, self.ocr_dll.GetOcrWordContent),
            'bounding_rect': self._get_bounding_box(word_handle, self.ocr_dll.GetOcrWordBoundingBox),
            'confidence': self._get_word_confidence(word_handle)
        }

    def _get_text(self, handle, text_function):
        '''Extract text content from handle'''
        content = c_char_p()
        if text_function(handle, byref(content)) == 0:
            return content.value.decode('utf-8', errors='ignore')
        return None

    def _get_bounding_box(self, handle, bbox_function):
        '''Extract bounding box from handle'''
        bbox_ptr = BoundingBox_p()
        if bbox_function(handle, byref(bbox_ptr)) == 0 and bbox_ptr:
            bbox = bbox_ptr.contents
            return {
                'x1': bbox.x1,
                'y1': bbox.y1,
                'x2': bbox.x2,
                'y2': bbox.y2,
                'x3': bbox.x3,
                'y3': bbox.y3,
                'x4': bbox.x4,
                'y4': bbox.y4
            }
        return None

    def _get_word_confidence(self, word_handle):
        '''Extract confidence value from word handle'''
        confidence = c_float()
        if self.ocr_dll.GetOcrWordConfidence(word_handle, byref(confidence)) == 0:
            return confidence.value
        return None

    def _check_dll_result(self, result_code, error_message):
        if result_code != 0:
            raise RuntimeError(f'{error_message} (Code: {result_code})')

def serve(host='127.0.0.1', port=8001, max_upload_bytes=20 * 1024 * 1024):
    '''Initialize and run the OCR web service'''
    import json
    import uvicorn
    from io import BytesIO
    from fastapi import FastAPI, Request, Response
    from fastapi.middleware.cors import CORSMiddleware

    app = FastAPI()

    app.add_middleware(CORSMiddleware, allow_origins=[], allow_methods=['POST'])

    with suppress_output():
        ocr_processor = OcrEngine()

    @app.post('/')
    async def process_image(request: Request):
        content_length = request.headers.get('content-length')
        if content_length:
            try:
                if int(content_length) > max_upload_bytes:
                    return Response(status_code=413, content='Image is too large.')
            except ValueError:
                return Response(status_code=400, content='Invalid Content-Length header.')
        image_data = await request.body()
        if len(image_data) > max_upload_bytes:
            return Response(status_code=413, content='Image is too large.')
        image = Image.open(BytesIO(image_data))
        result = ocr_processor.recognize_pil(image)
        return Response(
            content=json.dumps(result, indent=2, ensure_ascii=False),
            media_type='application/json'
        )

    uvicorn.run(app, host=host, port=port)

if __name__ == '__main__':
    serve()

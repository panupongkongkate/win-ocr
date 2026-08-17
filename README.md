# win-ocr — OneOCR: อ่านภาษาไทยจากรูป 0.17 วิ/รูป บน CPU (เอนจินลับของ Windows)

OCR ภาษาไทย (และอีกหลายภาษา) ด้วย **OneOCR** — เอนจินเดียวกับ Snipping Tool → Text Actions
CPU ล้วน **0.17 วิ/รูป** ไม่ต้องเน็ต ไม่ต้อง GPU/NPU ไม่ต้อง admin — โมเดลกับเอนจินแนบมากับ repo ครบ

> 📖 เจอมันได้ยังไง → [DISCOVERY.md](DISCOVERY.md)

## เริ่มใช้ (Windows 10/11 x64)

สิ่งที่ต้องมี: **Python 3 + Pillow** เท่านั้น

```bash
git clone https://github.com/panupongkongkate/win-ocr.git
cd win-ocr
pip install pillow
python example.py samples/thai-novel-page.png
```

จะได้ข้อความไทยเต็ม ๆ ออกมาทางจอ (ลองกับรูปตัวอย่างที่แนบมาได้เลย)
เซฟลงไฟล์: `python example.py รูป.png -o out.txt`

โมเดลและเอนจิน (`oneocr/oneocr.dll` + `oneocr.onemodel` + `onnxruntime.dll`) อยู่ใน repo แล้ว —
wrapper โหลดจากโฟลเดอร์นี้อัตโนมัติ ไม่ต้องตั้งค่าอะไรเพิ่ม
(ถ้าเครื่องมี `~/.config/oneocr/` อยู่แล้วจะใช้ของตำแหน่งนั้นก่อน)

## เรียกใช้จากโค้ดตัวเอง

```python
import sys
sys.path.insert(0, r'path\to\win-ocr\oneocr')
from PIL import Image
import oneocr

engine = oneocr.OcrEngine()          # โหลดโมเดล ~0.8 วิ (ครั้งเดียวต่อโปรแกรม)
result = engine.recognize_pil(Image.open('รูป.png'))
print(result['text'])
```

ผลที่คืนมา:

```python
{
  'text': '...',                      # ข้อความทั้งรูป (คั่นบรรทัดด้วย \n)
  'text_angle': 0.09,                 # มุมเอียงของข้อความ (องศา)
  'lines': [                          # ทีละบรรทัด
    {'text': '...', 'bounding_rect': {...},
     'words': [{'text': '...', 'bounding_rect': {...}, 'confidence': 0.99}]}
  ]
}
```

ข้อจำกัด: รูปต้องกว้าง/สูง 50–10000 px · CPU เท่านั้น (สลับเป็น GPU ไม่ได้ — และไม่จำเป็น)

## ตัวเลข (วัดจริง 18 ส.ค. 2026, i5-13500)

| รายการ | ค่า |
|---|---|
| init | 0.78 วิ (ครั้งเดียว/session) |
| ต่อรูป | **0.15–0.17 วิ** |
| CPU | ~6 คอร์ (เครื่อง 20 คอร์ รันคู่อย่างอื่นได้สบาย) |
| GPU | ไม่ใช้เลย |
| แม่นไทย | ทดสอบหน้านิยาย — วรรณยุกต์/สระถูกหมด (รูปตัวอย่าง: `samples/thai-novel-page.png` · ผลจริง: `output\`) |

เทียบ: Typhoon OCR (GPU 3060) แม่นกว่านิดหน่อย (~98%) — ตอนนี้ Typhoon ใช้ **~5–6 วิ/หน้า**
vs OneOCR **0.17 วิ** = **เร็วกว่า ~30 เท่า** (แถมไม่แตะ GPU รันคู่กันได้) →
งานทั่วไปใช้ OneOCR, งานสแกนยาก ๆ / ต้องแม่นสุด ๆ ค่อยใช้ Typhoon
รายละเอียด: [DISCOVERY.md](DISCOVERY.md)

## ที่มาของไฟล์

- `oneocr/oneocr.py` — wrapper ดั้งเดิมจาก [AuroraWright/oneocr](https://github.com/AuroraWright/oneocr)
  (เพิ่ม patch เล็กน้อย: ถ้าไม่มี `~/.config/oneocr` ให้โหลดจากโฟลเดอร์ของ repo แทน)
- ไฟล์เอนจิน 3 ตัวใน `oneocr/` — binary ของ Microsoft ที่มาพร้อม Windows (จากแพ็กเกจ
  `Microsoft.ScreenSketch` = Snipping Tool) แนบมากับ repo เพื่อใช้งานได้ทันที
- หาก Windows อัปเดตแล้วอยากได้เวอร์ชันใหม่กว่าที่แนบมา ดึงจากเครื่องตัวเองได้เสมอ (ไม่ต้อง admin):

  ```powershell
  $src = (Get-AppxPackage Microsoft.ScreenSketch).InstallLocation + '\SnippingTool'
  Copy-Item "$src\oneocr.dll","$src\oneocr.onemodel","$src\onnxruntime.dll" ".\oneocr\"
  ```

- ⚠️ เป็น API ไม่เป็นทางการ — Microsoft ไม่เคยประกาศรองรับ ใช้ตามความเสี่ยงของผู้ใช้

## เอนจินอื่นบนเครื่อง (สำหรับเทียบ)

| เอนจิน | ไทย | ความเร็ว | ใช้เมื่อ |
|---|---|---|---|
| **OneOCR** (repo นี้) | ✅ ดีมาก | 0.17 วิ/รูป CPU | ค่าเริ่มต้นทุกงาน |
| Typhoon OCR 1.5-2B | ✅ ~98% | ~5–6 วิ/หน้า (3060) | สแกนยาก/ต้องแม่นสุด |
| Windows.Media.Ocr (รุ่นเก่า) | ❌ ไม่มีไทยใน catalog | ms | งาน EN อย่างเดียว |
| TextRecognizer (Win App SDK) | — | — | ต้องมี NPU |

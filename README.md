# win-ocr — OneOCR: Thai OCR เร็วสุดบนเครื่องนี้

OCR ภาษาไทย (และอีกหลายภาษา) ด้วย **OneOCR** — เอนจินเดียวกับ Snipping Tool → Text Actions
CPU ล้วน **0.17 วิ/รูป** ไม่ต้องเน็ต ไม่ต้อง GPU ไม่ต้อง admin

> 📖 เรื่องเต็มว่าเจอมันได้ไง → [DISCOVERY.md](DISCOVERY.md)

## ใช้งาน

```bash
D:/repo/unlimited-ocr/env/Scripts/python.exe -c "
import sys; sys.path.insert(0, r'D:\repo\win-ocr\oneocr')
from PIL import Image; import oneocr
print(oneocr.OcrEngine().recognize_pil(Image.open(r'รูป.png'))['text'])
"
```

- ต้องมี env ที่มี `PIL` (ใช้ของ unlimited-ocr ได้)
- runtime โหลดโมเดลจาก `C:\Users\Ment\.config\oneocr\` (สร้างโฟลเดอร์ถ้ายังไม่มี แล้วใส่ 3 ไฟล์จากขั้นตอน "ที่มาของไฟล์" ด้านล่าง) — ถ้าหาย ก๊อป 3 ไฟล์
  (`oneocr.dll`, `oneocr.onemodel`, `onnxruntime.dll`) จากโฟลเดอร์ `oneocr\` ของโปรเจคนี้กลับไป
- ผลที่คืนมา: `{'text', 'text_angle', 'lines': [{text, bounding_rect, words: [{text, bounding_rect, confidence}]}]}`

## ตัวเลข (วัดจริง 18 ส.ค. 2026)

| รายการ | ค่า |
|---|---|
| init | 0.78 วิ (ครั้งเดียว/session) |
| ต่อรูป | **0.15–0.17 วิ** |
| CPU | ~6 คอร์ (เครื่อง 20 คอร์ รันคู่อย่างอื่นได้สบาย) |
| GPU | ไม่ใช้เลย (build CPU-only, สลับเป็น GPU ไม่ได้ — และไม่จำเป็น) |
| แม่นไทย | ทดสอบหน้านิยาย — วรรณยุกต์/สระถูกหมด (รูปตัวอย่าง: `samples/thai-novel-page.png` · ผลจริง: `output\`) |

เทียบ: Typhoon OCR (GPU 3060) แม่นกว่านิดหน่อย (~98%) — ตอนนี้ Typhoon ใช้ **~5–6 วิ/หน้า**
vs OneOCR **0.17 วิ** = **เร็วกว่า ~30 เท่า** (แถมไม่แตะ GPU รันคู่กันได้) →
งานทั่วไปใช้ OneOCR, งานสแกนยาก ๆ / ต้องแม่นสุด ๆ ค่อยใช้ Typhoon (`D:\repo\typhoon-ocr`, port 7862)
รายละเอียด: [DISCOVERY.md](DISCOVERY.md)

## ที่มาของไฟล์

- `oneocr/oneocr.py` — wrapper ctypes จาก [AuroraWright/oneocr](https://github.com/AuroraWright/oneocr) (review ความปลอดภัยแล้ว: ไม่มี network/write/subprocess)
- 3 ไฟล์ DLL/โมเดล — ก๊อปจากแพ็กเกจ `Microsoft.ScreenSketch` ของเครื่องตัวเอง (อ่านได้ไม่ต้อง admin;
  **ไม่ได้ commit ขึ้น repo** เพราะเป็น binary ของ Microsoft — บรรทัดนี้คัดลอกได้เลย):

  ```powershell
  $src = (Get-AppxPackage Microsoft.ScreenSketch).InstallLocation + '\SnippingTool'
  Copy-Item "$src\oneocr.dll","$src\oneocr.onemodel","$src\onnxruntime.dll" "$env:USERPROFILE\.config\oneocr\"
  ```
- ⚠️ API ไม่เป็นทางการ — Windows อัปเดตแล้วพาธ/เวอร์ชันเปลี่ยนได้ ถ้าพังให้ก๊อปใหม่จาก
  `(Get-AppxPackage Microsoft.ScreenSketch).InstallLocation\SnippingTool\`

## เอนจินอื่นบนเครื่องนี้ (สรุป)

| เอนจิน | ไทย | ความเร็ว | ใช้เมื่อ |
|---|---|---|---|
| **OneOCR** (โปรเจคนี้) | ✅ ดีมาก | 0.17 วิ/รูป CPU | ค่าเริ่มต้นทุกงาน |
| Typhoon OCR 1.5-2B | ✅ ~98% | ~5–6 วิ/หน้า (3060) | สแกนยาก/ต้องแม่นสุด |
| Windows.Media.Ocr (รุ่นเก่า) | ❌ ไม่มีไทยใน catalog | ms | งาน EN อย่างเดียว |
| TextRecognizer (Win App SDK) | — | — | ต้องมี NPU (เครื่องนี้ไม่มี) |

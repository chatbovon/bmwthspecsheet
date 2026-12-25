# 📝 รายงานการตรวจสอบความผิดพลาดโบรชัวร์ BMW Thailand (Specsheet Audit Report)

รายงานฉบับนี้รวบรวมข้อขัดแย้งทางเทคนิค, ตัวเลขตัวคูณรอบที่ไม่ตรงกัน, หรือออปชันที่มีความทับซ้อนผิดปกติที่พบบนเอกสาร PDF โบรชัวร์ เพื่อใช้ส่งเรื่องให้ทาง BMW Thailand ทำการแก้ไขแก้ไขข้อมูลต่อไป

---

### 🔍 ตรวจพบประเด็นที่ต้องตรวจสอบทั้งหมด 8 รายการ:

| โบรชัวร์ไฟล์ | รุ่นรถ | หมวดหมู่ | ประเภทประเด็น | รายละเอียดข้อขัดแย้ง |
| :--- | :--- | :--- | :--- | :--- |
| `3-20250625-01_TH.pdf.asset.1763550244972.pdf` | **M340i xDrive** | ENGINE AND PERFORMANCE | `Numerical Mismatch (ตัวเลขสเปกไม่ตรงกัน)` | ตัวเลขสเปกทางเทคนิคขัดแย้งกัน | ไทย: '500 / 1,900 - 5,000' ↔️ อังกฤษ: '500 / 1,800 - 5,000' (หัวข้อ: แรงบิดสูงสุด (นิวตันเมตร/รอบต่อนาที)) |
| `M4-20260714-01_TH.pdf.asset.1784613855304.pdf` | **BMW M4 Competition M xDrive** | FUEL CONSUMPTION AND CO₂ | `Numerical Mismatch (ตัวเลขสเปกไม่ตรงกัน)` | ตัวเลขสเปกทางเทคนิคขัดแย้งกัน | ไทย: '10' ↔️ อังกฤษ: '10.1' (หัวข้อ: อัตราสิ้นเปลืองน้ำมันเชื้อเพลิงเฉลี่ย - อ้างอิงผล ECO Sticker (กิโลเมตร/ลิตร)) |
| `M4-20260714-01_TH.pdf.asset.1784613855304.pdf` | **BMW M4 Competition M xDrive** | FUEL CONSUMPTION AND CO₂ | `Numerical Mismatch (ตัวเลขสเปกไม่ตรงกัน)` | ตัวเลขสเปกทางเทคนิคขัดแย้งกัน | ไทย: '228' ↔️ อังกฤษ: '225' (หัวข้อ: ระดับการปล่อย CO₂ เฉลี่ย (กรัม/กิโลเมตร)) |
| `X7-20260529-01_TH.pdf.asset.1782451095961.pdf` | **X7 xDrive40d M Sport** | Paintwork & Upholstery | `Topic Count/Ordering Mismatch (จำนวน/ลำดับหัวข้อต่างกัน)` | Topic name mismatch/ordering difference in category 'Paintwork & Upholstery' at position 2: English is 'Mineral White Metalic', Thai is 'Mineral White Metallic' |
| `X7-20260529-01_TH.pdf.asset.1782451095961.pdf` | **X7 xDrive40d M Sport** | Paintwork & Upholstery | `Topic Count/Ordering Mismatch (จำนวน/ลำดับหัวข้อต่างกัน)` | Topic name mismatch/ordering difference in category 'Paintwork & Upholstery' at position 3: English is 'Brooklyn Grey Metalic', Thai is 'Brooklyn Grey Metallic' |
| `iX3_20L-20261110-01_TH.pdf.asset.1794805688681.pdf` | **iX3 40L xDrive M Sport** | ENGINE AND PERFORMANCE | `Numerical Mismatch (ตัวเลขสเปกไม่ตรงกัน)` | ตัวเลขสเปกทางเทคนิคขัดแย้งกัน | ไทย: 'BMW eDrive technology รุ่นที่ 6 (800 V)' ↔️ อังกฤษ: 'Sixth-generation BMW eDrive technology (800 V)' (หัวข้อ: มอเตอร์ไฟฟ้า) |
| `X5-20261102-01_TH_Color.pdf.asset.1794811964576.pdf` | **X5 50e xDrive M Sport** | Paintwork & Upholstery | `Topic Count/Ordering Mismatch (จำนวน/ลำดับหัวข้อต่างกัน)` | Topic name mismatch/ordering difference in category 'Paintwork & Upholstery' at position 2: English is 'Mineral White Metalic', Thai is 'Mineral White Metallic' |
| `X5-20261102-01_TH_Color.pdf.asset.1794811964576.pdf` | **X5 50e xDrive M Sport** | Paintwork & Upholstery | `Topic Count/Ordering Mismatch (จำนวน/ลำดับหัวข้อต่างกัน)` | Topic name mismatch/ordering difference in category 'Paintwork & Upholstery' at position 3: English is 'Black Saphire Metallic', Thai is 'Black Sapphire Metallic' |


---
*รายงานสร้างโดยระบบ Specsheet Audit Engine อัตโนมัติ*
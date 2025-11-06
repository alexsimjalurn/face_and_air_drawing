# 📷 การตั้งค่ากล้อง Rapoo USB

## ✅ สถานะ: เปลี่ยนไปใช้กล้อง Rapoo USB สำเร็จ!

ระบบได้ถูกอัปเดตให้ใช้กล้อง Rapoo USB (Camera Index 2) แทนกล้องในตัวเครื่อง

---

## 🔍 กล้องที่ตรวจพบในระบบ

```
✅ Camera Index 0: กล้องในตัวเครื่อง (Built-in Webcam)
✅ Camera Index 2: กล้อง Rapoo USB (External USB Camera)
```

---

## 📝 ไฟล์ที่ถูกอัปเดต

### 1. **Next.js Frontend** (`app/page.tsx`)
- ✅ เพิ่มการตรวจจับกล้อง USB อัตโนมัติ
- ✅ ระบบจะเลือกกล้อง USB (Rapoo) ก่อน
- ✅ หากไม่พบ จะใช้กล้องตัวที่ 2 (Index 1)
- ✅ Fallback ไปกล้อง default หากมีแค่ 1 ตัว

**คุณสมบัติ:**
- ตรวจหาชื่อกล้องที่มี "USB", "Rapoo", "External"
- แสดง console log เพื่อ debug
- เลือกกล้องอัตโนมัติตอน startCamera()

### 2. **Python Scripts**

#### `local_attendance.py`
```python
CAMERA_INDEX = 2  # Rapoo USB Camera (0=built-in, 2=USB external)
```

#### `app_streamlit.py`
```python
CAMERA_INDEX = 2  # Rapoo USB Camera
source_sel = "2"  # Default camera source
```

#### `TEST.py`
```python
CAMERA_INDEX = 2
```

#### `cam_test.py`
```python
CAMERA_INDEX = 2
```

---

## 🚀 วิธีใช้งาน

### สำหรับ Next.js Web App:
```bash
npm run dev
```
- เปิดเบราว์เซอร์ไปที่ `http://localhost:3000`
- ระบบจะเลือกกล้อง Rapoo อัตโนมัติ
- ตรวจสอบ Console (F12) เพื่อดูกล้องที่เลือก

### สำหรับ Streamlit App:
```bash
streamlit run app_streamlit.py
```
- Camera source ตั้งค่าเริ่มต้นเป็น "2" แล้ว
- สามารถเปลี่ยนได้ใน sidebar

### สำหรับ Python Scripts:
```bash
python local_attendance.py
```
- จะใช้ Camera Index 2 โดยอัตโนมัติ

---

## 🔧 การเปลี่ยนกล้องด้วยตนเอง

### Next.js (app/page.tsx):
แก้ไขในส่วน `startCamera()` function:
```typescript
// บังคับเลือกกล้องเฉพาะ
const selectedDeviceId = videoDevices[0].deviceId; // Index 0, 1, 2, ...
```

### Python Scripts:
เปลี่ยนค่า constant ด้านบน:
```python
CAMERA_INDEX = 0  # เปลี่ยนเป็น 0 สำหรับกล้องในตัว
CAMERA_INDEX = 2  # เปลี่ยนเป็น 2 สำหรับกล้อง Rapoo USB
```

---

## 🛠️ ตรวจสอบกล้องที่มี

รันสคริปต์ตรวจสอบ:
```bash
python check_cameras.py
```

จะแสดงข้อมูลกล้องทั้งหมด:
- Camera Index
- Resolution
- FPS
- Backend

---

## ⚠️ Troubleshooting

### กล้อง Rapoo ไม่ทำงาน:
1. ✅ ตรวจสอบว่าเสียบ USB แล้ว
2. ✅ ตรวจสอบไดรเวอร์ (Device Manager)
3. ✅ ลองถอดแล้วเสียบใหม่
4. ✅ รันสคริปต์ `check_cameras.py` เพื่อดู index ใหม่

### เบราว์เซอร์เลือกกล้องผิด:
1. ✅ เปิด Browser Console (F12)
2. ✅ ดู log ว่าเลือกกล้องอะไร
3. ✅ ไปที่ Browser Settings > Camera
4. ✅ ลบ permission ของ localhost:3000 แล้วรีเฟรช

### Python เลือกกล้องผิด:
1. ✅ รัน `check_cameras.py` เพื่อดู index ใหม่
2. ✅ เปลี่ยนค่า `CAMERA_INDEX` ในไฟล์ที่ต้องการ
3. ✅ รีสตาร์ทโปรแกรม

---

## 📊 สรุป

| ไฟล์ | กล้อง Default | วิธีเปลี่ยน |
|------|--------------|------------|
| `app/page.tsx` | Auto-select USB | แก้โค้ดใน startCamera() |
| `local_attendance.py` | Index 2 | แก้ CAMERA_INDEX |
| `app_streamlit.py` | Index 2 | แก้ source_sel หรือ sidebar |
| `TEST.py` | Index 2 | แก้ CAMERA_INDEX |
| `cam_test.py` | Index 2 | แก้ CAMERA_INDEX |

---

## 🎯 ตัวอย่างการใช้งาน

### เปิดใช้ Web App ด้วยกล้อง Rapoo:
```bash
# Terminal 1: Backend
python face_api.py

# Terminal 2: Frontend  
npm run dev

# เปิดเบราว์เซอร์
http://localhost:3000
```

### ทดสอบกล้อง Rapoo:
```bash
python check_cameras.py
```

---

**หมายเหตุ:** 
- ตอนนี้ระบบใช้กล้อง Rapoo (Index 2) เป็น default แล้ว
- สามารถเปลี่ยนกลับไปใช้กล้องในตัว (Index 0) ได้ตลอดเวลา
- ตรวจสอบ console log เพื่อ debug การเลือกกล้อง

**วันที่อัปเดต:** 5 พฤศจิกายน 2025


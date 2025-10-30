# 🚀 คู่มือการตั้งค่าและรันโปรเจ็กต์

## ขั้นตอนที่ 1: ติดตั้ง Python Dependencies

```bash
# เปิด terminal ในโฟลเดอร์ FaceAttendanceLocal
pip install -r requirements.txt
```

หรือติดตั้งทีละตัว:
```bash
pip install fastapi uvicorn python-multipart opencv-python pillow facenet-pytorch torch torchvision numpy pandas
```

## ขั้นตอนที่ 2: ติดตั้ง Node.js Dependencies

```bash
# เปิด terminal ในโฟลเดอร์ FaceAttendanceLocal
npm install
```

## ขั้นตอนที่ 3: ตรวจสอบไฟล์โมเดล

ตรวจสอบว่าไฟล์ `artifacts/face_embeddings_db.pkl` มีอยู่ในระบบ

```bash
# ตรวจสอบไฟล์
ls artifacts/face_embeddings_db.pkl
```

## ขั้นตอนที่ 4: รัน FastAPI Backend

เปิด **Terminal แรก**:

```bash
# รัน FastAPI server
python face_api.py
```

หรือใช้ uvicorn:
```bash
uvicorn face_api:app --host 0.0.0.0 --port 8000 --reload
```

✅ เมื่อสำเร็จ จะเห็นข้อความ:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
✅ Models loaded successfully!
```

## ขั้นตอนที่ 5: รัน Next.js Frontend

เปิด **Terminal ที่สอง**:

```bash
# รัน Next.js
npm run dev
```

✅ เมื่อสำเร็จ จะเห็นข้อความ:
```
  ▲ Next.js 15.0.0
  - Local:        http://localhost:3000
```

## ขั้นตอนที่ 6: เปิดเบราว์เซอร์

เปิดเบราว์เซอร์ไปที่:
```
http://localhost:3000
```

## 🎯 การใช้งาน

1. **เลือกโหมด**: กล้อง หรือ อัปโหลดรูป
2. **จับภาพ/อัปโหลด**: กดปุ่มจับภาพหรือเลือกไฟล์
3. **ดูผลลัพธ์**: ระบบจะแสดงชื่อและความมั่นใจ

## ⚠️ Troubleshooting

### ปัญหา: FastAPI ไม่รัน
- ตรวจสอบว่า Python dependencies ติดตั้งครบ
- ตรวจสอบว่าไฟล์ `face_embeddings_db.pkl` มีอยู่
- ดู error messages ใน terminal

### ปัญหา: Next.js ไม่รัน
- ตรวจสอบว่า `npm install` รันสำเร็จ
- ลบ `node_modules` และ `package-lock.json` แล้วรัน `npm install` ใหม่
- ตรวจสอบว่าพอร์ต 3000 ว่าง

### ปัญหา: กล้องไม่ทำงาน
- อนุญาตให้เบราว์เซอร์เข้าถึงกล้อง
- ลองใช้ browser อื่น (Chrome, Firefox, Edge)
- ตรวจสอบว่าไม่มีโปรแกรมอื่นใช้กล้องอยู่

### ปัญหา: ไม่เชื่อมต่อ API
- ตรวจสอบว่า FastAPI รันอยู่ที่ port 8000
- ตรวจสอบ CORS settings ใน `face_api.py`
- ตรวจสอบ firewall settings

## 📝 หมายเหตุ

- FastAPI Backend ต้องรันก่อน Next.js Frontend
- ถ้าเปลี่ยน port ของ FastAPI ต้องแก้ไข `NEXT_PUBLIC_API_URL` ใน `.env.local`
- สำหรับ production ควรใช้ environment variables และ secure CORS settings


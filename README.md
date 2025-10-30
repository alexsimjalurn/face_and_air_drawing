# Face Attendance Web Application

ระบบลงเวลาใบหน้าแบบเรียลไทม์ ด้วย Next.js และ FastAPI

## 🚀 คุณสมบัติ

- ✅ ตรวจจับใบหน้าจากกล้องแบบเรียลไทม์
- ✅ อัปโหลดรูปภาพสำหรับตรวจสอบ
- ✅ ตรวจจับหลายคนพร้อมกัน
- ✅ แสดงผลความมั่นใจ (Confidence Score)
- ✅ UI สวยงามและใช้งานง่าย
- ✅ รองรับ GPU acceleration

## 📁 โครงสร้างโปรเจ็กต์

```
FaceAttendanceLocal/
├── app/                    # Next.js App Router
│   ├── page.tsx           # หน้าหลัก Face Attendance
│   ├── layout.tsx         # Root Layout
│   └── globals.css        # Global Styles
├── face_api.py            # FastAPI Backend Server
├── artifacts/             # โมเดลและข้อมูล
│   └── face_embeddings_db.pkl
├── package.json           # Next.js dependencies
├── tsconfig.json          # TypeScript config
├── tailwind.config.ts     # Tailwind CSS config
└── README.md              # ไฟล์นี้
```

## 🛠️ การติดตั้ง

### 1. ติดตั้ง Dependencies

```bash
# ติดตั้ง Python dependencies สำหรับ FastAPI
pip install fastapi uvicorn python-multipart opencv-python pillow facenet-pytorch torch torchvision numpy pandas

# ติดตั้ง Next.js dependencies
npm install
```

### 2. รัน FastAPI Backend

```bash
# รัน FastAPI server (port 8000)
python face_api.py
```

หรือใช้ uvicorn โดยตรง:
```bash
uvicorn face_api:app --host 0.0.0.0 --port 8000 --reload
```

### 3. รัน Next.js Frontend

```bash
# Development mode
npm run dev

# Production mode
npm run build
npm start
```

## 🔧 การกำหนดค่า

### Environment Variables

สร้างไฟล์ `.env.local` (optional):

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

ถ้าไม่กำหนด จะใช้ค่า default `http://localhost:8000`

### CORS Configuration

ใน `face_api.py` มีการตั้งค่า CORS ให้รองรับ:
- `http://localhost:3000`
- `http://192.168.100.3:3000`

แก้ไขที่ส่วน `app.add_middleware(CORSMiddleware, ...)` ตามต้องการ

## 📖 การใช้งาน

1. **เปิด FastAPI Backend**: รัน `python face_api.py` ใน terminal แรก
2. **เปิด Next.js Frontend**: รัน `npm run dev` ใน terminal ที่สอง
3. **เปิดเบราว์เซอร์**: ไปที่ `http://localhost:3000`
4. **เลือกโหมด**:
   - **กล้อง**: ใช้กล้องแบบเรียลไทม์
   - **อัปโหลดรูป**: อัปโหลดรูปภาพจากคอมพิวเตอร์
5. **จับภาพ/อัปโหลด**: กดปุ่มจับภาพหรือเลือกไฟล์
6. **ดูผลลัพธ์**: ระบบจะแสดงชื่อและความมั่นใจของใบหน้าที่ตรวจพบ

## 🎨 UI Features

- **Gradient Background**: พื้นหลังแบบ gradient สวยงาม
- **Glassmorphism**: ใช้ backdrop-blur สำหรับ modern look
- **Real-time Status**: แสดงสถานะการเชื่อมต่อ API
- **Responsive Design**: รองรับทุกขนาดหน้าจอ
- **Loading States**: แสดงสถานะการประมวลผล
- **Error Handling**: แสดงข้อความข้อผิดพลาดอย่างชัดเจน

## 🔌 API Endpoints

### GET `/health`
ตรวจสอบสถานะ API และจำนวนใบหน้าที่โหลด

**Response:**
```json
{
  "status": "healthy",
  "device": "cuda",
  "faces_loaded": 50
}
```

### POST `/recognize`
ตรวจสอบใบหน้าในรูปภาพ

**Request:**
- Method: `POST`
- Content-Type: `multipart/form-data`
- Body: `image` (file)

**Response:**
```json
{
  "success": true,
  "faces_detected": 2,
  "results": [
    {
      "name": "John Doe",
      "confidence": 0.92,
      "box": {
        "x1": 100,
        "y1": 150,
        "x2": 200,
        "y2": 250
      }
    }
  ]
}
```

## 🐛 Troubleshooting

### ไม่สามารถเชื่อมต่อ API
- ตรวจสอบว่า FastAPI กำลังรันอยู่ที่ port 8000
- ตรวจสอบ CORS settings ใน `face_api.py`
- ตรวจสอบ firewall settings

### กล้องไม่ทำงาน
- ตรวจสอบ permissions ของ browser
- ลองเปลี่ยน browser (Chrome, Firefox, Edge)
- ตรวจสอบว่าไม่มีโปรแกรมอื่นใช้กล้องอยู่

### โมเดลไม่โหลด
- ตรวจสอบว่าไฟล์ `artifacts/face_embeddings_db.pkl` มีอยู่
- ตรวจสอบว่า dependencies ทั้งหมดติดตั้งเรียบร้อย

## 📝 License

MIT

## 👨‍💻 Author

Face Attendance System


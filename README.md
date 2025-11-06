# ລະບົບກວດຈັບໃບໜ້າ ແລະ ລະບົບຂຽນໃນອາກາດ

ລະບົບກວດຈັບໃບໜ້າແບບເວລາຈິງ ແລະ ລະບົບຂຽນໃນອາກາດ ດ້ວຍ Next.js ແລະ FastAPI

## 🚀 ຄຸນສົມບັດ

- ✅ ກວດຈັບໃບໜ້າຈາກກ້ອງແບບເວລາຈິງ
- ✅ ຂຽນໃນອາກາດດ້ວຍມື (Air Writing)
- ✅ ປ່ຽນສີການຂຽນດ້ວຍທ່າທາງມື (RGB)
- ✅ ລຶບດ້ວຍກຳປັ້ນ
- ✅ ຮູ້ຈຳຕົວອັກສອນລາວ (Lao OCR)
- ✅ UI ສວຍງາມ ແລະ ໃຊ້ງານງ່າຍ
- ✅ ຮອງຮັບ GPU acceleration

## 📦 ວິທີດາວໂຫຼດ ແລະ ຕິດຕັ້ງ

### 1. ດາວໂຫຼດໂປຣເຈັກ

1. ເປີດ [GitHub Repository](https://github.com/alexsimjalurn/face_and_air_drawing)
2. ກົດປຸ່ມ **"Code"** ແລ້ວເລືອກ **"Download ZIP"**
3. ຖອດໄຟລ໌ ZIP ໄວ້ໃນໂຟລ໌ເດີທີ່ຕ້ອງການ

### 2. ຕິດຕັ້ງ Python Dependencies

ເປີດ Terminal/PowerShell ໃນໂຟລ໌ເດີໂປຣເຈັກ:

```bash
# ສ້າງ virtual environment (ແນະນຳ)
python -m venv .venv

# ເປີດ virtual environment
# Windows:
.venv\Scripts\activate
# Mac/Linux:
source .venv/bin/activate

# ຕິດຕັ້ງ Python packages
pip install -r requirements.txt
```

### 3. ຕິດຕັ້ງ Node.js Dependencies

```bash
# ຕິດຕັ້ງ Node.js packages
npm install
```

## 🎮 ວິທີໃຊ້ງານ

### ຂັ້ນຕອນທີ 1: ເປີດ FastAPI Backend

ເປີດ Terminal/PowerShell ແລະຮັບປະກັນວ່າຢູ່ໃນໂຟລ໌ເດີໂປຣເຈັກ:

```bash
# ເປີດ virtual environment (ຖ້າຍັງບໍ່ເປີດ)
.venv\Scripts\activate  # Windows
# ຫຼື
source .venv/bin/activate  # Mac/Linux

# ເປີດ FastAPI server
python face_api.py
```

ທ່ານຈະເຫັນຂໍ້ຄວາມ:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### ຂັ້ນຕອນທີ 2: ເປີດ Next.js Frontend

ເປີດ Terminal/PowerShell ໃໝ່ (ປ່ອຍໃຫ້ Backend ເຮັດວຽກຢູ່):

```bash
# ເປີດ Next.js development server
npm run dev
```

ທ່ານຈະເຫັນຂໍ້ຄວາມ:
```
- Local:        http://localhost:3000
- Network:      http://192.168.x.x:3000
```

### ຂັ້ນຕອນທີ 3: ເປີດໃນ Browser

1. ເປີດ browser (Chrome, Edge, Firefox)
2. ໄປທີ່: `http://localhost:3000`
3. ທ່ານຈະເຫັນໜ້າຫຼັກຂອງລະບົບ

## 📱 ການໃຊ້ງານລະບົບ

### ລະບົບກວດຈັບໃບໜ້າ

1. **ເປີດກ້ອງ**: ກົດປຸ່ມ "ເປີດກ້ອງ"
2. **ກວດຈັບໃບໜ້າ**: ລະບົບຈະກວດຈັບໃບໜ້າໂດຍອັດຕະໂນມັດ
3. **ເບິ່ງຜົນ**: ຊື່ ແລະ ຮູບພາບຈະສະແດງຢູ່ດ້ານລຸ່ມ

### ລະບົບຂຽນໃນອາກາດ (Air Writing)

1. **ເລືອກໂໝດ**: ກົດປຸ່ມ "ຂຽນໃນອາກາດ" ຢູ່ດ້ານເທິງ
2. **ເປີດກ້ອງ**: ກົດປຸ່ມ "ເປີດກ້ອງ"
3. **ຂຽນ**: ຊີ້ນິ້ວດຽວເພື່ອຂຽນ
4. **ປ່ຽນສີ**: ເປີດ "ໂຫມດສີ" ແລ້ວ:
   - **2 ນິ້ວ** (ຊີ້ນິ້ວ + ນິ້ວກາງ) = ສີແດງ
   - **3 ນິ້ວ** (ຊີ້ນິ້ວ + ນິ້ວກາງ + ນິ້ວນາງ) = ສີຂຽວ
   - **4 ນິ້ວ** (ທັງໝົດ) = ສີຟ້າ
5. **ລຶບ**: ກຳປັ້ນ (ທຸກນິ້ວງອ) ເພື່ອລຶບ
6. **ຮູ້ຈຳຕົວອັກສອນ**: ກົດປຸ່ມ "ຮູ້ຈຳຕົວອັກສອນ" ຫຼັງຈາກຂຽນແລ້ວ

## 🌐 ການໃຊ້ງານຈາກເຄື່ອງອື່ນ

ຖ້າທ່ານຕ້ອງການໃຊ້ງານຈາກເຄື່ອງອື່ນໃນເຄືອຂ່າຍດຽວກັນ:

### 1. ຊອກຫາ IP Address ຂອງເຄື່ອງ Server

**Windows:**
```bash
ipconfig
# ເບິ່ງ IPv4 Address (ເຊັ່ນ: 192.168.1.100)
```

**Mac/Linux:**
```bash
ifconfig
# ຫຼື
ip addr
```

### 2. ຕັ້ງຄ່າ Environment Variable

ສ້າງໄຟລ໌ `.env.local` ໃນໂຟລ໌ເດີໂປຣເຈັກ:

```env
NEXT_PUBLIC_API_URL=http://192.168.1.100:8000
NEXT_PUBLIC_LAO_OCR_API=http://192.168.1.100:8001
```

**ໝາຍເຫດ**: ແທນ `192.168.1.100` ດ້ວຍ IP Address ຂອງເຄື່ອງທ່ານ

### 3. ປິດ Firewall

**Windows:**
1. ເປີດ "Windows Defender Firewall"
2. ກົດ "Advanced settings"
3. ສ້າງ Inbound Rule ສຳລັບ Port 3000 ແລະ 8000

**ຫຼື ໃຊ້ Command:**
```bash
netsh advfirewall firewall add rule name="Next.js" dir=in action=allow protocol=TCP localport=3000
netsh advfirewall firewall add rule name="FastAPI" dir=in action=allow protocol=TCP localport=8000
```

### 4. ເປີດລະບົບ

- **ເຄື່ອງ Server**: ເປີດ `http://localhost:3000`
- **ເຄື່ອງອື່ນ**: ເປີດ `http://192.168.1.100:3000` (ແທນ IP ດ້ວຍ IP ຂອງເຄື່ອງ Server)

## ⚙️ ການຕັ້ງຄ່າ

### Environment Variables

ສ້າງໄຟລ໌ `.env.local` ໃນໂຟລ໌ເດີໂປຣເຈັກ:

```env
# API URL ສຳລັບ Face Recognition Backend
NEXT_PUBLIC_API_URL=http://localhost:8000

# API URL ສຳລັບ Lao OCR Backend (ສຳລັບ Air Writing)
NEXT_PUBLIC_LAO_OCR_API=http://localhost:8001
```

**ສຳລັບໃຊ້ງານຈາກເຄື່ອງອື່ນ**: ແທນ `localhost` ດ້ວຍ IP Address ຂອງເຄື່ອງ Server

### ການຕັ້ງຄ່າ Backend

ໄຟລ໌ `face_api.py` ຈະຮັບການເຊື່ອມຕໍ່ຈາກທຸກ IP ໂດຍອັດຕະໂນມັດ (`0.0.0.0`)

## 📁 ໂຄງສ້າງໂປຣເຈັກ

```
FaceAttendanceLocal/
├── app/                          # Next.js App Router
│   ├── page.tsx                 # ໜ້າຫຼັກ (Face Attendance)
│   ├── components/
│   │   ├── AirWriting.tsx       # ລະບົບຂຽນໃນອາກາດ
│   │   └── DrawingCanvas.tsx     # Canvas ສຳລັບຂຽນ
│   └── api/                      # API Routes
├── face_api.py                   # FastAPI Backend (Face Recognition)
├── artifacts/                    # ໂມເດລ ແລະ ຂໍ້ມູນ
│   └── face_embeddings_db.pkl   # ຖານຂໍ້ມູນໃບໜ້າ
├── images/                       # ຮູບພາບສຳລັບສະແດງ
├── public/
│   └── hand_landmarker.task     # MediaPipe Hand Model
├── package.json                  # Node.js dependencies
├── requirements.txt              # Python dependencies
└── README.md                     # ໄຟລ໌ນີ້
```

## 🔧 ການແກ້ໄຂບັນຫາ

### ບໍ່ສາມາດເຊື່ອມຕໍ່ API

1. **ກວດສອບວ່າ FastAPI ກຳລັງເຮັດວຽກ**: ເປີດ `http://localhost:8000/health` ໃນ browser
2. **ກວດສອບ IP Address**: ໃຊ້ IP ທີ່ຖືກຕ້ອງໃນ `.env.local`
3. **ກວດສອບ Firewall**: ປິດ Firewall ສຳລັບ Port 8000

### ກ້ອງບໍ່ເຮັດວຽກ

1. **ກວດສອບ Permissions**: ໃຫ້ browser ອະນຸຍາດໃຊ້ກ້ອງ
2. **ລອງ Browser ອື່ນ**: Chrome, Edge, Firefox
3. **ກວດສອບວ່າມີກ້ອງ**: ບໍ່ມີໂປຣແກຣມອື່ນໃຊ້ກ້ອງຢູ່

### ກ້ອງບໍ່ເຮັດວຽກເມື່ອເຂົ້າຈາກເຄື່ອງອື່ນ

**ບັນຫາ**: Browser ຕ້ອງການ HTTPS ເພື່ອເຂົ້າເຖິງກ້ອງຈາກເຄື່ອງອື່ນ

**ວິທີແກ້ໄຂ**:
1. **ໃຊ້ localhost**: ຖ້າເຂົ້າຈາກເຄື່ອງດຽວກັນ ໃຊ້ `http://localhost:3000`
2. **ຕັ້ງ HTTPS**: ຕິດຕັ້ງ mkcert ແລະຕັ້ງຄ່າ HTTPS (ສຳລັບຜູ້ຊ່າງ)

### Air Writing ບໍ່ເຮັດວຽກ

1. **ກວດສອບ Lao OCR API**: ຕ້ອງມີ Backend ສຳລັບ OCR ຢູ່ Port 8001
2. **ກວດສອບ Hand Model**: ໄຟລ໌ `public/hand_landmarker.task` ຕ້ອງມີຢູ່
3. **ກວດສອບກ້ອງ**: ໃຫ້ກ້ອງເຮັດວຽກກ່ອນ

## 📋 ຄວາມຕ້ອງການລະບົບ

- **Python**: 3.8 ຂຶ້ນໄປ
- **Node.js**: 18.x ຂຶ້ນໄປ
- **npm**: ມາກັບ Node.js
- **GPU**: ແນະນຳ (ສຳລັບ Face Recognition ໄວຂຶ້ນ)
- **ກ້ອງ**: Webcam ຫຼື USB Camera

## 🔌 API Endpoints

### Face Recognition API (Port 8000)

**GET `/health`**
- ກວດສອບສະຖານະ API

**POST `/recognize`**
- ກວດຈັບໃບໜ້າໃນຮູບພາບ
- Body: `image` (file)

### Lao OCR API (Port 8001)

**POST `/api/predict`**
- ຮູ້ຈຳຕົວອັກສອນລາວ
- Body: `image` (file)
- Query: `min_confidence`, `return_bbox`

## 📝 ໝາຍເຫດ

- ໄຟລ໌ `artifacts/face_embeddings_db.pkl` ຕ້ອງມີຢູ່ເພື່ອລະບົບກວດຈັບໃບໜ້າ
- ໄຟລ໌ `public/hand_landmarker.task` ຕ້ອງມີຢູ່ເພື່ອລະບົບຂຽນໃນອາກາດ
- ສຳລັບ Air Writing OCR ຕ້ອງມີ Backend ແຍກ (ປົກກະຕິຢູ່ Port 8001)

## 📄 License

MIT

## 👨‍💻 Author

ມະຫາວິທະຍາໄລແຫ່ງຊາດ - ພາກວິຊາວິທະຍາສາດຄອມພິວເຕີ

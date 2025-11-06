# ຄູ່ມືການຕິດຕັ້ງ ແລະ ໃຊ້ງານ (ລາຍລະອຽດ)

## 📥 ຂັ້ນຕອນທີ 1: ດາວໂຫຼດໂປຣເຈັກ

1. ເປີດ [GitHub Repository](https://github.com/alexsimjalurn/face_and_air_drawing)
2. ກົດປຸ່ມ **"Code"** (ສີຂຽວ) ຢູ່ດ້ານເທິງຂວາ
3. ເລືອກ **"Download ZIP"**
4. ຖອດໄຟລ໌ ZIP ໄວ້ໃນໂຟລ໌ເດີທີ່ຕ້ອງການ (ເຊັ່ນ: `C:\My_Intern\FaceAttendanceLocal`)

## 🔧 ຂັ້ນຕອນທີ 2: ຕິດຕັ້ງ Python

### ກວດສອບວ່າມີ Python ຫຼືຍັງ

ເປີດ Terminal/PowerShell ແລະພິມ:

```bash
python --version
```

ຖ້າບໍ່ມີ Python:
1. ໄປທີ່ [python.org](https://www.python.org/downloads/)
2. ດາວໂຫຼດ Python 3.8 ຂຶ້ນໄປ
3. ຕິດຕັ້ງ ແລະ ໝັ້ນໃຈວ່າເລືອກ "Add Python to PATH"

### ຕິດຕັ້ງ Python Packages

1. ເປີດ Terminal/PowerShell ໃນໂຟລ໌ເດີໂປຣເຈັກ
2. ສ້າງ virtual environment (ແນະນຳ):

```bash
python -m venv .venv
```

3. ເປີດ virtual environment:

**Windows:**
```bash
.venv\Scripts\activate
```

**Mac/Linux:**
```bash
source .venv/bin/activate
```

4. ຕິດຕັ້ງ packages:

```bash
pip install -r requirements.txt
```

**ໝາຍເຫດ**: ການຕິດຕັ້ງອາດຈະໃຊ້ເວລາຫຼາຍນາທີ (ພິເສດຖ້າຕິດຕັ້ງ PyTorch)

## 📦 ຂັ້ນຕອນທີ 3: ຕິດຕັ້ງ Node.js

### ກວດສອບວ່າມີ Node.js ຫຼືຍັງ

```bash
node --version
npm --version
```

ຖ້າບໍ່ມີ Node.js:
1. ໄປທີ່ [nodejs.org](https://nodejs.org/)
2. ດາວໂຫຼດ LTS version
3. ຕິດຕັ້ງ

### ຕິດຕັ້ງ Node.js Packages

ໃນ Terminal/PowerShell ທີ່ຢູ່ໃນໂຟລ໌ເດີໂປຣເຈັກ:

```bash
npm install
```

**ໝາຍເຫດ**: ການຕິດຕັ້ງອາດຈະໃຊ້ເວລາ 2-5 ນາທີ

## 🚀 ຂັ້ນຕອນທີ 4: ເປີດລະບົບ

### ເປີດ Terminal/PowerShell ທີ 1: FastAPI Backend

```bash
# ເຂົ້າໄປໃນໂຟລ໌ເດີໂປຣເຈັກ
cd C:\My_Intern\FaceAttendanceLocal

# ເປີດ virtual environment (ຖ້າຍັງບໍ່ເປີດ)
.venv\Scripts\activate  # Windows

# ເປີດ FastAPI
python face_api.py
```

ທ່ານຈະເຫັນ:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete.
```

**ໝາຍເຫດ**: ປ່ອຍໃຫ້ Terminal ນີ້ເຮັດວຽກຢູ່ (ບໍ່ຕ້ອງປິດ)

### ເປີດ Terminal/PowerShell ທີ 2: Next.js Frontend

ເປີດ Terminal/PowerShell ໃໝ່:

```bash
# ເຂົ້າໄປໃນໂຟລ໌ເດີໂປຣເຈັກ
cd C:\My_Intern\FaceAttendanceLocal

# ເປີດ Next.js
npm run dev
```

ທ່ານຈະເຫັນ:
```
- Local:        http://localhost:3000
- Network:      http://192.168.x.x:3000
```

### ເປີດ Browser

1. ເປີດ Chrome, Edge, ຫຼື Firefox
2. ໄປທີ່: `http://localhost:3000`
3. ລະບົບພ້ອມໃຊ້ງານ!

## 🌐 ການໃຊ້ງານຈາກເຄື່ອງອື່ນ

### ຂັ້ນຕອນທີ 1: ຊອກຫາ IP Address

**Windows:**
```bash
ipconfig
# ເບິ່ງ "IPv4 Address" (ເຊັ່ນ: 192.168.1.100)
```

**Mac/Linux:**
```bash
ifconfig
# ຫຼື
ip addr show
```

### ຂັ້ນຕອນທີ 2: ສ້າງໄຟລ໌ .env.local

ສ້າງໄຟລ໌ `.env.local` ໃນໂຟລ໌ເດີໂປຣເຈັກ:

```env
NEXT_PUBLIC_API_URL=http://192.168.1.100:8000
NEXT_PUBLIC_LAO_OCR_API=http://192.168.1.100:8001
```

**ໝາຍເຫດ**: ແທນ `192.168.1.100` ດ້ວຍ IP Address ທີ່ທ່ານຊອກຫາໄດ້

### ຂັ້ນຕອນທີ 3: ປິດ Firewall

**Windows PowerShell (Run as Administrator):**

```powershell
netsh advfirewall firewall add rule name="Next.js" dir=in action=allow protocol=TCP localport=3000
netsh advfirewall firewall add rule name="FastAPI" dir=in action=allow protocol=TCP localport=8000
```

### ຂັ້ນຕອນທີ 4: ເປີດລະບົບ

- **ເຄື່ອງ Server**: `http://localhost:3000`
- **ເຄື່ອງອື່ນ**: `http://192.168.1.100:3000` (ແທນ IP ດ້ວຍ IP ຂອງເຄື່ອງ Server)

## ⚠️ ບັນຫາທີ່ພົບເລື້ອຍ

### 1. ບໍ່ສາມາດເຊື່ອມຕໍ່ API

**ອາການ**: ເຫັນຂໍ້ຄວາມ "ບໍ່ສາມາດເຊື່ອມຕໍ່ API"

**ວິທີແກ້ໄຂ**:
1. ກວດສອບວ່າ FastAPI ກຳລັງເຮັດວຽກ: ເປີດ `http://localhost:8000/health`
2. ກວດສອບ Terminal ທີ 1 ວ່າມີ error ຫຼືບໍ່
3. ກວດສອບ `.env.local` ວ່າຕັ້ງຄ່າຖືກຕ້ອງ

### 2. ກ້ອງບໍ່ເຮັດວຽກ

**ອາການ**: ກ້ອງບໍ່ສະແດງຮູບ

**ວິທີແກ້ໄຂ**:
1. ກົດ "ອະນຸຍາດ" ເມື່ອ browser ຖາມການໃຊ້ກ້ອງ
2. ກວດສອບວ່າບໍ່ມີໂປຣແກຣມອື່ນໃຊ້ກ້ອງ (Zoom, Teams, ແລະອື່ນໆ)
3. ລອງ browser ອື່ນ (Chrome, Edge, Firefox)

### 3. ກ້ອງບໍ່ເຮັດວຽກເມື່ອເຂົ້າຈາກເຄື່ອງອື່ນ

**ອາການ**: ເຂົ້າຈາກເຄື່ອງອື່ນແລ້ວກ້ອງບໍ່ເຮັດວຽກ

**ວິທີແກ້ໄຂ**:
- **ວິທີທີ 1**: ໃຊ້ `http://localhost:3000` ຖ້າເຂົ້າຈາກເຄື່ອງດຽວກັນ
- **ວິທີທີ 2**: ຕັ້ງ HTTPS (ສຳລັບຜູ້ຊ່າງ) - Browser ຕ້ອງການ HTTPS ເພື່ອເຂົ້າເຖິງກ້ອງຈາກເຄື່ອງອື່ນ

### 4. Air Writing ບໍ່ເຮັດວຽກ

**ອາການ**: ຂຽນແລ້ວບໍ່ມີຮູບ

**ວິທີແກ້ໄຂ**:
1. ກວດສອບວ່າກ້ອງເຮັດວຽກ (ເຫັນຮູບໃນກ້ອງ)
2. ກວດສອບວ່າໄຟລ໌ `public/hand_landmarker.task` ມີຢູ່
3. ກວດສອບ Console (F12) ວ່າມີ error ຫຼືບໍ່

### 5. ບໍ່ສາມາດຮູ້ຈຳຕົວອັກສອນ

**ອາການ**: ກົດ "ຮູ້ຈຳຕົວອັກສອນ" ແລ້ວບໍ່ມີຜົນ

**ວິທີແກ້ໄຂ**:
1. ຕ້ອງມີ Lao OCR Backend ຢູ່ Port 8001
2. ກວດສອບ `.env.local` ວ່າຕັ້ງຄ່າ `NEXT_PUBLIC_LAO_OCR_API` ຖືກຕ້ອງ
3. ກວດສອບວ່າມີການຂຽນໃນ canvas ກ່ອນກົດປຸ່ມ

## 📞 ຕິດຕໍ່

ຖ້າມີບັນຫາ ກະລຸນາກວດສອບ:
1. Console (F12) ໃນ browser
2. Terminal ທີ່ເປີດ Backend
3. Terminal ທີ່ເປີດ Frontend


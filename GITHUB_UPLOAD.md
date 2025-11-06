# ວິທີອັບໂຫຼດໂປຣເຈັກໄປ GitHub

## ຂັ້ນຕອນການອັບໂຫຼດ

### 1. ຕິດຕັ້ງ Git (ຖ້າຍັງບໍ່ມີ)

ດາວໂຫຼດຈາກ: [git-scm.com](https://git-scm.com/downloads)

### 2. ເປີດ Terminal/PowerShell ໃນໂຟລ໌ເດີໂປຣເຈັກ

```bash
cd C:\My_Intern\FaceAttendanceLocal
```

### 3. ເລີ່ມ Git Repository

```bash
git init
```

### 4. ເພີ່ມໄຟລ໌ທັງໝົດ

```bash
git add .
```

### 5. Commit ໄຟລ໌

```bash
git commit -m "Initial commit: Face Recognition and Air Writing System"
```

### 6. ເຊື່ອມຕໍ່ກັບ GitHub Repository

**ຖ້າຍັງບໍ່ມີ remote:**
```bash
git remote add origin https://github.com/alexsimjalurn/face_and_air_drawing.git
```

**ຖ້າມີ remote ແລ້ວ ແຕ່ຕ້ອງການປ່ຽນ URL:**
```bash
git remote set-url origin https://github.com/alexsimjalurn/face_and_air_drawing.git
```

**ກວດສອບ remote URL:**
```bash
git remote -v
```

### 7. Push ໄປ GitHub

```bash
git branch -M main
git push -u origin main
```

**ໝາຍເຫດ**: ທ່ານອາດຈະຖາມ username ແລະ password (ຫຼື Personal Access Token)

## ການອັບເດດໃໝ່

ຖ້າຕ້ອງການອັບເດດໄຟລ໌ໃໝ່:

```bash
git add .
git commit -m "Update: ອະທິບາຍການປ່ຽນແປງ"
git push
```

## ໄຟລ໌ທີ່ຈະບໍ່ຖືກອັບໂຫຼດ

ໄຟລ໌ຕໍ່ໄປນີ້ຈະບໍ່ຖືກອັບໂຫຼດ (ຢູ່ໃນ .gitignore):
- `node_modules/` - Node.js packages
- `.venv/` - Python virtual environment
- `.env.local` - Environment variables
- `.next/` - Next.js build files
- `__pycache__/` - Python cache

## ໄຟລ໌ທີ່ຕ້ອງມີ

ໄຟລ໌ສຳຄັນທີ່ຕ້ອງມີໃນ Repository:
- `README.md` - ຄູ່ມືການໃຊ້ງານ
- `package.json` - Node.js dependencies
- `requirements.txt` - Python dependencies
- `face_api.py` - FastAPI Backend
- `app/` - Next.js frontend code
- `public/hand_landmarker.task` - MediaPipe Hand Model


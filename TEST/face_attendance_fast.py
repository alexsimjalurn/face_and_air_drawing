# Face Attendance — GPU Batch Optimized + Multi-face (Real-time)
# Folder:
# FaceAttendanceLocal/
#  ├─ local_attendance.py
#  ├─ artifacts/
#  │    └─ face_embeddings_db.pkl
#  └─ crops/   ()

import os, sys, ctypes, traceback, datetime, pickle
import cv2, numpy as np, pandas as pd, torch
from PIL import Image
from facenet_pytorch import MTCNN, InceptionResnetV1

# ============================ PATHS (EXE-safe) ============================
def base_dir():
    if getattr(sys, "frozen", False):  # running from PyInstaller exe
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

BASE_DIR       = base_dir()
ARTIFACTS_DIR  = os.path.join(BASE_DIR, "artifacts")
CROP_DIR       = os.path.join(BASE_DIR, "crops")
EMB_DB_PATH    = os.path.join(ARTIFACTS_DIR, "face_embeddings_db.pkl")
ATTENDANCE_LOG = os.path.join(ARTIFACTS_DIR, "attendance_log.csv")
APP_LOG        = os.path.join(ARTIFACTS_DIR, "app_log.txt")
os.makedirs(ARTIFACTS_DIR, exist_ok=True)
os.makedirs(CROP_DIR, exist_ok=True)

def log(msg: str):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(APP_LOG, "a", encoding="utf-8") as f:
        f.write(f"[{ts}] {msg}\n")

def popup(title: str, message: str):
    try:
        ctypes.windll.user32.MessageBoxW(0, message, title, 0x30)  # MB_ICONWARNING
    except Exception:
        pass

# ============================ TUNING ============================
THRESHOLD     = 0.65   # similarity accept
MIN_BOX       = 48     # min face box (px)
MIN_PROB      = 0.85   # mtcnn detect conf
MAX_BLUR_VAR  = 2.0    # min focus (Var(Laplacian))  # NOTE: ค่านี้คือ "ขั้นต่ำ" จริงๆ ชื่อแปรเดิมไม่เปลี่ยน
SAVE_CROPS    = False  # save face crops during live
FACE_LIMIT    = 8      # limit faces per frame to keep batch small
USE_FP16      = True   # set True if u want FP16 (GPU only)

# ============================ SPEED HINTS ============================
cv2.setNumThreads(4)
torch.set_grad_enabled(False)
torch.backends.cudnn.benchmark = True
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
# CHG: เร่ง matmul บน PyTorch 2.x (ไม่กระทบ 1.x)
try:
    torch.set_float32_matmul_precision('medium')
except Exception:
    pass

# ============================ UTILS ============================
def timestamp():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def draw_text(img, text, org, color, scale=0.8, thickness=2):
    cv2.putText(img, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, (0,0,0), thickness+2, cv2.LINE_AA)
    cv2.putText(img, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness, cv2.LINE_AA)

def cos_sim(a, b):
    a = a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-10)
    b = b / (np.linalg.norm(b, axis=-1, keepdims=True) + 1e-10)
    return np.dot(a, b.T)

def pass_quality(img_rgb, box, prob=None):
    if prob is not None and prob < MIN_PROB:
        return False
    H, W = img_rgb.shape[:2]
    x1, y1, x2, y2 = [int(v) for v in box]
    x1 = max(0, min(x1, W-1)); x2 = max(0, min(x2, W-1))
    y1 = max(0, min(y1, H-1)); y2 = max(0, min(y2, H-1))
    if x2 <= x1 or y2 <= y1:
        return False
    w, h = x2-x1, y2-y1
    if w < MIN_BOX or h < MIN_BOX:
        return False
    crop = img_rgb[y1:y2, x1:x2]
    if crop.size == 0:
        return False
    gray = cv2.cvtColor(crop, cv2.COLOR_RGB2GRAY)
    bv = cv2.Laplacian(gray, cv2.CV_64F).var()
    return bv >= MAX_BLUR_VAR

def save_capture_crop(rgb_np, box, name, base_dir=CROP_DIR):
    sub = "known" if name != "Unknown" else "unknown"
    save_dir = os.path.join(base_dir, sub)
    os.makedirs(save_dir, exist_ok=True)
    x1, y1, x2, y2 = [int(b) for b in box]
    face = Image.fromarray(rgb_np).crop((x1, y1, x2, y2))
    fname = f"{timestamp().replace(':','-').replace(' ','_')}_{name}.jpg"
    path = os.path.join(save_dir, fname)
    face.save(path)
    return path

def mark_attendance(meeting_id, names, roster=None, log_path=ATTENDANCE_LOG):
    names = [n for n in set(names) if n != "Unknown"]
    if roster is not None:
        names = [n for n in names if n in roster]
    if not names:
        return []
    rows = [{"timestamp": timestamp(), "meeting_id": meeting_id, "name": n, "status": "present"} for n in names]
    df_new = pd.DataFrame(rows)
    if os.path.exists(log_path):
        df_old = pd.read_csv(log_path)
        df_all = pd.concat([df_old, df_new], ignore_index=True).drop_duplicates(subset=["meeting_id","name"], keep="first")
    else:
        df_all = df_new.drop_duplicates(subset=["meeting_id","name"], keep="first")
    df_all.to_csv(log_path, index=False)
    return rows

def load_db(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"no found embeddings: {path}")
    with open(path, "rb") as f:
        db = pickle.load(f)
    names = db["names"]
    embs  = db["embs"].astype("float32")
    embs  = embs / (np.linalg.norm(embs, axis=1, keepdims=True) + 1e-10)
    return names, embs

# ============================ APP ============================
def main(meeting_id="ROOM-A_LOCAL", roster=None, cam_index=0, rtsp_url=None):  # CHG: เพิ่ม rtsp_url
    log("=== App start (GPU Batch + Multi-face) ===")
    print("Using device:", DEVICE)

    # DB
    try:
        name_list, emb_matrix = load_db(EMB_DB_PATH)
    except Exception as e:
        log(f"DB ERROR: {e!r}")
        popup("FaceAttendance - Error", f"open embeddings fail:\n{EMB_DB_PATH}\n\n{e}")
        return
    # Precompute transpose for fast matmul
    emb_T = emb_matrix.T

#================================================
#================================================

    # Models
    mtcnn = MTCNN(
        image_size=150, margin=20, min_face_size=20,          # CHG: 160 -> 150
        thresholds=[0.6, 0.7, 0.7],
        factor=0.60,                                          # CHG: ลดแสกน pyramid
        post_process=True,
        keep_all=True,
        device=DEVICE
    )
#================================================
    embedder = InceptionResnetV1(pretrained="vggface2").eval().to(DEVICE)

    if USE_FP16 and DEVICE.type == "cuda":
        embedder = embedder.half()

    # Camera
    if rtsp_url:                                              # CHG: รองรับ RTSP (หน่วงต่ำ)
        cap = cv2.VideoCapture(rtsp_url, cv2.CAP_FFMPEG)      # CHG: ใช้ FFMPEG backend
        try:
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)               # CHG: ลดบัฟเฟอร์ให้ใกล้ศูนย์
        except Exception:
            pass
        # ตั้งตาม Sub-stream preset 640x360@15
        cap.set(cv2.CAP_PROP_FRAME_WIDTH,  640)               # CHG
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 360)               # CHG
        cap.set(cv2.CAP_PROP_FPS, 15)                         # CHG
    else:
        cap = cv2.VideoCapture(cam_index, cv2.CAP_DSHOW)
        if cap.isOpened():
            cap.set(cv2.CAP_PROP_FRAME_WIDTH,  640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            cap.set(cv2.CAP_PROP_FPS, 30)

    if not cap.isOpened():
        log("CAMERA ERROR: cannot open")
        popup("FaceAttendance - Camera", f"fails open (index={cam_index} / rtsp={bool(rtsp_url)})")
        return

    @torch.no_grad()
    def align_faces(pil_img, boxes_np):
        """
         mtcnn.extract for '' multiplie face batch from box
        return: faces tensor [B,3,160,160] (CPU) -> move GPU before
        """
        if boxes_np is None or len(boxes_np) == 0:
            return None
        faces = mtcnn.extract(pil_img, boxes_np, save_path=None)  # Torch tensor (CPU)
        return faces  # float tensor [B,3,160,160]

    @torch.no_grad()
    def embed_batch(faces_tensor):
        if faces_tensor is None or faces_tensor.ndim == 0:
            return None
        if USE_FP16 and DEVICE.type == "cuda":
            faces_tensor = faces_tensor.half()
        faces_tensor = faces_tensor.to(DEVICE, non_blocking=True)
        embs = embedder(faces_tensor)                        # [B,512] on GPU
        embs = embs.detach().float().cpu().numpy()           # return float32 CPU
        embs = embs / (np.linalg.norm(embs, axis=1, keepdims=True) + 1e-10)
        return embs

    present = set()
    print("=== Running. Press 'q' Exit ===")

    while True:
        # CHG: flush คิวเก่า (ลดดีเล) แล้วค่อยอ่านเฟรมล่าสุด
        for _ in range(4):                                   # CHG: 3–6 ตามสภาพ ถ้ายังหน่วงเพิ่มเป็น 6–8
            cap.grab()
        ok, frame = cap.retrieve()                           # CHG
        if not ok:
            log("WARN: failed to read frame")
            break

        # ---- Detect (every frame) ----
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil = Image.fromarray(rgb)

        boxes, probs = mtcnn.detect(pil)  # boxes:(N,4), probs:(N,)
        detected_names = []

        if boxes is not None and len(boxes) > 0:
            keep = []
            for i, b in enumerate(boxes):
                p = None if probs is None else float(probs[i])
                if pass_quality(rgb, b, prob=p):
                    keep.append((i, b, p))

            if keep:
                if len(keep) > FACE_LIMIT:
                    keep = sorted(keep, key=lambda x: (x[2] if x[2] is not None else 0.0), reverse=True)[:FACE_LIMIT]

                kept_boxes = np.array([k[1] for k in keep], dtype=np.float32)  # (K,4)

                # ---- Align batch (GPU-friendly) ----
                faces_tensor = align_faces(pil, kept_boxes)   # CPU tensor [K,3,160,160]
                if faces_tensor is not None and faces_tensor.ndim == 3:
                    faces_tensor = faces_tensor.unsqueeze(0)  # [1,3,160,160]

                if faces_tensor is not None:
                    # ---- Embed แบบ batch  GPU ----
                    embs = embed_batch(faces_tensor)          # (K,512) float32
                    if embs is not None:
                        # ---- Compare DB ด้วย matrix multiply ----
                        sims = np.dot(embs, emb_T)            # (K,N)
                        best_idx = np.argmax(sims, axis=1)
                        best_sc  = sims[np.arange(len(best_idx)), best_idx]

                        for (x1,y1,x2,y2), j, sc in zip(kept_boxes, best_idx, best_sc):
                            name = name_list[int(j)] if float(sc) >= THRESHOLD else "Unknown"
                            detected_names.append(name)
                            color = (0,255,0) if name != "Unknown" else (0,0,255)
                            cv2.rectangle(frame, (int(x1),int(y1)), (int(x2),int(y2)), color, 2)
                            draw_text(frame, f"{name}:{float(sc):.2f}", (int(x1), max(0, int(y1)-8)), color)
                            if SAVE_CROPS:
                                save_capture_crop(rgb, (int(x1),int(y1),int(x2),int(y2)), name)

            # mark attendance
            to_mark = [n for n in set(detected_names) if n != "Unknown" and n not in present and (roster is None or n in roster)]
            if to_mark:
                mark_attendance(meeting_id, to_mark, roster=roster)
                present.update(to_mark)

        # HUD
        cv2.putText(frame, f"Present: {len(present)}", (10, 28),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255,255,255), 2, cv2.LINE_AA)

        # CHG: ตัด flip ที่ไม่ได้ใช้จริง (ลดภาระ)
        cv2.imshow("Face Attendance (press 'q' to quit)", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    log("=== App closed ===")

# ============================ ENTRY ============================
if __name__ == "__main__":
    try:
        # CHG: ตั้งค่า RTSP Sub-stream + UDP (หน่วงต่ำ) — เปลี่ยนเป็นของคุณได้
        rtsp_url = (
            "rtsp://admin:aidc1122@192.168.1.64:554/Streaming/Channels/102/"
            "?transportmode=unicast&stream=0&udp"
        )
        # ใช้เว็บแคมแทน: ใส่ rtsp_url=None
        main(meeting_id="ROOM-A_LOCAL", roster=None, cam_index=0, rtsp_url=rtsp_url)  # CHG
    except Exception:
        log("RUNTIME ERROR:\n" + traceback.format_exc())
        raise  # CHG: ป้องกัน SyntaxError ที่เดิมเขียนเป็นภาษาไทยต่อท้าย

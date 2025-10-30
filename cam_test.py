# # cam_test.py  (verbose)
# import cv2, time, sys

# print("[BOOT] Python is running:", sys.executable)

# def test(cam_index, api):
#     print(f"[INFO] Opening camera index={cam_index} with API={api} ...")
#     cap = cv2.VideoCapture(cam_index, api)
#     if not cap.isOpened():
#       print(f"[ERROR] Cannot open camera index={cam_index} (API={api})")
#       return False
#     print("[INFO] Camera opened ✅  (press q to quit)")
#     t0 = time.time()
#     while True:
#         ok, frame = cap.read()
#         if not ok:
#             print("[WARN] Failed to read frame"); break
#         cv2.imshow(f"Camera Test (index={cam_index}, API={api})", frame)
#         if cv2.waitKey(1) & 0xFF == ord('q'):
#             break
#         # safety: auto-exit after 60s to avoid zombie windows
#         if time.time() - t0 > 60:
#             print("[INFO] Auto-exit after 60s")
#             break
#     cap.release()
#     cv2.destroyAllWindows()
#     return True

# if __name__ == "__main__":
#     # ลองหลาย backend ของ Windows เผื่อบางเครื่องไม่รองรับตัวใดตัวหนึ่ง
#     apis = [cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY]
#     tried = []
#     for api in apis:
#         for idx in [0, 1, 2]:
#             tried.append((idx, api))
#             if test(idx, api):
#                 print(f"[OK] Working at index={idx}, API={api}")
#                 input("Press Enter to close...")
#                 raise SystemExit(0)
#     print("[FAIL] No camera opened with any of:", tried)
#     print("Tips:")
#     print(" - ปิด Zoom/Meet/Teams/OBS/Discord ให้หมดก่อน")
#     print(" - Windows Settings > Privacy & security > Camera: เปิดทั้งสองอัน")
#     print(" - ถ้ามีหลายกล้อง ลองสลับ index 0/1/2")
#     input("Press Enter to close...")



import os
import cv2
import numpy as np
import torch
from PIL import Image
from facenet_pytorch import MTCNN, InceptionResnetV1
import pandas as pd
import datetime
import pickle

# ============================ PATHS ============================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ARTIFACTS_DIR = os.path.join(BASE_DIR, "artifacts")
CROP_DIR = os.path.join(BASE_DIR, "crops")
EMB_DB_PATH = os.path.join(ARTIFACTS_DIR, "face_embeddings_db.pkl")
ATTENDANCE_LOG = os.path.join(ARTIFACTS_DIR, "attendance_log.csv")
os.makedirs(ARTIFACTS_DIR, exist_ok=True)
os.makedirs(CROP_DIR, exist_ok=True)

# ============================ TUNING ============================
THRESHOLD = 0.65   # similarity accept
MIN_BOX = 48       # min face box (px)
MIN_PROB = 0.85    # mtcnn detect conf
SAVE_CROPS = False # save face crops during live
FACE_LIMIT = 8     # limit faces per frame to keep batch small
USE_FP16 = False   # set True for FP16 (GPU only)

# ============================ SPEED HINTS ============================
cv2.setNumThreads(4)
torch.set_grad_enabled(False)
torch.backends.cudnn.benchmark = True
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# ============================ UTILS ============================
def timestamp():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def draw_text(img, text, org, color, scale=0.8, thickness=2):
    cv2.putText(img, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), thickness+2, cv2.LINE_AA)
    cv2.putText(img, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness, cv2.LINE_AA)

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
    return bv >= 2.0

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
        raise FileNotFoundError(f"ไม่พบฐาน embeddings: {path}")
    with open(path, "rb") as f:
        db = pickle.load(f)
    names = db["names"]
    embs = db["embs"].astype("float32")
    embs = embs / (np.linalg.norm(embs, axis=1, keepdims=True) + 1e-10)
    return names, embs

# ============================ APP ============================
def main(cam_index=0, rtsp_url=None):
    print("Using device:", DEVICE)
    
    # Load embeddings database
    try:
        name_list, emb_matrix = load_db(EMB_DB_PATH)
    except Exception as e:
        print(f"Error loading embeddings database: {e}")
        return
    
    # Precompute transpose for fast matmul (dot product)
    emb_T = emb_matrix.T  # คำนวณแทรนสโพสของเวกเตอร์ embeddings

    # Models
    mtcnn = MTCNN(
        image_size=160, margin=20, min_face_size=20,
        thresholds=[0.6, 0.7, 0.7],
        post_process=True,
        keep_all=True,             
        device=DEVICE
    )
    
    embedder = InceptionResnetV1(pretrained="vggface2").eval().to(DEVICE)

    if USE_FP16 and DEVICE.type == "cuda":
        embedder = embedder.half()

    # Camera - RTSP URL or Webcam
    if rtsp_url:
        cap = cv2.VideoCapture(rtsp_url)
    else:
        cap = cv2.VideoCapture(cam_index)

    if not cap.isOpened():
        print("Camera error: cannot open")
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 10)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 10)  # เพิ่ม buffer size


    @torch.no_grad()
    def align_faces(pil_img, boxes_np):
        if boxes_np is None or len(boxes_np) == 0:
            return None
        faces = mtcnn.extract(pil_img, boxes_np, save_path=None)
        return faces

    @torch.no_grad()
    def embed_batch(faces_tensor):
        if faces_tensor is None or faces_tensor.ndim == 0:
            return None
        if USE_FP16 and DEVICE.type == "cuda":
            faces_tensor = faces_tensor.half()
        faces_tensor = faces_tensor.to(DEVICE, non_blocking=True)
        embs = embedder(faces_tensor)
        embs = embs.detach().float().cpu().numpy()
        embs = embs / (np.linalg.norm(embs, axis=1, keepdims=True) + 1e-10)
        return embs

    present = set()
    print("=== Running. Press 'q' to exit ===")

    while True:
        ok, frame = cap.read()
        if not ok:
            print("Failed to read frame")
            break

        # ---- Detect faces (every frame) ----
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil = Image.fromarray(rgb)

        boxes, probs = mtcnn.detect(pil)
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

                kept_boxes = np.array([k[1] for k in keep], dtype=np.float32)

                # Align faces batch (GPU-friendly)
                faces_tensor = align_faces(pil, kept_boxes)
                if faces_tensor is not None and faces_tensor.ndim == 3:
                    faces_tensor = faces_tensor.unsqueeze(0)

                if faces_tensor is not None:
                    embs = embed_batch(faces_tensor)
                    if embs is not None:
                        sims = np.dot(embs, emb_T)  # คำนวณ cosine similarity
                        best_idx = np.argmax(sims, axis=1)
                        best_sc = sims[np.arange(len(best_idx)), best_idx]

                        for (x1, y1, x2, y2), j, sc in zip(kept_boxes, best_idx, best_sc):
                            name = name_list[int(j)] if float(sc) >= THRESHOLD else "Unknown"
                            detected_names.append(name)
                            color = (0, 255, 0) if name != "Unknown" else (0, 0, 255)
                            cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), color, 2)
                            draw_text(frame, f"{name}:{float(sc):.2f}", (int(x1), max(0, int(y1)-8)), color)

                            if SAVE_CROPS:
                                save_capture_crop(rgb, (int(x1), int(y1), int(x2), int(y2)), name)

            # Mark attendance (once per name)
            to_mark = [n for n in set(detected_names) if n != "Unknown" and n not in present]
            if to_mark:
                print(f"Marking attendance: {', '.join(to_mark)}")
                mark_attendance("ROOM-A_LOCAL", to_mark)
                present.update(to_mark)

        # Display frame with detected faces (without flipping)
        cv2.putText(frame, f"Present: {len(present)}", (10, 28),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2, cv2.LINE_AA)

        # No flip here
        cv2.imshow("Face Attendance (press 'q' to quit)", frame)


        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    rtsp_url = "rtsp://admin:aidc1122@192.168.1.64:554/Streaming/Channels/101/"  # Replace with your RTSP URL
    main(cam_index=0, rtsp_url=rtsp_url)  # Use RTSP URL or 0 for webcam

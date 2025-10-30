# FaceTEST.py — detect faces from IMAGE or VIDEO by path
# pip install facenet-pytorch opencv-python pillow numpy torch

import os, sys, pickle, cv2, numpy as np, torch
from PIL import Image
from facenet_pytorch import MTCNN, InceptionResnetV1

# ===== Config (ปรับได้) =====
THRESHOLD    = 0.65     # ยอมรับชื่อถ้า similarity >= ค่านี้
MIN_BOX      = 48       # กว้าง/สูงขั้นต่ำของกรอบหน้า
MIN_PROB     = 0.85     # ความมั่นใจ mtcnn.detect ขั้นต่ำ
MAX_BLUR_VAR = 2.0      # ความคมขั้นต่ำ (Var(Laplacian))
DEVICE       = torch.device("cuda" if torch.cuda.is_available() else "cpu")

def _cos_sim(a, b):
    a = a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-10)
    b = b / (np.linalg.norm(b, axis=-1, keepdims=True) + 1e-10)
    return np.dot(a, b.T)

def _pass_quality(img_rgb, box, prob=None):
    if prob is not None and prob < MIN_PROB:
        return False
    H, W = img_rgb.shape[:2]
    x1, y1, x2, y2 = [int(v) for v in box]
    x1 = max(0, min(x1, W-1)); x2 = max(0, min(x2, W-1))
    y1 = max(0, min(y1, H-1)); y2 = max(0, min(y2, H-1))
    if x2 <= x1 or y2 <= y1: return False
    if (x2-x1) < MIN_BOX or (y2-y1) < MIN_BOX: return False
    crop = img_rgb[y1:y2, x1:x2]
    if crop.size == 0: return False
    gray = cv2.cvtColor(crop, cv2.COLOR_RGB2GRAY)
    return cv2.Laplacian(gray, cv2.CV_64F).var() >= MAX_BLUR_VAR

def _draw_text(img, text, org, color, scale=0.8, thickness=2):
    cv2.putText(img, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, (0,0,0), thickness+2, cv2.LINE_AA)
    cv2.putText(img, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness, cv2.LINE_AA)

# ===== Init models & DB =====
def init_models_and_db(db_path, device: torch.device = DEVICE):
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"ไม่พบฐาน embeddings: {db_path}")
    mtcnn = MTCNN(
        image_size=160, margin=20, min_face_size=20,
        thresholds=[0.6, 0.7, 0.7], post_process=True,
        keep_all=True, device=device
    )
    embedder = InceptionResnetV1(pretrained='vggface2').eval().to(device)

    with open(db_path, "rb") as f:
        db = pickle.load(f)
    name_list = db["names"]
    emb_matrix = db["embs"].astype("float32")
    emb_matrix = emb_matrix / (np.linalg.norm(emb_matrix, axis=1, keepdims=True) + 1e-10)  # normalize
    return mtcnn, embedder, device, name_list, emb_matrix

@torch.no_grad()
def _embed_faces(embedder, faces_tensor, device):
    if faces_tensor is None: return None
    if faces_tensor.ndim == 3: faces_tensor = faces_tensor.unsqueeze(0)
    faces_tensor = faces_tensor.to(device)
    embs = embedder(faces_tensor).detach().cpu().numpy().astype("float32")
    embs = embs / (np.linalg.norm(embs, axis=1, keepdims=True) + 1e-10)
    return embs

# ===== Public API =====
@torch.no_grad()
def recognize_image(image_path, db_path, out_path=None):
    """
    ใส่รูป, ใส่ DB, (เลือก) out_path เพื่อเซฟรูป annotate
    return: results = [{'name','score','box'}]
    """
    mtcnn, embedder, device, name_list, emb_matrix = init_models_and_db(db_path)
    pil = Image.open(image_path).convert("RGB")
    rgb = np.array(pil)
    frame = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)

    boxes, probs = mtcnn.detect(pil)
    results = []
    if boxes is not None and len(boxes) > 0:
        # เตรียม batch alignment + embedding
        face_tensors, kept_boxes = [], []
        for i, b in enumerate(boxes):
            p = None if probs is None else float(probs[i])
            if not _pass_quality(rgb, b, prob=p): continue
            x1,y1,x2,y2 = [int(v) for v in b]
            ft = mtcnn(pil.crop((x1,y1,x2,y2)))
            if ft is None: continue
            if ft.ndim == 4 and ft.shape[0] == 1: ft = ft.squeeze(0)
            face_tensors.append(ft); kept_boxes.append((x1,y1,x2,y2))

        if face_tensors:
            faces = torch.stack(face_tensors, dim=0)     # [K,3,160,160]
            embs  = _embed_faces(embedder, faces, device)
            sims  = np.dot(embs, emb_matrix.T)           # (K,N)
            best_idx = np.argmax(sims, axis=1)
            best_sc  = sims[np.arange(len(best_idx)), best_idx]
            names = [name_list[j] if sc >= THRESHOLD else "Unknown" for j, sc in zip(best_idx, best_sc)]

            for (x1,y1,x2,y2), name, sc in zip(kept_boxes, names, best_sc):
                color = (0,255,0) if name != "Unknown" else (0,0,255)
                cv2.rectangle(frame, (x1,y1), (x2,y2), color, 2)
                _draw_text(frame, f"{name}:{float(sc):.2f}", (x1, max(0,y1-8)), color)
                results.append({"name": name, "score": float(sc), "box": [x1,y1,x2,y2]})

    if out_path:
        cv2.imwrite(out_path, frame)
    return results

@torch.no_grad()
def recognize_video(video_path, db_path, out_path=None, every_n_frames=1, write_annotated=True):
    """
    ใส่วิดีโอ, ใส่ DB, (เลือก) out_path เพื่อเซฟวิดีโอ annotate
    every_n_frames=1 = ประมวลผลทุกเฟรม (ถ้าช้า ลอง 2-3)
    return: out_path (ถ้าสร้าง), summary dict
    """
    mtcnn, embedder, device, name_list, emb_matrix = init_models_and_db(db_path)
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"เปิดวิดีโอไม่ได้: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    w, h = int(cap.get(3)), int(cap.get(4))
    writer = None
    if write_annotated:
        out_path = out_path or (os.path.splitext(video_path)[0] + "_annotated.mp4")
        writer = cv2.VideoWriter(out_path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))

    seen = []
    idx = 0
    while True:
        ok, frame = cap.read()
        if not ok: break
        if idx % every_n_frames != 0:
            if writer is not None: writer.write(frame)
            idx += 1; continue

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil = Image.fromarray(rgb)
        boxes, probs = mtcnn.detect(pil)

        names_this = []
        if boxes is not None and len(boxes) > 0:
            face_tensors, kept_boxes = [], []
            for i, b in enumerate(boxes):
                p = None if probs is None else float(probs[i])
                if not _pass_quality(rgb, b, prob=p): continue
                x1,y1,x2,y2 = [int(v) for v in b]
                ft = mtcnn(pil.crop((x1,y1,x2,y2)))
                if ft is None: continue
                if ft.ndim == 4 and ft.shape[0] == 1: ft = ft.squeeze(0)
                face_tensors.append(ft); kept_boxes.append((x1,y1,x2,y2))

            if face_tensors:
                faces = torch.stack(face_tensors, dim=0)
                embs  = _embed_faces(embedder, faces, device)
                sims  = np.dot(embs, emb_matrix.T)
                best_idx = np.argmax(sims, axis=1)
                best_sc  = sims[np.arange(len(best_idx)), best_idx]
                names_this = [name_list[j] if sc >= THRESHOLD else "Unknown"
                              for j, sc in zip(best_idx, best_sc)]

                for (x1,y1,x2,y2), name, sc in zip(kept_boxes, names_this, best_sc):
                    color = (0,255,0) if name != "Unknown" else (0,0,255)
                    cv2.rectangle(frame, (x1,y1), (x2,y2), color, 2)
                    _draw_text(frame, f"{name}:{float(sc):.2f}", (x1, max(0,y1-8)), color)

        seen.extend([n for n in names_this if n != "Unknown"])
        if writer is not None:
            _draw_text(frame, f"Unique: {len(set(seen))}", (10, 28), (255,255,255), 0.9, 2)
            writer.write(frame)

        idx += 1

    cap.release()
    if writer is not None: writer.release()
    summary = {"unique_names": sorted(list(set(seen))),
               "total_frames": idx,
               "output": out_path}
    return out_path, summary

# ====== CLI (รันจาก command line ได้เลย) ======
def _print_usage():
    print(
        "Usage:\n"
        "  python FaceTEST.py img <IMAGE_PATH> <DB_PATH> [OUT_IMAGE]\n"
        "  python FaceTEST.py vid <VIDEO_PATH> <DB_PATH> [OUT_VIDEO] [EVERY_N]\n"
        "\nExamples:\n"
        "  python FaceTEST.py img C:\\img\\photo.jpg C:\\model\\face_embeddings_db.pkl C:\\img\\photo_annotated.jpg\n"
        "  python FaceTEST.py vid C:\\vid\\meeting.mp4 C:\\model\\face_embeddings_db.pkl C:\\vid\\meeting_ann.mp4 2\n"
    )

if __name__ == "__main__":
    if len(sys.argv) < 4:
        _print_usage(); sys.exit(0)

    mode = sys.argv[1].lower()
    if mode == "img":
        image_path, db_path = sys.argv[2], sys.argv[3]
        out_path = sys.argv[4] if len(sys.argv) >= 5 else None
        res = recognize_image(image_path, db_path, out_path=out_path)
        print("Results:", res)
    elif mode == "vid":
        video_path, db_path = sys.argv[2], sys.argv[3]
        out_path = sys.argv[4] if len(sys.argv) >= 5 else None
        every_n = int(sys.argv[5]) if len(sys.argv) >= 6 else 1
        outv, info = recognize_video(video_path, db_path, out_path=out_path, every_n_frames=every_n)
        print("Output:", outv)
        print("Summary:", info)
    else:
        _print_usage()


#python FaceTEST.py img "C:\path\to\photo.jpg" "C:\path\to\artifacts\face_embeddings_db.pkl" "C:\path\to\photo_annotated.jpg"

#python FaceTEST.py vid "C:\path\to\meeting.mp4" "C:\path\to\artifacts\face_embeddings_db.pkl" "C:\path\to\meeting_annotated.mp4" 1


#EX
#python C:\My_Intern\FaceAttendanceLocal\FaceTEST.py img "C:\Downloads\1.jpg" "C:\My_Intern\FaceAttendanceLocal\artifacts\face_embeddings_db.pkl" "C:\Downloads\1_annotated.jpg"

#python C:\My_Intern\FaceAttendanceLocal\FaceTEST.py vid "C:\Users\GAMING\Downloads\123.mp4" "C:\My_Intern\FaceAttendanceLocal\artifacts\face_embeddings_db.pkl" "C:\Users\GAMING\Downloads\123_detect.mp4"

# # # streamlit run app_streamlit.py
# # # Face Attendance — Streamlit UI (GPU Batch Optimized + Multi‑face)
# # # - Main camera feed (left) with boxes & names
# # # - Right panel shows one-time check-in per person (timestamp + meeting/room)
# # # - Uses your existing artifacts/face_embeddings_db.pkl
# # # - Fixed for Streamlit blank page by using a non-blocking camera thread

# # import os, sys, time, datetime, pickle, threading, queue, traceback
# # import numpy as np
# # import pandas as pd
# # import cv2
# # import torch
# # from PIL import Image
# # import streamlit as st
# # from facenet_pytorch import MTCNN, InceptionResnetV1

# # # ============================ PATHS (EXE-safe) ============================
# # def base_dir():
# #     if getattr(sys, "frozen", False):  # running from PyInstaller exe
# #         return os.path.dirname(sys.executable)
# #     return os.path.dirname(os.path.abspath(__file__))

# # BASE_DIR       = base_dir()
# # ARTIFACTS_DIR  = os.path.join(BASE_DIR, "artifacts")
# # CROP_DIR       = os.path.join(BASE_DIR, "crops")
# # EMB_DB_PATH    = os.path.join(ARTIFACTS_DIR, "face_embeddings_db.pkl")
# # ATTENDANCE_LOG = os.path.join(ARTIFACTS_DIR, "attendance_log.csv")
# # APP_LOG        = os.path.join(ARTIFACTS_DIR, "app_log.txt")
# # os.makedirs(ARTIFACTS_DIR, exist_ok=True)
# # os.makedirs(CROP_DIR, exist_ok=True)

# # # ============================ TUNING (can be adjusted in sidebar) ============================
# # DEFAULTS = dict(
# #     THRESHOLD=0.65,     # similarity accept
# #     MIN_BOX=48,         # min face box (px)
# #     MIN_PROB=0.85,      # mtcnn detect conf
# #     MAX_BLUR_VAR=2.0,   # min focus (Var(Laplacian))
# #     SAVE_CROPS=False,   # save face crops during live
# #     FACE_LIMIT=8,       # limit faces per frame to keep batch small
# #     USE_FP16=False      # try FP16 (GPU only)
# # )

# # # ============================ SPEED HINTS ============================
# # cv2.setNumThreads(4)
# # torch.set_grad_enabled(False)
# # torch.backends.cudnn.benchmark = True
# # DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# # # ============================ UTILS ============================
# # def timestamp():
# #     return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# # @st.cache_data(show_spinner=False)
# # def _norm_rows(x: np.ndarray) -> np.ndarray:
# #     return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-10)

# # @st.cache_resource(show_spinner=False)
# # def load_db(path: str):
# #     if not os.path.exists(path):
# #         raise FileNotFoundError(f"ไม่พบฐาน embeddings: {path}")
# #     with open(path, "rb") as f:
# #         db = pickle.load(f)
# #     names = db["names"]
# #     embs  = db["embs"].astype("float32")
# #     embs  = _norm_rows(embs)
# #     return names, embs, embs.T  # return transpose for fast matmul

# # @st.cache_resource(show_spinner=False)
# # def load_models(use_fp16: bool):
# #     mtcnn = MTCNN(
# #         image_size=160, margin=20, min_face_size=20,
# #         thresholds=[0.6, 0.7, 0.7],
# #         post_process=True,
# #         keep_all=True,
# #         device=DEVICE
# #     )
# #     embedder = InceptionResnetV1(pretrained="vggface2").eval().to(DEVICE)
# #     if use_fp16 and DEVICE.type == "cuda":
# #         embedder = embedder.half()
# #     return mtcnn, embedder

# # @torch.no_grad()
# # def pass_quality(img_rgb, box, min_prob, min_box, max_blur, prob=None):
# #     if prob is not None and prob < min_prob:
# #         return False
# #     H, W = img_rgb.shape[:2]
# #     x1, y1, x2, y2 = [int(v) for v in box]
# #     x1 = max(0, min(x1, W-1)); x2 = max(0, min(x2, W-1))
# #     y1 = max(0, min(y1, H-1)); y2 = max(0, min(y2, H-1))
# #     if x2 <= x1 or y2 <= y1:
# #         return False
# #     w, h = x2-x1, y2-y1
# #     if w < min_box or h < min_box:
# #         return False
# #     crop = img_rgb[y1:y2, x1:x2]
# #     if crop.size == 0:
# #         return False
# #     gray = cv2.cvtColor(crop, cv2.COLOR_RGB2GRAY)
# #     bv = cv2.Laplacian(gray, cv2.CV_64F).var()
# #     return bv >= max_blur

# # @torch.no_grad()
# # def align_faces(mtcnn, pil_img, boxes_np):
# #     if boxes_np is None or len(boxes_np) == 0:
# #         return None
# #     faces = mtcnn.extract(pil_img, boxes_np, save_path=None)
# #     return faces  # CPU tensor [B,3,160,160]

# # @torch.no_grad()
# # def embed_batch(embedder, faces_tensor, use_fp16):
# #     if faces_tensor is None or faces_tensor.ndim == 0:
# #         return None
# #     if faces_tensor is not None and faces_tensor.ndim == 3:
# #         faces_tensor = faces_tensor.unsqueeze(0)
# #     if use_fp16 and DEVICE.type == "cuda":
# #         faces_tensor = faces_tensor.half()
# #     faces_tensor = faces_tensor.to(DEVICE, non_blocking=True)
# #     embs = embedder(faces_tensor)
# #     embs = embs.detach().float().cpu().numpy()
# #     embs = _norm_rows(embs)
# #     return embs

# # def save_capture_crop(rgb_np, box, name, base_dir=CROP_DIR):
# #     sub = "known" if name != "Unknown" else "unknown"
# #     save_dir = os.path.join(base_dir, sub)
# #     os.makedirs(save_dir, exist_ok=True)
# #     x1, y1, x2, y2 = [int(b) for b in box]
# #     face = Image.fromarray(rgb_np).crop((x1, y1, x2, y2))
# #     fname = f"{timestamp().replace(':','-').replace(' ','_')}_{name}.jpg"
# #     path = os.path.join(save_dir, fname)
# #     face.save(path)
# #     return path

# # def mark_attendance(meeting_id, names, roster=None, log_path=ATTENDANCE_LOG):
# #     names = [n for n in set(names) if n != "Unknown"]
# #     if roster is not None:
# #         names = [n for n in names if n in roster]
# #     if not names:
# #         return []
# #     rows = [{"timestamp": timestamp(), "meeting_id": meeting_id, "name": n, "status": "Persons"} for n in names]
# #     df_new = pd.DataFrame(rows)
# #     if os.path.exists(log_path):
# #         df_old = pd.read_csv(log_path)
# #         df_all = pd.concat([df_old, df_new], ignore_index=True).drop_duplicates(subset=["meeting_id","name"], keep="first")
# #     else:
# #         df_all = df_new.drop_duplicates(subset=["meeting_id","name"], keep="first")
# #     df_all.to_csv(log_path, index=False)
# #     return rows

# # # ============================ CAMERA WORKER (non-blocking) ============================
# # class CameraWorker:
# #     def __init__(self, cam_index:int, meeting_id:str, name_list, emb_T,
# #                  mtcnn, embedder, threshold:float, min_box:int, min_prob:float,
# #                  max_blur:float, face_limit:int, save_crops:bool, use_fp16:bool):
# #         self.cam_index = int(cam_index)
# #         self.meeting_id = meeting_id
# #         self.name_list = name_list
# #         self.emb_T = emb_T
# #         self.mtcnn = mtcnn
# #         self.embedder = embedder
# #         self.threshold = float(threshold)
# #         self.min_box = int(min_box)
# #         self.min_prob = float(min_prob)
# #         self.max_blur = float(max_blur)
# #         self.face_limit = int(face_limit)
# #         self.save_crops = bool(save_crops)
# #         self.use_fp16 = bool(use_fp16)

# #         self.present = set()
# #         self.attendance_rows = []
# #         self.last_frame = None  # BGR image
# #         self.running = False
# #         self._thread = None

# #     def start(self):
# #         if self.running:
# #             return
# #         self.running = True
# #         self._thread = threading.Thread(target=self._loop, daemon=True)
# #         self._thread.start()

# #     def stop(self):
# #         self.running = False
# #         if self._thread is not None:
# #             self._thread.join(timeout=1.0)
# #             self._thread = None

# #     def reset_attendance(self):
# #         self.present.clear()
# #         self.attendance_rows.clear()

# #     def _loop(self):
# #         cap = cv2.VideoCapture(self.cam_index, cv2.CAP_DSHOW)
# #         cap.set(cv2.CAP_PROP_FRAME_WIDTH,  640)
# #         cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
# #         cap.set(cv2.CAP_PROP_FPS, 30)
# #         if not cap.isOpened():
# #             self.running = False
# #             return
# #         try:
# #             while self.running:
# #                 ok, frame = cap.read()
# #                 if not ok:
# #                     time.sleep(0.05)
# #                     continue

# #                 # Detect & Recognize
# #                 rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
# #                 pil = Image.fromarray(rgb)
# #                 boxes, probs = self.mtcnn.detect(pil)
# #                 detected_names = []

# #                 if boxes is not None and len(boxes) > 0:
# #                     keep = []
# #                     for i, b in enumerate(boxes):
# #                         p = None if probs is None else float(probs[i])
# #                         if pass_quality(rgb, b, self.min_prob, self.min_box, self.max_blur, prob=p):
# #                             keep.append((i, b, p))

# #                     if keep:
# #                         if len(keep) > self.face_limit:
# #                             keep = sorted(keep, key=lambda x: (x[2] if x[2] is not None else 0.0), reverse=True)[:self.face_limit]
# #                         kept_boxes = np.array([k[1] for k in keep], dtype=np.float32)
# #                         faces_tensor = align_faces(self.mtcnn, pil, kept_boxes)
# #                         embs = embed_batch(self.embedder, faces_tensor, self.use_fp16) if faces_tensor is not None else None

# #                         if embs is not None:
# #                             sims = np.dot(embs, self.emb_T)  # (K,N)
# #                             best_idx = np.argmax(sims, axis=1)
# #                             best_sc  = sims[np.arange(len(best_idx)), best_idx]

# #                             for (x1,y1,x2,y2), j, sc in zip(kept_boxes, best_idx, best_sc):
# #                                 name = self.name_list[int(j)] if float(sc) >= self.threshold else "Unknown"
# #                                 detected_names.append(name)
# #                                 color = (0,255,0) if name != "Unknown" else (0,0,255)
# #                                 cv2.rectangle(frame, (int(x1),int(y1)), (int(x2),int(y2)), color, 2)
# #                                 label = f"{name}:{float(sc):.2f}"
# #                                 cv2.putText(frame, label, (int(x1), max(0, int(y1)-8)),
# #                                             cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,0,0), 2, cv2.LINE_AA)
# #                                 cv2.putText(frame, label, (int(x1), max(0, int(y1)-8)),
# #                                             cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2, cv2.LINE_AA)
# #                                 if self.save_crops:
# #                                     _ = save_capture_crop(rgb, (int(x1),int(y1),int(x2),int(y2)), name)

# #                     # mark attendance once per name
# #                     to_mark = [n for n in set(detected_names) if n != "Unknown" and n not in self.present]
# #                     if to_mark:
# #                         rows = mark_attendance(self.meeting_id, to_mark, roster=None, log_path=ATTENDANCE_LOG)
# #                         self.attendance_rows.extend(rows)
# #                         self.present.update(to_mark)

# #                 hud_text = f"Present: {len(self.present)} | Device: {DEVICE} | Meeting: {self.meeting_id}"
# #                 cv2.putText(frame, hud_text, (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2, cv2.LINE_AA)

# #                 self.last_frame = frame
# #                 time.sleep(0.01)
# #         finally:
# #             cap.release()

# # # ============================ STREAMLIT UI ============================
# # st.set_page_config(page_title="Face Attendance — Multi-face", layout="wide")

# # # Sidebar controls
# # st.sidebar.title("⚙️ Settings")
# # meeting_id = st.sidebar.text_input("Meeting/Room ID", value="ROOM-A_LOCAL")
# # cam_index  = st.sidebar.number_input("Camera index", min_value=0, step=1, value=0)
# # threshold  = st.sidebar.slider("Match threshold", 0.40, 0.95, DEFAULTS["THRESHOLD"], 0.01)
# # min_box    = st.sidebar.slider("Min face box (px)", 24, 120, DEFAULTS["MIN_BOX"], 2)
# # min_prob   = st.sidebar.slider("Min detect prob", 0.50, 0.99, DEFAULTS["MIN_PROB"], 0.01)
# # max_blur   = st.sidebar.slider("Min focus (Laplacian Var)", 0.5, 20.0, DEFAULTS["MAX_BLUR_VAR"], 0.5)
# # face_limit = st.sidebar.slider("Face limit per frame", 1, 16, DEFAULTS["FACE_LIMIT"], 1)
# # save_crops = st.sidebar.checkbox("Save face crops", value=DEFAULTS["SAVE_CROPS"])
# # use_fp16   = st.sidebar.checkbox("Use FP16 (GPU only)", value=(DEFAULTS["USE_FP16"] and torch.cuda.is_available()))

# # st.sidebar.write(":blue[Device:]", str(DEVICE))
# # with st.sidebar.expander("Embeddings DB", expanded=True):
# #     st.code(EMB_DB_PATH)

# # # Load DB & models (fail-fast with UI error)
# # try:
# #     name_list, emb_matrix, emb_T = load_db(EMB_DB_PATH)
# # except Exception as e:
# #     st.error(f"❌ เปิดฐาน embeddings ไม่ได้: {EMB_DB_PATH}{e}")
# #     st.stop()

# # mtcnn, embedder = load_models(use_fp16)

# # # Quick camera availability probe (does not block UI)
# # probe = cv2.VideoCapture(int(cam_index), cv2.CAP_DSHOW)
# # if not probe.isOpened():
# #     st.sidebar.warning("⚠️ กล้องเปิดไม่ได้ตอนนี้ — กด Start ได้แต่แนะนำให้เปลี่ยน Camera index เป็น 1/2/3 แล้วลองใหม่")
# # probe.release()

# # # Session state & worker
# # if "worker" not in st.session_state:
# #     st.session_state.worker = None
# # if "run" not in st.session_state:
# #     st.session_state.run = False

# # col_left, col_right = st.columns([2.2, 1.0])

# # with col_left:
# #     st.markdown("### 📷 Main Camera")
# #     c1, c2, c3 = st.columns(3)
# #     with c1:
# #         start = st.button("▶️ Start", type="primary")
# #     with c2:
# #         stop  = st.button("⏹️ Stop")
# #     with c3:
# #         reset = st.button("🔄 Reset Attendance")

# #     frame_placeholder = st.empty()
# #     info_placeholder  = st.empty()

# # with col_right:
# #     st.markdown("### 🧾 Checked-in (ครั้งเดียวต่อคน)")
# #     table_placeholder = st.empty()

# # # Handle buttons
# # if start:
# #     if st.session_state.worker is None:
# #         st.session_state.worker = CameraWorker(
# #             cam_index=cam_index,
# #             meeting_id=meeting_id,
# #             name_list=name_list,
# #             emb_T=emb_T,
# #             mtcnn=mtcnn,
# #             embedder=embedder,
# #             threshold=threshold,
# #             min_box=min_box,
# #             min_prob=min_prob,
# #             max_blur=max_blur,
# #             face_limit=face_limit,
# #             save_crops=save_crops,
# #             use_fp16=use_fp16,
# #         )
# #     else:
# #         # update dynamic settings
# #         w = st.session_state.worker
# #         w.meeting_id = meeting_id
# #         w.threshold  = threshold
# #         w.min_box    = min_box
# #         w.min_prob   = min_prob
# #         w.max_blur   = max_blur
# #         w.face_limit = face_limit
# #         w.save_crops = save_crops
# #     st.session_state.worker.start()
# #     st.session_state.run = True

# # if stop and st.session_state.worker is not None:
# #     st.session_state.worker.stop()
# #     st.session_state.run = False

# # if reset and st.session_state.worker is not None:
# #     st.session_state.worker.reset_attendance()
# #     st.toast("Attendance reset", icon="✅")

# # # UI refresh loop (non-blocking)
# # if st.session_state.run and st.session_state.worker is not None:
# #     # run a short-lived refresh loop for this render cycle
# #     for _ in range(3000):  # ~3000 * 0.03s ≈ 90s before next rerun
# #         w = st.session_state.worker
# #         frame = w.last_frame
# #         if frame is not None:
# #             frame_placeholder.image(frame, channels="BGR", use_column_width=True)
# #             info_placeholder.info(f"Present: {len(w.present)} | Meeting: {w.meeting_id} | Device: {DEVICE}")
# #             if len(w.attendance_rows) > 0:
# #                 df = pd.DataFrame(w.attendance_rows).sort_values("timestamp", ascending=False)
# #                 table_placeholder.dataframe(df, use_container_width=True, hide_index=True)
# #             else:
# #                 table_placeholder.info("ยังไม่มีผู้เข้าร่วมที่ถูกบันทึก")
# #         else:
# #             frame_placeholder.info("กำลังเปิดกล้อง… หากนานเกิน 5 วิ ให้ลองเปลี่ยน Camera index ใน Sidebar")
# #         time.sleep(0.03)
# #     # after the short loop, ask Streamlit to re-run to keep UI alive
# #     st.experimental_rerun()
# # else:
# #     table_placeholder.info("ยังไม่เริ่ม — กด ▶️ Start เพื่อเปิดกล้อง")

# # # Footer tips
# # with st.expander("ℹ️ Tips"):
# #     st.markdown(
# #         """
# #         - เพิ่ม/อัปเดตฐาน `artifacts/face_embeddings_db.pkl` ให้มี `{"names": [...], "embs": np.ndarray}` (embeddings ควรเป็น float32, ขนาด [N,512])
# #         - ปรับค่า **threshold/prob/blur** ถ้าจับผิด/Unknown ง่ายไป
# #         - ถ้ากล้องไม่ขึ้น ลองเปลี่ยน **Camera index** และปิดแอปที่อาจใช้กล้องอยู่ (เช่น Zoom, Teams, Line)
# #         - เปิดบันทึกผู้เข้าร่วมได้ใน `artifacts/attendance_log.csv`
# #         """
# #     )







# # =====================================================================================


# # streamlit run app_streamlit.py
# # Face Attendance — Streamlit UI (GPU Batch Optimized + Multi‑face)
# # - Main camera feed (left) with boxes & names
# # - Right panel shows one-time check-in per person (timestamp + meeting/room)
# # - Uses your existing artifacts/face_embeddings_db.pkl
# # - Fixed for Streamlit blank page by using a non-blocking camera thread

# # Face Attendance — Streamlit (Hikvision RTSP + Webcam fallback)
# # --------------------------------------------------------------
# # - Multi-face detection & recognition (MTCNN + InceptionResnetV1)
# # - Left: live camera, Right: one-time attendance table
# # - Works with Hikvision RTSP (FFMPEG backend) OR local webcam index
# # - Uses artifacts/face_embeddings_db.pkl with {"names": [...], "embs": np.ndarray(float32, [N,512])}
# # - Safe for PyInstaller (paths resolved at runtime)
# #
# # Run:
# #   pip install streamlit opencv-python facenet-pytorch torch torchvision pillow pandas
# #   streamlit run app_streamlit_full_hikvision.py
# #
# # If RTSP is flaky: switch to channel 102 (sub-stream) and ensure camera encodes H.264.

# import os, sys, time, datetime, pickle, threading
# import numpy as np
# import pandas as pd
# import cv2
# import torch
# from PIL import Image
# import streamlit as st
# from facenet_pytorch import MTCNN, InceptionResnetV1

# # ============================ PATHS (EXE-safe) ============================
# def base_dir():
#     if getattr(sys, "frozen", False):  # PyInstaller
#         return os.path.dirname(sys.executable)
#     return os.path.dirname(os.path.abspath(__file__))

# BASE_DIR       = base_dir()
# ARTIFACTS_DIR  = os.path.join(BASE_DIR, "artifacts")
# CROP_DIR       = os.path.join(BASE_DIR, "crops")
# EMB_DB_PATH    = os.path.join(ARTIFACTS_DIR, "face_embeddings_db.pkl")
# ATTENDANCE_LOG = os.path.join(ARTIFACTS_DIR, "attendance_log.csv")
# os.makedirs(ARTIFACTS_DIR, exist_ok=True)
# os.makedirs(CROP_DIR, exist_ok=True)

# # ============================ DEFAULTS ============================
# DEFAULTS = dict(
#     THRESHOLD=0.65,     # similarity accept
#     MIN_BOX=48,         # min face box (px)
#     MIN_PROB=0.85,      # mtcnn detect conf
#     MIN_FOCUS=2.0,      # Var(Laplacian) focus
#     SAVE_CROPS=False,   # save face crops during live
#     FACE_LIMIT=8,       # limit faces per frame
#     USE_FP16=False,     # GPU only
# )

# # Hardcoded RTSP as a fallback example (no trailing slash; enforce TCP)
# HARDCODED_RTSP = "rtsp://admin:aidc1122@192.168.1.64:554/Streaming/Channels/101?transportmode=tcp"

# # ============================ SPEED HINTS ============================
# cv2.setNumThreads(4)
# torch.set_grad_enabled(False)
# torch.backends.cudnn.benchmark = True
# DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# # ============================ HELPERS ============================
# @st.cache_data(show_spinner=False)
# def _norm_rows(x: np.ndarray) -> np.ndarray:
#     return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-10)

# @st.cache_resource(show_spinner=False)
# def load_db(path: str):
#     if not os.path.exists(path):
#         raise FileNotFoundError(f"ไม่พบฐาน embeddings: {path}")
#     with open(path, "rb") as f:
#         db = pickle.load(f)
#     names = db["names"]
#     embs  = db["embs"].astype("float32")
#     embs  = _norm_rows(embs)
#     return names, embs, embs.T

# @st.cache_resource(show_spinner=False)
# def load_models(use_fp16: bool):
#     mtcnn = MTCNN(
#         image_size=160, margin=20, min_face_size=20,
#         thresholds=[0.6, 0.7, 0.7],
#         post_process=True,
#         keep_all=True,
#         device=DEVICE
#     )
#     embedder = InceptionResnetV1(pretrained="vggface2").eval().to(DEVICE)
#     if use_fp16 and DEVICE.type == "cuda":
#         embedder = embedder.half()
#     return mtcnn, embedder

# @torch.no_grad()
# def pass_quality(img_rgb, box, min_prob, min_box, min_focus, prob=None):
#     if prob is not None and prob < min_prob:
#         return False
#     H, W = img_rgb.shape[:2]
#     x1, y1, x2, y2 = [int(v) for v in box]
#     x1 = max(0, min(x1, W-1)); x2 = max(0, min(x2, W-1))
#     y1 = max(0, min(y1, H-1)); y2 = max(0, min(y2, H-1))
#     if x2 <= x1 or y2 <= y1:
#         return False
#     w, h = x2-x1, y2-y1
#     if w < min_box or h < min_box:
#         return False
#     crop = img_rgb[y1:y2, x1:x2]
#     if crop.size == 0:
#         return False
#     gray = cv2.cvtColor(crop, cv2.COLOR_RGB2GRAY)
#     bv = cv2.Laplacian(gray, cv2.CV_64F).var()
#     return bv >= min_focus

# @torch.no_grad()
# def align_faces(mtcnn, pil_img, boxes_np):
#     if boxes_np is None or len(boxes_np) == 0:
#         return None
#     faces = mtcnn.extract(pil_img, boxes_np, save_path=None)
#     return faces

# @torch.no_grad()
# def embed_batch(embedder, faces_tensor, use_fp16):
#     if faces_tensor is None or getattr(faces_tensor, "ndim", 0) == 0:
#         return None
#     if faces_tensor.ndim == 3:
#         faces_tensor = faces_tensor.unsqueeze(0)
#     if use_fp16 and DEVICE.type == "cuda":
#         faces_tensor = faces_tensor.half()
#     faces_tensor = faces_tensor.to(DEVICE, non_blocking=True)
#     embs = embedder(faces_tensor)
#     embs = embs.detach().float().cpu().numpy()
#     embs = _norm_rows(embs)
#     return embs

# def timestamp():
#     return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# def save_capture_crop(rgb_np, box, name, base_dir=CROP_DIR):
#     sub = "known" if name != "Unknown" else "unknown"
#     save_dir = os.path.join(base_dir, sub)
#     os.makedirs(save_dir, exist_ok=True)
#     x1, y1, x2, y2 = [int(b) for b in box]
#     face = Image.fromarray(rgb_np).crop((x1, y1, x2, y2))
#     fname = f"{timestamp().replace(':','-').replace(' ','_')}_{name}.jpg"
#     path = os.path.join(save_dir, fname)
#     face.save(path)
#     return path

# def mark_attendance(meeting_id, names, roster=None, log_path=ATTENDANCE_LOG):
#     names = [n for n in set(names) if n != "Unknown"]
#     if roster is not None:
#         names = [n for n in names if n in roster]
#     if not names:
#         return []
#     rows = [{"timestamp": timestamp(), "meeting_id": meeting_id, "name": n, "status": "present"} for n in names]
#     df_new = pd.DataFrame(rows)
#     if os.path.exists(log_path):
#         df_old = pd.read_csv(log_path)
#         df_all = pd.concat([df_old, df_new], ignore_index=True).drop_duplicates(subset=["meeting_id","name"], keep="first")
#     else:
#         df_all = df_new.drop_duplicates(subset=["meeting_id","name"], keep="first")
#     df_all.to_csv(log_path, index=False)
#     return rows

# # ============================ CAMERA WORKER ============================
# class CameraWorker:
#     def __init__(self, source, meeting_id:str, name_list, emb_T,
#                  mtcnn, embedder, threshold:float, min_box:int, min_prob:float,
#                  min_focus:float, face_limit:int, save_crops:bool, use_fp16:bool):
#         self.source = source  # int (USB) or str (RTSP)
#         self.meeting_id = meeting_id
#         self.name_list = name_list
#         self.emb_T = emb_T
#         self.mtcnn = mtcnn
#         self.embedder = embedder
#         self.threshold = float(threshold)
#         self.min_box = int(min_box)
#         self.min_prob = float(min_prob)
#         self.min_focus = float(min_focus)
#         self.face_limit = int(face_limit)
#         self.save_crops = bool(save_crops)
#         self.use_fp16 = bool(use_fp16)

#         self.present = set()
#         self.attendance_rows = []
#         self.last_frame = None  # BGR
#         self.running = False
#         self._thread = None

#     def start(self):
#         if self.running:
#             return
#         self.running = True
#         self._thread = threading.Thread(target=self._loop, daemon=True)
#         self._thread.start()

#     def stop(self):
#         self.running = False
#         if self._thread is not None:
#             self._thread.join(timeout=1.0)
#             self._thread = None

#     def reset_attendance(self):
#         self.present.clear()
#         self.attendance_rows.clear()

#     def _open_capture(self):
#         if isinstance(self.source, int):
#             cap = cv2.VideoCapture(int(self.source), cv2.CAP_DSHOW)
#             cap.set(cv2.CAP_PROP_FRAME_WIDTH,  640)
#             cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#             cap.set(cv2.CAP_PROP_FPS, 30)
#         else:
#             # RTSP via FFMPEG backend for stability; no trailing slash in URL
#             cap = cv2.VideoCapture(str(self.source), cv2.CAP_FFMPEG)
#         return cap

#     def _loop(self):
#         cap = self._open_capture()
#         if not cap.isOpened():
#             self.running = False
#             return
#         try:
#             while self.running:
#                 ok, frame = cap.read()
#                 if not ok:
#                     time.sleep(0.05)
#                     continue

#                 rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
#                 pil = Image.fromarray(rgb)
#                 boxes, probs = self.mtcnn.detect(pil)
#                 detected_names = []

#                 if boxes is not None and len(boxes) > 0:
#                     keep = []
#                     for i, b in enumerate(boxes):
#                         p = None if probs is None else float(probs[i])
#                         if pass_quality(rgb, b, self.min_prob, self.min_box, self.min_focus, prob=p):
#                             keep.append((i, b, p))

#                     if keep:
#                         if len(keep) > self.face_limit:
#                             keep = sorted(keep, key=lambda x: (x[2] if x[2] is not None else 0.0), reverse=True)[:self.face_limit]
#                         kept_boxes = np.array([k[1] for k in keep], dtype=np.float32)
#                         faces_tensor = align_faces(self.mtcnn, pil, kept_boxes)
#                         embs = embed_batch(self.embedder, faces_tensor, self.use_fp16) if faces_tensor is not None else None

#                         if embs is not None:
#                             sims = np.dot(embs, self.emb_T)
#                             best_idx = np.argmax(sims, axis=1)
#                             best_sc  = sims[np.arange(len(best_idx)), best_idx]

#                             for (x1,y1,x2,y2), j, sc in zip(kept_boxes, best_idx, best_sc):
#                                 name = self.name_list[int(j)] if float(sc) >= self.threshold else "Unknown"
#                                 detected_names.append(name)
#                                 color = (0,255,0) if name != "Unknown" else (0,0,255)
#                                 cv2.rectangle(frame, (int(x1),int(y1)), (int(x2),int(y2)), color, 2)
#                                 label = f"{name}:{float(sc):.2f}"
#                                 cv2.putText(frame, label, (int(x1), max(0, int(y1)-8)),
#                                             cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,0,0), 2, cv2.LINE_AA)
#                                 cv2.putText(frame, label, (int(x1), max(0, int(y1)-8)),
#                                             cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2, cv2.LINE_AA)
#                                 if self.save_crops:
#                                     _ = save_capture_crop(rgb, (int(x1),int(y1),int(x2),int(y2)), name)

#                     to_mark = [n for n in set(detected_names) if n != "Unknown" and n not in self.present]
#                     if to_mark:
#                         rows = mark_attendance(self.meeting_id, to_mark, roster=None, log_path=ATTENDANCE_LOG)
#                         self.attendance_rows.extend(rows)
#                         self.present.update(to_mark)

#                 hud_text = f"Present: {len(self.present)} | Device: {DEVICE} | Meeting: {self.meeting_id}"
#                 cv2.putText(frame, hud_text, (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2, cv2.LINE_AA)

#                 self.last_frame = frame
#                 time.sleep(0.01)
#         finally:
#             cap.release()

# # ============================ STREAMLIT UI ============================
# st.set_page_config(page_title="Face Attendance — Hikvision/USB", layout="wide")

# st.sidebar.title("⚙️ Settings")

# # Toggle to choose source type
# use_rtsp = st.sidebar.toggle("Use Hikvision RTSP", value=True)

# if use_rtsp:
#     st.sidebar.subheader("Hikvision RTSP")
#     rtsp_url = st.sidebar.text_input(
#         "RTSP URL",
#         value=HARDCODED_RTSP,
#         help="ตัวอย่าง: rtsp://user:pass@IP:554/Streaming/Channels/101?transportmode=tcp (ไม่มี / ท้าย)",
#     )
#     camera_source = rtsp_url.strip()
# else:
#     cam_index = st.sidebar.number_input("Camera index (USB)", min_value=0, step=1, value=0)
#     camera_source = int(cam_index)

# meeting_id = st.sidebar.text_input("Meeting/Room ID", value="ROOM-A_LOCAL")
# threshold  = st.sidebar.slider("Match threshold", 0.40, 0.95, DEFAULTS["THRESHOLD"], 0.01)
# min_box    = st.sidebar.slider("Min face box (px)", 24, 120, DEFAULTS["MIN_BOX"], 2)
# min_prob   = st.sidebar.slider("Min detect prob", 0.50, 0.99, DEFAULTS["MIN_PROB"], 0.01)
# min_focus  = st.sidebar.slider("Min focus (Laplacian Var)", 0.5, 20.0, DEFAULTS["MIN_FOCUS"], 0.5)
# face_limit = st.sidebar.slider("Face limit per frame", 1, 16, DEFAULTS["FACE_LIMIT"], 1)
# save_crops = st.sidebar.checkbox("Save face crops", value=DEFAULTS["SAVE_CROPS"])
# use_fp16   = st.sidebar.checkbox("Use FP16 (GPU only)", value=(DEFAULTS["USE_FP16"] and torch.cuda.is_available()))

# st.sidebar.write(":blue[Device:]", str(DEVICE))
# with st.sidebar.expander("Embeddings DB", expanded=True):
#     st.code(EMB_DB_PATH)

# # Load DB & models
# try:
#     name_list, emb_matrix, emb_T = load_db(EMB_DB_PATH)
# except Exception as e:
#     st.error(f"❌ เปิดฐาน embeddings ไม่ได้: {EMB_DB_PATH}\n{e}")
#     st.stop()

# mtcnn, embedder = load_models(use_fp16)

# # Quick probe (short, non-blocking)
# if isinstance(camera_source, int):
#     probe = cv2.VideoCapture(int(camera_source), cv2.CAP_DSHOW)
# else:
#     probe = cv2.VideoCapture(str(camera_source), cv2.CAP_FFMPEG)

# if not probe.isOpened():
#     st.sidebar.warning("⚠️ เปิดกล้องไม่ได้ — ตรวจสอบ URL/Index, ลอง channel 102 (sub), หรือทดสอบใน VLC ก่อน")
# probe.release()

# # Session state
# if "worker" not in st.session_state:
#     st.session_state.worker = None
# if "run" not in st.session_state:
#     st.session_state.run = False

# col_left, col_right = st.columns([2.2, 1.0])

# with col_left:
#     st.markdown("### 📷 Main Camera")
#     c1, c2, c3 = st.columns(3)
#     with c1:
#         start = st.button("▶️ Start", type="primary")
#     with c2:
#         stop  = st.button("⏹️ Stop")
#     with c3:
#         reset = st.button("🔄 Reset Attendance")

#     frame_placeholder = st.empty()
#     info_placeholder  = st.empty()

# with col_right:
#     st.markdown("### 🧾 Checked-in (ครั้งเดียวต่อคน)")
#     table_placeholder = st.empty()

# # Handle buttons
# if start:
#     if st.session_state.worker is None:
#         st.session_state.worker = CameraWorker(
#             source=camera_source,
#             meeting_id=meeting_id,
#             name_list=name_list,
#             emb_T=emb_T,
#             mtcnn=mtcnn,
#             embedder=embedder,
#             threshold=threshold,
#             min_box=min_box,
#             min_prob=min_prob,
#             min_focus=min_focus,
#             face_limit=face_limit,
#             save_crops=save_crops,
#             use_fp16=use_fp16,
#         )
#     else:
#         w = st.session_state.worker
#         w.source     = camera_source
#         w.meeting_id = meeting_id
#         w.threshold  = threshold
#         w.min_box    = min_box
#         w.min_prob   = min_prob
#         w.min_focus  = min_focus
#         w.face_limit = face_limit
#         w.save_crops = save_crops
#     st.session_state.worker.start()
#     st.session_state.run = True

# if stop and st.session_state.worker is not None:
#     st.session_state.worker.stop()
#     st.session_state.run = False

# if reset and st.session_state.worker is not None:
#     st.session_state.worker.reset_attendance()
#     st.toast("Attendance reset", icon="✅")

# # UI refresh loop
# if st.session_state.run and st.session_state.worker is not None:
#     # ~90s refresh loop per run cycle
#     for _ in range(3000):
#         w = st.session_state.worker
#         frame = w.last_frame
#         if frame is not None:
#             frame_placeholder.image(frame, channels="BGR", use_column_width=True)
#             info_placeholder.info(f"Present: {len(w.present)} | Meeting: {w.meeting_id} | Device: {DEVICE}")
#             if len(w.attendance_rows) > 0:
#                 df = pd.DataFrame(w.attendance_rows).sort_values("timestamp", ascending=False)
#                 table_placeholder.dataframe(df, use_container_width=True, hide_index=True)
#             else:
#                 table_placeholder.info("ยังไม่มีผู้เข้าร่วมที่ถูกบันทึก")
#         else:
#             frame_placeholder.info("กำลังเปิดกล้อง… ถ้านานเกิน 5 วิ ลองเปลี่ยน Channel เป็น 102 หรือเช็ค URL")
#         time.sleep(0.03)
#     st.experimental_rerun()
# else:
#     table_placeholder.info("ยังไม่เริ่ม — กด ▶️ Start เพื่อเปิดกล้อง")

# # Tips
# with st.expander("ℹ️ Tips"):
#     st.markdown(
#         """
#         - ฐาน `artifacts/face_embeddings_db.pkl` ต้องมี `{\"names\": [...], \"embs\": np.ndarray(float32,[N,512])}`
#         - ถ้าไม่ขึ้น ลองเปลี่ยน URL เป็น `.../Channels/102?transportmode=tcp` (sub-stream) และตั้งกล้องให้เป็น **H.264**
#         - ทดสอบ RTSP ด้วย VLC ก่อนเพื่อแยกปัญหาเครือข่าย/สิทธิ์
#         - หากใช้ `opencv-python-headless` อาจไม่มี FFMPEG ให้ติดตั้ง `opencv-python` แทน
#         """
#     )


# app_streamlit.py
import os, sys, time, threading, pickle, datetime
import cv2, numpy as np, pandas as pd, torch
from PIL import Image
import streamlit as st
from facenet_pytorch import MTCNN, InceptionResnetV1

# ============================ CONFIG ============================
EMB_DB_PATH = "artifacts/face_embeddings_db.pkl"
ATTENDANCE_LOG = "artifacts/attendance_log.csv"
HARDCODED_RTSP = "rtsp://admin:aidc1122@192.168.1.64:554/Streaming/Channels/102"

DEVICE = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")

DEFAULTS = dict(
    THRESHOLD=0.65,
    MIN_BOX=40,
    MIN_PROB=0.90,
    MIN_FOCUS=2.5,
    FACE_LIMIT=8,
    SAVE_CROPS=False,
    USE_FP16=True,
)

# ============================ UTILS ============================
def log(msg: str): 
    print(msg, flush=True)

def pass_quality(rgb, box, min_prob, min_box, min_focus, prob=None):
    (x1, y1, x2, y2) = [int(v) for v in box]
    if x2 - x1 < min_box or y2 - y1 < min_box:
        return False
    if prob is not None and prob < min_prob:
        return False
    face_crop = rgb[y1:y2, x1:x2]
    if face_crop.size == 0:
        return False
    gray = cv2.cvtColor(face_crop, cv2.COLOR_RGB2GRAY)
    focus = cv2.Laplacian(gray, cv2.CV_64F).var()
    return focus >= min_focus

def save_capture_crop(rgb, box, name):
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    outdir = "crops"
    os.makedirs(outdir, exist_ok=True)
    (x1, y1, x2, y2) = [int(v) for v in box]
    crop = rgb[y1:y2, x1:x2]
    fname = os.path.join(outdir, f"{ts}_{name}.jpg")
    cv2.imwrite(fname, cv2.cvtColor(crop, cv2.COLOR_RGB2BGR))
    return fname

def load_db(path):
    with open(path, "rb") as f:
        db = pickle.load(f)

    # Case 1: list of dicts
    if isinstance(db, list):
        names = [d["name"] for d in db]
        embs = [d["embedding"] for d in db]
        emb_matrix = np.stack(embs).astype(np.float32)

    # Case 2: dict {"names": [...], "embs": np.array([...])}
    elif isinstance(db, dict) and "names" in db and "embs" in db:
        names = db["names"]
        emb_matrix = db["embs"].astype(np.float32)

    else:
        raise ValueError("Unknown DB format")

    emb_matrix = emb_matrix / (np.linalg.norm(emb_matrix, axis=1, keepdims=True) + 1e-10)
    emb_T = emb_matrix.T
    return names, emb_matrix, emb_T


def load_models(use_fp16=False):
    mtcnn = MTCNN(image_size=160, margin=0, min_face_size=20,
                  thresholds=[0.6, 0.7, 0.7], factor=0.709,
                  keep_all=True, device=DEVICE)
    embedder = InceptionResnetV1(pretrained='vggface2').eval().to(DEVICE)
    if use_fp16 and DEVICE.type == "cuda":
        embedder = embedder.half()
    return mtcnn, embedder

def align_faces(mtcnn, pil_img, boxes):
    faces = []
    for box in boxes:
        face = mtcnn.extract(pil_img, [box], save_path=None)
        if face is not None:
            faces.append(face[0])
    if not faces:
        return None
    faces = torch.stack(faces).to(DEVICE)
    return faces

def embed_batch(embedder, faces_tensor, use_fp16):
    if use_fp16 and DEVICE.type == "cuda":
        faces_tensor = faces_tensor.half()
    with torch.no_grad():
        embs = embedder(faces_tensor).detach().cpu().numpy()
    return embs

def mark_attendance(meeting_id, names, roster=None, log_path=ATTENDANCE_LOG):
    ts = datetime.datetime.now().isoformat(timespec="seconds")
    rows = []
    for n in names:
        row = dict(timestamp=ts, meeting=meeting_id, name=n)
        rows.append(row)
    if rows:
        df = pd.DataFrame(rows)
        header = not os.path.exists(log_path)
        df.to_csv(log_path, mode="a", index=False, header=header)
    return rows

# ============================ CAMERA WORKER ============================
class CameraWorker:
    def __init__(self, source, meeting_id, name_list, emb_T,
                 mtcnn, embedder, threshold, min_box, min_prob,
                 min_focus, face_limit, save_crops, use_fp16):
        self.source = source
        self.meeting_id = meeting_id
        self.name_list = name_list
        self.emb_T = emb_T
        self.mtcnn = mtcnn
        self.embedder = embedder
        self.threshold = threshold
        self.min_box = min_box
        self.min_prob = min_prob
        self.min_focus = min_focus
        self.face_limit = face_limit
        self.save_crops = save_crops
        self.use_fp16 = use_fp16

        self.present = set()
        self.attendance_rows = []
        self.last_frame = None
        self.running = False
        self._thread = None

    def start(self):
        if self.running:
            return
        self.running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self.running = False
        if self._thread is not None:
            self._thread.join(timeout=1.0)
            self._thread = None

    def reset_attendance(self):
        self.present.clear()
        self.attendance_rows.clear()

    def _loop(self):
        cap = cv2.VideoCapture(self.source, cv2.CAP_FFMPEG if isinstance(self.source, str) else cv2.CAP_DSHOW)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 25)
        if not cap.isOpened():
            self.running = False
            return

        try:
            while self.running:
                ok, frame = cap.read()
                if not ok:
                    time.sleep(0.05)
                    continue

                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                pil = Image.fromarray(rgb)
                boxes, probs = self.mtcnn.detect(pil)

                detected_names = []
                if boxes is not None and len(boxes) > 0:
                    keep = []
                    for i, b in enumerate(boxes):
                        p = None if probs is None else float(probs[i])
                        if pass_quality(rgb, b, self.min_prob, self.min_box, self.min_focus, prob=p):
                            keep.append((i, b, p))

                    if keep:
                        if len(keep) > self.face_limit:
                            keep = sorted(keep, key=lambda x: (x[2] if x[2] is not None else 0.0), reverse=True)[:self.face_limit]
                        kept_boxes = np.array([k[1] for k in keep], dtype=np.float32)
                        faces_tensor = align_faces(self.mtcnn, pil, kept_boxes)
                        embs = embed_batch(self.embedder, faces_tensor, self.use_fp16) if faces_tensor is not None else None

                        if embs is not None:
                            sims = np.dot(embs, self.emb_T)
                            best_idx = np.argmax(sims, axis=1)
                            best_sc  = sims[np.arange(len(best_idx)), best_idx]

                            for (x1,y1,x2,y2), j, sc in zip(kept_boxes, best_idx, best_sc):
                                name = self.name_list[int(j)] if float(sc) >= self.threshold else "Unknown"
                                detected_names.append(name)
                                color = (0,255,0) if name != "Unknown" else (0,0,255)
                                cv2.rectangle(frame, (int(x1),int(y1)), (int(x2),int(y2)), color, 2)
                                label = f"{name}:{float(sc):.2f}"
                                cv2.putText(frame, label, (int(x1), max(0, int(y1)-8)),
                                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,0,0), 2, cv2.LINE_AA)
                                cv2.putText(frame, label, (int(x1), max(0, int(y1)-8)),
                                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2, cv2.LINE_AA)
                                if self.save_crops:
                                    _ = save_capture_crop(rgb, (int(x1),int(y1),int(x2),int(y2)), name)

                    to_mark = [n for n in set(detected_names) if n != "Unknown" and n not in self.present]
                    if to_mark:
                        rows = mark_attendance(self.meeting_id, to_mark)
                        self.attendance_rows.extend(rows)
                        self.present.update(to_mark)

                hud = f"Persons: {len(self.present)} | Device: {DEVICE} | Meeting: {self.meeting_id}"
                cv2.putText(frame, hud, (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2, cv2.LINE_AA)

                self.last_frame = frame
                time.sleep(0.01)
        finally:
            cap.release()

# ============================ STREAMLIT UI ============================
st.set_page_config(page_title="Face Attendance — Multi-face", layout="wide")

st.sidebar.title("⚙️ Settings")
meeting_id = st.sidebar.text_input("Meeting/Room ID", value="Amazon")
source_sel = st.sidebar.text_input("Camera source (int or rtsp://)", value="0")
threshold  = st.sidebar.slider("Match threshold", 0.40, 0.95, DEFAULTS["THRESHOLD"], 0.01)
min_box    = st.sidebar.slider("Min face box (px)", 24, 120, DEFAULTS["MIN_BOX"], 2)
min_prob   = st.sidebar.slider("Min detect prob", 0.50, 0.99, DEFAULTS["MIN_PROB"], 0.01)
min_focus  = st.sidebar.slider("Min focus (Laplacian Var)", 0.5, 20.0, DEFAULTS["MIN_FOCUS"], 0.5)
face_limit = st.sidebar.slider("Face limit per frame", 1, 16, DEFAULTS["FACE_LIMIT"], 1)
save_crops = st.sidebar.checkbox("Save face crops", value=DEFAULTS["SAVE_CROPS"])
use_fp16   = st.sidebar.checkbox("Use FP16 (GPU only)", value=(DEFAULTS["USE_FP16"] and torch.cuda.is_available()))

st.sidebar.write(":blue[Device:]", str(DEVICE))
with st.sidebar.expander("Embeddings DB", expanded=True):
    st.code(EMB_DB_PATH)

# Load DB & models
try:
    name_list, emb_matrix, emb_T = load_db(EMB_DB_PATH)
except Exception as e:
    st.error(f"❌ เปิดฐาน embeddings ไม่ได้: {e}")
    st.stop()

mtcnn, embedder = load_models(use_fp16)

# Session state
if "worker" not in st.session_state:
    st.session_state.worker = None
if "run" not in st.session_state:
    st.session_state.run = False

col_left, col_right = st.columns([2.2, 1.0])

with col_left:
    st.markdown("### 📷 Main Camera by XELA")
    c1, c2, c3 = st.columns(3)
    with c1:
        start = st.button(" Start", type="primary")
    with c2:
        stop  = st.button(" Stop")
    with c3:
        reset = st.button(" Reset Attendance")

    frame_placeholder = st.empty()
    info_placeholder  = st.empty()

with col_right:
    st.markdown("### 🧾 Checked-in (First Per Person)")
    table_placeholder = st.empty()

# Handle buttons
if start:
    try:
        src = int(source_sel)
    except ValueError:
        src = source_sel.strip() if source_sel else HARDCODED_RTSP

    st.session_state.worker = CameraWorker(
        source=src,
        meeting_id=meeting_id,
        name_list=name_list,
        emb_T=emb_T,
        mtcnn=mtcnn,
        embedder=embedder,
        threshold=threshold,
        min_box=min_box,
        min_prob=min_prob,
        min_focus=min_focus,
        face_limit=face_limit,
        save_crops=save_crops,
        use_fp16=use_fp16,
    )
    st.session_state.worker.start()
    st.session_state.run = True

if stop and st.session_state.worker is not None:
    st.session_state.worker.stop()
    st.session_state.run = False

if reset and st.session_state.worker is not None:
    st.session_state.worker.reset_attendance()
    st.toast("Attendance reset", icon="✅")

# UI refresh loop
if st.session_state.run and st.session_state.worker is not None:
    for _ in range(3000):
        w = st.session_state.worker
        frame = w.last_frame
        if frame is not None:
            frame_placeholder.image(frame, channels="BGR", use_column_width=True)
            info_placeholder.info(f"Present: {len(w.present)} | Meeting: {w.meeting_id} | Device: {DEVICE}")
            if len(w.attendance_rows) > 0:
                df = pd.DataFrame(w.attendance_rows).sort_values("timestamp", ascending=False)
                table_placeholder.dataframe(df, use_container_width=True, hide_index=True)
            else:
                table_placeholder.info("no show")
        else:
            frame_placeholder.info("Opening....")
        time.sleep(0.03)
    st.experimental_rerun()
else:
    table_placeholder.info("pls — press Start Open")

# streamlit run app_streamlit.py
# rtsp://admin:aidc1122@192.168.1.64:554/Streaming/Channels/102
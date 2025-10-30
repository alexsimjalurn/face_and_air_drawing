# FastAPI Backend for Face Recognition
# รันโมเดล .pkl ผ่าน REST API

import os
import sys
import pickle
import numpy as np
import torch
from PIL import Image
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi import WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
import cv2
from facenet_pytorch import MTCNN, InceptionResnetV1
import uvicorn

# ============================ PATHS ============================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ARTIFACTS_DIR = os.path.join(BASE_DIR, "artifacts")
EMB_DB_PATH = os.path.join(ARTIFACTS_DIR, "face_embeddings_db.pkl")

# ============================ CONFIG ============================
THRESHOLD = 0.65
MIN_BOX = 48
MIN_PROB = 0.85
MAX_BLUR_VAR = 2.0
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
USE_FP16 = True

# ============================ GLOBAL MODELS ============================
mtcnn = None
embedder = None
name_list = None
emb_matrix = None
emb_T = None

def load_models():
    """Load models and database"""
    global mtcnn, embedder, name_list, emb_matrix, emb_T
    
    print(f"Loading models on {DEVICE}...")
    
    # MTCNN
    mtcnn = MTCNN(
        image_size=160, margin=20, min_face_size=20,
        thresholds=[0.6, 0.7, 0.7],
        post_process=True,
        keep_all=True,
        device=DEVICE
    )
    
    # Embedder
    embedder = InceptionResnetV1(pretrained="vggface2").eval().to(DEVICE)
    if USE_FP16 and DEVICE.type == "cuda":
        embedder = embedder.half()
    
    # Load database
    if not os.path.exists(EMB_DB_PATH):
        raise FileNotFoundError(f"Database not found: {EMB_DB_PATH}")
    
    with open(EMB_DB_PATH, "rb") as f:
        db = pickle.load(f)
    
    name_list = db["names"]
    emb_matrix = db["embs"].astype("float32")
    emb_matrix = emb_matrix / (np.linalg.norm(emb_matrix, axis=1, keepdims=True) + 1e-10)
    emb_T = emb_matrix.T
    
    print(f"Loaded {len(name_list)} faces from database")

def pass_quality(img_rgb, box, prob=None):
    """Check if face passes quality filter"""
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

@torch.no_grad()
def recognize_faces(image_bytes):
    """Recognize faces in image"""
    # Convert bytes to image
    nparr = np.frombuffer(image_bytes, np.uint8)
    img_bgr = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if img_bgr is None:
        raise ValueError("Failed to decode image")
    
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    pil_img = Image.fromarray(img_rgb)
    
    # Detect faces
    boxes, probs = mtcnn.detect(pil_img)
    
    if boxes is None or len(boxes) == 0:
        return []
    
    results = []
    
    # Filter and process faces
    valid_faces = []
    for i, box in enumerate(boxes):
        prob = None if probs is None else float(probs[i])
        if pass_quality(img_rgb, box, prob):
            valid_faces.append((box, prob))
    
    if not valid_faces:
        return []
    
    # Limit to top faces
    if len(valid_faces) > 8:
        valid_faces = sorted(valid_faces, key=lambda x: x[1] if x[1] else 0.0, reverse=True)[:8]
    
    kept_boxes = np.array([vf[0] for vf in valid_faces], dtype=np.float32)
    
    # Extract and embed faces
    faces_tensor = mtcnn.extract(pil_img, kept_boxes, save_path=None)
    
    if faces_tensor is None:
        return []
    
    if faces_tensor.ndim == 3:
        faces_tensor = faces_tensor.unsqueeze(0)
    
    # Embed batch
    if USE_FP16 and DEVICE.type == "cuda":
        faces_tensor = faces_tensor.half()
    faces_tensor = faces_tensor.to(DEVICE, non_blocking=True)
    embs = embedder(faces_tensor)
    embs = embs.detach().float().cpu().numpy()
    embs = embs / (np.linalg.norm(embs, axis=1, keepdims=True) + 1e-10)
    
    # Compare with database
    sims = np.dot(embs, emb_T)
    best_idx = np.argmax(sims, axis=1)
    best_sc = sims[np.arange(len(best_idx)), best_idx]
    
    # Build results
    for (x1, y1, x2, y2), idx, score in zip(kept_boxes, best_idx, best_sc):
        name = name_list[int(idx)] if float(score) >= THRESHOLD else "Unknown"
        results.append({
            "name": name,
            "confidence": float(score),
            "box": {
                "x1": int(x1),
                "y1": int(y1),
                "x2": int(x2),
                "y2": int(y2)
            }
        })
    
    return results

# ============================ FASTAPI APP ============================
app = FastAPI(title="Face Recognition API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # DEV: allow all for LAN testing
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================ WEBSOCKET BROADCAST ============================
class ConnectionManager:
    def __init__(self):
        self.active: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active.add(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active:
            self.active.remove(websocket)

    async def broadcast(self, message: dict):
        to_remove = []
        for ws in list(self.active):
            try:
                await ws.send_json(message)
            except Exception:
                to_remove.append(ws)
        for ws in to_remove:
            self.disconnect(ws)

manager = ConnectionManager()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    # ตรวจสอบ Origin สำหรับ WS (optional, เบาๆ)
    origin = websocket.headers.get("origin")
    if origin and origin not in ALLOWED_ORIGINS:
        await websocket.close(code=1008)
        return

    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_json()
            # data ควรมีรูปแบบ {type: 'detection', clientId, names: [...], results: [...], ts}
            if isinstance(data, dict) and data.get("type") == "detection":
                await manager.broadcast({
                    "type": "detection",
                    "clientId": data.get("clientId"),
                    "names": data.get("names", []),
                    "results": data.get("results", []),
                    "ts": data.get("ts"),
                })
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception:
        manager.disconnect(websocket)

@app.on_event("startup")
async def startup_event():
    """Initialize models on startup"""
    try:
        load_models()
        print("✅ Models loaded successfully!")
    except Exception as e:
        print(f"❌ Error loading models: {e}")
        raise

@app.get("/")
def root():
    return {"status": "ok", "message": "Face Recognition API", "device": str(DEVICE)}

@app.get("/health")
def health():
    return {"status": "healthy", "device": str(DEVICE), "faces_loaded": len(name_list) if name_list else 0}

@app.post("/recognize")
async def recognize(image: UploadFile = File(...)):
    """Recognize faces in uploaded image"""
    try:
        if not image.content_type or not image.content_type.startswith('image/'):
            raise HTTPException(status_code=400, detail="File must be an image")
        
        image_bytes = await image.read()
        results = recognize_faces(image_bytes)
        
        return JSONResponse({
            "success": True,
            "faces_detected": len(results),
            "results": results
        })
    except Exception as e:
        return JSONResponse({
            "success": False,
            "error": str(e)
        }, status_code=500)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)


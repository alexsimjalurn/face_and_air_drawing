#!/usr/bin/env python3
"""
ตรวจสอบข้อมูลในโมเดล face_embeddings_db.pkl
"""
import pickle
import numpy as np
import os

def check_model(pkl_path):
    """ตรวจสอบข้อมูลในไฟล์ pkl"""
    if not os.path.exists(pkl_path):
        print(f"❌ ไม่พบไฟล์: {pkl_path}")
        return None
    
    print(f"\n📦 กำลังตรวจสอบ: {pkl_path}")
    print("=" * 70)
    
    try:
        with open(pkl_path, 'rb') as f:
            db = pickle.load(f)
        
        # ตรวจสอบโครงสร้าง
        if isinstance(db, dict):
            # Format: {"names": [...], "embs": np.array}
            if "names" in db and "embs" in db:
                names = db["names"]
                embs = db["embs"]
                
                print(f"📊 โครงสร้าง: Dictionary (names + embs)")
                print(f"👥 จำนวนใบหน้า: {len(names)} คน")
                print(f"📐 Embedding shape: {embs.shape}")
                print(f"\n👤 รายชื่อทั้งหมด:")
                for i, name in enumerate(names, 1):
                    print(f"   {i}. {name}")
                
                return {
                    'format': 'dict',
                    'count': len(names),
                    'names': names,
                    'embs_shape': embs.shape
                }
            else:
                print(f"❌ โครงสร้าง dict ไม่ถูกต้อง: {db.keys()}")
                return None
                
        elif isinstance(db, list):
            # Format: [{"name": "...", "embedding": [...]}, ...]
            print(f"📊 โครงสร้าง: List of dicts")
            print(f"👥 จำนวนใบหน้า: {len(db)} คน")
            print(f"\n👤 รายชื่อทั้งหมด:")
            names = []
            for i, item in enumerate(db, 1):
                name = item.get("name", "Unknown")
                names.append(name)
                print(f"   {i}. {name}")
            
            return {
                'format': 'list',
                'count': len(db),
                'names': names,
                'embs_shape': f"({len(db)}, {len(db[0]['embedding'])})" if db else None
            }
        else:
            print(f"❌ โครงสร้างไม่รู้จัก: {type(db)}")
            return None
            
    except Exception as e:
        print(f"❌ เกิดข้อผิดพลาด: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    # ตรวจสอบโมเดลทั้งหมด
    model_paths = [
        "artifacts/face_embeddings_db.pkl",
        "Model 05-11-2025/face_embeddings_db.pkl",
        "Model 05-11-2025_alex/face_embeddings_db.pkl",
        "Model 01-09-2025/face_embeddings_db.pkl",
    ]
    
    results = {}
    for path in model_paths:
        result = check_model(path)
        if result:
            results[path] = result
    
    # สรุป
    print("\n" + "=" * 70)
    print("📋 สรุปโมเดลทั้งหมด:")
    print("=" * 70)
    
    for path, info in results.items():
        folder_name = os.path.dirname(path)
        if folder_name == "artifacts":
            status = "✅ กำลังใช้งาน"
        else:
            status = "💾 Backup"
        
        print(f"\n{status} {path}")
        print(f"   จำนวน: {info['count']} คน")
        print(f"   รายชื่อ: {', '.join(info['names'][:5])}{'...' if info['count'] > 5 else ''}")



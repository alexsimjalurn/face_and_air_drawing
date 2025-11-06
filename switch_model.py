#!/usr/bin/env python3
"""
สคริปต์สำหรับสลับโมเดล face_embeddings_db.pkl
"""
import shutil
import os
from datetime import datetime

def backup_current_model():
    """สำรองโมเดลปัจจุบัน"""
    current = "artifacts/face_embeddings_db.pkl"
    if os.path.exists(current):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = f"artifacts/face_embeddings_db.pkl.backup_{timestamp}"
        shutil.copy2(current, backup_path)
        print(f"✅ สำรองโมเดลเก่าไปที่: {backup_path}")
        return backup_path
    return None

def switch_model(source_path):
    """สลับโมเดล"""
    target = "artifacts/face_embeddings_db.pkl"
    
    if not os.path.exists(source_path):
        print(f"❌ ไม่พบไฟล์: {source_path}")
        return False
    
    # สำรองโมเดลเก่า
    backup_path = backup_current_model()
    
    # คัดลอกโมเดลใหม่
    shutil.copy2(source_path, target)
    print(f"✅ สลับโมเดลสำเร็จ!")
    print(f"   จาก: {source_path}")
    print(f"   ไปยัง: {target}")
    
    return True

if __name__ == "__main__":
    import sys
    
    print("=" * 70)
    print("🔄 สลับโมเดล Face Recognition")
    print("=" * 70)
    
    models = {
        "1": ("Model 05-11-2025_alex/face_embeddings_db.pkl", "386 คน - 8 คน (โมเดลใหญ่สุด)"),
        "2": ("Model 05-11-2025/face_embeddings_db.pkl", "131 คน - 4 คน"),
        "3": ("Model 01-09-2025/face_embeddings_db.pkl", "106 คน - 7 คน (โมเดลเก่า)"),
    }
    
    print("\n📋 เลือกโมเดลที่ต้องการใช้:")
    for key, (path, desc) in models.items():
        print(f"   {key}. {path}")
        print(f"      {desc}")
    
    print("\n   0. ยกเลิก")
    
    choice = input("\nเลือก (0-3): ").strip()
    
    if choice == "0":
        print("❌ ยกเลิกการสลับโมเดล")
        sys.exit(0)
    
    if choice in models:
        source_path, desc = models[choice]
        print(f"\n🔄 กำลังสลับไปใช้: {source_path}")
        print(f"   {desc}")
        
        confirm = input("\nยืนยัน? (y/n): ").strip().lower()
        if confirm == 'y':
            if switch_model(source_path):
                print("\n" + "=" * 70)
                print("✅ สำเร็จ! กรุณารีสตาร์ทแอปพลิเคชัน")
                print("=" * 70)
                print("\n📝 คำแนะนำ:")
                print("   1. หยุด FastAPI Backend (Ctrl+C)")
                print("   2. รัน: python face_api.py")
                print("   3. รีเฟรชหน้าเว็บ")
            else:
                print("\n❌ ไม่สามารถสลับโมเดลได้")
        else:
            print("❌ ยกเลิกการสลับโมเดล")
    else:
        print("❌ ตัวเลือกไม่ถูกต้อง")



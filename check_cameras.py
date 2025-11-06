#!/usr/bin/env python3
"""
สคริปต์ตรวจสอบกล้องทั้งหมดที่เชื่อมต่อกับระบบ
"""
import cv2
import sys

def check_cameras(max_cameras=10):
    """ตรวจสอบกล้องทั้งหมดที่มีในระบบ"""
    available_cameras = []
    
    print("🔍 กำลังตรวจสอบกล้องที่เชื่อมต่อในระบบ...\n")
    
    for i in range(max_cameras):
        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)  # ใช้ DSHOW สำหรับ Windows
        
        if cap.isOpened():
            # อ่าน frame เพื่อทดสอบ
            ret, frame = cap.read()
            
            if ret and frame is not None:
                # ดึงข้อมูลกล้อง
                width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                fps = int(cap.get(cv2.CAP_PROP_FPS))
                backend = cap.getBackendName()
                
                # ลอง get device name (ไม่ได้ support ใน OpenCV ทุก platform)
                try:
                    # ใน Windows ต้องใช้ DirectShow หรือ Media Foundation
                    device_name = f"Camera {i}"
                except:
                    device_name = f"Camera {i}"
                
                camera_info = {
                    'index': i,
                    'name': device_name,
                    'width': width,
                    'height': height,
                    'fps': fps,
                    'backend': backend
                }
                
                available_cameras.append(camera_info)
                
                print(f"✅ Camera Index: {i}")
                print(f"   📹 Name: {device_name}")
                print(f"   📐 Resolution: {width}x{height}")
                print(f"   🎞️  FPS: {fps}")
                print(f"   🔧 Backend: {backend}")
                print()
            
            cap.release()
    
    if not available_cameras:
        print("❌ ไม่พบกล้องในระบบ")
        print("   - ตรวจสอบว่ากล้องเสียบ USB แล้ว")
        print("   - ตรวจสอบว่าไดรเวอร์ติดตั้งถูกต้อง")
        print("   - ลองถอดแล้วเสียบกล้องใหม่")
        return []
    
    print(f"\n📊 พบกล้องทั้งหมด {len(available_cameras)} ตัว")
    print("\n" + "="*50)
    print("💡 วิธีใช้งาน:")
    print("   - ใช้ Camera Index ที่ต้องการในโค้ด")
    print("   - ตัวอย่าง: cv2.VideoCapture(1) สำหรับ Camera Index 1")
    print("="*50 + "\n")
    
    return available_cameras

if __name__ == "__main__":
    cameras = check_cameras()
    
    if cameras:
        print("\n🎯 แนะนำ:")
        print("   - Camera Index 0 มักเป็นกล้องในตัวเครื่อง")
        print("   - Camera Index 1, 2, ... มักเป็นกล้อง USB ภายนอก")
        print("   - กล้อง Rapoo น่าจะเป็น Index 1 หรือ 2")
        
        # แสดง recommendation
        if len(cameras) > 1:
            print(f"\n🔍 ถ้าต้องการใช้กล้อง Rapoo USB:")
            print(f"   ลอง Camera Index: {cameras[1]['index']} หรือสูงกว่า")
    
    sys.exit(0 if cameras else 1)


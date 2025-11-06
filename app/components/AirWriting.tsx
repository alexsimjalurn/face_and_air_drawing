'use client';

import React, { useRef, useState, useEffect, useCallback } from 'react';
import Webcam from 'react-webcam';
import { HandLandmarker, FilesetResolver, DrawingUtils } from '@mediapipe/tasks-vision';
import { Camera, CameraOff, Hand, Eraser, RefreshCw, Send, Loader2, Eye, EyeOff } from 'lucide-react';
import DrawingCanvas, { DrawingCanvasHandle } from './DrawingCanvas';
import axios from 'axios';

// API Configuration - Using lao_air_writing backend
const LAO_OCR_API = process.env.NEXT_PUBLIC_LAO_OCR_API || "http://localhost:8001";

interface AirWritingProps {
  className?: string;
}

export default function AirWriting({ className = '' }: AirWritingProps) {
  const webcamRef = useRef<Webcam>(null);
  const canvasRef = useRef<DrawingCanvasHandle>(null);
  const canvasOverlayRef = useRef<HTMLCanvasElement>(null);
  const animationRef = useRef<number>();
  
  const [isCameraOn, setIsCameraOn] = useState(true); // เปิดกล้องอัตโนมัติ
  const [isHandDetected, setIsHandDetected] = useState(false);
  const [handLandmarker, setHandLandmarker] = useState<HandLandmarker | null>(null);
  const [isInitializing, setIsInitializing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isRecognizing, setIsRecognizing] = useState(false);
  const [recognizedText, setRecognizedText] = useState<string>('');
  const [confidence, setConfidence] = useState<number>(0);
  const [showDrawingArea, setShowDrawingArea] = useState(true); // แสดงพื้นที่เขียน
  const [cursorPosition, setCursorPosition] = useState<{ x: number; y: number } | null>(null); // ตำแหน่ง cursor บน canvas
  const [showCursor, setShowCursor] = useState(true); // แสดง cursor
  const [currentColor, setCurrentColor] = useState<string>('#000000'); // สีปัจจุบัน: ดำ (เริ่มต้น)
  const [colorModeEnabled, setColorModeEnabled] = useState(false); // โหมดสี (เปิด/ปิด)
  
  // Drawing state
  const prevPointRef = useRef<{ x: number; y: number } | null>(null);
  const drawingAreaRef = useRef({
    x: 0,
    y: 0,
    width: 0,
    height: 0,
  });
  const wasFistRef = useRef<boolean>(false); // เก็บสถานะว่ากำปั้นอยู่หรือไม่

  // Initialize MediaPipe Hand Landmarker
  useEffect(() => {
    const initializeHandLandmarker = async () => {
      if (handLandmarker) return;
      
      setIsInitializing(true);
      setError(null);
      
      try {
        const vision = await FilesetResolver.forVisionTasks(
          'https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.17/wasm'
        );
        
        const landmarker = await HandLandmarker.createFromOptions(vision, {
          baseOptions: {
            modelAssetPath: '/hand_landmarker.task',
            delegate: 'GPU',
          },
          runningMode: 'VIDEO',
          numHands: 1,
          minHandDetectionConfidence: 0.3,  // ลดลงเพื่อตรวจจับมือได้ดีขึ้น
          minHandPresenceConfidence: 0.3,   // ลดลงเพื่อตรวจจับมือได้ดีขึ้น
          minTrackingConfidence: 0.3,       // ลดลงเพื่อติดตามมือได้ดีขึ้น
        });
        
        setHandLandmarker(landmarker);
        console.log('✅ Hand Landmarker initialized');
      } catch (err) {
        console.error('Error initializing Hand Landmarker:', err);
        setError('ບໍ່ສາມາດໂຫຼດ Hand Tracking ໄດ້');
      } finally {
        setIsInitializing(false);
      }
    };

    initializeHandLandmarker();

    return () => {
      if (handLandmarker) {
        handLandmarker.close();
      }
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
    };
  }, []);

  // Check if hand gesture is for drawing
  const isHandOpen = (landmarks: any[]) => {
    if (!landmarks || landmarks.length === 0) return false;
    
    const indexFingerExtended = landmarks[8].y < landmarks[6].y;
    const middleFingerExtended = landmarks[12].y < landmarks[10].y;
    const ringFingerExtended = landmarks[16].y < landmarks[14].y;
    const pinkyFingerExtended = landmarks[20].y < landmarks[18].y;
    
    // Drawing: ONLY index finger extended
    const isPointingGesture = indexFingerExtended && !middleFingerExtended && !ringFingerExtended && !pinkyFingerExtended;
    
    return !isPointingGesture;
  };

  // Detect number of extended fingers and change color
  const detectColorGesture = (landmarks: any[]) => {
    if (!landmarks || landmarks.length === 0) return null;
    
    const indexFingerExtended = landmarks[8].y < landmarks[6].y;
    const middleFingerExtended = landmarks[12].y < landmarks[10].y;
    const ringFingerExtended = landmarks[16].y < landmarks[14].y;
    const pinkyFingerExtended = landmarks[20].y < landmarks[18].y;
    
    const extendedCount = [indexFingerExtended, middleFingerExtended, ringFingerExtended, pinkyFingerExtended].filter(Boolean).length;
    
    // 2 นิ้ว = Red, 3 นิ้ว = Green, 4 นิ้ว = Blue
    if (extendedCount === 2 && indexFingerExtended && middleFingerExtended) {
      return '#FF0000'; // Red
    } else if (extendedCount === 3 && indexFingerExtended && middleFingerExtended && ringFingerExtended) {
      return '#00FF00'; // Green
    } else if (extendedCount === 4 && indexFingerExtended && middleFingerExtended && ringFingerExtended && pinkyFingerExtended) {
      return '#0000FF'; // Blue
    }
    
    return null; // ไม่เปลี่ยนสี
  };

  // Detect fist gesture (กำปั้น) - ทุกนิ้วงอ
  const isFist = (landmarks: any[]) => {
    if (!landmarks || landmarks.length === 0) return false;
    
    const indexFingerExtended = landmarks[8].y < landmarks[6].y;
    const middleFingerExtended = landmarks[12].y < landmarks[10].y;
    const ringFingerExtended = landmarks[16].y < landmarks[14].y;
    const pinkyFingerExtended = landmarks[20].y < landmarks[18].y;
    
    // กำปั้น = ไม่มีนิ้วไหนชี้ขึ้นเลย
    return !indexFingerExtended && !middleFingerExtended && !ringFingerExtended && !pinkyFingerExtended;
  };

  // Map finger position to canvas
  const mapToCanvasCoordinates = (fingerX: number, fingerY: number, videoWidth: number, videoHeight: number) => {
    if (showDrawingArea) {
      // Mode 1: จำกัดพื้นที่เขียน
      const drawArea = drawingAreaRef.current;
      
      if (
        fingerX < drawArea.x ||
        fingerX > drawArea.x + drawArea.width ||
        fingerY < drawArea.y ||
        fingerY > drawArea.y + drawArea.height
      ) {
        return null;
      }

      const relativeX = (fingerX - drawArea.x) / drawArea.width;
      const relativeY = (fingerY - drawArea.y) / drawArea.height;
      
      return {
        x: Math.round((1 - relativeX) * 640),
        y: Math.round(relativeY * 480),
      };
    } else {
      // Mode 2: เขียนได้ทั่วทั้งกล้อง
      const relativeX = fingerX / videoWidth;
      const relativeY = fingerY / videoHeight;
      
      return {
        x: Math.round((1 - relativeX) * 640),
        y: Math.round(relativeY * 480),
      };
    }
  };

  // Process video frame
  const processFrame = useCallback(async () => {
    const video = webcamRef.current?.video;
    const canvas = canvasOverlayRef.current;
    
    if (!video || !canvas || !handLandmarker || !isCameraOn) {
      animationRef.current = requestAnimationFrame(processFrame);
      return;
    }

    if (video.readyState < 2) {
      animationRef.current = requestAnimationFrame(processFrame);
      return;
    }

    const ctx = canvas.getContext('2d');
    if (!ctx) {
      animationRef.current = requestAnimationFrame(processFrame);
      return;
    }

    // Set canvas size
    if (canvas.width !== video.videoWidth || canvas.height !== video.videoHeight) {
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      
      // เพิ่มขนาดพื้นที่เขียนให้ใหญ่ขึ้นสำหรับมือใหญ่ (60% width, 70% height)
      const areaWidth = video.videoWidth * 0.6;
      const areaHeight = video.videoHeight * 0.7;
      drawingAreaRef.current = {
        x: video.videoWidth * 0.2,  // ย้ายมาทางกลางมากขึ้น
        y: video.videoHeight * 0.15, // ย้ายขึ้นเล็กน้อย
        width: areaWidth,
        height: areaHeight,
      };
    }

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Detect hands
    const startTimeMs = performance.now();
    const results = handLandmarker.detectForVideo(video, startTimeMs);
    
    const drawArea = drawingAreaRef.current;
    
    // Draw boundary (only if showDrawingArea is true)
    if (showDrawingArea) {
      ctx.strokeStyle = '#4A3AFF';
      ctx.lineWidth = 3;
      ctx.strokeRect(drawArea.x, drawArea.y, drawArea.width, drawArea.height);
      
      ctx.save();
      ctx.scale(-1, 1);
      ctx.translate(-canvas.width, 0);
      ctx.fillStyle = '#4A3AFF';
      ctx.font = '16px "Noto Sans Lao", Arial';
      const textX = canvas.width - drawArea.x - drawArea.width + 10;
      ctx.fillText('ພື້ນທີ່ຂຽນ', textX, drawArea.y - 10);
      ctx.restore();
    }

    if (results.landmarks && results.landmarks.length > 0) {
      setIsHandDetected(true);
      
      const landmarks = results.landmarks[0];
      
      // Draw hand landmarks - เพิ่มขนาดและความชัดเจน
      const drawingUtils = new DrawingUtils(ctx);
      drawingUtils.drawConnectors(
        landmarks,
        HandLandmarker.HAND_CONNECTIONS,
        { color: '#00FF00', lineWidth: 3 }  // เพิ่ม lineWidth จาก 2 เป็น 3
      );
      drawingUtils.drawLandmarks(landmarks, {
        color: '#FF0000',
        lineWidth: 2,  // เพิ่มจาก 1 เป็น 2
        radius: 5,     // เพิ่มจาก 3 เป็น 5 เพื่อเห็นชัดเจนขึ้น
      });

      const indexFingerTip = landmarks[8];
      const fingerX = indexFingerTip.x * video.videoWidth;
      const fingerY = indexFingerTip.y * video.videoHeight;
      
      // Highlight finger tip
      ctx.beginPath();
      ctx.arc(fingerX, fingerY, 8, 0, 2 * Math.PI);
      ctx.fillStyle = '#FFD700';
      ctx.fill();
      ctx.strokeStyle = '#FF6B00';
      ctx.lineWidth = 2;
      ctx.stroke();

      const handOpen = isHandOpen(landmarks);
      const isFistGesture = isFist(landmarks);
      
      // ตรวจจับกำปั้น - ลบ canvas เมื่อกำปั้น (ลบแค่ครั้งเดียวเมื่อเปลี่ยนเป็นกำปั้น)
      if (isFistGesture && !wasFistRef.current) {
        // เพิ่งกำปั้น - ลบ canvas
        canvasRef.current?.clearCanvas();
        setRecognizedText('');
        setConfidence(0);
        setCursorPosition(null);
        wasFistRef.current = true;
      } else if (!isFistGesture) {
        // ไม่ใช่กำปั้นแล้ว - รีเซ็ตสถานะ
        wasFistRef.current = false;
      }
      
      // ตรวจจับสีจากท่าทางมือ (ไม่ทำงานเมื่อกำปั้น และต้องเปิดโหมดสี)
      if (!isFistGesture && colorModeEnabled) {
        const colorFromGesture = detectColorGesture(landmarks);
        if (colorFromGesture && colorFromGesture !== currentColor) {
          setCurrentColor(colorFromGesture);
          canvasRef.current?.setColor(colorFromGesture);
        }
      }
      
      // Show status
      ctx.save();
      ctx.scale(-1, 1);
      ctx.translate(-canvas.width, 0);
      
      if (isFistGesture) {
        ctx.fillStyle = '#FF6B00';
        ctx.font = 'bold 18px "Noto Sans Lao", Arial';
        ctx.fillText('ລຶບ', 20, 40);
      } else {
        ctx.fillStyle = handOpen ? '#EF4444' : '#10b981';
        ctx.font = 'bold 18px "Noto Sans Lao", Arial';
        const statusText = handOpen ? 'ຢຸດຂຽນ' : 'ກຳລັງຂຽນ';
        ctx.fillText(statusText, 20, 40);
      }
      
      // แสดงสีปัจจุบัน
      const colorNames: { [key: string]: string } = {
        '#FF0000': 'ສີແດງ',
        '#00FF00': 'ສີຂຽວ',
        '#0000FF': 'ສີຟ້າ',
        '#000000': 'ສີດຳ'
      };
      ctx.fillStyle = currentColor;
      ctx.font = 'bold 16px "Noto Sans Lao", Arial';
      ctx.fillText(colorNames[currentColor] || 'ສີດຳ', 20, 65);
      ctx.restore();
      
      // Map and draw
      const canvasCoord = mapToCanvasCoordinates(fingerX, fingerY, video.videoWidth, video.videoHeight);
      
      // แสดง cursor ตลอดเวลาเมื่อเจอมือ (ไม่ว่าจะวาดหรือไม่)
      if (canvasCoord) {
        setCursorPosition(canvasCoord);
      }
      
      // วาดเมื่อไม่ได้ชี้นิ้ว (handOpen = false) และไม่ใช่ท่าทางเปลี่ยนสี และไม่ใช่กำปั้น
      // ตรวจสอบท่าทางเปลี่ยนสีเฉพาะเมื่อเปิดโหมดสี
      const isColorGesture = colorModeEnabled ? detectColorGesture(landmarks) !== null : false;
      if (canvasCoord && !handOpen && !isColorGesture && !isFistGesture && canvasRef.current) {
        if (!prevPointRef.current) {
          canvasRef.current.startDrawingAt(canvasCoord.x, canvasCoord.y, currentColor);
        } else {
          canvasRef.current.drawAtPoint(canvasCoord.x, canvasCoord.y, currentColor);
        }
        prevPointRef.current = canvasCoord;
      } else {
        // หยุดวาดเมื่อชี้นิ้ว, เปลี่ยนสี, หรือไม่เจอมือ
        if (prevPointRef.current && canvasRef.current) {
          canvasRef.current.stopDrawingExternal();
        }
        prevPointRef.current = null;
      }
    } else {
      setIsHandDetected(false);
      prevPointRef.current = null;
      setCursorPosition(null); // ซ่อน cursor เมื่อไม่เจอมือ
      wasFistRef.current = false; // รีเซ็ตสถานะกำปั้น
      
      ctx.save();
      ctx.scale(-1, 1);
      ctx.translate(-canvas.width, 0);
      ctx.fillStyle = '#94a3b8';
      ctx.font = '16px "Noto Sans Lao", Arial';
      ctx.fillText('ສະແດງມືໃນກ້ອງ', 20, 40);
      ctx.restore();
    }

    animationRef.current = requestAnimationFrame(processFrame);
  }, [handLandmarker, isCameraOn, showDrawingArea, currentColor, colorModeEnabled]);

  useEffect(() => {
    if (isCameraOn && handLandmarker) {
      processFrame();
    } else if (animationRef.current) {
      cancelAnimationFrame(animationRef.current);
    }

    return () => {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
    };
  }, [isCameraOn, handLandmarker, processFrame]);

  const toggleCamera = () => {
    setIsCameraOn(prev => !prev);
    if (isCameraOn) {
      setIsHandDetected(false);
      prevPointRef.current = null;
      setCursorPosition(null); // ซ่อน cursor เมื่อปิดกล้อง
    }
  };

  const handleClear = () => {
    canvasRef.current?.clearCanvas();
    setRecognizedText('');
    setConfidence(0);
    setCursorPosition(null); // ซ่อน cursor เมื่อลบ
  };

  const handleRecognize = async () => {
    if (!canvasRef.current?.hasContent()) {
      setError('ກະລຸນາເຂຍນຕົວອັກສອນກ່ອນ');
      return;
    }

    setIsRecognizing(true);
    setError(null);

    try {
      const blob = await canvasRef.current.getCanvasBlob();
      if (!blob) {
        throw new Error('Failed to get canvas image');
      }

      // Preprocess image: Convert to better quality
      const img = new Image();
      img.src = URL.createObjectURL(blob);
      
      await new Promise((resolve, reject) => {
        img.onload = resolve;
        img.onerror = reject;
      });

      // Create a new canvas with higher resolution for better OCR
      const processedCanvas = document.createElement('canvas');
      const ctx = processedCanvas.getContext('2d');
      if (!ctx) {
        throw new Error('Failed to create processing canvas');
      }

      // Increase resolution for better OCR accuracy (2x upscale)
      processedCanvas.width = img.width * 2;
      processedCanvas.height = img.height * 2;
      
      // Use better image smoothing
      ctx.imageSmoothingEnabled = true;
      ctx.imageSmoothingQuality = 'high';
      
      // Draw with white background (ensure clean background)
      ctx.fillStyle = 'white';
      ctx.fillRect(0, 0, processedCanvas.width, processedCanvas.height);
      
      // Draw the image scaled up
      ctx.drawImage(img, 0, 0, processedCanvas.width, processedCanvas.height);

      // Convert to blob with high quality JPEG
      const processedBlob = await new Promise<Blob | null>((resolve) => {
        processedCanvas.toBlob(
          (blob) => resolve(blob),
          'image/jpeg',
          0.95 // High quality JPEG (95%)
        );
      });

      if (!processedBlob) {
        throw new Error('Failed to process image');
      }

      // Clean up
      URL.revokeObjectURL(img.src);

      const formData = new FormData();
      formData.append('image', processedBlob, 'drawing.jpg');

      // เพิ่ม min_confidence parameter เพื่อให้ผลลัพธ์แม่นยำขึ้น
      const response = await axios.post(
        `${LAO_OCR_API}/api/predict?min_confidence=0.3&return_bbox=false`,
        formData,
        {
          headers: { 'Content-Type': 'multipart/form-data' },
          timeout: 15000, // เพิ่ม timeout เป็น 15 วินาที
        }
      );

      if (response.data.success) {
        const result = response.data.result;
        
        // กรองผลลัพธ์ที่มี confidence ต่ำเกินไป
        if (result.has_content && result.text && result.text.trim().length > 0) {
          setRecognizedText(result.text);
          const avgConfidence = result.confidence_scores.length > 0
            ? result.confidence_scores.reduce((a: number, b: number) => a + b, 0) / result.confidence_scores.length
            : 0;
          setConfidence(avgConfidence);
          
          // แสดง warning ถ้า confidence ต่ำ
          if (avgConfidence < 0.5) {
            setError(`⚠️ ຄວາມໝັ້ນໃຈຕ່ຳ (${(avgConfidence * 100).toFixed(0)}%) - ກະລຸນາລອງເຂຍນໃໝ່`);
          }
        } else {
          setError('ບໍ່ພົບຕົວອັກສອນໃນຮູບ - ກະລຸນາລອງເຂຍນໃໝ່');
        }
      } else {
        setError('ບໍ່ສາມາດຮູ້ຈັກຕົວອັກສອນໄດ້');
      }
    } catch (err: any) {
      console.error('OCR Error:', err);
      setError(err.response?.data?.error || 'ເກີດຂໍ້ຜິດພາດໃນການເຊື່ອມຕໍ່ OCR API');
    } finally {
      setIsRecognizing(false);
    }
  };

  return (
    <div className={`grid grid-cols-1 lg:grid-cols-2 gap-6 ${className}`}>
      {/* Left: Webcam */}
      <div className="bg-white rounded-2xl p-6 shadow-lg border border-gray-200">
        <div className="relative bg-black rounded-lg overflow-hidden aspect-[4/3] mb-4">
          {isCameraOn ? (
            <>
              <Webcam
                ref={webcamRef}
                audio={false}
                width={640}
                height={480}
                videoConstraints={{
                  width: 640,
                  height: 480,
                  facingMode: 'user',
                }}
                mirrored={true}
                className="w-full h-full object-contain"
                style={{ display: 'block' }}
              />
              <canvas
                ref={canvasOverlayRef}
                className="absolute top-0 left-0 w-full h-full"
                style={{ transform: 'scaleX(-1)' }}
              />
              {/* Hand detection indicator */}
              {isHandDetected && (
                <div className="absolute top-2 left-2 bg-green-500/80 text-white px-3 py-1 rounded-full text-sm flex items-center gap-2 z-20">
                  <div className="w-2 h-2 bg-white rounded-full animate-pulse"></div>
                  <Hand className="w-4 h-4" />
                  <span>ກວດພົບມື</span>
                </div>
              )}
            </>
          ) : (
            <div className="flex items-center justify-center h-full text-white bg-gray-900">
              <div className="text-center p-6">
                <CameraOff className="w-12 h-12 mx-auto mb-3 text-gray-500" />
                <p className="mb-2">ກ້ອງປິດຢູ່</p>
                {isInitializing && (
                  <p className="text-sm text-blue-400">⏳ ກຳລັງໂຫຼດ Hand Tracking...</p>
                )}
                {error && (
                  <p className="text-red-400 text-sm mt-2">{error}</p>
                )}
              </div>
            </div>
          )}
        </div>
        <div className="space-y-3">
          <button
            onClick={toggleCamera}
            disabled={isInitializing}
            className="w-full py-3 rounded-lg font-semibold text-white transition-all disabled:opacity-50"
            style={{ backgroundColor: isCameraOn ? '#4A3AFF' : '#9CA3AF' }}
            onMouseEnter={(e) => {
              if (!isInitializing) {
                e.currentTarget.style.backgroundColor = isCameraOn ? '#3d2ecc' : '#6B7280';
              }
            }}
            onMouseLeave={(e) => {
              if (!isInitializing) {
                e.currentTarget.style.backgroundColor = isCameraOn ? '#4A3AFF' : '#9CA3AF';
              }
            }}
          >
            {isCameraOn ? <><CameraOff className="inline w-5 h-5 mr-2" />ປິດກ້ອງ</> : <><Camera className="inline w-5 h-5 mr-2" />ເປີດກ້ອງ</>}
          </button>
          
          <button
            onClick={() => setShowDrawingArea(prev => !prev)}
            disabled={!isCameraOn}
            className="w-full py-3 rounded-lg font-semibold text-white transition-all disabled:opacity-50"
            style={{ backgroundColor: showDrawingArea ? '#4A3AFF' : '#9CA3AF' }}
            onMouseEnter={(e) => {
              if (isCameraOn) {
                e.currentTarget.style.backgroundColor = showDrawingArea ? '#3d2ecc' : '#6B7280';
              }
            }}
            onMouseLeave={(e) => {
              if (isCameraOn) {
                e.currentTarget.style.backgroundColor = showDrawingArea ? '#4A3AFF' : '#9CA3AF';
              }
            }}
          >
            {showDrawingArea ? 'ເປີດພື້ນທີ່ຂຽນ' : 'ປິດພື້ນທີ່ຂຽນ (ຂຽນໄດ້ທົ່ວກ້ອງ)'}
          </button>

          <button
            onClick={() => {
              const newMode = !colorModeEnabled;
              setColorModeEnabled(newMode);
              // ถ้าปิดโหมดสี ให้ตั้งสีเป็นสีดำ
              if (!newMode) {
                setCurrentColor('#000000');
                canvasRef.current?.setColor('#000000');
              }
            }}
            disabled={!isCameraOn}
            className="w-full py-3 rounded-lg font-semibold text-white transition-all disabled:opacity-50"
            style={{ backgroundColor: colorModeEnabled ? '#4A3AFF' : '#9CA3AF' }}
            onMouseEnter={(e) => {
              if (isCameraOn) {
                e.currentTarget.style.backgroundColor = colorModeEnabled ? '#3d2ecc' : '#6B7280';
              }
            }}
            onMouseLeave={(e) => {
              if (isCameraOn) {
                e.currentTarget.style.backgroundColor = colorModeEnabled ? '#4A3AFF' : '#9CA3AF';
              }
            }}
          >
            {colorModeEnabled ? 'ໂຫມດສີ: ເປີດ' : 'ໂຫມດສີ: ປິດ'}
          </button>
        </div>
        
        {error && (
          <div className="mt-3 bg-red-50 border border-red-200 text-red-700 p-3 rounded-lg text-sm">
            {error}
          </div>
        )}
      </div>

      {/* Right: Canvas & Results */}
      <div className="bg-white rounded-2xl p-4 shadow-lg border border-gray-200 overflow-hidden flex flex-col">
        <div className="flex items-center justify-between mb-3 flex-wrap gap-2">
          <h3 className="text-lg font-bold text-gray-900">ຜົນການຂຽນໃນອາກາດ</h3>
          {/* สีปัจจุบัน - ด้านข้าง */}
          <div className="flex items-center gap-2 px-2.5 py-1.5 bg-gray-50 rounded-lg border border-gray-200 shrink-0">
            <span className="text-xs font-semibold text-gray-600">ສີ:</span>
            <div 
              className="w-5 h-5 rounded-full border-2 border-gray-300 shadow-sm shrink-0"
              style={{ backgroundColor: currentColor }}
            ></div>
            <span className="text-xs font-bold text-gray-900 whitespace-nowrap">
              {currentColor === '#FF0000' ? 'ສີແດງ' : 
               currentColor === '#00FF00' ? 'ສີຂຽວ' : 
               currentColor === '#0000FF' ? 'ສີຟ້າ' : 'ສີດຳ'}
            </span>
          </div>
        </div>
        
        {/* Drawing Canvas with proper sizing - พอดีกับกล้อง */}
        <div className="space-y-3 flex-1 flex flex-col">
          <div className="bg-gray-50 rounded-lg p-2 border-2 border-gray-200 relative flex-shrink-0" style={{ aspectRatio: '4/3' }}>
            <div className="relative w-full h-full">
              <div className="absolute inset-0 flex items-center justify-center">
                <DrawingCanvas ref={canvasRef} width={640} height={480} />
              </div>
              {/* Cursor overlay - แสดงจุดวาด */}
              {showCursor && cursorPosition && (
                <div
                  className="absolute pointer-events-none z-10"
                  style={{
                    left: `${(cursorPosition.x / 640) * 100}%`,
                    top: `${(cursorPosition.y / 480) * 100}%`,
                    transform: 'translate(-50%, -50%)',
                  }}
                >
                  {/* จุด cursor หลัก - ใช้สีปัจจุบัน */}
                  <div 
                    className="w-3 h-3 rounded-full border border-white shadow-md"
                    style={{ backgroundColor: currentColor }}
                  ></div>
                </div>
              )}
            </div>
          </div>

          {/* Control Buttons */}
          <div className="flex gap-3">
            <button
              onClick={handleClear}
              className="flex-1 py-3 rounded-lg font-semibold text-white transition-all"
              style={{ backgroundColor: '#4A3AFF' }}
              onMouseEnter={(e) => e.currentTarget.style.backgroundColor = '#3d2ecc'}
              onMouseLeave={(e) => e.currentTarget.style.backgroundColor = '#4A3AFF'}
            >
              <Eraser className="inline w-5 h-5 mr-2" />
              ລຶບ
            </button>
            <button
              onClick={() => setShowCursor(prev => !prev)}
              className="py-3 px-4 rounded-lg font-semibold text-white transition-all shrink-0"
              style={{ backgroundColor: showCursor ? '#4A3AFF' : '#9CA3AF' }}
              onMouseEnter={(e) => {
                e.currentTarget.style.backgroundColor = showCursor ? '#3d2ecc' : '#6B7280';
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.backgroundColor = showCursor ? '#4A3AFF' : '#9CA3AF';
              }}
            >
              {showCursor ? (
                <Eye className="w-5 h-5" />
              ) : (
                <EyeOff className="w-5 h-5" />
              )}
            </button>
            <button
              onClick={handleRecognize}
              disabled={isRecognizing}
              className="flex-1 py-3 rounded-lg font-semibold text-white transition-all disabled:opacity-50"
              style={{ backgroundColor: '#4A3AFF' }}
              onMouseEnter={(e) => !isRecognizing && (e.currentTarget.style.backgroundColor = '#3d2ecc')}
              onMouseLeave={(e) => !isRecognizing && (e.currentTarget.style.backgroundColor = '#4A3AFF')}
            >
              {isRecognizing ? (
                <><Loader2 className="inline w-5 h-5 mr-2 animate-spin" />ກຳລັງປະມວນຜົນ...</>
              ) : (
                <><Send className="inline w-5 h-5 mr-2" />ຮູ້ຈຳຕົວອັກສອນ</>
              )}
            </button>
          </div>

          {/* Recognition Results */}
          {recognizedText ? (
            <div className="bg-green-50 border-2 border-green-300 rounded-lg p-4">
              <h4 className="font-bold text-green-900 mb-2">ຜົນການຮູ້ຈຳ:</h4>
              <p className="text-3xl font-bold text-green-900 mb-2">{recognizedText}</p>
              <p className="text-sm text-green-700">ຄວາມໝັ້ນໃຈ: {(confidence * 100).toFixed(1)}%</p>
            </div>
          ) : (
            <div className="bg-gray-50 border-2 border-gray-200 rounded-lg p-4 text-center text-gray-500">
              <p className="text-sm">ກະລຸນາຂຽນຕົວອັກສອນໃນກ່ອງຂຽນ ແລ້ວກົດປຸ່ມ "ຮູ້ຈຳຕົວອັກສອນ"</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}


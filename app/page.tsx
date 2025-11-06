"use client";

import { useState, useRef, useCallback, useEffect } from "react";
import { Camera, Upload, User, CheckCircle, AlertCircle, Loader2, Power, PowerOff, Square, PenTool } from "lucide-react";
import axios from "axios";
import AirWriting from "./components/AirWriting";

interface FaceResult {
  name: string;
  confidence: number;
  box: {
    x1: number;
    y1: number;
    x2: number;
    y2: number;
  };
}

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const DETECTION_INTERVAL = 500; // milliseconds (2 FPS)

export default function FaceAttendancePage() {
  const [mode, setMode] = useState<"camera" | "upload" | "air-writing">("camera");
  const [isProcessing, setIsProcessing] = useState(false);
  const [results, setResults] = useState<FaceResult[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const [isRealTimeActive, setIsRealTimeActive] = useState(true);
  const [fps, setFps] = useState(0);
  const [cameraError, setCameraError] = useState<string | null>(null);
  const [showBoxes, setShowBoxes] = useState(true);
  const [isVideoReady, setIsVideoReady] = useState(false);
  
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const overlayCanvasRef = useRef<HTMLCanvasElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const intervalRef = useRef<NodeJS.Timeout | null>(null);
  const lastFrameTimeRef = useRef<number>(0);
  const frameCountRef = useRef<number>(0);
  const fpsTimerRef = useRef<NodeJS.Timeout | null>(null);

  // Check API connection
  useEffect(() => {
    const checkConnection = async () => {
      try {
        const response = await axios.get(`${API_URL}/health`);
        setIsConnected(true);
        console.log("API connected:", response.data);
      } catch (err) {
        setIsConnected(false);
        console.error("API not connected:", err);
      }
    };
    checkConnection();
    const interval = setInterval(checkConnection, 5000); // Check every 5 seconds
    return () => clearInterval(interval);
  }, []);

  // Calculate FPS
  useEffect(() => {
    if (isRealTimeActive && mode === "camera" && isVideoReady) {
      fpsTimerRef.current = setInterval(() => {
        const currentFps = frameCountRef.current;
        setFps(currentFps);
        frameCountRef.current = 0;
      }, 1000);
    } else {
      if (fpsTimerRef.current) {
        clearInterval(fpsTimerRef.current);
        fpsTimerRef.current = null;
      }
      if (!isVideoReady) {
        setFps(0);
        frameCountRef.current = 0;
      }
    }
    return () => {
      if (fpsTimerRef.current) {
        clearInterval(fpsTimerRef.current);
        fpsTimerRef.current = null;
      }
    };
  }, [isRealTimeActive, mode, isVideoReady]);

  // Start camera
  const startCamera = useCallback(async () => {
    // Don't start if already running
    if (streamRef.current) {
      return;
    }
    
    try {
      setCameraError(null);
      
      // Request camera with lower latency settings
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { 
          width: { ideal: 640 }, 
          height: { ideal: 480 }, 
          facingMode: "user",
          frameRate: { ideal: 30 }
        }
      });
      
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        streamRef.current = stream;
        
        // Set video ready state listeners
        const setReady = () => {
          if (videoRef.current && videoRef.current.readyState >= 2) {
            setIsVideoReady(true);
            setCameraError(null);
          }
        };
        
        // Force play with better error handling
        let playPromise: Promise<void> | null = null;
        let isPlaying = false;
        
        const forcePlay = async () => {
          if (!videoRef.current || !streamRef.current || isPlaying) {
            return;
          }
          
          // If already playing, don't interrupt
          if (!videoRef.current.paused) {
            isPlaying = true;
            setReady();
            return;
          }
          
          // Cancel previous play promise if exists
          if (playPromise) {
            try {
              await playPromise;
            } catch {
              // Ignore previous play errors
            }
          }
          
          try {
            videoRef.current.muted = true;
            videoRef.current.playsInline = true;
            playPromise = videoRef.current.play();
            await playPromise;
            isPlaying = true;
            setReady();
            playPromise = null;
          } catch (playErr: any) {
            // Ignore AbortError (interrupted by new load)
            if (playErr.name === 'AbortError' || playErr.name === 'NotAllowedError') {
              // Expected errors, don't log
              return;
            }
            console.error("Play error:", playErr);
            // Only retry if not playing and not interrupted
            if (!videoRef.current.paused || videoRef.current.readyState >= 3) {
              isPlaying = true;
              setReady();
              return;
            }
          }
        };
        
        // Set up event listeners
        const playHandler = () => {
          if (videoRef.current && !videoRef.current.paused) {
            isPlaying = true;
            setReady();
          }
        };
        
        const readyHandler = () => {
          setReady();
          if (!isPlaying && videoRef.current && videoRef.current.readyState >= 2) {
            forcePlay();
          }
        };
        
        videoRef.current.addEventListener('play', playHandler);
        videoRef.current.addEventListener('playing', playHandler);
        videoRef.current.addEventListener('loadedmetadata', readyHandler);
        videoRef.current.addEventListener('canplay', readyHandler);
        videoRef.current.addEventListener('canplaythrough', readyHandler);
        videoRef.current.addEventListener('loadeddata', readyHandler);
        
        // Try play on ready events
        if (videoRef.current.readyState >= 2) {
          setIsVideoReady(true);
          forcePlay();
        } else {
          // Set ready immediately if metadata is loaded
          videoRef.current.onloadedmetadata = readyHandler;
          videoRef.current.oncanplay = readyHandler;
          videoRef.current.oncanplaythrough = readyHandler;
          videoRef.current.onloadeddata = readyHandler;
        }
        
        // Try once after a short delay
        setTimeout(() => {
          setReady();
          if (!isPlaying) forcePlay();
        }, 100);
      }
    } catch (err: any) {
      const errorMsg = err.name === 'NotAllowedError' 
        ? "ກະລຸນາອະນຸຍາດການເຂົ້າເຖິງກ້ອງໃນການຕັ້ງຄ່າຂອງບຣາວເຊີ"
        : err.name === 'NotFoundError'
        ? "ບໍ່ພົບກ້ອງ ກະລຸນາກວດສອບກ້ອງ"
        : "ບໍ່ສາມາດເຂົ້າເຖິງກ້ອງໄດ້: " + (err.message || String(err));
      
      setCameraError(errorMsg);
      setError(errorMsg);
      console.error("Camera error:", err);
    }
  }, []);

  // Stop camera
  const stopCamera = useCallback(() => {
    setIsVideoReady(false);
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
  }, []);

  // Capture frame from video
  const captureFrame = useCallback(() => {
    if (!videoRef.current || !canvasRef.current) return null;
    
    const video = videoRef.current;
    const canvas = canvasRef.current;
    const ctx = canvas.getContext("2d");
    
    if (!ctx || video.readyState !== video.HAVE_ENOUGH_DATA) return null;
    
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    ctx.drawImage(video, 0, 0);
    
    return new Promise<Blob | null>((resolve) => {
      canvas.toBlob(resolve, "image/jpeg", 0.85);
    });
  }, []);

  // Draw boxes on overlay canvas
  const drawBoxesOnCanvas = useCallback((faces: FaceResult[]) => {
    if (!overlayCanvasRef.current || !videoRef.current) return;
    
    const canvas = overlayCanvasRef.current;
    const video = videoRef.current;
    const ctx = canvas.getContext('2d');
    
    if (!ctx) return;
    
    // Match canvas size to video display size
    const rect = video.getBoundingClientRect();
    const videoWidth = video.videoWidth;
    const videoHeight = video.videoHeight;
    const displayWidth = rect.width;
    const displayHeight = rect.height;
    
    // Calculate scale factors
    const scaleX = displayWidth / videoWidth;
    const scaleY = displayHeight / videoHeight;
    
    canvas.width = displayWidth;
    canvas.height = displayHeight;
    
    // Clear canvas
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    
    // Draw boxes for each detected face
    faces.forEach((face) => {
      const { box, name, confidence } = face;
      
      // Scale box coordinates to display size
      let x1 = box.x1 * scaleX;
      const y1 = box.y1 * scaleY;
      const x2 = box.x2 * scaleX;
      const y2 = box.y2 * scaleY;
      const width = x2 - x1;
      const height = y2 - y1;

      // If the video is mirrored (CSS -scale-x-100), flip box X to match visual
      // We keep the overlay not mirrored so labels are readable
      x1 = displayWidth - (x1 + width);
      
      // Determine color based on detection
      const isKnown = name !== "Unknown";
      const color = isKnown ? '#10b981' : '#eab308'; // green or yellow
      const lineWidth = 3;
      
      // Draw box
      ctx.strokeStyle = color;
      ctx.lineWidth = lineWidth;
      ctx.strokeRect(x1, y1, width, height);
      
      // Draw label background with rounded rectangle
      const labelText = `${name} (${(confidence * 100).toFixed(0)}%)`;
      ctx.font = 'bold 14px "Noto Sans Lao", sans-serif';
      const textMetrics = ctx.measureText(labelText);
      const labelWidth = textMetrics.width + 12;
      const labelHeight = 24;
      
      // Draw rounded rectangle for label background
      const labelY = Math.max(0, y1 - labelHeight - 4);
      ctx.fillStyle = color;
      ctx.beginPath();
      // Use roundRect if available, otherwise use manual rounded rectangle
      if (ctx.roundRect) {
        ctx.roundRect(x1, labelY, labelWidth, labelHeight, 4);
      } else {
        // Manual rounded rectangle
        const radius = 4;
        ctx.moveTo(x1 + radius, labelY);
        ctx.lineTo(x1 + labelWidth - radius, labelY);
        ctx.quadraticCurveTo(x1 + labelWidth, labelY, x1 + labelWidth, labelY + radius);
        ctx.lineTo(x1 + labelWidth, labelY + labelHeight - radius);
        ctx.quadraticCurveTo(x1 + labelWidth, labelY + labelHeight, x1 + labelWidth - radius, labelY + labelHeight);
        ctx.lineTo(x1 + radius, labelY + labelHeight);
        ctx.quadraticCurveTo(x1, labelY + labelHeight, x1, labelY + labelHeight - radius);
        ctx.lineTo(x1, labelY + radius);
        ctx.quadraticCurveTo(x1, labelY, x1 + radius, labelY);
      }
      ctx.fill();
      
      // Draw label text
      ctx.fillStyle = '#ffffff';
      ctx.fillText(labelText, x1 + 6, labelY + 16);
    });
  }, []);

  // Recognize faces
  const recognizeFaces = useCallback(async (imageBlob: Blob) => {
    if (!isConnected) return;
    
    setIsProcessing(true);

    try {
      const formData = new FormData();
      formData.append("image", imageBlob, "capture.jpg");

      const response = await axios.post(`${API_URL}/recognize`, formData, {
        headers: {
          "Content-Type": "multipart/form-data",
        },
        timeout: 5000, // 5 second timeout
      });

      if (response.data.success) {
        const newResults = response.data.results || [];
        setResults(newResults);
        setError(null);
        frameCountRef.current++;
        
        // Draw boxes on overlay canvas if enabled
        if (showBoxes && mode === "camera") {
          setTimeout(() => drawBoxesOnCanvas(newResults), 50);
        }
      } else {
        setError(null); // Don't show error for real-time, just empty results
        if (!isRealTimeActive) {
          setError(response.data.error || "ເກີດຂໍ້ຜິດພັນໃນການກວດຫາໜ້າ");
        }
      }
    } catch (err: any) {
      if (!isRealTimeActive || err.code === 'ECONNABORTED') {
        setError(err.response?.data?.error || err.message || "ເກີດຂໍ້ຜິດພາດ");
      }
      console.error("Recognition error:", err);
    } finally {
      setIsProcessing(false);
    }
  }, [isConnected, isRealTimeActive, showBoxes, mode, drawBoxesOnCanvas]);

  // Real-time detection loop
  const startRealTimeDetection = useCallback(() => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
    }

    intervalRef.current = setInterval(async () => {
      if (!streamRef.current || !isRealTimeActive || mode !== "camera" || !isConnected) {
        return;
      }

      const now = Date.now();
      if (now - lastFrameTimeRef.current < DETECTION_INTERVAL) {
        return;
      }

      lastFrameTimeRef.current = now;
      
      if (isProcessing) {
        return; // Skip if still processing
      }

      const blob = await captureFrame();
      if (blob) {
        await recognizeFaces(blob);
      }
    }, DETECTION_INTERVAL);
  }, [isRealTimeActive, mode, isConnected, isProcessing, captureFrame, recognizeFaces]);

  // Handle file upload
  const handleFileUpload = useCallback(async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (!file.type.startsWith("image/")) {
      setError("ກະລຸນາອັບໂຫລດໄຟລ໌ຮູບພາບເທົ່ານັ້ນ");
      return;
    }

    await recognizeFaces(file);
  }, [recognizeFaces]);

  // Toggle real-time detection
  const toggleRealTime = useCallback(() => {
    setIsRealTimeActive(prev => !prev);
  }, []);

  // Update overlay when results change
  useEffect(() => {
    if (showBoxes && mode === "camera" && results.length > 0 && streamRef.current) {
      drawBoxesOnCanvas(results);
    } else if (overlayCanvasRef.current) {
      // Clear canvas when boxes are hidden or no results
      const ctx = overlayCanvasRef.current.getContext('2d');
      if (ctx) {
        ctx.clearRect(0, 0, overlayCanvasRef.current.width, overlayCanvasRef.current.height);
      }
    }
  }, [results, showBoxes, mode, drawBoxesOnCanvas]);

  // Update canvas size when video resizes
  useEffect(() => {
    if (!videoRef.current || !overlayCanvasRef.current) return;
    
    const updateCanvasSize = () => {
      if (!videoRef.current || !overlayCanvasRef.current) return;
      const rect = videoRef.current.getBoundingClientRect();
      overlayCanvasRef.current.width = rect.width;
      overlayCanvasRef.current.height = rect.height;
    };
    
    const resizeObserver = new ResizeObserver(updateCanvasSize);
    if (videoRef.current) {
      resizeObserver.observe(videoRef.current);
    }
    
    return () => resizeObserver.disconnect();
  }, [streamRef.current]);

  // Start/stop real-time detection
  useEffect(() => {
    if (mode === "camera" && isRealTimeActive && streamRef.current && isConnected) {
      startRealTimeDetection();
    } else {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
    }
    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
      }
    };
  }, [mode, isRealTimeActive, streamRef.current, isConnected, startRealTimeDetection]);

  // Force video play when stream is ready (with abort handling)
  useEffect(() => {
    if (videoRef.current && streamRef.current && mode === "camera") {
      const video = videoRef.current;
      let playPromise: Promise<void> | null = null;
      let intervalId: NodeJS.Timeout | null = null;
      
      const tryPlay = async () => {
        // Don't interrupt if already playing or loading
        if (!video.paused || video.readyState < 1) {
          return;
        }
        
        // Cancel previous play promise
        if (playPromise) {
          try {
            await playPromise;
          } catch {
            // Ignore AbortError
          }
        }
        
        try {
          video.muted = true;
          video.playsInline = true;
          playPromise = video.play();
          await playPromise;
          setCameraError(null);
          playPromise = null;
          // Clear interval once playing
          if (intervalId) {
            clearInterval(intervalId);
            intervalId = null;
          }
        } catch (err: any) {
          // Ignore AbortError (interrupted by new load)
          if (err.name === 'AbortError' || err.name === 'NotAllowedError') {
            return;
          }
          // Only log unexpected errors
          if (err.name !== 'NotAllowedError') {
            console.error("Video play failed:", err);
          }
          playPromise = null;
        }
      };
      
      // Try once if ready
      if (video.readyState >= 1) {
        tryPlay();
      }
      
      // Set up interval only if not playing
      if (video.paused) {
        intervalId = setInterval(() => {
          if (video.paused && streamRef.current && video.readyState >= 1) {
            tryPlay();
          } else if (!video.paused && intervalId) {
            clearInterval(intervalId);
            intervalId = null;
          }
        }, 200); // Less frequent to avoid interruption
      }
      
      return () => {
        if (intervalId) {
          clearInterval(intervalId);
        }
      };
    }
  }, [streamRef.current, mode]);

  // Start camera immediately on mount
  useEffect(() => {
    // Start camera as soon as component mounts (since default mode is "camera")
    startCamera();
    
    return () => {
      stopCamera();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []); // Run only once on mount - startCamera is stable

  // Toggle mode
  useEffect(() => {
    if (mode === "camera") {
      if (!streamRef.current) {
        startCamera();
      }
    } else {
      stopCamera();
    }
  }, [mode, startCamera, stopCamera]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      stopCamera();
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
      }
      if (fpsTimerRef.current) {
        clearInterval(fpsTimerRef.current);
      }
    };
  }, [stopCamera]);

  return (
    <div className="min-h-screen p-4 md:p-8 bg-white">
      <div className="max-w-6xl mx-auto">
        {/* Logo */}
        <div className="absolute top-4 left-4 z-30">
          <img 
            src="/images/logo.png" 
            alt="Logo" 
            className="h-24 md:h-32 w-auto object-contain"
            onLoad={(e) => {
              console.log('Logo loaded successfully');
            }}
            onError={(e) => {
              console.error('Logo failed to load:', (e.target as HTMLImageElement).src);
              // Try fallback to logo2.png
              (e.target as HTMLImageElement).src = '/images/logo2.png';
            }}
          />
        </div>
        
        {/* API Status - Top Right */}
        <div className="absolute top-4 right-4 z-30 inline-flex items-center gap-2 px-4 py-2 rounded-full bg-gray-100 border border-gray-200">
          {isConnected ? (
            <>
              <CheckCircle className="w-4 h-4 text-green-600" />
              <span className="text-sm text-gray-700">ເຊື່ອມຕໍ່ xela.API ສໍາເລັດ</span>
            </>
          ) : (
            <>
              <AlertCircle className="w-4 h-4 text-red-600" />
              <span className="text-sm text-gray-700">ບໍ່ສາມາດເຊື່ອມຕໍ່ API</span>
            </>
          )}
        </div>

        {/* Header */}
        <div className="text-center mb-8">
          <h1 className="text-4xl md:text-5xl font-bold text-gray-900 mb-2">
            ມະຫາວິທະຍາໄລແຫ່ງຊາດ - ງານວິທະຍາສາດ
          </h1>
          <p className="text-gray-600 text-lg">ພາກວິຊາ ວິທະຍາສາດຄອມພິວເຕີ ລະບົບກວດຈັບໃບໜ້າ ແລະ ລະບົບຂຽນໃນອາກາດ</p>
        </div>

        {/* Mode Toggle */}
        <div className="flex justify-center mb-6">
          <div className="bg-gray-100 rounded-full p-1 flex gap-2 border border-gray-200">
            <button
              onClick={() => setMode("camera")}
              className={`px-6 py-2 rounded-full transition-all ${
                mode === "camera"
                  ? "bg-[#4A3AFF] text-white shadow-lg"
                  : "text-gray-600 hover:text-gray-900"
              }`}
            >
              <Camera className="w-5 h-5 inline mr-2" />
              ກວດຈັບໃບໜ້າ
            </button>
            {/* Temporarily hidden - Upload button */}
            {/* <button
              onClick={() => setMode("upload")}
              className={`px-6 py-2 rounded-full transition-all ${
                mode === "upload"
                  ? "bg-[#4A3AFF] text-white shadow-lg"
                  : "text-gray-600 hover:text-gray-900"
              }`}
            >
              <Upload className="w-5 h-5 inline mr-2" />
              ອັບໂຫລດຮູບ
            </button> */}
            <button
              onClick={() => setMode("air-writing")}
              className={`px-6 py-2 rounded-full transition-all ${
                mode === "air-writing"
                  ? "bg-[#4A3AFF] text-white shadow-lg"
                  : "text-gray-600 hover:text-gray-900"
              }`}
            >
              <PenTool className="w-5 h-5 inline mr-2" />
              ຂຽນໃນອາກາດ
            </button>
          </div>
        </div>

        {/* Main Content */}
        {mode === "air-writing" ? (
          /* Air Writing Mode - Full Width */
          <AirWriting />
        ) : (
          /* Face Recognition Mode - Grid Layout */
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Left: Camera/Upload Area */}
          <div className="bg-white rounded-2xl p-6 shadow-lg border border-gray-200">
            {mode === "camera" ? (
              <div className="space-y-4">
                <div className="relative bg-black rounded-lg overflow-hidden aspect-video">
                  <video
                    ref={videoRef}
                    autoPlay
                    playsInline
                    muted
                    className="w-full h-full object-cover transform -scale-x-100"
                  />
                  <canvas ref={canvasRef} className="hidden" />
                  {/* Overlay canvas for drawing boxes */}
                  <canvas
                    ref={overlayCanvasRef}
                    className="absolute inset-0 w-full h-full pointer-events-none"
                    style={{ imageRendering: 'pixelated' }}
                  />
                  
                  {/* Loading or Error State */}
                  {(!isVideoReady || cameraError) && (
                    <div className="absolute inset-0 flex flex-col items-center justify-center text-white bg-gray-900 p-4 z-10">
                      {!isVideoReady && !cameraError && (
                        <>
                          <Loader2 className="w-8 h-8 animate-spin mb-2" />
                          <p className="text-sm">ກຳລັງເຂົ້າເຖິງກ້ອງ...</p>
                        </>
                      )}
                      {cameraError && (
                        <>
                          <AlertCircle className="w-12 h-12 mb-3 text-red-400" />
                          <p className="text-sm text-center mb-4">{cameraError}</p>
                          <button
                            onClick={startCamera}
                            className="bg-[#4A3AFF] text-white px-4 py-2 rounded-lg text-sm hover:bg-[#3d2ecc] transition-colors"
                          >
                            ລອງໃໝ່ອີກຄັ້ງ
                          </button>
                        </>
                      )}
                    </div>
                  )}
                  
                  {/* Real-time overlay - Always show when video is ready */}
                  {isVideoReady && !cameraError && (
                    <div className="absolute top-2 left-2 bg-black/50 text-white px-3 py-1 rounded-full text-sm flex items-center gap-2 z-20">
                      <div className={`w-2 h-2 rounded-full ${isRealTimeActive ? 'bg-green-400 animate-pulse' : 'bg-gray-400'}`} />
                      <span>ເວລາຈິງ: {fps} FPS</span>
                    </div>
                  )}
                </div>
                
                {/* Controls Row */}
                <div className="flex gap-3">
                  {/* Real-time Toggle Button */}
                  <button
                    onClick={toggleRealTime}
                    disabled={!streamRef.current || !isConnected || !!cameraError}
                    className={`flex-1 py-3 rounded-lg font-semibold transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2 ${
                      isRealTimeActive
                        ? "bg-[#4A3AFF] text-white hover:bg-[#3d2ecc]"
                        : "bg-gray-200 text-gray-700 hover:bg-gray-300"
                    }`}
                  >
                    {isRealTimeActive ? (
                      <>
                        <Power className="w-5 h-5" />
                        ເປີດກ້ອງ
                      </>
                    ) : (
                      <>
                        <PowerOff className="w-5 h-5" />
                        ປິດກ້ອງ
                      </>
                    )}
                  </button>
                  
                  {/* Show Boxes Toggle Button */}
                  <button
                    onClick={() => setShowBoxes(prev => !prev)}
                    disabled={!streamRef.current || !!cameraError}
                    className={`flex-1 py-3 rounded-lg font-semibold transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2 ${
                      showBoxes
                        ? "bg-green-500 text-white hover:bg-green-600"
                        : "bg-gray-200 text-gray-700 hover:bg-gray-300"
                    }`}
                  >
                    {showBoxes ? (
                      <>
                         ເປີດການສະແດງ Box ຮອບໜ້າ
                      </>
                    ) : (
                      <>
                         ປິດການສະແດງ Box ຮອບໜ້າ
                      </>
                    )}
                  </button>
                </div>
                
                {/* Retry Button */}
                {cameraError && (
                  <button
                    onClick={startCamera}
                    className="w-full py-2 rounded-lg font-semibold bg-gray-200 text-gray-700 hover:bg-gray-300 transition-colors flex items-center justify-center gap-2"
                  >
                    <Camera className="w-5 h-5" />
                    ເປີດກ້ອງອີກຄັ້ງ
                  </button>
                )}
              </div>
            ) : (
              <div className="space-y-4">
                <div className="border-2 border-dashed border-gray-300 rounded-lg p-12 text-center hover:border-[#4A3AFF] transition-colors">
                  <Upload className="w-16 h-16 mx-auto mb-4 text-gray-400" />
                  <p className="text-gray-700 mb-4">ອັບໂຫລດຮູບພາບເພື່ອກວດສອບ</p>
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept="image/*"
                    onChange={handleFileUpload}
                    className="hidden"
                  />
                  <button
                    onClick={() => fileInputRef.current?.click()}
                    disabled={isProcessing}
                    className="bg-[#4A3AFF] text-white px-6 py-2 rounded-lg font-semibold hover:bg-[#3d2ecc] transition-colors disabled:opacity-50"
                  >
                    ເລືອກໄຟລ໌
                  </button>
                </div>
                {isProcessing && (
                  <div className="text-center text-gray-600">
                    <Loader2 className="w-8 h-8 animate-spin mx-auto mb-2" />
                    <p>ກຳລັງປະມວນຜົນ...</p>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Right: Results */}
          <div className="bg-white rounded-2xl p-6 shadow-lg border border-gray-200">
            <h2 className="text-2xl font-bold text-gray-900 mb-4 flex items-center gap-2">
              <User className="w-6 h-6" />
              ຜົນການກວດສອບ
            </h2>

            {error && (
              <div className="bg-red-50 border border-red-200 text-red-700 p-4 rounded-lg mb-4 flex items-start gap-2">
                <AlertCircle className="w-5 h-5 mt-0.5 flex-shrink-0" />
                <p>{error}</p>
              </div>
            )}

            {results.length === 0 && !error && !isProcessing && (
              <div className="text-center py-12 text-gray-500">
                <User className="w-16 h-16 mx-auto mb-4 opacity-50" />
                <p>ຍັງບໍ່ມີການກວດສອບ</p>
                <p className="text-sm mt-2">
                  {mode === "camera" 
                    ? "ລໍຖ້າການກວດຫາໜ້າແບບເວລາຈິງ..." 
                    : "ກະລຸນາອັບໂຫລດຮູບພາບ"}
                </p>
              </div>
            )}

            {results.length > 0 && (
              <div className="space-y-3 max-h-[500px] overflow-y-auto">
                {results.map((result, index) => {
                  // Get image URL if name is detected (not Unknown)
                  // Try multiple variations of the name
                  const getImageUrl = (name: string) => {
                    if (name === "Unknown") return null;
                    
                    // Trim whitespace and normalize
                    const trimmedName = name.trim();
                    const nameLower = trimmedName.toLowerCase();
                    
                    // Special cases for specific names - use exact filename
                    if (nameLower === "alexsavanh" || nameLower.includes("alexsavanh")) {
                      return `/images/Alexsavanh.png`;
                    }
                    if (nameLower === "phonesai" || nameLower.includes("phonesai")) {
                      return `/images/Phonesai.png`;
                    }
                    
                    // For other names, try variations:
                    // 1. Exact case: /images/Name.png
                    // 2. Lowercase: /images/name.png
                    return `/images/${trimmedName}.png`;
                  };
                  
                  const imageUrl = getImageUrl(result.name);
                  
                  return (
                    <div
                      key={index}
                      className={`p-4 rounded-lg border-2 ${
                        result.name !== "Unknown"
                          ? "bg-green-50 border-green-300 text-green-900"
                          : "bg-red-50 border-red-300 text-red-900"
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3 flex-1">
                          {result.name !== "Unknown" ? (
                            <>
                              {imageUrl ? (
                                <div className="relative flex-shrink-0">
                                  <img
                                    key={`${result.name}-${index}`}
                                    src={imageUrl}
                                    alt={result.name}
                                    className="w-16 h-16 rounded-full object-cover border-2 border-green-500"
                                    onError={(e) => {
                                      const failedSrc = e.currentTarget.src;
                                      console.error('Failed to load image:', failedSrc, 'for name:', result.name);
                                      // Try fallback variations
                                      const nameLower = result.name.toLowerCase().trim();
                                      if (nameLower === "alexsavanh" || nameLower.includes("alexsavanh")) {
                                        e.currentTarget.src = '/images/Alexsavanh.png';
                                      } else if (nameLower === "phonesai" || nameLower.includes("phonesai")) {
                                        e.currentTarget.src = '/images/Phonesai.png';
                                      } else {
                                        // Try API route as fallback
                                        e.currentTarget.src = `/api/image/${encodeURIComponent(result.name.toLowerCase().trim() + '.png')}`;
                                      }
                                    }}
                                    onLoad={() => {
                                      console.log('Image loaded successfully:', result.name);
                                    }}
                                  />
                                  <CheckCircle className="w-5 h-5 text-green-600 absolute -bottom-1 -right-1 bg-white rounded-full border-2 border-white" />
                                </div>
                              ) : (
                                <CheckCircle className="w-6 h-6 text-green-600 flex-shrink-0" />
                              )}
                            </>
                          ) : (
                            <AlertCircle className="w-6 h-6 text-red-600 flex-shrink-0" />
                          )}
                          <div className="flex-1 min-w-0">
                            <p className="font-bold text-lg truncate">{result.name}</p>
                            <p className="text-sm opacity-80">
                              ຄວາມໝັ້ນໃຈ: {(result.confidence * 100).toFixed(1)}%
                            </p>
                          </div>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}

            {isProcessing && results.length === 0 && (
              <div className="text-center py-8 text-gray-500">
                <Loader2 className="w-8 h-8 animate-spin mx-auto mb-2" />
                <p>ກຳລັງກວດຫາ...</p>
              </div>
            )}
          </div>
        </div>
        )}

        {/* Footer Info */}
        <div className="mt-6 text-center text-gray-500 text-sm">
          <p>ລະບົບກວດຈັບໃບໜ້າໂດຍໃຊ້ໂມເດລ alex4CS3.pkl ແລະ FastAPI Backend</p>
        </div>
      </div>
    </div>
  );
}

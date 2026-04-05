"use client";

import { useEffect, useRef } from "react";
import * as faceapi from "face-api.js";

export default function Camera() {
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    async function start() {
      // Load AI models
      await faceapi.nets.tinyFaceDetector.loadFromUri("/models");

      // Start camera
      const stream = await navigator.mediaDevices.getUserMedia({ video: true });
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }

      videoRef.current?.addEventListener("play", () => {
        const canvas = canvasRef.current;
        const video = videoRef.current;

        if (!canvas || !video) return;

        const displaySize = {
          width: video.width || 320,
          height: video.height || 240,
        };

        faceapi.matchDimensions(canvas, displaySize);

        setInterval(async () => {
          const detections = await faceapi.detectAllFaces(
            video,
            new faceapi.TinyFaceDetectorOptions()
          );

          const resized = faceapi.resizeResults(detections, displaySize);

          const ctx = canvas.getContext("2d");
          ctx?.clearRect(0, 0, canvas.width, canvas.height);

          faceapi.draw.drawDetections(canvas, resized);
        }, 100);
      });
    }

    start();
  }, []);

  return (
    <div style={{ textAlign: "center" }}>
      <h2>🧠 Face Detection Active</h2>

      <div style={{ position: "relative" }}>
        <video
          ref={videoRef}
          autoPlay
          playsInline
          width="320"
          height="240"
          style={{ borderRadius: "10px" }}
        />

        <canvas
          ref={canvasRef}
          width="320"
          height="240"
          style={{
            position: "absolute",
            top: 0,
            left: 0,
          }}
        />
      </div>
    </div>
  );
}
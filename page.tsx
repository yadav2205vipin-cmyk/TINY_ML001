"use client";

import * as tf from "@tensorflow/tfjs";
import { useState, useEffect } from "react";

export default function Home() {
  const [model, setModel] = useState<tf.GraphModel | null>(null);
  const [image, setImage] = useState<string | null>(null);
  const [result, setResult] = useState<string>("");

  // Load model
  useEffect(() => {
    const loadModel = async () => {
      const loadedModel = await tf.loadGraphModel("/model/model.json");
      setModel(loadedModel);
      console.log("✅ Model Loaded");
    };
    loadModel();
  }, []);

  // Handle image upload
  const handleUpload = (e: any) => {
    const file = e.target.files[0];
    if (file) {
      setImage(URL.createObjectURL(file));
    }
  };

  // Prediction
  const predict = async () => {
    if (!model || !image) return;

    const img = new Image();
    img.src = image;

    img.onload = async () => {
      const tensor = tf.browser
        .fromPixels(img)
        .resizeNearestNeighbor([224, 224])
        .toFloat()
        .expandDims();

      const prediction = model.predict(tensor) as tf.Tensor;
      const data = await prediction.data();

      console.log(data);

      // Dummy mapping (you can change based on your training)
      if (data[0] > 0.5) {
        setResult("⚠️ Fault Detected: Engine Overheating\n⏳ Repair Time: 2 Days\n🔧 Suggestion: Check coolant system");
      } else {
        setResult("✅ Engine is Healthy\n⏳ Next Service: 30 Days\n🔧 Suggestion: Regular maintenance");
      }
    };
  };

  return (
    <div style={{ textAlign: "center", padding: "20px" }}>
      <h1>🚗 Engine Fault Detection AI</h1>

      <input type="file" onChange={handleUpload} />

      {image && (
        <div>
          <img src={image} width={300} />
        </div>
      )}

      <br />

      <button onClick={predict}>🔍 Analyze Engine</button>

      <h2 style={{ whiteSpace: "pre-line" }}>{result}</h2>
    </div>
  );
}
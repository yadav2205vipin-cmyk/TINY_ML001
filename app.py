import os
import io
import time
import json
import logging
import serial
import serial.tools.list_ports
import numpy as np
from PIL import Image
from flask import Flask, request, jsonify, render_template

# Try to load TensorFlow, handle errors gracefully if not installed yet
try:
    import tensorflow as tf
except ImportError:
    print("TensorFlow not installed. Please install: pip install tensorflow")
    tf = None

app = Flask(__name__, static_folder='static', template_folder='templates')
app.config['MAX_CONTENT_LENGTH'] = 64 * 1024 * 1024  # 64MB max upload (increased for high-res stock photos)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- CONFIGURATION ---
MODEL_PATH = 'engine_model.keras'
CLASSES_PATH = os.path.join(os.path.dirname(__file__), 'models', 'classes.json')

# Default fallback classes if no custom training data exists
CLASSES = ['crack', 'good', 'healthy', 'major damage', 'minor damage', 'oil leak']

# Attempt to load dynamically trained classes
if os.path.exists(CLASSES_PATH):
    try:
        with open(CLASSES_PATH, 'r') as f:
            data = json.load(f)
            if 'classes' in data:
                CLASSES = data['classes']
                logger.info(f"Loaded {len(CLASSES)} custom classes from classes.json: {CLASSES}")
    except Exception as e:
        logger.error(f"Failed to load custom classes file: {e}")

# UART Configuration
UART_BAUD_RATE = 115200
FPGA_PORT = None
fpga_serial = None

def init_serial():
    global fpga_serial, FPGA_PORT
    # Try to auto-detect a COM port or let user set one in ENV
    ports = list(serial.tools.list_ports.comports())
    if not ports:
        logger.warning("No serial ports found for FPGA communication.")
        return
    
    # Just grab the first available port for demonstration
    FPGA_PORT = os.environ.get('FPGA_COM_PORT', ports[0].device)
    
    try:
        fpga_serial = serial.Serial(FPGA_PORT, UART_BAUD_RATE, timeout=1)
        logger.info(f"Connected to FPGA on {FPGA_PORT} at {UART_BAUD_RATE} baud.")
    except Exception as e:
        logger.error(f"Failed to connect to FPGA on {FPGA_PORT}: {e}")

# Load the AI model
model = None
def load_ai_model():
    global model
    if tf is None:
        return
    try:
        if os.path.exists(MODEL_PATH):
            model = tf.keras.models.load_model(MODEL_PATH)
            logger.info(f"Successfully loaded model from {MODEL_PATH}")
        else:
            logger.warning(f"Model file {MODEL_PATH} not found. Ensure it exists in the root directory.")
    except Exception as e:
        logger.error(f"Error loading model: {e}")

# Initialize model and serial port at startup
load_ai_model()
init_serial()

def preprocess_image(image_bytes):
    """Resize and normalize image for the model"""
    img = Image.open(io.BytesIO(image_bytes)).convert('RGB')
    img = img.resize((224, 224))
    
    img_array = np.array(img)
    img_array = np.expand_dims(img_array, axis=0)
    return img_array

def generate_vivado_coe(image_bytes):
    """Generate Xilinx Vivado Block RAM memory initialization (.coe) string.
       Converts image to 8-bit Grayscale as expected by typical FPGA streaming topologies."""
    img = Image.open(io.BytesIO(image_bytes)).convert('L')
    img = img.resize((224, 224))
    
    pixels = np.array(img).flatten()
    
    coe_lines = ["memory_initialization_radix=16;", "memory_initialization_vector="]
    hex_pixels = [f"{p:02X}" for p in pixels]
    
    # Format into comma separated chunks, ending with semicolon
    coe_data = ", ".join(hex_pixels) + ";"
    coe_lines.append(coe_data)
    
    return "\n".join(coe_lines)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/predict', methods=['POST'])
def predict():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
        
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
        
    if not model:
        return jsonify({'error': 'Model is not loaded. Please check server logs.'}), 500
        
    try:
        # Preprocess and predict
        image_bytes = file.read()
        processed_image = preprocess_image(image_bytes)
        
        # Generate Vivado Memory payload
        coe_payload = generate_vivado_coe(image_bytes)
        
        predictions = model.predict(processed_image)
        predicted_idx = int(np.argmax(predictions[0]))
        confidence = float(predictions[0][predicted_idx])
        
        predicted_class = CLASSES[predicted_idx] if predicted_idx < len(CLASSES) else f"Unknown ({predicted_idx})"
        
        # Transmit to FPGA
        if fpga_serial and fpga_serial.is_open:
            msg = bytes([predicted_idx])
            fpga_serial.write(msg)
            logger.info(f"Sent prediction '{predicted_class}' (ID: {predicted_idx}) to FPGA over UART")
            
        return jsonify({
            'success': True,
            'prediction': predicted_class,
            'confidence': confidence,
            'class_id': predicted_idx,
            'uart_sent': fpga_serial.is_open if fpga_serial else False,
            'coe_data': coe_payload
        })
        
    except Exception as e:
        logger.error(f"Prediction error: {e}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # Run the Flask app
    app.run(host='0.0.0.0', port=5000, debug=True)

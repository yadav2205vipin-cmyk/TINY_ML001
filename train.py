import os
import json
import tensorflow as tf
from tensorflow.keras import layers, models, applications

# --- CONFIGURATION ---
DATASET_DIR = os.path.join(os.path.dirname(__file__), '..', 'dataset')
MODEL_SAVE_PATH = os.path.join(os.path.dirname(__file__), '..', 'engine_model.keras')
CLASSES_SAVE_PATH = os.path.join(os.path.dirname(__file__), '..', 'models', 'classes.json')

IMG_SIZE = (224, 224)
BATCH_SIZE = 32
EPOCHS = 10 # Increase to 50+ when you have real data!

def main():
    print("=== Engine Fault AI Training Pipeline ===")
    
    # 1. Ensure dataset exists
    if not os.path.exists(DATASET_DIR):
        print(f"ERROR: Dataset directory '{DATASET_DIR}' not found.")
        print("Please run generate_dataset.py first or add your real images!")
        return

    # 2. Load the image dataset from directory
    print("\n[1/4] Loading dataset...")
    # image_dataset_from_directory automatically infers classes based on folder names
    # and automatically sorts them alphabetically.
    train_dataset = tf.keras.utils.image_dataset_from_directory(
        DATASET_DIR,
        validation_split=0.2,
        subset="training",
        seed=123,
        image_size=IMG_SIZE,
        batch_size=BATCH_SIZE
    )

    val_dataset = tf.keras.utils.image_dataset_from_directory(
        DATASET_DIR,
        validation_split=0.2,
        subset="validation",
        seed=123,
        image_size=IMG_SIZE,
        batch_size=BATCH_SIZE
    )

    class_names = train_dataset.class_names
    num_classes = len(class_names)
    print(f"\nDetected {num_classes} classes: {class_names}")

    # Optimize datasets for performance
    AUTOTUNE = tf.data.AUTOTUNE
    train_dataset = train_dataset.cache().shuffle(1000).prefetch(buffer_size=AUTOTUNE)
    val_dataset = val_dataset.cache().prefetch(buffer_size=AUTOTUNE)

    # 3. Build Neural Network Architecture
    # We use MobileNetV2 because it is incredibly fast on FPGAs and Edge devices
    print("\n[2/4] Building MobileNetV2 Architecture...")
    
    # Data Augmentation to prevent overfitting
    data_augmentation = tf.keras.Sequential([
      layers.RandomFlip("horizontal"),
      layers.RandomRotation(0.2),
    ])

    # Base model from MobileNetV2 (Pre-trained on ImageNet)
    base_model = applications.MobileNetV2(
        input_shape=(224, 224, 3),
        include_top=False,
        weights='imagenet'
    )
    # Freeze the base model for transfer learning
    base_model.trainable = False 

    # Construct the final head
    inputs = tf.keras.Input(shape=(224, 224, 3))
    x = data_augmentation(inputs)
    # MobileNetV2 expects inputs from [-1, 1]
    x = applications.mobilenet_v2.preprocess_input(x)
    x = base_model(x, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.2)(x)
    # Create the output layer scaled dynamically to `num_classes`
    outputs = layers.Dense(num_classes, activation='softmax')(x)
    
    model = tf.keras.Model(inputs, outputs)

    model.compile(
        optimizer=tf.keras.optimizers.Adam(),
        loss=tf.keras.losses.SparseCategoricalCrossentropy(from_logits=False),
        metrics=['accuracy']
    )

    # 4. Train the AI (using GPU if available automatically via TensorFlow)
    print("\n[3/4] Training the Model...")
    print(f"Executing {EPOCHS} epochs over {num_classes} categories.")
    
    # Since GPU is available based on user config, TF handles this transparently
    history = model.fit(
        train_dataset,
        validation_data=val_dataset,
        epochs=EPOCHS
    )

    # 5. Save the artifacts
    print(f"\n[4/4] Saving assets for Web & FPGA...")
    
    model.save(MODEL_SAVE_PATH)
    print(f"Model saved -> {os.path.abspath(MODEL_SAVE_PATH)}")

    # Ensure models directory exists
    os.makedirs(os.path.dirname(CLASSES_SAVE_PATH), exist_ok=True)
    
    # Export class names to a JSON so app.py can dynamically update its UI!
    with open(CLASSES_SAVE_PATH, 'w') as f:
        json.dump({'classes': class_names}, f)
    print(f"Classes saved -> {os.path.abspath(CLASSES_SAVE_PATH)}")

    print("\n--- Training Complete! ---")
    print("Restart your Flask app (app.py) to automatically use the new Model and fault detections!")

if __name__ == '__main__':
    main()

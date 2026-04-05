"""
Optimized Training Script for ISL/ASL Hand Sign Recognition
Features:
- Handles Large Datasets (e.g., 1000+ per class)
- Automatic Class Weighting (for imbalanced classes)
- MobileNetV2 transfer learning (Optimized Phase 1 & 2)
- Moderate ASL-safe Data Augmentation
- Early Stopping to prevent unnecessary CPU usage
"""

import tensorflow as tf
from tensorflow import keras
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras import layers, models
from tensorflow.keras.callbacks import ModelCheckpoint, ReduceLROnPlateau, EarlyStopping
from sklearn.utils.class_weight import compute_class_weight
import numpy as np
import os
import matplotlib.pyplot as plt

# Configuration
DATA_DIR = "Data"
MODEL_DIR = "Model"
IMG_SIZE = 224
BATCH_SIZE = 32         # Optimized for larger datasets
EPOCHS = 50             # High ceiling, rely on EarlyStopping
LEARNING_RATE = 0.001   # Starting learning rate

# Create model directory
os.makedirs(MODEL_DIR, exist_ok=True)

print("=" * 70)
print("🚀 Hand Sign Recognition - Optimized Training Script")
print("=" * 70)

# Data augmentation for training - SAFE for sign language
train_datagen = ImageDataGenerator(
    rescale=1.0/255,
    rotation_range=15,          # Moderate rotation
    width_shift_range=0.1,      # Slight horizontal shift
    height_shift_range=0.1,     # Slight vertical shift
    shear_range=0.1,            
    zoom_range=0.15,            # Slight zoom
    horizontal_flip=False,      # CRITICAL: Must be False so left/right hands aren't inverted
    brightness_range=[0.8, 1.2],
    fill_mode='nearest',        # Safer edge filling
    validation_split=0.2
)

# Validation data (no augmentation, only rescaling)
val_datagen = ImageDataGenerator(
    rescale=1.0/255,
    validation_split=0.2
)

# Load training data
print("\n📊 Loading training data...")
train_data = train_datagen.flow_from_directory(
    DATA_DIR,
    target_size=(IMG_SIZE, IMG_SIZE),
    batch_size=BATCH_SIZE,
    class_mode="categorical",
    subset="training",
    shuffle=True
)

# Load validation data
print("📊 Loading validation data...")
val_data = val_datagen.flow_from_directory(
    DATA_DIR,
    target_size=(IMG_SIZE, IMG_SIZE),
    batch_size=BATCH_SIZE,
    class_mode="categorical",
    subset="validation",
    shuffle=False
)

num_classes = len(train_data.class_indices)
print(f"\n✅ Dataset loaded successfully! ({num_classes} classes)")

# Calculate Class Weights for Imbalanced Data
print("\n⚖️ Calculating Class Weights...")
class_weights_array = compute_class_weight(
    class_weight='balanced',
    classes=np.unique(train_data.classes),
    y=train_data.classes
)
class_weight_dict = {i: weight for i, weight in enumerate(class_weights_array)}
print("✅ Weights successfully calculated and applied!")

# Save class labels
labels = list(train_data.class_indices.keys())
labels_path = os.path.join(MODEL_DIR, "labels.txt")
with open(labels_path, "w") as f:
    for idx, label in enumerate(labels):
        f.write(f"{idx} {label}\n")

# Build model with MobileNetV2
print("\n🏗️ Building model...")
base_model = keras.applications.MobileNetV2(
    input_shape=(IMG_SIZE, IMG_SIZE, 3),
    include_top=False,
    weights="imagenet"
)

# Freeze base model initially
base_model.trainable = False

# Build streamlined head for large dataset
model = models.Sequential([
    layers.Input(shape=(IMG_SIZE, IMG_SIZE, 3)),
    base_model,
    layers.GlobalAveragePooling2D(),
    
    layers.Dropout(0.2), 
    layers.Dense(512, activation="relu"), 
    layers.BatchNormalization(),
    layers.Dropout(0.2),
    
    layers.Dense(num_classes, activation="softmax")
])

model.compile(
    optimizer=keras.optimizers.Adam(learning_rate=LEARNING_RATE),
    loss="categorical_crossentropy",
    metrics=["accuracy"]
)

model.summary()

# Callbacks
callbacks = [
    ModelCheckpoint(
        filepath=os.path.join(MODEL_DIR, "best_model.h5"),
        monitor='val_accuracy',
        save_best_only=True,
        mode='max',
        verbose=1
    ),
    ReduceLROnPlateau(
        monitor='val_loss',
        factor=0.5,
        patience=3,
        min_lr=1e-7,
        verbose=1
    ),
    EarlyStopping(
        monitor='val_accuracy',
        patience=5,
        restore_best_weights=True,
        verbose=1
    )
]

# Train Phase 1
print("\n" + "=" * 70)
print("🚀 Phase 1: Training Custom Head (Frozen Base)")
print("=" * 70)

history = model.fit(
    train_data,
    validation_data=val_data,
    epochs=EPOCHS, 
    callbacks=callbacks,
    class_weight=class_weight_dict, # Applying weights here
    verbose=1
)

# Train Phase 2
print("\n" + "=" * 70)
print("🚀 Phase 2: Fine-Tuning (Unfreezing top 20 layers)")
print("=" * 70)

# Unfreeze the base model
base_model.trainable = True

# Freeze all layers EXCEPT the last 20
for layer in base_model.layers[:-20]:
    layer.trainable = False

# Recompile with very low learning rate
model.compile(
    optimizer=keras.optimizers.Adam(learning_rate=1e-5), 
    loss="categorical_crossentropy",
    metrics=["accuracy"]
)

history_fine = model.fit(
    train_data,
    validation_data=val_data,
    epochs=EPOCHS, # Let EarlyStopping decide when to quit
    callbacks=callbacks,
    class_weight=class_weight_dict, # Applying weights here too
    verbose=1
)

# Combine histories for plotting
history.history['accuracy'].extend(history_fine.history['accuracy'])
history.history['val_accuracy'].extend(history_fine.history['val_accuracy'])
history.history['loss'].extend(history_fine.history['loss'])
history.history['val_loss'].extend(history_fine.history['val_loss'])

# Save final model
final_model_path = os.path.join(MODEL_DIR, "keras_model.h5")
model.save(final_model_path)

# Plot training history
print("\n📊 Generating training plots...")
plt.figure(figsize=(12, 4))

plt.subplot(1, 2, 1)
plt.plot(history.history['accuracy'], label='Training Accuracy')
plt.plot(history.history['val_accuracy'], label='Validation Accuracy')
plt.xlabel('Epoch')
plt.ylabel('Accuracy')
plt.title('Model Accuracy')
plt.legend()
plt.grid(True)

plt.subplot(1, 2, 2)
plt.plot(history.history['loss'], label='Training Loss')
plt.plot(history.history['val_loss'], label='Validation Loss')
plt.xlabel('Epoch')
plt.ylabel('Loss')
plt.title('Model Loss')
plt.legend()
plt.grid(True)

plt.tight_layout()
plot_path = os.path.join(MODEL_DIR, "training_history.png")
plt.savefig(plot_path)

# Evaluate
val_loss, val_accuracy = model.evaluate(val_data, verbose=1)
print(f"\n✅ Validation Accuracy: {val_accuracy * 100:.2f}%")
print(f"✅ Validation Loss: {val_loss:.4f}")
print("🎉 Training Complete!")
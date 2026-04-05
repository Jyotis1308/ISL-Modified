"""
ISL Hand Sign Detection - Architecture Comparison Script
Compares Custom CNN, VGG16, ResNet50, and MobileNetV2
Metrics tracked: Validation Accuracy, Test Accuracy (Hidden), Training Time, and File Size
"""

import tensorflow as tf
from tensorflow import keras
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras import layers, models
from tensorflow.keras.callbacks import EarlyStopping
import glob
import pandas as pd
import os
import time
import matplotlib.pyplot as plt

# ==========================================
# CONFIGURATION
# ==========================================
DATA_DIR = "Data" 
MODEL_DIR = "Comparison_Models"
IMG_SIZE = 224
BATCH_SIZE = 32
EPOCHS = 10  # Reduced slightly because we are adding a fine-tuning phase
LEARNING_RATE = 0.001

os.makedirs(MODEL_DIR, exist_ok=True)

# ==========================================
# DATA LOADING & 3-WAY SPLIT
# ==========================================
print("📊 Scanning directories and dynamically slicing data...")

SAMPLES_PER_CLASS = 200 

filepaths = glob.glob(os.path.join(DATA_DIR, "*", "*.png")) + \
            glob.glob(os.path.join(DATA_DIR, "*", "*.jpg")) + \
            glob.glob(os.path.join(DATA_DIR, "*", "*.jpeg"))

labels = [os.path.basename(os.path.dirname(f)) for f in filepaths]
df = pd.DataFrame({'filename': filepaths, 'class': labels})

# Slice balanced subset
subset_df = df.sample(frac=1, random_state=42).groupby('class').head(SAMPLES_PER_CLASS).reset_index(drop=True)

# --- NEW: Proper Train(70%) / Val(15%) / Test(15%) Split ---
train_df = subset_df.sample(frac=0.70, random_state=42)
remaining_df = subset_df.drop(train_df.index)
val_df = remaining_df.sample(frac=0.50, random_state=42) # Half of the remaining 30%
test_df = remaining_df.drop(val_df.index)

print(f"✅ Sliced dataset: {len(train_df)} Train | {len(val_df)} Val | {len(test_df)} Test")

# --- Augmentations ---
train_datagen = ImageDataGenerator(
    rescale=1.0/255, rotation_range=15, width_shift_range=0.1,
    height_shift_range=0.1, zoom_range=0.15, horizontal_flip=False
)
test_val_datagen = ImageDataGenerator(rescale=1.0/255) # No augmentation for Val or Test!

# --- Generators ---
train_data = train_datagen.flow_from_dataframe(
    dataframe=train_df, x_col='filename', y_col='class', target_size=(IMG_SIZE, IMG_SIZE),
    batch_size=BATCH_SIZE, class_mode="categorical", shuffle=True
)

val_data = test_val_datagen.flow_from_dataframe(
    dataframe=val_df, x_col='filename', y_col='class', target_size=(IMG_SIZE, IMG_SIZE),
    batch_size=BATCH_SIZE, class_mode="categorical", shuffle=False
)

test_data = test_val_datagen.flow_from_dataframe(
    dataframe=test_df, x_col='filename', y_col='class', target_size=(IMG_SIZE, IMG_SIZE),
    batch_size=BATCH_SIZE, class_mode="categorical", shuffle=False
)

num_classes = len(train_data.class_indices)

# ==========================================
# MODEL BUILDERS
# ==========================================
def build_custom_cnn():
    model = models.Sequential([
        layers.Input(shape=(IMG_SIZE, IMG_SIZE, 3)),
        layers.Conv2D(32, (3, 3), activation='relu', padding='same'),
        layers.MaxPooling2D((2, 2)),
        layers.Conv2D(64, (3, 3), activation='relu', padding='same'),
        layers.MaxPooling2D((2, 2)),
        layers.Conv2D(128, (3, 3), activation='relu', padding='same'),
        layers.MaxPooling2D((2, 2)),
        layers.GlobalAveragePooling2D(),
        layers.Dense(256, activation='relu'),
        layers.Dropout(0.3),
        layers.Dense(num_classes, activation='softmax')
    ])
    return model, None # Return None for base_model

def build_transfer_model(base_model_class):
    base_model = base_model_class(
        input_shape=(IMG_SIZE, IMG_SIZE, 3), include_top=False, weights="imagenet"
    )
    base_model.trainable = False 
    
    model = models.Sequential([
        layers.Input(shape=(IMG_SIZE, IMG_SIZE, 3)),
        base_model,
        layers.GlobalAveragePooling2D(),
        layers.Dropout(0.2),
        layers.Dense(256, activation="relu"),
        layers.Dropout(0.2),
        layers.Dense(num_classes, activation="softmax")
    ])
    return model, base_model

# ==========================================
# COMPARISON LOOP (With Fair Fine-Tuning)
# ==========================================
architectures = {
    "Custom_CNN": lambda: build_custom_cnn(),
    "VGG16": lambda: build_transfer_model(keras.applications.VGG16),
    "ResNet50": lambda: build_transfer_model(keras.applications.ResNet50),
    "MobileNetV2": lambda: build_transfer_model(keras.applications.MobileNetV2)
}

results = []

for name, model_builder in architectures.items():
    print(f"\n" + "="*50)
    print(f"🚀 Training {name}...")
    print("="*50)
    
    keras.backend.clear_session() 
    model, base_model = model_builder()
    
    model.compile(optimizer=keras.optimizers.Adam(learning_rate=LEARNING_RATE),
                  loss="categorical_crossentropy", metrics=["accuracy"])
    
    callbacks = [EarlyStopping(monitor='val_accuracy', patience=3, restore_best_weights=True)]
    start_time = time.time()
    
    # Phase 1: Train Head
    model.fit(train_data, validation_data=val_data, epochs=EPOCHS, callbacks=callbacks, verbose=1)
    
    # # Phase 2: Fine-Tuning (ONLY for pre-trained models)
    # if base_model is not None:
    #     print(f"🔓 Fine-tuning {name}...")
    #     base_model.trainable = True
    #     # Keep most of it frozen, just unfreeze the last 10 layers to adapt to ASL
    #     for layer in base_model.layers[:-10]: 
    #         layer.trainable = False
             
    #     model.compile(optimizer=keras.optimizers.Adam(learning_rate=1e-5), # Tiny learning rate
    #                   loss="categorical_crossentropy", metrics=["accuracy"])
    #     model.fit(train_data, validation_data=val_data, epochs=5, callbacks=callbacks, verbose=1)
    
    training_time = time.time() - start_time
    
    # Evaluations
    val_loss, val_acc = model.evaluate(val_data, verbose=0)
    test_loss, test_acc = model.evaluate(test_data, verbose=0) # Secret test evaluation
    
    save_path = os.path.join(MODEL_DIR, f"{name}.h5")
    model.save(save_path)
    file_size_mb = os.path.getsize(save_path) / (1024 * 1024)
    
    results.append({
        "Model": name,
        "Val Acc (%)": round(val_acc * 100, 2),
        "Test Acc (%)": round(test_acc * 100, 2), # Saved but not printed in table
        "Size (MB)": round(file_size_mb, 2),
        "Time (sec)": round(training_time, 2)
    })

# ==========================================
# FINAL REPORT (No Test Acc shown here)
# ==========================================
print("\n\n🏆 FINAL COMPARISON REPORT 🏆")
print("-" * 65)
print(f"{'Model Architecture':<20} | {'Val Acc (%)':<12} | {'Size (MB)':<12} | {'Time (s)':<10}")
print("-" * 65)

for res in results:
    # Intentionally hiding Test Acc from the console output
    print(f"{res['Model']:<20} | {res['Val Acc (%)']:<12} | {res['Size (MB)']:<12} | {res['Time (sec)']:<10}")
print("-" * 65)


# ==========================================
# GENERATE VISUAL DASHBOARDS
# ==========================================
print("\n📊 Generating visual dashboards...")

names = [res['Model'] for res in results]
val_accuracies = [res['Val Acc (%)'] for res in results]
test_accuracies = [res['Test Acc (%)'] for res in results]
sizes = [res['Size (MB)'] for res in results]
times = [res['Time (sec)'] for res in results]
colors = ['#FF9999', '#66B2FF', '#99FF99', '#FFCC99']

# --- DASHBOARD 1: The standard 4-panel (Val Acc, Size, Time, Trade-off) ---
fig, axs = plt.subplots(2, 2, figsize=(16, 12))
fig.suptitle('Neural Network Architecture Comparison', fontsize=22, fontweight='bold', y=0.98)

# 1. Val Accuracy
axs[0, 0].bar(names, val_accuracies, color=colors, edgecolor='black', linewidth=1.5)
axs[0, 0].set_title('Validation Accuracy (%)', fontsize=14, fontweight='bold')
axs[0, 0].set_ylim(0, max(val_accuracies) + 15) 
for i, v in enumerate(val_accuracies):
    axs[0, 0].text(i, v + 2, f"{v}%", ha='center', fontweight='bold', fontsize=11)

# 2. Size
axs[0, 1].bar(names, sizes, color=colors, edgecolor='black', linewidth=1.5)
axs[0, 1].set_title('Model File Size (MB)', fontsize=14, fontweight='bold')
for i, v in enumerate(sizes):
    axs[0, 1].text(i, v + (max(sizes)*0.02), f"{v} MB", ha='center', fontweight='bold', fontsize=11)

# 3. Time
axs[1, 0].bar(names, times, color=colors, edgecolor='black', linewidth=1.5)
axs[1, 0].set_title('Training Time (Seconds)', fontsize=14, fontweight='bold')
for i, v in enumerate(times):
    axs[1, 0].text(i, v + (max(times)*0.02), f"{v}s", ha='center', fontweight='bold', fontsize=11)

# 4. Scatter
for i in range(len(names)):
    axs[1, 1].scatter(sizes[i], val_accuracies[i], s=times[i]*5, c=[colors[i]], label=names[i], alpha=0.8, edgecolor='black')
axs[1, 1].set_title('Efficiency Trade-off', fontsize=14, fontweight='bold')
axs[1, 1].set_xlabel('Model Size (MB)')
axs[1, 1].set_ylabel('Val Accuracy (%)')
axs[1, 1].axvspan(0, 50, ymin=0.5, ymax=1, color='green', alpha=0.1, label='Optimal Zone')
axs[1, 1].legend()

plt.tight_layout(rect=[0, 0, 1, 0.95]) 
dashboard_path = os.path.join(MODEL_DIR, "model_comparison_dashboard.png")
plt.savefig(dashboard_path, dpi=300, bbox_inches='tight')

# --- DASHBOARD 2: The Secret Test Set Graph ---
plt.figure(figsize=(10, 6))
plt.bar(names, test_accuracies, color=colors, edgecolor='black', linewidth=1.5)
plt.title('Final Unbiased Test Set Accuracy', fontsize=18, fontweight='bold')
plt.ylabel('Test Accuracy (%)', fontsize=12)
plt.ylim(0, max(test_accuracies) + 15)
plt.grid(axis='y', linestyle='--', alpha=0.7)

for i, v in enumerate(test_accuracies):
    plt.text(i, v + 2, f"{v}%", ha='center', fontweight='bold', fontsize=12)

test_plot_path = os.path.join(MODEL_DIR, "test_set_results.png")
plt.savefig(test_plot_path, dpi=300, bbox_inches='tight')

print(f"✅ Dashboard saved to: {dashboard_path}")
print(f"✅ Secret Test Set Graph saved to: {test_plot_path}")
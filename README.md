# 🤟 ISL Hand Sign Detection & Recognition System

An end-to-end deep learning system for **Indian Sign Language (ISL) recognition**, combining **computer vision**, **transfer learning**, and **real-time inference**.
The project explores multiple CNN architectures and delivers a production-ready pipeline using **MediaPipe + TensorFlow**.

---

## 📌 Overview

This project focuses on building an intelligent system capable of:

* Detecting hand regions using MediaPipe
* Classifying hand signs using CNN and transfer learning models
* Providing real-time predictions with smoothing
* Delivering audio feedback via text-to-speech

It also includes a comparative study of deep learning architectures to evaluate performance and efficiency.

---

## 🚀 Key Features

* ✋ Real-time hand tracking using MediaPipe
* 🧠 Deep learning-based classification
* 🔁 Temporal smoothing for stable predictions
* 🎯 Confidence-based filtering
* 🔊 Voice output (Text-to-Speech)
* 📊 Model comparison dashboard
* ⚖️ Class imbalance handling
* 📈 Training visualization

---

## 🧠 Model Architectures Explored

* Custom Convolutional Neural Network (CNN)
* VGG16 (Transfer Learning)
* ResNet50 (Transfer Learning)
* MobileNetV2 (Optimized for deployment)

### Evaluation Metrics

* Validation Accuracy
* Test Accuracy (hidden evaluation)
* Training Time
* Model Size

---

## 🏗️ System Architecture

### 1. Data Processing

* Dataset organized by class labels (folder-based)
* Balanced sampling per class
* Train / Validation / Test split (70% / 15% / 15%)
* Image resizing to 224×224
* Normalization and augmentation

---

### 2. Data Augmentation Strategy

* Rotation (±15°)
* Width & height shift
* Zoom augmentation
* Brightness adjustment
* No horizontal flipping (to preserve sign semantics)

---

### 3. Model Training Strategy

#### Phase 1: Feature Extraction

* Pretrained base model frozen
* Train only classification head

#### Phase 2: Fine-Tuning

* Unfreeze top layers
* Train with low learning rate

#### Optimization Techniques

* Early Stopping
* ReduceLROnPlateau
* Model Checkpointing
* Class Weights for imbalance

---

### 4. Real-Time Detection Pipeline

1. Capture video frame
2. Detect hand landmarks using MediaPipe
3. Extract hand bounding box
4. Resize and normalize image
5. Pass through trained model
6. Apply prediction smoothing
7. Display result with confidence
8. Trigger text-to-speech output

---

## 📊 Visualization & Reporting

The system generates:

* Training vs Validation Accuracy plots
* Loss curves
* Model comparison dashboard
* Efficiency trade-off graph (accuracy vs size vs time)
* Test accuracy visualization

---

## 📁 Project Structure

```
├── Data/
│   ├── Class_1/
│   ├── Class_2/
│   └── ...
│
├── Model/
│   ├── keras_model.h5
│   ├── best_model.h5
│   └── labels.txt
│
├── Comparison_Models/
│   ├── VGG16.h5
│   ├── ResNet50.h5
│   ├── MobileNetV2.h5
│   └── model_comparison_dashboard.png
│
├── train_improved.py
├── compare_models.py
├── detect_improved.py
└── README.md
```

---

## 🎯 Supported Classes

Example labels used in the model:

* 0
* 1
* 2
.
.
.
* 8
* 9
* U 
* V
* L



---

## ⚙️ Configuration Highlights

| Parameter     | Value                    |
| ------------- | ------------------------ |
| Image Size    | 224 × 224                |
| Batch Size    | 32                       |
| Learning Rate | 0.001 (initial)          |
| Fine-tune LR  | 1e-5                     |
| Epochs        | Dynamic (Early Stopping) |

---

## 🧩 Key Design Decisions

* **MobileNetV2 chosen** for best trade-off between accuracy and efficiency
* **No horizontal flip augmentation** to preserve sign meaning
* **Temporal smoothing** to reduce prediction flickering
* **Confidence thresholding** to avoid noisy predictions

---

## 📈 Results Summary

* Transfer learning models outperform custom CNN
* Fine-tuning significantly improves accuracy
* MobileNetV2 provides best balance for real-time use
* Larger models increase accuracy but cost more computation

---

## 🔮 Future Improvements

* Multi-hand detection support
* Sentence-level sign recognition
* Transformer-based sequence modeling
* Deployment as web/mobile application
* Integration with speech-to-sign systems

---

## 👩‍💻 Author

Developed as part of a deep learning and computer vision project focused on real-world accessibility solutions.

---

## 📜 License

This project is intended for educational and research purposes.

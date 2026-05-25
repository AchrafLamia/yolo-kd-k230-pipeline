# YOLO Knowledge Distillation → K230 Deployment Pipeline

End-to-end pipeline for compressing a large YOLO model and deploying it on the Kendryte K230 embedded AI chip. Goes from a full-size teacher model at **mAP@50 96.2%** down to a nano student running at **22 FPS on-device** with **<5% accuracy loss**.

Trained on a custom 40k-frame textile manufacturing dataset annotated with SAM2.

---

## Pipeline Overview

```
┌─────────────────────────────────────────────────────┐
│  1. Training (Google Colab / GPU)                   │
│     YOLOv8 XLarge teacher  ──► mAP@50 96.2%         │
│                                Precision 94.4%       │
│                                F1 94.0%              │
└──────────────────┬──────────────────────────────────┘
                   │ Knowledge Distillation (CWD loss)
                   ▼
┌─────────────────────────────────────────────────────┐
│  2. Student Model                                   │
│     YOLOv8 nano  ──► lightweight, fast              │
└──────────────────┬──────────────────────────────────┘
                   │ ONNX export
                   ▼
┌─────────────────────────────────────────────────────┐
│  3. ONNX Validation                                 │
│     test_det_onnx.py ──► verify accuracy on device  │
└──────────────────┬──────────────────────────────────┘
                   │ nncase compile (INT8 + calibration data)
                   ▼
┌─────────────────────────────────────────────────────┐
│  4. .kmodel (K230 KPU format)                       │
│     kmodel.py ──► INT8 quantized, KPU-optimized     │
└──────────────────┬──────────────────────────────────┘
                   │ deploy
                   ▼
┌─────────────────────────────────────────────────────┐
│  5. K230 On-Device                                  │
│     test_det_kmodel.py ──► 22 FPS, <5% mAP drop    │
└─────────────────────────────────────────────────────┘
```

---

## Results

| Stage | mAP@50 | Precision | F1 | FPS |
|---|---|---|---|---|
| XLarge teacher | **96.2%** | **94.4%** | **94.0%** | ~3 (cloud) |
| nano student (post-KD) | ~91–92% | — | — | — |
| `.kmodel` INT8 on K230 | **>91%** | — | — | **22 FPS** |

mAP degradation from teacher to K230 deployment: **< 5%**

---

## Dataset

- **40,000 annotated frames** from real textile production line footage
- Semi-automated annotation pipeline using **SAM2** for frame segmentation
- Dataset versioning and augmentation via **Roboflow**
- 3 classes: Hands, Multiobjects, Object (finished piece)

---

## Files

| File | Description |
|---|---|
| `KD_YOLO_NANO.ipynb` | Full KD training notebook (Colab) |
| `kmodel.py` | nncase compile script: ONNX → `.kmodel` |
| `test_det_onnx.py` | ONNX model validation script |
| `test_det_kmodel.py` | `.kmodel` on-device test script |
| `save_bin.py` | Export calibration data as `.bin` for INT8 |
| `simulate.py` | nncase simulation before flashing to device |
| `getcolors.py` | Class color mapping utility |
| `calibration_data/` | INT8 calibration frames |

---

## Usage

### 1. Run Knowledge Distillation (Colab)

Open `KD_YOLO_NANO.ipynb` in Google Colab. Set your Roboflow API key as an environment variable:

```python
import os
api_key = os.environ.get("ROBOFLOW_API_KEY")
```

### 2. Export to ONNX

```python
from ultralytics import YOLO
model = YOLO("runs/detect/train/weights/best.pt")
model.export(format="onnx", imgsz=640)
```

### 3. Compile to .kmodel

```bash
python kmodel.py --onnx best.pt.onnx --calibration calibration_data/ --output best.kmodel
```

### 4. Test on K230

```bash
python test_det_kmodel.py --model best.kmodel --source test_video.mp4
```

---

## Stack

`Python` · `PyTorch` · `Ultralytics YOLO` · `ONNX` · `nncase` · `K230 KPU` · `SAM2` · `Roboflow` · `Google Colab`

---

## Related

- [k230-botsort-tracker](https://github.com/AchrafLamia/k230-botsort-tracker) — C++ runtime that runs the `.kmodel` on K230 in production

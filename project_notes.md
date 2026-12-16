# EyeQAI

## Dataset

Source:
[Kaggle link]

Classes:
- Open
- Closed

Preprocessing:
- Blur detection using Variance of Laplacian
- Dataset cleaning

Augmentation:
- Horizontal Flip
- Rotation
- Brightness Jitter

## Model

Architecture:
ResNet50

Transfer Learning:
ImageNet Pretrained Weights

Epochs:
30

Batch Size:
32

Optimizer:
AdamW

Learning Rate:
0.0001

Scheduler:
CosineAnnealingLR

Class Imbalance Handling:
WeightedRandomSampler

## Improvements Needed

- Validation Accuracy
- Precision
- Recall
- F1 Score
- Confusion Matrix
- React Dashboard
- MongoDB Analytics
- Cloud Deployment
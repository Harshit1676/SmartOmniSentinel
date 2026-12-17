# SmartOmniSentinel

SmartOmniSentinel flags possible fights in video for human review. YOLOv8 Pose extracts body keypoints, ByteTrack follows people across frames, and a PyTorch GRU classifies 16-frame sequences. The FastAPI dashboard lets an operator review clips and confirm or dismiss incidents stored in PostgreSQL.

## Running locally

See the [Windows setup guide](LOCAL_SETUP.md) and [application documentation](smart-omnisentinel/README.md). The launcher expects a Python environment in `.venv` at the repository root. Supply local configuration and the trained classifier at `smart-omnisentinel/ml/checkpoints/temporal_v1.pt` before running. Model weights, training data and live camera files are excluded.

Use the dashboard on a trusted local machine. It includes development login defaults. Email delivery requires separate SMTP configuration.

## Evaluation

The local classifier correctly classified 323 of 400 RLVS validation sequences (80.75%). Four distinct feature arrays appeared in both training and validation. A separate evaluation on unseen videos is needed to estimate live-camera performance.

See the [fine-tuning notebook](smart-omnisentinel/ml/training/finetune_colab.ipynb) and [project review](PROJECT_REVIEW.md).

Based on [Omhari66/smart-omnisentinel-final](https://github.com/Omhari66/smart-omnisentinel-final) at commit `37045eb`.

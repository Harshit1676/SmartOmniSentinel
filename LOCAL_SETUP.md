# SmartOmniSentinel on Windows

With Docker Desktop running, open PowerShell in this workspace and run:

```powershell
cd .\smart-omnisentinel
.\Start_Project.bat
```

The launcher starts PostgreSQL, applies migrations, checks the demo account, and opens http://127.0.0.1:8765/dashboard/. CAM-01 starts the default Windows webcam. For CAM-02, choose 0 for webcam only (the default), 1 for the bundled video, 2 for your own video, or 3 for DroidCam. The local launcher disables optional Ollama summaries. Press Ctrl+C in the ingest window to stop playback. Close the backend window to stop the API. To stop PostgreSQL while preserving its data, run `docker compose stop postgres`.

The API docs are at http://127.0.0.1:8765/docs. The readiness probe at http://127.0.0.1:8765/api/v1/health/ready checks the database.

## Local model

The demo uses YOLOv8n pose tracking and the binary temporal classifier at `ml/checkpoints/temporal_v1.pt`. This local checkpoint was trained on the supplied RLVS feature archive with the repository trainer. The split contains 1,600 training windows and 400 validation windows. Each window contains 16 frames with 34 pose coordinates per frame.

To retrain from the extracted features (this overwrites the local checkpoint):

```powershell
$env:PYTHONUTF8 = '1'
..\.venv\Scripts\python.exe -m ml.training.train_classifier --data_root data/rlvs_features --epochs 20 --device cpu
```

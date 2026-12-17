# SmartOmniSentinel | Video fight detection and incident review

**Python, PyTorch, YOLOv8 Pose, ByteTrack, OpenCV, FastAPI, PostgreSQL, JavaScript**

## Résumé bullets

- Built a video pipeline that tracks people with ByteTrack and classifies 16-frame sequences of YOLOv8 pose coordinates using a PyTorch GRU.
- Trained on 1,600 RLVS pose sequences and achieved 80.75% accuracy on 400 validation sequences. Compared a fine-tuned candidate against the baseline to assess false positives and missed detections.
- Built a FastAPI and PostgreSQL review workflow that saves incident snapshots, video clips, and SHA-256 hashes and lets operators confirm or dismiss alerts.

Use the bullets that match your own contribution. For a short résumé, choose the first two for an ML role or the first and third for a backend role.

## Interview notes

**What does the model see?** Every sampled frame contributes 17 body landmarks with two normalized coordinates each. The classifier receives a 16 × 34 sequence for one tracked person. The live worker requires at least five positive votes among the last eight predictions and a current score of at least 0.60. It can confuse ordinary gestures with fighting because it does not explicitly model the interaction between two people.

**Why keep the baseline?** At the standard binary decision boundary it classified 323 of 400 validation windows correctly. At a separate cutoff of 0.60 it flagged 40 of 200 normal windows and detected 153 of 200 violent windows. Fine-tuning raised those counts to 43 and 158. Keeping the baseline prioritized fewer false positives. These are individual windows before temporal voting.

**How strong is the evaluation?** Four distinct feature arrays occur in both splits. The checkpoint was selected on the validation split. An independent evaluation should group source recordings before splitting and measure false alerts per hour and incident recall on unseen webcam and phone sessions.

**What worked in the integrated run?** The worker detected a possible fight in a selected RLVS validation clip, saved a snapshot and an MP4, and recorded the review action. The 97.77% score belongs to one prediction. The dashboard can prepare an email draft. SMTP delivery requires a configured sender and remains unverified.

## Local portfolio walkthrough

With Docker Desktop running, execute the following from the application directory in PowerShell.

    .\Start_Project.bat replay

The launcher opens the dashboard and plays the recorded sample on CAM-02 without opening the laptop camera. It requires the local video at data/class_demo/file_003771.mp4 and the model weights. A fresh clone needs those assets separately.

1. Explain pose extraction and tracking while the clip plays. The launcher limits the recorded sample to one incident per replay.
2. Open the newest incident and show its timestamp, confidence, snapshot and clip. The risk score is a heuristic.
3. Explain how an operator can confirm, dismiss or flag a false positive. The email action records an escalation. If SMTP is unavailable, the Gmail draft requires a manual send.

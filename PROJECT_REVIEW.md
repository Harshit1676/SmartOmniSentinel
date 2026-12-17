# SmartOmniSentinel engineering review

The Windows demo can capture video, score pose sequences, write incidents and produce evidence clips. The strongest reason to keep a human in the loop is more immediate than model accuracy: the current dashboard can tell an operator that a guard was notified before it has even submitted the escalation request. Evidence protection and review also fail in ordinary use. The local demo and the Docker deployment have different execution paths and should be accepted separately.

File references below are relative to `smart-omnisentinel/` unless indicated otherwise.

## What was checked

| Check | Result |
|---|---|
| Runtime availability during this review | The API on loopback port 8765 and PostgreSQL on 5432 refused connections. Docker's Linux engine pipe was unavailable even outside the sandbox. Earlier in this session the Windows API, PostgreSQL, WebSocket, and changing DroidCam images worked. This review used isolated data and did not start either camera. |
| Source and configuration | Parsed all 159 Python sources, the inline JavaScript in both dashboards, and both notebooks' code cells. Reviewed the entry points, service wiring, ORM, migration state, ML pipeline, Compose, Dockerfiles, nginx, CI and test fixtures. Syntax success says nothing about runtime name resolution or deployment wiring. |
| Repository tests | 67 passed, one skipped, two setup errors. Coverage was 39.49% of the configured API, core, services and DB modules; the dashboard and local ingestion script are outside that metric. The two errors came from a camera-test login fixture querying a missing SQLite users table. The skip catches a model-loading exception without distinguishing the cause. CI invokes only `tests/unit/`. |
| Tooling | The existing virtual environment lacked pytest-cov and had HTTPX 0.28.1 versus the declared 0.27.0. The full-suite result above used the repository's declared pytest, asyncio, coverage and HTTPX versions in a temporary tool directory, with the in-process HTTP test host excluded from proxying. An earlier run without that exclusion also reported connection failures. |
| Incident and evidence workflow | Used a temporary SQLite database, a real test login, synthetic frames and the demo worker's incident writer with a supplied score. The app committed an incident and evidence row. The generated MP4 contained 24 frames, decoded in OpenCV and matched the stored SHA-256. Incident listing, detail, and clip GET returned 200. Review confirmation returned 201. Additional failures are below. This exercises the steps after classification, not a positive detection from a labeled raw video. |
| Model | Loaded the deployed and Colab checkpoints on CPU and scored all 400 supplied validation windows. Also checked the training and validation arrays for exact duplication. |

The final test runner stayed alive after printing its complete summary and coverage report. I stopped the review's test processes. Clean fixture and database shutdown should be included in the CI repairs.

## Findings in repair order

### 1. A guard can see a successful emergency notification before dispatch begins — high

`dashboard/index.html:1049` animates a predetermined SMS success message. It calls the escalation API only after the animation finishes. The action handler at line 1038 also closes the detail panel without checking the HTTP status. The backend schedules delivery in a background task, and the notifier has simulated delivery modes and catches provider errors. A database review decision, a dispatch request, and confirmed delivery are three different outcomes.

**Repair:** Commit the review and a persistent notification job together. Display queued, accepted, failed and delivered states according to the available provider evidence. Make retries idempotent. Test a failed provider and an expired operator session before trusting the operator display. The review did not send external messages.

### 2. Confirming an incident does not protect its evidence from deletion — high, verified

The confirmation test ended with `Incident.is_locked=True` and `EvidenceClip.is_locked=False`. Review sets the incident flag at `api/routes/review.py:170`; the retention job selects expired *clip* rows by their own flag at `services/evidence_manager/retention_manager.py:47`. Evidence captured after confirmation can also arrive with an independent lock flag. Expiry can therefore delete confirmed evidence. The retention job also proceeds to remove the database row after a filesystem deletion error.

**Repair:** Enforce one retention decision across the incident, existing clips, and clips added later. Recheck the decision at deletion time, retain the record on removal failure, and add tests covering both confirmation orders and retries.

### 3. A nonempty review queue fails, and the dashboard misses available clips — high, verified

`api/routes/review.py:112` references an unimported `Severity`. An empty queue returned 200. With a pending incident the same handler raised `NameError` and returned 500. Separately, `dashboard/index.html:962` checks clip availability with HEAD. With an actual stored clip, HEAD returned 405 while GET returned 200. The UI takes its snapshot fallback even though the clip exists. OpenCV decoding alone does not establish browser codec support.

**Repair:** Fix the queue import and cover the nonempty case. Supply authenticated media availability from the incident API or implement matching GET/HEAD semantics. Test actual playback in the target browser.

### 4. Demo credentials and media access are unsuitable for a shared installation — high, source review

The dashboards contain automatic login credentials for the privileged account provisioned by `create_admin.py` (see `dashboard/index.html:886`). The development static mount serves camera JPEGs. The snapshot and incident-based clip handlers at `api/routes/evidence.py:185` and line 214 lack the role or signed-access checks used elsewhere in that module. They locate files using user-supplied strings and filename patterns. A loopback bind limits network reach but does not provide operator authorization. JWT validation for protected requests and WebSockets also needs consistent enforcement of access-token type, active user and revocation policy (`api/dependencies.py:46`, `api/routes/ws.py:48`, `core/security.py:153`).

**Repair:** Remove credentials from served pages, use operator sign-in, apply a single media authorization policy, and resolve evidence by validated IDs and database records. Restrict configuration writes by role. Review revocation behavior during Redis failures. These findings come from code inspection; no access-bypass or adversarial tests were run.

### 5. Docker cannot reproduce the demonstrated pipeline as configured — high, source/configuration review

- `.dockerignore:46` excludes all TXT files, including the requirements file the Dockerfiles explicitly COPY. Both builds depend on that file. The Docker engine was unavailable for an actual build.
- `core/event_bus.py:140` always returns a process-local bus. Switching on Redis in Compose does not connect API and worker subscribers.
- The camera API publishes `ingestion.commands` with a `command` field (`api/routes/cameras.py:171`); the registry consumes `camera_control` and expects an `action` field (`services/ingestion/camera_registry.py:97`). Matching the transport alone will not fix this.
- The inference image starts `services.ingestion`. The reader publishes frames, but the startup tasks in `services/ingestion/__main__.py` do not attach a consumer that runs `InferenceRunner` on them. Compose also omits the scored-incident alert dispatcher as a service. Loading models does not process a frame.
- nginx explicitly returns 404 for the dashboard (`deployments/nginx/nginx.conf:158`); FastAPI mounts it only in development. A production dashboard deployment requires an actual serving route and assets.

**Repair:** First make clean builds pass. Then agree on one event schema and transport, wire each consumer, and run a full Compose acceptance test from a registered video source through a stored reviewed incident. Reuse the working local pipeline where practical.

### 6. The dashboard's inference settings and camera highlights only partly describe the running worker — high for the local demo

Threshold, persistence and FPS updates modify API-process memory (`api/routes/config_api.py:100`). The separate Windows worker uses its own constants (`scripts/demo_ingest.py:42`). The ROI is saved in browser local storage, while the worker reads an optional ROI file at startup that the launcher does not pass. Recent webcam events can highlight CAM-01, but `dashboard/index.html:923` checks only the webcam ID. A DroidCam incident can reach the global indicator and incident list without a corresponding CAM-02 highlight.

The demo's risk score adds 10 to the confidence percentage. Given the default minimum confidence of 0.60, eligible pose detections always cross its score threshold of 65 for an emergency (`scripts/demo_ingest.py:108`). The modular risk scorer and zone rules are not on this path. Repeated positive windows can also create separate incidents every cooldown interval.

**Repair:** Associate every preview with an explicit camera ID. Store one versioned configuration, have the worker acknowledge the version applied, and distinguish a model detection from an emergency decision. Test threshold and ROI changes through the UI against replayed input.

### 7. Evidence events, timing and provenance need stronger guarantees — medium to high

The demo writes an incident directly to PostgreSQL; the dashboard discovers it by polling. The clip task broadcasts through a process-local WebSocket manager and generates a new evidence UUID for its event instead of using the persisted clip ID (`services/evidence_manager/clip_extractor.py:275`). Its persistence helper catches exceptions and lets the caller proceed toward a ready notification. Background clip extraction may also be interrupted when a file source finishes and the worker exits. Concurrent extractions share a buffer whose flush clears all frames (`services/inference/frame_buffer.py:66`).

**Repair:** Give clip requests persistent states, finish or recover outstanding work after restart, publish the committed evidence ID, and read time-bounded snapshots without consuming another incident's frames. Test two nearby incidents, a failed write and an alert near the end of a recording.

### 8. Model evaluation measures pose windows; deployment decisions need session-level evidence — medium

| Same 400 validation windows | Current weights | Colab candidate |
|---|---:|---:|
| Correct at standard binary decision | 323 (80.75%) | 321 (80.25%) |
| Normal windows flagged at 0.60, out of 200 | 40 | 43 |
| Violent windows detected at 0.60, out of 200 | 153 | 158 |

The candidate gains five positive windows and flags three more normal windows. The validation split was used to select checkpoints. It is not an independent camera test. Of the 1,600 training windows, nine are all zero. Of the 400 validation windows, three are all zero. Four distinct feature arrays occur in both splits, and two distinct training arrays carry both labels. These are array identities and do not establish which raw recordings are duplicates.

The trainer silently replaces an unexpected shape with zeros (`ml/training/train_classifier.py:80`); the older Kaggle loader uses pixel coordinates and the live worker uses normalized coordinates. The current ONNX exporter builds a 55-feature input against a 34-feature model (`ml/export/export_onnx.py:28`). I confirmed that supplying the exporter's shape to the loaded model fails matrix multiplication. TensorRT profiles also specify 55. In the optional raw-video CNN trainer, reviewed clips are appended to both the training and validation dataset constructors (`scripts/train_rwf.py`).

**Repair:** Keep the current checkpoint as the baseline. Reject malformed data, group by original recording, remove overlaps, and reserve new webcam and DroidCam sessions for final testing. Measure false alerts per hour, incident recall and time to alert after voting. Make feature dimensions and preprocessing a shared contract for extraction, training, export and inference.

### 9. Startup, privacy and recovery need explicit deployment checks — medium

The Windows launcher starts the laptop webcam before offering the optional second source. That matters for users requesting phone-only operation. The local worker marks a camera active but does not reliably clear that state on exit. API readiness checks the database and optionally Redis, not frame freshness, checkpoint load or the last successful inference. Dashboard status can therefore diverge from the camera tile.

The working tree contains untracked live preview JPEGs; the mobile preview and snapshots are not comprehensively excluded from Docker build context. It also contains a deleted tracked initial migration and a different untracked initial migration. A deployment from the committed revision can disagree with this workspace's Alembic revision. Verify migration history before distributing a build.

**Repair:** Make source selection explicit, expire worker heartbeats and report readiness per feed. Exclude private media from source control and image contexts. Reconcile migration history against existing databases, then test both a clean install and an upgrade.

## Release checks

1. **Operator workflow:** On a disposable database, take one labeled positive clip and one normal clip through both camera slots. Confirm the right tile, timestamp, clip playback, review queue, audit entry and retention outcome. Run this after fixes 1–4.
2. **Detection quality:** Replay independent recordings with the actual worker. Agree on acceptable false alerts per hour, detection delay and incident recall before changing weights or escalation thresholds.
3. **Resilience:** Disconnect and reconnect DroidCam, end a video immediately after an incident, restart the worker, and simulate storage and provider failure. Check for stale feeds, duplicate incidents, incomplete evidence and misleading success messages.
4. **Deployment:** Build from a clean checkout, migrate a disposable PostgreSQL instance, launch Compose, and demonstrate one event across process boundaries. Extend CI beyond the unit subset to run these integration paths.

The review did not verify external message delivery, browser playback on every codec, hardware GPU/TensorRT execution, sustained multi-camera throughput or a raw positive video end to end on PostgreSQL. These are release acceptance items; a passing readiness endpoint or validation accuracy cannot substitute for them.

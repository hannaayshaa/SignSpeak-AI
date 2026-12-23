# SignSpeak AI — Real-Time Sign Language Recognition Using CNN

**SignSpeak AI** is a full-stack production-style web application that recognizes sign language gestures (`A–Z`) in real time using a Convolutional Neural Network (**TensorFlow/Keras**), **OpenCV**, **MediaPipe HandLandmarker**, **Flask**, and **MySQL 8.0**, converting recognized gestures into readable words and sentences.

---

## Features

- **User Authentication & Security**: Registration, login, logout, Werkzeug password hashing, Flask session protection, input validation, and duplicate email prevention.
- **Real-Time CNN Gesture Recognition (`/detection`)**: Live WebRTC webcam streaming, MediaPipe 21-keypoint hand detection & `64×64` ROI extraction, Keras `.keras` classification across `26` alphabet classes (`A–Z`), confidence thresholding, prediction stabilization, and detected hand preview.
- **Text Conversion Module**: Combines stabilized letters into words and sentences with Space, Delete Character, Clear Sentence, Copy Text, Auto-append, and optional Speak controls.
- **Analytics Dashboard (`/dashboard`)**: Displays real MySQL prediction counts, average confidence, top recognized sign, actual trained CNN metrics, recognition activity, and recent prediction history.
- **Prediction History (`/history`)**: User-isolated search, date filtering, single-record deletion, and clear-all confirmation.
- **Model Report (`/about`)**: Displays live `/api/model-status` metrics along with real generated `training_curves.png` and `confusion_matrix.png` evaluation plots.

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python 3.13, Flask, Werkzeug, python-dotenv |
| **Deep Learning** | TensorFlow, Keras (`.keras` model format), scikit-learn, Matplotlib |
| **Computer Vision** | OpenCV, MediaPipe Tasks (`HandLandmarker`), NumPy, Pillow |
| **Database** | MySQL 8.0 / MariaDB (`mysql-connector-python`) |
| **Frontend** | HTML5, CSS3 (custom responsive SaaS UI), Vanilla JavaScript, WebRTC `getUserMedia` |

---

## Project Architecture

```text
SignSpeak-AI/
│
├── app.py                          # Flask app entry point & service bootstrap
├── config.py                       # Environment-driven configuration
├── requirements.txt                # Python dependencies
├── .env                            # Local environment variables
│
├── backend/
│   ├── __init__.py                 # Flask application factory & blueprint wiring
│   ├── routes/
│   │   ├── auth.py                 # Register, login, logout, session guard
│   │   ├── detection.py            # /detection page, /api/predict, /api/model-status
│   │   ├── history.py              # /history page & /api/history CRUD
│   │   └── dashboard.py            # /dashboard page & /api/dashboard/stats
│   ├── services/
│   │   ├── cnn_model.py            # Thread-safe Keras .keras model service
│   │   ├── image_processing.py     # Shared 64x64 normalization & base64 codecs
│   │   └── hand_detection.py       # MediaPipe HandLandmarker ROI crop & preview
│   └── database/
│       ├── connection.py           # MySQL connection pool & schema bootstrap
│       └── schema.sql              # signspeak_db DDL (users, prediction_history, user_activity)
│
├── model/
│   ├── download_dataset.py         # Downloads & extracts ASL A–Z images to dataset/
│   ├── train_model.py              # CNN training, curves, confusion matrix & report
│   ├── evaluate_model.py           # Evaluates saved model on dataset/test
│   ├── predict.py                  # Standalone CLI inference script
│   └── saved_model/                # sign_language_model.keras, metadata, hand_landmarker.task
│
├── dataset/
│   ├── train/                      # Class folders A..Z (training + validation split)
│   └── test/                       # Class folders A..Z (held-out test split)
│
├── templates/                      # Jinja2 HTML templates
├── static/                         # CSS, JS (main, camera, detection), training plots
└── tests/
    └── test_app.py                 # End-to-end integration test suite
```

---

## Setup Instructions

### 1. Python Environment Setup

Use Python 3.13 (recommended for TensorFlow + MediaPipe compatibility on Windows):

```powershell
cd SignSpeak-AI
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. MySQL Database Setup

Ensure MySQL 8.0 (or MariaDB) is running on `127.0.0.1:3306`, then configure `.env`:

```env
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=
MYSQL_DATABASE=signspeak_db
```

Initialize the database schema (`signspeak_db` with `users`, `prediction_history`, and `user_activity`):

```powershell
mysql -h 127.0.0.1 -P 3306 -u root < backend/database/schema.sql
```

*(Note: `app.py` also calls `init_database()` automatically on startup.)*

### 3. Dataset Download Instructions

Download the **ASL Sign Languages Alphabets (`A–Z`)** dataset (`10,873` images) and extract background-invariant `64×64` MediaPipe 21-keypoint hand skeletons into `dataset/train/` and `dataset/test/`:

```powershell
python model/download_dataset.py
```

Ensure MediaPipe's `hand_landmarker.task` is present in `model/saved_model/hand_landmarker.task`.

### 4. CNN Model Training & Evaluation

Train the CNN on `64×64` normalized RGB hand-skeleton images with `Adam`, `EarlyStopping`, and `ModelCheckpoint`:

```powershell
python model/train_model.py --epochs 25 --batch-size 64
```

This generates:
- `model/saved_model/sign_language_model.keras`
- `model/saved_model/model_metadata.json`
- `model/saved_model/classification_report.txt`
- `static/images/training_curves.png`
- `static/images/confusion_matrix.png`

To re-evaluate the saved model on `dataset/test/`:

```powershell
python model/evaluate_model.py
```

### 5. Run the Flask Application

```powershell
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000
```

*(Webcam access via `navigator.mediaDevices.getUserMedia` works natively on `http://127.0.0.1:5000` and `http://localhost:5000`.)*

---

## API Documentation

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/register` | Public | Register user (`name`, `email`, `password`) and start session |
| `POST` | `/api/login` | Public | Authenticate user (`email`, `password`) and start session |
| `POST` | `/api/logout` | Public | Clear active user session |
| `GET` | `/api/model-status` | Public | Return loaded CNN state, classes, and actual train/val/test metrics |
| `POST` | `/api/predict` | Required | Detect hand ROI, classify gesture, optionally persist to MySQL |
| `GET` | `/api/history` | Required | Retrieve authenticated user's history (`?search=&date=`) |
| `DELETE` | `/api/history/<id>` | Required | Delete a single prediction record owned by the current user |
| `DELETE` | `/api/history/clear` | Required | Delete all prediction records for the current user |
| `GET` | `/api/dashboard/stats` | Required | Retrieve user KPIs, 7-day activity, recent history, and model info |

---

## Running Tests

```powershell
python -m unittest tests/test_app.py -v
```

---

## Screenshots & Generated Visualizations

- **Landing Page (`/`)**: Hero pipeline overview, project introduction, 4-step workflow, features, and tech stack.
- **Live Detection Studio (`/detection`)**: Live webcam feed, MediaPipe detected hand ROI preview, confidence indicator, stabilization badge, and sentence builder.
- **Dashboard (`/dashboard`) & About (`/about`)**: Real MySQL analytics, training accuracy/loss curves (`static/images/training_curves.png`), and confusion matrix (`static/images/confusion_matrix.png`).

---

## Future Enhancements

- Support dynamic motion-based signs (such as `J` and `Z` trajectories and common ASL words) using LSTM/Transformer sequence models over MediaPipe landmarks.
- Multi-hand two-handed sign recognition and real-time word auto-completion.
- Export recognized transcripts to `.txt` or `.pdf` directly from the detection workspace.

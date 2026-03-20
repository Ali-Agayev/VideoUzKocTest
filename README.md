# VideoUzKoc - AI Video Generation Platform

AI-powered video generation platform using LivePortrait technology with Firebase authentication and credit system.

## 🚀 Features

- **AI Video Generation**: Face swapping and motion transfer using LivePortrait
- **Voice Cloning**: OpenVoice V2 integration for voice adaptation
- **Firebase Authentication**: Email/Password and Google OAuth support
- **Credit System**: User credit management with Firestore
- **Real-time Processing**: Background job queue with progress tracking
- **Modern UI**: React + Tailwind CSS responsive interface

## 🛠️ Tech Stack

### Backend
- **Framework**: FastAPI (Python)
- **AI Models**: LivePortrait, OpenVoice V2
- **Database**: Firebase Firestore
- **Auth**: Firebase Admin SDK
- **Queue**: File-based job queue (Redis-compatible)
- **Media Processing**: FFmpeg, OpenCV

### Frontend
- **Framework**: React 19 + Vite
- **Styling**: Tailwind CSS
- **State Management**: React Context API
- **Auth**: Firebase SDK
- **Routing**: React Router v6

## 📦 Installation

### Prerequisites
- Python 3.10+
- Node.js 18+
- CUDA-capable GPU (recommended)
- Firebase project with Authentication enabled

### Backend Setup

```bash
# Install Python dependencies
pip install -r app/requirements.txt

# Download AI models (first run)
python hf_download.py

# Set up Firebase Admin SDK
# Place serviceAccountKey.json in project root

# Run backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Frontend Setup

```bash
cd frontend-react

# Install dependencies
npm install

# Configure environment variables
cp .env.example .env
# Edit .env with your Firebase config

# Run development server
npm run dev
```

## 🔐 Environment Variables

### Frontend (.env)
```
VITE_API_URL=http://localhost:8000
VITE_FIREBASE_API_KEY=your_api_key
VITE_FIREBASE_AUTH_DOMAIN=your_project.firebaseapp.com
VITE_FIREBASE_PROJECT_ID=your_project_id
VITE_FIREBASE_STORAGE_BUCKET=your_project.firebasestorage.app
VITE_FIREBASE_MESSAGING_SENDER_ID=your_sender_id
VITE_FIREBASE_APP_ID=your_app_id
```

### Backend
- Place `serviceAccountKey.json` in project root
- Configure Firebase Admin SDK credentials

## 🚀 Deployment

See [deployment_guide.md](deployment_guide.md) for detailed deployment instructions.

### Quick Deploy Options
- **Frontend**: Firebase Hosting / Vercel
- **Backend**: Google Cloud Run / Railway

## 📝 License

Private Project - All Rights Reserved

## 👨‍💻 Author

Ali Agayev

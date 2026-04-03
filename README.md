# AI-Powered Outfit Recommendation System

This is a full-stack AI-powered Outfit Recommendation System web application built with a modern React + Tailwind CSS frontend and a FastAPI backend. It features AI skin-tone detection, rule-based outfit recommendations based on input preferences, and an outfit virtual try-on simulation using MediaPipe Selfie Segmentation.

## Features Included
1. **User Input System**: Uses React Webcam or Drag & Drop local photo upload. Input fields for occasion and gender.
2. **Skin Tone Detection**: AI analyses image to classify skin tone (Fair/Medium/Dark) and recommends a color palette.
3. **Outfit Recommendation**: Suggests top outfits from the simulated dataset based on the user's occasion, gender, and skin tone.
4. **Outfit Masking (Virtual Try-on)**: Separates the user's upper body using MediaPipe and seamlessly overlays the selected clothing colors realistically based on segmented masks.  
5. **Modern UI**: Polished glassmorphism styles, dark mode interface, and smooth page transitions built with Tailwind CSS.

## Demo Assets Included
The application includes 4 custom-generated realistic clothing assets:
- Men's Casual Red Tee
- Women's Black Party Dress
- Men's Formal Blue Suit
- Women's Casual White Top

## Running Locally

### Prerequisites
- Node.js (v18+)
- Python (3.9+)

### 1. Start the Backend API
The backend requires a few heavy packages (OpenCV, MediaPipe, Scikit-learn). Run the following sequence in the `backend/` folder:

```bash
cd backend

# Create Virtual Environment
python3 -m venv venv
source venv/bin/activate

# Install requirements
pip install -r requirements.txt

# Start Server
uvicorn main:app --port 8000 --reload
```
The backend will run on `http://localhost:8000`.

### 2. Start the Frontend App
Open a new terminal session. Run the following sequence in the `frontend/` folder:

```bash
cd frontend

# Install dependencies (they should be installed already)
npm install

# Start Vite React server
npm run dev
```
The frontend will run on `http://localhost:5173`. Open this URL in your browser!

## Further Extensibility
- Connect `backend/main.py` directly to a JSON database or MongoDB.
- Scale MediaPipe segmentation bounds to compute shoulders-coordinate transformations to stick real images seamlessly or send images to stable diffusion (Flux AI) node.

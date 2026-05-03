# Chest X-Ray AI Diagnostics System

A professional, production-grade clinical radiology system powered by Deep Learning and Generative AI. 

This single-folder project serves a clean, dark-mode medical EHR interface using FastAPI, providing instantaneous pathological analysis via DenseNet121 (`torchxrayvision`) and formal medical reports powered by Gemini AI.

## Features
- **Instant Image Processing:** Upload any chest X-ray image for sub-second pathological probability generation.
- **AI Radiologist Report:** Seamlessly integrates with Google Gemini to synthesize model probabilities into a formal, structured clinical report.
- **Rule-Based Fallback:** Includes a strict 5-second LLM timeout with a deterministic fallback engine to guarantee the system never hangs.
- **Server-Side PDF Reporting:** Generates downloadable, clinical-grade PDF reports directly from the backend using `reportlab`.
- **Flat Architecture:** Designed as a single-folder repo for zero-friction cloning and deployment.

## Quickstart (Local)

1. **Clone the repository and enter the directory:**
   ```bash
   git clone <your-repo-url>
   cd chest-xray-ai
   ```

2. **Create and activate a virtual environment (Optional but recommended):**
   ```bash
   python -m venv venv
   # Windows:
   .\venv\Scripts\activate
   # Mac/Linux:
   source venv/bin/activate
   ```

3. **Install the dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Add your Gemini API Key:**
   Create a `.env` file in the root directory and add:
   ```env
   GEMINI_API_KEY=your_actual_api_key_here
   ```

5. **Run the server:**
   ```bash
   uvicorn main:app --reload
   ```

6. **Open your browser:**
   Navigate to [http://localhost:8000](http://localhost:8000).

## Docker Deployment
To deploy this application via Docker:
```bash
docker build -t chest-xray-ai .
docker run -p 8000:8000 --env GEMINI_API_KEY=your_api_key chest-xray-ai
```

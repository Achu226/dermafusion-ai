# DermaFusion AI

**Explainable Multimodal Foundation AI Framework for Skin Disease Prediction with NLP-Based Dermatologist Assistance and Treatment Response Tracking**

---

## 🌟 Overview

DermaFusion AI is a modular, production-grade medical AI web application built with **Streamlit, PyTorch, SQLAlchemy, and Plotly**. It integrates skin image classification, clinical NLP, Tamil voice assistance, Grad-CAM explainability, and longitudinal treatment response tracking into a unified clinical decision-support interface.

---

## 🚀 Quick Start (Windows PowerShell)

### 1. Create and activate a Python virtual environment
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 2. Install dependencies
```powershell
pip install --upgrade pip
pip install -r dermafusion_ai/requirements.txt
```

### 3. Configure environment variables
Copy `.env.example` to `.env` in the `dermafusion_ai/` directory:
```powershell
Copy-Item dermafusion_ai\.env.example dermafusion_ai\.env
```

### 4. Initialize the database and generate demo data
```powershell
python dermafusion_ai/scripts/initialize_database.py
python dermafusion_ai/scripts/generate_demo_data.py
```

### 5. Launch the Streamlit application
```powershell
streamlit run dermafusion_ai/app.py
```

---

## 📂 Project Directory Structure

```
dermafusion_ai/
├── app.py                      # Main Streamlit application entry point
├── config.py                   # Configuration and environment settings
├── requirements.txt            # Pinned production dependencies
├── requirements-dev.txt        # Development and testing dependencies
├── .env.example                # Environment variable template
├── pytest.ini                  # Pytest configuration
├── pages/                      # Application pages (13 modules)
│   ├── p01_Dashboard.py
│   ├── p02_Patient_Management.py
│   ├── p03_Skin_Analysis.py
│   ├── p04_Tamil_Voice_Assistant.py
│   ├── p05_AI_Results.py
│   ├── p06_Explainable_AI.py
│   ├── p07_Disease_Progression.py
│   ├── p08_Treatment_Response.py
│   ├── p09_Dermatologist_Assistant.py
│   ├── p10_Doctor_Directory.py
│   ├── p11_Reports.py
│   ├── p12_Model_Evaluation.py
│   └── p13_Settings.py
├── src/                        # Core business logic, models, database, utils
│   ├── database/               # SQLAlchemy ORM models, DB session, schema
│   ├── preprocessing/          # Image, text, and audio preprocessing
│   ├── models/                 # Neural network architectures
│   ├── inference/              # Prediction and uncertainty pipelines
│   ├── explainability/         # Grad-CAM and feature attribution
│   ├── speech/                 # Tamil STT (Whisper) and TTS (gTTS)
│   ├── tracking/               # Progression & treatment response tracking
│   ├── assistant/              # Clinical NLP & RAG assistant
│   ├── reports/                # ReportLab PDF generator
│   └── utils/                  # Validation, security, logging
├── training/                   # Model training and dataset loaders
├── data/                       # Raw and processed datasets
├── models/                     # Saved model checkpoints
├── storage/                    # Uploaded images and reports
├── scripts/                    # Database init and demo data generators
└── tests/                      # Automated unit and integration tests
```

---

## ⚕️ Medical & Ethical Disclaimer

DermaFusion AI is a **research prototype** designed for exploratory clinical decision support and education. It does **not** provide definitive medical diagnoses, prescriptions, or clinical treatment recommendations. All AI-generated outputs, confidence scores, and Grad-CAM heatmaps must be reviewed and validated by a qualified healthcare professional.

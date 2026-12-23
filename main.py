from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import Response
from pydantic import BaseModel
from typing import List
import sys
import os
import io
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
from typing import List
import sys
import os

from dotenv import load_dotenv
load_dotenv()

from wrapper import predict_image, validate_image
from llm import generate_explanation_async

app = FastAPI(title="Chest X-Ray AI")

@app.on_event("startup")
async def startup_event():
    print("Available routes:")
    for route in app.routes:
        print(f"{route.methods} {route.path}")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class DiseasePrediction(BaseModel):
    name: str
    probability: float

class PredictionResponse(BaseModel):
    diseases: List[DiseasePrediction]
    top_prediction: str
    confidence: str
    study_details: str
    technique: str
    findings_text: str
    impression: str
    risk_level: str
    recommendations: str
    warning: str = None

class ReportData(BaseModel):
    patient_name: str
    patient_age: str
    patient_gender: str
    top_prediction: str
    confidence: str
    study_details: str
    technique: str
    findings_text: str
    impression: str
    risk_level: str
    recommendations: str

PATHOLOGY_DESCRIPTIONS = {
    "Atelectasis": "collapsed lung tissue",
    "Consolidation": "fluid or solid material in the lungs",
    "Infiltration": "substance denser than air within the lung parenchyma",
    "Pneumothorax": "air in the pleural cavity (collapsed lung)",
    "Edema": "fluid accumulation",
    "Emphysema": "abnormal distension of air spaces",
    "Fibrosis": "scarring of lung tissue",
    "Effusion": "fluid in the pleural space",
    "Pneumonia": "infection that inflames the air sacs",
    "Pleural_Thickening": "thickening of the lung lining",
    "Cardiomegaly": "enlarged heart",
    "Nodule": "small abnormal tissue growth",
    "Mass": "large abnormal tissue growth",
    "Hernia": "displacement of organ tissue"
}

@app.post("/api/predict", response_model=PredictionResponse)
async def predict(
    file: UploadFile = File(...),
    patient_name: str = Form(default="Unknown"),
    patient_age: str = Form(default="Unknown"),
    patient_gender: str = Form(default="Unknown"),
    patient_symptoms: str = Form(default="None reported")
):
    print(f"DEBUG: /api/predict called with file {file.filename}")
    if not file.content_type.startswith('image/'):
        raise HTTPException(status_code=400, detail="Invalid file type. Must be an image.")

    try:
        # Read the image bytes
        contents = await file.read()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error processing image: {str(e)}")
        
    # Validate the image
    is_valid, warning_msg, msg = validate_image(contents)
    if not is_valid:
        raise HTTPException(status_code=400, detail=msg)
        
    try:
        # 1. Run inference
        predictions = predict_image(contents)
        # 2. Process results
        sorted_preds = sorted(predictions.items(), key=lambda x: x[1], reverse=True)
        diseases = [{"name": k.replace("_", " "), "probability": v} for k, v in sorted_preds]
        top_pred = diseases[0]
        
        # 3. Generate clinical findings logic
        clinical_findings = []
        for disease in diseases:
            prob = disease["probability"]
            raw_name = disease["name"].replace(" ", "_")
            desc = PATHOLOGY_DESCRIPTIONS.get(raw_name, raw_name.replace("_", " ").lower())
            
            if prob > 0.6:
                clinical_findings.append(f"High likelihood of {desc}")
            elif prob >= 0.4:
                clinical_findings.append(f"Moderate likelihood of {desc}")
            
        if not clinical_findings:
            clinical_findings.append("No significant pathological findings observed (all probabilities < 0.4)")

        # 4. Get LLM interpretation (with fallback timeout)
        patient_info = {
            # The name stays on this server; only these fields may go to Gemini.
            "age": patient_age,
            "gender": patient_gender,
            "symptoms": patient_symptoms
        }
        llm_response = await generate_explanation_async(clinical_findings, patient_info, diseases)
        
        # Fallback if the response is not a dict
        if isinstance(llm_response, str):
            llm_response = {
                "findings_text": llm_response,
                "impression": "Unable to generate structured impression.",
                "risk_level": "Unknown",
                "recommendations": "Consult physician."
            }
            
        return {
            "diseases": diseases,
            "top_prediction": top_pred["name"],
            "confidence": f"{top_pred['probability'] * 100:.1f}%",
            "study_details": "Chest X-ray (PA View)",
            "technique": "Single frontal chest radiograph analyzed using deep learning model.",
            "findings_text": llm_response.get("findings_text", "No detailed findings provided."),
            "impression": llm_response.get("impression", "No impression provided."),
            "risk_level": llm_response.get("risk_level", "Unknown"),
            "recommendations": llm_response.get("recommendations", "None"),
            "warning": warning_msg
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Server error during analysis: {str(e)}")

@app.post("/api/download-report")
async def download_report(data: ReportData):
    try:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=18)
        styles = getSampleStyleSheet()
        
        # Add custom styles
        title_style = ParagraphStyle(
            'TitleStyle',
            parent=styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            textColor=colors.HexColor('#1d4ed8'),
            alignment=1 # Center
        )
        
        heading_style = ParagraphStyle(
            'HeadingStyle',
            parent=styles['Heading2'],
            fontSize=14,
            spaceBefore=15,
            spaceAfter=10,
            textColor=colors.HexColor('#0f172a')
        )
        
        normal_style = styles['Normal']
        normal_style.fontSize = 11
        normal_style.leading = 14
        
        bold_style = ParagraphStyle(
            'BoldStyle',
            parent=normal_style,
            fontName='Helvetica-Bold'
        )

        elements = []
        
        # Title
        elements.append(Paragraph("AI Radiology Report", title_style))
        elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#e2e8f0'), spaceAfter=20))
        
        # Patient Info
        date_str = datetime.now().strftime("%Y-%m-%d %H:%M")
        patient_info_html = f"<b>Patient Name:</b> {data.patient_name} <br/>"
        patient_info_html += f"<b>Age:</b> {data.patient_age} <br/>"
        patient_info_html += f"<b>Gender:</b> {data.patient_gender} <br/>"
        patient_info_html += f"<b>Date of Report:</b> {date_str}"
        elements.append(Paragraph(patient_info_html, normal_style))
        elements.append(Spacer(1, 20))
        
        # Summary
        elements.append(Paragraph("Summary", heading_style))
        summary_html = f"<b>Primary Finding:</b> {data.top_prediction} <br/>"
        summary_html += f"<b>Model Confidence:</b> {data.confidence} <br/>"
        risk_color = '#10b981' if data.risk_level.lower() == 'low' else '#f59e0b' if data.risk_level.lower() == 'moderate' else '#ef4444'
        summary_html += f"<b>Risk Level:</b> <font color='{risk_color}'>{data.risk_level}</font>"
        elements.append(Paragraph(summary_html, normal_style))
        elements.append(Spacer(1, 20))
        
        # Study Details & Technique
        elements.append(Paragraph("Study Details", heading_style))
        elements.append(Paragraph(data.study_details, normal_style))
        elements.append(Spacer(1, 10))
        
        elements.append(Paragraph("Technique", heading_style))
        elements.append(Paragraph(data.technique, normal_style))
        elements.append(Spacer(1, 20))
        
        # Findings
        elements.append(Paragraph("Findings", heading_style))
        findings_html = data.findings_text.replace('<br>', '<br/>').replace('\n', '<br/>')
        elements.append(Paragraph(findings_html, normal_style))
        elements.append(Spacer(1, 20))
        
        # Impression
        elements.append(Paragraph("Impression", heading_style))
        impression_html = data.impression.replace('<br>', '<br/>').replace('\n', '<br/>')
        elements.append(Paragraph(impression_html, bold_style))
        elements.append(Spacer(1, 20))
        
        # Recommendations
        elements.append(Paragraph("Recommendations", heading_style))
        rec_html = data.recommendations.replace('<br>', '<br/>').replace('\n', '<br/>')
        elements.append(Paragraph(rec_html, normal_style))
        
        # Footer Note
        elements.append(Spacer(1, 40))
        elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.gray, spaceAfter=10))
        footer_style = ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, textColor=colors.gray, alignment=1)
        elements.append(Paragraph("Disclaimer: This report is generated by an AI assistant based on a DenseNet121 model. It is not a definitive clinical diagnosis and must be reviewed by a qualified healthcare professional.", footer_style))

        # Build PDF
        doc.build(elements)
        
        pdf_bytes = buffer.getvalue()
        buffer.close()
        
        # Clean filename
        safe_name = "".join([c for c in data.patient_name if c.isalpha() or c.isdigit() or c==' ']).rstrip()
        safe_name = safe_name.replace(' ', '_')
        if not safe_name:
            safe_name = "Patient"
            
        return Response(
            content=pdf_bytes, 
            media_type="application/pdf", 
            headers={"Content-Disposition": f"attachment; filename=AI_Radiology_Report_{safe_name}.pdf"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate PDF: {str(e)}")

from fastapi.responses import FileResponse

@app.get("/")
def serve_home():
    return FileResponse("index.html")

@app.get("/style.css")
def read_css():
    return FileResponse("style.css")

@app.get("/script.js")
def read_js():
    return FileResponse("script.js")

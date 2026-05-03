import os
import json
import asyncio
import google.generativeai as genai

def generate_rule_based_report(diseases: list) -> dict:
    """Fallback logic to generate a report instantly without an LLM."""
    if not diseases:
        return {
            "findings_text": "No significant pathological findings observed.",
            "impression": "Unremarkable study.",
            "risk_level": "Low",
            "recommendations": "Routine follow-up."
        }
        
    top_disease = diseases[0]
    prob = top_disease["probability"]
    name = top_disease["name"]
    
    if prob > 0.6:
        return {
            "findings_text": f"High likelihood of {name} detected based on pathological analysis. Further evaluation is required to confirm the extent of the abnormality.",
            "impression": f"Findings suggest significant probability of {name}.",
            "risk_level": "High",
            "recommendations": "Urgent clinical correlation and specialist consultation required."
        }
    elif prob > 0.4:
        return {
            "findings_text": f"Moderate likelihood of {name} detected. No other major abnormalities observed.",
            "impression": f"Possible early {name} or inflammation.",
            "risk_level": "Moderate",
            "recommendations": "Clinical correlation and follow-up imaging recommended."
        }
    else:
        return {
            "findings_text": "No significant pathological findings observed. Probabilities for all major thoracic conditions are below clinical thresholds.",
            "impression": "Unremarkable study.",
            "risk_level": "Low",
            "recommendations": "Routine follow-up."
        }

def _call_gemini(clinical_findings: list, patient_info: dict) -> dict:
    """Synchronous Gemini call."""
    api_key = os.environ.get("GEMINI_API_KEY")
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-pro')
    patient_context = ""
    if patient_info:
        patient_context = f"""
        Patient Information:
        - Name: {patient_info.get('name', 'Unknown')}
        - Age: {patient_info.get('age', 'Unknown')}
        - Gender: {patient_info.get('gender', 'Unknown')}
        - Symptoms: {patient_info.get('symptoms', 'None reported')}
        """
        
    prompt = f"""
    You are an expert AI radiologist assistant analyzing a Chest X-Ray.
    
    {patient_context}
    
    The AI model has processed the scan and generated the following clinical findings based on raw probabilities:
    {clinical_findings}
    
    Based on the patient context and these findings, generate a professional clinical medical report.
    Use formal, standard radiology language (e.g., "The cardiomediastinal silhouette is unremarkable," "No focal consolidation, pleural effusion, or pneumothorax," or detailing the specific abnormality found).
    Avoid generic filler or conversational language.

    You MUST respond ONLY with a raw JSON object containing exactly the following keys, with no markdown formatting or code blocks:
    "findings_text": A detailed, formal radiology paragraph describing the lung fields, noting detected abnormalities based on the AI findings, or explicitly mentioning the absence of major abnormalities if none are detected.
    "impression": A clear, concise 1-2 sentence summary of the main diagnosis (e.g., "Findings suggest moderate likelihood of infiltration.").
    "risk_level": Exactly one of "Low", "Moderate", or "High" based on the severity of the findings.
    "recommendations": Actionable clinical steps (e.g., "Clinical correlation recommended", "Urgent follow-up imaging advised").
    """
    
    response = model.generate_content(prompt)
    text_response = response.text.strip()
    if text_response.startswith('```json'):
        text_response = text_response[7:-3].strip()
    elif text_response.startswith('```'):
        text_response = text_response[3:-3].strip()
        
    try:
        return json.loads(text_response)
    except json.JSONDecodeError:
        return {
            "findings_text": text_response,
            "impression": "Unable to generate structured impression.",
            "risk_level": "Unknown",
            "recommendations": "Consult physician."
        }

async def generate_explanation_async(clinical_findings: list, patient_info: dict, diseases: list) -> dict:
    """
    Tries to call Gemini asynchronously with a timeout. If it fails or times out,
    it automatically falls back to rule-based logic.
    """
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("\n[WARNING] GEMINI_API_KEY not found. Using fallback rule-based generation.\n")
        return generate_rule_based_report(diseases)
        
    print("Gemini API key loaded successfully, generating explanation...")
    
    try:
        # Run synchronous API call in a thread to prevent blocking
        # Wrap it with a 5-second timeout
        llm_response = await asyncio.wait_for(
            asyncio.to_thread(_call_gemini, clinical_findings, patient_info), 
            timeout=5.0
        )
        return llm_response
    except asyncio.TimeoutError:
        print("\n[WARNING] Gemini API timed out (>5 seconds). Using fallback rule-based generation.\n")
        return generate_rule_based_report(diseases)
    except Exception as e:
        print(f"\n[ERROR] Gemini API failed: {str(e)}. Using fallback rule-based generation.\n")
        return generate_rule_based_report(diseases)

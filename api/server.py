import os
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from fastapi_clerk_auth import ClerkConfig, ClerkHTTPBearer, HTTPAuthorizationCredentials
from openai import OpenAI
import requests
import re
import uuid
from elevenlabs import ElevenLabs

app = FastAPI()

# Add CORS middleware (allows frontend to call backend)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Clerk authentication setup
clerk_config = ClerkConfig(jwks_url=os.getenv("CLERK_JWKS_URL"))
clerk_guard = ClerkHTTPBearer(clerk_config)

class Visit(BaseModel):
    patient_name: str
    date_of_visit: str
    notes: str

class EmailRequest(BaseModel):
    patient_email: EmailStr
    patient_name: str
    consultation_summary: str

class VoiceRequest(BaseModel):
    patient_name: str
    consultation_summary: str

system_prompt = """
You are provided with notes written by a doctor from a patient's visit.
Your job is to summarize the visit for the doctor and provide an email.
Reply with exactly three sections with the headings:
### Summary of visit for the doctor's records
### Next steps for the doctor
### Draft of email to patient in patient-friendly language
"""

def user_prompt_for(visit: Visit) -> str:
    return f"""Create the summary, next steps and draft email for:
Patient Name: {visit.patient_name}
Date of Visit: {visit.date_of_visit}
Notes:
{visit.notes}"""

@app.post("/api/consultation")
def consultation_summary(
    visit: Visit,
    creds: HTTPAuthorizationCredentials = Depends(clerk_guard),
):
    user_id = creds.decoded["sub"]
    client = OpenAI()
    
    user_prompt = user_prompt_for(visit)
    prompt = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    
    stream = client.chat.completions.create(
        model="gpt-5-nano",
        messages=prompt,
        stream=True,
    )
    
    def event_stream():
        for chunk in stream:
            text = chunk.choices[0].delta.content
            if text:
                lines = text.split("\n")
                for line in lines[:-1]:
                    yield f"data: {line}\n\n"
                    yield "data:  \n"
                yield f"data: {lines[-1]}\n\n"
    
    return StreamingResponse(event_stream(), media_type="text/event-stream")

def extract_patient_email_section(summary: str) -> str:
    """Extract the patient email section from the consultation summary"""
    # Look for the "Draft of email to patient" section
    pattern = r"###\s*Draft of email to patient.*?\n\n(.*?)(?=\n###|\Z)"
    match = re.search(pattern, summary, re.DOTALL | re.IGNORECASE)

    if match:
        return match.group(1).strip()

    # If pattern doesn't match, try alternative patterns
    pattern2 = r"draft.*?email.*?patient.*?\n\n(.*?)(?=\n###|\Z)"
    match2 = re.search(pattern2, summary, re.DOTALL | re.IGNORECASE)

    if match2:
        return match2.group(1).strip()

    # If still no match, return the last third of the summary
    lines = summary.split('\n\n')
    if len(lines) >= 3:
        return '\n\n'.join(lines[-len(lines)//3:])

    return summary

def create_email_html(patient_name: str, email_content: str) -> str:
    """Create a professional HTML email template"""
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            body {{
                font-family: Arial, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 600px;
                margin: 0 auto;
                padding: 20px;
            }}
            .header {{
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 30px;
                border-radius: 10px 10px 0 0;
                text-align: center;
            }}
            .content {{
                background: #ffffff;
                padding: 30px;
                border: 1px solid #e0e0e0;
                border-top: none;
            }}
            .footer {{
                background: #f8f9fa;
                padding: 20px;
                border-radius: 0 0 10px 10px;
                text-align: center;
                font-size: 12px;
                color: #6c757d;
            }}
            h1 {{
                margin: 0;
                font-size: 24px;
            }}
            .divider {{
                height: 2px;
                background: linear-gradient(to right, #667eea, #764ba2);
                margin: 20px 0;
            }}
            .email-body {{
                white-space: pre-wrap;
                line-height: 1.8;
            }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>📋 Your Consultation Summary</h1>
        </div>
        <div class="content">
            <p>Dear {patient_name},</p>
            <div class="divider"></div>
            <div class="email-body">{email_content}</div>
            <div class="divider"></div>
            <p><strong>Important:</strong> This summary is for informational purposes. If you have urgent concerns, please contact your healthcare provider immediately.</p>
        </div>
        <div class="footer">
            <p>This email was generated by Healthcare Consultation Assistant</p>
            <p>© 2025 All rights reserved</p>
        </div>
    </body>
    </html>
    """

@app.post("/api/send-email")
def send_consultation_email(
    email_request: EmailRequest,
    creds: HTTPAuthorizationCredentials = Depends(clerk_guard),
):
    """Send consultation summary via email to patient"""
    try:
        user_id = creds.decoded["sub"]

        # Get MailerSend credentials from environment
        mailersend_api_key = os.getenv("MAILERSEND_API_KEY")
        mailersend_domain = os.getenv("MAILERSEND_DOMAIN")

        if not mailersend_api_key:
            raise HTTPException(status_code=500, detail="MailerSend API key not configured")
        if not mailersend_domain:
            raise HTTPException(status_code=500, detail="MailerSend domain not configured")

        # Extract the patient email section from the full summary
        patient_email_content = extract_patient_email_section(email_request.consultation_summary)

        # Create HTML email
        html_content = create_email_html(email_request.patient_name, patient_email_content)

        # Send email via MailerSend REST API
        mailersend_url = "https://api.mailersend.com/v1/email"

        payload = {
            "from": {
                "email": f"noreply@{mailersend_domain}",
                "name": "Healthcare Assistant"
            },
            "to": [
                {
                    "email": email_request.patient_email,
                    "name": email_request.patient_name
                }
            ],
            "subject": f"Your Consultation Summary - {email_request.patient_name}",
            "html": html_content,
            "text": patient_email_content
        }

        headers = {
            "Authorization": f"Bearer {mailersend_api_key}",
            "Content-Type": "application/json"
        }

        response = requests.post(mailersend_url, json=payload, headers=headers)

        # Check if request was successful
        if response.status_code not in [200, 202]:
            raise Exception(f"MailerSend API returned status {response.status_code}: {response.text}")

        return {
            "success": True,
            "message": f"Email sent successfully to {email_request.patient_email}",
            "status_code": 200
        }

    except Exception as e:
        import traceback
        error_traceback = traceback.format_exc()
        print(f"Email sending error: {str(e)}")
        print(f"Traceback: {error_traceback}")
        raise HTTPException(status_code=500, detail=f"Failed to send email: {str(e)}")

@app.post("/api/generate-voice")
def generate_voice(
    voice_request: VoiceRequest,
    creds: HTTPAuthorizationCredentials = Depends(clerk_guard),
):
    """Generate voice audio from consultation summary using ElevenLabs"""
    try:
        user_id = creds.decoded["sub"]

        # Get ElevenLabs API key from environment
        elevenlabs_api_key = os.getenv("ELEVENLABS_API_KEY")
        if not elevenlabs_api_key:
            raise HTTPException(status_code=500, detail="ElevenLabs API key not configured")

        # Extract the patient email section from the full summary
        patient_content = extract_patient_email_section(voice_request.consultation_summary)

        # Initialize ElevenLabs client
        client = ElevenLabs(api_key=elevenlabs_api_key)

        # Create audio directory if it doesn't exist
        audio_dir = Path("static/audio")
        audio_dir.mkdir(parents=True, exist_ok=True)

        # Generate unique filename
        audio_filename = f"consultation_{uuid.uuid4().hex[:8]}.mp3"
        audio_path = audio_dir / audio_filename

        # Generate audio using ElevenLabs
        # Using Rachel voice (warm, friendly female voice - great for healthcare)
        audio_generator = client.text_to_speech.convert(
            voice_id="21m00Tcm4TlvDq8ikWAM",  # Rachel voice
            output_format="mp3_44100_128",
            text=patient_content,
            model_id="eleven_multilingual_v2"
        )

        # Write audio to file
        with open(audio_path, "wb") as f:
            for chunk in audio_generator:
                f.write(chunk)

        # Return the audio URL
        audio_url = f"/audio/{audio_filename}"

        return {
            "success": True,
            "audio_url": audio_url,
            "message": "Voice generated successfully"
        }

    except Exception as e:
        import traceback
        error_traceback = traceback.format_exc()
        print(f"Voice generation error: {str(e)}")
        print(f"Traceback: {error_traceback}")
        raise HTTPException(status_code=500, detail=f"Failed to generate voice: {str(e)}")

@app.get("/health")
def health_check():
    """Health check endpoint for AWS App Runner"""
    return {"status": "healthy"}

# Serve static files (our Next.js export) - MUST BE LAST!
static_path = Path("static")
if static_path.exists():
    # Serve index.html for the root path
    @app.get("/")
    async def serve_root():
        return FileResponse(static_path / "index.html")
    
    # Mount static files for all other routes
    app.mount("/", StaticFiles(directory="static", html=True), name="static")
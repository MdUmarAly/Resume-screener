from fastapi import FastAPI, Request, Form, UploadFile, File
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from PyPDF2 import PdfReader
import json
import re

app = FastAPI()

# Static & templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# ---------- BASIC TEXT CLEANING ----------
def extract_words(text: str):
    text = text.lower()
    # convert some phrases
    text = text.replace("machine learning", "ml")
    text = text.replace("data science", "datasci")

    # keep only alphabets
    words = re.findall(r"[a-z]+", text)

    stop = {
        "we", "need", "looking", "for", "a", "an", "the", "with", "and", "to",
        "in", "as", "is", "are", "you", "your", "our", "who", "having", "of",
        "on", "at", "this", "that", "job", "role", "position", "hire", "hiring",
        "i", "am", "have", "has"
    }

    return [w for w in words if w not in stop and len(w) > 2]


# ---------- SKILL MAP (YEHI MAGIC HAI) ----------
WEB_SKILLS = {"html", "css", "javascript", "js", "react"}
PYTHON_BACKEND_SKILLS = {"python", "django", "flask", "api", "rest", "sql"}
DATA_SKILLS = {"python", "pandas", "numpy", "ml", "datasci", "statistics", "sql"}

def infer_required_skills(job_words):
    required = set()

    jw = set(job_words)

    # direct skills mentioned
    for w in jw:
        if w in WEB_SKILLS or w in PYTHON_BACKEND_SKILLS or w in DATA_SKILLS:
            required.add(w)

    # web / frontend dev
    if "web" in jw or "frontend" in jw or "front" in jw:
        required |= WEB_SKILLS

    # backend dev
    if "backend" in jw or "back" in jw or "api" in jw:
        required |= PYTHON_BACKEND_SKILLS

    # python dev
    if "python" in jw:
        required |= PYTHON_BACKEND_SKILLS

    # data / analyst / scientist
    if "data" in jw or "analyst" in jw or "datasci" in jw or "ml" in jw:
        required |= DATA_SKILLS

    # fallback: agar kuch bhi infer nahi hua, to job_words hi use kar lete
    if not required:
        required = jw

    return sorted(required)


# ---------- MATCH SKILLS ----------
def match_skills(job_text: str, resume_text: str):
    job_words = extract_words(job_text)
    res_words = extract_words(resume_text)

    required = infer_required_skills(job_words)
    res_set = set(res_words)

    matched = [w for w in required if w in res_set]
    missing = [w for w in required if w not in res_set]

    coverage = len(matched) / len(required) if required else 0.0

    return {
        "matched": matched,
        "missing": missing,
        "coverage": round(coverage, 3)
    }


# ---------- SCORE = SIRF SKILL COVERAGE ----------
def score_resume(job_text: str, resume_text: str):
    sk = match_skills(job_text, resume_text)

    # yahin par hum "score" bhi coverage hi le rahe
    score = sk["coverage"]

    return {
        "id": "uploaded",
        "score": score,
        "matched": sk["matched"],
        "missing": sk["missing"],
        "coverage": sk["coverage"],
    }


# ---------- HOME ROUTE ----------
@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    # try to prefill job desc from sample_job.json (optional)
    try:
        with open("sample_job.json", "r", encoding="utf-8") as f:
            job = json.load(f).get("text", "")
    except Exception:
        job = ""

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "job_text": job,
            "resume_text": "",
            "results": None,
            "verdict": ""
        }
    )


# ---------- ANALYZE ROUTE ----------
@app.post("/analyze", response_class=HTMLResponse)
async def analyze(
    request: Request,
    job_text: str = Form(...),
    resume_text: str = Form(...)
):
    result = score_resume(job_text, resume_text)
    score = result["score"]

    # Strict-ish but skill-smart thresholds
    if score >= 0.7:
        verdict = "Excellent Match"
    elif score >= 0.45:
        verdict = "Good Match"
    elif score >= 0.2:
        verdict = "Average Match"
    else:
        verdict = "Poor Match"

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "job_text": job_text,
            "resume_text": resume_text,
            "results": [result],
            "verdict": verdict
        }
    )


# ---------- PDF UPLOAD (TEXT FILL KELIYE) ----------
@app.post("/upload_pdf", response_class=HTMLResponse)
async def upload_pdf(
    request: Request,
    pdf_file: UploadFile = File(...)
):
    try:
        reader = PdfReader(pdf_file.file)
        text = ""
        for page in reader.pages:
            text += page.extract_text() or ""
            text += "\n"

        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "job_text": "",
                "resume_text": text,
                "results": None,
                "verdict": ""
            }
        )
    except Exception as e:
        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "job_text": "",
                "resume_text": "",
                "results": None,
                "verdict": f"Error reading PDF: {e}"
            }
        )
from mcp.server import MCPServer
import json
from pathlib import Path
import uuid
import re

# Full reference version of the JobFit MCP server.
# This file demonstrates all 3 MCP primitives:
# - Tools: model-controlled actions
# - Resources: app-controlled context/data
# - Prompts: user-controlled reusable templates

mcp = MCPServer("jobfit-mcp-server")
DATA_FILE = Path(__file__).parent / "data.json"


def load_data() -> dict:
    if not DATA_FILE.exists():
        return {
            "resume": "",
            "jobs": [],
            "tailored_resumes": [],
            "drafts": []
        }
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data: dict) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def _find_job(data: dict, job_id: str) -> dict | None:
    for job in data.get("jobs", []):
        if job.get("id") == job_id:
            return job
    return None


def _normalize(text: str) -> str:
    text = text.lower()
    aliases = {
        "javascript": "js",
        "typescript": "ts",
        "python3": "python",
        "node.js": "node",
        "nodejs": "node",
        "react.js": "react",
        "postgres": "postgresql",
        "k8s": "kubernetes",
        "c++": "cpp",
        "c#": "csharp",
        ".net": "dotnet",
        "golang": "go",
    }
    for old, new in aliases.items():
        text = text.replace(old, new)
    return text


def _extract_skills(text: str) -> set[str]:
    text = _normalize(text)
    skill_phrases = [
        "machine learning", "data analysis", "rest api", "software engineer",
        "backend developer", "frontend developer", "full stack", "ci cd",
        "unit testing", "system design", "cloud computing",
    ]
    stop = {
        "the", "and", "for", "with", "you", "our", "are", "this", "that", "have",
        "will", "your", "from", "who", "job", "role", "work", "team", "experience",
        "years", "year", "skills", "skill", "ability", "using", "use", "new",
        "join", "company"
    }
    found = set()
    for phrase in skill_phrases:
        if phrase in text:
            found.add(phrase)
    tokens = re.findall(r"[a-z][a-z+#.]{1,}", text)
    for t in tokens:
        if t not in stop:
            found.add(t)
    return found


def _analyze_job_fit(data: dict, job_id: str) -> dict:
    resume = data.get("resume", "")
    if not resume:
        return {"error": "No resume saved yet. Use save_resume first."}

    job = _find_job(data, job_id)
    if job is None:
        return {"error": f"Job not found: {job_id}"}

    resume_skills = _extract_skills(resume)
    job_text = f"{job.get('title', '')} {job.get('description', '')}"
    job_skills = _extract_skills(job_text)

    matched = sorted(resume_skills & job_skills)
    missing = sorted(job_skills - resume_skills)
    score = round((len(matched) / len(job_skills)) * 100) if job_skills else 0

    return {
        "job_id": job["id"],
        "title": job.get("title", ""),
        "company": job.get("company", ""),
        "score": score,
        "matched": matched,
        "missing": missing,
    }


# =========================
# TOOLS (model-controlled)
# =========================

@mcp.tool()
def ping() -> str:
    """Checks if the server is alive."""
    return "pong"


@mcp.tool()
def save_resume(text: str) -> str:
    """Save the user's resume text."""
    data = load_data()
    data["resume"] = text
    save_data(data)
    return "Resume saved successfully."


@mcp.tool()
def get_resume() -> str:
    """Get the saved resume text."""
    data = load_data()
    resume = data.get("resume", "")
    return resume if resume else "No resume found."


@mcp.tool()
def import_resume_file(path: str) -> str:
    """Import resume text from a local file (.txt, .md, .pdf, .docx) and save it."""
    file_path = Path(path).expanduser()
    if not file_path.exists() or not file_path.is_file():
        return f"File not found: {file_path}"

    ext = file_path.suffix.lower()
    try:
        if ext in {".txt", ".md"}:
            text = file_path.read_text(encoding="utf-8", errors="ignore")
        elif ext == ".pdf":
            try:
                from pypdf import PdfReader
            except Exception:
                return "PDF support needs pypdf. Install with: uv add pypdf"
            reader = PdfReader(str(file_path))
            pages = []
            for page in reader.pages:
                pages.append(page.extract_text() or "")
            text = "\n".join(pages)
        elif ext == ".docx":
            try:
                from docx import Document
            except Exception:
                return "DOCX support needs python-docx. Install with: uv add python-docx"
            doc = Document(str(file_path))
            text = "\n".join(p.text for p in doc.paragraphs)
        elif ext == ".doc":
            return "Old .doc format is not supported. Please convert to .docx or .pdf."
        else:
            return f"Unsupported file format: {ext}. Supported: .txt, .md, .pdf, .docx"
    except Exception as e:
        return f"Failed to read resume file: {e}"

    cleaned = re.sub(r"\n{3,}", "\n\n", text).strip()
    if not cleaned:
        return "No text could be extracted. If this is a scanned PDF, paste the resume text or use OCR."

    data = load_data()
    data["resume"] = cleaned
    save_data(data)
    preview = cleaned[:200].replace("\n", " ")
    return f"Resume imported from {file_path.name} ({len(cleaned)} chars). Preview: {preview}"


@mcp.tool()
def add_job(company: str, title: str, description: str, url: str = "") -> str:
    """Save a job posting (pasted from LinkedIn or any website)."""
    data = load_data()
    job = {
        "id": str(uuid.uuid4()),
        "company": company,
        "title": title,
        "description": description,
        "url": url,
        "status": "saved"
    }
    data["jobs"].append(job)
    save_data(data)
    return f"Job saved with id: {job['id']}, title: {job['title']} at {job['company']}."


@mcp.tool()
def list_jobs() -> str:
    """List all saved jobs."""
    data = load_data()
    jobs = data.get("jobs", [])
    if not jobs:
        return "No jobs found."

    lines = []
    for job in jobs:
        lines.append(
            f"ID: {job['id']}, Title: {job.get('title','')}, Company: {job.get('company','')}, Status: {job.get('status','saved')}"
        )
    return "\n".join(lines)


@mcp.tool()
def get_job(job_id: str) -> str:
    """Get one saved job by its ID."""
    data = load_data()
    job = _find_job(data, job_id)
    if job is None:
        return f"No job found with id: {job_id}"

    return (
        f"ID: {job['id']}\n"
        f"Title: {job.get('title', '')}\n"
        f"Company: {job.get('company', '')}\n"
        f"Description: {job.get('description', '')}\n"
        f"URL: {job.get('url', '')}\n"
        f"Status: {job.get('status', 'saved')}"
    )


@mcp.tool()
def analyze_fit(job_id: str) -> str:
    """Compare saved resume with a saved job and show matched/missing skills."""
    data = load_data()
    result = _analyze_job_fit(data, job_id)
    if "error" in result:
        return result["error"]

    matched = result["matched"]
    missing = result["missing"]
    return (
        f"Fit score: {result['score']}%\n"
        f"Job: {result['title']} @ {result['company']}\n\n"
        f"Matched ({len(matched)}): {', '.join(matched[:30])}\n\n"
        f"Missing ({len(missing)}): {', '.join(missing[:30])}\n\n"
        "Note: keyword-based estimate. Use AI to review full context."
    )


# ============================
# RESOURCES (app-controlled)
# ============================

@mcp.resource("resume://current")
def resume_resource() -> str:
    """The current saved resume text."""
    data = load_data()
    resume = data.get("resume", "")
    return resume if resume else "No resume saved yet."


@mcp.resource("jobs://all")
def jobs_resource() -> str:
    """All saved jobs as JSON."""
    data = load_data()
    jobs = data.get("jobs", [])
    return json.dumps(jobs, indent=2, ensure_ascii=False)


@mcp.resource("jobs://{job_id}")
def job_resource(job_id: str) -> str:
    """One saved job by ID as JSON."""
    data = load_data()
    job = _find_job(data, job_id)
    if job is None:
        return json.dumps({"error": f"Job not found: {job_id}"}, ensure_ascii=False)
    return json.dumps(job, indent=2, ensure_ascii=False)


# ==========================
# PROMPTS (user-controlled)
# ==========================

@mcp.prompt()
def tailor_resume(job_id: str) -> list[dict]:
    """Create a prompt that asks the AI to tailor the resume for a specific job."""
    data = load_data()
    job = _find_job(data, job_id)
    resume = data.get("resume", "")

    if not resume:
        return [{"role": "user", "content": "No resume is saved yet. Please save a resume first, then run this prompt again."}]
    if job is None:
        return [{"role": "user", "content": f"Job not found: {job_id}. Please provide a valid job_id."}]

    return [
        {
            "role": "user",
            "content": (
                "Tailor my resume for this job.\n\n"
                "Rules:\n"
                "- Keep facts truthful (do not invent experience).\n"
                "- Emphasize relevant skills and projects already in my resume.\n"
                "- Match the job language where honest.\n"
                "- Return: (1) tailored summary, (2) tailored bullet points, (3) missing skills to learn.\n\n"
                f"JOB TITLE: {job.get('title', '')}\n"
                f"COMPANY: {job.get('company', '')}\n"
                f"JOB DESCRIPTION:\n{job.get('description', '')}\n\n"
                f"MY RESUME:\n{resume}"
            )
        }
    ]


@mcp.prompt()
def write_outreach(job_id: str, tone: str = "professional") -> list[dict]:
    """Create a prompt for writing a recruiter/hiring manager outreach message."""
    data = load_data()
    job = _find_job(data, job_id)
    resume = data.get("resume", "")

    if job is None:
        return [{"role": "user", "content": f"Job not found: {job_id}. Please provide a valid job_id."}]

    return [
        {
            "role": "user",
            "content": (
                f"Write a short outreach message for this job.\n"
                f"Tone: {tone}\n\n"
                "Rules:\n"
                "- Keep it concise and human.\n"
                "- Mention 2-3 relevant strengths from my resume.\n"
                "- Do not make fake claims.\n"
                "- Include a clear subject line and a message body.\n\n"
                f"JOB TITLE: {job.get('title', '')}\n"
                f"COMPANY: {job.get('company', '')}\n"
                f"JOB URL: {job.get('url', '')}\n"
                f"JOB DESCRIPTION:\n{job.get('description', '')}\n\n"
                f"MY RESUME:\n{resume if resume else '(No resume saved yet)'}"
            )
        }
    ]


@mcp.prompt()
def interview_prep(job_id: str) -> list[dict]:
    """Create a prompt for interview preparation based on the job and resume."""
    data = load_data()
    job = _find_job(data, job_id)
    resume = data.get("resume", "")
    fit = _analyze_job_fit(data, job_id)

    if job is None:
        return [{"role": "user", "content": f"Job not found: {job_id}. Please provide a valid job_id."}]

    fit_text = json.dumps(fit, indent=2, ensure_ascii=False)
    return [
        {
            "role": "user",
            "content": (
                "Help me prepare for this interview.\n\n"
                "Return:\n"
                "1) 10 likely interview questions (technical + behavioral)\n"
                "2) Strong answer points based on my resume\n"
                "3) Gaps to prepare (based on missing skills)\n"
                "4) A 30-second intro pitch\n\n"
                f"JOB TITLE: {job.get('title', '')}\n"
                f"COMPANY: {job.get('company', '')}\n"
                f"JOB DESCRIPTION:\n{job.get('description', '')}\n\n"
                f"FIT ANALYSIS:\n{fit_text}\n\n"
                f"MY RESUME:\n{resume if resume else '(No resume saved yet)'}"
            )
        }
    ]


if __name__ == "__main__":
    mcp.run(transport="stdio")

from mcp.server import MCPServer
import json
from pathlib import Path
import uuid
import re

mcp = MCPServer("job-mcp-server")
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

@mcp.tool()
def ping() -> str:
    """Checks if the server is alive."""
    return "pong"

@mcp.tool()
def save_resume(text: str) -> str:
    """Saves the user's resume text."""
    data = load_data()
    data["resume"] = text
    save_data(data)
    return "Resume saved successfully."

@mcp.tool()
def get_resume() -> str:
    """Retrieves the user's resume text."""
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
    """Save a job description (pasted from LinkedIn or any website)."""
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
    return f"Job saved with id: {job['id']} , title: {job['title']} at {job['company']}."

@mcp.tool()
def list_jobs() -> list:
    """Lists all saved jobs."""
    data = load_data()
    jobs = data.get("jobs", [])
    if not jobs:
        return "No jobs found."
    lines = []
    for job in jobs:
        lines.append(f"ID: {job['id']}, Title: {job['title']}, Company: {job['company']}, Status: {job['status']}")
    return "\n".join(lines)

@mcp.tool()
def get_job(job_id: str) -> str:
    """Retrieves a specific job by its ID."""
    data = load_data()
    jobs = data.get("jobs", [])
    for job in jobs:
        if job["id"] == job_id:
            return (
             f"ID: {job['id']}\n"
             f"Title: {job['title']}\n"
             f"Company: {job['company']}\n"
             f"Description: {job['description']}\n"
             f"URL: {job['url']}\n"
             f"Status: {job['status']}"
            )
    return f"No job found with id: {job_id}"

@mcp.tool()
def analyze_fit(job_id: str) -> str:
    """Compare saved resume with a saved job and show matched/missing skills."""
    data = load_data()
    resume = data.get("resume", "")
    if not resume:
        return "No resume saved yet. Use save_resume first."

    job = None
    for j in data.get("jobs", []):
        if j["id"] == job_id:
            job = j
            break
    if job is None:
        return f"Job not found: {job_id}"

    def normalize(text: str) -> str:
        text = text.lower()
        aliases = {
            "javascript": "js", "typescript": "ts", "python3": "python",
            "node.js": "node", "nodejs": "node", "react.js": "react",
            "postgres": "postgresql", "k8s": "kubernetes", "c++": "cpp",
            "c#": "csharp", ".net": "dotnet", "golang": "go",
        }
        for old, new in aliases.items():
            text = text.replace(old, new)
        return text

    skill_phrases = [
        "machine learning", "data analysis", "rest api", "software engineer",
        "backend developer", "frontend developer", "full stack", "ci cd",
        "unit testing", "system design", "cloud computing",
    ]
    stop = {"the", "and", "for", "with", "you", "our", "are", "this", "that", "have",
            "will", "your", "from", "who", "job", "role", "work", "team", "experience",
            "years", "year", "skills", "skill", "ability", "using", "use", "new", "join", "company"}

    def extract_skills(text: str) -> set[str]:
        text = normalize(text)
        found = set()
        for phrase in skill_phrases:
            if phrase in text:
                found.add(phrase)
        tokens = re.findall(r"[a-z][a-z+#.]{1,}", text)
        for t in tokens:
            if t not in stop:
                found.add(t)
        return found

    resume_skills = extract_skills(resume)
    job_text = job["title"] + " " + job["description"]
    job_skills = extract_skills(job_text)

    matched = sorted(resume_skills & job_skills)
    missing = sorted(job_skills - resume_skills)
    score = round((len(matched) / len(job_skills)) * 100) if job_skills else 0

    return (
        f"Fit score: {score}%\n"
        f"Job: {job['title']} @ {job['company']}\n\n"
        f"Matched ({len(matched)}): {', '.join(matched[:30])}\n\n"
        f"Missing ({len(missing)}): {', '.join(missing[:30])}\n\n"
        f"Note: keyword-based estimate. Use AI to review full context."
    )

if __name__ == "__main__":
    mcp.run(transport="stdio")
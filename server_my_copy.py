from mcp.server import MCPServer
import json
from pathlib import Path
import uuid
import re

# MY PRACTICE COPY (JobFit MCP Server)
# Goal: rebuild this myself and learn MCP primitives by doing.
# I will start from tools, then add resources, then prompts.

mcp =MCPServer("JobFit MCP Server", version="0.1.0")
DATA_FILE = Path(__file__).parent / "data.json"

def load_data() -> dict:
    if DATA_FILE.exists():
        return{
            "resume": None,
            "jobs": {},
            "drafts": [],
            "tailored_resumes": []
        }
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_data(data: dict) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

# TODO (Step 1 - Tools): retype tools one by one
# - ping
# - save_resume
# - get_resume
# - import_resume_file(path)  # "Import resume text from a local file (.txt/.md/.pdf/.docx) and save it"
#   # Handles: missing file, .txt/.md read, .pdf via pypdf, .docx via python-docx,
#   # old .doc unsupported, scanned/empty PDF warning, cleans text, saves to data.json
# - add_job
# - list_jobs
# - get_job
# - analyze_fit

# TODO (Step 2 - Resources):
# - resume://current
# - jobs://all
# - jobs://{job_id}

# TODO (Step 3 - Prompts):
# - tailor_resume(job_id)
# - write_outreach(job_id, tone)
# - interview_prep(job_id)


if __name__ == "__main__":
    mcp.run(transport="stdio")

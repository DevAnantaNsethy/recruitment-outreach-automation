from __future__ import annotations

import shutil
import time
from pathlib import Path

def customize_resume(candidate_key: str, job_description: str, candidate: dict) -> str:
    scratch = Path("scratch")
    scratch.mkdir(exist_ok=True)
    sources = [Path(path) for path in candidate.get("resume_candidates", [])]
    source = next((path for path in sources if path.exists()), None)
    if not source:
        raise FileNotFoundError(
            f"No resume template found for {candidate_key}. "
            f"Expected one of: {', '.join(str(path) for path in sources)}"
        )

    timestamp = int(time.time())
    safe_name = re_clean_name(candidate["name"])
    output_docx = scratch / f"{safe_name}_Resume_{timestamp}.docx"
    output_pdf = scratch / f"{safe_name}_Resume_{timestamp}.pdf"

    if source.suffix.lower() == ".pdf":
        return str(source.resolve())

    shutil.copy2(source, output_docx)

    try:
        from docx2pdf import convert

        convert(str(output_docx), str(output_pdf))
    except Exception as exc:
        raise RuntimeError(
            "DOCX-to-PDF conversion failed. Microsoft Word must be installed and licensed."
        ) from exc

    return str(output_pdf)


def re_clean_name(name: str) -> str:
    return "".join(char if char.isalnum() else "_" for char in name).strip("_")

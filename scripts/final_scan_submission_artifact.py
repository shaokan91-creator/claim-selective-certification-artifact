from __future__ import annotations

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "submission_artifact_stage"


PATH_DENYLIST = [
    "archive",
    "pdf_visual_checks",
    "style_samples",
    "r009_",
    "final_holdout",
    "uccr_manual_audit_packet",
    ".claude",
    ".pytest_cache",
]

CONTENT_REGEXES = [
    ("windows_user_path", re.compile(r"[A-Za-z]:\\Users\\[^\\\s]+", re.I)),
    ("project_abs_path", re.compile(r"[A-Za-z]:\\[^\n\r]{0,120}RAG", re.I)),
    ("api_key_assign", re.compile(r"api[_-]?key\s*[:=]\s*\S+", re.I)),
    ("token_assign", re.compile(r"token\s*[:=]\s*\S+", re.I)),
    ("secret_assign", re.compile(r"secret\s*[:=]\s*\S+", re.I)),
    ("password_assign", re.compile(r"password\s*[:=]\s*\S+", re.I)),
]

TEXT_EXT_SKIP = {".png", ".jpg", ".jpeg", ".pdf", ".pyc", ".pkl", ".bin", ".pt", ".pth", ".npz", ".npy", ".zip"}


def main() -> None:
    if not STAGE.exists():
        raise FileNotFoundError("submission_artifact_stage/ does not exist. Run build_submission_artifact_stage.py first.")

    files = [p for p in STAGE.rglob("*") if p.is_file()]
    path_hits: list[str] = []
    content_hits: list[str] = []

    for f in files:
        rel = str(f.relative_to(STAGE)).replace("\\", "/")
        if any(tok in rel for tok in PATH_DENYLIST):
            path_hits.append(rel)

        if f.suffix.lower() in TEXT_EXT_SKIP:
            continue

        text = f.read_text(encoding="utf-8", errors="ignore")
        for label, rx in CONTENT_REGEXES:
            m = rx.search(text)
            if m:
                content_hits.append(f"{rel}\t{label}\t{m.group(0)[:160]}")

    report = [
        "FINAL_ARTIFACT_SCAN",
        f"FILE_COUNT={len(files)}",
        f"PATH_HITS={len(path_hits)}",
        f"CONTENT_HITS={len(content_hits)}",
        "",
        "[PATH_HITS]",
    ]
    report.extend(path_hits or ["NONE"])
    report.extend(["", "[CONTENT_HITS]"])
    report.extend(content_hits or ["NONE"])

    report_path = STAGE / "FINAL_SCAN_REPORT.txt"
    report_path.write_text("\n".join(report) + "\n", encoding="utf-8")

    print(f"Scanned files: {len(files)}")
    print(f"Path hits: {len(path_hits)}")
    print(f"Content hits: {len(content_hits)}")
    print(f"Report: {report_path}")


if __name__ == "__main__":
    main()

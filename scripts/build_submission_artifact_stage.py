from __future__ import annotations

import json
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "artifact" / "package_manifest.json"
DEFAULT_STAGE_DIR = ROOT / "submission_artifact_stage"


def iter_manifest_files(manifest: dict) -> list[Path]:
    files: list[Path] = []
    for item in manifest["include"]:
        path = ROOT / item
        if path.is_file():
            files.append(path)
        elif path.is_dir():
            files.extend(sorted(p for p in path.rglob("*") if p.is_file()))
        else:
            raise FileNotFoundError(f"Manifest path does not exist: {item}")
    return files


def main() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    stage_dir = DEFAULT_STAGE_DIR

    if stage_dir.exists():
        shutil.rmtree(stage_dir)
    stage_dir.mkdir(parents=True, exist_ok=True)

    files = iter_manifest_files(manifest)

    for src in files:
        rel = src.relative_to(ROOT)
        dst = stage_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)

    summary_path = stage_dir / "STAGING_SUMMARY.txt"
    summary_lines = [
        "SUBMISSION_ARTIFACT_STAGE=READY_FOR_SCAN",
        f"MANIFEST={MANIFEST_PATH.relative_to(ROOT)}",
        f"FILE_COUNT={len(files)}",
        "",
        "Copied files:",
    ]
    summary_lines.extend(str(f.relative_to(ROOT)).replace("\\", "/") for f in files)
    summary_path.write_text("\n".join(summary_lines) + "\n", encoding="utf-8")

    print(f"Created stage directory: {stage_dir}")
    print(f"Copied files: {len(files)}")
    print(f"Summary file: {summary_path}")


if __name__ == "__main__":
    main()

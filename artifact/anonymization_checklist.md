# Anonymization Checklist

Use this checklist before creating a public archive or upload.

## Required checks

- [ ] No absolute local paths.
- [ ] No user names, machine names, company names, or private directory names.
- [ ] No credentials, API keys, tokens, cookies, or private endpoint URLs.
- [ ] No `.claude/` directory.
- [ ] No local caches such as `.pytest_cache/`.
- [ ] No editor metadata or personal notes.
- [ ] No process snapshots unless explicitly anonymized.
- [ ] No internal or future human-validation workspaces unless explicitly anonymized, reviewed, and intended for submission.
- [ ] No non-anonymous paper metadata.
- [ ] No private raw download logs that identify local machines.

## Suggested grep checks

Run from the repository root before packaging. Replace the placeholder terms with the local identifiers relevant to the staging machine:

```bash
rg -n "<drive-prefix>|<local-user>|<private-organization>|\\.claude|api[_-]?key|token|secret|password" \
  artifact src scripts tests data outputs requirements.txt requirements_training.txt
```

Matches in this checklist or explicit exclude lists are expected. Any match in payload files should be reviewed and removed unless explicitly justified.

## Package boundary

Recommended include set:

- `artifact/`
- `src/`
- `scripts/`
- `tests/`
- `data/splits/primary_real_source/`
- `data/stress_sets/`
- `data/frozen_eval/final_holdout_v1/`
- selected `outputs/` listed in `artifact/README.md`
- `requirements.txt`
- `requirements_training.txt`

Recommended exclude set:

- `.claude/`
- `.pytest_cache/`
- `scripts/archive/`
- `archive/`
- `data/annotation/`
- `data/annotations/reviews/`
- `data/frozen_eval/final_holdout_v1/`
- `process/`
- `research/snapshots/`
- `outputs/diagnostics/pdf_visual_checks/`
- `outputs/diagnostics/style_samples/`
- `outputs/diagnostics/r009_*`
- `data/stress_sets/r009_*`
- `outputs/verification/uccr_manual_audit_packet_2026-04-24/`
- local LaTeX build caches if not needed for reproduction
- any file containing non-anonymous provenance.

## Final release status

Current status:

```text
ANONYMIZATION_PACKAGE_STATUS=SUPPLEMENT_CANDIDATE_NEEDS_FINAL_SCAN
```

This scaffold defines what should go into the anonymous artifact. A final public archive still requires a separate packaging pass and anonymization scan before upload.

Recommended packaging step before the final scan:

```bash
python scripts/build_submission_artifact_stage.py
```

Then run the final grep / metadata / filename scan over `submission_artifact_stage/`.

Suggested automated pass:

```bash
python scripts/final_scan_submission_artifact.py
```

Review `submission_artifact_stage/FINAL_SCAN_REPORT.txt` before creating the upload zip.

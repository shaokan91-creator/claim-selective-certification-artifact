# Submission Compliance Note for NeurIPS 2026 E&D

This submission is framed as an **evaluation/protocol artifact** for a claim-selective certification study in high-risk medical RAG. It is **not** framed as a standalone new-dataset release.

## Intended contribution type

The artifact supports the paper's main scientific claims about:

- a claim-selective certification interface;
- a weak-label certificate protocol;
- calibration of weak-label interpretation via a 100-item human re-audit summary;
- boundary behavior on a derived source/evidence-novel slice; and
- interface-completeness behavior on a source-missing abstention stress slice.

The main contribution is therefore the evaluation methodology, protocol definition, and empirical boundary characterization, rather than the release of a new benchmark dataset as an endpoint in itself.

## What is included for reviewer inspection

The anonymous package is intended to provide direct reviewer access to:

- the primary real-source-only split family;
- the derived source/evidence-novel evaluation slice;
- the stress sets used in the paper;
- the code and scripts needed to reproduce the main tables and diagnostics;
- canonical outputs and verification summaries; and
- machine-readable metadata for the evaluation artifact.

It should avoid bundling reviewer-facing files that are not needed to assess the paper's claims, such as workflow-reviewed holdouts that are not the current main result source or unfinished manual-audit preparation folders.

In the current staging pass, this policy is implemented as a whitelist package manifest rather than a broad directory dump, so the submission bundle can be checked file-by-file before upload.

The repository also includes `scripts/build_submission_artifact_stage.py` to materialize that whitelist into a clean staging directory before the final anonymization scan and zip step.

See:

- `artifact/README.md`
- `artifact/data_manifest.md`
- `artifact/reproduce_main_results.md`
- `artifact/reproduce_diagnostics.md`
- `artifact/expected_outputs.md`
- `artifact/croissant_metadata.json`

## What is intentionally not claimed

This package does **not** claim to be:

- a pristine final no-peek benchmark;
- an expert-adjudicated clinical gold dataset;
- a full source-disjoint benchmark;
- a natural abstention benchmark; or
- a deployment-ready clinical validation package.

## Resource-access expectation

For NeurIPS 2026 E&D compliance, the final submission package should ensure that:

- code and split artifacts are accessible to reviewers at submission time;
- access does not require contacting the authors directly;
- anonymous hosting does not leak author or institutional identity; and
- the code and metadata are sufficiently documented for meaningful review of the paper's claims.

## Croissant scope

`artifact/croissant_metadata.json` documents the **evaluation artifact** used by the submission, including split construction, stress slices, provenance boundaries, and Responsible AI notes. It should be interpreted as machine-readable metadata for the submission artifact, not by itself as evidence that the paper's main contribution is a standalone new-dataset release.

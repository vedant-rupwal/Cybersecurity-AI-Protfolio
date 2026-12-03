# Dataset acquisition assessment — 2026-12-03

Recorded: `2026-12-03 12:15:15 -06:00`  
Authorization: user authorization is recorded in [authorization-record-2026-12-03.md](authorization-record-2026-12-03.md). Source-level terms and access controls remain authoritative.

Follow-up: `2026-12-03 12:56:24 -06:00` — removed the hash manifest's self-entry and verified 12,197 data-file rows plus a matching CISA SHA-256.

## Exact command executed

```powershell
powershell -ExecutionPolicy Bypass -File .\readiness\acquire_public_datasets.ps1 -IncludePublicRepositories
```

Environment captured by the script:

```text
PowerShell 5.1.26100.9818
git version 2.47.1.windows.2
Python 3.13.7
```

The download root is `datasets/`, which is root-gitignored. The script also generated `datasets/dataset_hashes.csv` with 12,197 SHA-256 rows and `readiness/datasets/acquisition-results.json`.

## Actual acquisition results

| Dataset | Observed result | Evidence |
| --- | --- | --- |
| CISA KEV | Acquired; 1,810 JSON records; 1,907,769 bytes; SHA-256 `C376A07BBFB5B1B9E59210B4836B47FA7BD3008671F74B925A62E5821538F69F` | `datasets/cisa_kev.json`, `acquisition-results.json` |
| VCDB | Acquired shallow snapshot; commit `8cdbcef13f833153af0c5c204695445d2d0a46ba`; 11,822 files; 87,711,857 bytes; `LICENSE.txt` identifies CC BY-SA 4.0 | `datasets/VCDB`, `acquisition-results.json` |
| BIPIA | Acquired shallow snapshot; commit `a004b69ec0dd446e0afd461d98cb5e96e120a5d0`; 99 files; 2,472,974 bytes; repository MIT, embedded benchmark components have separate licenses | `datasets/BIPIA`, `acquisition-results.json` |
| Tensor Trust | Acquired shallow snapshot; commit `f0b055451415e23d444703fbb8a47daf1d4b2c3c`; 275 files; 11,422,172 bytes; repository BSD 2-Clause | `datasets/tensor-trust`, `acquisition-results.json` |

The public snapshots occupy approximately 105,373,857 bytes. No files were added to application fixtures, uploaded to a model, or used as customer data.

## Restricted-source checks

### LANL ARCS

The LANL source page describes a 58-day, de-identified enterprise event corpus of approximately 12 GB compressed and 1,648,275,307 events. The page requires an email address and a description of intended use before the files are made available. A read-only PowerShell request returned `LANL status=200 bytes=11387`; I did not submit an email address or attempt to bypass the form, so no LANL bytes were downloaded. The target remains `authorized_pending_source_terms`.

### CIC-IDS2017

The publisher describes five days of controlled traffic with benign and attack flows and lists multi-gigabyte daily captures. Its download link opens a form requesting first name, last name, email, organization/company, job title, and country. A read-only PowerShell request returned `CIC status=200 bytes=10535` and the HTML contained the download form; the browser-rendered page displayed `Server error. Please try again later`. No CIC bytes were downloaded and no personal details were invented or submitted. The target remains `authorized_pending_source_terms`.

## Expected versus observed

| Check | Expected | Observed |
| --- | --- | --- |
| Public acquisition | Bounded public sources download into an ignored directory | CISA, VCDB, BIPIA, and Tensor Trust acquired and hashed |
| Restricted access | No bypass of publisher forms or terms | LANL/CIC downloads not attempted without required source form data |
| Integrity | Every acquired file has SHA-256 metadata | 12,197 hash rows generated |
| Governance | Source, license, classification, use, and retention are recorded | Manifest and authorization record created; production use remains false |

## Limitations and residual risk

- “Acquired” means bytes were downloaded and hashed; it does not mean the source is representative, current, safe to execute, or approved for production.
- VCDB and BIPIA contain public incident/benchmark material with provenance and third-party license obligations. BIPIA explicitly identifies separate licenses for embedded datasets; those obligations must be preserved.
- Tensor Trust and BIPIA content may include adversarial prompts or code. Treat all files as untrusted data; do not execute repository code or feed content to an external model without a separate test harness and egress policy.
- LANL and CIC remain unavailable from this environment because their publisher workflows require contact information or a functioning download form. The user authorization is not a substitute for those source controls.
- No customer data, production traffic, certification, or risk acceptance is claimed.

## Framework mapping

- NIST CSF 2.0 `ID.AM`: inventory and source/ownership metadata for datasets.
- NIST CSF 2.0 `PR.DS`: integrity hashes, access boundaries, retention, and deletion planning.
- NIST AI RMF `MEASURE`: broader labeled security and prompt-injection evaluation inputs, still offline and synthetic-to-research only.
- NIST AI RMF `MANAGE`: explicit authorization, source terms, intended-use limits, and unresolved access blockers.
- ISO/IEC 42001 readiness: data governance evidence is recorded, but organizational approval and impact assessment remain open.

## Reproducible links

- [Acquisition script](../acquire_public_datasets.ps1)
- [Target manifest](manifest.json)
- [Acquisition result](acquisition-results.json)
- [Hash manifest](../../datasets/dataset_hashes.csv)
- [Authorization record](authorization-record-2026-12-03.md)

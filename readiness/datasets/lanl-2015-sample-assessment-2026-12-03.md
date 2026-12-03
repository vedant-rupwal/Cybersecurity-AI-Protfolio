# LANL 2015 bounded sample assessment

**Acquired/validated:** `2026-12-03 14:04:23 -06:00`

The user supplied publisher-hosted LANL data-fence URLs and the source description states a CC0 license. The bearer token is intentionally omitted from this evidence file. Only a bounded prefix of each large archive and the complete 4,846-byte red-team file were downloaded; the multi-gigabyte archives were not downloaded in full.

## Source and terms

- Canonical source: `https://csr.lanl.gov/data/cyber1/`
- Publisher data-fence path: `https://csr.lanl.gov/data-fence/<redacted>/cyber1/<file>`
- License supplied with the source description: CC0 1.0.
- Citation supplied with the source description: A. D. Kent, “Comprehensive, Multi-Source Cyber-Security Events,” Los Alamos National Laboratory, DOI `10.17021/1179829` (2015).
- User authorization is recorded in `authorization-record-2026-12-03.md`; no real customer data or production use is authorized.

## Exact bounded acquisition

The read-only header check used the publisher URLs and observed `HTTP/1.1 200 OK`, `Content-Type: application/x-gzip`, and `Accept-Ranges: bytes` for all five files. The advertised content lengths were 7,626,505,158 (`auth`), 2,358,611,874 (`proc`), 1,083,479,090 (`flows`), 185,104,940 (`dns`), and 4,846 (`redteam`) bytes.

Bounded downloads were run from the repository root:

```powershell
$dir='datasets/lanl-2015'
New-Item -ItemType Directory -Force -Path $dir
$base='https://csr.lanl.gov/data-fence/<redacted>/cyber1'
curl.exe -L --fail --retry 3 --range 0-8388607 --max-filesize 16777216 "$base/auth.txt.gz" -o "$dir/auth.txt.gz.sample"
curl.exe -L --fail --retry 3 --range 0-8388607 --max-filesize 16777216 "$base/proc.txt.gz" -o "$dir/proc.txt.gz.sample"
curl.exe -L --fail --retry 3 --range 0-8388607 --max-filesize 16777216 "$base/flows.txt.gz" -o "$dir/flows.txt.gz.sample"
curl.exe -L --fail --retry 3 --range 0-8388607 --max-filesize 16777216 "$base/dns.txt.gz" -o "$dir/dns.txt.gz.sample"
curl.exe -L --fail --retry 3 "$base/redteam.txt.gz" -o "$dir/redteam.txt.gz"
python readiness/datasets/validate_lanl_samples.py
```

## Observed files and integrity

| File | Scope | Bytes | SHA-256 | Validation |
| --- | --- | ---: | --- | --- |
| `auth.txt.gz.sample` | first 8 MiB only | 8,388,608 | `fc56788685963e1313eb6060d84e89826af2f712d2b2c5d041fba69f7d8b5e84` | 3 readable lines; 9 fields each |
| `proc.txt.gz.sample` | first 8 MiB only | 8,388,608 | `e1ac1995362ec02567979b5bc557e4aec3042cecc38e92dbc6e92bb1ffc89100` | 3 readable lines; 5 fields each |
| `flows.txt.gz.sample` | first 8 MiB only | 8,388,608 | `1d49d5b25bb984781654bddee9fa211b77ef433e553aeac27b056ac8983ac190` | 3 readable lines; 9 fields each |
| `dns.txt.gz.sample` | first 8 MiB only | 8,388,608 | `292306f607011476613789180fb2b14152ea7d2571e0321fbcd9d552cf04f516` | 3 readable lines; 3 fields each |
| `redteam.txt.gz` | complete file | 4,846 | `606635837c684ad11e464075ecf97bc5df325ff7d7f64614d2d8c8af18051669` | 749 records; 4 fields each |

## Expected versus observed

| Check | Expected | Observed |
| --- | --- | --- |
| Publisher access | HTTP 200 and gzip content | Passed for all five files |
| Range control | Large files capped at 8 MiB | Four large files are exactly 8,388,608 bytes |
| Ground truth | Complete small red-team file | 4,846 bytes and 749 four-field records |
| Schema smoke test | Field counts 9/5/9/3/4 | Passed on three records per source |
| Production boundary | No application or customer-data import | No project fixture, model, or production path was touched |

## Limitations and risk

- The four large files are intentionally truncated gzip prefixes. They are suitable for bounded smoke testing, not full-file decompression, record counts, or representative benchmark claims.
- The red-team file is complete, but its relationship to the bounded event prefixes has not been assumed; correlation requires a deliberate time/window selection and a documented benchmark.
- Despite the supplied CC0 terms, classify the de-identified enterprise events as sensitive research data. Keep bytes under ignored `datasets/`, retain hashes and source metadata, and record deletion when retired.
- The original LANL source gate is **partially resolved** for this bounded publisher-hosted sample. Full LANL acquisition and CIC-IDS2017 access remain separate gates.

## Framework mapping

- NIST CSF 2.0 `ID.AM`: source, file scope, schema, and integrity inventory.
- NIST CSF 2.0 `PR.DS`: hash, ignored storage, bounded retention, and deletion controls.
- NIST AI RMF `MEASURE`: bounded real-world security-event input for offline evaluation.
- NIST AI RMF `MANAGE`: authorization, non-production boundary, and residual-risk record.
- ISO/IEC 42001 readiness: data classification, provenance, licensing, and lifecycle evidence; owner sign-off remains open.


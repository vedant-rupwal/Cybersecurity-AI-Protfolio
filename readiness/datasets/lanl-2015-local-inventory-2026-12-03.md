# LANL 2015 local-file inventory

**Inventory timestamp:** `2026-12-03 14:10:04 -06:00`

This record covers files already present in the ignored repository `datasets/` directory. No file was moved, renamed, deleted, or imported into an application path.

## Source and authorization

- Publisher source: `https://csr.lanl.gov/data/cyber1/`
- The user supplied the publisher data-fence links and source description, including CC0 1.0 terms and the LANL citation/DOI.
- The bearer URL token is not reproduced in this file.
- User acquisition authorization is recorded in `authorization-record-2026-12-03.md`.

## Inventory and comparison

| Dataset | Local path | Expected publisher bytes | Local bytes | SHA-256 | Status |
| --- | --- | ---: | ---: | --- | --- |
| Authentication | `datasets/Unconfirmed 990821.crdownload` | 7,626,505,158 | 4,815,524,785 at inventory time | Not computed while locked | **In progress**; filename is browser temporary name |
| Process | `datasets/proc.txt.gz` | 2,358,611,874 | 2,358,611,874 | `AF82F47EBF3FFC6DC392A01F890CAA6157A5C7581A2CF0B1821801347F293AE4` | Complete-size match |
| Network flows | `datasets/flows.txt.gz` | 1,083,479,090 | 1,083,479,090 | `60E0CFEAE74F820E7DAD42A06291941BD329B547439F12705435927278082F98` | Complete-size match |
| DNS | `datasets/dns.txt.gz` | 185,104,940 | 185,104,940 | `3E1CB718BAA6BE7AF7BD376324285BE45D99EE2563D22BC4ABF023572120CAB9` | Complete-size match |
| Red-team ground truth | `datasets/redteam.txt.gz` | 4,846 | 4,846 | `606635837C684AD11E464075ECF97BC5DF325FF7D7F64614D2D8C8AF18051669` | Complete-size match; 749 records |

The four complete files match the publisher-advertised byte lengths from the supplied links. The authentication temporary file is growing and remains locked by another process; its identity is inferred from the 9-field schema in the first three readable records and is not marked complete.

## Commands and observed validation

```powershell
Get-ChildItem -LiteralPath datasets -File |
  Select-Object Name,Length,LastWriteTime
python readiness/datasets/validate_lanl_acquired.py
Get-FileHash -Algorithm SHA256 -LiteralPath datasets/proc.txt.gz,datasets/flows.txt.gz,datasets/dns.txt.gz,datasets/redteam.txt.gz
```

Observed schema smoke test:

- Auth temporary file: 3 readable lines, 9 fields each.
- Process: 3 readable lines, 5 fields each.
- Flows: 3 readable lines, 9 fields each.
- DNS: 3 readable lines, 3 fields each.
- Red-team: 3 readable lines, 4 fields each; full file count 749.

## Safety boundary and next step

- The data remains under ignored `datasets/`; no real customer data, production ingestion, or model upload occurred.
- Do not hash, rename, or process the authentication file until the browser finishes and releases the lock. After completion, verify its final size against 7,626,505,158 bytes, compute SHA-256, and run the same schema check.
- Full-file decompression, record counts for the three large complete files, and benchmark ingestion remain separate, explicitly offline tasks.
- This reduces the LANL 2015 source-access blocker for the files present locally. CIC-IDS2017, production authorization, and human applicability/consent gates remain separate.


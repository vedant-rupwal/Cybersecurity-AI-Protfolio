# LANL 2017 mirror sample acquisition — 2026-12-03

Recorded: `2026-12-03 13:19:20 -06:00`  
Authorization: user authorization is recorded in [authorization-record-2026-12-03.md](authorization-record-2026-12-03.md). The sample remains restricted research data and is not authorized for production or customer-data use.

## Source and scope

The Imperial College mirror publishes the LANL Unified Host and Network Dataset as approximately 90 days of de-identified host and network events, with per-day WLS and NetFlow files. The selected sample is one compressed host-events day and one compressed NetFlow day only. The mirror is not the 2015 comprehensive corpus and contains no red-team file in this sample.

The Hugging Face mirror was inspected but not downloaded. Its page advertises a very large dataset viewer and third-party redistribution; no bulk transfer was attempted.

## Exact commands executed

```powershell
New-Item -ItemType Directory -Force datasets/lanl

curl.exe -I -L --max-time 20 "https://lanl.ma.ic.ac.uk/data/2017/wls/wls_day-02.bz2"
HTTP/1.1 200 OK
Content-Length: 484427415
Content-Type: application/x-bzip2

curl.exe -I -L --max-time 20 "https://lanl.ma.ic.ac.uk/data/2017/netflow/netflow_day-02.bz2"
HTTP/1.1 200 OK
Content-Length: 1077270484
Content-Type: application/x-bzip2

curl.exe -L --fail --retry 3 "https://lanl.ma.ic.ac.uk/data/2017/wls/wls_day-02.bz2" -o "datasets/lanl/wls_day-02.bz2"
curl.exe -L --fail --retry 3 "https://lanl.ma.ic.ac.uk/data/2017/netflow/netflow_day-02.bz2" -o "datasets/lanl/netflow_day-02.bz2"

Get-FileHash -Algorithm SHA256 datasets/lanl/wls_day-02.bz2
E6FAF4C57F688D60403111000787B855604E3C188D1E58A3E020EF5811E32527

Get-FileHash -Algorithm SHA256 datasets/lanl/netflow_day-02.bz2
7E1A148EC1828FF829B613E026769F038A9BC699E5F3D85C4652F4058DF9F019
```

## Expected versus observed

| Check | Expected | Observed |
| --- | --- | --- |
| WLS sample | HTTP 200 and exact bounded file | 484,427,415 bytes downloaded; SHA-256 recorded |
| NetFlow sample | HTTP 200 and exact bounded file | 1,077,270,484 bytes downloaded; SHA-256 recorded |
| Scope control | Only day-02 compressed files | `datasets/lanl/` contains the two selected files; no full mirror was downloaded |
| Integrity | Hashes available before analysis | Both SHA-256 values recorded in the manifest |
| Application safety | No production ingestion | No decompression, model upload, or project-fixture import performed |

## Bounded readability check

At `2026-12-03 13:25:06 -06:00`, the following command read exactly three lines from each compressed file without writing decompressed output:

```powershell
python -c "import bz2; p='datasets/lanl/wls_day-02.bz2'; f=bz2.open(p,'rt',encoding='utf-8',errors='replace'); lines=[f.readline() for _ in range(3)]; f.close(); print('wls',sum(bool(x) for x in lines),[x.count(',')+1 for x in lines],sum(len(x.encode()) for x in lines)); p='datasets/lanl/netflow_day-02.bz2'; f=bz2.open(p,'rt',encoding='utf-8',errors='replace'); lines=[f.readline() for _ in range(3)]; f.close(); print('netflow',sum(bool(x) for x in lines),[x.count(',')+1 for x in lines],sum(len(x.encode()) for x in lines))"
```

Observed output: `wls 3 [10, 10, 10] 747` and `netflow 3 [11, 11, 11] 216`. This is a bounded readability check, not full decompression, schema validation, or production-ingestion evidence.

## Classification, retention, and residual risk

- Classification: `restricted_research_dataset`; compressed public-release sample, not customer data.
- Permitted use: offline sample inspection and an explicitly labeled research benchmark only.
- Retention: keep only while the sample benchmark is active; record deletion when retired. The bytes remain under the ignored `datasets/` directory and are not in Git.
- The source page states that most identities are de-identified but some system users, hosts, and well-known ports are not; treat the files as sensitive research data even though they are public-release data.
- Archive hashes do not prove full decompression correctness. Full decompression, schema validation, and ingestion are separate tasks and must remain isolated from production paths.
- The third-party Hugging Face mirror was not downloaded. Provenance and redistribution permission must be checked before any selected-file acquisition.

## Framework mapping

- NIST CSF 2.0 `ID.AM`: source, scope, file inventory, and provenance metadata.
- NIST CSF 2.0 `PR.DS`: integrity hashes, ignored storage boundary, retention, and deletion requirement.
- NIST AI RMF `MEASURE`: a bounded real-world research input for offline security evaluation, not external-model evidence.
- NIST AI RMF `MANAGE`: authorization, source limitations, and explicit non-production use.
- ISO/IEC 42001 readiness: data classification and lifecycle evidence; organizational impact assessment and owner sign-off remain open.

## Reproducible evidence

- [LANL source manifest entry](manifest.json)
- [Dataset authorization record](authorization-record-2026-12-03.md)
- [Public dataset acquisition assessment](acquisition-assessment-2026-12-03.md)

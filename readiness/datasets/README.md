# Dataset acquisition and governance

This directory records dataset acquisition decisions and reproducible metadata. Downloaded data is intentionally kept outside Git under the ignored repository-root `datasets/` directory. No downloaded dataset is copied into application fixtures or treated as customer data.

## Safety boundary

- The LANL ARCS full corpora remain governed research data. A user-supplied publisher data-fence link and CC0 terms enabled bounded/local sample acquisition; full-file processing, retention approval, and production use remain separate decisions.
- CIC-IDS2017 is also source-gated until its current terms, citation requirements, and retention decision are recorded; user authorization alone does not bypass the publisher's access controls.
- AgentDojo installation is deferred until dependency isolation and license review are complete; installing it into a project environment would change the environment under test.
- Public feeds and research repositories are acquired only into the ignored `datasets/` directory. Their code/data are untrusted inputs and are not imported into production paths.

## Reproducible acquisition

From the repository root:

```powershell
powershell -ExecutionPolicy Bypass -File .\readiness\acquire_public_datasets.ps1 -IncludePublicRepositories
```

The script records:

- source URL and acquisition timestamp;
- repository commit or HTTP response metadata;
- SHA-256 hashes in `datasets/dataset_hashes.csv`;
- file count and byte count;
- a bounded JSON record count where the format is known;
- license/authorization status and limitations.

The acquisition result is written to [acquisition-results.json](acquisition-results.json). A result of `acquired` means only that the public bytes were downloaded and hashed; it does not mean that a dataset is representative, safe for production, or approved for customer data.

The bounded LANL 2017 mirror sample has a separate [integrity and scope assessment](lanl-sample-assessment-2026-12-03.md). The user-supplied LANL 2015 files already present locally have a separate [local inventory](lanl-2015-local-inventory-2026-12-03.md), and the bounded data-fence sample has a separate [source, integrity, and scope assessment](lanl-2015-sample-assessment-2026-12-03.md). The Hugging Face copy was not downloaded in full.

## Classification and retention defaults

| Class | Examples | Default use | Retention |
| --- | --- | --- | --- |
| `public_security_feed` | CISA KEV | Vulnerability prioritization tests | Keep source/hash metadata; delete bytes when no longer needed |
| `public_research_repository` | VCDB, BIPIA, Tensor Trust | Offline security evaluation | Keep only the approved snapshot and hash; review license at each refresh |
| `restricted_research_dataset` | LANL ARCS, CIC-IDS2017 | Only after documented authorization | Time-limited project retention and verified deletion |
| `synthetic_internal` | Existing project fixtures | Regression tests | Repository-controlled, no external identifiers |

No real customer data is authorized by this artifact. Dataset owners must approve any change from offline research to staging or production use.

The user authorization for this bounded research acquisition is recorded in [authorization-record-2026-12-03.md](authorization-record-2026-12-03.md). It does not grant permission to bypass a source's terms or to use any dataset with real customer data.

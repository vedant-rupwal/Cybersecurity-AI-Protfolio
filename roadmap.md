# Development roadmap

The 12-week schedule is a prototype track at roughly 12–15 hours per week. The 24-week schedule in the source material is a later hardening track, not a commitment that all six projects will be enterprise ready within 12 weeks.

| Weeks | Focus | Evidence needed before calling milestone complete |
| --- | --- | --- |
| 1–2 | Zero Trust foundation | Reproducible deployment, identity integration, denied unauthorized access tests, threat model |
| 3–4 | DevSecOps | Secret, source, dependency and image scans; SBOM; artifact verification; blocked build evidence |
| 5–6 | Private enterprise AI | Synthetic departmental corpus, authorized retrieval, local inference, answer evaluation |
| 7–8 | AI security | Versioned adversarial cases, baseline and hardened results, false blocking measurement |
| 9–10 | Security operations | Telemetry, detection rules, controlled incidents and response timing |
| 11–12 | Governance and publication | Risk register, control matrix, cost model, case studies and demonstrations |

## Week 1 checklist

- [x] Verify Git and Python locally.
- [x] Verify VS Code is installed and WSL2 is available (no distribution listed).
- [x] Install Docker Engine and Compose in Ubuntu WSL2; verify with `hello-world`.
- [x] Create a local central portfolio structure.
- [ ] Create remote GitHub repositories when the user resumes publishing (local work preferred for now).
- [x] Draw an initial three-tier architecture.
- [x] Add a synthetic enterprise dataset.
- [x] Develop a basic FastAPI service.
- [x] Run PostgreSQL on a private Docker network and verify that it has no published port.
- [x] Document initial trust boundaries and threats.
- [x] Make the first documented Git commit (`97663e6`, local only).

## Evidence rules

For each project, store test inputs, exact commands, environment details, measured outputs, and limitations. A proposed metric remains a target until a reproducible test has produced a result. Economic models must label assumptions and distinguish estimated productivity value from cash savings.

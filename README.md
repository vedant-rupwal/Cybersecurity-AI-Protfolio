# Secure Enterprise AI Engineering Portfolio

Repository: `Cybersecurity-AI-Protfolio`

An implementation portfolio for six connected security and AI projects plus a sovereign platform integration track. The eventual product concept is a secure enterprise AI platform; each project will also stand on its own. This repository is the local planning and integration home. The targets below are goals, not measured results.

## Projects

| Order | Project | Planned evidence |
| --- | --- | --- |
| 1 | [Zero Trust cloud architecture](projects/zero-trust-cloud-architecture/README.md) | Identity and access tests, private data tier, threat model |
| 2 | [Secure DevSecOps pipeline](projects/secure-devsecops-pipeline/README.md) | Blocked insecure builds, SBOM, signed artifacts |
| 3 | [Privacy-first enterprise AI](projects/privacy-first-enterprise-ai/README.md) | Authorized retrieval, grounded answers, local inference |
| 4 | [AI security evaluation](projects/llm-security-evaluation/README.md) | Reproducible adversarial tests and hardening comparison |
| 5 | [Security operations](projects/automated-security-operations/README.md) | Detection rules, incident playbooks, measured response |
| 6 | [AI governance and risk](projects/enterprise-ai-governance/README.md) | Risk register, control mapping, economic analysis |
| 7 | [Sovereign security platform](projects/sovereign-security-platform/README.md) | Customer-controlled control plane, governed agents, signed offline updates |

The enterprise AI project is the proposed commercial flagship. The sequence above reflects engineering dependencies: identity and delivery controls come first.

## Status

Weeks 1–12 now have timestamped local or hosted milestone evidence, including six publication-ready case studies and a safe demo index. Weeks 13–24 remain staged hardening work; no production readiness or enterprise performance claims are made.

**Early local prototypes exist across all six tracks.** Weeks 1–2 are complete as local milestones using Docker Engine in Ubuntu WSL2. The Zero Trust stack passes live Keycloak access, logout, privilege-change, and signing-key rotation checks, with migrations and backup/restore verified. Live CI scanning, local model inference, broader deployment, and later security outcomes remain open. No production readiness or enterprise performance claims are made.

See [roadmap.md](roadmap.md) for milestones, [progress.md](progress.md) for the 24-week evidence tracker, and [case-studies/README.md](case-studies/README.md) for the six publication-ready case studies. Safe reproducible commands are collected in [demos.md](demos.md).

## Working principles

- Use synthetic data in public examples.
- Keep planned targets separate from results that have actually been measured.
- Record architecture decisions, commands, test outputs, and limitations for each project.
- Reuse shared security contracts across projects without coupling every project to a single deployment.

## Local start

See the [Zero Trust project instructions](projects/zero-trust-cloud-architecture/README.md). The initial API can run with Python alone; the local container stack runs with Docker Engine and Compose in Ubuntu WSL2.

# Secure Enterprise AI Engineering Portfolio

An implementation portfolio for six connected projects. The eventual product concept is a secure enterprise AI platform; each project will also stand on its own. This repository is the local planning and integration home. The targets below are goals, not measured results.

## Projects

| Order | Project | Planned evidence |
| --- | --- | --- |
| 1 | [Zero Trust cloud architecture](projects/zero-trust-cloud-architecture/README.md) | Identity and access tests, private data tier, threat model |
| 2 | [Secure DevSecOps pipeline](projects/secure-devsecops-pipeline/README.md) | Blocked insecure builds, SBOM, signed artifacts |
| 3 | [Privacy-first enterprise AI](projects/privacy-first-enterprise-ai/README.md) | Authorized retrieval, grounded answers, local inference |
| 4 | [AI security evaluation](projects/llm-security-evaluation/README.md) | Reproducible adversarial tests and hardening comparison |
| 5 | [Security operations](projects/automated-security-operations/README.md) | Detection rules, incident playbooks, measured response |
| 6 | [AI governance and risk](projects/enterprise-ai-governance/README.md) | Risk register, control mapping, economic analysis |

The enterprise AI project is the proposed commercial flagship. The sequence above reflects engineering dependencies: identity and delivery controls come first.

## Status

**Early local prototypes exist across all six tracks.** Week 1 is still open because Docker execution and database verification are pending. Identity, protected API access, live scanning, local model inference, deployment, and security outcomes still require implementation and verification. No production readiness or performance claims are made.

See [roadmap.md](roadmap.md) for milestones and [progress.md](progress.md) for the 24-week evidence tracker.

## Working principles

- Use synthetic data in public examples.
- Keep planned targets separate from results that have actually been measured.
- Record architecture decisions, commands, test outputs, and limitations for each project.
- Reuse shared security contracts across projects without coupling every project to a single deployment.

## Local start

See the [Zero Trust project instructions](projects/zero-trust-cloud-architecture/README.md). The initial API can run with Python alone after installing its dependencies; the database deployment needs Docker.

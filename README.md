# Secure Enterprise AI Engineering Portfolio

An implementation portfolio for six connected projects. The eventual product concept is a secure enterprise AI platform; each project will also stand on its own. This repository is the local planning and integration home. The targets below are goals, not measured results.

## Projects

| Order | Project | Planned evidence |
| --- | --- | --- |
| 1 | [Zero Trust cloud architecture](projects/zero-trust-cloud-architecture/README.md) | Identity and access tests, private data tier, threat model |
| 2 | Secure DevSecOps pipeline | Blocked insecure builds, SBOM, signed artifacts |
| 3 | Privacy-first enterprise AI | Authorized retrieval, grounded answers, local inference |
| 4 | AI security evaluation | Reproducible adversarial tests and hardening comparison |
| 5 | Security operations | Detection rules, incident playbooks, measured response |
| 6 | AI governance and risk | Risk register, control mapping, economic analysis |

The enterprise AI project is the proposed commercial flagship. The sequence above reflects engineering dependencies: identity and delivery controls come first.

## Status

**Week 1, Day 1: in progress.** The local project structure, synthetic data, architecture, and initial API are present. Docker, authentication, database persistence, deployment, and security outcomes still require implementation and verification. No production readiness or performance claims are made.

See [roadmap.md](roadmap.md) for milestones and acceptance evidence.

## Working principles

- Use synthetic data in public examples.
- Keep planned targets separate from results that have actually been measured.
- Record architecture decisions, commands, test outputs, and limitations for each project.
- Reuse shared security contracts across projects without coupling every project to a single deployment.

## Local start

See the [Zero Trust project instructions](projects/zero-trust-cloud-architecture/README.md). The initial API can run with Python alone after installing its dependencies; the database deployment needs Docker.

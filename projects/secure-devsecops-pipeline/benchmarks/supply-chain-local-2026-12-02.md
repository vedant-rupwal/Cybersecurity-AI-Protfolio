# Local supply-chain artifact check, 2026-12-02

Syft 1.57.2 and Cosign 3.1.6 Windows binaries were downloaded from their official GitHub releases. Each downloaded file's SHA-256 digest matched the release API digest before execution. The binaries live in the ignored `.tools/supply-chain/` directory.

Syft scanned the Zero Trust API's **Windows Python virtual environment**, producing `zero-trust-venv-2026-12-02.spdx.json` (SPDX 2.3, 81 packages and 171 files). Its SHA-256 digest is `b4beade23b1586b3d1fb87ed0bac6cd33ec63ec20079f4c186023ad64b9c7a69`. The environment includes development dependencies, so this is not a container image SBOM or a complete deployed-artifact inventory. A source-directory scan enumerated only the directory itself and was discarded.

Cosign signed the SBOM with a one-time local key. The public key is `local-demo.pub`; the verification bundle is `zero-trust-venv-2026-12-02.sigstore.json`. Cosign uploaded the signature to the public Sigstore transparency log. The encrypted one-time private key was removed after signing. `cosign verify-blob --key local-demo.pub --bundle zero-trust-venv-2026-12-02.sigstore.json zero-trust-venv-2026-12-02.spdx.json` returned `Verified OK`. Verification of a copy with one appended byte exited 1 with an invalid-signature error.

This establishes integrity of this local SBOM under the saved public key. It does not establish who built the API image, bind the signature to a container digest, prove build provenance, or enforce admission in Kubernetes. The image scan still blocks release, and WSL is currently unavailable for an image-level SBOM or image signing. An unsigned-image rejection test and measured supply-chain overhead remain open.

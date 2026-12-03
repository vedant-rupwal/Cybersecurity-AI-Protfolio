# Blocker and access log

This file records failures, unavailable systems, and missing access that slow or stop progress on the 24-week portfolio. Times use America/Chicago (UTC−06:00). An item stays **Active** until a repeatable check proves it is fixed. When fixed, add the resolution timestamp and verification command; do not delete the historical entry.

## Tracked blockers (active and resolved history)

**Current active items:** B-005, B-006, and B-007. B-001, B-002, B-003, and B-004 are resolved; their original failures remain below for audit history.

### B-001 — Ubuntu WSL VM will not start

- **Status:** Resolved — WSL2 and Docker stack verified
- **Logged:** 2026-12-02 22:45:18 -06:00
- **First observed:** 2026-12-02, exact time not captured in the tool transcript
- **Symptom:** `wsl.exe -d Ubuntu -u root -- echo WSL_OK` returns `Wsl/Service/CreateInstance/CreateVm/E_ABORT` or `Wsl/Service/E_UNEXPECTED` with “Operation aborted” / “Catastrophic failure.” `wsl.exe --list --verbose` still lists Ubuntu as stopped.
- **Context:** Ubuntu's VHD was moved to `D:\WSL\Ubuntu\ext4.vhdx` because C: was nearly full. The VHD exists on D:, D: is healthy, and the WSL registry `BasePath` points to `D:\WSL\Ubuntu`. The move initially failed after transferring the VHD, so the path was repaired and Docker did start once afterward.
- **Impact:** Docker cannot be started locally. Hosted CI now rebuilds and scans the Alpine API image, but local image signing, admission, and Compose-dependent demonstrations remain unavailable for Weeks 4 and 23.
- **What would help:** Restart Windows, then run `wsl.exe -d Ubuntu -u root -- echo WSL_OK`. If it still fails, provide the resulting WSL error or restore WSL/virtualization service access. Do not unregister Ubuntu or delete `D:\WSL\Ubuntu\ext4.vhdx`; it contains the Docker volumes and local stack.
- **Resolution record:** WSL startup succeeded on 2026-12-03 10:51:37 -06:00. On 2026-12-03 10:54:20 -06:00, `wsl -d Ubuntu -- docker ps` showed the API, PostgreSQL, and Keycloak containers running, and `wsl -d Ubuntu -- docker compose version` returned Compose 2.40.3. B-001 is resolved; Windows-host loopback remains tracked separately under B-004.
- **Update 2026-12-03 00:00:35 -06:00:** `wsl -d Ubuntu -- echo ready` returned `Wsl/Service/E_UNEXPECTED` (`Catastrophic failure`). The VHD remains at `D:\WSL\Ubuntu\ext4.vhdx` and registration still points to `D:\WSL\Ubuntu`; a non-destructive WSL service restart could not open the service. No unregister, delete, or VHD overwrite was attempted.
- **Update 2026-12-03 00:42:09 -06:00:** User-side checks show WSL 3.0.5 updated, `HypervisorPresent=True`, and `WSLService`, `vmcompute`, and `hns` running on physical Lenovo model `20UD000CUS`; Ubuntu still fails with `Failed to detect nested virtualization support, ERROR_INVALID_DATA`. Next safe checks are elevated one-feature-at-a-time status, BIOS Intel Virtualization/VT-d, and `bcdedit /set hypervisorlaunchtype auto` followed by reboot.
- **Latest check:** 2026-12-02 23:02:33 -06:00 — the same command still returned `Wsl/Service/CreateInstance/CreateVm/E_ABORT`. No resolution action has been taken.

### B-002 — Built-image release policy remains blocked

- **Status:** Resolved for the current hosted image and dependency set; historical findings retained
- **Logged:** 2026-12-02 22:45:18 -06:00
- **Symptom:** The prior Debian image scan completed and was blocked by 59 HIGH findings. The hosted workflow successfully built and scanned the Alpine candidate, but its release-policy step still failed. The exact hosted Trivy findings are not visible through the unauthenticated API log endpoint.
- **Impact:** The historical Debian image remains a documented blocked build; local reproduction is still limited by B-001.
- **What would help:** Keep the pinned hosted scan on dependency changes and resolve B-001 for local image verification.
- **Resolution record:** Hosted run `47045457365` passed tests, repository HIGH/CRITICAL scan, image scan, and image release policy for commit `ee94c02`; hosted run `47046126099` additionally uploaded the image SPDX SBOM, image ID, and SBOM SHA-256 artifact for commit `41f938f`.

### B-003 — Hosted GitHub CI run is unavailable

- **Status:** Resolved as an access blocker; failed run requires remediation
- **Logged:** 2026-12-02 22:45:18 -06:00
- **Symptom:** The workflow exists locally, but no hosted GitHub run has been observed. The repository has not been published because GitHub publishing was intentionally deferred.
- **Impact:** Hosted runner behavior, action permissions, artifact upload, and the real CI gate remain unverified. This affects Weeks 3, 4, and 12.
- **What would help:** Provide a GitHub remote and authorize publishing/CI, or run the workflow in an authorized repository and share the run result. No token should be pasted into this workspace.
- **Resolution record:** Add the workflow run URL, commit SHA, job result, and artifact names when available.
- **Update 2026-12-02 23:09:08 -06:00:** Hosted run `47040340788` completed. The six-project `tests` job passed. `vulnerability-scan` failed at its committed-history scan, and `image-scan` failed at release policy. The remote and hosted runner are now reachable; the failed gates remain tracked under B-002 and the next CI fix.
- **Update 2026-12-02 23:17:43 -06:00:** Governance artifacts were pushed in commit `e0ccf7e`. Hosted CI remains accessible; the previous failed security gates are still open.
- **Update 2026-12-02 23:28:57 -06:00:** Hosted run `47042322048` completed. `tests` passed, committed-history secret scanning passed, and the image built/scanned successfully. The vulnerability job's exit 2 was traced to the local policy parser rejecting Trivy's valid empty/`null` vulnerability lists; the parser now accepts those forms with regression coverage. The image release policy still blocks HIGH findings and remains active under B-002.
- **Update 2026-12-02 23:33:15 -06:00:** Hosted run `47043295412` for commit `23e777c` completed. The parser fix is verified: the repository scan reaches the policy gate and now exits 1 on actual HIGH findings rather than exit 2. Tests, Gitleaks, Semgrep, and dependency audit passed. Repository and image HIGH findings remain fail-closed; no release bypass was added.
- **Update 2026-12-02 23:45:00 -06:00:** Hosted annotations from runs `47044219258`/`47044338630` identified image findings for urllib3, msgpack, OpenSSL, and Alpine busybox. Remediation is staged in the Dockerfile and requirements; the release gate remains fail-closed until a fresh image scan proves no HIGH/CRITICAL findings.
- **Update 2026-12-02 23:50:00 -06:00:** Image scan now passes in hosted run `47044762713` after dependency/base-image remediation. The repository job's exit 2 was traced to Trivy omitting `Results` for a clean filesystem scan; CI now uses Trivy's native HIGH/CRITICAL exit gate for that scan, preserving scanner error failures.
- **Update 2026-12-02 23:52:18 -06:00:** Hosted run `47045457365` passed all jobs. B-002's hosted release-policy failure is resolved for the current image and dependency set; retain the historical findings report for audit. Local WSL recovery and Week 4 image SBOM/signature/provenance/admission checks remain active.
- **Update 2026-12-02 23:56:22 -06:00:** Hosted run `47046126099` passed with image SBOM/hash artifacts. B-002 remains resolved for current CI; B-001 WSL startup and the remaining Week 4 signing/provenance/admission evidence are still open.
- **Update 2026-12-03 00:03:30 -06:00:** Hosted run `47046985109` passed all jobs and completed the pinned OIDC provenance-attestation step. The SBOM, image ID, hash, and scan artifacts are listed in `supply-chain-hosted-2026-12-03.md`; local signature/admission/timing checks remain blocked by B-001.
- **Update 2026-12-03 00:06:37 -06:00:** Hosted run `47047385033` passed all jobs with the SBOM integrity/tamper check. Hosted Week 4 evidence is now repeatable; B-001 still blocks local unsigned-image admission and deployment timing checks.
- **Update 2026-12-03 00:27:40 -06:00:** Hosted run `47049998035` passed all jobs, verified SBOM/image-ID attestations, rejected the modified image-ID admission test, and passed in-container health/timing. B-001 now limits only local reproduction; hosted Weeks 1–4 gates are green.

### B-004 — Windows host cannot reach WSL-bound localhost services

- **Status:** Resolved - Windows host access verified
- **Logged:** 2026-12-02 22:45:18 -06:00
- **Symptom:** The containers bind to WSL loopback addresses; Windows-host requests to the mapped API and Keycloak ports did not work in this environment. Commands run inside Ubuntu WSL did work when WSL was healthy.
- **Impact:** Browser-based demonstrations and Windows-host integration checks cannot be completed against the local stack. This limits Weeks 1–2 demos and later end-to-end testing.
- **What would help:** Use WSL for runtime checks, or configure an approved WSL networking/port-forwarding arrangement and verify it with an explicit health request. Do not expose the database port publicly.
- **Resolution record:** 2026-12-03 11:13:36 -06:00. After changing the API and Keycloak Compose bindings to `8000:8000` and `8080:8080`, the recreated stack reported API `0.0.0.0:8000->8000/tcp`, Keycloak `0.0.0.0:8080->8080/tcp`, and PostgreSQL with no published host port. Windows `curl.exe http://127.0.0.1:8000/healthz` and the WSL-IP request both returned HTTP 200 with `{"status":"ok"}`. No port-proxy rule was required.
- **Update 2026-12-03 11:13:36 -06:00:** The approved narrow exposure change was applied to `projects/zero-trust-cloud-architecture/compose.yaml` and the stack was recreated without publishing PostgreSQL. After startup stabilized, Windows `curl.exe --max-time 8 -i http://127.0.0.1:8000/healthz` returned HTTP 200 with `{"status":"ok"}`; the WSL-IP request also returned HTTP 200. B-004 is resolved.
- **Update 2026-12-03 10:56:46 -06:00:** Inside Ubuntu, `curl http://127.0.0.1:8000/healthz` returned HTTP 200 with `{"status":"ok"}`. Windows `curl.exe http://127.0.0.1:8000/healthz` failed, and Windows access to the WSL IP `172.19.145.229:8000` also failed. Compose binds the API and Keycloak ports to WSL loopback (`127.0.0.1:8000:8000` and `127.0.0.1:8080:8080`), so this is expected from the current port-binding/network mode. The service and Docker stack are healthy; a localhost-forwarding or narrowly scoped port exposure decision is pending.

### B-005 — Windows component store repair source unavailable

- **Status:** Active maintenance limitation; does not currently block WSL startup
- **Logged:** 2026-12-03 10:51:37 -06:00
- **Symptom:** `DISM /Online /Cleanup-Image /ScanHealth` reports `The component store is repairable`, but `/RestoreHealth` returns `0x800f0915` because matching repair content cannot be found.
- **Impact:** Windows component-store repair remains incomplete. WSL now starts successfully, so this is not currently blocking the portfolio runtime.
- **What would help:** A matching Windows installation source/ISO for the installed build, edition, and language, or a Windows Update payload that supplies the missing repair content. Do not use a mismatched ISO or manually replace system binaries.
- **Update 2026-12-03 13:58:23 -06:00:** Safe source discovery found no mounted ISO or local `install.wim`/`install.esd`; the only relevant candidate directories were `C:\Windows\SoftwareDistribution\Download` and the WSL VHD directory. The pagefile is now present on `D:\pagefile.sys` with a 16,384 MB allocation. A retry of `DISM.exe /Online /Cleanup-Image /RestoreHealth` from this non-elevated session returned `Error: 740` (`Elevated permissions are required`), so no repair was attempted. An elevated Administrator shell and a matching repair source are still required.
- **Resolution record:** Add the successful `/RestoreHealth` result and a clean follow-up `DISM /ScanHealth` result.

### B-006 - WSL Docker services are not persistent after the distro exits

- **Status:** Active environment limitation
- **Logged:** 2026-12-03 11:31:09 -06:00
- **Symptom:** When Ubuntu WSL has no retained process, `wsl -l -v` returns `Ubuntu Stopped` and Windows requests to ports 8000/8080 fail. Starting a WSL command restores the Docker services, and holding an Ubuntu process open allows the API and Keycloak checks to pass.
- **Impact:** The local Compose stack is verified only while the Ubuntu distribution remains running; this is not production deployment persistence.
- **What would help:** Keep an Ubuntu WSL terminal/session open for local demonstrations, or choose and validate a supported always-on runtime. Do not create a scheduled background service or expose additional ports without an explicit deployment decision.
- **Update 2026-12-03 13:46:24 -06:00:** A bounded `wsl -d Ubuntu -- sleep 300` keep-alive was used for re-verification. While it was active, WSL `3.0.5.0`/Ubuntu 2 and Compose `2.40.3+ds1-0ubuntu1` were running; API health and Keycloak OIDC discovery both returned HTTP 200 from Windows, PostgreSQL was healthy, and its host port remained unpublished. When no WSL client holds the distro open, the listeners can still disappear. This verifies the workaround, not a supported persistent deployment. See `projects/secure-devsecops-pipeline/benchmarks/local-deployment-reverification-2026-12-03.md`.
- **Update 2026-12-03 13:58:23 -06:00:** Checked `/etc/wsl.conf`, `systemctl is-system-running`, `systemctl is-enabled docker`, and `systemctl is-active docker`; results were `systemd=true`, `running`, `enabled`, and `active`. After an idle wait, `wsl -l -v` showed `Ubuntu Stopped`. This rules out a missing systemd/Docker enablement setting; an always-on runtime choice (for example, an explicitly approved keep-alive unit or Docker Desktop) is still needed.
- **Resolution record:** Add a repeatable supported persistence configuration and a follow-up Windows health check after the initiating WSL session exits.

### B-001 update — WSL nested-virtualization detection remains broken

- **Update 2026-12-03 00:52:20 -06:00:** User supplied an elevated `Win32_Processor` check showing `AMD Ryzen 7 PRO 4750U` with `VirtualizationFirmwareEnabled=True`; Windows also reports `HypervisorPresent=True`, and the WSL/Virtual Machine Platform/Hypervisor Platform features and services are enabled. The remaining `wsl -d Ubuntu -- echo WSL_OK` failure is `Failed to detect nested virtualization support: ERROR_INVALID_DATA` followed by `Wsl/Service/E_UNEXPECTED`. This rules out the usual firmware-disabled cause but does not prove that the WSL VM can start. Microsoft’s WSL tracker documents the same warning as a recent detection bug; B-001 remains active until WSL starts or a supported servicing fix is installed. No VHD unregister, deletion, or overwrite was attempted.
- **What would help next:** In elevated PowerShell, capture the full processor flags with `Get-CimInstance Win32_Processor | Format-List Name,VirtualizationFirmwareEnabled,VMMonitorModeExtensions,SecondLevelAddressTranslationExtensions`, then collect `Get-WinEvent -LogName 'Microsoft-Windows-Hyper-V-Compute-Admin' -MaxEvents 30` and `wsl --version`. If all processor flags are true, the next safe step is a WSL log bundle or Microsoft servicing update—not changing the D: VHD.
- **Update 2026-12-03 02:08:27 -06:00:** User supplied the full flags: `VirtualizationFirmwareEnabled=True`, `VMMonitorModeExtensions=False`, and `SecondLevelAddressTranslationExtensions=False` on AMD Ryzen 7 PRO 4750U, with WSL still returning `ERROR_INVALID_DATA`. The host is Windows `10.0.26200.9711`, which matches the AMD regression documented in Microsoft/WSL issue #41917: HCS processor-capability detection fails and WSL masks nested virtualization. The issue discussion identifies KB5127936 or a later cumulative update as the preferred servicing fix; uninstalling KB5127648 is only a temporary rollback and requires deliberate user approval. B-001 remains active until `wsl -d Ubuntu -- echo WSL_OK` succeeds.
- **Update 2026-12-03 09:15:34 -06:00:** User ran `wsl --shutdown`, `wsl --update`, and `wsl -d Ubuntu -- echo WSL_OK`. WSL reported that its package is already current, but Ubuntu still failed with `Wsl/Service/CreateInstance/CreateVm/E_ABORT` (`Operation aborted`). This confirms the remaining blocker is below the WSL package layer; Windows cumulative-update/build state must be checked next. No VHD mutation was attempted.
- **Update 2026-12-03 09:19:04 -06:00:** User reported `Windows 10 Education`, version `2009`, build `26200`; `Get-HotFix` returned no entries for KB5127648, KB5127936, or KB5134133. This does not yet prove that no cumulative update is installed because DISM package names and the full UBR are still needed. Next check: registry `CurrentBuild`/`UBR` plus `dism /online /get-packages`; then install the latest Windows cumulative update if the AMD WSL fix is absent.
- **Update 2026-12-03 09:22:30 -06:00:** Registry now reports `DisplayVersion=25H2`, `CurrentBuild=26200`, `UBR=9974` (`BuildLabEx=26100.1...`), newer than the previously observed failing `26200.9711`. DISM returned no exact matches for the older KB IDs, which is expected when a later cumulative update supersedes them. The next verification is a reboot followed by `wsl -d Ubuntu -- echo WSL_OK`; if it still fails, collect fresh processor flags and Hyper-V/WSL logs because the original AMD servicing regression may already be patched.
- **Update 2026-12-03 09:26:56 -06:00:** After the newer OS build, the processor flags remain `VMMonitorModeExtensions=False` and `SecondLevelAddressTranslationExtensions=False`. Hyper-V Compute event 1001 reports successful service starts, but component versions are mismatched: `hvax64.exe` is `10.0.26100.9974` while `vmcompute.exe` is `10.0.26100.8457`. This is now the leading local cause of `CreateVm/E_ABORT`; the safe repair path is `DISM /Online /Cleanup-Image /ScanHealth`, then `/RestoreHealth`, `sfc /scannow`, reboot, and recheck versions. Manual replacement of system binaries and VHD changes are not authorized.
- **Update 2026-12-03 09:33:38 -06:00:** User ran `DISM.exe /Online /Cleanup-Image /ScanHealth`. DISM reached 87.4% and stopped with error `1726` (`The remote procedure call failed`), so this is not yet a component-corruption result. The next check is RPC/Windows Modules Installer service state plus the DISM log context; do not manually replace binaries or alter the Ubuntu VHD.
- **Update 2026-12-03 09:38:40 -06:00:** Pasted service/log output shows RPC, DCOM, WMI, and TrustedInstaller are running; `BITS` and `wuauserv` are stopped/manual. DISM repeatedly logged `0x8007000e` while enumerating capabilities and the latest run finalized with `0x800706be`. This shifts the next diagnosis toward virtual-memory/system-resource pressure or CBS component-store resource exhaustion, not an RPC service being stopped. Pagefile, memory, and CBS resource checks are pending.
- **Update 2026-12-03 09:44:54 -06:00:** The memory/pagefile output is decisive: `FreeVirtualMemory` was only 564,676 KB, `TotalVirtualMemorySize` equaled physical memory, `Win32_PageFileUsage` returned no rows, and `PagingFiles`/`ExistingPageFiles` were empty. Windows has no pagefile configured. This explains the repeated DISM `0x8007000e` capability-enumeration failures; SFC was still running at 7% when the output was pasted. Next safe action is to let SFC finish, enable a system-managed pagefile on a drive with sufficient free space, reboot, and retry DISM/WSL.
- **Update 2026-12-03 09:59:54 -06:00:** SFC completed with `Windows Resource Protection did not find any integrity violations`. Disk space is sufficient (`C:` 13.6 GB free, `D:` 184.4 GB free), but `Win32_PageFileUsage` is still empty. This rules out ordinary protected-system-file corruption and confirms the pagefile configuration is the next repair action.
- **Update 2026-12-03 10:51:37 -06:00:** After enabling the pagefile and rerunning DISM, `DISM /Online /Cleanup-Image /ScanHealth` completed with `The component store is repairable`, while `/RestoreHealth` returned `0x800f0915` because matching repair content was unavailable. Crucially, `wsl -d Ubuntu -- echo WSL_OK` returned `WSL_OK`; the WSL VM startup failure is resolved. Docker/Compose still needs a direct check before B-001 can be fully closed.
- **Update 2026-12-03 10:54:20 -06:00:** User verified `wsl -l -v` with Ubuntu VERSION 2, `wsl -d Ubuntu -- docker ps` with API/PostgreSQL/Keycloak containers running, and Docker Compose 2.40.3. The WSL/Docker recovery acceptance condition passed.
- **Resolution record:** WSL startup verified at 2026-12-03 10:51:37 -06:00. Full closure awaits `wsl -d Ubuntu -- docker ps` and the expected Compose stack check.

### B-007 — Restricted research dataset acquisition forms are not complete

- **Status:** Active source-access limitation; does not block synthetic or bounded public-data tests
- **Logged:** 2026-12-03 12:15:15 -06:00
- **Symptom:** The LANL ARCS download page requires an email address and intended-use description before releasing files. The CIC-IDS2017 download link requires first name, last name, email, organization/company, job title, and country; the page returned `Server error. Please try again later` during a read-only check. No contact information was invented or submitted and no restricted bytes were downloaded.
- **Impact:** LANL/CIC data cannot be added to the Zero Trust or SOC benchmark pipelines. Public CISA KEV, VCDB, BIPIA, and Tensor Trust snapshots were acquired and hashed independently.
- **What would help:** Provide the source-required contact details or download the approved files through the publisher workflow, then place them in `datasets/` and record source terms, license/citation, hash, record count, classification, retention, and deletion evidence. Do not paste credentials or private data into chat.
- **Evidence:** `readiness/datasets/acquisition-assessment-2026-12-03.md`, `readiness/datasets/manifest.json`, and `readiness/datasets/authorization-record-2026-12-03.md`.
- **Update 2026-12-03 13:19:20 -06:00:** The user-supplied Imperial College mirror was reachable without bypassing the publisher form. One WLS day and one NetFlow day were downloaded into ignored `datasets/lanl/` storage and hashed. The original LANL 2015 corpus and CIC-IDS2017 remain source-gated; the Hugging Face mirror was not downloaded.
- **Additional evidence:** `readiness/datasets/lanl-sample-assessment-2026-12-03.md`.
- **Update 2026-12-03 13:25:06 -06:00:** A bounded read of three lines per downloaded archive succeeded: WLS records had 10 fields each and NetFlow records had 11 fields each. Hosted run `47184111986` for commit `40d4414` also passed `tests`, `vulnerability-scan`, and `image-scan`. This resolves the sample-readability check only; the LANL 2015/CIC source-terms gate and Hugging Face provenance review remain open.
- **Update 2026-12-03 14:12:13 -06:00:** The user’s `datasets/` folder contains complete-size matches for LANL 2015 `proc.txt.gz` (2,358,611,874 bytes), `flows.txt.gz` (1,083,479,090), `dns.txt.gz` (185,104,940), and `redteam.txt.gz` (4,846; 749 records). Their SHA-256 values and 3-record schema checks are recorded in `readiness/datasets/lanl-2015-local-inventory-2026-12-03.md`. Authentication is still an actively growing, locked `Unconfirmed 990821.crdownload` (4,815,524,785 bytes at inventory time; expected 7,626,505,158), so it remains incomplete. The LANL 2015 portion is partially reduced; CIC-IDS2017 and auth completion remain open.
- **Resolution record:** Not resolved. User authorization is recorded, but publisher forms/source controls remain outstanding.

## Resolved blockers

B-001, B-002, B-003, and B-004 are resolved and retained above for audit history. B-005 and B-006 remain active limitations.

## Update procedure

For every change, append a timestamped note under the relevant entry with: the command or user action, the observed output, the evidence file, and whether the item changed to **Resolved**. Keep the original failure text and timestamp intact.

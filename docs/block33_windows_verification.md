# Windows PowerShell 5.1 · Block 33 verification

Run from the original delivery alongside the overlay. The installer expects the untouched Block 32 checkout at `$env:USERPROFILE\Desktop\SentinelIDS` or an explicit `-Project` directory, HEAD `318020084625db03278e66106404fe38762b0d64`, the project's existing Python 3.12.16 virtual environment and 73 exact packages. Use a normal, trusted, non-elevated Windows account. Keep the working directory stable during verification.

## One command after verifying and extracting the ZIP

From the newly extracted folder run the following command.

```powershell
& .\InstallVerify.ps1
```

The delivery's root README includes a download-to-verification command with SHA-256 checking. The script does not install Docker, enable WSL, change permissions, alter execution policy, modify the Git index, commit, push, publish an image or start a scientific run. If local policy blocks script execution, stop and retain that error. Do not bypass it.

## Prerequisites for the Docker gate

- Existing trusted Docker Desktop in Linux container mode, running locally via the default or desktop-linux named pipe. Use a stable Engine 28.0.0 or newer, Linux amd64, cgroup v2 including swap accounting, modern Compose with wait support, Buildx and the integrated docker driver. Remote contexts, external builders, overrides and proxy injection into the runtime are outside the supported profile.
- Standard local NAT, no direct routing, no host port relay, no external proxy publishing, no untrusted peers or daemon administrators. Port 8501 must be unused across IPv4 and IPv6. The host check uses the Windows TCP listener table. An unobservable or wildcard listener fails verification.
- Allow access to the official Docker registry and PyPI for the clean build. Reserve several GiB of free local disk for layers, build cache and a temporary image archive. Allow enough Desktop memory for a 2 GiB container plus the engine. No public endpoint is used for the runtime probes.

## What the script does

1. Verify the launcher chain, both manifests, overlay metadata, all Git blobs, staged paths and actual checkout. Text CRLF differences are accepted when LF normalization matches the original hash. Binary files require exact bytes. The verified copies used for tests come from Git blobs and payload bytes. Existing untracked files are excluded. Conflicting overlay files, links, junctions or a different staged tree stop installation.
2. Check the local dependency pins, pip check, Ruff and the 175-case selection in a temporary copy. On Windows two new platform tests are expected to skip, the Linux kernel case and the POSIX linked-directory fixture. A typical Windows result is 173 passes and 2 skips. This is a prediction, not a Windows observation. Investigate any additional skip. The older Windows symlink limitation is unchanged.
3. Add only the payload paths, never replacing a different destination. Successful additions remain if Docker is missing or a later check fails. Exact matching paths are reusable on retry. A partial write from an interrupted filesystem operation may require manual review. The baseline remains intact.
4. Reject unsupported Docker configurations before building. Render the Compose plan in a clean location. Send only the in-memory reviewed tar to BuildKit. Inspect the local image and each added layer, then start a unique Compose project. The service runs only for verification. Never substitute a direct build from the repository or use a manual wildcard port mapping.
5. Inspect identity, capabilities, filesystems, temporary storage, cgroup limits, network membership, ports, package versions and socket denials. Check the real audit refusal on one synthetic request. Verify HTTP and live WebSocket UI states through Windows loopback. Stop the service and remove this run's project and bridge. Check that no listener remains. The local tagged image and Docker build cache remain available for review. The temporary layer archive is removed. No image is pushed.

## Evidence and stop conditions

Keep the terminal open. Save the private transcript according to local policy. Share the test summary, lines beginning with `B33_` and the first relevant error, redacting local account paths or private URLs. Do not send raw logs, secrets, screenshots of private records, model files or datasets.

A successful run ends with `B33_DOCKER_VERIFIED local smoke only. SEC-13 OPEN. RELEASE BLOCKED.` Require the image ID, base and context identity, Windows listener observations before/during/after, runtime checks and clean shutdown in the same run. A healthy container alone does not qualify. If a stage fails, stop there. Keep any error and the last gate. Do not weaken a control or upgrade a pin to obtain a pass.

If interrupted before cleanup, the unique project is printed on the B33_BUILD line. Check Docker Desktop for that project alone and verify port 8501 is released. Do not remove unrelated resources. If Docker is absent, installation or host configuration requires a separate operator decision. No administrator action is authorized by this package.

The script ends at Block 33. Any closure, Git operation or later work remains separate. SEC-13 remains OPEN. Windows private audit storage is unverified. Production model loading and export remain disabled and release stays blocked.

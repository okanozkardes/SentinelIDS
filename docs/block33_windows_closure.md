# Block 33 - Windows Docker verification and closure

15 December 2026. Local academic UI smoke profile only. This record supplements the original and revision validation reports; it does not rewrite their historical pending states. Evidence is the operator-provided terminal transcripts, not independently observed Docker execution in the authoring environment.

## Observed sequence

- Original Windows installation: 155 baseline Git files and 73 exact pins verified, pip check and Ruff passed, 173 tests passed and two platform cases skipped (122 selected existing tests plus 51 new successes). The first Docker build failed on the non-root source import after dependencies had installed.
- Revision 1: 52 Docker tests passed, two platform cases skipped. The first retry encountered a PyPI read timeout; the subsequent clean build resolved the import issue, passed the build-time synthetic smoke, and exported the local image. The image-save identity gate initially rejected the archive because the engine used a manifest ID rather than a config ID. No runtime pass was claimed at that point.
- Revision 2: pip check and Ruff passed, one additional image-identity regression passed (54 deselected), three verified overlay files replaced with originals backed up outside the repository. The verifier resumed the existing image without rebuilding, checked manifest/config identity and all layer contents, then completed the real local Compose runtime smoke and cleanup. The final transcript ends with `B33_DOCKER_VERIFIED local smoke only. SEC-13 OPEN. RELEASE BLOCKED.`

## Build and runtime evidence

| Item | Operator-reported observation |
|---|---|
| Docker host | Windows Docker Desktop 4.102.0; desktop-linux; client and engine 29.10.1; Compose 5.8.1; Buildx 0.39.0 |
| Python | 3.12.16 linux/amd64; 73 pins verified in build stage, 48 runtime pins; pip check passed |
| Pinned base manifest | `sha256:1475c4f5b6bcb7d35e57661d6f5d7429ec4041275633c15f2b49350ac898276d` |
| Deterministic context (28 files) | `9153fe8abd0404ccdde795d14fc0e4640812c500e64e2e653a4c982b6a3fe70a` |
| Local image tag | `sentinelids:b3370873aaf4e704a` |
| Image manifest | `sha256:1d0df20b0fc12aacec37a2fc50cffa24ed7047993b0726e760d9f49a2a7daae6` |
| Image config | `sha256:6a5cec26d072ddcc0cdfe9016ccdf207b09e6bd5b9c39127341d7ff138392d33` |
| Layer check | 30 layers; 23 reviewed application files |
| Isolation | UID/GID 10001; read-only root; zero capabilities; no-new-privileges; tmpfs; cgroup v2; listener and socket filter checks |
| Resource caps | 2 CPUs, 2 GiB, 128 PIDs |
| Network | Dedicated single-service bridge; Windows listener only 127.0.0.1:8501 during runtime; no port listener before or after |
| Application | 42 synthetic predictors; release and audit denied; HTTP health, live WebSocket, Dashboard and blocked Analysis state passed |
| Cleanup | Clean stop, container and bridge removed, no remaining listener |

## Test accounting and boundaries

Final Block 33 inventory: 55 new cases, of which 53 passed across the separate Revision 1 (52) and Revision 2 (1) Windows runs; two platform skips (symlink privilege and Linux-only kernel case). The earlier 122 selected regression successes are reused, not added to inventory. With 1385 prior cases, cumulative inventory is 1440; 1437 successes and three skips across separate Windows verification runs, not a single combined regression run. No final combined suite result is claimed. Build/runtime smoke observations are separate from pytest counts.

Closure reconstructs the reviewed context hash from verified Git and final overlay bytes and checks the prior 155 blobs and 73 pins. Only the 19 final Rev2 overlay files and this evidence summary are committed. No raw transcript, model artifacts, private experiment records or datasets are staged. No Docker image is published, no tests or builds are rerun, no model training or official test scoring occurs. The local image remains a limited, synthetic, non-production demonstration; no universal network isolation or vulnerability-free claim is made. SEC-13 OPEN; Windows private audit storage unverified; production model loading and export disabled; release BLOCKED. No independent human approval or custody is asserted.

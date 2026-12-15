# Block 33 · Local container design

**15 December 2026 · Academic prototype · Docker acceptance pending**

## Research question and scope

Can a second operator reconstruct the restricted user interface at a known source revision, verify its dependency set, observe its refusal paths and remove the running service without admitting a research partition or trusted model? The unit of observation is one clean build and one synthetic session on a declared host. A matched interface, observed network boundary and preserved evidence contribute to C4 and EQ4. They cannot establish numerical equivalence, model performance, secure storage, independent custody or publication.

The source baseline is `318020084625db03278e66106404fe38762b0d64`. All 155 existing files retain their original byte identities in the supplied snapshot. This addition is confined to Docker recipes, checks, tests and supporting documentation. The [architecture](architecture.md), [ADRs](architecture_decisions.md), [security register](security_test_matrix.csv) and [UI contract](streamlit_application.md) continue to govern.

The frozen academic protocol v1.2 retains digest `c390a7e0b2e781c9111a06104eaf8d9c4218284f5d7ba7fa1274630e251ea5cf`. The closure reports 30 successful final experiments and result manifest `8e2a858182b7946e7caba5f21431d9717843f7196458ba6392a892e3e21c0a78`. These two digests are historical references. No missing ledger or approval record was reconstructed. All PP decisions, family-specific settings, thresholds and development evidence remain in their existing scope. There is no dataset, trained candidate, trust mount, release, experimental CLI or evaluation step in this image.

## Reproduction boundary

| Input | Control |
|---|---|
| Platform | CPython 3.12.16, Linux amd64, official Python slim Debian Bookworm image. The Dockerfile uses the platform manifest digest. [Base inventory](../docker/base.json) records the tag index, image config, upstream revision, four compressed layer digests and uncompressed identities. Other architectures require their own review. |
| Build context | [Generator](../docker/context.py) reads exactly 19 baseline paths, checks their normalized bytes against [inputs](../docker/inputs.json), adds eight specified recipe files and generates one deny-first ignore file. Sorted regular USTAR entries have fixed mode, ownership and timestamp. Linking, missing bytes, changed hashes and substitutions stop preparation. The approved workflow additionally verifies the overlay hashes before running from a fresh temporary snapshot. |
| Repository exclusions | The historical root ignore rules admit a broad source tree and omit the Streamlit TOML. They remain historical evidence. The sibling `Dockerfile.dockerignore` denies all for accidental direct repository builds. The approved tar contains the exact TOML and its own ignore file, with no Dockerfile override. No repository directory is used as a Docker context. A nested file never enters through a recursive copy. |
| Dependency chain | All 73 name/version pairs in the original requirements remain mandatory. Each pair has one downloaded Linux-compatible wheel filename and SHA-256 in [runtime.lock](../docker/runtime.lock) or [verification.lock](../docker/verification.lock). The first set is the 48-package Linux closure of the nine direct runtime requirements. The other 25 include development tools and Windows-specific or unused entries. Pip 25.0.1 comes separately from the digest-bound interpreter. |
| Installation | The networked step downloads hash-checked binary wheels from PyPI. Other RUN steps use no network. A mandatory verification stage installs all 73, checks the full inventory and runs pip check. The runtime stage depends on that evidence, creates a separate virtual environment and checks the 48-package inventory and pip. A final non-root check exercises imports, bounded synthetic admission and the disabled adapter. No wheelhouse or verifier environment enters the final image. |
| Vendor assets | The runtime copy omits non-code vendor test fixtures and selected sample data, including joblib test pickle files, example CSVs and sample archives. The full environment retains unmodified distributions. Installed metadata can still list omitted files. Vendor test suites and sample dataset loaders are outside the supported runtime. Numerical resources such as the SciPy Sobol table, libraries, certificate bundles and licences are ordinary vendor resources. No private project data enters any stage. |
| Provenance limits | Hashes identify downloaded bytes without establishing authorship, advisory status or future availability. Neither signed attestations nor byte-identical output images are claimed. Base tools, BuildKit, cache retention, timestamps and the local runtime affect provenance. The verification workflow forces a fresh local build, prints its image ID, checks ancestry and walks every added layer without unpacking to the host. The account-file and runtime path review is bounded and cannot prove absence of arbitrary malicious content in upstream wheels. |

The [Dockerfile](../docker/Dockerfile) has explicit COPY statements. The only project modules present are the package initializer, seven application modules and nine core modules required by that import graph. The existing artifact module includes its historical offline functions. The UI never calls the engineering ceremony. Production admission unconditionally refuses loading. No research package, export skeleton, arbitrary script path, approval record or host directory is supplied.

## Listener and egress

The existing `ui._configured()` requires Streamlit 1.68.0 and an exact loopback address. A wildcard listener would fail that test. The [transport](../docker/serve.py) leaves both the listener and all UI checks intact. One non-root container holds a fixed byte forwarding process and its child. The first listens only on the single private IPv4 bridge address at 8501. Its sole destination is the child's `127.0.0.1:8501` inside the same network namespace. There is no HTTP proxy service, request rewrite, dynamic target, additional published port or TLS termination. At most 32 connections are forwarded. Each pump transfers at most 32 KiB per read and enforces idle and drain timeouts.

[Compose](../docker/compose.yaml) publishes only `127.0.0.1:8501:8501/tcp`. The verification gate rejects pre-28 servers because older Docker releases can expose localhost-published ports on the same L2 segment. Engine version alone is insufficient. The verifier also checks the local named pipe and integrated builder, server platform, rendered configuration, inspected and effective bindings, network membership, route options, internal listeners, Windows listeners, actual HTTP and WebSocket reachability and shutdown. Require a trusted Docker Desktop host with standard NAT, no daemon direct routing, host port relays, forwarding exceptions or untrusted local clients. No external host is probed. The procedure cannot certify a LAN firewall, daemon configuration outside the observed fields or the security of the Docker administrator.

A bridge configured solely as Docker `internal: true` can suppress port publication altogether. The selected design uses one dedicated bridge with inter-container communication, IPv6 and IP masquerading disabled. This bridge can have a gateway. **Egress control is applied to the processes.** Neither the bridge flags nor a lack of Internet access during testing proves isolation.

- The [Linux guard](../docker/guard.py) adds libseccomp rules to the default engine filter. It runs before application imports, verifies filter counts and requires no-new-privileges. It restricts Internet sockets to IPv4 stream transport, denies datagrams, destination-bearing send operations, io_uring and selected cross-process operations, and retains local socket pairs for asyncio. The UI child also denies connect, including loopback and DNS connections. Accepted replies still work. Every UI start checks for EPERM using a controlled local address.
- The trusted forwarding process needs connect. Its only destination is hard-coded. A Python audit hook rejects other socket.connect destinations and self-tests that restriction. This hook is application-level and cannot confine arbitrary native code in a compromised transport. The child inherits the transport's kernel restrictions and adds its own. Docker exec probes and health checks start separately. The runtime check repeats restrictions and checks the live process filter counts. Health uses numeric loopback only.
- No external request, resolver test against public hosts, traffic capture or browser telemetry study is part of the smoke. A local user or browser can still copy visible information. The evidence is limited to the controlled client, transport and active app processes. SEC-11 remains partial.

## Workload and refusal behavior

UID and GID 10001 have no login shell or provisioned home. Root-owned code and configuration are read-only. The process checks the read-only root, identity, capability sets, no-new-privileges, seccomp and temporary directory ownership before serving. Compose drops all capabilities, limits CPU to 2, memory to 2 GiB with equal memory-plus-swap, PIDs to 128, file descriptors to 512, core dumps to zero and shared memory to 16 MiB. It supplies one 64 MiB owner-only noexec/nosuid/nodev tmpfs at `/tmp`. Docker-managed pseudo-filesystems and shared memory remain. Runtime logging uses the none driver. Build output and operator records require separate private handling. The resource limits bound use, without guaranteeing handling of every allowed upload.

The original profile retains CORS, XSRF, exact allowed host, 64 MiB framework limit, telemetry off, no static or agent API, disabled export, minimal toolbar, hidden error details, 60-second disconnect retention, no file watcher and no fast reruns. Core record and explanation bounds are unchanged. The six-view shell is available only after startup and profile checks. An empty Analysis page shows a disabled Run analysis button. Attaching a file can enable submission. Submission still cannot publish a result.

The OS password entry names `/nonexistent`. A temporary HOME for framework caches does not change the audit writer's password lookup. The production journal requires safe ownership and ext4, XFS or Btrfs. The configured home is absent and Docker overlay or tmpfs cannot be substituted as trusted storage. The real coordinator must report an audit refusal for the synthetic request with no snapshot. Independently, each model family must reject release admission. No test-root injection, test model, fake approval or alternative audit sink is used by the runtime smoke. Linux does not display the Windows-only startup notice. Audit rejection is verified separately. Windows private storage remains unverified.

## Acceptance and traceability

| Requirement or test | Evidence and outstanding gate |
|---|---|
| NFR-07, C4, EQ4 | Rebuild inputs, portable validation script and [observations](block33_validation_report.md). Docker Desktop build and session pending. No cross-platform parity or completed reproduction claim. |
| SR-03, SEC-10 | Profile and publication tests, engine floor and listener checks. Require observed Windows host, container and shutdown evidence. Partial. |
| SR-05, SEC-08, SEC-11 | Exact context, layer inspection, telemetry controls, socket denials and local transport tests. Public history, whole-host transfer and release review remain outside this evidence. Partial. |
| SR-06, SEC-12 | Existing upload limits and synthetic boundary tests. Inspect cgroup v2, tmpfs and recovery on the target host. Private retention and representative maximum workload acceptance remain open. |
| SR-07, SEC-09, SEC-13 | Historical W27 scan retains its original date and scope. No updated vulnerability assessment of the base, pip or installed artifacts. Effective container restrictions require runtime proof. Independent approval, protected-path assurance and Windows audit privacy are absent. **SEC-13 OPEN.** |
| SR-08, SEC-14 | Exact baseline, excluded research modules and no research writes. No new dataset, ledger, split or historical custody evidence. Partial. |
| SR-04, SR-09, SEC-06, SEC-15 | Application audit prerequisites remain fail-closed. Pre-callback rejection coverage remains incomplete. No export or positive export acceptance. |

**Release remains blocked.** No prior SEC status changes. The Windows symlink privilege limitation stands. A successful Docker check supports only the exact environment observed.

### Engineering references

Reviewed 15 December 2026. These sources support deployment choices and do not alter the academic literature catalogue.

- [Docker port publishing and gateway modes](https://docs.docker.com/engine/network/port-publishing/) and [Compose networking](https://docs.docker.com/compose/how-tos/networking/)
- [Moby discussion of internal-only bridge publication](https://github.com/moby/moby/discussions/53256)
- [Build contexts and ignore-file precedence](https://docs.docker.com/build/concepts/context/) and [official image tag metadata](https://hub.docker.com/v2/repositories/library/python/tags/3.12.16-slim-bookworm)
- [PyPI Simple Index](https://pypi.org/simple/) and the two supplied artifact lock files

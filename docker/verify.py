"""Local Docker Desktop only. No publication, remote builders or host changes."""

import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import uuid
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))
from client import live
from context import ROOT, archive, collect, expected_app, require, sha

PORT = {"8501/tcp": [{"HostIp": "127.0.0.1", "HostPort": "8501"}]}
LIMIT = 2 * 1024**3
OPT = json.loads((ROOT / "docker/compose.yaml").read_text())["networks"]["local"][
    "driver_opts"
]


def engine(server):
    version = server["Version"]
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:[+-][a-zA-Z0-9.-]+)?", version)
    require(
        m and int(m[1]) >= 28 and not re.search("rc|beta|alpha|dev", version, re.I),
        "need stable Engine >=28",
    )
    require(server["Os"] == "linux" and server["Arch"] == "amd64", "Linux amd64 server")


def rendered(cfg, tag):
    require(
        set(cfg["services"]) == {"ui"} and set(cfg["networks"]) == {"local"},
        "compose scope",
    )
    s = cfg["services"]["ui"]
    require(
        s["ports"]
        == [
            dict(
                mode="ingress",
                host_ip="127.0.0.1",
                target=8501,
                published="8501",
                protocol="tcp",
            )
        ],
        "publish loopback only",
    )
    require(
        s["image"] == tag
        and s["pull_policy"] == "never"
        and s["user"] == "10001:10001"
        and s["read_only"] is True
        and s["cap_drop"] == ["ALL"]
        and s["security_opt"] == ["no-new-privileges:true"]
        and int(s["mem_limit"]) == LIMIT
        and int(s["memswap_limit"]) == LIMIT
        and float(s["cpus"]) == 2
        and s["pids_limit"] == 128
        and set(s["networks"]) == {"local"}
        and not any(
            s.get(k)
            for k in (
                "build",
                "privileged",
                "network_mode",
                "environment",
                "entrypoint",
                "command",
                "volumes",
                "devices",
                "cap_add",
                "secrets",
                "configs",
                "pid",
                "ipc",
                "extra_hosts",
                "dns",
            )
        ),
        "compose controls",
    )
    net = cfg["networks"]["local"]
    require(
        net["driver"] == "bridge"
        and net["driver_opts"] == OPT
        and not net.get("enable_ipv6"),
        "compose bridge",
    )


def inspect_container(row, network, image, bridge):
    h = row["HostConfig"]
    n = row["NetworkSettings"]
    require(
        row["Image"] == image
        and row["Config"]["User"] == "10001:10001"
        and row["State"]["Health"]["Status"] == "healthy"
        and h["PortBindings"] == n["Ports"] == PORT
        and not h["PublishAllPorts"]
        and not any(
            v.partition("=")[0].lower().endswith("_proxy") and v.partition("=")[2]
            for v in row["Config"].get("Env", [])
        ),
        "image or ports",
    )
    require(
        not h["Privileged"]
        and h["ReadonlyRootfs"]
        and h["CapDrop"] == ["ALL"]
        and h["SecurityOpt"] in (["no-new-privileges:true"], ["no-new-privileges"])
        and h["Memory"] == h["MemorySwap"] == LIMIT
        and h["PidsLimit"] == 128
        and h["NanoCpus"] == 2000000000
        and h["ShmSize"] == 16777216
        and h["LogConfig"]["Type"] == "none"
        and h.get("UsernsMode") != "host"
        and not any(
            h.get(k)
            for k in (
                "Binds",
                "CapAdd",
                "Devices",
                "DeviceRequests",
                "VolumesFrom",
                "Links",
                "PidMode",
            )
        )
        and h.get("IpcMode") in ("private", "")
        and set(h["Tmpfs"]) == {"/tmp"}
        and all(
            m["Type"] == "tmpfs" and m["Destination"] == "/tmp" for m in row["Mounts"]
        ),
        "inspect isolation",
    )
    require(
        h["NetworkMode"] == bridge
        and set(n["Networks"]) == {bridge}
        and network["Driver"] == "bridge"
        and not network["EnableIPv6"]
        and set(network["Containers"]) == {row["Id"]}
        and not n["Networks"][bridge].get("GlobalIPv6Address")
        and all(network["Options"].get(k) == v for k, v in OPT.items())
        and not network["Options"].get(
            "com.docker.network.bridge.trusted_host_interfaces"
        )
        and network["Options"].get("com.docker.network.bridge.gateway_mode_ipv4", "nat")
        == "nat",
        "bridge routing or unexpected peers",
    )


def scan_layer(layer, expected, seen):
    for member in layer:
        name = PurePosixPath(member.name)
        require(not name.is_absolute() and ".." not in name.parts, "layer traversal")
        if member.isdir():
            continue
        p = name.as_posix()
        if p in expected:
            require(
                member.isfile()
                and member.uid == 0
                and member.gid == 0
                and member.mode & 0o777 == 0o444
                and p not in seen
                and member.size <= 2**20
                and sha(layer.extractfile(member).read()) == expected[p],
                "payload layer " + p,
            )
            seen.add(p)
        elif p.startswith("runtime/"):
            require(
                not p.lower().endswith(
                    (
                        ".pkl",
                        ".pickle",
                        ".joblib",
                        ".csv",
                        ".csv.gz",
                        ".pcap",
                        ".pcapng",
                        ".onnx",
                        ".parquet",
                        ".pfx",
                        ".key",
                        ".log",
                        "/secrets.toml",
                        "/.env",
                    )
                )
                and "/sentinelids/" not in p
                and "/.git/" not in p
                and not name.name.startswith(".wh."),
                "unexpected runtime asset",
            )
        else:
            require(
                p
                in {
                    "etc/.pwd.lock",
                    "etc/passwd",
                    "etc/shadow",
                    "etc/group",
                    "etc/gshadow",
                    "etc/subuid",
                    "etc/subgid",
                    "etc/passwd-",
                    "etc/shadow-",
                    "etc/group-",
                    "etc/gshadow-",
                    "etc/subuid-",
                    "etc/subgid-",
                    "var/log/lastlog",
                    "var/log/faillog",
                    "var/log/wtmp",
                    "var/log/btmp",
                },
                "unexpected layer path " + p,
            )


# The observed clean build used a single platform manifest, not an index.
OBSERVED = {
    "tag": "sentinelids:b3370873aaf4e704a",
    "manifest": "sha256:1d0df20b0fc12aacec37a2fc50cffa24ed7047993b0726e760d9f49a2a7daae6",
    "config": "sha256:6a5cec26d072ddcc0cdfe9016ccdf207b09e6bd5b9c39127341d7ff138392d33",
    "context": "9153fe8abd0404ccdde795d14fc0e4640812c500e64e2e653a4c982b6a3fe70a",
}


def member_file(outer, name):
    require(
        isinstance(name, str)
        and not PurePosixPath(name).is_absolute()
        and ".." not in PurePosixPath(name).parts
        and "\\" not in name,
        "save path",
    )
    rows = [m for m in outer.getmembers() if m.name == name]
    require(len(rows) == 1 and rows[0].isfile(), "save member " + name)
    return outer.extractfile(rows[0])


def read_json_blob(outer, name):
    with member_file(outer, name) as stream:
        raw = stream.read(2**22 + 1)
    require(len(raw) <= 2**22, "save JSON size")
    return raw, json.loads(raw)


def blob_path(digest):
    require(isinstance(digest, str) and re.fullmatch(r"sha256:[0-9a-f]{64}", digest), "blob digest")
    return "blobs/sha256/" + digest[7:]


def verify_layer_bytes(outer, name, diff_id, descriptor=None):
    raw_hash = hashlib.sha256()
    size = 0
    with member_file(outer, name) as stream:
        for chunk in iter(lambda: stream.read(2**20), b""):
            raw_hash.update(chunk)
            size += len(chunk)
    if descriptor is not None:
        require(
            "sha256:" + raw_hash.hexdigest() == descriptor["digest"]
            and size == descriptor["size"],
            "layer blob digest/size",
        )
    with member_file(outer, name) as stream:
        magic = stream.read(4)
        stream.seek(0)
        require(magic != b"\x28\xb5\x2f\xfd", "unsupported zstd layer")
        if magic.startswith(b"\x1f\x8b"):
            h = hashlib.sha256()
            with gzip.GzipFile(fileobj=stream) as plain:
                for chunk in iter(lambda: plain.read(2**20), b""):
                    h.update(chunk)
            actual = h.hexdigest()
        else:
            actual = raw_hash.hexdigest()
    require("sha256:" + actual == diff_id, "layer diff ID")


def layers(path, info, base, expected, expected_config=None):
    ids = info["RootFS"]["Layers"]
    count = len(base["diff_ids"])
    require(ids[:count] == base["diff_ids"] and len(ids) > count, "image ancestry")
    seen = set()
    with tarfile.open(path) as outer:
        _, entries = read_json_blob(outer, "manifest.json")
        require(isinstance(entries, list) and len(entries) == 1, "single saved image")
        entry = entries[0]
        raw, config = read_json_blob(outer, entry["Config"])
        config_id = "sha256:" + sha(raw)
        require(
            config.get("os") == "linux" and config.get("architecture") == "amd64"
            and config["rootfs"]["type"] == "layers"
            and config["rootfs"]["diff_ids"] == ids
            and len(entry["Layers"]) == len(ids),
            "save configuration / layer order",
        )
        if expected_config is not None:
            require(config_id == expected_config, "observed build config digest")
        descriptors = [None] * len(ids)
        if info["Id"] != config_id:
            # Docker 29 containerd may identify a single-platform image by manifest.
            # Never accept the config solely on the basis of a matching tag.
            manifest_raw, manifest = read_json_blob(outer, blob_path(info["Id"]))
            require(
                "sha256:" + sha(manifest_raw) == info["Id"]
                and manifest.get("schemaVersion") == 2
                and manifest.get("mediaType") in (
                    "application/vnd.oci.image.manifest.v1+json",
                    "application/vnd.docker.distribution.manifest.v2+json",
                )
                and manifest["config"]["digest"] == config_id
                and manifest["config"]["size"] == len(raw)
                and len(manifest["layers"]) == len(ids),
                "OCI save identity",
            )
            descriptors = manifest["layers"]
            require(entry["Config"] == blob_path(config_id), "OCI config path")
            require(entry["Layers"] == [blob_path(d["digest"]) for d in descriptors], "OCI layer order")
            print("B33_SAVE_IDENTITY manifest", info["Id"], "config", config_id)
        else:
            print("B33_SAVE_IDENTITY config", config_id)
        for i, (name, diff_id, descriptor) in enumerate(zip(entry["Layers"], ids, descriptors, strict=True)):
            verify_layer_bytes(outer, name, diff_id, descriptor)
            if i >= count:
                with member_file(outer, name) as stream:
                    with tarfile.open(fileobj=stream, mode="r|*") as layer:
                        scan_layer(layer, expected, seen)
    require(seen == expected.keys(), "layer coverage")
    print("B33_LAYERS", len(ids), len(seen), "reviewed application files")


def listeners(published):
    cmd = "[Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners() | Where-Object { $_.Port -eq 8501 } | ForEach-Object { $_.Address.ToString() }"
    exe = (
        Path(os.environ["SystemRoot"])
        / "System32/WindowsPowerShell/v1.0/powershell.exe"
    )
    values = subprocess.check_output(
        [
            exe,
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            "$ErrorActionPreference='Stop'; " + cmd,
        ],
        timeout=20,
        text=True,
    ).splitlines()
    require(values == (["127.0.0.1"] if published else []), "Windows TCP 8501 listener")
    print("B33_WINDOWS_LISTENERS", values)


def execute(tmp, resume=False):
    require(os.name == "nt", "Windows Desktop workflow only")
    require(
        not any(
            os.environ.get(k)
            for k in (
                "DOCKER_HOST",
                "DOCKER_CONTEXT",
                "DOCKER_TLS_VERIFY",
                "DOCKER_CERT_PATH",
                "DOCKER_CONFIG",
                "BUILDX_BUILDER",
                "BUILDKIT_HOST",
                "DOCKER_API_VERSION",
            )
        ),
        "unexpected Docker endpoint or builder override",
    )
    exe = shutil.which("docker.exe")
    require(exe, "Docker CLI absent. Stop. No automatic installation.")
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.upper().startswith(("COMPOSE_", "B33_", "BUILDX_"))
    }
    env.update(COMPOSE_DISABLE_ENV_FILE="1", DOCKER_BUILDKIT="1", COMPOSE_ANSI="never")
    project = "b33" + uuid.uuid4().hex[:14]
    tag = OBSERVED["tag"] if resume else "sentinelids:" + project
    env["B33_IMAGE"] = tag

    def run(*args, raw=None, timeout=90, stream=False):
        p = subprocess.run(
            [exe, *args],
            cwd=tmp,
            env=env,
            input=raw,
            check=True,
            stdout=None if stream else subprocess.PIPE,
            timeout=timeout,
        )
        if not stream:
            return p.stdout.decode("utf8").strip()

    ctx = run("context", "show")
    require(ctx in ("desktop-linux", "default"), "local Desktop context required")
    endpoint = json.loads(run("context", "inspect", ctx))[0]["Endpoints"]["docker"][
        "Host"
    ]
    require(
        endpoint
        in {
            "npipe:////./pipe/dockerDesktopLinuxEngine",
            "npipe:////./pipe/docker_engine",
        },
        "local named pipe required",
    )

    def docker(*args, **kw):
        return run("--context", ctx, *args, **kw)

    version = json.loads(docker("version", "--format", "{{json .}}"))
    print(
        "B33_DOCKER",
        ctx,
        version["Client"]["Version"],
        version["Server"]["Version"],
        docker("compose", "version", "--short"),
        docker("buildx", "version"),
    )
    engine(version["Server"])
    osname = docker("info", "--format", "{{.OperatingSystem}}")
    require(
        "Docker Desktop" in osname
        and docker("info", "--format", "{{.CgroupVersion}}") == "2",
        "Desktop cgroup v2",
    )
    builder = docker("buildx", "inspect", ctx)
    require(
        re.search(r"(?m)^Driver:\s+docker\s*$", builder)
        and re.search(r"(?m)^\s*Endpoint:\s+" + re.escape(ctx) + r"\s*$", builder),
        "local integrated builder required",
    )
    if not resume:
        require(not docker("image", "ls", "-q", tag), "name collision")
    (tmp / "compose.yaml").write_bytes((ROOT / "docker/compose.yaml").read_bytes())
    (tmp / "empty.env").touch()

    def compose(*args, **kwargs):
        return docker(
            "compose",
            "--env-file",
            "empty.env",
            "-f",
            "compose.yaml",
            "-p",
            project,
            *args,
            **kwargs,
        )

    rendered(json.loads(compose("config", "--format", "json")), tag)
    listeners(False)
    base = json.loads((ROOT / "docker/base.json").read_text())
    files = collect()
    data = archive(files)
    if resume:
        require(sha(data) == OBSERVED["context"], "observed build context drift")
        print("B33_RESUME", tag, sha(data), "no rebuild", flush=True)
    else:
        print(
            "B33_BUILD",
            project,
            osname,
            base["manifest"],
            len(files),
            sha(data),
            flush=True,
        )
        docker(
            "buildx",
            "build",
            "--builder",
            ctx,
            "--platform",
            "linux/amd64",
            "--pull",
            "--no-cache",
            "--progress=plain",
            "--load",
            "--provenance=false",
            "--tag",
            tag,
            "-",
            raw=data,
            timeout=2400,
            stream=True,
        )
    info = json.loads(docker("image", "inspect", tag))[0]
    if resume:
        require(info["Id"] == OBSERVED["manifest"], "observed build image drift")
    c = info["Config"]
    require(
        info["Architecture"] == "amd64"
        and info["Os"] == "linux"
        and c["User"] == "10001:10001"
        and set(c["ExposedPorts"]) == {"8501/tcp"}
        and not c.get("Volumes")
        and c["Entrypoint"] == ["python", "serve.py"]
        and not c.get("Cmd"),
        "image controls",
    )
    print("B33_LOCAL_IMAGE", tag, info["Id"])
    image_tar = tmp / "local.tar"
    docker("image", "save", "-o", str(image_tar), tag, timeout=600)
    layers(image_tar, info, base, expected_app(files), OBSERVED["config"] if resume else None)
    require(json.loads(docker("image", "inspect", tag))[0]["Id"] == info["Id"], "image drift before runtime")
    image_tar.unlink()
    listeners(False)
    bridge = project + "_local"
    try:
        compose(
            "up",
            "--no-build",
            "--pull",
            "never",
            "--detach",
            "--wait",
            "--wait-timeout",
            "90",
            timeout=150,
        )
        cid = compose("ps", "-q", "ui")
        require(re.fullmatch("[0-9a-f]{12,64}", cid), "container ID")

        def observe():
            row = json.loads(docker("inspect", "--type", "container", cid))[0]
            net = json.loads(docker("network", "inspect", bridge))[0]
            inspect_container(row, net, info["Id"], bridge)
            listeners(True)
            print(
                "B33_INSPECT",
                row["NetworkSettings"]["Ports"],
                "solo bridge caps=0 2 CPUs 2GiB 128 PIDs",
            )

        observe()
        for args in [
            ("pins.py", "runtime"),
            ("-m", "pip", "check"),
            ("smoke.py", "runtime"),
        ]:
            print(docker("exec", cid, "python", *args))
        live()
        observe()
        compose("stop", "--timeout", "15")
        state = json.loads(docker("inspect", "--format", "{{json .State}}", cid))
        require(state["ExitCode"] == 0 and not state["OOMKilled"], "unclean exit")
    finally:
        compose("down", "--timeout", "15", timeout=90)
        time.sleep(2)
        listeners(False)
        require(
            not docker(
                "ps", "-aq", "--filter", "label=com.docker.compose.project=" + project
            )
            and not docker(
                "network",
                "ls",
                "-q",
                "--filter",
                "label=com.docker.compose.project=" + project,
            ),
            "cleanup",
        )
    print("B33_DOCKER_VERIFIED local smoke only. SEC-13 OPEN. RELEASE BLOCKED.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="sentinel-b33-") as temp:
        require(sys.argv[1:] in ([], ["--resume-observed"]), "unknown verification argument")
        execute(Path(temp), resume=sys.argv[1:] == ["--resume-observed"])

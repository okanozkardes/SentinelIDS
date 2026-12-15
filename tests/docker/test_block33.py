"""Block 33 synthetic and negative tests. No model fit, data files or daemon."""

import ast
import gzip
import importlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "docker"
sys.path.insert(0, str(D))
ctx, pins, serve, verify = (
    importlib.import_module(m) for m in ("context", "pins", "serve", "verify")
)
sys.path.remove(str(D))


def clone(root):
    for name in [
        *ctx.SOURCES,
        "docker/inputs.json",
        *["docker/" + p for p in ctx.RECIPE],
    ]:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, root / name)
    return root


def test_deterministic_tar(tmp_path):
    files = ctx.collect()
    original = ctx.archive(files)
    root = clone(tmp_path)
    for name in (
        "src/sentinelids/app/private.json",
        "src/sentinelids/app/secrets.toml",
        "models/secret.pkl",
        "data/raw.csv",
        "handoff/confidential.md",
        "docker/Dockerfile.dockerignore",
        ".dockerignore",
        "Dockerfile.dockerignore",
        ".git/config",
        ".env",
        "docker/private.key",
        ".streamlit/secrets.toml",
        ".venv/token",
    ):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"NEVER_INCLUDE")
    p = root / "requirements.txt"
    # The source checkout may already use CRLF on Windows. Generate both
    # fixtures from canonical LF bytes instead of introducing CRCRLF.
    lf = ctx.canonical(p.read_bytes())
    crlf = lf.replace(b"\n", b"\r\n")
    assert b"\r" not in lf and crlf != lf
    for raw in (lf, crlf):
        p.write_bytes(raw)
        assert original == ctx.archive(ctx.collect(root))
    assert b"NEVER_INCLUDE" not in original
    p.write_bytes(crlf.replace(b"\r\n", b"\r\r\n"))
    with pytest.raises(RuntimeError, match="source drift requirements.txt"):
        ctx.collect(root)
    p.write_bytes(lf)
    with tarfile.open(fileobj=io.BytesIO(original)) as tar:
        assert sorted(files) == tar.getnames() and len(files) == 28
        assert all(f.isfile() and f.mode == 0o444 and f.mtime == 0 for f in tar)
    assert files[".dockerignore"].decode().splitlines() == ["**"] + [
        "!" + n for n in sorted(files) if n != ".dockerignore"
    ]
    assert (D / "Dockerfile.dockerignore").read_text().strip() == "**"
    assert len(ctx.expected_app(files)) == 23


@pytest.mark.parametrize(
    "path", ["src/sentinelids/app/ui.py", "requirements.txt", ".streamlit/config.toml"]
)
def test_drift(path, tmp_path):
    root = clone(tmp_path)
    (root / path).write_bytes(b"foreign bytes")
    with pytest.raises(RuntimeError, match="source drift"):
        ctx.collect(root)


def test_substitution(tmp_path):
    root = clone(tmp_path)
    path = root / "docker/inputs.json"
    path.write_text(json.dumps(json.loads(path.read_text()) | {"../secret": "0" * 64}))
    with pytest.raises(RuntimeError, match="inventory"):
        ctx.collect(root)
    with pytest.raises(RuntimeError):
        ctx.archive(ctx.collect() | {"Dockerfile.dockerignore": b"!**"})


@pytest.mark.parametrize("name", ["/abs", "../secret", "x//y", "C:/path", r"x\y"])
def test_paths(name):
    with pytest.raises(RuntimeError):
        ctx.read(ROOT, name)


@pytest.mark.skipif(os.name == "nt", reason="do not request Windows symlink privilege")
def test_linked_parent(tmp_path):
    root = clone(tmp_path)
    folder = root / "src"
    folder.rename(root / "saved")
    folder.symlink_to(root / "saved", target_is_directory=True)
    with pytest.raises(RuntimeError, match="linked"):
        ctx.collect(root)


def test_hardlink(tmp_path):
    root = clone(tmp_path)
    os.link(root / "requirements.txt", root / "second")
    with pytest.raises(RuntimeError):
        ctx.collect(root)


def test_pins():
    full = pins.pins(ROOT / "requirements.txt")
    run = pins.pins(D / "runtime.lock")
    extra = pins.pins(D / "verification.lock")
    assert (
        len(full) == 73 and len(run) == 48 and len(extra) == 25 and run | extra == full
    )
    assert {"ruff", "pytest", "pip-audit"} <= extra.keys()
    for line in tomllib.loads((ROOT / "pyproject.toml").read_text())["project"][
        "dependencies"
    ]:
        name, v = line.split("==")
        assert run[pins.name(name)] == v


@pytest.mark.parametrize(
    "raw",
    [
        "x==3.4",
        "--extra-index-url example",
        "x>=1.2 --hash=sha256:" + "1" * 64,
        (
            "foo_bar==1.2 --hash=sha256:"
            + "a" * 64
            + "\nfoo-bar==1.2 --hash=sha256:"
            + "1" * 64
        ),
    ],
)
def test_lock_rejected(raw, tmp_path):
    path = tmp_path / "bad.lock"
    path.write_text(raw)
    with pytest.raises(RuntimeError):
        pins.pins(path)


def test_dockerfile():
    config = json.loads((D / "base.json").read_text())
    lines = (D / "Dockerfile").read_text().splitlines()
    assert (
        lines[0]
        == "FROM docker.io/library/"
        + config["tag"]
        + "@"
        + config["manifest"]
        + " AS base"
    )
    assert len(config["diff_ids"]) == 4
    assert all(
        "@" in s or s.split()[1] in {"base", "wheels"}
        for s in lines
        if s.startswith("FROM ")
    )
    assert not any(s.startswith(("ADD ", "VOLUME ", "ARG ", "SHELL ")) for s in lines)
    assert [s for s in lines if s.startswith("USER ")] == ["USER 10001:10001"]
    assert [s for s in lines if s.startswith("EXPOSE ")] == ["EXPOSE 8501/tcp"]
    assert lines[-1] == 'ENTRYPOINT ["python","serve.py"]'
    assert all(
        "--require-hashes" in s and "--only-binary=:all:" in s
        for s in lines
        if "pip install" in s or "pip --isolated download" in s
    )
    online = [s for s in lines if s.startswith("RUN ") and "--network=none" not in s]
    assert len(online) == 1 and "https://pypi.org/simple" in online[0]
    final = lines[lines.index("FROM base AS ui") :]
    assert (
        "COPY --from=minimal /runtime /runtime" in final
        and "COPY --from=verify /verified /verified" in lines
    )
    sources = {
        p for s in final if s.startswith("COPY --chmod=0444 ") for p in s.split()[2:-1]
    }
    assert sources == {
        name.removeprefix("opt/ui/") for name in ctx.expected_app(ctx.collect())
    }


def test_nonroot_import_recipe():
    lines = (D / "Dockerfile").read_text().splitlines()
    paths = {
        "/opt/ui",
        "/opt/ui/.streamlit",
        "/opt/ui/src",
        "/opt/ui/src/sentinelids",
        "/opt/ui/src/sentinelids/app",
        "/opt/ui/src/sentinelids/core",
    }
    create = next(s for s in lines if s.startswith("RUN --network=none install -d"))
    modes = next(s for s in lines if s.startswith("RUN --network=none chmod 0755"))
    user = lines.index("USER 10001:10001")
    assert set(create.split()[6:]) == paths
    assert set(modes.split()[4:]) == paths
    assert lines.index(create) < lines.index(modes) < user
    assert 'PYTHONPATH=/opt/ui/src' in lines[lines.index("FROM base AS ui") + 1]
    probe = lines[user + 1]
    assert probe.startswith("RUN --network=none python -c ")
    code = ast.parse(probe.split("'", 1)[1].rsplit("'", 1)[0])
    assert any(isinstance(node, ast.Assert) for node in ast.walk(code))
    assert 'spec.origin == "/opt/ui/src/sentinelids/__init__.py"' in probe
    assert "not os.access(p, os.W_OK)" in probe
    smoke = lines[user + 2]
    assert 'python smoke.py imports' in smoke and 'trap' in smoke


def test_profile():
    mod = ast.parse((ROOT / serve.UI).read_text(encoding="utf8"))
    profile = next(
        ast.literal_eval(node.value)
        for node in mod.body
        if isinstance(node, ast.Assign) and node.targets[0].id == "PROFILE"
    )
    options = dict(s[2:].split("=", 1) for s in serve.OPTIONS)
    assert options == {k: str(v).lower() for k, v in profile.items()} | {
        "server.allowedHosts": "127.0.0.1",
        "server.port": "8501",
        "client.toolbarMode": "minimal",
    }
    assert len(options) == len(serve.OPTIONS)
    assert (serve.HOST, serve.PORT) == ("127.0.0.1", 8501)


def test_transport_destination():
    serve.loopback_only("socket.connect", (None, ("127.0.0.1", 8501)))
    for address in (("127.0.0.2", 8501), ("127.0.0.1", 1), ("localhost", 8501)):
        with pytest.raises(RuntimeError):
            serve.loopback_only("socket.connect", (None, address))


def test_compose():
    obj = json.loads((D / "compose.yaml").read_text())
    s = obj["services"]["ui"]
    assert set(obj) == {"services", "networks"} and set(obj["services"]) == {"ui"}
    assert set(obj["networks"]) == {"local"} and s["networks"] == ["local"]
    assert s["ports"] == ["127.0.0.1:8501:8501/tcp"]
    assert s["user"] == "10001:10001" and s["read_only"] and s["cap_drop"] == ["ALL"]
    assert not s["privileged"] and s["security_opt"] == ["no-new-privileges:true"]
    assert not (
        {
            "volumes",
            "build",
            "devices",
            "network_mode",
            "cap_add",
            "env_file",
            "secrets",
        }
        & s.keys()
    )
    assert (s["mem_limit"], s["memswap_limit"], s["cpus"], s["pids_limit"]) == (
        "2g",
        "2g",
        2,
        128,
    )
    assert s["tmpfs"] == [
        "/tmp:rw,noexec,nosuid,nodev,mode=0700,uid=10001,gid=10001,size=67108864"
    ]
    assert s["pull_policy"] == "never" and s["logging"]["driver"] == "none"
    assert verify.OPT == {
        "com.docker.network.bridge." + k: v
        for k, v in {
            "enable_icc": "false",
            "enable_ip_masquerade": "false",
            "host_binding_ipv4": "127.0.0.1",
        }.items()
    }


@pytest.mark.parametrize("version", ["27.9.9", "28", "v30.1.0", "29.1.2-rc1", ""])
def test_engine_denied(version):
    with pytest.raises(RuntimeError):
        verify.engine(dict(Version=version, Os="linux", Arch="amd64"))


def test_engine_platform():
    verify.engine(dict(Version="28.0.0", Os="linux", Arch="amd64"))
    with pytest.raises(RuntimeError):
        verify.engine(dict(Version="29.1.0", Os="linux", Arch="arm64"))


def fixture_inspect():
    host = dict(
        PortBindings=verify.PORT,
        PublishAllPorts=False,
        Privileged=False,
        ReadonlyRootfs=True,
        CapDrop=["ALL"],
        SecurityOpt=["no-new-privileges:true"],
        Memory=2**31,
        MemorySwap=2**31,
        PidsLimit=128,
        NanoCpus=2000000000,
        ShmSize=16777216,
        LogConfig={"Type": "none"},
        Tmpfs={"/tmp": "rw"},
        NetworkMode="test",
        IpcMode="private",
    )
    row = dict(
        HostConfig=host,
        Id="only",
        Image="abc",
        Config={"User": "10001:10001"},
        Mounts=[],
        State={"Health": {"Status": "healthy"}},
        NetworkSettings=dict(Ports=verify.PORT, Networks={"test": {}}),
    )
    net = dict(
        Driver="bridge",
        EnableIPv6=False,
        Containers={"only": {}},
        Options=verify.OPT.copy(),
    )
    return row, net


@pytest.mark.parametrize(
    "bad",
    [
        {"Privileged": True},
        {"ReadonlyRootfs": False},
        {"CapAdd": ["SYS_ADMIN"]},
        {"Binds": ["/host:/opt"]},
        {"NetworkMode": "host"},
        {"PortBindings": {}},
        {"PidsLimit": 0},
        {"SecurityOpt": []},
        {"Memory": 0},
        {"NanoCpus": 0},
        {"PublishAllPorts": True},
    ],
)
def test_runtime_mutations(bad):
    row, net = fixture_inspect()
    verify.inspect_container(row, net, "abc", "test")
    row["HostConfig"].update(bad)
    with pytest.raises(RuntimeError):
        verify.inspect_container(row, net, "abc", "test")


@pytest.mark.parametrize("field", ["peer", "v6", "actual", "routing", "mount", "ipv4"])
def test_network_mutations(field):
    row, net = fixture_inspect()
    if field == "peer":
        net["Containers"]["second"] = {}
    if field == "v6":
        net["EnableIPv6"] = True
    if field == "actual":
        row["NetworkSettings"]["Ports"] = {"8501/tcp": None}
    if field == "routing":
        net["Options"]["com.docker.network.bridge.gateway_mode_ipv4"] = "routed"
    if field == "mount":
        row["Mounts"] = [{"Type": "bind", "Destination": "/var/run/docker.sock"}]
    if field == "ipv4":
        row["NetworkSettings"]["Ports"] = {
            "8501/tcp": [{"HostIp": "0.0.0.0", "HostPort": "8501"}]
        }
    with pytest.raises(RuntimeError):
        verify.inspect_container(row, net, "abc", "test")


@pytest.mark.parametrize(
    "bad",
    [
        "opt/ui/.env",
        "opt/ui/src/sentinelids/research/cli.py",
        "runtime/key.pkl",
        "runtime/file.csv",
        "../secret",
        "runtime/.git/config",
        "opt/ui/serve.py",
    ],
)
def test_bad_layer(bad):
    member = tarfile.TarInfo(bad)
    with pytest.raises(RuntimeError):
        verify.scan_layer([member], {"opt/ui/serve.py": "0" * 64}, set())


def test_import_smoke():
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("PYTHON")}
    env.update(PYTHONPATH=str(ROOT / "src"), PYTHONNOUSERSITE="1")
    subprocess.run(
        [sys.executable, "-B", str(D / "smoke.py"), "imports"],
        cwd=ROOT,
        env=env,
        check=True,
        timeout=75,
    )


@pytest.mark.skipif(sys.platform != "linux", reason="Linux kernel check runs in image")
def test_kernel_denials():
    code = """import sys, socket, errno
sys.path.insert(0,sys.argv[1])
from guard import restrict
with socket.socket() as listener:
    listener.bind(('127.0.0.1',0))
    listener.listen()
    with socket.create_connection(listener.getsockname(),timeout=2) as first:
        accepted,_=listener.accept()
        accepted.close()
    restrict(application=False)
    restrict(application=True)
    with socket.socket() as probe:
        if probe.connect_ex(listener.getsockname())!=errno.EPERM:
            raise RuntimeError('local TCP escaped')
"""
    subprocess.run(
        [sys.executable, "-I", "-B", "-c", code, str(D)], check=True, timeout=20
    )


def test_save_identity_fixture(tmp_path):
    def tar_bytes(name, raw):
        out = io.BytesIO()
        with tarfile.open(fileobj=out, mode="w") as tar:
            item = tarfile.TarInfo(name)
            item.mode = 0o444
            item.size = len(raw)
            tar.addfile(item, io.BytesIO(raw))
        return out.getvalue()

    def enc(obj):
        return json.dumps(obj, sort_keys=True).encode()

    def desc(raw):
        return {"digest": "sha256:" + ctx.sha(raw), "size": len(raw)}

    base_raw = tar_bytes("base", b"base")
    app_raw = tar_bytes("opt/ui/serve.py", b"fixture")
    compressed = gzip.compress(app_raw, mtime=0)
    ids = [desc(raw)["digest"] for raw in (base_raw, app_raw)]
    config = enc({"os": "linux", "architecture": "amd64", "rootfs": {"type": "layers", "diff_ids": ids}})
    descriptors = [desc(base_raw), desc(compressed)]
    manifest = enc({"schemaVersion": 2, "mediaType": "application/vnd.oci.image.manifest.v1+json", "config": desc(config), "layers": descriptors})
    manifest_id = desc(manifest)["digest"]
    config_id = desc(config)["digest"]
    entry = {"Config": verify.blob_path(config_id), "Layers": [verify.blob_path(d["digest"]) for d in descriptors]}
    members = {"manifest.json": enc([entry]), verify.blob_path(manifest_id): manifest, entry["Config"]: config, entry["Layers"][0]: base_raw, entry["Layers"][1]: compressed}
    path = tmp_path / "image.tar"
    base = {"diff_ids": ids[:1]}
    expected = {"opt/ui/serve.py": ctx.sha(b"fixture")}

    def save(contents):
        with tarfile.open(path, "w") as tar:
            for name, raw in contents.items():
                item = tarfile.TarInfo(name)
                item.size = len(raw)
                tar.addfile(item, io.BytesIO(raw))

    save(members)
    for identity in (config_id, manifest_id):
        verify.layers(path, {"Id": identity, "RootFS": {"Layers": ids}}, base, expected, config_id)
    mutations = [
        (verify.blob_path(manifest_id), manifest + b" "),
        (entry["Config"], config + b" "),
        (entry["Layers"][1], gzip.compress(app_raw + b"tampered", mtime=0)),
        ("manifest.json", enc([entry | {"Layers": list(reversed(entry["Layers"]))}])),
    ]
    for name, raw in mutations:
        save(members | {name: raw})
        with pytest.raises(RuntimeError):
            verify.layers(path, {"Id": manifest_id, "RootFS": {"Layers": ids}}, base, expected, config_id)
    save(members)
    with pytest.raises(RuntimeError, match="observed build config"):
        verify.layers(path, {"Id": manifest_id, "RootFS": {"Layers": ids}}, base, expected, "sha256:" + "0" * 64)
    with pytest.raises(RuntimeError, match="layer coverage"):
        verify.layers(path, {"Id": manifest_id, "RootFS": {"Layers": ids}}, base, expected | {"opt/ui/missing": "0" * 64}, config_id)

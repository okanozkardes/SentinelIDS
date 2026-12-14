"""TB2. No deployment keys exist. A separate offline engineering ceremony is required."""

import os
import re
import subprocess
import warnings
from io import BytesIO
from pathlib import Path

import joblib

from sentinelids.core import bundles as b
from sentinelids.core import contracts as c
from sentinelids.core import integrity as io
from sentinelids.core.integrity import Rejected, guard, require, token


def load_approved(release, key):
    """No release or production permission evidence was authorized in Block 19."""
    raise Rejected("release-disabled")


def _checkout():
    return Path(__file__).absolute().parents[3]


def _trust(mode):
    if mode == "fixture":
        return Path.home() / "SentinelIDS-B19-fixture"
    require(mode == "independent" and os.name == "nt", "permissions")
    return Path(r"C:\Program Files\SentinelIDS-B19")


# The script and path are fixed. Only a validated hex identifier is inserted.
_ACL = r"""
$ErrorActionPreference='Stop'
$id=[Security.Principal.WindowsIdentity]::GetCurrent()
if ($id.User.Value -eq '@REVIEWER@') {exit 1}
if (([Security.Principal.WindowsPrincipal]::new($id)).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator)) {exit 1}
$base='C:\Program Files\SentinelIDS-B19'
$folder=Join-Path $base '@SESSION@'
$admins=@('S-1-5-18','S-1-5-32-544')
$read=[int][Security.AccessControl.FileSystemRights]::ReadAndExecute -bor 1048576
foreach($path in @($base,$folder,(Join-Path $folder 'approval.json'))) {
    $acl=Get-Acl -LiteralPath $path
    $owner=$acl.GetOwner([Security.Principal.SecurityIdentifier]).Value
    if ($owner -notin $admins -or ($path -eq $base -and !$acl.AreAccessRulesProtected)) {exit 1}
    $rules=$acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])
    if (!$rules.Count) {exit 1}
    foreach($rule in $rules) {
        $sid=$rule.IdentityReference.Value
        if ($rule.AccessControlType -ne 'Allow') {exit 1}
        if ($sid -notin $admins -and ($sid -ne $id.User.Value -or
            ([int]$rule.FileSystemRights -band (-bnot $read)) -ne 0)) {exit 1}
    }
}
Write-Output "B19_ACL_OK"
exit 0
"""


def _permissions(mode, session, reviewer):
    if mode == "independent":
        require(os.name == "nt", "permissions")
        result = subprocess.run(
            [
                r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                _ACL.replace("@SESSION@", token(session, 32)).replace(
                    "@REVIEWER@", reviewer
                ),
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=20,
            check=False,
        )
        require(
            result.returncode == 0 and result.stdout.strip() == b"B19_ACL_OK",
            "permissions",
        )
    else:
        require(mode == "fixture", "permissions")


def _approval(mode, session, expected):
    with guard("approval"):
        root = io.directory(_trust(mode))
        checkout = io.directory(_checkout())
        require(
            not (root.is_relative_to(checkout) or checkout.is_relative_to(root)),
            "permissions",
        )
        folder = io.child(root, session)
        io.inventory(folder, {"approval.json"})
        ref = io.parse(io.snapshot(folder / "approval.json", 2048, readonly=True))
        reviewer = ref["reviewer"]
        require(
            type(reviewer) is str
            and re.fullmatch(r"S-1-5(?:-[0-9]{1,10}){1,12}", reviewer),
            "approval",
        )
        _permissions(mode, session, reviewer)
        require(
            ref
            == dict(
                format="sentinel-approval-v1",
                mode=mode,
                session=session,
                request_sha256=token(expected),
                reviewer=reviewer,
            ),
            "approval",
        )


def _deserialize(doc, data):
    with guard("deserialize"), warnings.catch_warnings():
        warnings.simplefilter("error")
        stream = BytesIO(data)
        pipe = joblib.load(stream, mmap_mode=None)
        require(stream.tell() == len(data), "deserialize")
        mapping = b.fitted(pipe, doc["family"])
        require(
            io.canonical({"map": mapping}) == io.canonical({"map": doc["mapping"]}),
            "fitted",
        )
        return pipe


def engineering_check(session, live_digest, cohort, *, mode):
    """Offline harness only. Require both a live pin and a separate review record."""
    with guard("admission"):
        token(session, 32)
        token(live_digest)
        token(cohort)
        _approval(mode, session, live_digest)
        folder = _checkout()
        for name in ("models", "work", session):
            folder = io.child(folder, name)
        io.inventory(folder, b.MEMBERS | {"COMPLETE"})
        require(
            io.snapshot(folder / "COMPLETE", 65) == (live_digest + "\n").encode(),
            "incomplete",
        )
        raw = io.snapshot(folder / "request.json", io.JSON_LIMIT, sha=live_digest)
        refs = io.parse(raw)["models"]
        require(raw == io.canonical(b.request(session, cohort, refs)))
        # No deserialization of any family if even the last candidate fails admission.
        snapshots = {
            key: b.inspect_candidate(folder, key, session, cohort, refs[key])
            for key in c.SUPPORTED_MODEL_FAMILIES
        }
        require(
            len({refs[key]["mapping_sha256"] for key in b.TYPES}) == 1, "compatibility"
        )
        return {key: _deserialize(*pair) for key, pair in snapshots.items()}

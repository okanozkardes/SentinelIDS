# Block 27 | Windows PowerShell 5.1

Use the existing Windows 11 project venv and a standard non-elevated shell. Stop any SentinelIDS server with Ctrl+C in its own console. Keep the repository on main at cecc95e67de4e1899d3c71f8fba134d06300afdf with clean tracked files and index. Keep the downloaded ZIP outside the checkout. Confirm its SHA-256 against the delivery message before running the helper. A matching internal manifest alone cannot authenticate a download.

## 1. Validate first, then install

Save the delivered ZIP in Downloads. Run this once. Use the actual 64-character digest from the delivery message at the prompt. The extraction directory must be new.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $zip = Join-Path $env:USERPROFILE 'Downloads\SentinelIDS_Block27.zip'
    $dir = Join-Path $env:USERPROFILE 'Downloads\SentinelIDS_Block27'
    $expected = (Read-Host 'Paste delivery SHA-256').Trim()
    if ($expected -notmatch '^[a-fA-F0-9]{64}$' -or
        (Get-FileHash -Algorithm SHA256 -LiteralPath $zip).Hash -ne $expected) {
        throw 'STOP archive digest'
    }
    if (Test-Path -LiteralPath $dir) { throw 'STOP extraction target already exists' }
    Expand-Archive -LiteralPath $zip -DestinationPath $dir
    Set-Location -LiteralPath (Join-Path $env:USERPROFILE 'Desktop\SentinelIDS')
    & .\.venv\Scripts\python.exe -I -W error (Join-Path $dir 'Verify_Block27.py')
    if ($LASTEXITCODE -ne 0) { throw 'STOP local verification' }
}
```

The helper verifies the package, 98 base blobs, tracked worktree including permitted CRLF checkout bytes, Python 3.12.16 and each of 73 exact distributions. It runs pip check, Ruff, compileall, focused security and full strict pytest in a temporary checkout of the verified files using the project interpreter. The full suite actually collects the tests. A private temporary JUnit report checks counts per module, all seven new method identities and the sole permissible skip. The temporary reports are removed with the validation directory. Tests use synthetic data, including historical fixture fits. The operator's data, private reports, model files, approval store and benchmark ledgers are excluded from the test copy.

| Gate | Required observation |
|---|---|
| Focused | 7 passed, no skip, including the widget case and native unsupported-journal refusal |
| Full | 26 modules, 1,212 cases, 1,211 passed and only test_persistence.py::test_symlink skipped for No symlink privilege, or 1,212 passed if already available |
| Other | Zero warnings under strict pytest, errors, failures or unexpected skips. NTFS junction must execute. All prerequisite commands must exit successfully. |
| Install | Five new files match BLOCK27_INVENTORY.csv. No source or existing test replacement. Nothing staged. |

After verification the helper rechecks the base and creates only the five overlay files with exclusive writes. A conflict or failed prerequisite stops installation. If a write is interrupted, inspect the five paths and retain local work. Do not overwrite, force, elevate or rerun over existing files. Send only the summarized counts and sanitized error category or failing test ID. Keep raw output, JUnit, user paths, network details and private evidence local. A successful run establishes regression evidence only. No automatic commit, push or release is authorized.

## 2. Separate connected dependency review

Run only when connected for package metadata review, with SentinelIDS stopped. This step is independent of offline traffic observation. Use the same clean tracked baseline before staging. Untracked overlay files are allowed.

```powershell
Set-Location -LiteralPath "$env:USERPROFILE\Desktop\SentinelIDS"
& .\.venv\Scripts\python.exe -I -W error "$env:USERPROFILE\Downloads\SentinelIDS_Block27\Verify_Block27.py" --scan
if ($LASTEXITCODE -ne 0) { throw 'SEC-09 blocked or pending. Review locally.' }
```

The scan calls pinned pip-audit 2.10.1 with strict collection, no resolution, no pip execution, a fresh cache and the PyPI service in a temporary directory. The only input is the checked exact requirements file. No fixes, ignored IDs, project upload or private log submission. Record UTC date, tool and advisory source, requirements SHA-256, exact coverage, report digest and any returned package/version/advisory IDs. Keep local findings for explicit disposition following security_testing.md. A timeout, partial report, skipped package, unexpected pair, duplicate, nonconforming exit or unresolved finding blocks clearance. An empty result applies only to that query. Do not reinterpret pip check or the December 13 historical audit as this scan.

## 3. R27-LISTENER and offline review

For native evidence, keep external connectivity unavailable under the existing approved offline setup. Do not change system policy, firewall, privileges or ACLs. Use a dedicated non-elevated console. The following launch is deliberately explicit because the tracked TOML is only a subset of the runtime profile. It starts the disabled shell only.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    Set-Location -LiteralPath "$env:USERPROFILE\Desktop\SentinelIDS"
    if (@(Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -eq 8522 }).Count) {
        throw 'STOP port occupied'
    }
    $previous = $env:PYTHONPATH
    try {
        $env:PYTHONPATH = (Resolve-Path .\src).Path
        $options = @(
            '--server.address=127.0.0.1','--server.port=8522','--browser.serverAddress=127.0.0.1',
            '--server.allowedHosts=127.0.0.1','--server.headless=true','--server.enableCORS=true',
            '--server.enableXsrfProtection=true','--server.maxUploadSize=64','--browser.gatherUsageStats=false',
            '--client.showErrorDetails=none','--client.showErrorLinks=false','--client.disableDataExport=true',
            '--server.disconnectedSessionTTL=60','--server.fileWatcherType=none','--server.enableAgentApi=false',
            '--server.enableStaticServing=false','--runner.fastReruns=false','--client.toolbarMode=minimal'
        )
        & .\.venv\Scripts\python.exe -m streamlit run src/sentinelids/app/ui.py @options
        if ($LASTEXITCODE -ne 0) { throw 'STOP inspect launch locally' }
    } finally { $env:PYTHONPATH = $previous }
}
```

In a second standard console, inspect the listener **before opening the browser**. No external request or port scan is needed.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $all = @(Get-NetTCPConnection -State Listen)
    $bound = @($all | Where-Object { $_.LocalPort -eq 8522 })
    if ($bound.Count -ne 1 -or $bound[0].LocalAddress -ne '127.0.0.1') { throw 'STOP binding' }
    $ownerId = $bound[0].OwningProcess
    $owned = @($all | Where-Object { $_.OwningProcess -eq $ownerId })
    $process = Get-CimInstance Win32_Process -Filter "ProcessId = $ownerId"
    if ($owned.Count -ne 1 -or $process.Name -ne 'python.exe' -or
        $process.CommandLine -notmatch 'streamlit\s+run\s+src/sentinelids/app/ui\.py') {
        throw 'STOP verify server ownership locally'
    }
    'Observed one server TCP listener, IPv4 loopback 8522'
}
```

If ownership or binding cannot be established, stop the server with Ctrl+C and retain pending status. Otherwise inspect the local shell at http://127.0.0.1:8522, confirm startup, disabled production and private audit notices, empty views and no export. Do not load private data. Use Ctrl+C in the first console, then rerun the following in the second.

```powershell
if (@(Get-NetTCPConnection -State Listen -ErrorAction Stop | Where-Object { $_.LocalPort -eq 8522 }).Count) {
    throw 'STOP shutdown unverified'
}
'No remaining listener on 8522'
```

Keep only date, revision, effective profile, listener count, loopback result and shutdown status. No PID, command line or address lists need to be shared. A point-in-time listener check cannot establish outbound privacy. For SEC-11 use an independently approved, non-elevated host observation facility covering DNS, TCP, UDP, browser and process descendants for an entire representative synthetic workflow, with a baseline and no payload capture. Record scope, duration, dropped events and aggregate non-local attempts. If unavailable, or if the disabled host cannot run the representative path, keep SEC-11 partial. Never bypass the production gate to demonstrate a prediction. Docker host mapping and current CI/release artifacts remain future independent observations.

## 4. Evidence handoff

Use the existing five-file private dataset inventory to confirm privately that an entry for the testing partition and its original digest was retained. Compare only existing metadata against an independently retained record if available. Do not read or hash the official partition, run verify_dataset, print the private manifest or train a model. If the independent record is absent, keep the limitation.

Keep the prior Windows symlink skip visible even if the current account can already execute it. SEC-13 remains OPEN, Windows private audit storage unverified, production loading and export disabled. Keep the helper and package inventories outside Git. Use only the following file list for a separate operator-reviewed closure after verification. Do not stage the whole checkout.

- tests/security/test_block27_security.py
- docs/security_testing.md
- docs/security_test_matrix.csv
- docs/block27_validation_report.md
- docs/block27_local_verification_instructions.md

Stop at Block 27.

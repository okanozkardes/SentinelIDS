# Block 28 | Windows PowerShell 5.1 operator procedure

Use Windows 11, the existing local NTFS checkout on main at `7338a67e4c80fde3a789273349098c1fd05f9d4d` and the existing pinned project .venv. Stop SentinelIDS and concurrent editors or Git operations. Use a normal account. Do not elevate or change execution policy. Keep the ZIP, extraction and any approval material outside the checkout. The following stages are separate decisions. **Run stage 1 first. It does not open project data or execute a baseline.**

## 1 · Verify, test and install in one step

Save the ZIP in Downloads. Run the entire block and supply the SHA-256 from the delivery message. Keep the shell open. Use an empty, new extraction path. A mismatch stops before execution.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $zip = Join-Path $env:USERPROFILE 'Downloads\SentinelIDS_Block28.zip'
    $dir = Join-Path $env:USERPROFILE 'Downloads\SentinelIDS_Block28'
    $expected = (Read-Host 'Paste delivery ZIP SHA-256').Trim()
    if ($expected -notmatch '^[0-9a-fA-F]{64}$' -or
        (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) {
        throw 'STOP archive mismatch'
    }
    if (Test-Path -LiteralPath $dir) { throw 'STOP extraction directory exists' }
    Expand-Archive -LiteralPath $zip -DestinationPath $dir
    Set-Location -LiteralPath (Join-Path $env:USERPROFILE 'Desktop\SentinelIDS')
    & .\.venv\Scripts\python.exe -I -W error (Join-Path $dir 'Verify_Block28.py')
    if ($LASTEXITCODE -ne 0) { throw 'STOP verification or installation' }
}
```

The installer checks every named delivery member and an explicit nine-file overlay. It checks HEAD, branch, all 103 pinned Git blobs, matching index objects and flags, working bytes, dependency declarations and 73 installed pins. It uses read-only Git commands with optional locks disabled. Only LF/CRLF substitutions in known UTF-8 text are equivalent. Lone CR, binary differences, a changed character, a different staged object or an unexpected Python source under src/tests stops installation. There is no status refresh, checkout, reset, staging, commit or push.

A temporary tree receives only verified Git payloads and the overlay. It contains no local project datasets, ledgers, artifacts or approvals. The helper runs pip check, Ruff, compileall, focused pytest and full pytest with warnings as errors once each. It reconciles private temporary JUnit inventories, rechecks the original tree, creates seven new files exclusively and replaces two verified sources. This assumes a stable single-writer checkout. Process termination during installation can leave partial changes. Compare against BLOCK28_INVENTORY.csv before any manual recovery. Do not rerun over installed or partial files.

| Check | Expected |
|---|---|
| Focused | 59 passed, 0 skipped |
| Full | 27 modules, 1,271 cases. Expect 1,270 passed with only test_persistence.py::test_symlink skipped for No symlink privilege, or 1,271 passed where already available. Windows junction must run. |
| Install | PASS installed 7 new files and 2 replacements. The index remains unchanged. Review only the nine allowlisted paths. |
| Stop | Keep local evidence. Report only the failing test name, safe stage and counts. Never share raw logs, private file contents, approvals, credentials or JUnit. |

## 2 · Prepare the local CLI and review the proposal

Proceed after stage 1 passes. This helper function uses the pinned interpreter, an isolated import path and the single research entry point. Define it again after starting a new shell. No network is required.

```powershell
Set-Location -LiteralPath (Join-Path $env:USERPROFILE 'Desktop\SentinelIDS')
function Invoke-SentinelBlock28 {
    $entry = "import sys; sys.path.insert(0,'src'); from sentinelids.research.cli import main; raise SystemExit(main())"
    & .\.venv\Scripts\python.exe -I -W error -c $entry @args
    if ($LASTEXITCODE -ne 0) { throw 'STOP Block 28 gate' }
}
Invoke-SentinelBlock28 benchmark-proposal
```

Expect PROPOSED and `804717799a85478d76d24c7e6ef6a98cd13221174d95c01a2a0e5cb4b014a0a6`. Read the [decision table](benchmark_infrastructure.md). The test suite already exercises the full synthetic route. Only if a separately retained synthetic timing record is needed, use `Invoke-SentinelBlock28 benchmark-fixture`. It cannot satisfy the baseline gate.

## 3 · Optional local training-only baseline, once

Run only when authorized locally to read the private training CSV. First ensure stable private parent directories, sufficient free memory and disk space, a private benchmarks/work directory with restricted inherited access, and no competing writer. Check with the operator's normal permission review. If private research storage is uncertain, stop. This does not verify or enable the separate Windows application audit store.

The fixed manifest is `data/work/dataset_sha256.csv`. The only dataset file opened is `data/raw/CSV Files/Training and Testing Sets/UNSW_NB15_training-set.csv`. The loader checks the training inventory, exact bytes against the historical training pin, schema, counts and grouped fold membership. A five-entry inventory is required. The other partition's entry is recorded as observed metadata. The command never opens that file. Independently protected manifest and held-out digests are required for stage 4. Do not run verify_dataset, any develop-* command, a refit or a full scoring workflow.

```powershell
Invoke-SentinelBlock28 benchmark-baseline
```

This is one bounded trial comprising three small training-only engineering fits, without validation scoring metrics, outcome selection, model saving or model loading. One PCG64(42) generator samples 4,096 distinct fold-1 training positions and then 1,000 distinct fold-1 validation positions, each sorted in source order. Rebuilding and auditing the original five-fold assignment is required to authenticate membership. This does not repeat the earlier candidate experiments. Baseline labels are used only on the fit side after grouping. No performance estimate is generated for the test set.

Keep B28 RUN and COMPLETE identifiers and the manifest SHA-256 privately. Inspect all warm inference milliseconds, warm local milliseconds and the hardware record. Preserve the entire private run directory, including failures. If there is no valid COMPLETE, stop. Do not clear directories, rebuild a pin from the current files or silently retry. Keep the worst warm times and operator rationale for the two targets. NFR-09 stays pending until reviewed.

## 4 · Independent pins and review candidate

**Currently blocked by missing historical evidence.** Obtain a separately protected pre-existing five-entry manifest SHA-256 and held-out entry SHA-256. The operator should compare the known training pin below with independent historical evidence too. If an independent copy or trusted digest was never retained, document the gap and stop. Never derive the missing reference by hashing the current manifest or opening the test file. A manifest match authenticates the inventory against the supplied reference. It establishes neither publisher authenticity nor the present bytes of the held-out partition.

Enter lowercase hex and the actual baseline IDs from stage 3. Choose integer millisecond targets only after considering the baseline, repeat variation and hardware. Record why the margins are suitable. No target is recommended by the installer.

```powershell
$manifestPin = (Read-Host 'Independent historical manifest SHA-256').Trim()
$trainPin = 'bec7dd5ec88dc2a0ccc7a07879d338395ed7421750f675fd0339e07dfe0648fa'
$testPin = (Read-Host 'Independent historical held-out entry SHA-256').Trim()
Invoke-SentinelBlock28 benchmark-pins $manifestPin $trainPin $testPin
```

Only on success, prepare the review candidate.

```powershell
$runId = (Read-Host 'Private baseline run ID').Trim()
$runPin = (Read-Host 'Retained baseline manifest SHA-256').Trim()
$inferenceMs = (Read-Host 'Proposed positive integer ms for warm 1000-row inference').Trim()
$localMs = (Read-Host 'Proposed positive integer ms for warm one-row RF SHAP').Trim()
$reviewArgs = @($runId,$runPin,$manifestPin,$trainPin,$testPin,$inferenceMs,$localMs)
Invoke-SentinelBlock28 benchmark-review @reviewArgs
```

The output is the digest of the canonical baseline-verified review under `benchmarks/work/benchmark-v1/review-<digest>.json`. It binds the underlying proposal, environment, independent pins, cohort, baseline manifest and two targets. Verify the decision table, actual machine proposal, source, independent historical references, raw attempt inventory, all observed durations, failure history and target rationale. A proposed or baseline-verified record cannot authorize a final evaluation.

## 5 · Explicit operator approval and freeze verification

Stop here unless the operator affirmatively approves the exact review and independent custody is available. The runtime must have read access only to the trusted receipt and its parent. The pre-existing external review location is the checkout's sibling `SentinelIDS-Review\approval-v1.txt`. Do not loosen ACLs, elevate privileges or place a writable substitute beside the benchmark. If protected storage cannot be established at that location, leave the freeze pending.

The approving operator independently verifies the canonical review bytes and controls a read-only ASCII receipt. The entire file consists of the literal prefix `APPROVE SENTINELIDS B28 V1 ` including one final space, followed by the approved 64 lowercase hex review digest and one LF byte. No quotes, CR, BOM or other lines. The trusted SHA-256 of those receipt bytes must be conveyed through a separately controlled channel. The research CLI never creates that receipt or supplies its trusted pin. A locally generated digest, read-only attribute or an unchecked file cannot prove independent approval.

Only after that approval, using the same reviewed arguments and machine, run the first command once. Recheck with the second command. A missing prerequisite, changed environment, stale proposal, changed baseline, unexpected receipt, modified target or existing freeze on creation stops the operation.

```powershell
$receiptPin = (Read-Host 'Independently supplied SHA-256 of the signed-off receipt').Trim()
Invoke-SentinelBlock28 benchmark-freeze @reviewArgs $receiptPin
Invoke-SentinelBlock28 benchmark-check @reviewArgs $receiptPin
```

Both successful commands should print the same freeze digest. Retain that digest independently and keep the original inputs and receipt protected. Never edit or overwrite freeze-v1.json. The freeze is tamper-evident under the stated external trust assumptions. It does not launch or authorize execution in Block 28. A later separately authorized evaluator must revalidate the freeze and the actual split bytes before any official measurement. That evaluator is outside this delivery.

Stop at Block 28. No release, production loading, export, Git closure or later experiment is performed. SEC-13 remains OPEN. Windows audit privacy and the known symlink privilege limitation remain separate.

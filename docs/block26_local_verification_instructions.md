# Block 26 — Windows verification

Use the standard non-elevated PowerShell 5.1 shell. Close the project Streamlit listener before installation. Put the delivered ZIP and `SentinelIDS_Block26_InstallVerify.ps1` in Downloads. Run:

```powershell
& "$env:USERPROFILE\Downloads\SentinelIDS_Block26_InstallVerify.ps1"
```

The installer checks the expected HEAD, clean tracked/index state, pinned Python and dependencies, corrected Block 22 test, exact ZIP digest/members and nonconflicting paths, then installs only the four new files. The installer may create the new `tests/integration` directory. It performs Ruff, compileall, focused six-case tests and strict full regression. Keep the printed temporary JUnit location private. Expected: 6 focused passed; 1204 passed / 1 known symlink skip (or 1205 passed with no skip), 25 modules / 1205 cases. On failure, stop and return the console output; do not elevate, bypass the audit/model restrictions, rerun earlier training or stage changes. Commit and push are separate after successful verification.

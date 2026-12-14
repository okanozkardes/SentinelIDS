# Block 25 | Windows verification

Keep `SentinelIDS_Block25.zip` and the matching `SentinelIDS_Block25_InstallVerify.ps1` in Downloads. Use the existing standard (non-elevated) PowerShell 5.1 session, no Streamlit listener on port 8522, no concurrent Git edits. Execute:

```powershell
& "$env:USERPROFILE\Downloads\SentinelIDS_Block25_InstallVerify.ps1"
```

The installer checks exact HEAD, branch, clean tracked state, 73 pins, corrected Block 22 test, ZIP SHA-256, exact inventory and safe local paths. It only adds the five listed files (no source replacements); then checks Ruff, compileall, the pinned imports, focused tests and one full strict-warning regression. The full run saves JUnit XML in a new local temporary directory and checks every module's actual count against the reviewed inventory, totals, status and precise skip. Do not publish the raw XML. The script prints the evidence path, case counts and Git status. Nothing is staged or pushed. A failed gate stops; preserve output and do not rerun the installer over the overlay. Send the complete console output back for review, including any errors. No browser rerun is needed for this test/documentation-only overlay. After verified acceptance, stage only the five explicit files, retain Windows evidence separately, and close Git in the existing workflow. No new dependency, permission changes, training, official test-partition access, production loading or SEC disposition. Do not elevate for a missing symlink privilege.

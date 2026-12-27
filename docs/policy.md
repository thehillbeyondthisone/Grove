# Choose mods

Grove compiles its policy into the player. Adding a file to a mods folder does not grant it permission. A hash records the bytes you chose, so review the code and its origin first.

1. Start with the default build and run its tests.
2. Use [examples/policy.json](../examples/policy.json) as the format for `player-pins.json` at the project root. Git ignores this local file.
3. For each approved file, enter its exact path relative to `bin` with forward slashes and its lowercase SHA-256. Include imported libraries. Keep at least one script entry. You can keep the harmless example entry without installing its script.
4. Rebuild the player after any change. Scan the output and test your mods on a copy.

To check one file in PowerShell, run

```powershell
(Get-FileHash -Algorithm SHA256 -LiteralPath ./examples/hello.luau).Hash.ToLowerInvariant()
```

Use `scripts/name.luau`, `scripts/lib/name.luau` and `plugins/name.asi` for local entries. Use ASCII letters, digits, dots, underscores and hyphens. Avoid duplicate names, even with different capitalization. Grove generates pins for the bundled modules during the build. It hashes the plugins before linking the core, then hashes the core before linking the adapter. Keep all eight files together.

The name `scripts/viral.luau` has a special [memory permission](../SECURITY.md). Leave it out unless you have reviewed that exact script and its libraries. The example grants no such permission.

```powershell
pwsh -NoProfile -File ./Build.ps1 -Name player -Python (Get-Command python.exe).Source
pwsh -NoProfile -File ./Canvas.ps1
python -B -E -s ./bundle.py
```

The default script test expects the example policy. It makes no claims about your local scripts. To run it again, move your private policy out of the project, rebuild and repeat the default checks.

<img src="assets/grove.svg" alt="Grove" width="252">

**A Windows x64 build of [VISE 1.1.0](https://github.com/letilav0/VISE) for iFruit Play.** Grove keeps the original filenames and lets you approve your own plugins and scripts without rebuilding the player.

**[Download Grove 1.1.0 for Windows x64](https://github.com/thehillbeyondthisone/Grove/releases/download/v1.1.0/Grove-1.1.0-windows-x64.zip)** Â· [Verify the ZIP](release/VERIFY.md) Â· [Install and restore](docs/install.md)

## Get started

1. Close the game and launcher. If you have Grove 1.0, use its Setup to restore the original VISE files first.
2. [Verify the download](release/VERIFY.md) and extract the entire ZIP outside the game. Run **Grove Setup.exe** and choose the iFruit Play folder containing **Launcher.exe**.
3. Put your mods in the usual folders. Open **Grove Mods.exe**, choose the same folder, check the files you trust and click **Approve checked**. Include any required libraries.

Run Grove Mods again to revoke access or review an update. Changed files stay blocked until approved again. Run Setup again to restore the previous runtime.

Requires Windows x64, .NET Framework 4.8 and the original Windows VISE 1.1.0 runtime. The release ZIP has GitHub build provenance. The Windows programs are unsigned. Native plugins run with your permissions.

[Build](#build) Â· [Choose mods](docs/policy.md) Â· [Install and roll back](docs/install.md) Â· [Security limits](SECURITY.md)

## What changes

- The loader checks the names and SHA-256 hashes of the core and approved plugins. Luau checks source bytes before compilation, including imports and reloads.
- The player removes the Luau memory and typed interface calls. It disables the developer server, remote evaluation, menu control pipe, package discovery and built-in update checker.
- The overlay supports 21 live canvases with a combined 68 MiB budget for their RGBA staging data. This fixes a display loss when a mod needs 19 artwork sheets plus two scene layers.

[How mod approvals work](docs/policy.md) · [Windows builds](https://github.com/thehillbeyondthisone/Grove/actions/workflows/windows.yml)

## Build

Use a clean Windows x64 workspace with Python 3.12, Git, PowerShell 7 and Visual Studio Build Tools. Install the x64 C++ tools, Windows SDK and C++ CMake tools with Ninja. Run these commands from the project root in PowerShell 7.

```powershell
$python = (Get-Command python.exe).Source
& $python -B -E -s ./test_policy.py
pwsh -NoProfile -File ./Fetch.ps1
pwsh -NoProfile -File ./Build.ps1 -Name player -Python $python
```

Check each command succeeds before continuing. Fetch downloads five [pinned inputs](inputs.json). The build verifies the VISE Git tree and [applies Grove's changes](harden.py) in a separate tree. It compares all eight export tables against the [reference digests](release/reference-exports.json) from VISE 1.1.0 and writes the player hashes to `evidence/player.json`.

## Test

Scan the outputs with your normal security tools before running them. The optional Defender helper uses the local Windows Defender PowerShell commands and event log.

```powershell
pwsh -NoProfile -File ./Scan-Player.ps1
& $python -B -E -s ./test_player.py
pwsh -NoProfile -File ./Canvas.ps1
& $python -B -E -s ./release.py
```

The player test checks accepted and rejected files with the example policy. The canvas test checks allocation, upload lengths, capacity and reuse without a GPU. The last command builds Setup and Grove Mods, stages the ZIP, and tests recovery with synthetic files. Tests create temporary approvals under unique test directories and leave your game installation alone. Local builds do not receive GitHub attestations.

## Compatibility

| Component | Target |
| --- | --- |
| Host | Windows x64, game build 1.0.2.1 |
| Interface | VISE 1.1.0, ABI 1.1 |
| Runtime | `xinput1_4.dll`, `vise_core.dll`, `ViceHook.dll` |
| Plugins | `vise-luau.asi`, `vise-menu.asi`, `vise-mnk.asi`, `vise-textures.asi`, `vise-vfs.asi` |

The 21-canvas change was tested in a separate custom build with Grand Katamari 0.14.9. This release starts with only the built-ins and example approved. See the [release checks](release/VERIFY.md) for the exact scope of testing.

## Credits

Grove is an independent project based on [VISE by letilav0](https://github.com/letilav0/VISE/tree/e447e6cd609ea392f3ad6ba88ffd07c0f780cb84). The [MIT license](LICENSE) retains the upstream notice. The build also uses Luau and Dear ImGui. Keep the notices with any local bundle.

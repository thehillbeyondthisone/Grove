<img src="assets/grove.svg" alt="Grove" width="252">

**A Windows x64 build of [VISE 1.1.0](https://github.com/letilav0/VISE) for iFruit Play.** Grove keeps the original filenames and checks plugins and scripts against hashes compiled into the player.

**[Download Grove 1.0.0 for Windows x64](https://github.com/thehillbeyondthisone/Grove/releases/download/v1.0.0/Grove-1.0.0-windows-x64.zip)** · [Verify the ZIP](release/SHA256SUMS.txt) · [Install and restore](docs/install.md)

Requires an existing original Windows VISE 1.1.0 installation. Extract the ZIP outside the game, run **Grove Setup.exe** and choose the folder containing **Launcher.exe**. Run Setup again to restore. No compiler, Python or administrator access is needed in a writable game folder.

**Mod compatibility** — The download allows the bundled plugins and one optional example script. Other VISE plugins and Luau scripts will be blocked. Keep your custom build if you use a different policy. Setup is unsigned and refuses to overwrite a custom runtime.

[Build](#build) · [Choose mods](docs/policy.md) · [Install and roll back](docs/install.md) · [Security limits](SECURITY.md)

## What changes

- The loader checks the names and SHA-256 hashes of the core and approved plugins. Luau checks source bytes before compilation, including imports and reloads.
- The player removes the Luau memory and typed interface calls. It disables the developer server, remote evaluation, menu control pipe, package discovery and built-in update checker.
- The overlay supports 21 live canvases with a combined 68 MiB budget for their RGBA staging data. This fixes a display loss when a mod needs 19 artwork sheets plus two scene layers.

You can build and test without a game. To allow additional mods, [review your files and build a local policy](docs/policy.md).

## Build

Use a clean Windows x64 workspace with Python 3.12, Git, PowerShell 7 and Visual Studio Build Tools. Install the x64 C++ tools, Windows SDK and C++ CMake tools with Ninja. Run these commands from the project root in PowerShell 7.

```powershell
$python = (Get-Command python.exe).Source
& $python -B -E -s ./test_policy.py
pwsh -NoProfile -File ./Fetch.ps1
pwsh -NoProfile -File ./Build.ps1 -Name win64 -Python $python
pwsh -NoProfile -File ./Build.ps1 -Name player -Python $python
```

Check each command succeeds before continuing. Fetch downloads five [pinned inputs](inputs.json). The build verifies the VISE Git tree, compiles a reference build, then [applies Grove's changes](harden.py) in a separate tree. It compares all eight export tables and writes the player hashes to `evidence/player.json`.

## Test

Scan the outputs with your normal security tools before running them. The optional Defender helper uses the local Windows Defender PowerShell commands and event log.

```powershell
pwsh -NoProfile -File ./Scan-Player.ps1
& $python -B -E -s ./test_player.py
pwsh -NoProfile -File ./Canvas.ps1
& $python -B -E -s ./bundle.py
```

The player test checks accepted and rejected files with the example policy. The canvas test checks allocation, upload lengths, capacity and reuse without a GPU. The last command stages a local folder containing eight modules, third-party notices and checksums. It leaves your installation alone.

## Compatibility

| Component | Target |
| --- | --- |
| Host | Windows x64, game build 1.0.2.1 |
| Interface | VISE 1.1.0, ABI 1.1 |
| Runtime | `xinput1_4.dll`, `vise_core.dll`, `ViceHook.dll` |
| Plugins | `vise-luau.asi`, `vise-menu.asi`, `vise-mnk.asi`, `vise-textures.asi`, `vise-vfs.asi` |

The 21-canvas change was tested in a separate custom build with Grand Katamari 0.14.9. The public download does not include that policy. See the [release checks](release/VERIFY.md) for the exact scope of testing.

## Credits

Grove is an independent project based on [VISE by letilav0](https://github.com/letilav0/VISE/tree/e447e6cd609ea392f3ad6ba88ffd07c0f780cb84). The [MIT license](LICENSE) retains the upstream notice. The build also uses Luau and Dear ImGui. Keep the notices with any local bundle.

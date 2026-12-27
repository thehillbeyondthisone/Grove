# Install and restore

**Grove 1.1.0** needs Windows x64, .NET Framework 4.8 and an existing iFruit Play installation with the original Windows VISE 1.1.0 files and profiles for game build 1.0.2.1. An already absent Luau plugin is supported.

**Upgrading from Grove 1.0** — Run the previous installer and confirm Restore first. Grove 1.1 refuses to overwrite an unknown runtime. Keep the previous backup. Managers with pinned module hashes need a separate profile review.

## Install the download

1. Close the game, launcher and mod manager. Keep a backup of your saves.
2. [Download the Windows ZIP](https://github.com/thehillbeyondthisone/Grove/releases/download/v1.1.0/Grove-1.1.0-windows-x64.zip), [verify its attestation](../release/VERIFY.md), then extract the entire ZIP outside the game.
3. Open **Grove Setup.exe**, choose the iFruit Play folder containing **Launcher.exe**, and confirm **Install**.

Setup verifies the current files and saves the originals in **Grove Backup 1.1.0** beside **bin**. It changes eight runtime paths. It leaves mods, saves, settings and manager profiles alone. Keep both the backup and the extracted ZIP. Never disable antivirus to install Grove.

## Choose mods

Run **Grove Mods.exe** from the extracted ZIP and select the installation. [Review individual files](policy.md) before you play. No additional mods are approved automatically.

## Roll back

Close the same apps. Open **Grove Setup.exe** again, select the same folder and confirm **Restore**. Setup clears your approvals for this installation, verifies the backup and restores the previous files, including any originally empty Luau slot. Leave quarantine alone. Restore any manager profile you changed manually.

After an interruption, reopen setup before playing. If you see a warning about an unknown or changed file, preserve that file and the backup separately. Check the hashes before proceeding. A launcher repair or update may replace the runtime.

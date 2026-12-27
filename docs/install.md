# Install and restore

**Grove 1.0.0** needs Windows x64, .NET Framework 4.8 and an existing iFruit Play installation with the original Windows VISE 1.1.0 files and profiles for game build 1.0.2.1. An already absent Luau plugin is supported.

The download blocks third-party VISE plugins and Luau scripts. It allows the bundled modules and the optional example only. Keep your custom build if you need a different policy. Managers with pinned module hashes need a separate profile review.

## Install the download

1. Close the game, launcher and mod manager. Keep a backup of your saves.
2. [Download the Windows ZIP](https://github.com/thehillbeyondthisone/Grove/releases/download/v1.0.0/Grove-1.0.0-windows-x64.zip), [check its SHA-256](../release/VERIFY.md), then extract the entire ZIP outside the game.
3. Open **Grove Setup.exe**, choose the iFruit Play folder containing **Launcher.exe**, and confirm **Install**.

Setup verifies the current files and saves the originals in **Grove Backup 1.0.0** beside **bin**. It changes eight runtime paths. It leaves mods, saves, settings and manager profiles alone. Keep both the backup and the extracted ZIP. Never disable antivirus to install Grove.

## Roll back

Close the same apps. Open **Grove Setup.exe** again, select the same folder and confirm **Restore**. Setup verifies the backup and restores the previous files, including any originally empty Luau slot. Leave quarantine alone. Restore any manager profile you changed manually.

After an interruption, reopen setup before playing. If you see a warning about an unknown or changed file, preserve that file and the backup separately. Check the hashes before proceeding. A launcher repair or update may replace the runtime.

## Manual switch for a custom source build

### Before you switch

1. Try the build in a separate copy first. Check the game build, ABI and [policy](policy.md).
2. Close the game, launcher and mod manager. Keep a backup of your saves.
3. Outside the game directory, back up the current files matching the eight paths in the bundle's `bin` folder. Record absent files and save a copy of the manager profile. Verify the backup hashes.

### Switch

1. Verify the staged files against `SHA256SUMS.txt`. Copy only the eight files from the bundle's `bin` into the corresponding locations under your host's `bin`. Keep the folder structure and original names.
2. If your manager pins file hashes, update only the corresponding entries for this build. Keep verification enabled.
3. Check the installed hashes again. Start the game and look for `Grove player 1.1.0 | SHA-256 policy active` in `bin/vise.log`. Check for rejected files before playing.

### Restore

Close all three applications. Check the installed files still match the Grove hashes. Preserve any unexpected changes separately before proceeding. Restore the earlier files and manager profile, then move any Grove files that were previously absent out of the game folder. Compare the result with your backup. Leave quarantined files in quarantine.

A launcher repair or update can replace local modules. Recheck the hashes before using an updated installation.

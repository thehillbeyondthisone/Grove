# Install and roll back

Grove replaces eight runtime files in a compatible Windows x64 VISE 1.1.0 setup. You need the existing host, profiles, configuration and mod dependencies. A manager that checks binary hashes will require the new hashes in its local profile.

## Before you switch

1. Try the build in a separate copy first. Check the game build, ABI and [policy](policy.md).
2. Close the game, launcher and mod manager. Keep a backup of your saves.
3. Outside the game directory, back up the current files matching the eight paths in the bundle's `bin` folder. Record absent files and save a copy of the manager profile. Verify the backup hashes.

## Switch

1. Verify the staged files against `SHA256SUMS.txt`. Copy only the eight files from the bundle's `bin` into the corresponding locations under your host's `bin`. Keep the folder structure and original names.
2. If your manager pins file hashes, update only the corresponding entries for this build. Keep verification enabled.
3. Check the installed hashes again. Start the game and look for `Grove player 1.1.0 | SHA-256 policy active` in `bin/vise.log`. Check for rejected files before playing.

## Restore

Close all three applications. Check the installed files still match the Grove hashes. Preserve any unexpected changes separately before proceeding. Restore the earlier files and manager profile, then move any Grove files that were previously absent out of the game folder. Compare the result with your backup. Leave quarantined files in quarantine.

A launcher repair or update can replace local modules. Recheck the hashes before using an updated installation.

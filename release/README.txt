GROVE  1.1.0  /  WINDOWS x64
https://github.com/thehillbeyondthisone/Grove

For iFruit Play with the original Windows VISE 1.1.0 runtime and game
build 1.0.2.1. Requires .NET Framework 4.8. If upgrading from Grove 1.0,
use its original Setup to restore VISE first. Managers with pinned hashes
need separate review. Keep your earlier installer and backup.

INSTALL
1. Close the game, launcher and mod manager. Back up saves as usual.
2. Extract the whole ZIP outside the game folder. Run Grove Setup.exe.
3. Select the iFruit Play folder containing Launcher.exe and confirm.

Setup checks eight files, saves the originals in Grove Backup 1.1.0
beside bin, and verifies the installed copies. It leaves settings, mods,
saves and manager profiles alone. Keep the backup and the extracted ZIP.
An already missing vise-luau.asi is supported. Leave quarantine alone.

APPROVE MODS
1. Close the game. Put ASIs in bin\plugins and Luau scripts in bin\scripts.
   Put required Luau libraries in bin\scripts\lib.
2. Run Grove Mods.exe from this ZIP and choose the same installation.
3. Check only the files you trust and click Approve checked. Confirm.

Changed files need approval again. Use Revoke checked to withdraw access.
Approvals are per Windows user and installation. Native plugins can run
code with your permissions. Approval does not isolate or scan a mod.

ROLL BACK
Close the same apps, run Grove Setup.exe again, select the same folder
and confirm Restore. This clears your approvals. The backup stays available.
If you changed manager pins separately, restore your previous profile too.

If setup was interrupted, run it again before playing. If it reports
a changed file, preserve that file separately and check the hashes.
Never overwrite an unexpected change or disable antivirus protection.

Windows binaries are unsigned. Verify the ZIP's GitHub attestation before
running. See release/VERIFY.md in the repository. SHA256SUMS.txt covers
the unpacked files. Hashes do not prove safety.

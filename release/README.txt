GROVE  1.0.0  /  WINDOWS x64
https://github.com/thehillbeyondthisone/Grove

For iFruit Play with the original Windows VISE 1.1.0 runtime and game
build 1.0.2.1. Keep your existing host and profiles. This release allows
the bundled plugins and the optional hello.luau example only. It blocks
other VISE plugins and Luau scripts. Keep a custom Grove build if you
need its mod policy. Managers with pinned hashes need separate review.

INSTALL
1. Close the game, launcher and mod manager. Back up saves as usual.
2. Extract the whole ZIP outside the game folder. Run Grove Setup.exe.
3. Select the iFruit Play folder containing Launcher.exe and confirm.

Setup checks eight files, saves the originals in Grove Backup 1.0.0
beside bin, and verifies the installed copies. It leaves settings, mods,
saves and manager profiles alone. Keep the backup and the extracted ZIP.
An already missing vise-luau.asi is supported. Leave quarantine alone.

ROLL BACK
Close the same apps, run Grove Setup.exe again, select the same folder
and confirm Restore. The backup stays available. If you changed manager
pins separately, restore your previous profile as well.

If setup was interrupted, run it again before playing. If it reports
a changed file, preserve that file separately and check the hashes.
Never overwrite an unexpected change or disable antivirus protection.

Unsigned. Compare the ZIP hash with the release page before running.
SHA256SUMS.txt covers the unpacked files. Hashes do not prove safety.

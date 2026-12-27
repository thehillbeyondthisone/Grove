# Approve a mod

Close the game, launcher and mod manager. Install Grove 1.1 first, then place files from a source you trust in these folders inside iFruit Play.

| File | Location |
| --- | --- |
| Native VISE plugin | `bin/plugins/Name.asi` |
| Luau script | `bin/scripts/Name.luau` |
| Imported Luau library | `bin/scripts/lib/Name.luau` |

1. Open **Grove Mods.exe** from the extracted download. Choose the iFruit Play folder containing **Launcher.exe**.
2. Select a row to inspect its SHA-256. Check each file you trust, including the libraries the script uses.
3. Click **Approve checked** and confirm. Start the game normally.

A checkbox selects a file for the next action. The **Status** column shows its current approval.

| Status | What to do |
| --- | --- |
| Blocked | Review before approving. |
| Approved | The file matches the recorded hash. |
| Changed | Review the update. The previous approval does not cover the new bytes. |
| Missing | Revoke the old approval if the file is no longer needed. |
| Unavailable | Check access and avoid links or junctions. |

**Revoke checked** removes the selected decisions and leaves files on disk. **Refresh** rescans the folders. Review changes with the game closed. A running mod cannot be unloaded by changing an approval.

## What the tool covers

Use filenames up to 200 characters with ASCII letters, digits, hyphens, underscores, spaces and dots. Use lowercase extensions. Start with a letter, digit, hyphen or underscore and avoid consecutive dots. Keep files directly in the folders shown above. Do not rename a library without updating its imports.

The bundled modules and example script have built-in hashes and stay out of the list. Local approvals cannot replace them. Only the current Windows user and installation folder are covered. Moving the game requires a new review. Setup clears your decisions for that path on installation and rollback.

Approval does not change the mod manager's enable switches or hash checks. It does not cover other loaders, runner DLLs or transitive dependencies. Scripts that depend on raw memory reads or typed interface calls remain incompatible. See [security limits](../SECURITY.md).

# Security limits

Grove checks specific loads made by its adapter, core and Luau plugin. Windows and the host still load code outside these checks. The first adapter, transitive dependencies, the host's own mods and other loaders remain part of the trust boundary.

- Grove stores decisions as 32-byte SHA-256 values under `HKEY_CURRENT_USER\Software\Grove\Approvals\v1`, scoped to the absolute host directory and relative file name. A process with your Windows privileges can change these values. Review only files you trust. Never import registry entries from a mod.
- Native plugins execute with the game's privileges. A hash cannot tell you whether a plugin is trustworthy.
- Approved scripts can call game natives. The public player removes the typed interface call and both raw memory readers, including the former script-specific exception. Scripts can still affect game state.
- The canvas limit covers live RGBA staging buffers. GPU memory, static atlases, the compatibility layer and retired resources are separate.
- The Windows programs lack Authenticode signatures. Check the release ZIP against its GitHub attestation. Keep antivirus enabled and [verify the ZIP](release/VERIFY.md) before running setup. A successful scan or a passing test does not establish that all code is safe. An attacker who can replace both the archive and its published checksum can defeat this comparison.
- Third-party mods can make network requests and update themselves independently. Grove does not provide network isolation.

For a bug report, include the build revision, compiler version and a minimal reproduction. Remove local paths, credentials, saves and private mod data. Use a private channel for sensitive reports.

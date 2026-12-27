# Security limits

Grove checks specific loads made by its adapter, core and Luau plugin. Windows and the host still load code outside these checks. The first adapter, transitive dependencies, the host's own mods and other loaders remain part of the trust boundary.

- Native plugins execute with the game's privileges. A hash cannot tell you whether a plugin is trustworthy.
- Approved scripts can call game natives. The typed interface call and raw string read are removed. One optional script named `@viral.luau` can read memory in multiples of eight bytes up to 1,024 bytes. Addresses are unrestricted. Its permitted libraries can use the same capability. The example policy omits this script.
- The canvas limit covers live RGBA staging buffers. GPU memory, static atlases, the compatibility layer and retired resources are separate.
- Local builds are unsigned. Keep antivirus enabled, inspect the source and verify your inputs. A successful scan or a passing test does not establish that all code is safe.
- Third-party mods can make network requests and update themselves independently. Grove does not provide network isolation.

For a bug report, include the build revision, compiler version and a minimal reproduction. Remove local paths, credentials, saves and private mod data. Use a private channel for sensitive reports.

# Verify Grove 1.0.0

Download [Grove-1.0.0-windows-x64.zip](https://github.com/thehillbeyondthisone/Grove/releases/download/v1.0.0/Grove-1.0.0-windows-x64.zip). In PowerShell, open the download directory and run

```powershell
(Get-FileHash -Algorithm SHA256 -LiteralPath .\Grove-1.0.0-windows-x64.zip).Hash
```

Compare every digit with [the recorded SHA-256](SHA256SUMS.txt). Stop if it differs. The [file inventory](FILES.txt) lists the expected contents after extraction, excluding the checksum list itself. The ZIP and program files are unsigned. These hashes check the bytes against the recorded build. They do not authenticate the publisher.

## Checks for this release

- Built from pinned inputs on Windows x64 with MSVC 14.29. The eight runtime export tables matched the reference build. The packaging step checked Control Flow Guard, ASLR and DEP flags.
- Five policy tests and thirteen file and script tests passed. The example checks that raw memory and typed interface access are absent. The offline canvas regression accepted the phone and keyboard layouts and rejected invalid uploads and excess allocations.
- The [installer tests](Test.cs) exercised two restore cycles with and without the Luau plugin. They also covered a locked file, a partial switch, modified backups, incompatible hosts, unknown files and a damaged extraction.
- The shipped setup code ran on isolated copies of the original seven files with Luau absent. It installed and restored the expected hashes. The ZIP and extracted directory each completed a Microsoft Defender scan with definitions 1.467.199.0 and no detection events.
- The public example-policy release was tested offline. No live gameplay or third-party mod compatibility claim is made for this ZIP.

## Inspect or rebuild

[Inputs](../inputs.json) records dependency URLs and hashes. [Upstream pins](upstream.json) records the original 1.1.0 Windows bundle files and profiles accepted by setup. [Setup.cs](Setup.cs) uses those hashes and the player hashes embedded at packaging time. It has no network operations, updater or elevation request.

Follow the [build and test instructions](../README.md#build) with the example policy. Then run `python -B -E -s release.py` on Windows with .NET Framework 4.8. The script compiles setup, creates a local ZIP and tests a disposable extraction. Only publish after the command succeeds and you verify and scan the result. Compiler versions, timestamps and packaging metadata can change the bytes.

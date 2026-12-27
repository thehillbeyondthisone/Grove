# Verify Grove 1.1.0

Download **Grove-1.1.0-windows-x64.zip** and **SHA256SUMS.txt** from the [release](https://github.com/thehillbeyondthisone/Grove/releases/tag/v1.1.0). Verify the ZIP before running either program.

## Verify the build

Use a recent [GitHub CLI](https://cli.github.com/manual/gh_attestation_verify) from the download directory. Sign in to the CLI if prompted.

```powershell
gh attestation verify Grove-1.1.0-windows-x64.zip --repo thehillbeyondthisone/Grove --signer-workflow thehillbeyondthisone/Grove/.github/workflows/windows.yml --source-ref refs/tags/v1.1.0 --deny-self-hosted-runners
```

Expect successful verification for the Grove repository, Windows workflow and release tag. If verification fails, stop. Compare the source commit with the release tag. For a specific reviewed commit, add `--source-digest` and the full commit ID.

## Check for download errors

```powershell
(Get-FileHash -Algorithm SHA256 -LiteralPath .\Grove-1.1.0-windows-x64.zip).Hash
```

Match every digit with the separate checksum file. The checksum list inside the ZIP covers individual files. A matching checksum alone cannot prove where the software came from.

## Build process

The [workflow](../.github/workflows/windows.yml) builds on a GitHub-hosted Windows runner with read-only repository access. It checks pinned archives, the upstream Git tree, the eight export tables and binary protection flags. It tests script and plugin approvals, canvas limits and installer recovery. It uploads the ZIP and checksum without running any release job for pull requests.

A separate Linux job downloads the artifacts without checking out or executing the packaged code, verifies the checksum, issues a [GitHub provenance attestation](https://docs.github.com/en/actions/concepts/security/artifact-attestations), and verifies the workflow, ref and commit. The release job independently verifies the tag build before publishing the same ZIP.

Attestations establish provenance. They do not guarantee safety, provide Windows Authenticode signatures, or make compiler output byte-for-byte reproducible. Keep antivirus enabled. The public build is tested offline.

## Source review

[Inputs](../inputs.json) lists the pinned downloads. [Upstream hashes](upstream.json) identify the original VISE 1.1.0 installation. [Setup](Setup.cs) embeds these and the new runtime hashes during packaging. [Grove Mods](Mods.cs) handles decisions. Neither program requests elevation or downloads code.

For an independent export check, build with `-Name win64` before `-Name player`. The build compares against that local reference as well as the recorded per-module SHA-256 of the compact JSON array of ordinal and symbol strings in `compare.py`. Historical 1.0.0 checksums remain in the [1.0.0 tag](https://github.com/thehillbeyondthisone/Grove/tree/v1.0.0/release).

# IVHS Release Trust — Builder-UPT

Builder-UPT is the shared release-trust implementation for the Ivan-VHS repository portfolio.

## What it does

When a GitHub Release is published (or selected manually), the reusable workflow:

1. Downloads the release assets from the calling repository.
2. Detects loose Windows PE release assets: \`.exe\`, \`.dll\`, \`.msi\`, \`.msix\`, and \`.sys\`.
3. When Azure Artifact Signing is configured, signs those files with Authenticode using GitHub OIDC and a timestamp, then verifies every signature with PowerShell.
4. Creates \`RELEASE-TRUST.json\` and \`SHA256SUMS.txt\`.
5. Creates a GitHub artifact attestation for the release-verification statement and asset set.
6. Replaces the corresponding release assets with the signed binaries and evidence files.

The reusable workflow is at \`.github/workflows/reusable-release-trust.yml\`. Other portfolio repositories call it from their own \`.github/workflows/release-trust.yml\`.

## Required one-time configuration per repository

Create a GitHub Actions environment named \`release-signing\` in each repository that distributes Windows binaries.

Add these **environment secrets**:

- \`AZURE_CLIENT_ID\`
- \`AZURE_TENANT_ID\`
- \`AZURE_SUBSCRIPTION_ID\`

Add these **environment variables**:

- \`ARTIFACT_SIGNING_ENDPOINT\` — regional endpoint of the Azure Artifact Signing account.
- \`ARTIFACT_SIGNING_ACCOUNT\` — signing account name.
- \`ARTIFACT_SIGNING_PROFILE\` — certificate profile name.

Configure an Entra ID federated credential for GitHub Actions:

- Issuer: \`https://token.actions.githubusercontent.com\`
- Subject: \`repo:Ivan-VHS/REPOSITORY:environment:release-signing\` (replace \`REPOSITORY\` with the exact repository name)
- Audience: \`api://AzureADTokenExchange\`

Grant the federated identity the **Artifact Signing Certificate Profile Signer** role for the intended certificate profile. Complete Microsoft's publisher identity validation and Artifact Signing resource setup before expecting signatures.

Do not put PFX files, private keys, client secrets, or signing credentials in the repository. Use GitHub environment secrets and OIDC.

## Important behavior

- Without all required Azure settings, the workflow does **not** sign files. It still emits checksums and a GitHub attestation, and records that Authenticode signing was not configured.
- The workflow signs PE files uploaded as direct release assets. It does not rewrite executables buried inside ZIP or other archives. Those executables must be signed in the build job **before** the archive is created.
- GitHub artifact attestations prove the identity of the repository/workflow and bind the published files to the verification statement. They are not a Microsoft Defender allowlist and do not turn an unverified file into a safe file.
- Authenticode signatures identify the publisher and protect file integrity. They do not disable antivirus scanning or guarantee that SmartScreen will show no warning. SmartScreen reputation is earned over time.
- Never add Defender exclusions, weaken SmartScreen, or ask users to disable security controls to make a release install.

## False-positive handling

For a file that is genuinely clean but incorrectly detected:

1. Preserve the exact detected file and its SHA-256 hash.
2. Record the detection name, Defender engine/signature version, Windows version, release tag, and workflow run.
3. Submit the file as an incorrectly detected developer submission through the [Microsoft Security Intelligence submission portal](https://www.microsoft.com/en-us/wdsi/filesubmission).
4. Do not modify the file after submission; a changed binary has a different hash and may need a new review.

Other antivirus vendors have their own false-positive submission processes. Submit only the exact affected release binary and its provenance; do not request blanket exclusions.

## Verification commands

On Windows PowerShell:

\`\`\`powershell
Get-AuthenticodeSignature .\\YourApp.exe | Format-List Status, StatusMessage, SignerCertificate
Get-FileHash .\\YourApp.exe -Algorithm SHA256
\`\`\`

With GitHub CLI:

\`\`\`powershell
gh attestation verify .\\YourApp.exe -R Ivan-VHS/REPOSITORY
\`\`\`

Replace \`REPOSITORY\` and the filename with the project and exact release asset. GitHub CLI attestation verification is only available after the release attestation has been created.

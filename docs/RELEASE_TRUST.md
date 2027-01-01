# Windows release trust

Builder-UPT treats release trust as verifiable evidence, not as an antivirus bypass. The Windows release pipeline supports two independent controls:

1. **Authenticode publisher signature** — Windows can identify the publisher and validate that a signed executable has not changed since signing.
2. **GitHub artifact provenance** — GitHub creates a signed attestation that links each released executable to this repository, the workflow, and the exact source revision.
3. **SHA-256 inventory** — the release checksum file detects accidental or malicious changes after publication.

These controls do not disable SmartScreen, Microsoft Defender, or third-party antivirus scanning. A valid signature does not guarantee that a newly published file will have established SmartScreen reputation. Reputation accumulates from consistent publisher identity, clean behavior, and real download history. Microsoft Store distribution is the most reliable route for eliminating SmartScreen download prompts for Store-installed apps.

## Configure a publisher certificate

Obtain a genuine code-signing certificate from a trusted certificate authority or use Microsoft's Artifact Signing service. The certificate must be valid for code signing and its public certificate chain must be trusted by Windows. A self-signed certificate is not a public trust solution.

For the PFX-based GitHub Actions path, create these repository Actions secrets:

- `WINDOWS_SIGNING_CERT_BASE64` — the Base64 encoding of the PFX file that contains the code-signing certificate and private key.
- `WINDOWS_SIGNING_CERT_PASSWORD` — the PFX password.

Optional repository Actions variable:

- `WINDOWS_SIGNING_TIMESTAMP_URL` — RFC 3161 timestamp service URL. The default is `http://timestamp.digicert.com`.

Generate the Base64 value locally in PowerShell:

```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes(".\publisher.pfx"))
```

Paste the output into GitHub repository **Settings → Secrets and variables → Actions**. Never commit the PFX, its password, or a private key to Git. Use the same validated publisher identity consistently for the Windows products that share one publisher identity. Prefer a protected GitHub Environment with required reviewers for production signing.

The script `.github/scripts/sign_windows_artifacts.ps1` runs only on Windows release runners. It writes the PFX to a temporary file outside the checkout, checks the certificate validity period and Code Signing EKU, imports the identity into the temporary current-user certificate store, signs the supplied PE files with SHA-256 and an RFC 3161 timestamp, verifies the result with SignTool and Windows Authenticode APIs, then removes the temporary certificate and PFX. The PFX password is not passed to SignTool. If the two secrets are not configured, signing is explicitly reported as skipped; the release remains unsigned and must not be described as signed.

## Verify a downloaded release

Check the checksum first:

```powershell
Get-FileHash .\Builder-UPT.exe -Algorithm SHA256
```

Check the publisher signature:

```powershell
Get-AuthenticodeSignature .\Builder-UPT.exe | Format-List Status, StatusMessage, SignerCertificate
```

Verify GitHub provenance with the GitHub CLI:

```powershell
gh attestation verify .\Builder-UPT.exe -R Ivan-VHS/Builder-UPT
```

A valid attestation confirms the claimed build origin; it is not a malware verdict or a guarantee that the program is safe. Review the source, release, publisher, checksum, and attestation together.

## SmartScreen and antivirus expectations

- SmartScreen evaluates publisher reputation and file-hash reputation. New or uncommon files can still show a warning after signing.
- Keep one consistent, trusted signing identity for subsequent releases; do not modify an executable after signing.
- Do not sign software that exhibits malicious or potentially unwanted behavior.
- Antivirus products continue to inspect files according to their own engines, cloud services, and policies. A software publisher cannot legitimately force every vendor to whitelist a binary.
- For a suspected false positive, submit the exact file and its SHA-256 hash to the relevant vendor's official false-positive review channel. Do not disable endpoint protection for users.

See Microsoft's [SmartScreen reputation guidance](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation) and GitHub's [artifact attestation documentation](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations).

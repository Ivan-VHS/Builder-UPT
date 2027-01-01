# Security Policy

## Supported versions
Security fixes are applied to the current maintained branch. Older releases may not receive fixes; include the affected version or commit in every report.

## Reporting a vulnerability
Please do **not** disclose exploitable details in a public Issue or Pull Request.

Use GitHub's **Report a vulnerability** / private Security Advisory flow for this repository when available. If that option is unavailable, contact the repository owner through the contact methods on https://github.com/Ivan-VHS. Include a concise impact description, affected versions, reproduction steps, and suggested mitigation. Do not attach real secrets, private keys, or third-party personal data.

## Security-sensitive areas
Changes to command execution, environment handling, path resolution, archive extraction, manifest parsing, caches, and secret filtering require regression tests for the relevant trust boundary.

Reports are triaged as promptly as practical. No response or remediation timeframe is guaranteed; please allow maintainers to investigate before public disclosure.

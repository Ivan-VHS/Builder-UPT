# Support

This document describes how to get help with Builder-UPT.

## Before opening a request
1. Read the README and relevant documents under `docs/` (when present).
2. Search existing GitHub issues for the same problem.
3. Record the version or commit, operating system, toolchain versions, and smallest reproducible example.

## Where to ask
- **Bug reports:** open a GitHub Issue with exact steps, expected and actual behavior, and relevant logs.
- **Feature proposals:** describe the user problem, desired outcome, compatibility impact, and acceptance criteria.
- **Usage questions:** open a focused question issue and include what you already tried.
- **Security vulnerabilities:** do not use a public Issue; follow [SECURITY.md](SECURITY.md).

## Local verification
Run `python -m compileall -q builder_upt desktop tests`, `pytest -q`, and `builder-upt --version`.

Support is maintainer-led. Response times are not guaranteed, and a report does not imply a commitment to implement a feature or provide paid support.

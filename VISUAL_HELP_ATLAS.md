# Builder-UPT — Visual Help Atlas

> A compact guide to project discovery, build planning, reviewed execution, evidence receipts, and portable packaging.

## At a glance

Builder-UPT is a local Python build orchestrator with a native desktop workbench and CLI. It discovers supported toolchains, validates a declarative dependency graph, asks for explicit execution approval, records receipts, verifies artifacts by SHA-256, and creates portable ZIP packages.

## Build pipeline

![Builder-UPT controlled build pipeline diagram](BUILDER_UPT_PIPELINE.svg)

This is an architecture diagram, not a screenshot of the running application.

```mermaid
flowchart LR
  A[Project directory] --> B[Discovery and toolchain inventory]
  B --> C[Manifest and dependency graph]
  C --> D[Plan review]
  D --> E[Explicit approval]
  E --> F[Bounded command execution]
  F --> G[Receipt and SHA-256 checks]
  G --> H[Portable package]
```

## Quick help

```sh
builder-upt inspect ./path/to/project
builder-upt plan ./path/to/project
builder-upt doctor
```

Run `builder-upt` (or `python -m builder_upt`) to open the desktop workbench. Start with [README](README.md), then use the example manifest and the guides under [docs/](docs/) to understand supported project types and execution policy.

## Visual asset status

No committed product screenshot or project hero image was found in the repository root during this pass. The Mermaid pipeline above is an architecture aid, not a UI screenshot. Add a screenshot only from a real running build and include its build/version context.

## Useful links

[README](README.md) · [Documentation](docs/) · [Examples](examples/) · [Design review](DESIGN_REVIEW.md) · [Support](SUPPORT.md)
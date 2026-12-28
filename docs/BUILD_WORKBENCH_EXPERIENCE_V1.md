# Builder-UPT — Build Workbench Experience v1

**Status:** experience specification / proposed desktop and CLI interaction behavior.  
**Scope:** project discovery, manifest review, deterministic planning, local build execution, output verification and portable packaging.  
**Revision:** 2026-12-28.  
**Authority:** complements docs/ARCHITECTURE.md, the manifest contract, executor safety rules and release checklist. Builder-UPT remains an orchestrator, not a compiler.

## 1. Product translation

The Noir Player manifesto becomes a **project-first build workbench**. The equivalent of the dominant video surface is the current project and its build plan. The user must see what will run, why it will run, what it may change and what evidence will prove the result.

Compactness must not hide commands or security implications. A plan is easy to scan, but every executable step remains inspectable before confirmation.

## 2. Workspace anatomy

| Region | Responsibility | Visibility rule |
|---|---|---|
| Project header | Project path, detected type, target and manifest maturity | Always visible; long paths wrap or reveal on demand |
| Pipeline strip | Inspect → Plan → Review → Build → Verify → Package | Shows current stage and completed evidence, not decorative progress |
| Step graph | Dependencies, toolchain and per-step state | Primary planning surface; selected step opens details |
| Execution console | Bounded output, exit code, duration and cancellation | Appears during build and remains available in the receipt |
| Artifact inspector | Expected outputs, path, size and SHA-256 | Required before declaring verification complete |
| Safety summary | Shell policy, confirmation, timeout and output destination | Visible before the build action, not buried in settings |

Use the selected project as the anchor across every view. Switching between plan, log and artifacts must not lose the selected target or scroll position.

## 3. Contextual behavior

- **Inspect:** show detected project markers, discovered toolchains and unresolved assumptions. Do not execute build commands.
- **Plan:** show topological step order, dependencies, toolchain, exact argument vector, timeout and expected outputs.
- **Review:** expand the selected command as individual arguments, not a reconstructed shell command. Identify any placeholder interpolation.
- **Build:** require explicit confirmation. Show the current step, elapsed time and bounded log output; provide cancellation only when the executor can honor it.
- **Verify:** compare declared expected files with actual path, size and SHA-256 evidence. A successful process exit alone is not artifact verification.
- **Package:** show included/excluded files, manifest summary and archive destination before writing the archive.
- **Failure:** preserve the receipt and exact failing step; allow a safe retry from a fresh plan rather than silently replaying commands.

## 4. Build lifecycle vocabulary

| State | Meaning |
|---|---|
| **Detected** | Project marker or toolchain was found |
| **Needs review** | A manifest value or command requires user attention |
| **Plan valid** | Dependency graph and manifest checks passed |
| **Ready for confirmation** | The user can review and explicitly authorize local execution |
| **Running** | A declared command is executing |
| **Succeeded** | The process exited successfully |
| **Failed / Timed out / Cancelled** | The process did not complete successfully |
| **Artifacts verified** | Declared outputs exist and match the receipt checks |
| **Package created** | Archive and package manifest were written |
| **Package verified** | Archive contents and checksums passed the applicable checks |

Do not merge “Succeeded” with “Artifacts verified”. Do not show “Release ready” unless the release checklist and target-platform evidence support it.

## 5. Visual language

- Keep the native Tk workbench; no HTML/CSS frontend is implied by this specification.
- Prioritize clear hierarchy, compact data tables and stable alignment for IDs, versions, durations and hashes.
- Use a restrained neutral work surface and existing application tokens. A strong accent marks the current stage or primary action only.
- Render command arguments and paths in a readable monospaced style with copy support.
- Distinguish plan data, user confirmation, process execution and artifact evidence as separate visual layers.
- Use color plus text/icon for status. Avoid ambient glow, animated backgrounds or fake live telemetry.

## 6. Safety and feedback contract

- Opening a project, inspecting it and creating a plan must not run project commands.
- Execution remains local, opt-in and explicit. Keep shell blocked by default and pass argument arrays to the executor.
- Show the exact command, working directory, output directory and timeout before confirmation.
- Keep build output outside the source tree as defined by the current architecture.
- Never imply that Builder-UPT has downloaded dependencies, signed artifacts, published releases or produced platform packages unless that integration exists and has been verified.
- Preserve the receipt after failure, cancellation and timeout.
- Distinguish missing output, hash mismatch, unreadable output and successful verification.

## 7. Microcopy

| Situation | Preferred text |
|---|---|
| No project | “Select a project folder to inspect its build system.” |
| Detection complete | “Project detected. No build command has been run.” |
| Plan valid | “Build plan is valid. Review commands before execution.” |
| Confirmation | “Run these local commands in the selected project environment?” |
| Build running | “Step {step_id} is running · timeout {seconds}s.” |
| Process succeeded | “Command succeeded. Expected artifacts still need verification.” |
| Artifact missing | “Verification failed: expected output was not found at {path}.” |
| Package ready | “Archive created. Review the file manifest before distribution.” |
| Toolchain missing | “Required toolchain not found. Install or select it before building.” |

## 8. Acceptance checklist

- [ ] The project and current pipeline stage are visible without searching.
- [ ] Plan, execution, verification and packaging are separate stages.
- [ ] Every step exposes dependency, toolchain, argv and timeout.
- [ ] No build command runs during inspection or planning.
- [ ] Explicit confirmation is required before execution.
- [ ] Console output is bounded and a structured receipt survives failure.
- [ ] Expected artifact path and hash are shown before verification is declared complete.
- [ ] Narrow windows, high DPI, keyboard focus and long file paths are tested.
- [ ] The native Tk application remains the supported desktop frontend.

**Implementation rule:** the UI can report only what the manifest, executor and artifact verifier actually establish. A polished workbench must never turn an unverified build into a successful release claim.

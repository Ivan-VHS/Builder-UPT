# Ivan-VHS / Builder-UPT Design Profile

**Product:** Local build and release orchestration workbench.  
**Role:** Discover, inspect, plan, approve, execute, verify and package.

## Portfolio binding

The product-specific authoring and interface profile is recorded in [ivan-vhs-project-profile.v1.json](ivan-vhs-project-profile.v1.json). It binds the shared Ivan-VHS grammar to the Python CLI/Tk workbench and its versioned manifest, planner, executor and receipt contracts.

Use [Sovereign tokens](sovereign/sovereign.tokens.json) as the visual source. Keep planning and execution distinct: direct argv only, explicit approval after plan review, bounded timeouts, and receipts for outputs. SHA-256 proves file integrity, not publisher identity.

Native controls must expose plan maturity and approval state. This profile does not grant additional execution permissions.


## Summary

<!-- What changed and why? -->

## Change type
- [ ] Bug fix
- [ ] Feature
- [ ] Refactor / maintenance
- [ ] Documentation
- [ ] Build / release / CI

## Verification
- [ ] `python -m compileall -q builder_upt desktop tests`
- [ ] `pytest -q`
- [ ] `builder-upt --version`
- [ ] Relevant build/package or GUI smoke test completed

## Safety and compatibility
- [ ] Command execution remains explicit and shell mode is not silently enabled.
- [ ] File paths, archive entries, and generated outputs are validated.
- [ ] No secrets, credentials, or private user data were added.
- [ ] Documentation and changelog were updated where needed.

## Reviewer notes
<!-- Risks, limitations, screenshots, migration notes, or follow-up work. -->

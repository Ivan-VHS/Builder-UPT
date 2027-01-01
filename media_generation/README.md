# Builder-UPT: media pipeline reproducibility

This integration gives the build/release orchestrator a common project contract for image, GIF, video and audio assets.

## Validate and plan

```bash
python media_generation/prompt_builder.py --modality image --brief "Describe an application visual asset"
python media_generation/prompt_builder.py --modality gif --brief "Describe a short animation"
python media_generation/prompt_builder.py --modality video --brief "Describe shot sequence and delivery"
python media_generation/prompt_builder.py --modality audio --brief "Describe the instrumental or sound asset"
python media_generation/quality_gate.py
python -m unittest discover -s tests -p 'test_media_generation*.py' -v
```

## Build/release integration contract

Treat media rendering as a reviewed external build step: lock inputs, declare provider/toolchain version, validate job arguments, bound execution time, preserve per-step receipts, inspect the output with ffprobe where applicable and verify SHA-256 before packaging. Do not package private prompt inputs or provider secrets by default.

GPT Image 2.6 can supply images and GIFs through the image API. Sora Web/App and API were discontinued in 2026; video requires a separate configured renderer. ChatGPT Work sound generation is interactive and not a public API. These boundaries must remain explicit in the toolchain inventory.

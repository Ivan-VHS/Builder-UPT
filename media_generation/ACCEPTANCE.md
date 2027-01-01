# Media build/release acceptance — Builder-UPT

- [ ] Provider/toolchain and version are explicit; local profile validation does not need external credentials.
- [ ] Every job has bounded inputs, arguments, timeout, output path and execution receipt.
- [ ] Rendered media actually exists and passes metadata checks before packaging.
- [ ] Source and output SHA-256 values are retained; manifest path traversal is rejected.
- [ ] Secrets and private prompts are excluded from logs and portable packages.
- [ ] Video and audio are inspected with FFmpeg/ffprobe; image/GIF dimensions and frame timing are checked.
- [ ] Build success is not confused with subjective asset approval; human review is a separate gate.

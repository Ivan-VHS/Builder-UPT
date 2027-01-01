# Potreby voice-bank package plan

This Builder-UPT plan describes how the separate binary voice archive becomes an application resource. It does not run pitch shifting as part of the game build.

## Ordered stages

1. Verify the supplied archive SHA-256 against the release handoff.
2. Inspect ZIP members and reject absolute paths, parent traversal, links and unexpected file types.
3. Extract at the repository root so the canonical v0.4.0 resource directory receives the lines folder and manifest.
4. Validate the two phrase-bank counts and the declared 48 kHz stereo format.
5. Configure and build Potreby for the target host.
6. Confirm CMake copied the voice assets beside the executable under assets/audio/voices.
7. Package the release and record the source commit, archive hash and package hash.

The pack is optional at runtime. A missing pack or ffplay must not prevent the base game from launching; release validation should still report the missing asset as a packaging warning.

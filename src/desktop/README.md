# Builder-UPT Native Project Foundry

A local desktop frontend for inspecting and building CMake and Cargo projects.

## Run

```sh
python desktop/builder_upt.py
```

## Build behavior

The app asks before starting a build. It places generated build directories in the user's cache directory rather than inside the selected source tree. The initial profile supports CMake and Cargo projects and reports which local toolchains are available.
# MasterType V5

[简体中文](README.zh-CN.md)

Portable offline voice typing for Windows, designed for AI research, coding, and fast text capture.

## Overview

MasterType V5 is a client/server offline speech input tool for Windows.

Key goals:

- low-latency local dictation
- portable deployment on another Windows PC
- mixed recognition path with `Qwen-ASR` preferred and `Fun-ASR-Nano CPU` fallback
- customizable hotwords, regex rules, and clipboard behavior

## Release Notes

This release package:

- includes the portable runtime and launch scripts
- does not include speech model files
- keeps a generic AI-research-oriented hotword set
- removes obvious personal and donation-related content

## Models

Model files are not bundled.

You can choose one of the following approaches:

1. Download compatible packaged model files from the upstream model release page used by this project:
   `https://github.com/HaujetZhao/CapsWriter-Offline/releases/tag/models`
2. Check the official upstream model projects and prepare/convert the required files yourself:
   `https://github.com/alibaba-damo-academy/FunASR`
   `https://github.com/QwenLM/Qwen3-ASR`

After downloading, place the files under the local `models/` directory. See [models/README.txt](models/README.txt).

## Features

- click `Scroll Lock` once to start recording, click again to finish
- clipboard paste mode and direct typing mode
- portable tray startup and silent startup scripts
- AI-research-oriented default hotwords and correction rules
- optional LLM roles with blank API keys by default
- file transcription support for subtitles, text, and JSON

## Portable Deployment

Recommended steps on another Windows PC:

1. Install Microsoft VC++ runtime if missing.
2. Extract the release zip anywhere.
3. Download model files separately into `models/`.
4. Run `start_server.exe`.
5. Run `start_client.exe`.
6. Optionally run `install_startup.vbs` for startup integration.

## Files Worth Editing

- `config_client.py`: hotkeys, paste mode, clipboard restore logic
- `config_server.py`: preferred model and fallback thresholds
- `hot.txt`: strong replacement hotwords
- `hot-rule.txt`: regex replacements
- `hot-server.txt`: soft context hotwords for Fun-ASR

## LLM Roles

The `LLM/` folder is included as examples only.

- API keys are blank by default
- you can keep them disabled safely
- if enabled, review each role file before use

## Third-Party and Licensing

This release is based on multiple upstream open/public projects and bundled Python runtime dependencies.

Special thanks to the upstream work that made this portable package practical:

- `CapsWriter-Offline` for the overall offline voice typing workflow, code organization ideas, and model packaging conventions
- `FunASR` for the fallback ASR path and related runtime integration
- `Sherpa-ONNX` for offline speech runtime components used in the packaged environment
- `Qwen3-ASR` for the preferred recognition path and related integration work

Review [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) before public redistribution.

If you redistribute or fork this repository publicly, keep that notice file with the package and preserve attribution to the upstream projects listed there.

## Support

This package is intended to be practical and hackable rather than fully installer-driven.

If you want a cleaner public repository, add:

- screenshots
- a short demo GIF
- packaged release zip assets
- a changelog for future versions

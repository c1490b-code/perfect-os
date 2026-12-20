# PERFECT AI — Local AI Android Assistant

**Publisher:** CTHB / PERFECT-OS  
**Product:** PERFECT AI  
**Category:** Artificial Intelligence, Android Software, Device Assistant  
**Release:** Developer Beta 0.1.0  
**Availability:** Public project information and release access

PERFECT AI is a local AI assistant project designed for Android devices
using Termux, Python, llama.cpp and compatible on-device language models.

## Features

- Local AI conversation using compatible GGUF models.
- Android companion interface.
- Persistent local SQLite memory.
- Optional speech-to-text and text-to-speech.
- Approved Android app and website launching.
- Local database integration.
- PERFECT-OS integration.

## Requirements

- Android device.
- Termux and Python 3.
- Compatible llama.cpp installation.
- Compatible local GGUF model.
- Termux:API for optional voice and notification features.

## Installation

The project is developed for the PERFECT-OS environment.

Assistant source files:
`AI/PERFECT-ASSISTANT/assistant.py`
`AI/PERFECT-ASSISTANT/companion.py`

Run the companion with:

```bash
python AI/PERFECT-ASSISTANT/companion.py
```

## Important

This is a developer beta, not a certified commercial production release.
The customer must provide a compatible model. Model weights are not included.
Device features depend on Android permissions and Termux:API availability.

Do not expose the local assistant service to public networks without
authentication and security hardening.

## Commercial enquiries

Product publisher: CTHB / PERFECT-OS.

This public page describes the product. It does not itself process payments
or represent that a paid checkout is active.

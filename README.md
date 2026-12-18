# PERFECT OS

PERFECT OS is the company and technology ecosystem for
operating systems, phones, tablets, computers, AI, applications,
developer platforms and connected devices.

## Main areas

- `company/` — company identity and product divisions
- `devices/` — shared device architecture and device profiles
- `hardware/` — hardware compatibility and target matrix
- `desktop/` — computer and desktop platform
- `computers/` — computer product family
- `lux/` — shared intelligence layer and integrations
- `ai/` — AI and model components
- `autonomy/` — autonomy services and policy
- `android/` — Android integration
- `linux/` — Linux platform work
- `runtime/` — shared runtime components
- `x11/` — graphical Linux environment

## First mobile reference

Google Pixel 11, using the known Android 17 / ARM64 Termux
development environment. Native PERFECT OS boot and drivers
remain separate validation projects.

See `company/COMPANY.md` and `docs/platform/ECOSYSTEM.md`.

## PERFECT-OS 2.0

Version: 2.0.0

### Genomics integration

- `INTEGRATIONS/HG002-CASE-STUDY/` — HG002 genomic
  comparison and visualization module.
- Native Android ARM64 / Termux runtime.
- IGV.js viewer on local port 8771.
- SAMtools, BCFtools and HTSlib toolchain.
- GIAB truth, benchmark, PacBio HiFi and NovaSeq tracks.

Launch:

    ~/PERFECT-OS/bin/hg002 viewer

Check:

    ~/PERFECT-OS/bin/hg002 status

Module registry:

    MASTER-REGISTRY/modules.json

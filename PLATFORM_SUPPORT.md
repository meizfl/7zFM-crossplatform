# Platform / architecture evidence — 2026-11-28

No configuration has full TASK.md functional/visual/theme/architecture parity.

| OS / architecture | Tier / word / endian | Build / link | Runtime / functional evidence | Status |
|---|---|---|---|---|
| Linux glibc x86_64 | 1 / 64 / LE | Current build/link passed | Native SDL dummy: 24/24 groups passed (57.47 s), including marquee subset Copy, Ctrl/Shift focus, Escape restore and context-menu operations, including Unicode input/clipboard/Delete; user Wayland still needs broader checks | RUNTIME VERIFIED (partial functions only) |
| Windows x86_64 | 1 / 64 / LE | MinGW cross-build of 7zFM.exe, 7zG.exe, 7z.dll previously passed | Not run as port; original reference EXE separately run under headless Wine | BUILD VERIFIED, **not conformant**: GUI still Win32, not shared SDL3/Cairo |
| Linux glibc AArch64 | 1 / 64 / LE | Not attempted | No native hardware/target SDL/Cairo test environment | NOT TESTED |
| Linux musl x86_64 / AArch64 | 1 / 64 / LE | Not attempted | No musl dependency/toolchain environment | NOT TESTED |
| macOS x86_64 / AArch64 | 1 / 64 / LE | Not attempted | No macOS runtime; adapters exist but are not evidence | NOT TESTED |
| FreeBSD / OpenBSD / NetBSD / DragonFly, x86_64 / AArch64 | 1 / 64 / LE | Not attempted; CMake/system adapters currently exclude or assume Linux | No target environment | NOT TESTED; known source/build gaps |
| x86 / ARM32 / RV32 and other 32-bit | 2 / 32 / target dependent | Not attempted | No target dependencies/runtime configured | NOT TESTED; current bridge assumes 64-bit pointers |
| RV64 / MIPS / PPC / s390x / SPARC / LoongArch / E2K / other CPUs | 2 / target dependent | Not attempted | No configured target runtime | NOT TESTED; current Windows-IR frontend is a known portability obstacle |
| Big Endian / strict alignment | 2 / target dependent | Not attempted | No target test | NOT TESTED; current native-memory byte access and casts are unsafe |

Do not read NOT TESTED as inherently unsupported. Current architectural gaps
must be fixed rather than converted into an allowed-architecture whitelist.

## Measured host toolchain

Native host: Linux x86_64, 64 bit, little endian, glibc 2.44.
Clang 23.1.5; CMake 4.5.1; Python 3.14.10.
pkg-config versions: SDL3 3.4.20; Cairo 1.18.6; FreeType package 26.7.20.
MinGW-w64 headers/resource tools feed the current IR pipeline. This requirement
and x86_64/aarch64 triple selection violate the final compiler/ABI goals.

## Current reproducible commands (not final architecture)

```
cmake -S . -B build/linux -DZ7_GUI_JOBS=4
cmake --build build/linux -j4
ctest --test-dir build/linux --output-on-failure
python3 tools/audit_win32.py --build build/linux/native --output build/linux/win32-audit.json
```

Use fail-fast sequences. Do not test an old binary after a failed build.
Native test profiles/data are isolated. Real file-picker tests additionally
require a private compositor; SDL dummy tests must stub chooser responses.

Reference: user-provided stock 7zFM.exe, previously measured under a private
headless gamescope/Wine session (no desktop windows). Historical measured
client+menu 1091×629 at 96 DPI. Current reference screenshot artifact is no
longer in /tmp, so re-capture and record exact theme/font/version before new
visual claims. Do not run Wine on the user's real display.

## Architectural work required

Replace register/stack transport, hardcoded layout offsets and retargeted
Windows LLVM IR with native typed Win32-compatible interfaces. Resource binary
LE layout must be separate from native structs. Adopt compiler/platform feature
checks, pointer-sized types, alignment-safe access and native byte order. Move
Linux /proc, affinity and time extensions into capability-selected adapters.
Use the same SDL3/Cairo control implementation on Windows. Add portable defaults
before declaring additional target support. No arbitrary architecture exclusion.

## Real Linux chooser evidence

Native x86_64/glibc, SDL X11 backend, real Zenity, private headless gamescope
with inherited DISPLAY/WAYLAND_DISPLAY removed and host DBus portal disabled:
actual File menu mouse input opened a chooser; XTest selected a temporary ZIP;
7zFM bound the selected archive. A second run sent Escape and retained the
initial directory without an error modal. Both scenarios passed after empty
callback normalization. See README for the reproducible separate test. This
is not verification of Wayland portals, macOS, Windows, or all browse controls.

## About build-date change (2026-11-29)

Linux native rebuild succeeded; UTC build-date generator and actual SDL About
input test passed (2/2). Windows CMake generates the same header at build time,
but that target was not rebuilt or runtime-tested for this change. Other
platform claims remain unchanged.

## Latest UI/package evidence (2026-11-29)

Linux x86_64: 28/28 CTest groups passed (80.17 s); bundled tar.gz and installed
SDL dummy smoke passed. Properties preference/rename/read-only/icon, original
no-selection behavior and Cairo confirmation input/Trash bytes are verified.
Stock reference EXE: private gamescope + temporary Wine prefix confirms enabled
Info/no dialog at zero selected, one dialog after selection. No user desktop windows.
macOS: one real x86_64 Mach-O About object compiles after COMDAT conversion; no
complete link/runtime evidence yet. CI matrix preparation is not platform proof.

## First verified static musl prototype

Alpine 3.22 x86_64 with Clang 20 frontend and GCC 14 native link driver:
7zFM and separate embedded 7zG are statically linked ELF, with no interpreter
or NEEDED entries. Single-file copied-binary actual SDL create/extract passes
Unicode and byte checks on the Linux host. No adjacent assets required; private
application cache extraction is part of the packaging. Full musl CTest and
GitHub Actions release artifacts are not yet confirmed.

## GitHub Actions evidence, 2026-11-29

Run 46257146084: Linux x86_64 static musl succeeds, including 29/29 CTest
and isolated copied-single-file create/extract with the separate embedded static
7zG. Windows x86_64 succeeds: original worker ZIP create/extract byte checks,
FM startup/close and single portable NSIS EXE packaging. This Windows bootstrap
still uses the original Win32 GUI, so shared SDL/Cairo Windows parity is BROKEN.
ARM64 macOS reaches runtime: 25/26 tests pass; the sole failure is the address
popup test's fixed assumption about temporary path depth, corrected to derive
its row/indent from the actual path. Complete app packaging remains pending.

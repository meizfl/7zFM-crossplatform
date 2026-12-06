# Platform / architecture evidence — 2026-12-06

No configuration has full TASK.md functional/visual/theme/architecture parity.

| OS / architecture | Tier / word / endian | Build / link | Runtime / functional evidence | Status |
|---|---|---|---|---|
| Linux glibc x86_64 | 1 / 64 / LE | Current build/link passed | Native SDL dummy: 29/29 groups passed (88.54 s), including commands, Unicode input, properties, confirmation and address dropdown; user Wayland still needs broader checks | RUNTIME VERIFIED (partial functions only) |
| Windows x86_64 | 1 / 64 / LE | Native Windows Actions build and portable EXE packaging pass | Worker ZIP create/extract bytes and FM startup/close pass | RUNTIME VERIFIED (partial), **not conformant**: GUI still Win32, not shared SDL3/Cairo |
| Linux glibc AArch64 | 1 / 64 / LE | Not attempted | No native hardware/target SDL/Cairo test environment | NOT TESTED |
| Linux musl x86_64 | 1 / 64 / LE | Static ELF built in Alpine 3.22; Actions passes | 29/29 tests plus isolated single-file and embedded worker checks pass | RUNTIME VERIFIED (partial functions only) |
| Linux musl AArch64 | 1 / 64 / LE | Not attempted | No target runtime evidence | NOT TESTED |
| macOS x86_64, target 10.12 | 1 / 64 / LE | Native Actions build, source-built dependencies and signed app packaging pass | macOS 15 runner: 26/26 tests, direct Sierra fallback regression, packaged dummy startup; all 10 Mach-O files min 10.12 | RUNTIME VERIFIED ON macOS 15 (partial functions only); Sierra runtime not tested |
| macOS AArch64, target 11.0 | 1 / 64 / LE | Native Actions build and signed app packaging pass | macOS 15 runner: 26/26 tests, Sierra fallback regression, packaged dummy startup; all 10 Mach-O files min 11.0 | RUNTIME VERIFIED ON macOS 15 (partial functions only); Big Sur runtime not tested |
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
application cache extraction is part of the packaging. Subsequent full musl CTest and GitHub Actions artifacts are confirmed below.

## GitHub Actions evidence, 2026-11-29

Run 46257146084: Linux x86_64 static musl succeeds, including 29/29 CTest
and isolated copied-single-file create/extract with the separate embedded static
7zG. Windows x86_64 succeeds: original worker ZIP create/extract byte checks,
FM startup/close and single portable NSIS EXE packaging. This Windows bootstrap
still uses the original Win32 GUI, so shared SDL/Cairo Windows parity is BROKEN.
ARM64 macOS reaches runtime: 25/26 tests pass; the sole failure is the address
popup test's fixed assumption about temporary path depth, corrected to derive
its row/indent from the actual path. Run 46257941536 confirms ARM64 26/26, app dependency bundling, ad-hoc
signing, packaged-app startup and uploaded artifact. Intel is still pending.

Actions run 46257941536 is green for all four architectures: Linux 29/29 plus
static-single-file checks, macOS Intel and ARM 26/26 plus bundled-app startup,
Windows worker byte checks/startup and portable EXE packaging. Those macOS
artifacts target 15.0. The user subsequently requires Intel 10.12 and ARM 11;
new source-built dependencies, matching app minimum and Mach-O checks are
prepared. Compatibility with those oldest OS versions is not proven by a run
on macOS 15. Sierra also needs the native microsecond file-time fallback because
futimens/utimensat were introduced in 10.13. Updated target builds are pending.

Actions run 46281694226 confirms ARM64 target 11.0: 26/26 GUI tests, direct Sierra
timestamp fallback, all 10 Mach-O deployment checks, strict ad-hoc signature
verification, packaged dummy startup and uploaded app artifact. Linux static
musl and Windows also pass in this run; Intel is still building at this point.
Mac tests exclude three XDG-Trash-specific groups; Finder Trash and native
file-dialog UI are not verified by these dummy-backend tests.

## Published release evidence — 29112026

Release https://github.com/meizfl/7zFM-crossplatform/releases/tag/29112026
was automatically published by green run 46283307955 from commit
`d1f934da79bb90f8b1d988af82cbdbbe40d7c868`. The actual Git tag points to that
same commit. Tag and title are 29112026; draft=false and prerelease=false.
Nine assets include the four packages, individual hashes and SHA256SUMS.
The downloaded public manifest matches GitHub's server-side digests for all
four package assets and for the manifest itself.

Linux: 29/29 plus copied-single-static-ELF and separate embedded worker byte
roundtrip. Windows: native worker ZIP create/extract independently verified,
FM startup/close and NSIS portable packaging. The outer NSIS launcher itself
has not been separately launch-tested. macOS: 26/26 on each architecture,
Sierra fallback test, strict signature verification and packaged dummy startup;
all ten Mach-O files per app meet the 10.12 / 11.0 minimum respectively.
Runtime on actual macOS 10.12 and 11 remains NOT TESTED. Three XDG Trash-specific
cases are excluded on macOS; Finder Trash/native picker UI remain unverified.
Normal GitHub release publication is not a claim of full TASK.md parity or
architectural stability; the existing Windows GUI/native ABI debt still applies.

## Overwrite / incoming drop corrections — 2026-12-06

Linux glibc x86_64 rebuilt successfully. Complete 31/31 dummy CTest groups pass
(96.47 s); extended overwrite/drop cases subsequently pass on the same backend.
Private gamescope --headless --expose-wayland: all six overwrite buttons,
tar.gz/zst conflict paths and SDL drop create/cancel/folder/ZIP-update cases pass.
Private SDL X11: real Xdnd text/uri-list selection (including escaped Unicode)
creates an original-codec archive and restores exact bytes. This is stronger
than synthetic SDL drop events alone, but is not a native Wayland drag source.
All tests use temporary profiles/files with host displays removed before
starting the private compositor. No test window was shown on the user's desktop.

Provided stock 7zG.exe: private Wine prefix and headless compositor verify six
overwrite actions exist and Yes exits 0 with exact replacement bytes. Main-thread
UI marshalling and typed incoming drop contracts remain to be checked on musl
and macOS; Windows uses the unchanged original Win32 implementation. Existing
architecture debt and NOT TESTED platform entries remain applicable.

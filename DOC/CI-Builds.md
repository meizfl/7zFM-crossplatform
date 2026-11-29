# Desktop CI packages

`.github/workflows/build.yml` builds Windows x86_64, Linux x86_64,
macOS Intel and macOS Apple Silicon on their own hosted runners. Pushes to
main, pull requests, tags `v*` and manual workflow dispatch run the matrix.
A platform's archive is uploaded only after that platform's build, tests and
installed-package smoke test pass. Failures retain diagnostic manifests/logs.

Artifacts contain 7zFM, separate 7zG, codecs, translations, help, fonts,
licenses, dependency libraries, BUILD-INFO.json, and SHA-256 files. Linux produces one statically linked musl ELF, with original codecs linked in
and a separate static 7zG plus data embedded in an owner-only application cache.
It has no ELF interpreter or NEEDED entries; an isolated single-file test checks
archive creation/extraction through the embedded worker. It is not AppImage. macOS uses 7-Zip.app with bundled dylibs, repaired load
paths and ad-hoc signatures; it is not notarized. Windows uses one silent portable EXE container, with statically linked
MinGW runtimes and the original Win32 GUI, which remains a TASK.md deviation.

Build dates come from the source commit's SOURCE_DATE_EPOCH. This makes the
About date deterministic. It does not yet make every archive byte reproducible.

Linux runs the full dummy-driver CTest suite. macOS runs the portable cases;
three XDG Trash-specific suites are explicitly excluded because the macOS
adapter currently delegates to Finder. Windows verifies ZIP create/extract
bytes with the original worker and starts/closes the file manager on the
isolated CI desktop. These are partial functional checks, not full UI parity.

A `v*` tag creates a draft prerelease only after all four platform jobs pass.
The current application still has known gaps listed in PARITY.md and
PLATFORM_SUPPORT.md. Its first CI packages are not evidence of stable/full
cross-platform parity; review actual job results before promoting a release.

`tools/check_reference_properties.c` is a reference-only Win32 test. It was
compiled with MinGW and run under Wine in a private headless gamescope display
and a fresh temporary prefix. The supplied stock EXE kept Info enabled with
zero selected objects, opened no properties dialog in that state, and opened
one after selecting a file. It must never run on the user's desktop display.

The first dependency-only failures are recorded in FAILED_APPROACHES.md. The
next run uses Alpine, direct static X11/Wayland linking and GCC for Alpine GCC-LTO
archives. Xau, Xrandr and XScreenSaver static archives are built from matching
upstream X.Org releases where Alpine does not provide them.

# 7-Zip File Manager — SDL3/Cairo port in development

The goal and completion criteria are in `TASK.md`. This is **not yet a complete
or architecture-independent port**. Read `PARITY.md`, `PLATFORM_SUPPORT.md`, and
`FAILED_APPROACHES.md` for actual evidence and known defects.

The current bootstrap compiles original 7zFM/7zG/codec sources to native Linux
code and adapts Win32 messages/controls to SDL3/Cairo. 7zFM starts a separate 7zG;
resources are embedded, so no resources.dll is needed. Wine/Qt are not runtime
dependencies. The current Windows target still uses original Win32 and the IR
bridge still depends on guest layouts: both must change under TASK.md.

## GitHub Actions packages

The [desktop workflow](https://github.com/meizfl/7zFM-crossplatform/actions/workflows/build.yml)
builds and tests four targets on pushes to main and pull requests. Download the
matching artifact from a successful run:

| Target | Artifact | Payload |
|---|---|---|
| Linux x86_64 | `7zFM-linux-x86_64-musl` | One static musl ELF `7zFM-linux-x86_64` and SHA-256 |
| Windows x86_64 | `7zFM-windows-x86_64` | One portable `7zFM-windows-x86_64.exe` and SHA-256 |
| macOS Intel | `7zFM-macos-x86_64` | Tarball containing `7-Zip.app` and SHA-256 |
| macOS Apple Silicon | `7zFM-macos-arm64` | Tarball containing `7-Zip.app` and SHA-256 |

GitHub wraps artifacts in ZIP files. After extracting on Linux, run
`chmod +x 7zFM-linux-x86_64`. The ELF has no dynamic interpreter or shared-library
dependencies. It verifies and unpacks its separate static 7zG worker, translations,
fonts, help and notices into a private application cache at first launch. The
Windows portable EXE silently unpacks its separate worker and codec DLL into a
temporary directory; it does not install the application. No resources.dll is used.
The deployment targets are macOS 10.12 for Intel and macOS 11 for Apple Silicon.
Apps are ad-hoc signed and are not notarized. Execution on these oldest OS
versions is not yet verified; CI tests execute on macOS 15.

These are development bootstrap builds, not a declaration of full TASK.md parity.
After all four jobs pass on main, the workflow automatically publishes a
release whose tag and title are `DDMMYYYY`, using Europe/Tallinn. It also runs
daily at 01:45 UTC and can be started manually. The first published release of
each day keeps its tag and assets on same-day reruns; an interrupted draft can
resume from the same source commit. Only the current main commit can create a
new release; superseded runs keep their CI artifacts. Pull requests never publish
releases.
All four targets use one build timestamp captured at workflow start, so daily
rebuilds update the About build date even when the source commit is unchanged.

## Build the current Linux bootstrap

Dependencies: CMake, Python 3, Clang/LLVM, MinGW-w64 headers and resource tools,
pkg-config, SDL3 >= 3.2, Cairo/FreeType, C++ toolchain. Current tests also use zstd
to generate an independent tar.zst fixture. An installed 7z/7zz can validate output.

```
cmake -S . -B build/linux -DZ7_GUI_JOBS=4
cmake --build build/linux -j4
ctest --test-dir build/linux --output-on-failure
```

The About dialog displays the build date (`YYYY-MM-DD`, UTC). Set
`SOURCE_DATE_EPOCH` in the build environment to use a reproducible timestamp;
the upstream release date remains unchanged in version metadata.

Do not run tests after a failed build. See `DOC/Building-GUI.txt` for the existing
bootstrap packaging details; the platform matrix takes precedence over claims
of portability. Native UI tests are invisible and use isolated temporary data.

Original translations are under `CPP/7zip/UI/Lang` (92 files), and local original
help under `CPP/7zip/UI/Help`, extracted from the user's stock installation for
testing/packaging. Third-party runtime/resource notices are under
`CPP/Windows/SDL/Winbox/NOTICE` and `CPP/Windows/SDL/Resources/NOTICE.txt`.

## Real Linux file-dialog test (invisible)

The default CTest suite drives SDL input using the dummy backend and controlled
file-dialog results. To exercise actual Zenity, install gamescope, Zenity,
X11/XTest development files, and use a **private headless compositor**:

```
cc tools/picker_x11_input.c -o /tmp/7zip-picker-input $(pkg-config --cflags --libs x11 xtst)
env -u DISPLAY -u WAYLAND_DISPLAY DBUS_SESSION_BUS_ADDRESS=disabled: \
  gamescope --backend headless -W 1024 -H 768 -- \
  env Z7_PRIVATE_DISPLAY=1 python3 tools/test_native_picker.py \
  --bin-dir build/linux --input-helper /tmp/7zip-picker-input
```

This separate test uses temporary files/profiles, a real Zenity chooser, and
XTest input to choose a ZIP and cancel. Do not set Z7_PRIVATE_DISPLAY against an
existing desktop display. It does not verify Wayland portals or other OS pickers.

## Overwrite and incoming file-drop regressions

`original_gui_overwrite_input` checks all six original conflict buttons and
`tar.gz`/`tar.zst` conflicts through SDL mouse events, including exact Unicode
bytes and preservation on cancel/skip. `original_gui_drop_input` checks incoming
batches, cancellation, folder targets and updates to an open ZIP. Incoming drops
invoke the original 7-Zip target; outgoing drags remain incomplete.

For actual X11 Xdnd URI selection, run only inside a private compositor:

```
cc tools/drop_x11_input.c -o /tmp/7zip-drop-x11 $(pkg-config --cflags --libs x11)
env -u DISPLAY -u WAYLAND_DISPLAY DBUS_SESSION_BUS_ADDRESS=disabled: \
  gamescope --backend headless -W 1024 -H 768 -- \
  env Z7_PRIVATE_DISPLAY=1 python3 tools/test_native_drop.py \
  --bin-dir build/linux --input-helper /tmp/7zip-drop-x11
```

The overwrite/drop SDL-input suites also accept `--video-driver wayland`, guarded
by `Z7_PRIVATE_DISPLAY=1`. Native Wayland clients in gamescope additionally need
`--expose-wayland`. This tests real Wayland rendering/input routing with injected
SDL events; the separate X11 test exercises an actual native drag protocol.
Always use temporary XDG configuration/cache roots for compositor diagnostics.

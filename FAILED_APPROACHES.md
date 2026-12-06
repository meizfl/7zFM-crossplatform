# Failed approaches / diagnostic history

## Replacement GUI prototype (historical)

Problem: appearance/behavior diverged from stock 7zFM.
Attempt: a new simplified frontend, initially considering Qt.
Result: rejected by user; original GUI source and resource handlers are required.
Do not resurrect this approach. Qt is excluded by the user.

## Native IR bridge as final architecture

Attempt: compile against MinGW Windows ABI to LLVM IR, retarget to native object
files, route API calls through uint64/register-stack transport.
Result: useful x86_64 bootstrap, native code and no Wine runtime, but inherits
LLP64/UTF-16 layout, hardcoded 64-bit offsets, endian/alignment and compiler/CPU
assumptions. Current Windows build also forks to original Win32 presentation.
TASK.md explicitly disallows this as the final design. Do not label it portable
or add architectural whitelists to conceal the issue. Needs native typed APIs.

## Tiny backend tests mistaken for whole GUI verification

Attempt: enqueue WM_COMMAND test hooks and verify filesystem/archive effects.
Result: meaningful operation checks passed while actual Edit mouse focus,
ComboBoxEx Enter, picker entry points, and several controls remained broken.
User feedback disproved prior broad claims. Keep these checks, add SDL-event
interaction tests; do not weaken or replace them with only direct handler calls.

## Toolbar white strip on resize

Cause: TB_AUTOSIZE resized/copied the Cairo surface without invalidating newly
exposed pixels. Old 800-pixel painting remained beside a blank extension.
Fix: resize and enqueue WM_PAINT/request presentation for the whole toolbar.
Evidence: grow/shrink/grow regression samples toolbar pixels across final width.
Do not solve by hardcoding a larger toolbar width.

## Move/refresh SIGSEGV

GDB: native_paint read rows[-1] after original code ensured visibility of -1 in
an emptied list. EnsureVisible accepted invalid indices and retained negative
scroll. Fix bounds, reset selection/scroll on deletion, clamp before paint.
Regression verifies bytes, source removal and empty-source repaint.

## Empty directory treated as unsupported root

Cause: native FindFirstFile skipped . and .., so an empty directory had no first
entry. CFSFolder::Init's original notification fallback expects FindFirst(*) to
succeed even there, as Windows does. Fix include dot entries and let original
CEnumerator filter them. Regression Create Folder/File starts from empty dirs.

## Unicode ZIP reported out of memory

Cause: WideCharToMultiByte failed on unrepresentable OEM characters instead of
substituting a default character and setting usedDefaultChar as Win32 does.
The original caller surfaced the conversion failure as memory error.
Fix codepage conversion semantics. Unicode ZIP byte roundtrip is retained.

## Fake MessageBox success / silent missing APIs

Earlier MessageBox always returned IDOK, making delete confirmations ineffective.
Missing Win32 APIs aborted the process (HtmlHelpW, MapVirtualKeyW, CopyFileExW,
properties/shell paths). Typed implementations or explicit unsupported errors
were added; tests confirm actual command effects. Dispatcher presence alone is
not functional parity. The audit lists unsupported features separately.

## Short options page / arbitrary gradient tuning

Attempt: paint a gradient only over each resource page's own height.
Result: Editor page ended mid-container, leaving a large different-color region
(user screenshot). Source now measures the largest page and sizes each active
page to the common content area; latest visual result is not yet verified.
Do not keep tweaking individual RGB values without matched reference capture.

## Native file chooser / ambiguous Open

Earlier File→Open followed original selected-item behavior. User explicitly
requested a system chooser for this menu, so latest source changes that entry
point using original CBrowseInfo; double click/Enter must retain item opening.
Settings/all other browse entry points still need end-to-end tests. English
.exe-only editor filters are wrong on POSIX; latest source uses all files.
Silent SDL callback errors were indistinguishable from cancel; common-dialog
error state has been added but real desktop backend is not verified.

## Headless test leakage risk

SDL dummy does not by itself prevent SDL file-dialog APIs spawning an external
portal/Zenity window. Current chooser rejects dummy requests unless an explicit
test selection is provided. Reference Wine must run in a private headless
compositor with inherited display variables removed. Never test on desktop.

## Build/test sequencing and compile regressions

Some earlier shell sequences continued tests after build failure, exposing old
binary results. Use set -e / explicit exit checking. Latest compile failure was
host.c calling SDL_iconv_string/SDL_free without SDL_stdinc.h; include added and
build/test restarted. Check logs before promoting status.

Git commits cannot currently be used: git status returns "not a git repository"
in this provided checkout. Do not initialize/replace metadata or destroy changes.

## Address Edit: common focus and ComboBoxEx notification defect

Reproduced with ordinary SDL mouse click, Ctrl+A, Unicode text and Return. Before
the fix, typing was delivered to the file list and Return navigated elsewhere.
The base Edit control lacked WM_LBUTTONDOWN focus, and ComboBoxEx lacked
CBEN_ENDEDITW plus Rebar WM_NOTIFY forwarding. Added typed native notification
structs, generic focus/caret and text synchronization. Actual SDL Enter and Escape
regressions now pass; clipboard input is not yet covered. Do not replace this
with direct CPanel navigation or application-specific input handlers.

## Delete ignored Edit selection

Actual SDL Ctrl+A/Unicode text/Ctrl+A/Delete left the address unchanged.
The keydown handler deleted only the character after selection_end, which was
at the end of the string. It now removes the ordered selected byte range, or
the next complete UTF-8 codepoint for a collapsed selection, honoring read-only.
Regression reproduced the failure before the fix; five address-input scenarios
and all 10 CTest groups pass after rebuilding (20.94 s).

## Toolbar input test used stale coordinates

Copy/Move input scenarios passed, but Info initialization failed because the
test clicked x=280 outside the final button. A fresh hidden screenshot measured
English 96-DPI button centers 20,60,100,140,180,220,260. Corrected test coordinates,
not application geometry. All seven toolbar input routes and 11 CTest groups
then passed. Tests intentionally use a fixed English/96-DPI fixture; this is
not evidence of HiDPI/localized hit testing.

## Real chooser test-driver failures

The first hidden Zenity selection needed a second Return after GTK resolved the
location. Selection then passed on private X11 gamescope. Extending to cancel
exposed a timing race: Escape was sent before focus settled. Added a focus flush
and a short test-driver delay. A later selection failure traced to generated
ASCII fixture paths containing underscore: XKeysymToKeycode alone emits the
unshifted physical key. The XTest helper now derives Shift from XKB levels.
These are test-driver changes, not speculative application workarounds. The
real chooser test is separate from default dummy CTest and explicitly requires
a private compositor. Portal/Wayland and other picker entry points remain
unverified regardless of a successful Zenity run.

## Real Zenity cancellation was treated as a selected empty filename

Expanded Z7_TRACE identified the actual cancellation callback as `files={"",
NULL}`, filter=-1. The runtime counted one result, so original BindToPath and
ShellExecuteExW ran with an empty path and showed an error modal. This explains
why dummy `!cancel` (a NULL first entry) passed while real Escape failed.
Normalize an empty first path to no selection in the shared callback. Empty
paths cannot designate files. Added the `!empty-result` diagnostic fixture to
exercise the exact callback shape through the normal File/Open menu route.
After rebuild, actual private X11/Zenity selection and Escape cancellation both passed. Controlled empty-string callback regression also passed.

## Shift navigation discarded Edit selection

Actual SDL Shift+Home followed by Delete removes only the leading slash instead
of the selected Unicode path. Keydown unconditionally collapses selection_start
and selection_end, ignoring Shift. The regression failed before the fix. Keydown now preserves the anchor with
Shift and collapses existing selection to the correct edge without Shift.
Actual SDL Shift+Home/Delete and Shift+Left Unicode replacement both pass;
all 11 CTest groups passed (29.31 s).

## Edit selection had no visible state

Ctrl+A changed selection internally but the painter always drew black text on
white. Hidden screenshot and a pixel regression reproduced the missing blue
selection. Shared Edit painting now clips the selected range using Cairo text
advances and system highlight/highlight-text colors; ES_NOHIDESEL uses inactive
control colors. No geometry or event routing changed. Build and regression
are running. Full semantic theme conversion remains a separate unresolved task.

## Resource Edit borders were ignored

User reported fields merging with options-page backgrounds. Hidden current
Editor screenshot confirmed all three fields were white rectangles with no
edge. Original EditPage2.rc uses EDITTEXT (WS_BORDER by default); runtime stored
styles but edit_proc painted no border. Generic Edit now honors WS_BORDER and
WS_EX_CLIENTEDGE using system colors, leaving embedded borderless address edits
unchanged. The three-field pixel regression passed; full 12-group run pending.
User additionally reported language-page newline artifacts and resize/move
jerks. Next investigate STATIC multiline layout, then reproduce resize movement;
do not conflate them with the border fix.

## Multiline STATIC text was rendered as one centered Cairo line

The language-page source deliberately constructs LF-separated translation and
author information. The shared STATIC painter used classic_text, a single-line
centered button/list caption helper, so LF appeared as missing-glyph squares.
Dedicated shared STATIC layout now handles CR/LF paragraphs, word wrapping,
alignment, clipping, and SS_NOPREFIX. A hidden Ukrainian language-page screenshot
has separate lines at the top, no newline boxes. Regression checks ink on three
successive lines and passes. User's 7-Zip-page report also showed missing ComboBox
and ListView borders: moving border-style painting into a shared helper is the
next current change; it is rebuilding and not yet verified.

## Up toolbar command stopped at Rebar

User's green Up button reproduced as a no-op with SDL click (12,85) in a
Unicode child directory. Original CPanel::OnCommand handles kParentFolderID and
calls OpenParentFolder. Native toolbar sent WM_COMMAND to its Rebar parent;
Rebar only forwarded WM_NOTIFY. Shared Rebar now forwards both messages without
changing command parameters. New actual-input parent-navigation regression is
building/running. This is another message-routing defect, not a disabled action.

## Options tab switching accumulates height (reproduced, not fixed yet)

Generic SDL input harness can now select a named native window and dump geometry.
Actual Options tab clicks reproduced size growth in /tmp/7zip-sheet-repro.log.
Expanded pages use root height minus 68, but sheet_activate checks page height
plus 78 and grows root again on revisit. Fix this common content-bounds mismatch
after verifying the higher-priority Up button. It does not yet explain the user's
separate main-window resize/move jerk; do not claim both resolved by this fix.

## Archive-Up test initially did not establish its starting state

Passing an archive-internal directory as the initial command-line path started
at the virtual root, so the first archive-Up failure was not evidence about Up.
Changed the scenario to start at the ZIP, navigate its internal path through
actual address SDL input, and assert that precondition before clicking Up.
Both internal-parent navigation and leaving archive root then passed. Ordinary
Unicode directory parent also passes. Keep precondition checks in UI tests.

## ListView activation notifications missing for mouse and Enter

Original PanelListNotify.cpp uses LVN_ITEMACTIVATE when the reported Common
Controls version supports it; NM_DBLCLK/NM_RETURN are only the legacy fallback.
Runtime emitted NM_DBLCLK alone and only LVN_KEYDOWN for Enter. Actual SDL
folder double-click failed before the fix. Emitting LVN_ITEMACTIVATE alongside
legacy NM_DBLCLK made double-click pass, then the expanded Enter case reproduced
the same omission for keyboard activation. Added NM_RETURN/LVN_ITEMACTIVATE for
valid focused-row Enter. Build and complete suite are running. Single-click
activation mode still needs its own settings/button/persistence test.

## Single-click test could not leave a closed test target

After adding the required ListView release activation, the settings test still
failed. API trace confirmed the checkbox/OK applied extended style 0x58 (including
LVS_EX_ONECLICKACTIVATE), but no later click reached the list. The diagnostic
script was still targeting the now-closed Options native window and refused to
process its next WINDOW directive. Let WINDOW retargeting run with a temporary
native fallback when the prior target has closed; do not dispatch other input
to that fallback. This test-driver fix is rebuilding; verify checkbox/OK plus
activation and a restart with the saved preference before marking the case done.

Single-click UI and persistence scenario now passes after the test-target fix:
real Options checkbox/OK applies ONECLICKACTIVATE, one mouse click opens the
folder, and another process with the same isolated profile retains the mode.
Mouse double-click and Enter activation both pass. Latest full suite has 15
groups (inspect /tmp/7zip-ctest.log for final timing/status).

## Next P0: right-click and rubber-band selection

User explicitly requires every original 7zFM function/button per TASK.md,
including list mouse selection rectangle and original context menus. Current
native ListView has no right-button implementation or empty-space drag selection.
New RIGHTCLICK diagnostic SDL events and `tools/test_context_input.py` are being
built to reproduce opening the original menu and executing its Properties item.
Do not implement an independent replacement context menu. List right-button-up
must generate NM_RCLICK and WM_CONTEXTMENU with the correct source handle and
screen coordinates, after standard right-click selection behavior. Rubber-band
selection, Ctrl/Shift, autoscroll and capture cancellation remain unimplemented.

## Marquee test initially allowed a false positive

The first drag test selected zero rows, but original Copy's fallback still
copied all fixture files, so an all-files destination check passed. Strengthened
it to drag from blank space beside the first row and intersect exactly two of
four files; this failed before implementation. The runtime now captures an
empty-space drag, paints a dotted rectangle, computes intersecting rows, emits
item-state notifications, and releases on mouse-up/Escape/capture change. The
strict subset Copy byte test passes. Ctrl/Shift combination, capture-loss and
stationary-edge autoscroll require further tests; do not mark full marquee
semantics VERIFIED from this one scenario. No original file logic was bypassed.

## Shift range selection discarded the focused ListView row

Actual Ctrl-click selected exact files 0 and 2, but selecting a Shift range and
then pressing Down did not focus/select file 3. native_list_select cleared the
FOCUSED bit on every row in its range branch and kept selected as the old anchor.
Separate selection_anchor from the current focused index, preserve the anchor
for Shift, and set exactly the clicked row's FOCUSED bit. The expanded regression
checks Ctrl subset, Shift range followed by Down, and Escape restoring pre-drag
selection, each by original Copy output bytes. Build/regression are running.

Shift focus and Escape restoration now pass with exact Copy effects. Latest
18-group suite passed (46.25 s). Multi-selection context Delete also preserves
the exact two selected payloads and original restore paths in temporary Trash.
The first Trash assertion incorrectly assumed files retain their original names;
the native Trash deliberately makes unique names, so the corrected test resolves
each .trashinfo Path and matching payload, which verifies recoverability.

Options growth fix now uses the same 68-pixel content reservation for activation
and expansion. Actual pre-fix SDL tab test grew 490x559 to 490x569. Rebuild and
geometry regression are running; main-window resize movement remains unresolved.

Options geometry fix verified: four actual SDL tab snapshots have identical
position/size. Full 19-group suite passed (49.05 s). This fixes tab-driven growth,
not the reported resize/move jerk. Next use isolated headless KWin/Wayland to
exercise compositor-driven geometry, with private runtime/config/data/DBus.

## Editor browse selection was not persisted

All three original Editor-page browse buttons selected a Unicode file and
updated the field, but reopening Options lost it. CEditPage records WasChanged
only on EN_CHANGE. SetWindowTextW bypassed the Edit procedure and WM_SETTEXT did
not emit parent notifications. Route Edit SetWindowTextW through the original
subclass/WM_SETTEXT and emit EN_UPDATE then EN_CHANGE synchronously, preserving
programmatic edit_modified reset. All three browse/OK/restart scenarios pass;
latest 20-group CTest run pending/final log must be checked.

## New user reports: sticky resize cursor and missing Properties values

Do not lose these under the full-scope request. Original main window uses a
SIZEWE class cursor for the splitter; builtin controls currently do not handle
WM_SETCURSOR to restore arrow/I-beam, so a move off the splitter can retain it.
New cursor system-ID snapshots and a real SDL-motion regression are being built.
Properties uses ListView_SetColumnWidthAuto on both columns; native LVM_SETCOLUMNWIDTH
stores LPARAM literally, including the special low-word negative autosize values.
It also paints a header despite LVS_NOCOLUMNHEADER. New actual Info-click test
checks usable column widths and real Unicode filename values. Build/repro is
running; do not claim either defect fixed yet.

## Extraction cannot create Unix symbolic links (current critical work)

User's tar extraction screenshot reports Cannot create symbolic link. Independent
`tools/test_symlinks.py` reproduces on app/google-chrome -> chrome plus directory,
dangling and Unicode links. Original Windows/FileLink.cpp creates an empty
placeholder then FSCTL_SET_REPARSE_POINT via DeviceIoControl. NativeMisc returns
unsupported for all DeviceIoControl operations. Fix required in native file
adapter (bounded LE reparse decoding + native symlink), with file-handle path
metadata, no /proc dependence and no Wine. Preserve dangling link handle behavior,
link timestamps and avoid chmod following symlinks. Windows FileDir.cpp currently
strips Unix-mode bits under _WIN32, so native POSIX must retain them for executable
tar files; do not silently lose executable bits. No archive algorithm changes.

## About missing logo/buttons (diagnosed; NOT FIXED)

Actual hidden tree: both buttons exist at 132,221 (OK) and 24,221 (website), but
STATIC resource #100 is incorrectly 800x600 and covers them. ICON dialog resource
initial width/height zero is being converted by generic CreateWindowEx to the
main-window default size. STATIC SS_ICON has no resource-image implementation.
Embedded 7zipLogo.ico has one natural 110x63 image. Need preserve child zero-size,
load SS_ICON/SS_BITMAP resources, use their natural control size as appropriate,
paint the real image and test actual website/OK clicks with a recording opener.
Do not recreate the logo or add external resources.dll.

## Latest additional user findings, all still in full TASK scope

- Missing toolbar hover frame/pressed state/tooltips.
- Address ComboBoxEx drop arrow does not show original path/tree list.
- Status-bar additional panes remain blank (native SB_SETTEXT parts not stored).
- File Properties currently uses original internal list fallback, whereas stock
  invokes the shell General Properties dialog; user explicitly rejects mismatch.
- Wrong/missing file-type icons and toolbar/text geometry relative to stock.
- All original functions/buttons, right-click and selection are required; no
  reduced-scope completion claim is allowed.

Symlink adapter first run restored all link types/targets and bytes, but a new
executable-mode assertion failed. Preserving attributes only in FileDir.cpp was
insufficient: Z7_TRACE showed SetFileAttributesW receives 0x20 for regular tar
files. Expanded source trace found CProcessedFileInfo::SetFromPosixAttrib strips
all permission bits under _WIN32 before the adapter sees them. Native POSIX must
use its existing Unix branch. That branch references FILE_ATTRIBUTE_UNIX_EXTENSION,
which was only declared for non-Windows headers, causing 24 compile errors on
the first rebuild. Added the same format marker for Z7_NATIVE_POSIX in 7zTypes.h;
a full dependent rebuild is now running. Do not run/claim tests from stale binaries
if this build fails. FileDir.cpp/header original read-only modes are preserved
around edits; both are owned by the workspace user. No new user-data access.

Unix metadata follow-up passed: preserving mode in SetFromPosixAttrib and
FileDir fixes executable tar files. Repeated extraction then exposed Windows
RemoveDirectoryW on a directory symlink calling POSIX rmdir; native adapter now
unlinks the link entry without traversing its target. Strict tests pass for
file/directory/dangling/Unicode symlinks, a real hard link, executable mode,
repeated extraction, and gzip/xz/zstd outer layers. Full 23-group suite passed.
DeviceIoControl implements GET/SET reparse only, not general NT device controls.
Handle-path tracking is native, mutex-protected, and does not use /proc.
Further archive creation/link metadata API coverage is still incomplete.

About fix passed: embedded original logo is 110x63, a pixel check confirms its
image, website click launches a recording test opener, actual OK click closes
the dialog. Child zero-size is preserved; STATIC loads/paints icon/bitmap resources
instead of a #ID string. The huge accidental image rectangle no longer covers
existing buttons. Full 24-group suite passed (57.47 s).

Properties autosize and cursor fixes passed before this: column widths are real
content widths, real filename values are present; list row geometry respects
NOCOLUMNHEADER and uses DPI row metrics. The original internal two-column dialog
explicitly clears NOCOLUMNHEADER, so its empty header remains intentional for
that internal dialog. It still does not match the stock shell General Properties
UI. Sticky cursor regression passed splitter -> list arrow -> Edit I-beam -> list.

## About date request (2026-11-29)

No failed attempts. About now uses a generated build-only date header instead
of MY_DATE; upstream release metadata is preserved. Generator honors UTC
SOURCE_DATE_EPOCH, rejects invalid values, and avoids rewriting unchanged output.
Successful Linux rebuild and focused generator/actual-SDL-About tests (2/2).
Windows build-time wiring has no new build/runtime evidence.

## General properties / confirmations / CI preparation (2026-11-29)

First General template used ID 2900, colliding with About. The actual hidden
window tree exposed an About page instead of General; moved all new IDs to
39000+. First etched-line compile used a misspelled sys_color; corrected to
existing syscolor. No tests were run from the failed binary.
Property regression initially expected the wrong fixture byte count and used
<180 instead of the actual system shadow value 180; verified dump/pixel values
before correcting assertions. Actual rename then exposed missing TranslateMessage
in native modal loops (Ctrl+A was ignored); shared key translation now fixes it.
Properties and persisted view-choice scenarios all pass.

New Cairo MessageBox exposed tests that assumed dummy auto-dismissal of original
worker completion messages. Both UI-launched Test and direct worker Test need an
explicit test response; archive tests now provide IDOK for completion and retain
independent archive/byte checks. Full suite 28/28 passed after this test update.
Ukrainian deletion test initially clicked the English toolbar x-coordinate and
opened Copy because localized buttons are wider; it now uses actual Delete key
and mouse Yes, with localized caption and Trash byte/metadata assertions.

Reference attempt first lacked GPU access in sandbox, then Wine refused to make
a prefix directly under unowned /tmp. Created owned private prefix and ran with
approved isolated compositor access; reference assertions passed. No real desktop.

Initial Mach-O COMDAT removal left double commas on global attributes; actual
Clang Mach-O compile diagnosed the syntax, regex now removes the separator too.
An x86_64 Mach-O About object compiles; full macOS runtime is still untested.

## Address popup and first Actions run

Address popup passes initial actual SDL arrow/Escape/mouse/keyboard parent tests.
A hidden capture exposed empty labels for the POSIX root because original Win32
code strips a final path separator; display-only empty root labels now become /.
Original path selection still goes through CBN_SELENDOK and BindToPathAndRefresh.

First Actions run 46209347462 failed on dependency setup, not successful builds:
Linux SDL requires XTest development files; Windows MSYS2 lacked git so an empty
SOURCE_DATE_EPOCH failed validation; Homebrew SDK search did not follow symlinks.
GitHub connector reads work, writes return 403; existing SSH keys work when the
GitHub host key is validated from official documentation. Published initial
source+workflow commit 2045ab9 via SSH, preserving the initial LICENSE commit.
User subsequently requires a single static musl ELF on Linux, one portable EXE
on Windows and .app on macOS. AppImage is explicitly rejected. Work is ongoing.

## Static Linux ELF / second arrow click

Second address-arrow press closed on mouse-down, then reopened on the same
mouse-up. Suppressing that release passes actual SDL open/close/reopen and
parent navigation tests. A first broad SDL_GetMouseState suppression was removed
because it could suppress a later unrelated arrow click after outside dismissal.

Builtin-codec linking initially combined external-codec objects with a GUI built
without Z7_EXTERNAL_CODECS. Linker traces showed RegisterArc/GUID duplication and
missing CExternalCodecs functions. All bundles now use the same builtin setting;
DLL-only ArchiveExports/DllExports2/CodecExports are excluded from the GUI link,
and shared source objects are deduplicated. Archive roundtrips pass on glibc.

Actual Alpine static linking exposed absent X11 .a files and GCC LTO objects in
Alpine Cairo. GCC is used only as native link driver for those archives. Alpine
provides libXi/libXext static packages but not libXau/libXrandr/libXScrnSaver;
matching official X.Org releases are built statically instead. These failures
are build diagnostics, not successful static-platform evidence. Temporary
containers exhausted /tmp quota; removed only named, stopped task containers,
retaining the toolchain image and all host source/build files.

Musl ELF first linked successfully with no PT_INTERP/DT_NEEDED, but isolated
startup crashed before the main window log. GDB showed ui_api CreateWindowExW
logging its old `title` pointer after original WM_CREATE had replaced/freed it.
Musl unmapped that allocation; glibc had masked the use-after-free. Logging now
reads current window-owned strings and checks that WM_CREATE did not destroy
the window. Rebuild and actual standalone tests are required before publication.

Actions run 46255646592: both macOS runners reached C++ compilation but could
not find <new>. Clang does not auto-discover cross C++ headers on these hosts;
the builder now asks the installed x86_64 MinGW G++ for its C++ include search
paths and explicitly supplies them. SDK discovery now selects the 64-bit header
tree instead of the first (i686) match. Real ARM64 Windows-header frontend and
ARM64 Mach-O About-object compilation pass locally; full macOS run still pending.

Windows built all three binaries and passed build-date tests, but worker smoke
returned 2 under -y. GUI source suppresses error dialogs under -y and restricts
DLL search to system/user directories. The DLL link used static libstdc++/libgcc
but not fully static dependency selection. Added -static to the DLL as well;
a local relink's import table has only Windows system libraries. CI logs now
print that import table before the actual worker test. This remains to be
confirmed by the next Windows run.

Full Alpine/musl regression now passes 29/29 (88.92 s), and isolated single-file
actual GUI create/extract plus embedded worker static-ELF checks pass after the
window-title use-after-free fix. These are local results, not a CI release yet.

Actions run 46256469202: ARM64 progressed after the C++ header fix and exposed
an upstream Sha512.c debug printf outside its PRF(...) guard. <stdio.h> is only
included for debug builds, so strict C99 rejected the release ARM probe. Wrapped
that debug print in the existing PRF guard; algorithm/probe logic is unchanged.
The actual ARM64 frontend compilation of Sha512.c now passes locally.

Windows in run 46256469202 passes real ZIP worker byte checks and normal FM
startup/close after static DLL linking. Only packaging then failed: NSIS File /r
reported no files for the forward-slash wildcard path. Payload exists (the prior
smoke used those exact files); NSIS script paths/wildcard now use native Windows
backslashes. This needs confirmation by the next runner, not a skipped test.

Actions macOS x86_64 run 46256469202 and ARM64 run 46257146084 each pass
25/26 tests. Address-dropdown regression assumed the parent was row 3 (Linux
/tmp layout); macOS uses /var/folders/.../T and parent is deeper. The original
popup correctly reported all path components. Derive expected row, indentation,
mouse position and keyboard traversal from the actual temporary parent path;
do not skip the test or alter the popup to match a Linux-only test assumption.

Actions run 46257941536 is green for all four architectures: Linux 29/29 plus
static-single-file checks, macOS Intel and ARM 26/26 plus bundled-app startup,
Windows worker byte checks/startup and portable EXE packaging. Those macOS
artifacts target 15.0. The user subsequently requires Intel 10.12 and ARM 11;
new source-built dependencies, matching app minimum and Mach-O checks are
prepared. Compatibility with those oldest OS versions is not proven by a run
on macOS 15. Sierra also needs the native microsecond file-time fallback because
futimens/utimensat were introduced in 10.13. Updated target builds are pending.

Deployment target changes must invalidate the IR backend recipe as well as
native runtime links. Added the explicit macOS minimum to backend flags/recipe;
source dependency compilation treats unguarded newer APIs as errors. A separate
macOS test calls the Sierra fallback directly so that modern CI does not merely
exercise the newer futimens/utimensat branch. It checks file/symlink times, OMIT,
NOW and target isolation in temporary data. Execution is pending in Actions.

macOS source-dependency run 46259082124 successfully builds PNG, FreeType,
Pixman, Expat, Fontconfig and Cairo. SDL configure then mistakes sibling
SDL-build for part of SDL because its source-group prefix test is textual;
CMake rejects generated SDL_revision.h as outside the source tree. Use a build
directory named sdl-output (not beginning with SDL) rather than patching SDL or
suppressing the error. The deployment/API and packaged Mach-O checks stay enabled.

Source-built macOS CMake libraries use @rpath install IDs, unlike the absolute
Homebrew IDs. The developer binaries need the source dependency prefix as a
runpath; the bundler must resolve @rpath against that prefix. Packaging removes
absolute build runpaths before smoke tests, so a runner's existing build tree
cannot mask a missing app dependency. Final bundle uses its own Frameworks path.

Run 46259553384 ARM64 passes Sierra fallback and all 26 GUI tests, then packaging
finds @rpath/png.framework/Versions/1.6.47/png. Inspection of pinned libpng's
CMakeLists confirms PNG_FRAMEWORK defaults ON on Apple; the packager deliberately
handles dylib dependencies, not arbitrary framework layouts. Set the supported
PNG_FRAMEWORK=OFF option while retaining PNG_SHARED=ON; this preserves PNG APIs
and yields the normal dylib format consumed by the existing dependency bundler.

Intel source-dependency run 46259409842 reaches SDL compilation with minimum
10.12 and correctly rejects three unguarded CAMetalLayer.displaySyncEnabled
setters (10.13 API). Exact pinned source was inspected and a patch applies
cleanly to its SHA-256 0fec98b769879142333023588c5833f483978a88aeaa1d1ee57c255df7eacfc3.
The patch guards setters with @available, preserving native always-synchronized
Sierra behavior and returning unsupported for disabling VSync there. It keeps
Metal compiled and retains existing behavior on newer OS versions. Strict API
availability checks stay enabled; full Intel dependency rebuild is pending.

ARM source-built package run 46260095347 passes 26/26 then deployment validation
incorrectly reports OS versions ['11.0', '1167.5']. LC_BUILD_VERSION contains both
minos and a nested linker-tool version: only minos is the OS minimum. The checker
now reads minos for LC_BUILD_VERSION and version for LC_VERSION_MIN_MACOSX.
A regression fixture includes linker 1167.5, SDK 15.5, source 26.6 and real OS 11;
it still rejects OS 11 against a 10.12 target. Local parser regression passes.

Intel run 46260271236 passes the patched SDL/dependency build and compiles the
original sources, then strict runtime compilation catches host GetSystemTimeAsFileTime
using timespec_get (macOS 10.15). Replace it with CLOCK_REALTIME clock_gettime,
available at the requested 10.12 minimum; keep nanosecond FILETIME conversion
and use time() as a seconds-precision fallback if the clock fails. Runtime
availability checks remain errors, so further newer APIs cannot silently ship.

ARM run 46281042636 passes 26/26 and validates FM/G minimum 11.0. The next check
correctly finds the codec dylib's own install ID still pointing into build/ci.
The bundler had normalized IDs only for Frameworks libraries, leaving the
original codec in Contents/MacOS unchanged. Normalize every bundled dylib:
Frameworks uses @rpath/name; executable-adjacent libraries use @loader_path/name.
Do not exempt absolute codec IDs from the final dependency/path validation.

User requested automatic dated public releases like linux-chromium-mv2-patcher.
Inspected that workflow's Tallinn date and immutable published daily releases.
The replacement publisher validates the four asset checksums before any GitHub
mutation, resumes same-commit drafts, preserves published releases/tags, and
refuses cross-commit draft/tag mismatches. Seven isolated mock-CLI scenarios pass,
including upload interruption and corrupted payload prevention. These verify
publisher control flow only; actual GitHub publication still requires a green
four-target workflow and is not claimed from the mocks.

Intel run 46281694226 passes all 26 tests and deployment checks for FM/G, codec,
SDL, Cairo, Expat, Fontconfig and FreeType at 10.12, then catches Homebrew
libintl.8.dylib with minimum 14.0. Exact pinned Fontconfig source probes optional
intl unconditionally with required:false, and its fallback hardcodes /usr/local
(which exists on Intel Homebrew), even with NLS disabled. Make this dependency
respect required:opt_nls. Existing disabled internal Fontconfig NLS/tool policy
is unchanged; original 7-Zip's 92 translations remain included. Do not rewrite
the offending dylib's minimum or waive package validation. Updated build pending.

Run 46283049647 now passes all four targets, including Intel 26/26 and complete
10.12 Mach-O checks. Release asset hashes pass, but create-release receives 403
with Contents:write. Its target b07e697 has an older workflow tree than current
main d1f934d. GitHub's Create Release API documents that such workflow changes
need workflow authorization unavailable to GITHUB_TOKEN. Do not request a PAT
or relabel newer binaries: publisher first compares main HEAD to GITHUB_SHA and
leaves obsolete runs' artifacts intact, publishing only the current main. Added
an eighth mock scenario proving stale runs perform no release mutations. Actual
publication from current HEAD remains pending; no release success is assumed.

Resolution: run 46283307955 (d1f934d) succeeds in all four platform jobs and
actual GitHub release publication. Its workflow tree still matched current
main, so contents:write sufficed without a PAT. Release 29112026 is public,
tag matches source SHA, all four public asset digests match downloaded
SHA256SUMS. Intel's optional libintl no longer appears; all ten app Mach-O files
meet 10.12 and all ten ARM files meet 11.0. The subsequent stale-run guard's
eight isolated cases also pass. Do not repeat the SDK/package audit absent a
new failure; retain the explicit oldest-OS runtime and GUI/ABI limitations.

Publication fixture isolation: explicitly set mock GITHUB_REF_NAME=main, temporary
GITHUB_STEP_SUMMARY and fixture tokens. Otherwise a PR's ref changes fake API
lookup behavior, and the mock publisher could write fake test/repo links to the
real caller job summary. Eight cases also pass with an inherited PR ref and a
sentinel caller summary; that summary remains unchanged. Production publisher
behavior is unchanged. No native SDK audit needs repeating for this fixture fix.


2026-12-06 overwrite/drop defects:
- Reproduced exit -11 with a one-file ZIP collision, old bytes intact. GDB shows
  two native threads in upload_frame on the same Window/Cairo frame, from the
  progress loop and worker AskOverwrite modal loop. Serializing only a button
  would miss the cause: runtime UI APIs now execute on SDL's main thread, with
  synchronous worker requests and callback servicing while main waits for workers.
- First post-fix input timed out because the diagnostic clicked x=60 outside Yes;
  DUMP established Yes bounds x=150..246, y=273..299. Correct actual mouse clicks
  pass all six original choices; Cancel must return original user-break 255.
- RegisterDragDrop was unsupported and no SDL_DROP path existed. Added incoming
  batch IDataObject/CF_HDROP -> original DragEnter/Drop. First create/cancel worked,
  but archive update exposed fake ChildWindowFromPointEx (first child). Correct
  child hit testing then exposed missing LVM_HITTEST: default 0 caused exception
  in CDropTarget::PositionCursor on an empty list. API trace and catch-throw GDB
  confirm this. Correct hit testing returns -1 for empty/out-of-range regions.
- Real Xdnd helper initially searched only legacy WM_NAME; SDL uses UTF-8
  _NET_WM_NAME. Corrected helper and byte assertions pass actual X11 selection.
  gamescope can exit 0 even when its child fails: require explicit child PASS and
  archive byte evidence, never use compositor exit status alone.
- Wayland diagnostics first failed SDL init, not the program operation: gamescope
  needs --expose-wayland for native clients. With that flag all overwrite/drop
  cases pass. Do not retry application changes for a missing private backend.
- Complete glibc CTest: 31/31, 96.47 s. Extra tar.gz/zst and folder-target cases,
  private native Wayland video, real X11 Xdnd and stock Wine overwrite pass.
  Native Wayland source-to-target drag protocol, outgoing drags, cross-platform
  rebuilds and exhaustive threading lifetime audit are not proven by these checks.

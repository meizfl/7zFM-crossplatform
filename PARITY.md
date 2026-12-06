# Parity status — 2026-12-06

The project is **not complete** under TASK.md. Latest Linux glibc evidence is
31/31 CTest groups, including overwrite crash and incoming drop regressions.
Private native-backend and stock-reference comparisons are recorded below.
This file distinguishes backend operation checks from actual SDL input and
native drag-protocol checks; it does not claim complete platform/UI parity.

## Current work / resume here

Current user defects: extraction overwrite SIGSEGV and incoming file drops.
A small conflicting ZIP reproduced SIGSEGV before replacement; GDB showed
main/progress and extraction/modal threads simultaneously uploading the same
Cairo/SDL frame. Runtime UI calls from workers now marshal to SDL's main thread;
main thread waits service pending SDL callbacks. Original overwrite handlers and
codec/file operation code remain unchanged.

Linux glibc: complete 31/31 CTest groups pass (96.47 s), plus extended overwrite
and drop reruns. Mouse Yes/No/Yes-All/No-All/Rename/Cancel, tar.gz/tar.zst conflict
extraction, Unicode multi-file drop/create/cancel, folder-row targeting and open
ZIP update all have byte checks. Same cases pass on real Wayland video in a
private headless compositor. A real X11 Xdnd URI selection also reaches original
7-Zip and creates a byte-verified archive. Stock provided 7zG was compared under
private headless Wine: six buttons and Yes result/exit 0 match.

Incoming SDL batches now use typed IDataObject/IDropTarget contracts and original
7-Zip target logic. ChildWindowFromPointEx and ListView_HitTest now identify the
actual child/item instead of returning the first child/item 0. Incoming operation
is copy only. Outgoing drags, full drag-over feedback and native Wayland protocol
source handshakes remain unverified/unsupported. Do not mark full DnD parity.
These new changes have not yet been rebuilt/tested on musl, macOS or Windows.
Keep separate 7zG, native decorations and no resources.dll. Existing IR/ABI and
Windows shared-GUI debt remains. Prior CI/release work below is historical.

### Historical checkpoint, 2026-11-29

Latest confirmed static Linux evidence: Alpine/musl ELF and embedded separate
7zG have no PT_INTERP or DT_NEEDED. A copy of only the final 7zFM into an empty
folder creates/extracts a Unicode 7z archive with exact bytes through its embedded
worker, without creating adjacent files. Payload is verified/extracted to an
owner-only content-addressed application cache. This is real static linkage,
not AppImage; full musl regression and CI artifacts are still pending.
Host glibc regression baseline: 29/29 passed (88.54 s).
Actions fix commit be30b68 runs at 46255646592; monitor until all jobs finish.

User focus is now GitHub Actions. Required output is one **static musl ELF**
on Linux (not AppImage), one portable EXE on Windows, and .app for macOS Intel
and ARM. First push 2045ab9 started run 46209347462; all four jobs failed during
dependency setup. Fixes are prepared; true musl linking/standalone verification
is in progress. Do not claim stable CI packages until jobs and artifacts pass.

Dropdown second-click reopen was reproduced as mouse-down cancellation followed
by mouse-up reopening. Suppress only the release of that same combo click; actual
SDL open/close/reopen, Escape and Unicode-parent mouse/keyboard cases passed.
Original static codec registration also passes the full archive roundtrip test
on glibc; musl now links those same codecs in rather than loading 7z.so.

Address arrow now opens a generic native ComboLBox at full address width.
Original CBN_DROPDOWN builds rows/icons/indentation; native CBEM insert/get/set
and standard selection messages store them. Actual SDL arrow-click, white-panel
pixel checks, Escape and mouse/keyboard Unicode-parent navigation pass. First
capture exposed blank POSIX root labels after upstream trailing-slash removal;
new display-only root fallback keeps their path unchanged. Real Wayland popup,
scrollbar dragging, virtual Documents/Network bindings need further checks.


Latest UI baseline: **28/28 CTest groups passed (80.17 s)** on Linux x86_64.
Filesystem Properties defaults to a compact Windows-style General page with
real values, icon, separators, rename/read-only Apply and Cancel. Settings has
Windows General / 7-Zip detailed list radios; both choices persist across real
OK/restart input tests. Archive properties keep the original list. Multiple
filesystem selections still use the list; directory totals, application chooser,
Hidden/Archive attribute editing and complete shell/type metadata remain gaps.
New page strings currently cover English/Ukrainian/Russian, with English fallback.

Stock EXE hidden Wine test confirms: no selection leaves Info enabled but opens
no properties window; selecting a file opens one. Native handling now matches.
Confirmation MessageBox uses shared SDL/Cairo controls, localized Yes/No/Cancel,
Escape and Tab/Return. Actual Yes moves exact temporary folder bytes and metadata
to isolated XDG Trash. General modal loops now translate control characters,
fixing Ctrl+A and editing in property sheets. Two old archive tests needed
explicit completion-message acknowledgement after dialogs stopped auto-closing.

GitHub Actions matrix/package preparation is underway for Windows/Linux x86_64
and macOS x86_64/arm64. Mach-O About object compilation verified locally after
removing COFF COMDAT/DLL attributes; complete macOS binaries remain unverified.
Linux bundled archive builds and passes installed smoke. See DOC/CI-Builds.md.
Address dropdown is the next live user defect; do not drop it behind CI work.

Latest requested About change: the dialog now displays the compiled UTC build
date rather than upstream MY_DATE. Current rebuilt binary shows 2026-11-29.
SOURCE_DATE_EPOCH is honored; unchanged generated headers preserve incremental
builds. Linux build succeeded; focused build-date + actual SDL About tests passed
(2/2, 1.48 s). Existing full baseline remains 26/26; it was not rerun for this
localized text/build change. Windows build-time header wiring is untested.

**Scope remains every original function/button in TASK.md.** Latest successful
baseline: **24/24 CTest groups (57.47 s)**, plus real isolated KWin/Wayland resize
and real isolated X11/Zenity file-selection/cancel tests. This is still a partial
bootstrap with major architecture/platform/theme/UI gaps, not completion.

Verified new Unix archive cases: exact file/directory/dangling/Unicode symlink
targets, hard-link identity, executable modes, overwrite of existing links, and
tar.gz/tar.xz/tar.zst two-layer byte/link/mode integrity. Native reparse GET/SET
uses explicit LE decoding and native handle-path tracking; other NT controls
return unsupported. Archive creation/link-metadata API coverage remains pending.

About now has the original embedded logo and both mouse-tested website/OK
buttons. Properties values/autosize work, but the internal ListView fallback is
not the stock shell General Properties dialog and remains a known mismatch.
Cursor reset between splitter/list/Edit is mouse-tested. Editor three browse
buttons persist chosen paths via real OK/restart.

**Immediate next UI work from latest user screenshots:** toolbar hover/pressed
frames and tooltips, address ComboBoxEx path/tree dropdown, status-bar pane text,
full shell General Properties equivalent, correct type icons and matched geometry.
Keep main-window resize visual smoothness unverified beyond the matching-buffer
invariant; tab-driven Options growth is fixed. Continue all dialog/button/error
paths and the broader TASK matrix; do not equate the test count with completeness.

1. **P0 Up toolbar — implemented, regression running.** Real SDL click reproduced
   the no-op: Rebar forwarded WM_NOTIFY but swallowed WM_COMMAND. Shared Rebar
   now forwards both. Directory/Unicode-parent and archive-level cases pass, including establishing
   the internal-archive starting state via actual address input. All Up cases pass; latest baseline is 18/18 (46.25 s).
2. **Resize/move jerks — BROKEN / under diagnosis.** User confirms both main and
   Options windows. This remains unresolved; do not lose it behind newer P0 work. Actual Options tab switching reproduced growth 490x559 to
   490x569: content expands to root height minus 68 but activation added 78.
   The shared-bounds fix passes `tools/test_sheet_geometry.py` (four actual SDL tab snapshots remain identical).
   Main-window movement during resize remains untraced; do not claim it fixed.
3. **Options borders and language layout — partial, verified reported cases.**
   Resource WS_BORDER/WS_EX_CLIENTEDGE now paint shared Edit/ListView borders;
   regular ComboBox has its visible outline. Three Editor fields, 7-Zip list
   bottom/right and ComboBox edges pass pixel checks. STATIC now renders CR/LF
   as top-aligned, wrapped paragraphs respecting SS_NOPREFIX. Three language-info
   lines pass pixel checks; current Ukrainian screenshot has no newline squares.
4. **Address input — PARTIAL.** Actual SDL click/Ctrl+A/Unicode/Enter/Escape,
   copy/cut/paste, Delete selection, Shift+Home, Shift+Left replacement and
   selection painting pass. UTF-16 message indices, Ctrl-word navigation, undo,
   IME and some read-only semantics remain incomplete.
5. **File/Open — PARTIAL.** Actual SDL File-menu mouse route selects a Unicode
   ZIP or cancels. Real Linux X11/Zenity ZIP selection and Escape passed in a
   private headless compositor. Normalize empty-string callback on cancellation;
   without this the app tried to open an empty filename and showed an error.
   Wayland portal and other browse entry points still require real tests.
6. Latest build includes generic SDL test-window selection/geometry snapshots.
   Test-only hooks drive events, not original application command handlers.
   Actual SDL F2/Ctrl+A/Unicode/Enter rename passes byte and old-name checks.

## Evidence and limits

Latest successful baseline including input, context menu, marquee and options geometry:
19 CTest groups passed on native Linux x86_64, SDL dummy. Tests are
`tools/test_native_gui.py`, `tools/test_native_commands.py`, smoke and six
options-page initialization checks. This does not establish full UI parity.
See /tmp/7zip-ctest.log for the newest run (which may replace that baseline).

| Feature | Expected / current behavior | Status | Check / last result |
|---|---|---|---|
| Original GUI/business logic | Original C++ source and RC resources compile; compatibility incomplete | PARTIAL | Native GUI builds/runs in baseline |
| Separate 7zG | 7zFM launches native child with original mapping/event protocol | VERIFIED | GUI create/extract roundtrip and child-process log |
| Embedded resources | No external resources.dll | VERIFIED | Removed obsolete generated DLLs; installed smoke without it |
| System decorations | SDL/system titlebar, original application icon | PARTIAL | User screenshot confirms system title and 7z icon; other OS untested |
| Text antialiasing | Cairo grayscale AA in native text paths | VERIFIED | Screenshot glyph crop had intermediate grayscale levels |
| Valid UTF-8 POSIX paths | No synthetic Z: prefix | VERIFIED | GUI/roundtrip tests use actual paths |
| Arbitrary non-UTF-8 names | Preserve raw Unix filenames | NOT IMPLEMENTED | SDL iconv path conversion can fail |
| Menu/tool buttons | All active actions through real input | PARTIAL | Right-click opens original file menu and Properties;  All seven toolbar mouse routes exercised: Add/Test/Extract with native worker and integrity checks; Copy/Move/Delete effects; Info dialog initialization. Many menu actions remain untested |
| File → Open picker | System chooser, original archive binding | PARTIAL | Actual SDL File menu mouse route: Unicode archive selection and cancel pass; real X11/Zenity selection and Escape pass in private compositor; Wayland portal remains unverified |
| Address typing/navigation | Focus, input, paste, Enter, Escape | PARTIAL | Actual SDL click/Ctrl+A/Unicode/Enter/Escape pass; copy/cut/paste/Delete-selection pass |
| Parent/root navigation/history | Original folder logic | PARTIAL | Actual SDL Up passes for Unicode directory, archive internal parent and leaving archive root; history remains unverified |
| Two panels/splitter | Original app logic, generic resizing | PARTIAL | Not exercised through SDL input |
| Selection/Ctrl/Shift/all/invert | Original command logic + partial list state | PARTIAL | Exact-subset marquee Copy, Ctrl-click, Shift/Down focus and Escape restore pass; stationary autoscroll and broader modes pending |
| List modes | Report/list/small/large semantics | PARTIAL | Painter largely report-specific |
| Sort/columns/scroll | Generic list messages and partial mouse handling | PARTIAL | Manual source audit; full interaction unverified |
| Resize toolbar | Repaint full width on grow/shrink | VERIFIED | 800→1200→640→1400, sampled pixels in toolbar right area |
| Create file/folder | Original handlers, Unicode name | PARTIAL | Filesystem result verified by WM_COMMAND test; actual button path pending |
| Copy | Exact bytes and retained source | PARTIAL | Unicode-file effect verified by actual SDL toolbar click |
| Move | Exact bytes, removed source, empty list repaint | PARTIAL | SDL toolbar test covers prior negative-scroll SIGSEGV |
| Rename | Original inline label edit | PARTIAL | Actual SDL row click/F2/Ctrl+A/Unicode/Enter renamed the file; bytes and old-name removal verified |
| Delete/Trash | Confirmation and recoverable native Trash | PARTIAL | SDL toolbar click, confirmation and temporary XDG Trash byte comparison verified on Linux |
| Properties | Stock shell General Properties equivalent | PARTIAL | Internal fallback values/autosize pass; General UI/attribute editing still missing |
| Clipboard | Original text operations, incomplete Edit behavior | PARTIAL | Actual SDL Unicode copy/cut/paste verified in address Edit; file clipboard remains unverified |
| Drag/drop | Native bridge to original target/source semantics | PARTIAL | Incoming file batches use original target, create/update/cancel/folder paths verified; real X11 and SDL Wayland routing verified; outgoing DoDragDrop and full hover/effect feedback remain unsupported/unverified |
| External open/view/edit | Native association or configured executable | PARTIAL | Test opener really spawned and recorded selected path |
| Long paths / install Unicode path | Correct UTF-16 ↔ UTF-8 | PARTIAL | New GetModuleFileNameW fix unverified; >MAX_PATH not tested |
| File security / links | Native equivalents where possible | PARTIAL | Tar symlink/hard-link/mode extraction and overwrite pass; creation and broader metadata pending; token/ACL unsupported |
| ZIP and 7z core operations | Original codecs, exact data | PARTIAL | Worker create/test/extract verified, not every format/action |
| Encrypted 7z | Password + encrypted headers | VERIFIED | Test password roundtrip and independent 7z validation |
| Multi-file ZIP | Concurrency and per-file integrity | PARTIAL | 40-file 4-thread byte-integrity regression passed |
| tar.gz | Both layers decoded and original bytes restored | VERIFIED | Original worker + independent validation |
| tar.zst reading | Independent zstd fixture, tar layer extraction | VERIFIED | Original decoder + byte comparison |
| zstd encoding | Match capabilities of provided source | BLOCKED | This source distribution has decoder, not optional encoder |
| Archive update/delete/rename | All supported original operations | PARTIAL | Original code compiled; end-to-end cases not checked |
| Nested/password/corrupt/volumes/cancel | Correct dialogs and results | PARTIAL | Most error and cancellation flows unverified |
| Options pages | Six original page handlers/templates | PARTIAL | Initialization checks pass in baseline; settings/pickers unverified |
| Options visual parity | Original tab geometry/colors/disabled/focus | PARTIAL | Shared page bounds removed short-page rectangle; border/language pixel checks pass; full reference comparison pending |
| Languages | Original translations + persisted choice | PARTIAL | 92 files packaged; Ukrainian auto-selection screenshot verified; choice persistence pending |
| Help | Local original help pages | PARTIAL | Case-normalized original topic verified; native browser manual check pending |
| API dispatcher inventory | No missing direct import handlers | VERIFIED | 288 names matched, **not** proof of implementation semantics |
| Optional API lookup | Same typed native thunks for GetProcAddress | PARTIAL | Added dynamic table; optional names outside table remain absent |
| Error returns | No fake success for unsupported native features | PARTIAL | 21 explicitly unsupported contracts in win32-audit.json |
| Dark/light/auto themes | Shared semantic theme roles, persistence | NOT IMPLEMENTED | Borrowed inversion-based theme is unsuitable for TASK.md |
| HiDPI | Correct geometry and input at arbitrary scale | PARTIAL | DPI helpers exist; matrix not exercised |
| Cleanup/threading | No leaks/races/deadlocks | PARTIAL | File/event/find/thread-list races partially fixed; sanitizer audit pending |
| Native ABI portability | Native typed APIs across pointer widths/endian | BROKEN | Current LLVM IR/CPU transport bridge is guest-layout dependent |
| One GUI on every OS | SDL3/Cairo on Windows too | BROKEN | Current Windows CMake target still uses original Win32 GUI |

All TASK.md functions not yet individually enumerated remain PARTIAL or NOT
IMPLEMENTED; absence from this table is not approval or successful parity.
Next expansion must enumerate menu commands/controls from original resources
and attach actual SDL-input scenarios to each active item.

CI packaging evidence (2026-11-29): run 46257146084 verifies Linux static musl
single-file output (29/29 plus embedded-worker byte checks) and Windows portable
EXE packaging with native worker ZIP byte checks and FM startup/close. Windows
shared SDL/Cairo GUI remains BROKEN. macOS reaches native runtime (25/26 tests;
remaining test uses incorrect fixed path depth); app packaging not yet verified.

Actions run 46257941536 is green for all four architectures: Linux 29/29 plus
static-single-file checks, macOS Intel and ARM 26/26 plus bundled-app startup,
Windows worker byte checks/startup and portable EXE packaging. Those macOS
artifacts target 15.0. The user subsequently requires Intel 10.12 and ARM 11;
new source-built dependencies, matching app minimum and Mach-O checks are
prepared. Compatibility with those oldest OS versions is not proven by a run
on macOS 15. Sierra also needs the native microsecond file-time fallback because
futimens/utimensat were introduced in 10.13. Updated target builds are pending.

Release automation now follows the user's daily-release reference: DDMMYYYY
in Europe/Tallinn, main pushes/manual runs and daily 01:45 UTC schedule. Public
release waits for all four targets, checks all asset hashes, stages a draft and
publishes only after upload succeeds. Published daily tags/assets stay intact;
same-commit draft uploads can resume. This publication policy does not imply
complete functional/architectural parity; release notes disclose known gaps.

Daily builds use a shared workflow-start SOURCE_DATE_EPOCH rather than source
commit time: the user-requested About build date must advance on a new day's
build even if no code changed. Release date is derived from the same timestamp
in Europe/Tallinn; About retains its documented UTC date. All targets share it.

Published release 29112026 is confirmed from all-green run 46283307955:
Linux 29/29 plus static standalone checks; both macOS architectures 26/26 plus
signed app/target verification (Intel 10.12, ARM 11); Windows worker byte checks,
FM startup/close and portable EXE packaging. Public release/tag/manifest hashes
are verified. This establishes packaging/publication, not complete UI/API parity.
Oldest macOS runtime versions, Finder Trash/native chooser UI, full Windows
SDL/Cairo parity and architecture-independent ABI remain unverified or BROKEN.

# Development rules

`TASK.md` is the authoritative specification. Do not reduce its requirements.
User instructions in the conversation take precedence, including invisible tests,
native system decorations, text antialiasing, separate 7zG, and no resources.dll.

Before continuing, read `PARITY.md`, `PLATFORM_SUPPORT.md`, and
`FAILED_APPROACHES.md`, inspect the current source and latest test results.
Do not repeat a completed audit without new evidence.

## Workflow

1. Reproduce one concrete defect; trace SDL input through the control, Win32
   message/notification, original handler, operation, and final state.
2. Establish original behavior from source and the provided reference EXE.
3. Fix the shared semantic cause, not individual button symptoms.
4. Build successfully before running tests. Use fail-fast command sequences.
5. Verify the actual result and add a regression. Direct WM_COMMAND injection
   verifies an operation but does not verify mouse/keyboard event routing.
6. Update parity, platform evidence, and failed approaches before changing topic.
   If two attempts fail, use traces/debugger/minimal reproduction before retrying.

Priorities: P0 commands/input/crashes/data integrity; P1 complete controls and
features; P2 visual parity; P3 semantic themes/HiDPI; P4 release stabilization.
Portability is mandatory at every stage.

## Architecture

Keep original 7-Zip business logic and resources. Preserve separate 7zFM/7zG and
original codec algorithms. Use one SDL3/Cairo GUI/runtime across platforms,
including Windows. Isolate native system adapters. No Wine/runtime emulation,
Qt frontend, guest-register ABI dependency, fixed pointer width/endian/page-size
assumptions, closed architecture lists, fake success, or disabled features used
to conceal missing implementations. The current IR bridge violates several of
these requirements; document rather than conceal this debt.

Use typed native API contracts and explicit little-endian resource readers.
Use feature detection and portable fallbacks; preserve optional original SIMD.
Theme colors belong to semantic roles, not scattered RGB constants/inversion.
Do not duplicate controls for themes/platforms or hardcode one screen geometry.

## Verification and safety

All tests use temporary data and isolated profiles. Never show test windows on
the user's desktop. Use SDL dummy or a private headless compositor with the
inherited DISPLAY/WAYLAND_DISPLAY removed. Never run reference Wine directly
on the user desktop. Native file-dialog tests must supply controlled selections;
SDL dummy alone does not prevent an external portal/Zenity window from opening.
Do not mutate user files/configuration during tests.

Do not claim complete API semantics from dispatcher-name coverage, full UI
parity from command tests, or platform support from compilation alone. Record
unverified and unsupported functionality explicitly using TASK.md statuses.
Do not update visual references to hide regressions. Do not destroy Git history
or user modifications. This checkout currently has no usable Git metadata.

cmake_minimum_required(VERSION 3.20)
project(7zip_portable_gui LANGUAGES C CXX)
find_package(Python3 REQUIRED COMPONENTS Interpreter)
include(CTest)
if(BUILD_TESTING)
  add_test(NAME build_date COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_build_date.py")
endif()
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(Z7_GUI_JOBS 4 CACHE STRING "Parallel original-source compiler jobs")
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${CMAKE_SOURCE_DIR}/tools/build_original_gui.py")
if(APPLE)
  execute_process(COMMAND brew --prefix mingw-w64 OUTPUT_VARIABLE Z7_MINGW_PREFIX OUTPUT_STRIP_TRAILING_WHITESPACE ERROR_QUIET)
endif()
find_path(Z7_MINGW_INCLUDE NAMES windows.h PATHS
  /usr/x86_64-w64-mingw32/include
  "${Z7_MINGW_PREFIX}/toolchain-x86_64/x86_64-w64-mingw32/include"
  "${Z7_MINGW_PREFIX}/x86_64-w64-mingw32/include"
  DOC "MinGW headers used to preserve Win32 data layouts on POSIX")
execute_process(COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/build_original_gui.py"
  --cmake-manifest "${CMAKE_BINARY_DIR}/original-sources.cmake"
  COMMAND_ERROR_IS_FATAL ANY)
include("${CMAKE_BINARY_DIR}/original-sources.cmake")
if(WIN32)
  enable_language(RC)
  # The Windows target uses the original Win32 implementation, unchanged.
  file(MAKE_DIRECTORY "${CMAKE_BINARY_DIR}/sdk-case")
  if(MINGW)
    execute_process(COMMAND "${CMAKE_C_COMPILER}" -print-sysroot OUTPUT_VARIABLE Z7_SYSROOT OUTPUT_STRIP_TRAILING_WHITESPACE)
    execute_process(COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/build_original_gui.py"
      --output "${CMAKE_BINARY_DIR}" --sdk "${Z7_MINGW_INCLUDE}" --prepare-sdk COMMAND_ERROR_IS_FATAL ANY)
  endif()
  add_custom_target(7zip_build_date
    COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/build_date.py"
      "${CMAKE_BINARY_DIR}/build-date/7zBuildDate.h"
    BYPRODUCTS "${CMAKE_BINARY_DIR}/build-date/7zBuildDate.h"
    VERBATIM)
  add_executable(7zFM WIN32 ${Z7_ORIGINAL_SOURCES} CPP/7zip/Bundles/Fm/resource.rc)
  add_dependencies(7zFM 7zip_build_date)
  target_include_directories(7zFM PRIVATE "${CMAKE_BINARY_DIR}/build-date" "${CMAKE_BINARY_DIR}/sdk-case" "${CMAKE_SOURCE_DIR}/CPP/7zip/Bundles/Fm")
  target_compile_definitions(7zFM PRIVATE UNICODE _UNICODE Z7_LANG Z7_EXTERNAL_CODECS Z7_DEVICE_FILE)
  target_link_libraries(7zFM PRIVATE comctl32 htmlhelp comdlg32 mpr gdi32 ole32 oleaut32 uuid shell32 advapi32 user32)
  execute_process(COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/build_original_gui.py"
    --bundle worker --cmake-manifest "${CMAKE_BINARY_DIR}/worker-sources.cmake" COMMAND_ERROR_IS_FATAL ANY)
  include("${CMAKE_BINARY_DIR}/worker-sources.cmake")
  add_executable(7zG WIN32 ${Z7_ORIGINAL_SOURCES} CPP/7zip/UI/GUI/resource.rc)
  target_include_directories(7zG PRIVATE "${CMAKE_BINARY_DIR}/sdk-case" "${CMAKE_SOURCE_DIR}/CPP/7zip/UI/GUI")
  target_compile_definitions(7zG PRIVATE UNICODE _UNICODE Z7_LANG Z7_EXTERNAL_CODECS Z7_DEVICE_FILE)
  target_link_libraries(7zG PRIVATE comctl32 htmlhelp comdlg32 gdi32 ole32 oleaut32 uuid shell32 advapi32 user32)
  install(TARGETS 7zG RUNTIME DESTINATION .)
  execute_process(COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/build_original_gui.py"
    --bundle codecs --cmake-manifest "${CMAKE_BINARY_DIR}/codec-sources.cmake" COMMAND_ERROR_IS_FATAL ANY)
  include("${CMAKE_BINARY_DIR}/codec-sources.cmake")
  add_library(7z SHARED ${Z7_ORIGINAL_SOURCES} CPP/7zip/Archive/Archive2.def CPP/7zip/Bundles/Format7zF/resource.rc)
  set_target_properties(7z PROPERTIES PREFIX "")
  target_compile_definitions(7z PRIVATE UNICODE _UNICODE Z7_EXTERNAL_CODECS Z7_DEVICE_FILE)
  target_include_directories(7z PRIVATE "${CMAKE_BINARY_DIR}/sdk-case" "${CMAKE_SOURCE_DIR}/CPP/7zip/Bundles/Format7zF")
  target_link_libraries(7z PRIVATE oleaut32 advapi32 uuid)
  install(TARGETS 7z RUNTIME DESTINATION . LIBRARY DESTINATION .)
  install(TARGETS 7zFM RUNTIME DESTINATION .)
elseif(CMAKE_SYSTEM_NAME STREQUAL "Linux" OR APPLE)
  find_package(PkgConfig REQUIRED)
  pkg_check_modules(SDL3 REQUIRED sdl3>=3.2)
  pkg_check_modules(CAIRO REQUIRED cairo cairo-ft freetype2)
  find_program(Z7_CLANG NAMES clang REQUIRED)
  find_program(Z7_WINDRES NAMES x86_64-w64-mingw32-windres windres REQUIRED)
  find_program(Z7_MINGW_LD NAMES x86_64-w64-mingw32-ld REQUIRED)
  if(NOT Z7_MINGW_INCLUDE)
    message(FATAL_ERROR "Set Z7_MINGW_INCLUDE to the MinGW include directory")
  endif()
  set(Z7_NATIVE_OUTPUT "${CMAKE_BINARY_DIR}/native")
  if(APPLE)
    set(Z7_CODEC_NAME 7z.dylib)
  else()
    set(Z7_CODEC_NAME 7z.so)
  endif()
  add_custom_target(7zFM ALL
    COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/build_original_gui.py"
      --output "${Z7_NATIVE_OUTPUT}" --sdk "${Z7_MINGW_INCLUDE}" --jobs "${Z7_GUI_JOBS}"
    COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/build_original_gui.py"
      --bundle codecs --output "${Z7_NATIVE_OUTPUT}/codecs" --sdk "${Z7_MINGW_INCLUDE}" --jobs "${Z7_GUI_JOBS}"
    COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/link_original_gui.py" --bundle codecs --output "${Z7_NATIVE_OUTPUT}/codecs"
    COMMAND "${CMAKE_COMMAND}" -E copy_if_different "${Z7_NATIVE_OUTPUT}/codecs/${Z7_CODEC_NAME}" "${Z7_NATIVE_OUTPUT}/${Z7_CODEC_NAME}"
    COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/build_original_gui.py"
      --bundle worker --output "${Z7_NATIVE_OUTPUT}/worker" --sdk "${Z7_MINGW_INCLUDE}" --jobs "${Z7_GUI_JOBS}"
    COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/link_original_gui.py" --bundle worker --output "${Z7_NATIVE_OUTPUT}/worker"
    COMMAND "${CMAKE_COMMAND}" -E copy_if_different "${Z7_NATIVE_OUTPUT}/worker/7zG" "${Z7_NATIVE_OUTPUT}/7zG"
    COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/link_original_gui.py" --output "${Z7_NATIVE_OUTPUT}"
    COMMAND "${CMAKE_COMMAND}" -E copy_if_different "${Z7_NATIVE_OUTPUT}/7zFM-original" "${CMAKE_BINARY_DIR}/7zFM"
    COMMAND "${CMAKE_COMMAND}" -E copy_if_different "${Z7_NATIVE_OUTPUT}/7zG" "${CMAKE_BINARY_DIR}/7zG"
    COMMAND "${CMAKE_COMMAND}" -E copy_if_different "${Z7_NATIVE_OUTPUT}/${Z7_CODEC_NAME}" "${CMAKE_BINARY_DIR}/${Z7_CODEC_NAME}"
    COMMAND "${CMAKE_COMMAND}" -E copy_if_different "${CMAKE_SOURCE_DIR}/CPP/Windows/SDL/Resources/7z-ui.ttf" "${CMAKE_BINARY_DIR}/7z-ui.ttf"
    COMMAND "${CMAKE_COMMAND}" -E copy_if_different "${CMAKE_SOURCE_DIR}/CPP/Windows/SDL/Resources/7z-uib.ttf" "${CMAKE_BINARY_DIR}/7z-uib.ttf"
    COMMAND "${CMAKE_COMMAND}" -E copy_directory "${CMAKE_SOURCE_DIR}/CPP/7zip/UI/Lang" "${CMAKE_BINARY_DIR}/Lang"
    COMMAND "${CMAKE_COMMAND}" -E copy_directory "${CMAKE_SOURCE_DIR}/CPP/7zip/UI/Help" "${CMAKE_BINARY_DIR}/Help"
    BYPRODUCTS "${Z7_NATIVE_OUTPUT}/7zFM-original" "${Z7_NATIVE_OUTPUT}/worker/7zG"
    USES_TERMINAL VERBATIM)
  if(BUILD_TESTING)
    add_test(NAME original_gui_smoke COMMAND "${Z7_NATIVE_OUTPUT}/7zFM-original"
      "${CMAKE_SOURCE_DIR}/DOC" --smoke-ms 250 --screenshot "${CMAKE_BINARY_DIR}/original-gui.png")
    add_test(NAME original_gui_overwrite_input COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_overwrite_input.py" --bin-dir "${CMAKE_BINARY_DIR}")
    add_test(NAME original_gui_drop_input COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_drop_input.py" --bin-dir "${CMAKE_BINARY_DIR}")
    set_tests_properties(original_gui_overwrite_input original_gui_drop_input PROPERTIES TIMEOUT 120)
    add_test(NAME original_gui_address_dropdown COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_address_dropdown.py" --bin-dir "${CMAKE_BINARY_DIR}")
    set_tests_properties(original_gui_address_dropdown PROPERTIES TIMEOUT 30)
    add_test(NAME original_gui_address_input COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_address_input.py" --bin-dir "${CMAKE_BINARY_DIR}")
    set_tests_properties(original_gui_address_input PROPERTIES TIMEOUT 30)
    add_test(NAME original_gui_list_selection COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_list_selection_input.py" --bin-dir "${CMAKE_BINARY_DIR}")
    set_tests_properties(original_gui_list_selection PROPERTIES TIMEOUT 30)
    add_test(NAME original_gui_marquee_input COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_marquee_input.py" --bin-dir "${CMAKE_BINARY_DIR}")
    set_tests_properties(original_gui_marquee_input PROPERTIES TIMEOUT 30)
    add_test(NAME original_gui_context_input COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_context_input.py" --bin-dir "${CMAKE_BINARY_DIR}")
    set_tests_properties(original_gui_context_input PROPERTIES TIMEOUT 30)
    add_test(NAME original_gui_single_click COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_single_click_input.py" --bin-dir "${CMAKE_BINARY_DIR}")
    set_tests_properties(original_gui_single_click PROPERTIES TIMEOUT 30)
    add_test(NAME original_gui_folder_input COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_folder_input.py" --bin-dir "${CMAKE_BINARY_DIR}")
    set_tests_properties(original_gui_folder_input PROPERTIES TIMEOUT 30)
    add_test(NAME original_gui_parent_input COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_parent_input.py" --bin-dir "${CMAKE_BINARY_DIR}")
    set_tests_properties(original_gui_parent_input PROPERTIES TIMEOUT 30)
    add_test(NAME original_gui_open_input COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_open_input.py" --bin-dir "${CMAKE_BINARY_DIR}")
    set_tests_properties(original_gui_open_input PROPERTIES TIMEOUT 30)
    add_test(NAME original_gui_commands COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_native_commands.py" --bin-dir "${CMAKE_BINARY_DIR}")
    set_tests_properties(original_gui_commands PROPERTIES TIMEOUT 120)
    add_test(NAME original_gui_archive_roundtrip COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_native_gui.py" --bin-dir "${CMAKE_BINARY_DIR}")
    set_tests_properties(original_gui_archive_roundtrip PROPERTIES TIMEOUT 120)
    add_test(NAME original_gui_status_input COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_status_input.py" --bin-dir "${CMAKE_BINARY_DIR}")
    set_tests_properties(original_gui_status_input PROPERTIES TIMEOUT 30)
    add_test(NAME original_gui_toolbar_states COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_toolbar_states.py" --bin-dir "${CMAKE_BINARY_DIR}")
    set_tests_properties(original_gui_toolbar_states PROPERTIES TIMEOUT 30)
    add_test(NAME original_gui_about_input COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_about_input.py" --bin-dir "${CMAKE_BINARY_DIR}")
    set_tests_properties(original_gui_about_input PROPERTIES TIMEOUT 30)
    add_test(NAME original_gui_symlinks COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_symlinks.py" --bin-dir "${CMAKE_BINARY_DIR}")
    set_tests_properties(original_gui_symlinks PROPERTIES TIMEOUT 90)
    add_test(NAME original_gui_cursor_input COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_cursor_input.py" --bin-dir "${CMAKE_BINARY_DIR}")
    set_tests_properties(original_gui_cursor_input PROPERTIES TIMEOUT 30)
    add_test(NAME original_gui_messagebox_input COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_messagebox_input.py" --bin-dir "${CMAKE_BINARY_DIR}")
    set_tests_properties(original_gui_messagebox_input PROPERTIES TIMEOUT 30)
    add_test(NAME original_gui_properties_values COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_properties_input.py" --bin-dir "${CMAKE_BINARY_DIR}")
    set_tests_properties(original_gui_properties_values PROPERTIES TIMEOUT 30)
    add_test(NAME original_gui_editor_browse COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_editor_browse_input.py" --bin-dir "${CMAKE_BINARY_DIR}")
    set_tests_properties(original_gui_editor_browse PROPERTIES TIMEOUT 30)
    add_test(NAME original_gui_sheet_geometry COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_sheet_geometry.py" --bin-dir "${CMAKE_BINARY_DIR}")
    set_tests_properties(original_gui_sheet_geometry PROPERTIES TIMEOUT 30)
    add_test(NAME original_gui_dialog_paint COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/test_dialog_paint.py" --bin-dir "${CMAKE_BINARY_DIR}")
    set_tests_properties(original_gui_dialog_paint PROPERTIES TIMEOUT 30)
    add_test(NAME original_gui_options COMMAND "${Z7_NATIVE_OUTPUT}/7zFM-original" "${CMAKE_SOURCE_DIR}/DOC" --smoke-ms 700 --screenshot "${CMAKE_BINARY_DIR}/options.png")
    set_tests_properties(original_gui_options PROPERTIES ENVIRONMENT "SDL_VIDEO_DRIVER=dummy;Z7_PROFILE=${CMAKE_BINARY_DIR}/test-options-profile;Z7_TEST_COMMAND=900;Z7_TEST_DIALOG_MS=150" TIMEOUT 15)
    foreach(Z7_OPTIONS_PAGE RANGE 1 5)
      add_test(NAME original_gui_options_${Z7_OPTIONS_PAGE} COMMAND "${Z7_NATIVE_OUTPUT}/7zFM-original" "${CMAKE_SOURCE_DIR}/DOC" --smoke-ms 500)
      set_tests_properties(original_gui_options_${Z7_OPTIONS_PAGE} PROPERTIES ENVIRONMENT "SDL_VIDEO_DRIVER=dummy;Z7_PROFILE=${CMAKE_BINARY_DIR}/test-options-${Z7_OPTIONS_PAGE}-profile;Z7_TEST_COMMAND=900;Z7_TEST_DIALOG_MS=100;Z7_TEST_OPTIONS_PAGE=${Z7_OPTIONS_PAGE}" TIMEOUT 15)
    endforeach()
    set_tests_properties(original_gui_smoke PROPERTIES ENVIRONMENT "SDL_VIDEO_DRIVER=dummy;Z7_PROFILE=${CMAKE_BINARY_DIR}/test-profile" TIMEOUT 15)
  endif()
  install(DIRECTORY "${CMAKE_SOURCE_DIR}/CPP/7zip/UI/Lang" "${CMAKE_SOURCE_DIR}/CPP/7zip/UI/Help" DESTINATION bin)
  install(PROGRAMS "${Z7_NATIVE_OUTPUT}/7zG" DESTINATION bin)
  install(PROGRAMS "${Z7_NATIVE_OUTPUT}/7zFM-original" DESTINATION bin RENAME 7zFM)
  install(FILES "${CMAKE_SOURCE_DIR}/CPP/Windows/SDL/Resources/7z-ui.ttf" "${CMAKE_SOURCE_DIR}/CPP/Windows/SDL/Resources/7z-uib.ttf" DESTINATION bin)
  install(FILES "${Z7_NATIVE_OUTPUT}/${Z7_CODEC_NAME}" DESTINATION bin)
else()
  message(FATAL_ERROR "Supported targets: Windows, Linux, macOS")
endif()

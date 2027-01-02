cmake_minimum_required(VERSION 3.28)

project(iwd2r VERSION 0.1.7 LANGUAGES C CXX)
if(APPLE)
    enable_language(OBJCXX) # platform/mac_screen.mm
endif()

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED YES)
set(CMAKE_CXX_EXTENSIONS NO)

if(NOT MSVC)
    add_compile_options(-fsigned-char)
else()
    # The engine and the shims call the classic CRT names (fopen, strncpy,
    # chdir...); compile each project's files in parallel.
    add_compile_definitions(_CRT_SECURE_NO_WARNINGS _CRT_NONSTDC_NO_WARNINGS)
    add_compile_options(/MP)
endif()

# IWD2EE support (docs/iwd2ee.md), a compile-time patch: OFF by default, and
# a default build compiles none of its code. ON defines IWD2R_IWD2EE for every
# target, so the engine, the tests and the oracle runner see the same
# declarations.
option(IWD2R_IWD2EE "Build the optional IWD2EE support (vanilla when OFF)" OFF)
if(IWD2R_IWD2EE)
    add_compile_definitions(IWD2R_IWD2EE)
endif()

# The launcher (launcher/): the program that installs, starts and updates the
# game for players. It needs Dear ImGui, which nothing else uses.
option(IWD2R_LAUNCHER "Build the launcher" OFF)
if(IWD2R_LAUNCHER)
    # A build with the launcher goes to players. Their PC may not have
    # Microsoft's runtime DLLs, so both programs carry the runtime in them.
    set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")
endif()

# The program's icon and version information (platform/windows/), which
# Windows shows in Explorer and the task bar. The target's name is also the
# icon's. The engine asks for neither (platform/win32_stubs.cpp).
function(iwd2r_windows_resources name description)
    if(WIN32)
        get_target_property(program ${name} OUTPUT_NAME)
        if(NOT program)
            set(program "${name}")
        endif()
        set(file "${CMAKE_CURRENT_BINARY_DIR}/${name}.rc")
        configure_file("${PROJECT_SOURCE_DIR}/platform/windows/program.rc.in" "${file}" @ONLY)
        set_property(SOURCE "${file}" APPEND PROPERTY OBJECT_DEPENDS "${PROJECT_SOURCE_DIR}/platform/windows/${name}.ico")
        target_sources(${name} PRIVATE "${file}")
    endif()
endfunction()

function(iwd2r_strict_warnings target)
    if(MSVC)
        target_compile_options(${target} PRIVATE /W4 /WX)
    else()
        target_compile_options(${target} PRIVATE -Wall -Wextra -Werror)
    endif()
endfunction()

include(FetchContent)

set(SDL_SHARED OFF CACHE BOOL "" FORCE)
set(SDL_STATIC ON CACHE BOOL "" FORCE)
set(SDL_TEST_LIBRARY OFF CACHE BOOL "" FORCE)
# libXtst is only used for synthetic input; do not require its dev package.
set(SDL_X11_XTEST OFF CACHE BOOL "" FORCE)
if(APPLE)
    # macOS has no EGL: with GLES on, SDL's offscreen driver makes every
    # window an EGL one and SDL_CreateWindow fails.
    set(SDL_OPENGLES OFF CACHE BOOL "" FORCE)
endif()
FetchContent_Declare(SDL3
    GIT_REPOSITORY https://github.com/libsdl-org/SDL.git
    GIT_TAG release-3.4.18
    GIT_SHALLOW TRUE)
FetchContent_Declare(miniaudio
    GIT_REPOSITORY https://github.com/mackron/miniaudio.git
    GIT_TAG 0.11.25
    SOURCE_SUBDIR iwd2r-header-only
    GIT_SHALLOW TRUE)
FetchContent_Declare(Catch2
    GIT_REPOSITORY https://github.com/catchorg/Catch2.git
    GIT_TAG v3.16.1
    GIT_SHALLOW TRUE)
FetchContent_MakeAvailable(SDL3 miniaudio Catch2)

add_library(miniaudio INTERFACE)
target_include_directories(miniaudio INTERFACE "${miniaudio_SOURCE_DIR}")

add_subdirectory(third_party/zlib)

if(NOT MSVC)
    # The engine was written for VC6, which neither treats signed overflow as
    # impossible nor assumes that pointers of different types never alias. The
    # code relies on both (wrapping timers and hashes, records read through
    # casts), so GCC and Clang must not optimise on those assumptions.
    add_compile_options(-fwrapv -fno-strict-aliasing)
endif()

enable_testing()
list(APPEND CMAKE_MODULE_PATH "${catch2_SOURCE_DIR}/extras")
include(Catch)

# PrivateBuild in the built-in version resource: "iwd2r <version> <commit>".
# Fixed at configure time; reconfigure to refresh the commit.
find_package(Git QUIET)
set(IWD2R_GIT_HASH "unknown")
if(GIT_FOUND)
    execute_process(COMMAND "${GIT_EXECUTABLE}" rev-parse --short HEAD
        WORKING_DIRECTORY "${PROJECT_SOURCE_DIR}"
        OUTPUT_VARIABLE iwd2r_git_hash
        OUTPUT_STRIP_TRAILING_WHITESPACE
        ERROR_QUIET
        RESULT_VARIABLE iwd2r_git_result)
    if(iwd2r_git_result EQUAL 0 AND NOT iwd2r_git_hash STREQUAL "")
        set(IWD2R_GIT_HASH "${iwd2r_git_hash}")
    endif()
endif()
set(IWD2R_VERSION_STRING "iwd2r ${PROJECT_VERSION} ${IWD2R_GIT_HASH}")

add_subdirectory(compat)
add_subdirectory(platform)

# Decompiled engine. Builds with warnings allowed (no iwd2r_strict_warnings).
include(cmake/engine_sources.cmake)
add_library(iwd2r_engine OBJECT ${IWD2R_ENGINE_SOURCES})
target_include_directories(iwd2r_engine PRIVATE
    "${PROJECT_SOURCE_DIR}/src"
    "${PROJECT_SOURCE_DIR}/compat"
    "${PROJECT_SOURCE_DIR}"
    ${ZLIB_INCLUDE_DIRS})
target_link_libraries(iwd2r_engine PRIVATE iwd2r_compat iwd2r_platform ${ZLIB_LIBRARIES})
# Typo-class warnings are errors even in the decompiled engine: an assignment
# used as a condition (`if (rc = SUCCESS)`) leaked a container's deny and froze
# the game after looting (0x5B8180). GCC/Clang report it under -Wparentheses
# (which also asks for brackets around mixed && / || and shift / bitwise
# precedence, spelled out in src/ so the flag stays clean); MSVC as C4706.
if(MSVC)
    target_compile_options(iwd2r_engine PRIVATE /w14706 /we4706)
else()
    # A function that falls off its end is worse here than under VC6, which
    # returned whatever EAX held: GCC and Clang drop the rest of the code.
    target_compile_options(iwd2r_engine PRIVATE -Werror=parentheses -Werror=return-type)
endif()

# The game. A console program for now, so the smoke run's stdout is visible on
# Windows too.
add_executable(iwd2r platform/entry.cpp $<TARGET_OBJECTS:iwd2r_engine>)
target_include_directories(iwd2r PRIVATE "${PROJECT_SOURCE_DIR}")
target_link_libraries(iwd2r PRIVATE iwd2r_platform iwd2r_compat ${ZLIB_LIBRARIES})
if(CMAKE_SYSTEM_NAME STREQUAL "Linux")
    # backtrace_symbols_fd resolves names from the dynamic symbol table.
    target_link_options(iwd2r PRIVATE -Wl,--export-dynamic)
endif()
# The pictures of our start screen (platform/main_menu.h), beside the program.
add_custom_command(TARGET iwd2r POST_BUILD
    COMMAND "${CMAKE_COMMAND}" -E copy_directory "${PROJECT_SOURCE_DIR}/art/menu" "$<TARGET_FILE_DIR:iwd2r>/menu"
    VERBATIM)
if(MSVC)
    # The link map (iwd2r.map) is what tools/truth.py reads to find our
    # functions' RVAs for the Frida differential run.
    target_link_options(iwd2r PRIVATE /MAP)
endif()
iwd2r_strict_warnings(iwd2r)
iwd2r_windows_resources(iwd2r "Icewind Dale II Resurrected")
add_subdirectory(oracle)
add_subdirectory(tests)

# The IEex (IWD2EE script extender) prototype, part of the IWD2EE support
# (the IWD2R_IWD2EE option above): a Lua host and its tests, with the
# vendored LuaJIT 2.1. A default build adds neither directory. docs/ieex/inventory.md.
if(IWD2R_IWD2EE)
    add_subdirectory(ieex)
    # The seam handlers (src/Iwd2eeSeam.h) are part of the engine, so each
    # program made of it links the runtime.
    target_sources(iwd2r_engine PRIVATE "${PROJECT_SOURCE_DIR}/ieex/engine_dump.cpp"
        "${PROJECT_SOURCE_DIR}/ieex/engine_host.cpp"
        "${PROJECT_SOURCE_DIR}/ieex/engine_rules.cpp"
        "${PROJECT_SOURCE_DIR}/ieex/engine_script.cpp"
        "${PROJECT_SOURCE_DIR}/ieex/ui_abilities.cpp"
        "${PROJECT_SOURCE_DIR}/ieex/ui_common.cpp"
        "${PROJECT_SOURCE_DIR}/ieex/ui_fog.cpp"
        "${PROJECT_SOURCE_DIR}/ieex/ui_indicators.cpp"
        "${PROJECT_SOURCE_DIR}/ieex/ui_learn.cpp"
        "${PROJECT_SOURCE_DIR}/ieex/ui_levelup.cpp"
        "${PROJECT_SOURCE_DIR}/ieex/ui_options.cpp"
        "${PROJECT_SOURCE_DIR}/ieex/ui_quickloot.cpp"
        "${PROJECT_SOURCE_DIR}/ieex/ui_screens.cpp"
        "${PROJECT_SOURCE_DIR}/ieex/ui_scrolls.cpp"
        "${PROJECT_SOURCE_DIR}/ieex/ui_input.cpp"
        "${PROJECT_SOURCE_DIR}/ieex/ui_keys.cpp"
        "${PROJECT_SOURCE_DIR}/ieex/ui_reform.cpp"
        "${PROJECT_SOURCE_DIR}/ieex/ui_spellinfo.cpp")
    target_link_libraries(iwd2r_engine PRIVATE iwd2r_luajit)
    target_link_libraries(iwd2r PRIVATE iwd2r_ieex)
    target_link_libraries(iwd2r_tests PRIVATE iwd2r_ieex)
    if(TARGET iwd2r_oracle)
        target_link_libraries(iwd2r_oracle PRIVATE iwd2r_ieex)
    endif()
    # iwd2r's copy of the mod's Lua, beside the executable.
    add_custom_command(TARGET iwd2r POST_BUILD
        COMMAND "${CMAKE_COMMAND}" -E copy_directory "${PROJECT_SOURCE_DIR}/mod/iwd2ee/ieex_override" "$<TARGET_FILE_DIR:iwd2r>/iwd2ee/ieex_override"
        COMMAND "${CMAKE_COMMAND}" -E copy_directory "${PROJECT_SOURCE_DIR}/mod/iwd2ee/iwd2r" "$<TARGET_FILE_DIR:iwd2r>/iwd2ee/iwd2r"
        VERBATIM)
endif()

if(IWD2R_LAUNCHER)
    add_subdirectory(launcher)
endif()

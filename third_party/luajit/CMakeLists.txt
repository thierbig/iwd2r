# LuaJIT 2.1 (MIT, see COPYRIGHT) for the IEex runtime (IWD2R_IWD2EE) only:
# the default build never adds this directory. Upstream
# https://github.com/LuaJIT/LuaJIT.git, branch v2.1, commit
# b82d612fe6d4d9901e63cb9fb9d7ddd201b03180 (docs/THIRD_PARTY.md).
#
# MSVC: msvc.cmake. Elsewhere:
# Built with LuaJIT's own Makefile (src/Makefile), in a copy of this tree
# under the build directory so the source tree stays clean. Exposes the
# imported target iwd2r_luajit (static libluajit.a + the 5.1 C API headers).
#
# Flags:
# - -ffp-contract=off on every file (XCFLAGS reaches host and target): the
#   math.randomseed() seeding in lib_math.c is plain C double arithmetic, and
#   a fused multiply-add (arm64/GCC and clang default to contracting) changes
#   the seeded state, so the math.random sequence would no longer match the
#   LuaJIT 2.0.5 IWD2EE ships. ieex/test_ieex.cpp pins the sequences.
# - The target compiler is CMAKE_C_COMPILER with CMAKE_C_FLAGS (so a -m32
#   preset builds a 32-bit libluajit). buildvm/minilua (HOST_CC) must have the
#   target's pointer size; by default they are built with the same compiler,
#   C flags and linker flags, which is right for native and for -m32 builds
#   on an x86-64 host. A real cross build sets IWD2R_LUAJIT_HOST_CC and
#   IWD2R_LUAJIT_HOST_FLAGS.

if(MSVC)
    include("${CMAKE_CURRENT_SOURCE_DIR}/msvc.cmake")
    return()
endif()

include(ExternalProject)
find_program(IWD2R_MAKE NAMES gmake make REQUIRED)

set(IWD2R_LUAJIT_HOST_CC "${CMAKE_C_COMPILER}" CACHE STRING
    "Compiler for LuaJIT's build-time tools (minilua, buildvm); needs the target's pointer size")
set(IWD2R_LUAJIT_HOST_FLAGS "${CMAKE_C_FLAGS}" CACHE STRING
    "C flags for LuaJIT's build-time tools")
set(IWD2R_LUAJIT_HOST_LDFLAGS "${CMAKE_EXE_LINKER_FLAGS}" CACHE STRING
    "Linker flags for LuaJIT's build-time tools")

# LuaJIT's Makefile stops on macOS without MACOSX_DEPLOYMENT_TARGET: the one
# the rest of the build has, else this system's version, clang's own default.
set(luajit_env "")
if(APPLE)
    set(luajit_macos "${CMAKE_OSX_DEPLOYMENT_TARGET}")
    if(NOT luajit_macos)
        execute_process(COMMAND sw_vers -productVersion
            OUTPUT_VARIABLE luajit_macos
            OUTPUT_STRIP_TRAILING_WHITESPACE
            COMMAND_ERROR_IS_FATAL ANY)
    endif()
    set(luajit_env "${CMAKE_COMMAND}" -E env "MACOSX_DEPLOYMENT_TARGET=${luajit_macos}")
endif()

set(luajit_tree "${CMAKE_CURRENT_BINARY_DIR}/tree")
set(luajit_lib "${luajit_tree}/src/libluajit.a")
cmake_host_system_information(RESULT luajit_jobs QUERY NUMBER_OF_LOGICAL_CORES)

ExternalProject_Add(iwd2r_luajit_build
    SOURCE_DIR "${luajit_tree}"
    DOWNLOAD_COMMAND ""
    # A fresh copy each time the vendored tree may have changed; the
    # Makefile then rebuilds only what is out of date.
    UPDATE_COMMAND "${CMAKE_COMMAND}" -E copy_directory_if_different "${CMAKE_CURRENT_SOURCE_DIR}" "${luajit_tree}"
    CONFIGURE_COMMAND ""
    BUILD_IN_SOURCE 1
    BUILD_COMMAND ${luajit_env} "${IWD2R_MAKE}" -C src -j${luajit_jobs} libluajit.a
        BUILDMODE=static
        "CC=${CMAKE_C_COMPILER}"
        "HOST_CC=${IWD2R_LUAJIT_HOST_CC}"
        "XCFLAGS=-ffp-contract=off"
        "TARGET_CFLAGS=${CMAKE_C_FLAGS}"
        "HOST_CFLAGS=${IWD2R_LUAJIT_HOST_FLAGS}"
        "HOST_LDFLAGS=${IWD2R_LUAJIT_HOST_LDFLAGS}"
    INSTALL_COMMAND ""
    BUILD_ALWAYS 1
    BUILD_BYPRODUCTS "${luajit_lib}"
    LOG_BUILD 1
    LOG_OUTPUT_ON_FAILURE 1)

# The include directory must exist at configure time for the imported target.
file(MAKE_DIRECTORY "${luajit_tree}/src")
add_library(iwd2r_luajit STATIC IMPORTED GLOBAL)
set_target_properties(iwd2r_luajit PROPERTIES
    IMPORTED_LOCATION "${luajit_lib}"
    INTERFACE_INCLUDE_DIRECTORIES "${luajit_tree}/src")
target_link_libraries(iwd2r_luajit INTERFACE m ${CMAKE_DL_LIBS})
add_dependencies(iwd2r_luajit iwd2r_luajit_build)

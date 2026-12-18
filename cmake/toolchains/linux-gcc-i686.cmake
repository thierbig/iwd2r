# 32-bit Linux (i686) with the host's 64-bit GCC in -m32 mode: the IWD2EE
# build's first platform, whose struct layouts match iwd2.exe byte for byte
# (the `sizeof(void*) != 4 || ...` pins hold here as on Win32).
#
# Two setups:
#  - system multilib (g++-multilib / g++-13-multilib installed): nothing
#    else is needed, leave IWD2R_I686_SYSROOT unset or empty.
#  - a user-space extraction of the multilib packages (no root): set
#    IWD2R_I686_SYSROOT (environment or -D) to the directory whose root/
#    holds the `dpkg -x` of g++-13-multilib gcc-13-multilib
#    lib32stdc++-13-dev lib32gcc-13-dev libc6-dev-i386, and whose ldfix/
#    holds a libc.so linker script with absolute paths plus a libstdc++.so
#    symlink (link only). Default: ~/.local/share/iwd2r/refs/i686-sysroot-q5
#    when that exists.
# tools/i686_compile.sh probes whichever applies and skips when neither does.
set(CMAKE_SYSTEM_NAME Linux)
set(CMAKE_SYSTEM_PROCESSOR i686)
set(CMAKE_LIBRARY_ARCHITECTURE i386-linux-gnu)
set(CMAKE_C_COMPILER gcc)
set(CMAKE_CXX_COMPILER g++)

if(NOT DEFINED IWD2R_I686_SYSROOT)
    if(DEFINED ENV{IWD2R_I686_SYSROOT})
        set(IWD2R_I686_SYSROOT "$ENV{IWD2R_I686_SYSROOT}")
    elseif(EXISTS "$ENV{HOME}/.local/share/iwd2r/refs/i686-sysroot-q5/root")
        set(IWD2R_I686_SYSROOT "$ENV{HOME}/.local/share/iwd2r/refs/i686-sysroot-q5")
    else()
        set(IWD2R_I686_SYSROOT "")
    endif()
endif()
set(IWD2R_I686_SYSROOT "${IWD2R_I686_SYSROOT}" CACHE PATH "User-space multilib extraction (empty: system multilib)")
# try_compile projects re-read this file; hand them the choice.
list(APPEND CMAKE_TRY_COMPILE_PLATFORM_VARIABLES IWD2R_I686_SYSROOT)

set(_i686_flags "-m32")
set(_i686_link "-m32")
if(IWD2R_I686_SYSROOT)
    set(_r "${IWD2R_I686_SYSROOT}/root")
    execute_process(COMMAND gcc -dumpversion OUTPUT_VARIABLE _gccver OUTPUT_STRIP_TRAILING_WHITESPACE)
    string(REGEX MATCH "^[0-9]+" _gccmajor "${_gccver}")
    string(APPEND _i686_flags
        " -isystem ${_r}/usr/include/x86_64-linux-gnu/c++/${_gccmajor}/32"
        " -idirafter /usr/include/x86_64-linux-gnu"
        " -idirafter ${_r}/usr/include/x86_64-linux-gnu")
    set(_gcclib "${_r}/usr/lib/gcc/x86_64-linux-gnu/${_gccmajor}/32")
    string(APPEND _i686_link
        " -L${IWD2R_I686_SYSROOT}/ldfix -B${_gcclib} -L${_gcclib}"
        " -B${_r}/usr/lib32 -L${_r}/usr/lib32 -L/usr/lib32")
endif()
set(CMAKE_C_FLAGS_INIT "${_i686_flags}")
set(CMAKE_CXX_FLAGS_INIT "${_i686_flags}")
set(CMAKE_EXE_LINKER_FLAGS_INIT "${_i686_link}")
set(CMAKE_SHARED_LINKER_FLAGS_INIT "${_i686_link}")
set(CMAKE_MODULE_LINKER_FLAGS_INIT "${_i686_link}")

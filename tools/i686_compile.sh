#!/usr/bin/env bash
# Compile-only gate for the 32-bit Linux (i686) preset: builds the objects
# of iwd2r_engine, iwd2r_compat and iwd2r_platform with GCC -m32 (no link
# yet), so every `sizeof(void*) != 4 || ...` layout pin in src/ is checked
# against the exe's 32-bit layout by a second compiler and STL besides
# MSVC. The preset's toolchain is cmake/toolchains/linux-gcc-i686.cmake.
# Passes when every failing pin is a known one (tools/i686_pins.py,
# tools/i686_known_failures.txt) and nothing else fails to compile.
#
# Skips (exit 0, with the reason) when the machine has no 32-bit C++
# toolchain: neither a system multilib (g++-multilib) nor a user-space
# extraction at IWD2R_I686_SYSROOT (default
# ~/.local/share/iwd2r/refs/i686-sysroot-q5, see the toolchain file).
set -u
cd "$(dirname "$0")/.."
skip() { echo "i686 compile: skipped ($*)"; exit 0; }
[ "$(uname -s)" = Linux ] || skip "not a Linux host"
case "$(uname -m)" in x86_64|i?86) ;; *) skip "host $(uname -m) cannot target i686 with -m32" ;; esac
command -v g++ >/dev/null 2>&1 || skip "no g++"
# The same sysroot choice as the toolchain file.
sysroot="${IWD2R_I686_SYSROOT-}"
if [ -z "${IWD2R_I686_SYSROOT+x}" ] && [ -d "$HOME/.local/share/iwd2r/refs/i686-sysroot-q5/root" ]; then
    sysroot="$HOME/.local/share/iwd2r/refs/i686-sysroot-q5"
fi
flags=(-m32)
if [ -n "$sysroot" ]; then
    major=$(g++ -dumpversion | cut -d. -f1)
    flags+=(-isystem "$sysroot/root/usr/include/x86_64-linux-gnu/c++/$major/32"
            -idirafter /usr/include/x86_64-linux-gnu
            -idirafter "$sysroot/root/usr/include/x86_64-linux-gnu")
fi
probe_err=$(printf '#include <cstdio>\n#include <set>\n#include <list>\nstatic_assert(sizeof(void*) == 4, "");\nint main() { return 0; }\n' \
    | g++ "${flags[@]}" -fsyntax-only -x c++ - 2>&1) \
    || skip "no 32-bit C++ toolchain: install g++-multilib, or set IWD2R_I686_SYSROOT to a user-space multilib extraction; g++ -m32 said: $(printf '%s' "$probe_err" | grep -m 1 'error' || printf '%s' "$probe_err" | head -n 1)"
echo "i686 compile: toolchain ${sysroot:-system multilib}"
want=""
command -v ccache >/dev/null 2>&1 && want=ccache
cache=build/linux-gcc-i686/CMakeCache.txt
# The toolchain's flags are fixed at the first configure, so a different
# sysroot needs a fresh one; a different ccache launcher only a reconfigure.
fresh=()
[ -f "$cache" ] && [ "$(sed -n 's/^IWD2R_I686_SYSROOT:[A-Z]*=//p' "$cache")" != "$sysroot" ] && fresh=(--fresh)
if [ ! -f "$cache" ] || [ ${#fresh[@]} -gt 0 ] \
    || [ "$(sed -n 's/^CMAKE_CXX_COMPILER_LAUNCHER:[A-Z]*=//p' "$cache")" != "$want" ]; then
    cmake "${fresh[@]}" --preset linux-gcc-i686 -DIWD2R_I686_SYSROOT="$sysroot" \
        -DCMAKE_C_COMPILER_LAUNCHER="$want" -DCMAKE_CXX_COMPILER_LAUNCHER="$want" || exit 1
fi
# -k 0: every translation unit reports every failing pin; the known ones
# (Bart's lane, tools/i686_known_failures.txt) do not fail the step.
log=$(mktemp)
cmake --build --preset linux-gcc-i686 -- -k 0 > "$log" 2>&1
build_rc=$?
python3 -I tools/i686_pins.py "$log"
rc=$?
if [ "$build_rc" != 0 ] && ! grep -q "static assertion failed" "$log"; then
    echo "i686 compile: the build failed without a failing pin:"; grep -m 20 -E "FAILED:|error" "$log"; rc=1
fi
rm -f "$log"
exit "$rc"

# LuaJIT with MSVC, x64 and x86: the steps of LuaJIT's own src/msvcbuild.bat
# as CMake targets. The script itself is not used: it builds in the source
# tree, needs a compiler prompt, links the static CRT in its static mode and
# ends with 0 when a step fails. Everything generated goes to the build folder;
# the library is static and uses the CRT the rest of iwd2r uses.
#
# MSVC contracts no multiply-add under its default /fp:precise, so nothing is
# needed for the math.random sequences (CMakeLists.txt).
set(luajit_src "${CMAKE_CURRENT_SOURCE_DIR}/src")
set(luajit_gen "${CMAKE_CURRENT_BINARY_DIR}/gen")
file(MAKE_DIRECTORY "${luajit_gen}")

# msvcbuild.bat's flags; the warnings are upstream's business.
set(luajit_options /W0)
if(CMAKE_SIZEOF_VOID_P EQUAL 8)
    set(luajit_dasc "${luajit_src}/vm_x64.dasc")
    set(luajit_dasm_flags -D WIN -D JIT -D FFI -D ENDIAN_LE -D FPU -D P64)
else()
    set(luajit_dasc "${luajit_src}/vm_x86.dasc")
    set(luajit_dasm_flags -D WIN -D JIT -D FFI -D ENDIAN_LE -D FPU)
endif()

add_executable(iwd2r_luajit_minilua "${luajit_src}/host/minilua.c")
target_compile_options(iwd2r_luajit_minilua PRIVATE ${luajit_options})

# One command per step, not one per file: MSBuild runs the commands of a target
# side by side and has then lost one without an error (its file was missing).
file(GLOB luajit_dynasm CONFIGURE_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/dynasm/*.lua")
add_custom_command(OUTPUT "${luajit_gen}/buildvm_arch.h" "${luajit_gen}/luajit.h"
    COMMAND iwd2r_luajit_minilua "${CMAKE_CURRENT_SOURCE_DIR}/dynasm/dynasm.lua" -LN ${luajit_dasm_flags}
        -o "${luajit_gen}/buildvm_arch.h" "${luajit_dasc}"
    COMMAND iwd2r_luajit_minilua "${luajit_src}/host/genversion.lua" "${luajit_src}/luajit_rolling.h"
        "${CMAKE_CURRENT_SOURCE_DIR}/.relver" "${luajit_gen}/luajit.h"
    # genversion.lua leaves an unchanged file, and its old time, alone
    COMMAND "${CMAKE_COMMAND}" -E touch "${luajit_gen}/luajit.h"
    DEPENDS iwd2r_luajit_minilua "${luajit_dasc}" ${luajit_dynasm} "${luajit_src}/host/genversion.lua"
        "${luajit_src}/luajit_rolling.h" "${CMAKE_CURRENT_SOURCE_DIR}/.relver"
    VERBATIM)

add_executable(iwd2r_luajit_buildvm
    "${luajit_src}/host/buildvm.c"
    "${luajit_src}/host/buildvm_asm.c"
    "${luajit_src}/host/buildvm_fold.c"
    "${luajit_src}/host/buildvm_lib.c"
    "${luajit_src}/host/buildvm_peobj.c"
    "${luajit_gen}/buildvm_arch.h"
    "${luajit_gen}/luajit.h")
target_include_directories(iwd2r_luajit_buildvm PRIVATE "${luajit_gen}" "${luajit_src}")
target_compile_options(iwd2r_luajit_buildvm PRIVATE ${luajit_options})

# In msvcbuild.bat's order: buildvm numbers the library functions by it.
set(luajit_libs)
foreach(lib base math bit string table io os package debug jit ffi buffer)
    list(APPEND luajit_libs "${luajit_src}/lib_${lib}.c")
endforeach()
set(luajit_generated)
set(luajit_steps)
foreach(mode bcdef ffdef libdef recdef)
    list(APPEND luajit_generated "${luajit_gen}/lj_${mode}.h")
    list(APPEND luajit_steps COMMAND iwd2r_luajit_buildvm -m ${mode} -o "${luajit_gen}/lj_${mode}.h" ${luajit_libs})
endforeach()
list(APPEND luajit_generated "${luajit_gen}/lj_folddef.h" "${luajit_gen}/lj_vm.obj")
add_custom_command(OUTPUT ${luajit_generated}
    ${luajit_steps}
    COMMAND iwd2r_luajit_buildvm -m folddef -o "${luajit_gen}/lj_folddef.h" "${luajit_src}/lj_opt_fold.c"
    COMMAND iwd2r_luajit_buildvm -m peobj -o "${luajit_gen}/lj_vm.obj"
    DEPENDS iwd2r_luajit_buildvm ${luajit_libs} "${luajit_src}/lj_opt_fold.c"
    VERBATIM)

file(GLOB luajit_sources CONFIGURE_DEPENDS "${luajit_src}/lj_*.c" "${luajit_src}/lib_*.c")
add_library(iwd2r_luajit STATIC ${luajit_sources} ${luajit_generated} "${luajit_gen}/luajit.h")
set_source_files_properties("${luajit_gen}/lj_vm.obj" PROPERTIES EXTERNAL_OBJECT TRUE GENERATED TRUE)
target_include_directories(iwd2r_luajit PUBLIC "${luajit_src}" "${luajit_gen}")
target_compile_options(iwd2r_luajit PRIVATE ${luajit_options})

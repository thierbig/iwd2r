# Lua 5.2.4 (MIT, see LICENSE) for the IEex prototype (IWD2R_IWD2EE) only: the
# default build never adds this directory. LUA_COMPAT_ALL keeps the Lua 5.1
# names IEex's LuaJIT-era scripts call (unpack, loadstring, math.pow); 5.2
# also reads the LuaJIT string escapes they use (\z, \x).
file(GLOB IWD2R_LUA_SOURCES CONFIGURE_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/src/*.c")
add_library(iwd2r_lua STATIC ${IWD2R_LUA_SOURCES})
target_include_directories(iwd2r_lua PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}/src")
target_compile_definitions(iwd2r_lua PUBLIC LUA_COMPAT_ALL)
if(NOT WIN32)
    target_compile_definitions(iwd2r_lua PRIVATE LUA_USE_POSIX)
endif()
if(MSVC)
    target_compile_options(iwd2r_lua PRIVATE /w)
else()
    target_compile_options(iwd2r_lua PRIVATE -w)
    # C code: the project-wide -fsigned-char is harmless here.
    target_link_libraries(iwd2r_lua PUBLIC m)
endif()

# The IEex feasibility prototype (IWD2R_IWD2EE, default OFF): a LuaJIT 2.1
# host for IWD2EE's IEex scripts. See docs/ieex/inventory.md.
add_subdirectory("${PROJECT_SOURCE_DIR}/third_party/luajit" "${CMAKE_BINARY_DIR}/third_party/luajit")

add_library(iwd2r_ieex STATIC
    bridge.cpp
    layout_tables.cpp
    log.cpp
    runtime.cpp
    vas.cpp)
target_include_directories(iwd2r_ieex PUBLIC "${PROJECT_SOURCE_DIR}")
# layout_tables.cpp includes the engine headers it measures.
target_include_directories(iwd2r_ieex PRIVATE "${PROJECT_SOURCE_DIR}/src" "${PROJECT_SOURCE_DIR}/compat")
target_link_libraries(iwd2r_ieex PUBLIC iwd2r_luajit PRIVATE iwd2r_compat iwd2r_platform)
iwd2r_strict_warnings(iwd2r_ieex)
# The engine headers are not held to the strict warning level (as for the tests).
# /bigobj: each class and pointee has a section of its own there.
if(MSVC)
    set(ieex_layout_options /W0 /bigobj)
else()
    set(ieex_layout_options -w)
endif()
# Its list of classes is one fold expression, which counts as so many brackets.
if(CMAKE_CXX_COMPILER_ID MATCHES "Clang" AND NOT MSVC)
    list(APPEND ieex_layout_options -fbracket-depth=1024)
endif()
set_source_files_properties(layout_tables.cpp PROPERTIES COMPILE_OPTIONS "${ieex_layout_options}")

# The live engine objects the boot reads (engine_seam.cpp), with the engine.
add_library(iwd2r_ieex_engine OBJECT engine_seam.cpp)
target_include_directories(iwd2r_ieex_engine PRIVATE "${PROJECT_SOURCE_DIR}")
target_include_directories(iwd2r_ieex_engine SYSTEM PRIVATE "${PROJECT_SOURCE_DIR}/src" "${PROJECT_SOURCE_DIR}/compat")
target_link_libraries(iwd2r_ieex_engine PRIVATE iwd2r_luajit iwd2r_platform)
iwd2r_strict_warnings(iwd2r_ieex_engine)

add_executable(iwd2r_ieex_boot boot_main.cpp $<TARGET_OBJECTS:iwd2r_ieex_engine> $<TARGET_OBJECTS:iwd2r_engine>)
target_link_libraries(iwd2r_ieex_boot PRIVATE iwd2r_ieex iwd2r_compat iwd2r_platform ${ZLIB_LIBRARIES})
iwd2r_strict_warnings(iwd2r_ieex_boot)

# Tests: the runtime against synthetic Lua, and the translation against live
# engine objects of this build.
add_executable(iwd2r_ieex_tests test_ieex.cpp $<TARGET_OBJECTS:iwd2r_ieex_engine> $<TARGET_OBJECTS:iwd2r_engine>)
target_include_directories(iwd2r_ieex_tests PRIVATE "${PROJECT_SOURCE_DIR}" "${PROJECT_SOURCE_DIR}/compat")
target_include_directories(iwd2r_ieex_tests SYSTEM PRIVATE "${PROJECT_SOURCE_DIR}/src" ${ZLIB_INCLUDE_DIRS})
target_link_libraries(iwd2r_ieex_tests PRIVATE iwd2r_ieex iwd2r_compat iwd2r_platform ${ZLIB_LIBRARIES}
    Catch2::Catch2WithMain)
iwd2r_strict_warnings(iwd2r_ieex_tests)
if(MSVC)
    # The tests take the address of members of packed classes (C4366), and
    # ask for this build's type sizes in plain conditions (C4127).
    target_compile_options(iwd2r_ieex_tests PRIVATE /wd4366 /wd4127)
endif()
catch_discover_tests(iwd2r_ieex_tests TEST_PREFIX "ieex: " PROPERTIES TIMEOUT 300)

# mod/iwd2ee's Lua is as released, or listed in EDITS.tsv.
find_package(Python3 REQUIRED COMPONENTS Interpreter)
add_test(NAME "ieex: mod/iwd2ee edits are listed"
    COMMAND Python3::Interpreter -I "${PROJECT_SOURCE_DIR}/tools/ieex/check_edits.py")
# The runtime in the engine on a real IWD2EE save; skipped unless
# IWD2R_TEST_IWD2EE names an install (it is only read).
if(NOT WIN32)
    add_test(NAME "iwd2ee: a save's party is read from Lua"
        COMMAND Python3::Interpreter -I "${PROJECT_SOURCE_DIR}/tools/iwd2ee_boot.py" --from-test
            --exe "$<TARGET_FILE:iwd2r>")
    set_tests_properties("iwd2ee: a save's party is read from Lua" PROPERTIES SKIP_RETURN_CODE 77 TIMEOUT 600)
endif()

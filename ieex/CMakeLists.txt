# The IEex feasibility prototype (IWD2R_IWD2EE, default OFF): a Lua host for
# IWD2EE's IEex scripts. See docs/ieex/inventory.md.
add_subdirectory("${PROJECT_SOURCE_DIR}/third_party/lua-5.2.4" "${CMAKE_BINARY_DIR}/third_party/lua-5.2.4")

add_library(iwd2r_ieex STATIC
    bitlib.cpp
    bridge.cpp
    layout_tables.cpp
    log.cpp
    runtime.cpp
    vas.cpp)
target_include_directories(iwd2r_ieex PUBLIC "${PROJECT_SOURCE_DIR}")
# layout_tables.cpp includes the engine headers it measures.
target_include_directories(iwd2r_ieex PRIVATE "${PROJECT_SOURCE_DIR}/src" "${PROJECT_SOURCE_DIR}/compat")
target_link_libraries(iwd2r_ieex PUBLIC iwd2r_lua PRIVATE iwd2r_compat iwd2r_platform)
iwd2r_strict_warnings(iwd2r_ieex)
# The engine headers are not held to the strict warning level (as for the tests).
set_source_files_properties(layout_tables.cpp PROPERTIES COMPILE_OPTIONS
    "$<IF:$<CXX_COMPILER_ID:MSVC>,/W0,-w>")

# The live engine objects the boot reads (engine_seam.cpp), with the engine.
add_library(iwd2r_ieex_engine OBJECT engine_seam.cpp)
target_include_directories(iwd2r_ieex_engine PRIVATE "${PROJECT_SOURCE_DIR}")
target_include_directories(iwd2r_ieex_engine SYSTEM PRIVATE "${PROJECT_SOURCE_DIR}/src" "${PROJECT_SOURCE_DIR}/compat")
target_link_libraries(iwd2r_ieex_engine PRIVATE iwd2r_lua iwd2r_platform)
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
catch_discover_tests(iwd2r_ieex_tests TEST_PREFIX "ieex: " PROPERTIES TIMEOUT 300)

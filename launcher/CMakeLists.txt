# The launcher (docs/superpowers/specs/2026-12-26-iwd2r-launcher-design.md):
# installs, starts and repairs the game. Built with -DIWD2R_LAUNCHER=ON. It
# shares no code with the engine and starts it as a separate program.
add_library(iwd2r_launcher_core STATIC
    core/copy.cpp core/files.cpp core/game_check.cpp core/ini.cpp core/job.cpp core/json.cpp core/launcher.cpp core/lock.cpp core/process.cpp
    core/result.cpp core/settings.cpp core/sha256.cpp core/system.cpp core/unattended.cpp core/version.cpp)
target_include_directories(iwd2r_launcher_core PUBLIC "${PROJECT_SOURCE_DIR}")
find_package(Threads REQUIRED)
target_link_libraries(iwd2r_launcher_core PUBLIC Threads::Threads)
target_compile_definitions(iwd2r_launcher_core PRIVATE UNICODE _UNICODE
    "IWD2R_LAUNCHER_VERSION=\"${PROJECT_VERSION}\"")
# The commit in it changes often; only this file is built again for it.
set_property(SOURCE core/launcher.cpp APPEND PROPERTY COMPILE_DEFINITIONS
    "IWD2R_VERSION_STRING=\"${IWD2R_VERSION_STRING}\"")
iwd2r_strict_warnings(iwd2r_launcher_core)

add_executable(iwd2r-launcher app/main.cpp)
target_link_libraries(iwd2r-launcher PRIVATE iwd2r_launcher_core)
# Beside iwd2r, where the launcher looks for the game program.
set_target_properties(iwd2r-launcher PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${PROJECT_BINARY_DIR}")
iwd2r_strict_warnings(iwd2r-launcher)

add_subdirectory(tests)

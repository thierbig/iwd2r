# The launcher (docs/superpowers/specs/2026-12-26-iwd2r-launcher-design.md):
# installs, starts and repairs the game. Built with -DIWD2R_LAUNCHER=ON. It
# shares no code with the engine and starts it as a separate program.
add_library(iwd2r_launcher_core STATIC
    core/copy.cpp core/download.cpp core/files.cpp core/game_check.cpp core/http.cpp core/ini.cpp core/iwd2ee.cpp core/job.cpp core/json.cpp core/launcher.cpp core/lock.cpp core/process.cpp
    core/result.cpp core/settings.cpp core/sha256.cpp core/system.cpp core/unattended.cpp core/unzip.cpp core/version.cpp)
target_include_directories(iwd2r_launcher_core PUBLIC "${PROJECT_SOURCE_DIR}")
find_package(Threads REQUIRED)
target_link_libraries(iwd2r_launcher_core PUBLIC Threads::Threads PRIVATE ${ZLIB_LIBRARIES} ${CMAKE_DL_LIBS})
target_include_directories(iwd2r_launcher_core SYSTEM PRIVATE ${ZLIB_INCLUDE_DIRS})
if (WIN32)
    target_link_libraries(iwd2r_launcher_core PUBLIC winhttp)
endif()
target_compile_definitions(iwd2r_launcher_core PRIVATE UNICODE _UNICODE
    "IWD2R_LAUNCHER_VERSION=\"${PROJECT_VERSION}\"")
# The commit in it changes often; only this file is built again for it.
set_property(SOURCE core/launcher.cpp APPEND PROPERTY COMPILE_DEFINITIONS
    "IWD2R_VERSION_STRING=\"${IWD2R_VERSION_STRING}\"")
iwd2r_strict_warnings(iwd2r_launcher_core)

# Dear ImGui (third_party/imgui, unmodified, MIT) draws the window's controls
# through SDL's 2D renderer. Third-party code, so not held to our warnings.
set(IMGUI "${PROJECT_SOURCE_DIR}/third_party/imgui")
add_library(iwd2r_imgui STATIC
    "${IMGUI}/imgui.cpp" "${IMGUI}/imgui_draw.cpp" "${IMGUI}/imgui_tables.cpp" "${IMGUI}/imgui_widgets.cpp"
    "${IMGUI}/backends/imgui_impl_sdl3.cpp" "${IMGUI}/backends/imgui_impl_sdlrenderer3.cpp")
target_include_directories(iwd2r_imgui SYSTEM PUBLIC "${IMGUI}")
target_compile_definitions(iwd2r_imgui PUBLIC IMGUI_DISABLE_OBSOLETE_FUNCTIONS IMGUI_DISABLE_DEMO_WINDOWS IMGUI_DISABLE_DEBUG_TOOLS)
target_link_libraries(iwd2r_imgui PUBLIC SDL3::SDL3-static)

# text_faces.cpp: the game's own TrueType faces, made by platform/CMakeLists.txt.
set(faces "${PROJECT_BINARY_DIR}/platform/text_faces.cpp")
set_source_files_properties("${faces}" PROPERTIES GENERATED TRUE)
add_executable(iwd2r-launcher WIN32 app/app.cpp app/main.cpp app/theme.cpp "${faces}")
target_link_libraries(iwd2r-launcher PRIVATE iwd2r_launcher_core iwd2r_imgui)
# Beside iwd2r, where the launcher looks for the game program.
set_target_properties(iwd2r-launcher PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${PROJECT_BINARY_DIR}")
iwd2r_strict_warnings(iwd2r-launcher)
iwd2r_windows_resources(iwd2r-launcher "iwd2r launcher")

add_subdirectory(tests)

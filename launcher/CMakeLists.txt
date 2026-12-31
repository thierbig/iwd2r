# The launcher (docs/superpowers/specs/2026-12-26-iwd2r-launcher-design.md):
# installs, starts and repairs the game. Built with -DIWD2R_LAUNCHER=ON. It
# shares no code with the engine and starts it as a separate program.

# Where new versions come from and the public half of the key their lists are
# signed with, 64 hexadecimal digits (core/release.h); the owner has the other
# half. Without a key the launcher doesn't look for updates.
set(IWD2R_RELEASE_PAGE "github.com/thierbig/iwd2r" CACHE STRING "The page with our releases")
set(IWD2R_RELEASE_URL "https://${IWD2R_RELEASE_PAGE}/releases" CACHE STRING "Their address; another one only for a try with a server of your own")
set(IWD2R_RELEASE_KEY "49cbc02b348687221d1e8dfc7346c5bc684bd09635fcc7e02096112dbdd2acdc" CACHE STRING "The public key of our releases")

# The HD pack's own page and key, in the same way (core/pack.h). What
# lies there is written by pipeline/pack_release.py in thierbig/iwd2r-hd-pack. Without a key of its own
# the pack is signed with the releases' key; without either the launcher
# doesn't look for it.
set(IWD2R_PACK_PAGE "github.com/thierbig/iwd2r-hd-pack" CACHE STRING "The page with the HD pack")
set(IWD2R_PACK_URL "https://${IWD2R_PACK_PAGE}/releases" CACHE STRING "The address the HD pack's index and files lie below")
set(IWD2R_PACK_KEY "" CACHE STRING "The public key of the HD pack; empty for the releases' key")
set(pack_key "${IWD2R_PACK_KEY}")
if (NOT pack_key)
    set(pack_key "${IWD2R_RELEASE_KEY}")
endif()

# Where the facts go that a player agreed to share (core/facts.h,
# docs/telemetry.md, server/facts/). Empty: the launcher has no question about
# it, no switch, and sends nothing.
set(IWD2R_FACTS_URL "" CACHE STRING "The address of our server for facts, https only")
if (IWD2R_FACTS_URL AND NOT IWD2R_FACTS_URL MATCHES "^(https://|http://127\\.0\\.0\\.1:)")
    message(FATAL_ERROR "IWD2R_FACTS_URL has to begin with https://")
endif()

# Monocypher (third_party/monocypher, unmodified, BSD-2-Clause or CC0)
# verifies the signature. Third-party code, so not held to our warnings.
add_library(iwd2r_monocypher STATIC "${PROJECT_SOURCE_DIR}/third_party/monocypher/monocypher.c" "${PROJECT_SOURCE_DIR}/third_party/monocypher/monocypher-ed25519.c")
target_include_directories(iwd2r_monocypher SYSTEM PUBLIC "${PROJECT_SOURCE_DIR}/third_party/monocypher")

add_library(iwd2r_launcher_core STATIC
    core/copy.cpp core/download.cpp core/facts.cpp core/files.cpp core/game_check.cpp core/github.cpp core/handover.cpp core/http.cpp core/ini.cpp core/iwd2ee.cpp core/job.cpp core/json.cpp core/launcher.cpp core/lock.cpp core/mod_info.cpp core/mod_install.cpp core/mod_share.cpp core/modded.cpp core/mods.cpp core/oggdec.cpp core/pack.cpp core/process.cpp core/release.cpp
    core/result.cpp core/settings.cpp core/sha256.cpp core/signed.cpp core/system.cpp core/unattended.cpp core/uninstall.cpp core/unzip.cpp core/update.cpp core/version.cpp core/weidu.cpp)
target_include_directories(iwd2r_launcher_core PUBLIC "${PROJECT_SOURCE_DIR}")
find_package(Threads REQUIRED)
target_link_libraries(iwd2r_launcher_core PUBLIC Threads::Threads PRIVATE iwd2r_monocypher ${ZLIB_LIBRARIES} ${CMAKE_DL_LIBS})
target_include_directories(iwd2r_launcher_core SYSTEM PRIVATE ${ZLIB_INCLUDE_DIRS})
if (WIN32)
    target_link_libraries(iwd2r_launcher_core PUBLIC winhttp)
endif()
target_compile_definitions(iwd2r_launcher_core PRIVATE UNICODE _UNICODE
    "IWD2R_LAUNCHER_VERSION=\"${PROJECT_VERSION}\""
    "IWD2R_RELEASE_PAGE=\"${IWD2R_RELEASE_PAGE}\"" "IWD2R_RELEASE_URL=\"${IWD2R_RELEASE_URL}\"" "IWD2R_RELEASE_KEY=\"${IWD2R_RELEASE_KEY}\""
    "IWD2R_PACK_PAGE=\"${IWD2R_PACK_PAGE}\"" "IWD2R_PACK_URL=\"${IWD2R_PACK_URL}\"" "IWD2R_PACK_KEY=\"${pack_key}\""
    "IWD2R_FACTS_URL=\"${IWD2R_FACTS_URL}\"")
# The commit in it changes often; only this file is built again for it.
set_property(SOURCE core/launcher.cpp APPEND PROPERTY COMPILE_DEFINITIONS
    "IWD2R_VERSION_STRING=\"${IWD2R_VERSION_STRING}\"")
iwd2r_strict_warnings(iwd2r_launcher_core)

# The Ogg decoder that comes with miniaudio (extras/stb_vorbis.c, unmodified,
# MIT or public domain), for mods' installers (core/oggdec.cpp). Third-party
# code, so not held to our warnings.
file(WRITE "${CMAKE_CURRENT_BINARY_DIR}/vorbis.c.in" "#define STB_VORBIS_NO_STDIO\n#include \"extras/stb_vorbis.c\"\n")
configure_file("${CMAKE_CURRENT_BINARY_DIR}/vorbis.c.in" "${CMAKE_CURRENT_BINARY_DIR}/vorbis.c" COPYONLY)
add_library(iwd2r_vorbis STATIC "${CMAKE_CURRENT_BINARY_DIR}/vorbis.c")
target_include_directories(iwd2r_vorbis SYSTEM PUBLIC "${miniaudio_SOURCE_DIR}")
target_link_libraries(iwd2r_launcher_core PRIVATE iwd2r_vorbis)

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
# app/art/*.png as byte arrays (app/art.h).
set(art_arrays "")
set(art_table "")
set(art_count 0)
foreach (name IN ITEMS camp-hd camp-old dragon-hd dragon-old enhanced hd home-enhanced home-original icon jungle-hd jungle-old kuldahar-hd kuldahar-old original welcome welcome-old)
    set(png "${CMAKE_CURRENT_SOURCE_DIR}/app/art/${name}.png")
    set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${png}")
    file(READ "${png}" hex HEX)
    string(REGEX REPLACE "([0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f])" "\\1\n" hex "${hex}")
    string(REGEX REPLACE "([0-9a-f][0-9a-f])" "0x\\1," bytes "${hex}")
    string(MAKE_C_IDENTIFIER "k_${name}" id)
    string(APPEND art_arrays "const unsigned char ${id}[] = {\n${bytes}};\n")
    string(APPEND art_table "    { \"${name}\", ${id}, sizeof(${id}) },\n")
    math(EXPR art_count "${art_count} + 1")
endforeach()
file(WRITE "${CMAKE_CURRENT_BINARY_DIR}/art_files.cpp.in"
    "// Generated from launcher/app/art by launcher/CMakeLists.txt.\n#include \"launcher/app/art.h\"\n\n"
    "namespace launcher::art {\n\nnamespace {\n\n${art_arrays}\nconst File kFiles[] = {\n${art_table}};\n\n}\n\n"
    "const File* Files(int* count)\n{\n    *count = ${art_count};\n    return kFiles;\n}\n\n}\n")
configure_file("${CMAKE_CURRENT_BINARY_DIR}/art_files.cpp.in" "${CMAKE_CURRENT_BINARY_DIR}/art_files.cpp" COPYONLY)
add_executable(iwd2r-launcher WIN32 app/app.cpp app/art.cpp app/main.cpp app/mods_page.cpp app/theme.cpp "${CMAKE_CURRENT_BINARY_DIR}/art_files.cpp" "${faces}")
target_link_libraries(iwd2r-launcher PRIVATE iwd2r_launcher_core iwd2r_imgui)
# Beside iwd2r, where the launcher looks for the game program.
set_target_properties(iwd2r-launcher PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${PROJECT_BINARY_DIR}" OUTPUT_NAME "Icewind Dale II Resurrected")
iwd2r_strict_warnings(iwd2r-launcher)
iwd2r_windows_resources(iwd2r-launcher "Icewind Dale II Resurrected, the launcher")

add_subdirectory(tests)

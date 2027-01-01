find_package(Threads REQUIRED)
# miniaudio's implementation: third-party code, so not held to the strict
# warning level (MSVC /W4 warns in it).
add_library(iwd2r_miniaudio STATIC miniaudio_impl.cpp)
# The movie decoder (third_party/pl_mpeg), the same way.
add_library(iwd2r_pl_mpeg STATIC pl_mpeg_impl.c)
target_include_directories(iwd2r_pl_mpeg PRIVATE "${PROJECT_SOURCE_DIR}")
# The Ogg decoder that comes with miniaudio (extras/stb_vorbis.c, unmodified,
# MIT or public domain), for the game (vorbis.cpp) and the launcher
# (launcher/core/oggdec.cpp), the same way.
file(WRITE "${CMAKE_CURRENT_BINARY_DIR}/vorbis.c.in" "#define STB_VORBIS_NO_STDIO\n#include \"extras/stb_vorbis.c\"\n")
configure_file("${CMAKE_CURRENT_BINARY_DIR}/vorbis.c.in" "${CMAKE_CURRENT_BINARY_DIR}/vorbis.c" COPYONLY)
# vorbis_comments.cpp refuses what would overrun its buffers.
add_library(iwd2r_vorbis STATIC "${CMAKE_CURRENT_BINARY_DIR}/vorbis.c" vorbis_comments.cpp)
target_include_directories(iwd2r_vorbis PRIVATE "${PROJECT_SOURCE_DIR}")
target_include_directories(iwd2r_vorbis SYSTEM PUBLIC "${miniaudio_SOURCE_DIR}")
target_link_libraries(iwd2r_miniaudio PUBLIC Threads::Threads miniaudio ${CMAKE_DL_LIBS})
# The presenter's shaders as SPIR-V and as Metal source (platform/shaders/*.spv
# and *.msl, made by tools/shaders.py and committed) as byte arrays, so builds
# never need glslang or spirv-cross.
set(IWD2R_SHADERS quad.vert nearest.frag sharp.frag smooth.frag fsr_easu.frag fsr_rcas.frag nis.frag overlay.frag)
set(shader_table "")
set(shader_arrays "")
foreach(name IN LISTS IWD2R_SHADERS)
    string(MAKE_C_IDENTIFIER "${name}" id)
    foreach(format spv msl)
        set(blob "${CMAKE_CURRENT_SOURCE_DIR}/shaders/${name}.${format}")
        set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${blob}")
        file(READ "${blob}" hex HEX)
        string(REGEX REPLACE "([0-9a-f][0-9a-f])" "0x\\1," bytes "${hex}")
        string(APPEND shader_arrays "const unsigned char k_${id}_${format}[] = { ${bytes} };\n")
    endforeach()
    string(APPEND shader_table "    { \"${name}\", { k_${id}_spv, sizeof(k_${id}_spv) }, { k_${id}_msl, sizeof(k_${id}_msl) } },\n")
endforeach()
file(WRITE "${CMAKE_CURRENT_BINARY_DIR}/present_shaders.cpp.in"
    "// Generated from platform/shaders by platform/CMakeLists.txt.\n"
    "#include \"platform/present_backend.h\"\n\n#include <cstring>\n\n"
    "namespace platform::present {\n\nnamespace {\n\n${shader_arrays}\n"
    "struct Blob {\n    const unsigned char* code;\n    size_t size;\n};\n\n"
    "struct Entry {\n    const char* name;\n    Blob spv;\n    Blob msl;\n};\n\n"
    "const Entry kShaders[] = {\n${shader_table}};\n\n}\n\n"
    "bool ShaderCode(const char* name, SDL_GPUShaderFormat format, const unsigned char** code, size_t* size)\n{\n"
    "    for (const Entry& e : kShaders) {\n        if (std::strcmp(e.name, name) == 0) {\n"
    "            const Blob& blob = format == SDL_GPU_SHADERFORMAT_MSL ? e.msl : e.spv;\n"
    "            *code = blob.code;\n            *size = blob.size;\n            return true;\n        }\n    }\n"
    "    return false;\n}\n\n}\n")
configure_file("${CMAKE_CURRENT_BINARY_DIR}/present_shaders.cpp.in" "${CMAKE_CURRENT_BINARY_DIR}/present_shaders.cpp" COPYONLY)
# The scalable text's TrueType faces (third_party/fonts, SIL OFL; see
# docs/THIRD_PARTY.md) as byte arrays, so the game never looks for font files
# at run time. The order is platform/text_fonts.cpp's FaceId.
set(IWD2R_TEXT_FACES CrimsonPro-Bold.ttf Marcellus-Regular.ttf MarcellusSC-Regular.ttf UncialAntiqua-Regular.ttf)
set(face_arrays "")
set(face_table "")
set(face_count 0)
foreach(name IN LISTS IWD2R_TEXT_FACES)
    set(ttf "${PROJECT_SOURCE_DIR}/third_party/fonts/${name}")
    set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${ttf}")
    file(READ "${ttf}" hex HEX)
    string(REGEX REPLACE "([0-9a-f][0-9a-f])" "0x\\1," bytes "${hex}")
    string(REGEX REPLACE "((0x[0-9a-f][0-9a-f],)(0x[0-9a-f][0-9a-f],)(0x[0-9a-f][0-9a-f],)(0x[0-9a-f][0-9a-f],)(0x[0-9a-f][0-9a-f],)(0x[0-9a-f][0-9a-f],)(0x[0-9a-f][0-9a-f],)(0x[0-9a-f][0-9a-f],))" "\\1\n" bytes "${bytes}")
    string(APPEND face_arrays "const unsigned char k_face${face_count}[] = {\n${bytes}};\n")
    string(APPEND face_table "    { \"${name}\", k_face${face_count}, sizeof(k_face${face_count}) },\n")
    math(EXPR face_count "${face_count} + 1")
endforeach()
if(face_count EQUAL 0)
    set(face_table "    { \"\", nullptr, 0 },\n")
endif()
file(WRITE "${CMAKE_CURRENT_BINARY_DIR}/text_faces.cpp.in"
    "// Generated from third_party/fonts by platform/CMakeLists.txt.\n"
    "#include \"platform/text_fonts.h\"\n\n"
    "namespace platform::text {\n\nnamespace {\n\n${face_arrays}\n"
    "const Face kFaces[] = {\n${face_table}};\n\n}\n\n"
    "const Face* EmbeddedFaces(int* count)\n{\n    *count = ${face_count};\n    return kFaces;\n}\n\n}\n")
configure_file("${CMAKE_CURRENT_BINARY_DIR}/text_faces.cpp.in" "${CMAKE_CURRENT_BINARY_DIR}/text_faces.cpp" COPYONLY)
add_library(iwd2r_platform STATIC platform_version.cpp threads.cpp clock.cpp frame_gate.cpp effect_runs.cpp fs.cpp data_dir.cpp test_knobs.cpp ddraw_shim.cpp dsound_shim.cpp compose.cpp hotkey.cpp options_panel.cpp smooth_motion.cpp wasd.cpp) os_pointer.cpp parallel.cpp classic_look.cpp gpu_probe.cpp present.cpp present_classic.cpp present_gpu.cpp present_nis.cpp "${CMAKE_CURRENT_BINARY_DIR}/present_shaders.cpp" text_layer.cpp text_fonts.cpp text_atlas.cpp text_overlay.cpp area_pack.cpp map_layer.cpp sprite_layer.cpp smooth_line.cpp world_view.cpp creature_pack.cpp gamepad.cpp gamepad_overlay.cpp virtual_pad.cpp glow.cpp pixel_rows.cpp frame_times.cpp ui_pack.cpp ui_layer.cpp bink_file.cpp bink_video.cpp bink_audio.cpp movie.cpp vorbis.cpp backdrop.cpp reel.cpp portraits.cpp voices.cpp "${CMAKE_CURRENT_BINARY_DIR}/text_faces.cpp" window.cpp window_keys.cpp win32_stubs.cpp gl_compat.cpp affinity.cpp png.cpp zip_file.cpp log_tail.cpp system_facts.cpp bug_report.cpp bug_report_file.cpp bug_report_panel.cpp script_core.cpp script.cpp state_dump.cpp replay.cpp crash.cpp hang_watch.cpp smooth_motion.cpp)
||||||| parent of 9bf7d0f82 (a panel with the picture's switches over the running game (Ctrl+Shift+O))
add_library(iwd2r_platform STATIC platform_version.cpp threads.cpp clock.cpp frame_gate.cpp effect_runs.cpp fs.cpp data_dir.cpp test_knobs.cpp ddraw_shim.cpp dsound_shim.cpp compose.cpp hotkey.cpp os_pointer.cpp parallel.cpp classic_look.cpp gpu_probe.cpp present.cpp present_classic.cpp present_gpu.cpp present_nis.cpp "${CMAKE_CURRENT_BINARY_DIR}/present_shaders.cpp" text_layer.cpp text_fonts.cpp text_atlas.cpp text_overlay.cpp area_pack.cpp map_layer.cpp sprite_layer.cpp smooth_line.cpp world_view.cpp creature_pack.cpp gamepad.cpp gamepad_overlay.cpp virtual_pad.cpp glow.cpp pixel_rows.cpp frame_times.cpp ui_pack.cpp ui_layer.cpp bink_file.cpp bink_video.cpp bink_audio.cpp movie.cpp vorbis.cpp backdrop.cpp reel.cpp portraits.cpp "${CMAKE_CURRENT_BINARY_DIR}/text_faces.cpp" window.cpp window_keys.cpp win32_stubs.cpp gl_compat.cpp affinity.cpp png.cpp zip_file.cpp log_tail.cpp system_facts.cpp bug_report.cpp bug_report_file.cpp bug_report_panel.cpp script_core.cpp script.cpp state_dump.cpp replay.cpp crash.cpp hang_watch.cpp smooth_motion.cpp)
||||||| parent of 04924a956 (WASD panning: W, A, S and D move the view of the world)
add_library(iwd2r_platform STATIC platform_version.cpp threads.cpp clock.cpp frame_gate.cpp effect_runs.cpp fs.cpp data_dir.cpp test_knobs.cpp ddraw_shim.cpp dsound_shim.cpp compose.cpp hotkey.cpp options_panel.cpp os_pointer.cpp parallel.cpp classic_look.cpp gpu_probe.cpp present.cpp present_classic.cpp present_gpu.cpp present_nis.cpp "${CMAKE_CURRENT_BINARY_DIR}/present_shaders.cpp" text_layer.cpp text_fonts.cpp text_atlas.cpp text_overlay.cpp area_pack.cpp map_layer.cpp sprite_layer.cpp smooth_line.cpp world_view.cpp creature_pack.cpp gamepad.cpp gamepad_overlay.cpp virtual_pad.cpp glow.cpp pixel_rows.cpp frame_times.cpp ui_pack.cpp ui_layer.cpp bink_file.cpp bink_video.cpp bink_audio.cpp movie.cpp vorbis.cpp backdrop.cpp reel.cpp portraits.cpp "${CMAKE_CURRENT_BINARY_DIR}/text_faces.cpp" window.cpp window_keys.cpp win32_stubs.cpp gl_compat.cpp affinity.cpp png.cpp zip_file.cpp log_tail.cpp system_facts.cpp bug_report.cpp bug_report_file.cpp bug_report_panel.cpp script_core.cpp script.cpp state_dump.cpp replay.cpp crash.cpp hang_watch.cpp smooth_motion.cpp)
# Their loops over every pixel of the picture: GCC and Clang make them two
# times as fast at -O3; MSVC does at its /O2.
if(CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang" AND NOT MSVC)
  set_source_files_properties(map_layer.cpp sprite_layer.cpp smooth_line.cpp world_view.cpp creature_pack.cpp glow.cpp pixel_rows.cpp text_layer.cpp ui_pack.cpp ui_layer.cpp bink_video.cpp bink_audio.cpp PROPERTIES
    COMPILE_OPTIONS "$<$<NOT:$<CONFIG:Debug>>:-O3>")
endif()
target_include_directories(iwd2r_platform PUBLIC "${PROJECT_SOURCE_DIR}" "${CMAKE_CURRENT_SOURCE_DIR}")
target_link_libraries(iwd2r_platform PUBLIC Threads::Threads iwd2r_compat SDL3::SDL3-static miniaudio iwd2r_miniaudio iwd2r_pl_mpeg iwd2r_vorbis ${ZLIB_LIBRARIES})
# The PNG and zip writers (png.cpp, zip_file.cpp) use the vendored zlib.
target_include_directories(iwd2r_platform SYSTEM PRIVATE ${ZLIB_INCLUDE_DIRS})
iwd2r_strict_warnings(iwd2r_platform)

set_property(SOURCE win32_stubs.cpp bug_report.cpp APPEND PROPERTY COMPILE_DEFINITIONS
    "IWD2R_VERSION_STRING=\"${IWD2R_VERSION_STRING}\"")
# Where a notched Mac's screen can be used (mac_screen.h).
if(APPLE)
    target_sources(iwd2r_platform PRIVATE mac_screen.mm)
    target_link_libraries(iwd2r_platform PRIVATE "-framework AppKit")
endif()

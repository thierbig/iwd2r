# The minimal PE32 that test_pe.cpp parses, written by make_test_pe.py.
find_package(Python3 REQUIRED COMPONENTS Interpreter)
add_custom_command(OUTPUT "${CMAKE_CURRENT_BINARY_DIR}/test_pe.bin"
    COMMAND Python3::Interpreter "${CMAKE_CURRENT_SOURCE_DIR}/make_test_pe.py" "${CMAKE_CURRENT_BINARY_DIR}/test_pe.bin"
    DEPENDS make_test_pe.py
    COMMENT "Writing test_pe.bin")
add_executable(iwd2r_tests main.cpp silence.cpp test_marshal_ptr.cpp test_sanity.cpp test_win_types.cpp test_win_types_minmax.cpp test_cstring.cpp test_cutil_bits.cpp test_geometry.cpp test_list.cpp test_array_map.cpp test_sync.cpp test_file.cpp test_tlk_override.cpp test_misc_mfc.cpp test_ini.cpp test_alias.cpp test_clock.cpp test_fs.cpp test_data_dir.cpp test_ddraw.cpp test_dsound.cpp test_window.cpp test_gamepad.cpp test_network.cpp test_gamespy.cpp test_version_affinity.cpp test_png.cpp test_bug_report.cpp test_classic_look.cpp test_bug_report_flow.cpp test_script.cpp test_msvc_rand.cpp test_msvc_atol.cpp test_c2darray.cpp smoke_start_screen.cpp test_chitin_shutdown.cpp test_chitin_cmdline.cpp test_warp.cpp scenario_start_screen.cpp test_layout.cpp test_pe.cpp test_generators.cpp test_state_dump.cpp test_save_load.cpp test_render_api.cpp test_data_view.cpp data_view.cpp test_crash.cpp test_progress_abort.cpp test_compose.cpp test_present.cpp test_projector.cpp test_zoom_camera.cpp test_follow_camera.cpp test_spell_area.cpp test_world_marks.cpp test_quest_log.cpp test_journal_note.cpp test_achievements.cpp test_player_options.cpp test_cards.cpp test_active_effects.cpp test_rules.cpp test_cre.cpp test_vid.cpp test_gam.cpp test_dialog.cpp test_ai_script.cpp test_ai.cpp test_sprite_actions.cpp test_combat.cpp test_music.cpp test_move.cpp test_effects.cpp test_effects_iwd.cpp test_effects_save.cpp test_effects_disguise.cpp test_projectile.cpp test_visual_projectiles.cpp test_wall_projectile.cpp test_area_projectile.cpp test_derived_spell.cpp test_rest_store.cpp test_compress_time.cpp test_check_stats_change.cpp test_global_bit_global.cpp test_bit_global.cpp test_save_screens.cpp test_character_screen.cpp test_action_bar.cpp test_spellbook_screen.cpp test_spell_list.cpp test_options_screen.cpp test_screens_items.cpp test_sound.cpp test_text_capture.cpp test_text_fonts.cpp test_text_overlay.cpp test_sprite_layer.cpp test_creature_pack.cpp test_limb_motion.cpp test_pixel_rows.cpp test_glow.cpp test_blend.cpp test_ui_layer.cpp test_map_screen.cpp test_hd_pack.cpp test_main_menu.cpp test_vorbis.cpp test_bink.cpp test_creature_render.cpp test_infinity.cpp test_ui_misc.cpp test_sp_host.cpp test_creature_upgrade.cpp test_message_sprite_update.cpp test_message_link_95.cpp test_message_chapter_done.cpp test_message_112.cpp test_message_set_path.cpp test_message_set_trigger.cpp test_message_start_text_screen.cpp test_message_action_codec.cpp test_message_display_text.cpp test_message_set_dialog.cpp test_message_51.cpp test_message_container.cpp test_message_dialog_store.cpp test_ctrl_alt_delete.cpp test_message_mapworld.cpp test_message_character_update.cpp test_message_object.cpp test_familiar_resref.cpp test_tstring.cpp test_enter_dialog_mode.cpp test_frame_gate.cpp test_effect_runs.cpp test_world_activation.cpp test_cluaconsole.cpp test_class_abilities.cpp test_ui_controls.cpp test_list_walks.cpp test_smooth_motion.cpp test_lighting.cpp test_number_details.cpp test_compare_items.cpp "${CMAKE_CURRENT_BINARY_DIR}/test_pe.bin" $<TARGET_OBJECTS:iwd2r_engine>)
# The IWD2EE option's tests (docs/iwd2ee.md), only in a build made with it.
if(IWD2R_IWD2EE)
    target_sources(iwd2r_tests PRIVATE test_iwd2ee_effects.cpp)
endif()
target_include_directories(iwd2r_tests PRIVATE "${PROJECT_SOURCE_DIR}" "${PROJECT_SOURCE_DIR}/compat")
# Engine headers (test_network.cpp) are not held to the strict warning level.
target_include_directories(iwd2r_tests SYSTEM PRIVATE "${PROJECT_SOURCE_DIR}/src" ${ZLIB_INCLUDE_DIRS})
target_link_libraries(iwd2r_tests PRIVATE iwd2r_compat iwd2r_platform ${ZLIB_LIBRARIES} iwd2r_oracle_pe Catch2::Catch2)
iwd2r_strict_warnings(iwd2r_tests)
add_dependencies(iwd2r_tests iwd2r)
target_compile_definitions(iwd2r_tests PRIVATE IWD2R_EXE="$<TARGET_FILE:iwd2r>"
    IWD2R_SOURCE_DIR="${PROJECT_SOURCE_DIR}"
    IWD2R_TEST_PE="${CMAKE_CURRENT_BINARY_DIR}/test_pe.bin"
    "IWD2R_VERSION_STRING=\"${IWD2R_VERSION_STRING}\"")
# A missing BIFF ends the process with exit(0) before Catch can report.
catch_discover_tests(iwd2r_tests PROPERTIES SKIP_REGULAR_EXPRESSION "\\[iwd2r-skip\\]"
    FAIL_REGULAR_EXPRESSION "iwd2r: no drive holds " TIMEOUT 180)

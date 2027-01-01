add_executable(iwd2r_launcher_tests fake_game.cpp fake_server.cpp fake_zip.cpp test_files.cpp test_check.cpp test_find.cpp test_settings.cpp test_install.cpp test_play.cpp test_download.cpp test_facts.cpp test_unzip.cpp test_iwd2ee.cpp test_uninstall.cpp test_update.cpp test_pack.cpp test_mods.cpp test_gog_installer.cpp)
target_include_directories(iwd2r_launcher_tests PRIVATE "${PROJECT_SOURCE_DIR}")
target_link_libraries(iwd2r_launcher_tests PRIVATE iwd2r_launcher_core iwd2r_monocypher Catch2::Catch2WithMain)
iwd2r_strict_warnings(iwd2r_launcher_tests)
# A stand-in for the game program: it checks what the launcher gives it and
# ends as the test asks.
add_executable(iwd2r_launcher_fake_program fake_program.cpp)
iwd2r_strict_warnings(iwd2r_launcher_fake_program)
# A stand-in for WeiDU.
add_executable(iwd2r_launcher_fake_weidu fake_weidu.cpp)
iwd2r_strict_warnings(iwd2r_launcher_fake_weidu)
# A stand-in for innoextract.
add_executable(iwd2r_launcher_fake_innoextract fake_innoextract.cpp)
iwd2r_strict_warnings(iwd2r_launcher_fake_innoextract)
target_link_libraries(iwd2r_launcher_tests PRIVATE ${ZLIB_LIBRARIES})
target_include_directories(iwd2r_launcher_tests SYSTEM PRIVATE ${ZLIB_INCLUDE_DIRS})
if (WIN32)
    target_link_libraries(iwd2r_launcher_tests PRIVATE ws2_32)
endif()
add_dependencies(iwd2r_launcher_tests iwd2r_launcher_fake_program iwd2r_launcher_fake_weidu iwd2r_launcher_fake_innoextract iwd2r-launcher)
target_compile_definitions(iwd2r_launcher_tests PRIVATE
    FAKE_PROGRAM="$<TARGET_FILE:iwd2r_launcher_fake_program>"
    FAKE_INNOEXTRACT="$<TARGET_FILE:iwd2r_launcher_fake_innoextract>"
    FAKE_WEIDU="$<TARGET_FILE:iwd2r_launcher_fake_weidu>"
    LAUNCHER_PROGRAM="$<TARGET_FILE:iwd2r-launcher>")
catch_discover_tests(iwd2r_launcher_tests TEST_PREFIX "launcher: " PROPERTIES TIMEOUT 120)

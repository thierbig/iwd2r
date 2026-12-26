add_executable(iwd2r_launcher_tests fake_game.cpp test_files.cpp test_check.cpp test_find.cpp test_settings.cpp test_install.cpp test_play.cpp)
target_include_directories(iwd2r_launcher_tests PRIVATE "${PROJECT_SOURCE_DIR}")
target_link_libraries(iwd2r_launcher_tests PRIVATE iwd2r_launcher_core Catch2::Catch2WithMain)
iwd2r_strict_warnings(iwd2r_launcher_tests)
# A stand-in for the game program: it checks what the launcher gives it and
# ends as the test asks.
add_executable(iwd2r_launcher_fake_program fake_program.cpp)
iwd2r_strict_warnings(iwd2r_launcher_fake_program)
add_dependencies(iwd2r_launcher_tests iwd2r_launcher_fake_program iwd2r-launcher)
target_compile_definitions(iwd2r_launcher_tests PRIVATE
    FAKE_PROGRAM="$<TARGET_FILE:iwd2r_launcher_fake_program>"
    LAUNCHER_PROGRAM="$<TARGET_FILE:iwd2r-launcher>")
catch_discover_tests(iwd2r_launcher_tests TEST_PREFIX "launcher: " PROPERTIES TIMEOUT 120)

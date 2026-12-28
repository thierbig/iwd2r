#include <catch2/catch_test_macros.hpp>

#include "platform/effect_runs.h"

#include <thread>

using namespace platform::effect_runs;

TEST_CASE("a stopped effect list is reported once per creature, with the opcodes that asked", "[effect_runs]")
{
    // A thread of its own: the opcodes are remembered per thread.
    std::string first;
    std::string second;
    std::thread([&] {
        Asked(77);
        for (int i = 0; i < 3 * kMaxRuns; i++) {
            Asked(i % 2 == 0 ? 288 : 142);
        }
        first = StoppedLine(5, "Tomain");
    }).join();
    std::thread([&] { second = StoppedLine(6, ""); }).join();

    CHECK(first == "iwd2r: the effects of Tomain (5) keep adding each other, stopped after 50 runs; opcodes 142 288");
    CHECK(second == "iwd2r: the effects of a creature (6) keep adding each other, stopped after 50 runs; opcodes");

    CHECK(ReportStopped(5, "Tomain"));
    CHECK_FALSE(ReportStopped(5, "Tomain"));
    CHECK(ReportStopped(6, "Tomain"));
    CHECK(ReportStopped(5, "Dhelleon"));
}

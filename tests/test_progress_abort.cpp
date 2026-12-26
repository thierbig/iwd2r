#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "CProgressBar.h"

// CProgressBar::AddActionTarget (0x78BBB0) rescales in 32-bit floats. When the
// progress another thread advances lands just below the target, v1 is tiny or
// rounds to 0 and the scaled target does not fit a LONG. The original stops on
// its second assert there (ChDimm.cpp line 10395), and starting a game did so
// now and then; ours adds the units without scaling (docs/followups.md).
TEST_CASE("progress: AddActionTarget survives progress just below the target", "[progress]")
{
    CProgressBar bar;
    bar.Initialize();

    // Both round to the same float: v1 is 0 and v2 infinite.
    bar.m_nActionTarget = 60460784;
    bar.m_nActionProgress = 60460782;
    bar.AddActionTarget(3000000);
    CHECK(bar.m_nActionTarget == 63460784);
    CHECK(bar.m_nActionProgress == 60460782);

    // The same with nothing to add: 0 / 0.
    bar.m_nActionTarget = 60460784;
    bar.m_nActionProgress = 60460782;
    bar.AddActionTarget(0);
    CHECK(bar.m_nActionTarget == 60460784);
    CHECK(bar.m_nActionProgress == 60460782);

    // One below: v1 is 1, and the product is far past a LONG.
    bar.m_nActionTarget = 8000000;
    bar.m_nActionProgress = 7999999;
    bar.AddActionTarget(625000);
    CHECK(bar.m_nActionTarget == 8625000);
    CHECK(bar.m_nActionProgress == 7999999);

    // A sum past a LONG stops at the largest one.
    bar.m_nActionTarget = 2147483000;
    bar.m_nActionProgress = 2000000000;
    bar.AddActionTarget(625000000);
    CHECK(bar.m_nActionTarget == 2147483647);
    CHECK(bar.m_nActionProgress == 2000000000);

    // The ordinary rescale is the original's.
    bar.m_nActionTarget = 100;
    bar.m_nActionProgress = 50;
    bar.AddActionTarget(50);
    CHECK(bar.m_nActionTarget == 200);
    CHECK(bar.m_nActionProgress == 100);
}

// Loading a game takes 3000000 units off the target for each party member who
// is in no area. A save with five of them reached these numbers every time and
// stopped on the same assert; the bar now keeps its old target.
TEST_CASE("progress: AddActionTarget never leaves the target at or below zero", "[progress]")
{
    CProgressBar bar;
    bar.Initialize();

    bar.m_nActionTarget = 1948563;
    bar.m_nActionProgress = 1948563;
    bar.AddActionTarget(-3000000);
    CHECK(bar.m_nActionTarget == 1948563);
    CHECK(bar.m_nActionProgress == 1948563);

    // Progress past the target is brought back to it.
    bar.m_nActionProgress = 1974390;
    bar.AddActionTarget(-3000000);
    CHECK(bar.m_nActionTarget == 1948563);
    CHECK(bar.m_nActionProgress == 1948563);
}

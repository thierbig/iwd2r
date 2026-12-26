// The test program's main. When a test started an engine it leaves without
// running the static destructors: the engine is leaked, and its search thread
// (CInfGame::StartSearchThread, 0x59F500) may still be starting when a short
// test is over. The destructors then took the handle table and the engine's
// strings from under it, and a passed test ended in SIGSEGV or "corrupted
// double-linked list", more often on a loaded machine. The original's
// ExitProcess ends its threads first; the game itself waits for them (main.cpp).
#define NOMINMAX
#include <catch2/catch_session.hpp>

#include "engine_world.h"

#include <cstdio>
#include <cstdlib>
#include <iostream>

int main(int argc, char** argv)
{
    Catch::Session session;
    // Catch2's default order is random, but the cases of one file share their
    // game: a run of several files keeps them together. --order still wins.
    session.configData().runOrder = Catch::TestRunOrder::Declared;
    const int result = session.run(argc, argv);
    if (engine_world::View() == nullptr)
        return result;
    engine_world::View().reset();
    std::cout.flush();
    std::cerr.flush();
    std::fflush(nullptr);
    std::_Exit(result);
}

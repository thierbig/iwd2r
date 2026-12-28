// What the map screen draws over the overview, in finer pixels
// (render/map_screen.h).
#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include <algorithm>
#include <cstdlib>
#include <cstring>
#include <vector>

#include "CVisibility.h"
#include "platform/ui_layer.h"
#include "render/map_screen.h"

using namespace render;

TEST_CASE("map screen: the unexplored part is where the engine makes it black", "[render][mapscreen]")
{
    // 3x3 squares, the first and the last two of them explored; as in
    // visibility_sub_tile_code_keeps_the_unseen_corners.
    alignas(CVisibilityMap) unsigned char storage[sizeof(CVisibilityMap)];
    std::memset(storage, 0, sizeof(storage));
    auto* map = reinterpret_cast<CVisibilityMap*>(storage);
    BYTE tiles[12] = { 0x80, 0x80, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x80 };
    map->m_pMap = tiles;
    map->m_nWidth = 4;
    map->m_nHeight = 3;
    map->m_nMapSize = 12;
    const std::vector<uint8_t> black = map_screen::Unexplored(*map, { 0, 0, 16, 12 });
    REQUIRE(black.size() == 16 * 12);
    const auto at = [&](int x, int y) { return black[static_cast<size_t>(y * 16 + x)]; };
    CHECK(at(0, 0) == 0); // two corners explored: clear
    CHECK(at(5, 0) == 0); // the square with one corner explored: its top left is clear
    CHECK(at(7, 1) == 1); // and its bottom right black
    CHECK(at(6, 6) == 1); // no corner explored
    // Beyond the map it goes on as at its edge.
    const std::vector<uint8_t> wide = map_screen::Unexplored(*map, { -2, -2, 18, 14 });
    REQUIRE(wide.size() == 20 * 16);
    CHECK(wide[0] == at(0, 0));
    CHECK(wide[static_cast<size_t>(9 * 20 + 0)] == at(0, 7));
}

TEST_CASE("map screen: the rim is soft and nothing black shows", "[render][mapscreen]")
{
    const int fine = platform::ui_layer::kFine;
    const int side = 16;
    const int whole = side + 2 * map_screen::kRim;
    std::vector<uint8_t> covered(static_cast<size_t>(whole * whole));
    const int edge = map_screen::kRim + 6; // black from pixel 6 on
    for (int y = 0; y < whole; y++)
        std::fill(covered.begin() + y * whole + edge, covered.begin() + (y + 1) * whole, static_cast<uint8_t>(1));
    const std::vector<uint8_t> soft = map_screen::Soft(covered, whole, whole);
    REQUIRE(soft.size() == static_cast<size_t>(side * fine * side * fine));
    const uint8_t* const row = soft.data() + 8 * fine * side * fine;
    CHECK(row[6 * fine] >= 250);
    CHECK(std::all_of(row + 7 * fine, row + side * fine, [](uint8_t v) { return v == 255; }));
    CHECK(std::is_sorted(row, row + side * fine));
    int most = 0;
    for (int x = 1; x < side * fine; x++)
        most = std::max(most, row[x] - row[x - 1]);
    CHECK(most < 32);
    CHECK(std::equal(row, row + side * fine, soft.data()));
}

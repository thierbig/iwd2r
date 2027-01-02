#include "platform/light_sources.h"

#include <cmath>

namespace platform::lighting {

namespace {

    // Linear light. Fires of wood and oil are not as red as they are painted:
    // a deeper colour turns skin and snow orange.
    constexpr Colour kTorch { 1.0f, 0.53f, 0.18f };
    constexpr Colour kFire { 1.0f, 0.5f, 0.15f };
    constexpr Colour kLamp { 1.0f, 0.62f, 0.28f };
    constexpr Colour kGreen { 0.3f, 1.0f, 0.5f };
    constexpr Colour kOlive { 0.85f, 1.0f, 0.3f }; // the yellow green flames of the Severed Hand
    constexpr Colour kCyan { 0.25f, 0.8f, 1.0f };
    constexpr Colour kBlue { 0.2f, 0.52f, 1.0f };
    constexpr Colour kViolet { 0.6f, 0.4f, 1.0f };
    constexpr Colour kMagenta { 0.75f, 0.2f, 1.0f };
    constexpr Colour kStar { 1.0f, 0.95f, 0.5f };
    constexpr Colour kPale { 0.7f, 0.85f, 1.0f };

    // The longer names first. The numbered ones stand in the area of that
    // number.
    constexpr Source kSources[] = {
        // Torches.
        { "TORCH_L", 280, 1.9f, kTorch, 0.5f, Way::Flame, -1, 8, 18 },
        { "TORCH_S", 220, 1.7f, kTorch, 0.45f, Way::Flame, -1, 5, 15 },
        { "6104MS3", 220, 1.7f, kTorch, 0.4f, Way::Flame, -1, 6, 14 },
        // Fires, in braziers, pits and bowls.
        { "FIRE_1GR", 380, 2.2f, kGreen, 0.55f, Way::Flame, 0, 11, 7 },
        { "FIRE_1", 410, 2.5f, kFire, 0.6f, Way::Flame, 0, 11, 7 },
        { "FIRE_2B", 500, 2.6f, kFire, 0.6f, Way::Flame, -1, 14, 10 },
        { "FIRE_3GS", 340, 2.0f, kOlive, 0.5f, Way::Flame, 0, 10, 7 },
        { "FIRE_3", 340, 2.2f, kFire, 0.55f, Way::Flame, 0, 9, 7 },
        { "FIRE_4", 260, 1.9f, kFire, 0.5f, Way::Flame, -1, 8, 6 },
        { "FPIT1S", 360, 2.3f, kFire, 0.5f, Way::Flame, -2, 0, 8 },
        { "COALS1", 400, 2.0f, kFire, 0.3f, Way::Flame, -2, 0, 4 },
        { "6301MS", 310, 1.9f, kOlive, 0.5f, Way::Flame, 0, 10, 8 },
        { "6302MS7", 340, 2.0f, kCyan, 0.5f, Way::Flame, 0, 9, 8 },
        { "6302MS8", 340, 2.0f, kCyan, 0.5f, Way::Flame, 0, 7, 8 },
        { "6302MS6", 260, 1.9f, kTorch, 0.5f, Way::Flame, -1, 9, 16 },
        { "6302MS1", 150, 1.1f, kViolet, 0.35f, Way::Magic, 0, -2, 8 },
        { "6302MS", 310, 2.0f, kFire, 0.5f, Way::Flame, 0, 8, 8 },
        { "6304MS1", 260, 1.9f, kTorch, 0.5f, Way::Flame, -2, 6, 16 },
        // Hearths, whose glow on the room around them is the animation.
        { "1004MS1", 220, 1.4f, kFire, 0.15f, Way::Flame, -21, 11, 10 },
        { "1005MS1", 290, 1.6f, kFire, 0.2f, Way::Flame, -8, 8, 14 },
        { "1006MS1", 290, 1.6f, kFire, 0.2f, Way::Flame, -30, -10, 14 },
        { "1104MS1", 320, 1.9f, kFire, 0.35f, Way::Flame, 0, 14, 10 },
        { "1106MS1", 280, 1.6f, kFire, 0.2f, Way::Flame, -40, -17, 14 },
        { "1107MS5", 200, 1.2f, kFire, 0.1f, Way::Flame, 5, 0, 8 },
        { "1107MS6", 280, 1.6f, kFire, 0.2f, Way::Flame, -30, 0, 14 },
        { "1201MS1", 260, 1.4f, kFire, 0.15f, Way::Flame, -35, -30, 14 },
        { "5201MS3", 250, 1.4f, kFire, 0.15f, Way::Flame, 15, 15, 12 },
        { "5201MS", 320, 1.6f, kFire, 0.2f, Way::Flame, -5, -15, 16 },
        // Oil lamps.
        { "1107MS2", 230, 1.5f, kLamp, 0.25f, Way::Lamp, -23, 2, 18 },
        { "1107MS", 230, 1.5f, kLamp, 0.25f, Way::Lamp, 2, -12, 18 },
        // Magic: stars, rings, portals, a prism.
        { "5300MS1", 140, 0.78f, kStar, 0.25f, Way::Magic, 0, 2, 20 },
        { "5300RG", 190, 0.78f, kMagenta, 0.2f, Way::Magic, 0, 20, 20 },
        { "5302MS2", 210, 1.4f, kBlue, 0.35f, Way::Magic, -2, -2, 20 },
        { "6001MS1", 240, 1.4f, kGreen, 0.35f, Way::Magic, -2, -2, 20 },
        { "6050MS1", 380, 1.9f, kBlue, 0.5f, Way::Magic, 0, -6, 40 },
        { "6400MS4", 380, 1.9f, kBlue, 0.5f, Way::Magic, 0, -11, 30 },
        { "6400MS5", 240, 1.4f, kBlue, 0.4f, Way::Magic, 0, -6, 20 },
        { "6501MS1", 350, 1.6f, kGreen, 0.35f, Way::Magic, 0, 3, 0 },
        { "6201MS1", 400, 1.7f, kViolet, 0.4f, Way::Magic, -3, -11, 60 },
        { "4000MS1", 320, 1.2f, kViolet, 0.3f, Way::Magic, 2, 9, 40 },
        { "4102MS1", 350, 0.93f, kPale, 0.25f, Way::Magic, 1, -12, 20 },
    };

    enum class Painting : uint8_t {
        Lamp, // an oil lamp
        Lantern,
        Candle,
        Torch,
        ColdTorch,
        Hearth,
        GreenOrb,
        RedGrate,
        Lava,
    };
    constexpr Source kPaintings[] = {
        { "lamp", 230, 1.5f, kLamp, 0.25f, Way::Lamp, 0, 0, 18 },
        { "lantern", 250, 1.6f, kLamp, 0.25f, Way::Lamp, 0, 0, 24 },
        { "candle", 210, 1.4f, kLamp, 0.2f, Way::Lamp, 0, 0, 24 },
        { "torch", 260, 1.4f, kTorch, 0.35f, Way::Flame, 0, 0, 20 },
        { "cold torch", 250, 1.2f, kPale, 0.35f, Way::Flame, 0, 0, 20 },
        { "hearth", 260, 1.4f, kFire, 0.2f, Way::Flame, 0, 0, 14 },
        { "green orb", 190, 1.1f, kGreen, 0.35f, Way::Magic, 0, 0, 12 },
        { "red grate", 410, 1.6f, { 1.0f, 0.2f, 0.08f }, 0.2f, Way::Magic, 0, 0, 10 },
        { "lava", 350, 0.85f, { 1.0f, 0.42f, 0.12f }, 0.08f, Way::Magic, 0, 0, 0 },
    };

    struct Spot {
        int16_t x;
        int16_t y;
    };
    struct Room {
        const char* area;
        Painting painting;
        std::vector<Spot> at;
    };
    // Each was found on the map's picture and looked at. A lamp that one of the
    // animations above already lights is not repeated here.
    const std::vector<Room>& Rooms()
    {
        static const std::vector<Room> rooms = {
            { "AR1003", Painting::Lamp, { { 560, 125 }, { 364, 222 }, { 478, 102 }, { 420, 125 }, { 274, 185 }, { 511, 383 }, { 773, 379 }, { 734, 232 }, { 148, 251 } } },
            { "AR1004", Painting::Lamp, { { 244, 127 }, { 376, 217 }, { 107, 234 }, { 528, 141 }, { 507, 275 }, { 427, 378 }, { 76, 367 } } },
            { "AR1005", Painting::Lamp, { { 411, 141 }, { 113, 142 }, { 397, 286 }, { 87, 212 } } },
            { "AR1006", Painting::Lamp, { { 163, 92 }, { 291, 119 }, { 86, 203 }, { 416, 147 } } },
            { "AR1102", Painting::Lamp, { { 268, 140 }, { 147, 360 }, { 575, 467 }, { 106, 432 }, { 228, 213 } } },
            { "AR1103", Painting::Lantern, { { 437, 58 }, { 608, 98 }, { 258, 91 }, { 201, 221 }, { 660, 223 }, { 192, 407 }, { 660, 409 } } },
            { "AR1103", Painting::Candle, { { 404, 255 } } },
            { "AR1104", Painting::Lamp, { { 827, 562 }, { 308, 658 }, { 743, 339 }, { 236, 462 } } },
            { "AR1105", Painting::Candle, { { 144, 173 }, { 482, 119 }, { 649, 82 }, { 727, 245 }, { 210, 349 }, { 334, 334 }, { 479, 353 }, { 622, 328 }, { 282, 502 }, { 479, 465 }, { 649, 434 } } },
            { "AR1106", Painting::Lamp, { { 456, 141 }, { 247, 103 }, { 663, 177 }, { 104, 293 }, { 551, 225 }, { 394, 334 } } },
            { "AR1107", Painting::Lamp, { { 365, 246 }, { 598, 343 }, { 109, 375 }, { 92, 228 }, { 396, 245 } } },
            { "AR1201", Painting::Lamp, { { 542, 221 }, { 777, 254 }, { 182, 267 }, { 370, 396 }, { 455, 148 }, { 313, 220 }, { 581, 423 } } },
            { "AR3101", Painting::Lantern, { { 1779, 1121 }, { 1390, 439 }, { 913, 776 }, { 1678, 554 }, { 2421, 848 }, { 2175, 1152 }, { 688, 801 }, { 658, 1315 }, { 666, 571 }, { 576, 678 }, { 1515, 1191 }, { 922, 532 }, { 486, 786 }, { 2102, 720 }, { 2096, 1249 }, { 1058, 306 }, { 330, 767 }, { 1857, 1025 }, { 785, 189 }, { 422, 657 }, { 1100, 323 }, { 1089, 665 }, { 808, 660 }, { 792, 216 }, { 1432, 456 }, { 1231, 1204 }, { 988, 954 }, { 706, 992 }, { 248, 833 }, { 212, 1134 }, { 1415, 1278 }, { 603, 442 }, { 1548, 1332 }, { 1044, 477 }, { 2002, 546 }, { 2078, 1005 }, { 745, 1008 }, { 1156, 1022 }, { 1737, 1426 } } },
            { "AR4001", Painting::Lamp, { { 320, 192 }, { 396, 243 }, { 117, 243 } } },
            { "AR5002", Painting::Lamp, { { 188, 115 }, { 364, 93 }, { 532, 153 } } },
            { "AR5002", Painting::Hearth, { { 322, 345 } } },
            { "AR5101", Painting::Lantern, { { 1779, 385 }, { 804, 243 }, { 308, 697 }, { 1901, 458 }, { 2018, 527 }, { 941, 515 }, { 1404, 634 }, { 230, 959 }, { 269, 830 }, { 163, 372 }, { 662, 705 }, { 233, 1094 }, { 1239, 403 }, { 670, 515 }, { 310, 252 }, { 2578, 596 }, { 2134, 597 } } },
            { "AR5201", Painting::Candle, { { 827, 575 }, { 1238, 738 }, { 1068, 639 }, { 533, 644 }, { 1301, 1082 }, { 1460, 1172 }, { 678, 389 }, { 1617, 783 }, { 822, 986 }, { 893, 843 }, { 347, 524 }, { 1650, 980 } } },
            { "AR5202", Painting::RedGrate, { { 1176, 488 } } },
            { "AR5301", Painting::ColdTorch, { { 2459, 1737 } } },
            { "AR5302", Painting::Torch, { { 3703, 1663 }, { 3222, 583 }, { 2839, 1479 }, { 1034, 1553 }, { 3380, 1347 }, { 3736, 1448 }, { 3384, 1529 }, { 1228, 1310 }, { 2937, 962 }, { 3336, 1528 }, { 1759, 783 }, { 886, 1200 }, { 1237, 1579 }, { 3655, 1058 }, { 3163, 1439 }, { 2791, 1436 }, { 1018, 1006 }, { 2693, 334 }, { 2503, 552 }, { 1956, 894 }, { 1580, 974 }, { 138, 1069 } } },
            { "AR6004", Painting::Lamp, { { 337, 144 }, { 453, 221 } } },
            { "AR6005", Painting::Lamp, { { 183, 108 }, { 40, 303 } } },
            { "AR6006", Painting::Lamp, { { 163, 46 }, { 67, 201 } } },
            { "AR6006", Painting::GreenOrb, { { 108, 184 } } },
            { "AR6007", Painting::Lamp, { { 568, 181 }, { 355, 173 }, { 165, 90 }, { 345, 243 } } },
            { "AR6010", Painting::Hearth, { { 385, 159 } } },
            { "AR6103", Painting::Lantern, { { 2329, 2158 }, { 1097, 1885 }, { 607, 1762 }, { 1772, 1020 }, { 565, 176 }, { 2896, 1603 }, { 2096, 2086 }, { 1724, 2162 }, { 579, 2050 }, { 1473, 1829 }, { 1595, 1869 } } },
            { "AR6301", Painting::Torch, { { 425, 1528 } } },
            { "AR6304", Painting::Torch, { { 1150, 466 } } },
            { "AR6104", Painting::Lava, { { 2142, 1774 }, { 2104, 911 }, { 2658, 1483 }, { 1981, 2270 }, { 1224, 1724 }, { 2738, 2287 }, { 1111, 2291 }, { 1827, 1578 }, { 1425, 1272 }, { 1205, 1384 }, { 2194, 763 }, { 2040, 1586 }, { 2696, 1717 }, { 889, 2145 }, { 2948, 2142 }, { 2048, 1428 }, { 1795, 925 }, { 3092, 1264 }, { 2269, 1285 }, { 1464, 1778 }, { 2912, 1910 }, { 770, 1954 }, { 3081, 1646 }, { 1596, 2094 }, { 3113, 997 }, { 2347, 1739 }, { 2049, 1069 }, { 1838, 1268 }, { 1432, 1430 }, { 1802, 1888 }, { 2191, 2271 }, { 3054, 1448 }, { 1601, 846 }, { 2781, 1200 }, { 2263, 2081 }, { 927, 1819 }, { 2261, 1049 }, { 2493, 916 }, { 1138, 840 }, { 3072, 2014 }, { 1456, 2306 }, { 2035, 1910 }, { 775, 2318 }, { 860, 1243 }, { 2048, 1270 }, { 847, 1408 }, { 2467, 2331 }, { 1569, 1550 }, { 1673, 1762 }, { 1272, 1534 }, { 861, 964 }, { 2943, 2376 }, { 2695, 848 }, { 2907, 966 }, { 2834, 1373 }, { 2989, 818 }, { 1345, 901 }, { 1084, 1007 }, { 3111, 2269 }, { 934, 1661 }, { 2859, 1530 }, { 1814, 1111 }, { 3119, 1829 }, { 2403, 1897 }, { 1777, 2327 } } },
            { "AR6503", Painting::Lantern, { { 672, 822 }, { 371, 464 }, { 879, 472 } } },
            { "AR6601", Painting::Torch, { { 135, 615 } } },
            { "AR6700", Painting::Torch, { { 586, 536 } } },
        };
        return rooms;
    }

    // Smooth noise of 0 to 1 over t, and its integer places' values.
    float Place(uint32_t seed, int64_t at)
    {
        uint32_t h = seed * 0x9E3779B1u ^ static_cast<uint32_t>(at) * 0x85EBCA77u;
        h ^= h >> 15;
        h *= 0x2C1B3C6Du;
        h ^= h >> 12;
        h *= 0x297A2D39u;
        h ^= h >> 15;
        return static_cast<float>(h & 0xFFFF) / 65535.0f;
    }

    float Noise(uint32_t seed, double t)
    {
        const double whole = std::floor(t);
        const float part = static_cast<float>(t - whole);
        const float ease = part * part * (3 - 2 * part);
        const float a = Place(seed, static_cast<int64_t>(whole));
        return a + (Place(seed, static_cast<int64_t>(whole) + 1) - a) * ease;
    }

}

float Burn(Way way, uint32_t seed, double seconds)
{
    // A slow sway and a quick one on it; the seed also keeps them apart in time.
    const double t = seconds + (seed & 0xFF) * 0.37;
    switch (way) {
    case Way::Lamp:
        return 0.96f + 0.08f * Noise(seed, t * 1.1);
    case Way::Magic:
        return 0.88f + 0.24f * Noise(seed, t * 0.7);
    case Way::Flame:
        break;
    }
    return 0.86f + 0.17f * Noise(seed, t * 2.3) + 0.11f * Noise(seed + 77, t * 7.1);
}

const Source* FindSource(std::string_view animation)
{
    for (const Source& source : kSources) {
        if (animation.rfind(source.name, 0) == 0)
            return &source;
    }
    return nullptr;
}

std::vector<Painted> PaintedIn(std::string_view area)
{
    std::vector<Painted> found;
    for (const Room& room : Rooms()) {
        if (area != room.area)
            continue;
        for (const Spot& spot : room.at)
            found.push_back({ &kPaintings[static_cast<size_t>(room.painting)], static_cast<float>(spot.x), static_cast<float>(spot.y) });
    }
    return found;
}

}

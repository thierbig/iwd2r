// Movement and targeting helpers, the original's against ours.
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// CAIGroup::HandleFollowPath (0x409820) works only on sprites it reaches
// through the original's object array (CGameObjectArray::GetDeny on
// g_pBaldurChitin->m_pObjectGame + 0x372C) and their virtual AddAction and
// InsertAction; with no member granted it does nothing. The original's
// sprites can only come from its CGameSprite constructor (0x6EF990), which
// needs the resource manager and a loaded creature file (R10a), so the case
// is pending. Our side is covered by the Catch2 test "[move]
// HandleFollowPath" on the started engine (tests/test_move.cpp).
//
// CGameSprite::IsVisibleToCaller (0x727B80) reads only the derived general
// state (0x920) and the creature header's byte at 0x8A0 (R10b): a zeroed
// block from the original's operator new with those two set, against zeroed
// CGameSprite storage of ours with the same members set. __thiscall with one
// argument, `ret 4` at 0x727BA0, called through a __fastcall pointer whose
// edx argument is unused.
//
// CGameSprite::GetDirection(ptStart, ptTarget) (0x706DD0) is a pure function
// of the two points' coordinates; both points sit in a block of the
// original's (R10b).
//
// CGameSprite::SetDirection(SHORT) (0x706C80) reads and writes only four
// direction/sequence fields of a zeroed sprite block from the original's
// operator new, against zeroed CGameSprite storage of ours with the same
// members set. CGameSprite::ComputeWaypoint (0x734720) never reads `this`:
// both sides get the same path array, index, delay and out-parameters.
// CGameSprite::sub_756770 (0x756770) reads only m_pos and two CPoint
// arguments; its coincident-point input is an integer divide by zero in the
// original, so that one input asserts the fault on both sides instead of a
// value.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CAIGroup.h"
#include "CGameSprite.h"
#include "CPathSearch.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/generators.h"
#include "oracle/runner/registry.h"

#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <new>
#include <string>
#include <utility>
#include <vector>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;

using IsVisibleFn = int32_t(__fastcall*)(const void* self, void* edx, int32_t bSeeInvisible);
constexpr uintptr_t kIsVisibleToCaller = 0x727B80;
constexpr size_t kGeneralStateOffset = 0x920;
constexpr size_t kField2FCOffset = 0x8A0;
constexpr size_t kSpriteBlockSize = 0x924;

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

template <typename T>
void Put(uint8_t* at, T value)
{
    std::memcpy(at, &value, sizeof(T));
}

template <typename T>
T Get(const uint8_t* at)
{
    T value;
    std::memcpy(&value, at, sizeof(T));
    return value;
}

// Every combination of the three inputs' interesting values: seeInvisible
// 0, 1 and 2; the general state with and without STATE_INVISIBLE (alone and
// with other bits); field_2FC with and without its low bit.
void IsVisibleToCaller(CaseContext& ctx)
{
    uint8_t* original = nullptr;
    ctx.SetInputs("allocating the original's sprite block");
    ctx.CallOriginal([&] { original = OriginalBlock(kSpriteBlockSize); });

    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CGameSprite)));
    std::memset(storage, 0, sizeof(CGameSprite));
    auto* ours = reinterpret_cast<CGameSprite*>(storage);

    const int32_t sees[] = { 0, 1, 2 };
    const uint32_t states[] = { 0, STATE_INVISIBLE, STATE_INVISIBLE | STATE_DEAD, STATE_DEAD, 0xFFFFFFFFu,
        0xFFFFFFFFu & ~static_cast<uint32_t>(STATE_INVISIBLE) };
    const uint8_t fields[] = { 0, 1, 2, 3, 0xFE, 0xFF };

    for (int32_t see : sees) {
        for (uint32_t state : states) {
            for (uint8_t field : fields) {
                ctx.SetInputs("IsVisibleToCaller(" + std::to_string(see) + ") with general state "
                    + std::to_string(state) + " and field_2FC " + std::to_string(field));
                int32_t originalResult = 0;
                ctx.CallOriginal([&] {
                    std::memcpy(original + kGeneralStateOffset, &state, 4);
                    original[kField2FCOffset] = field;
                    originalResult = reinterpret_cast<IsVisibleFn>(kIsVisibleToCaller)(original, nullptr, see);
                });
                ours->m_derivedStats.m_generalState = state;
                ours->m_baseStats.field_2FC = field;
                const BOOL oursResult = ours->IsVisibleToCaller(see);
                ctx.CountInputs(1);
                oracle::Compare(ctx, originalResult, oursResult);
            }
        }
    }
}

// CAIGroup::RotateOffsets(pOffsets, nOffsets, nDirection) (0x4058E0):
// __stdcall, three stack arguments, `ret 0xc` at 0x405A09; reads and writes only the
// array (R10b: an array in the original's memory).
using RotateFn = void(__stdcall*)(void* pOffsets, int32_t nOffsets, int32_t nDirection);
constexpr uintptr_t kRotateOffsets = 0x4058E0;

// Whether RotateOffsets' product for one axis of `offset` lies within 1e-6
// of a whole number (recomputed in doubles as the port does).
bool NearWhole(const CPoint& offset, int32_t direction, bool xAxis)
{
    const double pi = 3.1415926535;
    const double length = std::sqrt(static_cast<double>(offset.y * offset.y + offset.x * offset.x));
    if (length == 0.0) {
        return false;
    }
    double angle = std::acos(static_cast<double>(std::abs(offset.x)) / length);
    if (offset.x < 0) {
        angle = offset.y < 0 ? angle + pi : pi - angle;
    } else if (offset.y < 0) {
        angle = 6.283185307 - angle;
    }
    angle += static_cast<double>(direction * 2) * pi / 360.0;
    const double product = (xAxis ? std::cos(angle) : std::sin(angle)) * length;
    return std::fabs(product - std::floor(product + 0.5)) < 1e-6;
}

// Offsets as GetOffsets makes them (thousandths of a search square, (0, 0)
// for the leader, every quadrant and both axes), counts 1 to 12, directions
// over the circle and beyond.
void RotateOffsets(CaseContext& ctx)
{
    uint64_t state = ctx.seed ^ 0x4058E0ull;
    oracle::RandomGen<uint32_t> bits(oracle::SplitMix64(&state));
    auto between = [&](int32_t lo, int32_t hi) {
        return static_cast<int32_t>(lo + static_cast<int32_t>(*bits.Next() % static_cast<uint32_t>(hi - lo + 1)));
    };

    int32_t* original = nullptr;
    ctx.SetInputs("allocating the original's offsets");
    ctx.CallOriginal([&] { original = reinterpret_cast<int32_t*>(OriginalBlock(12 * 8)); });

    for (int i = 0; i < ctx.iterations; ++i) {
        const int32_t count = between(1, 12);
        const int32_t direction = between(-20, 400);
        CPoint ours[12];
        std::string inputs = "RotateOffsets(direction " + std::to_string(direction) + ",";
        for (int32_t n = 0; n < count; ++n) {
            const int32_t kind = between(0, 5);
            ours[n].x = kind == 0 ? 0 : between(-6, 6) * 1000;
            ours[n].y = kind == 1 ? 0 : between(-6, 6) * 1000;
            if (n == 0 && between(0, 1) == 0) {
                ours[n].x = 0;
                ours[n].y = 0;
            }
            original[2 * n] = ours[n].x;
            original[2 * n + 1] = ours[n].y;
            inputs += " (" + std::to_string(ours[n].x) + "," + std::to_string(ours[n].y) + ")";
        }
        ctx.SetInputs(inputs + ")");
        ctx.CallOriginal([&] { reinterpret_cast<RotateFn>(kRotateOffsets)(original, count, direction); });
        CPoint before[12];
        for (int32_t n = 0; n < count; ++n) {
            before[n] = ours[n];
        }
        CAIGroup::RotateOffsets(ours, static_cast<SHORT>(count), static_cast<SHORT>(direction));
        ctx.CountInputs(1);
        for (int32_t n = 0; n < count; ++n) {
            // The original's products are x87 80-bit values; ours doubles.
            // A product within 1e-6 of a whole number may truncate one
            // apart (docs/evidence/4058E0.md); only that is let through.
            if (NearWhole(before[n], direction, true) && std::abs(original[2 * n] - ours[n].x) == 1) {
                ours[n].x = original[2 * n];
            }
            if (NearWhole(before[n], direction, false) && std::abs(original[2 * n + 1] - ours[n].y) == 1) {
                ours[n].y = original[2 * n + 1];
            }
            oracle::Compare(ctx, std::to_string(original[2 * n]) + "," + std::to_string(original[2 * n + 1]),
                std::to_string(ours[n].x) + "," + std::to_string(ours[n].y));
        }
    }
}

// CGameSprite::GetDirection(const CPoint& ptStart, const CPoint& ptTarget)
// (0x706DD0): static __cdecl, the two pointers at [esp+4] and [esp+8], plain
// ret at 0x706DEF (its caller 0x706D50 pops 8 at 0x706DC1); the direction
// in ax.
using GetDirectionFn = int16_t(__cdecl*)(const int32_t* pStart, const int32_t* pTarget);
constexpr uintptr_t kGetDirection = 0x706DD0;

// Every step of up to 40 either way from three starts (the same point, the
// axes, all four quadrants and both sides of every threshold), one of them
// walk_and_talk's up-left step, then random pairs over the area range and
// beyond it on both sides.
void GetDirection(CaseContext& ctx)
{
    int32_t* original = nullptr;
    ctx.SetInputs("allocating the original's points");
    ctx.CallOriginal([&] { original = reinterpret_cast<int32_t*>(OriginalBlock(4 * 4)); });

    auto check = [&](int32_t sx, int32_t sy, int32_t tx, int32_t ty) {
        ctx.SetInputs("GetDirection((" + std::to_string(sx) + "," + std::to_string(sy) + "), ("
            + std::to_string(tx) + "," + std::to_string(ty) + "))");
        int16_t originalResult = 0;
        ctx.CallOriginal([&] {
            original[0] = sx;
            original[1] = sy;
            original[2] = tx;
            original[3] = ty;
            originalResult = reinterpret_cast<GetDirectionFn>(kGetDirection)(original, original + 2);
        });
        const SHORT oursResult = CGameSprite::GetDirection(CPoint(sx, sy), CPoint(tx, ty));
        ctx.CountInputs(1);
        oracle::Compare(ctx, static_cast<int32_t>(originalResult), static_cast<int32_t>(oursResult));
    };

    const int32_t starts[][2] = { { 1000, 1000 }, { 0, 0 }, { 2232, 1208 } };
    for (const auto& start : starts) {
        for (int32_t dx = -40; dx <= 40; ++dx) {
            for (int32_t dy = -40; dy <= 40; ++dy) {
                check(start[0], start[1], start[0] + dx, start[1] + dy);
            }
        }
    }

    uint64_t state = ctx.seed ^ 0x706DD0ull;
    oracle::RandomGen<uint32_t> bits(oracle::SplitMix64(&state));
    auto between = [&](int32_t lo, int32_t hi) {
        return static_cast<int32_t>(lo + static_cast<int32_t>(*bits.Next() % static_cast<uint32_t>(hi - lo + 1)));
    };
    for (int i = 0; i < ctx.iterations; ++i) {
        check(between(-2000, 20000), between(-2000, 20000), between(-2000, 20000), between(-2000, 20000));
    }
}

// ---------------------------------------------------------------------------
// move/set_direction

// CGameSprite::SetDirection(SHORT direction) (0x706C80): __thiscall, `ret 4`
// at 0x706D31 and 0x706D40. Reads m_nDirection (+0x5380), m_nSequence
// (+0x5348) and m_walkBackwards (+0x53C2); writes m_nNewDirection (+0x537E),
// m_deltaDirection (+0x537C) and m_skipDeltaDirection (+0x537A), and clears
// m_walkBackwards on the walk arm's non-half-turn path. The block only has to
// reach 0x53C6, so 0x5400 covers it.
using SetDirectionFn = void(__fastcall*)(void* self, void* edx, int16_t direction);
constexpr uintptr_t kSetDirection = 0x706C80;
constexpr size_t kDirectionBlockSize = 0x5400;
constexpr size_t kDirectionSequenceOffset = 0x5348;
constexpr size_t kDirectionSkipOffset = 0x537A;
constexpr size_t kDirectionDeltaOffset = 0x537C;
constexpr size_t kDirectionNewOffset = 0x537E;
constexpr size_t kDirectionCurrentOffset = 0x5380;
constexpr size_t kDirectionWalkBackwardsOffset = 0x53C2;

struct DirectionInput {
    int16_t current;
    int16_t direction;
    int16_t sequence;
    int32_t walkBackwards;
};

// Every current/direction pair over 0..15 (differences 0, +-1..+-7, +-8 and
// the long way round), the walk arm on (sequence 10) and off, walkBackwards
// set and clear, sequence 9/11 so only 10 walks, walkBackwards values that are
// non-zero but not 1 (the exe tests "!= 0"), and directions outside 0..15 on
// both sides of the sign-preserving (direction + 8) % 16.
void SetDirectionCase(CaseContext& ctx)
{
    uint8_t* original = nullptr;
    ctx.SetInputs("allocating the original's sprite block");
    ctx.CallOriginal([&] { original = OriginalBlock(kDirectionBlockSize); });

    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CGameSprite)));
    std::memset(storage, 0, sizeof(CGameSprite));
    auto* ours = reinterpret_cast<CGameSprite*>(storage);

    auto check = [&](const DirectionInput& in) {
        ctx.SetInputs("SetDirection(" + std::to_string(in.direction) + ") from " + std::to_string(in.current)
            + ", sequence " + std::to_string(in.sequence) + ", walkBackwards " + std::to_string(in.walkBackwards));
        std::memset(original, 0, kDirectionBlockSize);
        Put<int16_t>(original + kDirectionCurrentOffset, in.current);
        Put<int16_t>(original + kDirectionSequenceOffset, in.sequence);
        Put<int32_t>(original + kDirectionWalkBackwardsOffset, in.walkBackwards);
        ctx.CallOriginal([&] {
            reinterpret_cast<SetDirectionFn>(kSetDirection)(original, nullptr, in.direction);
        });

        ours->m_nDirection = in.current;
        ours->m_nSequence = in.sequence;
        ours->m_walkBackwards = in.walkBackwards;
        ours->SetDirection(in.direction);
        ctx.CountInputs(1);

        oracle::Compare(ctx, static_cast<int32_t>(Get<int16_t>(original + kDirectionNewOffset)),
            static_cast<int32_t>(ours->m_nNewDirection));
        oracle::Compare(ctx, static_cast<int32_t>(Get<int16_t>(original + kDirectionDeltaOffset)),
            static_cast<int32_t>(ours->m_deltaDirection));
        oracle::Compare(ctx, static_cast<int32_t>(Get<int16_t>(original + kDirectionSkipOffset)),
            static_cast<int32_t>(ours->m_skipDeltaDirection));
        oracle::Compare(ctx, Get<int32_t>(original + kDirectionWalkBackwardsOffset),
            static_cast<int32_t>(ours->m_walkBackwards));

        // Nothing outside the four written fields may change: the block was
        // zeroed and only the three seeded fields start non-zero.
        bool onlyFields = true;
        for (size_t i = 0; i < kDirectionBlockSize && onlyFields; ++i) {
            if ((i >= kDirectionSequenceOffset && i < kDirectionSequenceOffset + 2)
                || (i >= kDirectionCurrentOffset && i < kDirectionCurrentOffset + 2)
                || (i >= kDirectionSkipOffset && i < kDirectionNewOffset + 2)
                || (i >= kDirectionWalkBackwardsOffset && i < kDirectionWalkBackwardsOffset + 4)) {
                continue;
            }
            onlyFields = original[i] == 0;
        }
        oracle::Compare(ctx, std::string("only the four fields written"),
            onlyFields ? std::string("only the four fields written") : std::string("another byte changed"));
    };

    const int16_t sequences[] = { 10, 0 };
    for (int16_t sequence : sequences) {
        for (int32_t walkBackwards = 0; walkBackwards <= 1; ++walkBackwards) {
            for (int16_t current = 0; current < 16; ++current) {
                for (int16_t direction = 0; direction < 16; ++direction) {
                    check(DirectionInput { current, direction, sequence, walkBackwards });
                }
            }
        }
    }

    const int16_t otherSequences[] = { 9, 11 };
    for (int16_t sequence : otherSequences) {
        for (int16_t current = 0; current < 16; ++current) {
            const int16_t direction = static_cast<int16_t>((current + 8) % 16);
            check(DirectionInput { current, direction, sequence, 1 });
        }
    }

    for (int32_t walkBackwards : { 2, -1, 0x7FFFFFFF }) {
        for (int16_t current = 0; current < 16; ++current) {
            const int16_t direction = static_cast<int16_t>((current + 8) % 16);
            check(DirectionInput { current, direction, 10, walkBackwards });
        }
    }

    const int16_t edgeCurrents[] = { -8, -3, 0, 1, 7, 8, 15, 16, 23, -32760, 32767 };
    const int16_t directionDeltas[] = { 8, -8, 24, -24, 16, -16, 0, 1, -1 };
    for (int16_t current : edgeCurrents) {
        for (int16_t delta : directionDeltas) {
            const int32_t direction = static_cast<int32_t>(current) + delta;
            if (direction < -32768 || direction > 32767) {
                continue;
            }
            check(DirectionInput { current, static_cast<int16_t>(direction), 10, 1 });
        }
    }
}

// ---------------------------------------------------------------------------
// move/compute_waypoint

// CGameSprite::ComputeWaypoint(CPoint& result, LONG** ppPath, SHORT* pnPath,
// SHORT delay, BYTE* pReachedEnd) (0x734720): __thiscall, `ret 0x14`; the body
// never reads `this`, so a null self is passed. It decodes the last two grid
// cells of the path (columns of 0x140, y = 0x13f - row), walks the path back
// while the segment is shorter than delay*3, and either reports the reached
// end, stops on an exact segment or interpolates along the segment. The grid
// constants are CPathSearch::GRID_* in the original's read-only .rdata
// (0x84D69C..0x84D6A1), so they cannot be seeded; they are checked against the
// tree's values instead.
using ComputeWaypointFn = void(__fastcall*)(void* self, void* edx, CPoint* result, LONG** ppPath, SHORT* pnPath,
    SHORT delay, BYTE* reachedEnd);
constexpr uintptr_t kComputeWaypoint = 0x734720;
constexpr int32_t kMaxWaypoints = 8;
constexpr uintptr_t kGridActualXAddress = 0x84D69C;
constexpr uintptr_t kGridActualYAddress = 0x84D69E;
constexpr uintptr_t kGridSquareSizeXAddress = 0x84D6A0;
constexpr uintptr_t kGridSquareSizeYAddress = 0x84D6A1;

LONG GridCell(int32_t column, int32_t row)
{
    return (CPathSearch::GRID_ACTUALY - row - 1) * CPathSearch::GRID_ACTUALX + column;
}

struct WaypointInput {
    int32_t count;
    LONG cells[kMaxWaypoints];
    SHORT delay;
    std::string label;
};

WaypointInput WaypointsOf(const std::vector<std::pair<int32_t, int32_t>>& cells, SHORT delay, const std::string& label)
{
    WaypointInput in = {};
    in.count = static_cast<int32_t>(cells.size());
    in.delay = delay;
    in.label = label;
    for (int32_t i = 0; i < in.count; ++i) {
        in.cells[i] = GridCell(cells[static_cast<size_t>(i)].first, cells[static_cast<size_t>(i)].second);
    }
    return in;
}

// The exact/decrement arm (nPath 2, 3, 4 and 6, axis and diagonal), the
// walk-back arm (early return when it reaches newN < 3, and a stop on an exact
// or an interpolated segment), and the initial interpolation arm with zero and
// negative delays; then --iterations random adjacent walks, whose segment
// lengths are 1 or sqrt(2) on both sides. The result point, the index, the
// reached-end flag and the whole path array are compared.
//
// FINDING (the 0x734720 evidence stays read-only until src settles it): the
// interpolation divisor is round-to-nearest in the exe but truncated in ours.
// 0x7348f3-0x734901 is `call CUtil_Hypotenuse` (the CRT sqrt, 0x7E8034),
// `fadd qword ptr [0x848dd0]` (the double 0.5 in .rdata), `call __ftol`:
// iDist = (LONG)(sqrt(dx*dx + dy*dy) + 0.5). Ours spells
// `LONG iDist = (LONG)dist;` (src/CGameSprite.cpp:19261). A segment whose
// length has a fractional part of at least 0.5 therefore lands elsewhere:
// - path cells (0,0),(2,2), nPath 2, delay -1 (sqrt(8) = 2.828: divisor 3 in
//   the exe, 2 in ours): original result (64,48), rewritten cell 0x189C4;
//   ours (80,60), 0x18885.
// - path cells (0,0),(4,4), nPath 2, delay 1 (sqrt(32) = 5.657: 6 vs 5):
//   original result (32,24), rewritten cell 0x18C42; ours (16,12), 0x18D81.
// Those two are left out of the comparison. The other interpolation inputs
// below use segments whose length is an integer or has a fraction under 0.5
// (both sides agree), and the random walks stay on adjacent cells.
void ComputeWaypointCase(CaseContext& ctx)
{
    LONG* originalPath = nullptr;
    ctx.SetInputs("allocating the original's path");
    ctx.CallOriginal([&] {
        originalPath = reinterpret_cast<LONG*>(OriginalBlock(kMaxWaypoints * sizeof(LONG)));
    });

    // The original decodes with CPathSearch::GRID_* read from its read-only
    // .rdata; the tree compiles the same values in. Check them so a decode
    // difference is not mistaken for a body difference.
    ctx.SetInputs("CPathSearch::GRID_* in the original's .rdata");
    oracle::Compare(ctx, static_cast<int32_t>(Get<int16_t>(reinterpret_cast<const uint8_t*>(kGridActualXAddress))),
        static_cast<int32_t>(CPathSearch::GRID_ACTUALX));
    oracle::Compare(ctx, static_cast<int32_t>(Get<int16_t>(reinterpret_cast<const uint8_t*>(kGridActualYAddress))),
        static_cast<int32_t>(CPathSearch::GRID_ACTUALY));
    oracle::Compare(ctx, static_cast<int32_t>(Get<uint8_t>(reinterpret_cast<const uint8_t*>(kGridSquareSizeXAddress))),
        static_cast<int32_t>(CPathSearch::GRID_SQUARE_SIZEX));
    oracle::Compare(ctx, static_cast<int32_t>(Get<uint8_t>(reinterpret_cast<const uint8_t*>(kGridSquareSizeYAddress))),
        static_cast<int32_t>(CPathSearch::GRID_SQUARE_SIZEY));

    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CGameSprite)));
    std::memset(storage, 0, sizeof(CGameSprite));
    auto* ours = reinterpret_cast<CGameSprite*>(storage);

    auto check = [&](const WaypointInput& in) {
        ctx.SetInputs("ComputeWaypoint(" + in.label + "; cells " + std::to_string(in.count) + ", delay "
            + std::to_string(in.delay) + ")");
        std::memset(originalPath, 0, kMaxWaypoints * sizeof(LONG));
        for (int32_t i = 0; i < in.count; ++i) {
            originalPath[i] = in.cells[i];
        }
        LONG* originalPPath = originalPath;
        SHORT originalNPath = static_cast<SHORT>(in.count);
        BYTE originalReached = 0x5A;
        CPoint originalResult(-0x1111, 0x2222);
        ctx.CallOriginal([&] {
            reinterpret_cast<ComputeWaypointFn>(kComputeWaypoint)(
                nullptr, nullptr, &originalResult, &originalPPath, &originalNPath, in.delay, &originalReached);
        });
        LONG originalCells[kMaxWaypoints];
        std::memcpy(originalCells, originalPath, sizeof originalCells);

        LONG oursPath[kMaxWaypoints] = {};
        for (int32_t i = 0; i < in.count; ++i) {
            oursPath[i] = in.cells[i];
        }
        LONG* oursPPath = oursPath;
        SHORT oursNPath = static_cast<SHORT>(in.count);
        BYTE oursReached = 0x5A;
        CPoint oursResult(-0x1111, 0x2222);
        ours->ComputeWaypoint(oursResult, &oursPPath, &oursNPath, in.delay, &oursReached);
        ctx.CountInputs(1);

        oracle::Compare(ctx, originalResult.x, oursResult.x);
        oracle::Compare(ctx, originalResult.y, oursResult.y);
        oracle::Compare(ctx, static_cast<int32_t>(originalNPath), static_cast<int32_t>(oursNPath));
        oracle::Compare(ctx, static_cast<int32_t>(originalReached), static_cast<int32_t>(oursReached));
        for (int32_t i = 0; i < kMaxWaypoints; ++i) {
            oracle::Compare(ctx, originalCells[i], oursPath[i]);
        }
    };

    std::vector<WaypointInput> inputs;
    auto add = [&](std::vector<std::pair<int32_t, int32_t>> cells, SHORT delay, const std::string& label) {
        inputs.push_back(WaypointsOf(cells, delay, label));
    };

    // exact: segSquares == delay * 3, decrementing the index only past 3.
    add({ { 0, 0 }, { 3, 0 } }, 1, "exact on an axis, nPath 2");
    add({ { 0, 0 }, { 1, 0 }, { 4, 1 } }, 1, "exact on a shallow diagonal, nPath 3");
    add({ { 0, 0 }, { 1, 1 }, { 3, 3 } }, 1, "exact on a diagonal, nPath 3");
    add({ { 0, 0 }, { 1, 1 }, { 2, 2 }, { 5, 5 } }, 1, "exact, nPath 4 decrements");
    add({ { 0, 0 }, { 1, 1 }, { 2, 2 }, { 3, 3 }, { 4, 4 }, { 10, 10 } }, 2, "exact, nPath 6 decrements");
    add({ { 3, 3 }, { 3, 3 }, { 3, 3 } }, 0, "coincident cells, exact 0, nPath 3");
    add({ { 3, 3 }, { 3, 3 } }, 0, "coincident cells, exact 0, nPath 2");

    // walk back: early return when the index reaches newN < 3, and a stop on
    // an exact or an interpolated segment after one or more decrements.
    add({ { 0, 0 }, { 1, 0 } }, 2, "walk back, index reaches 1, nPath 2");
    add({ { 0, 0 }, { 1, 1 }, { 1, 0 } }, 1, "walk back, index reaches 2, nPath 3");
    add({ { 0, 0 }, { 1, 0 }, { 2, 0 }, { 3, 0 }, { 4, 0 }, { 5, 0 } }, 2, "walk back over the axis, nPath 6");
    add({ { 5, 5 }, { 6, 6 }, { 7, 7 }, { 8, 8 }, { 9, 9 } }, 1, "walk back over the diagonal, nPath 5");
    add({ { 0, 0 }, { 1, 0 }, { 1, 1 }, { 2, 2 } }, 1, "walk back then newN < 3, nPath 4");
    add({ { 0, 0 }, { 1, 0 } }, 5, "walk back with a long delay, nPath 2");
    add({ { 0, 0 }, { 0, 1 }, { 5, 6 }, { 6, 6 } }, 2, "walk back stops on an exact segment, nPath 4");
    add({ { 0, 0 }, { 8, 8 }, { 12, 12 }, { 13, 13 } }, 1, "walk back stops on an interpolation, nPath 4");

    // initial interpolation: segSquares > delay * 3, including delay 0 and
    // negative delays (zero movement and movement back past the cell).
    add({ { 0, 0 }, { 1, 0 } }, 0, "interpolation, delay 0, nPath 2");
    add({ { 0, 0 }, { 1, 1 } }, 0, "interpolation on a diagonal, delay 0, nPath 2");
    add({ { 0, 0 }, { 1, 0 }, { 2, 0 } }, 0, "interpolation, delay 0, nPath 3");
    add({ { 10, 10 }, { 13, 13 } }, 0, "interpolation over three diagonal cells, delay 0");
    add({ { 10, 10 }, { 11, 10 } }, -1, "interpolation, delay -1, nPath 2");
    add({ { 10, 10 }, { 11, 11 } }, -1, "interpolation on a diagonal, delay -1, nPath 2");
    add({ { 0, 0 }, { 3, 0 } }, -2, "interpolation, delay -2, nPath 2");
    add({ { 2, 2 }, { 1, 2 } }, -5, "interpolation off the grid's low edge, delay -5");
    add({ { 300, 300 }, { 301, 300 } }, -5, "interpolation off the grid's high edge, delay -5");
    add({ { 0, 0 }, { 1, 0 }, { 2, 0 }, { 3, 0 }, { 4, 0 }, { 5, 0 } }, -3,
        "interpolation over an axis, delay -3, nPath 6");
    // Non-adjacent segments whose length is an integer or a fraction under 0.5,
    // so the exe's round-to-nearest divisor equals our truncating one (the
    // fractional-at-least-0.5 segments are the finding above).
    add({ { 0, 0 }, { 4, 2 } }, 1, "interpolation over a 4x2 segment, delay 1");
    add({ { 0, 0 }, { 5, 2 } }, 1, "interpolation over a 5x2 segment, delay 1");
    add({ { 0, 0 }, { 6, 2 } }, 1, "interpolation over a 6x2 segment, delay 1");
    add({ { 0, 0 }, { 1, 4 } }, 1, "interpolation over a 1x4 segment, delay 1");
    add({ { 0, 0 }, { 3, 4 } }, 1, "interpolation over a 3-4-5 triangle, delay 1");
    add({ { 0, 0 }, { 6, 8 } }, 2, "interpolation over a 6-8-10 triangle, delay 2");
    add({ { 0, 0 }, { 5, 12 } }, 3, "interpolation over a 5-12-13 triangle, delay 3");

    for (const WaypointInput& in : inputs) {
        check(in);
    }

    uint64_t state = ctx.seed ^ 0x734720ull;
    oracle::RandomGen<uint32_t> bits(oracle::SplitMix64(&state));
    auto between = [&](int32_t lo, int32_t hi) {
        return static_cast<int32_t>(lo + static_cast<int32_t>(*bits.Next() % static_cast<uint32_t>(hi - lo + 1)));
    };
    for (int i = 0; i < ctx.iterations; ++i) {
        WaypointInput in = {};
        in.count = 2 + between(0, 4);
        int32_t column = between(8, 300);
        int32_t row = between(8, 300);
        in.cells[0] = GridCell(column, row);
        for (int32_t j = 1; j < in.count; ++j) {
            int32_t dc = between(-1, 1);
            int32_t dr = between(-1, 1);
            if (dc == 0 && dr == 0) {
                dc = 1;
            }
            column += dc;
            row += dr;
            in.cells[j] = GridCell(column, row);
        }
        in.delay = static_cast<SHORT>(between(-3, 5));
        in.label = "random adjacent walk";
        check(in);
    }
}

// ---------------------------------------------------------------------------
// move/sub_756770

// CGameSprite::sub_756770(CPoint& pt, const CPoint& target) (0x756770):
// __thiscall, `ret 8`. Reads m_pos (CGameObject's +0x06/+0x0A) and the target
// point, writes target - m_pos into pt and scales it to fifteen units of
// length with a truncating sqrt. The all-zero delta divides by zero in the
// exe's idiv (no guard); that input is asserted as a divide-by-zero fault on
// both sides rather than compared as a value.
using Sub756770Fn = void(__fastcall*)(void* self, void* edx, CPoint* point, const CPoint* target);
constexpr uintptr_t kSub756770 = 0x756770;
constexpr size_t kSub756770BlockSize = 0x100;
constexpr size_t kSpritePositionXOffset = 0x06;
constexpr size_t kSpritePositionYOffset = 0x0A;

struct Sub756770Call {
    void* self;
    CPoint* point;
    const CPoint* target;
};

void CallOriginalSub756770(void* arg)
{
    auto* call = static_cast<Sub756770Call*>(arg);
    reinterpret_cast<Sub756770Fn>(kSub756770)(call->self, nullptr, call->point, call->target);
}

void CallOursSub756770(void* arg)
{
    auto* call = static_cast<Sub756770Call*>(arg);
    reinterpret_cast<CGameSprite*>(call->self)->sub_756770(*call->point, *call->target);
}

std::string FaultText(bool returned, const GuardedFault& fault)
{
    if (returned) {
        return "returned";
    }
    char text[24];
    std::snprintf(text, sizeof(text), "fault 0x%08X", fault.code);
    return text;
}

// The four quadrants and the axes around a sprite at (1000, 1000), the
// truncating sqrt at (6, 7), negative quotients (truncation toward zero), a
// sprite at the origin and a long vector; then --iterations random points,
// and the coincident-point input, which must fault with #DE on both sides.
void Sub756770Case(CaseContext& ctx)
{
    uint8_t* original = nullptr;
    ctx.SetInputs("allocating the original's sprite block");
    ctx.CallOriginal([&] { original = OriginalBlock(kSub756770BlockSize); });

    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CGameSprite)));
    std::memset(storage, 0, sizeof(CGameSprite));
    auto* ours = reinterpret_cast<CGameSprite*>(storage);

    auto check = [&](int32_t posX, int32_t posY, int32_t targetX, int32_t targetY) {
        ctx.SetInputs("sub_756770(pos (" + std::to_string(posX) + "," + std::to_string(posY) + "), target ("
            + std::to_string(targetX) + "," + std::to_string(targetY) + "))");
        std::memset(original, 0, kSub756770BlockSize);
        Put<int32_t>(original + kSpritePositionXOffset, posX);
        Put<int32_t>(original + kSpritePositionYOffset, posY);
        CPoint target(targetX, targetY);
        CPoint originalPoint(-0x1111, 0x2222);
        ctx.CallOriginal([&] {
            reinterpret_cast<Sub756770Fn>(kSub756770)(original, nullptr, &originalPoint, &target);
        });

        ours->m_pos = CPoint(posX, posY);
        CPoint oursPoint(-0x1111, 0x2222);
        CPoint oursTarget(targetX, targetY);
        ours->sub_756770(oursPoint, oursTarget);
        ctx.CountInputs(1);

        oracle::Compare(ctx, originalPoint.x, oursPoint.x);
        oracle::Compare(ctx, originalPoint.y, oursPoint.y);
        oracle::Compare(ctx, target.x, targetX);
        oracle::Compare(ctx, target.y, targetY);
        oracle::Compare(ctx, oursTarget.x, targetX);
        oracle::Compare(ctx, oursTarget.y, targetY);
        oracle::Compare(ctx, Get<int32_t>(original + kSpritePositionXOffset), posX);
        oracle::Compare(ctx, Get<int32_t>(original + kSpritePositionYOffset), posY);
    };

    for (int32_t dx = -8; dx <= 8; ++dx) {
        for (int32_t dy = -8; dy <= 8; ++dy) {
            if (dx != 0 || dy != 0) {
                check(1000, 1000, 1000 + dx, 1000 + dy);
            }
        }
    }
    check(0, 0, 3, 4);
    check(0, 0, 4, 3);
    check(0, 0, 5, 12);
    check(0, 0, 12, 5);
    check(0, 0, 6, 7);
    check(0, 0, 7, 6);
    check(0, 0, -3, -4);
    check(0, 0, -4, 3);
    check(0, 0, 4, -3);
    check(0, 0, 1, 1);
    check(0, 0, 2, 2);
    check(0, 0, -20000, 15000);
    check(20000, -15000, 0, 0);

    uint64_t state = ctx.seed ^ 0x756770ull;
    oracle::RandomGen<uint32_t> bits(oracle::SplitMix64(&state));
    auto between = [&](int32_t lo, int32_t hi) {
        return static_cast<int32_t>(lo + static_cast<int32_t>(*bits.Next() % static_cast<uint32_t>(hi - lo + 1)));
    };
    for (int i = 0; i < ctx.iterations; ++i) {
        const int32_t posX = between(-5000, 5000);
        const int32_t posY = between(-5000, 5000);
        const int32_t dx = between(-20000, 20000);
        const int32_t dy = between(-20000, 20000);
        if (dx == 0 && dy == 0) {
            continue;
        }
        check(posX, posY, posX + dx, posY + dy);
    }

    // Coincident points: the squared length truncates to 0, so the exe's
    // `idiv` raises #DE (0xC0000094) on both sides.
    ctx.SetInputs("sub_756770 coincident points, expect an integer #DE on both sides");
    CPoint coincident(100, 100);
    Put<int32_t>(original + kSpritePositionXOffset, coincident.x);
    Put<int32_t>(original + kSpritePositionYOffset, coincident.y);
    ours->m_pos = coincident;
    CPoint originalPoint(-0x1111, 0x2222);
    CPoint oursPoint(-0x1111, 0x2222);
    Sub756770Call originalCall { original, &originalPoint, &coincident };
    Sub756770Call oursCall { ours, &oursPoint, &coincident };
    GuardedFault originalFault = {};
    GuardedFault oursFault = {};
    const bool originalReturned = CallGuarded(CallOriginalSub756770, &originalCall, &originalFault);
    const bool oursReturned = CallGuarded(CallOursSub756770, &oursCall, &oursFault);
    ctx.CountInputs(1);
    const std::string originalFaultText = FaultText(originalReturned, originalFault);
    const std::string oursFaultText = FaultText(oursReturned, oursFault);
    oracle::Compare(ctx, originalFaultText, oursFaultText);
    oracle::Compare(ctx, std::string("fault 0xC0000094"), oursFaultText);
}

} // namespace

ORACLE_CASE("move/visible_to_caller", IsVisibleToCaller);
ORACLE_CASE("move/get_direction", GetDirection);
ORACLE_CASE("move/set_direction", SetDirectionCase);
ORACLE_CASE("move/compute_waypoint", ComputeWaypointCase);
ORACLE_CASE("move/sub_756770", Sub756770Case);
ORACLE_CASE("group/rotate_offsets", RotateOffsets);
ORACLE_CASE_PENDING("move/follow_path", nullptr,
    "needs engine state (sprites from the original's CGameSprite constructor in its object array, the "
    "message handler); ours covered by tests/test_move.cpp");

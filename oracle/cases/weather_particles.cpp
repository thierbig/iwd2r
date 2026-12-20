// The weather particle bodies of CWeather.cpp, the original's against ours:
// CSnowFlake::CSnowFlake (0x558530), CSnowFlake::AsynchronousUpdate (0x558590),
// CRainDrop::CRainDrop (0x558710) and CRainDrop::AsynchronousUpdate (0x558730).
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Fixtures. Both particle classes are laid out at the exe's pack(2) offsets
// (CParticle.h / CWeather.h static_asserts: m_pos +0x12, m_vel +0x1E,
// m_nGravity +0x2A, CSnowFlake's m_nDriftWidth +0x2E, m_nDriftCounter +0x2F,
// m_nMeltTime +0x30 and m_nLastDriftVelocity +0x32; sizeof(CSnowFlake) 0x36,
// sizeof(CRainDrop) 0x2E). The original's particles are zeroed blocks from
// its operator new; ours are zeroed blocks of our classes' sizes. Each side's
// constructor runs first from the same srand seed (so CParticle's defaults and
// the flake's random drift velocity/melt width start equal), then the case
// writes the input's fields over that state at the same offsets on both sides.
// The compared result is every byte of the particle and the returned state
// byte. The next rand draw is compared after the two constructors too, so the
// flake ctor must consume the same two rolls in the same order.
//
// AsynchronousUpdate reads the world timer through
// g_pBaldurChitin->m_pObjectGame->m_worldTime.m_active (the byte at game
// +0x1B7C; the original loads g_pBaldurChitin 0x8CF6DC, then +0x1C54, then
// that byte) and calls CParticle::AsynchronousUpdate (0x7C3620, identical
// body on both sides) while the timer is active. The original's chitin/game
// are zeroed blocks linked through the original's globals; ours are zeroed
// CBaldurChitin/CInfGame storage with the same member set by name. The
// viewport RECTs are plain CRects; EqualRect is USER32's on both sides.
//
// Calling conventions (objdump of the vanilla exe): the two constructors are
// __thiscall, plain ret; both AsynchronousUpdate overloads take two RECT
// pointers on the stack and end in `ret 8`.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CInfGame.h"
#include "CParticle.h"
#include "CWeather.h"
#include "msvc_rand.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/generators.h"
#include "oracle/runner/registry.h"
#include "vanilla_config.h"

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <new>
#include <string>
#include <vector>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
using OriginalSrandFn = void(__cdecl*)(unsigned int);
using OriginalRandFn = int(__cdecl*)();
using ParticleCtorFn = void*(__fastcall*)(void* self, void* edx);
using ParticleUpdateFn = uint8_t(__fastcall*)(void* self, void* edx, const CRect* rOldViewPort,
    const CRect* rNewViewPort);

constexpr uintptr_t kOriginalNew = 0x7FC95B;
constexpr uintptr_t kSnowFlakeCtor = 0x558530;
constexpr uintptr_t kSnowFlakeUpdate = 0x558590;
constexpr uintptr_t kRainDropCtor = 0x558710;
constexpr uintptr_t kRainDropUpdate = 0x558730;

constexpr uintptr_t kOriginalChitin = 0x8CF6D8;
constexpr uintptr_t kOriginalBaldurChitin = 0x8CF6DC;
constexpr size_t kChitinSize = 0x2000;
constexpr size_t kChitinObjectGame = 0x1C54;
constexpr size_t kGameSize = 0x2000;
constexpr size_t kGameWorldTime = 0x1B78;
constexpr size_t kGameWorldTimerActive = 0x1B7C;

constexpr size_t kParticleSize = 0x2E;
constexpr size_t kSnowFlakeSize = 0x36;

// CParticle/CSnowFlake field offsets (the exe layout).
constexpr size_t kTimeStamp = 0x00;
constexpr size_t kTailLength = 0x02;
constexpr size_t kRenderTime = 0x04;
constexpr size_t kColor = 0x06;
constexpr size_t kType = 0x0A;
constexpr size_t kLifeSpan = 0x0C;
constexpr size_t kTag = 0x10;
constexpr size_t kPosX = 0x12;
constexpr size_t kPosY = 0x16;
constexpr size_t kPosZ = 0x1A;
constexpr size_t kVelX = 0x1E;
constexpr size_t kVelY = 0x22;
constexpr size_t kVelZ = 0x26;
constexpr size_t kGravity = 0x2A;
constexpr size_t kDriftWidth = 0x2E;
constexpr size_t kDriftCounter = 0x2F;
constexpr size_t kMeltTime = 0x30;
constexpr size_t kLastDriftVelocity = 0x32;

static_assert(sizeof(CParticle) == kParticleSize, "CParticle layout");
static_assert(sizeof(CSnowFlake) == kSnowFlakeSize, "CSnowFlake layout");
static_assert(sizeof(CRainDrop) == kParticleSize, "CRainDrop layout");
static_assert(offsetof(CParticle, m_pos) == kPosX, "m_pos offset");
static_assert(offsetof(CParticle, m_vel) == kVelX, "m_vel offset");
static_assert(offsetof(CParticle, m_nGravity) == kGravity, "m_nGravity offset");
static_assert(offsetof(CSnowFlake, m_nDriftWidth) == kDriftWidth, "m_nDriftWidth offset");
static_assert(offsetof(CSnowFlake, m_nMeltTime) == kMeltTime, "m_nMeltTime offset");
static_assert(offsetof(CSnowFlake, m_nLastDriftVelocity) == kLastDriftVelocity, "m_nLastDriftVelocity offset");

void OriginalSrand(unsigned int seed)
{
    reinterpret_cast<OriginalSrandFn>(static_cast<uintptr_t>(kVanillaSrand))(seed);
}

int OriginalRand()
{
    return reinterpret_cast<OriginalRandFn>(static_cast<uintptr_t>(kVanillaRand))();
}

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

template <class T>
void Put(uint8_t* at, size_t offset, T value)
{
    std::memcpy(at + offset, &value, sizeof(T));
}

template <class T>
T Get(const uint8_t* at, size_t offset)
{
    T value;
    std::memcpy(&value, at + offset, sizeof(T));
    return value;
}

std::string Bytes(const uint8_t* at, size_t size)
{
    static const char kHex[] = "0123456789ABCDEF";
    std::string text;
    text.reserve(size * 3);
    for (size_t i = 0; i < size; i++) {
        if (i != 0) {
            text += ' ';
        }
        text += kHex[at[i] >> 4];
        text += kHex[at[i] & 0xF];
    }
    return text;
}

struct OriginalGlobalsGuard {
    uint32_t chitin;
    uint32_t baldur;

    OriginalGlobalsGuard()
    {
        chitin = Get<uint32_t>(reinterpret_cast<const uint8_t*>(kOriginalChitin), 0);
        baldur = Get<uint32_t>(reinterpret_cast<const uint8_t*>(kOriginalBaldurChitin), 0);
    }
    ~OriginalGlobalsGuard()
    {
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalChitin), 0, chitin);
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0, baldur);
    }
};

// The world-timer fixture: a zeroed chitin pointing at a zeroed game whose
// CTimerWorld::m_active byte the input controls.
struct TimerFixture {
    uint8_t* originalChitin = nullptr;
    uint8_t* originalGame = nullptr;
    CBaldurChitin* ourChitin = nullptr;
    CInfGame* ourGame = nullptr;
    CBaldurChitin* savedBaldur = nullptr;
    CChitin* savedChitin = nullptr;

    TimerFixture()
    {
        originalChitin = OriginalBlock(kChitinSize);
        originalGame = OriginalBlock(kGameSize);
        Put<uint32_t>(originalChitin, kChitinObjectGame,
            static_cast<uint32_t>(reinterpret_cast<uintptr_t>(originalGame)));

        ourChitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
        ourGame = reinterpret_cast<CInfGame*>(new uint8_t[sizeof(CInfGame)]());
        ourChitin->m_pObjectGame = ourGame;

        savedBaldur = g_pBaldurChitin;
        savedChitin = g_pChitin;

        Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalChitin), 0,
            static_cast<uint32_t>(reinterpret_cast<uintptr_t>(originalChitin)));
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0,
            static_cast<uint32_t>(reinterpret_cast<uintptr_t>(originalChitin)));
        g_pBaldurChitin = ourChitin;
        g_pChitin = static_cast<CChitin*>(ourChitin);
    }

    ~TimerFixture()
    {
        g_pBaldurChitin = savedBaldur;
        g_pChitin = savedChitin;
        delete[] reinterpret_cast<uint8_t*>(ourGame);
        delete[] reinterpret_cast<uint8_t*>(ourChitin);
    }

    void SetActive(bool active)
    {
        Put<uint8_t>(originalGame, kGameWorldTimerActive, active ? 1 : 0);
        ourGame->m_worldTime.m_active = active ? TRUE : FALSE;
    }
};

// --- CSnowFlake::CSnowFlake (0x558530) ------------------------------------

void SnowFlakeCtorCase(CaseContext& ctx)
{
    // This generator supplies extra seeds; the fixed sweep below covers the
    // two parity classes and the roll boundaries.
    ctx.SetInputs("srand(1)");
    std::vector<unsigned int> seeds = { 1u, 2u, 3u, 4u, 5u, 7u, 8u, 9u, 15u, 16u, 17u, 255u, 256u,
        0x7FFFFFFFu, 0x80000000u, 0xFFFFFFFFu };
    auto gen = oracle::Random<uint32_t>(ctx.seed ^ 0x536E6F77466C616Bull); // "SnowFlak"
    for (int i = 0; i < ctx.iterations && i < 16; i++) {
        seeds.push_back(*gen.Next());
    }
    for (unsigned int seed : seeds) {
        ctx.SetInputs("CSnowFlake() srand(" + std::to_string(seed) + ")");
        uint8_t originalBytes[kSnowFlakeSize];
        int originalNext = 0;
        ctx.CallOriginal([&] {
            uint8_t* block = OriginalBlock(kSnowFlakeSize);
            OriginalSrand(seed);
            reinterpret_cast<ParticleCtorFn>(kSnowFlakeCtor)(block, nullptr);
            originalNext = OriginalRand();
            std::memcpy(originalBytes, block, kSnowFlakeSize);
        });

        auto* ourStorage = new uint8_t[sizeof(CSnowFlake)]();
        iwd2r_srand(seed);
        auto* ours = new (ourStorage) CSnowFlake();
        const int oursNext = iwd2r_rand();

        ctx.CountInputs(1);
        oracle::Compare(ctx, originalNext, oursNext);
        oracle::Compare(ctx, Bytes(originalBytes, kSnowFlakeSize),
            Bytes(reinterpret_cast<const uint8_t*>(ours), kSnowFlakeSize));
        ::operator delete[](ourStorage);
    }
}

// --- CRainDrop::CRainDrop (0x558710) --------------------------------------

void RainDropCtorCase(CaseContext& ctx)
{
    const unsigned int seeds[] = { 1u, 2u, 0x12345678u, 0xFFFFFFFFu };
    for (unsigned int seed : seeds) {
        ctx.SetInputs("CRainDrop() srand(" + std::to_string(seed) + ")");
        uint8_t originalBytes[kParticleSize];
        int originalNext = 0;
        ctx.CallOriginal([&] {
            uint8_t* block = OriginalBlock(kParticleSize);
            OriginalSrand(seed);
            reinterpret_cast<ParticleCtorFn>(kRainDropCtor)(block, nullptr);
            originalNext = OriginalRand();
            std::memcpy(originalBytes, block, kParticleSize);
        });

        auto* ourStorage = new uint8_t[sizeof(CRainDrop)]();
        iwd2r_srand(seed);
        auto* ours = new (ourStorage) CRainDrop();
        const int oursNext = iwd2r_rand();

        ctx.CountInputs(1);
        oracle::Compare(ctx, originalNext, oursNext);
        oracle::Compare(ctx, Bytes(originalBytes, kParticleSize),
            Bytes(reinterpret_cast<const uint8_t*>(ours), kParticleSize));
        ::operator delete[](ourStorage);
    }
}

// --- AsynchronousUpdate ---------------------------------------------------

struct ParticleState {
    int32_t posX = 0;
    int32_t posY = 0;
    int32_t posZ = 0;
    int32_t velX = 0;
    int32_t velY = 0;
    int32_t velZ = 0;
    int32_t gravity = 500;
    int32_t lifeSpan = 100;
    int16_t tailLength = 0;
    int16_t timeStamp = 0;
    uint32_t color = 0;
    uint16_t type = 1; // CONSTANT_VELOCITY
    uint8_t driftWidth = 5;
    uint8_t driftCounter = 0;
    uint16_t meltTime = 30;
    int32_t lastDriftVelocity = 1 << 10;
};

struct ViewPorts {
    CRect oldRect;
    CRect newRect;
};

struct UpdateInput {
    std::string name;
    bool active;
    ViewPorts ports;
    ParticleState state;
};

void WriteParticle(uint8_t* at, const ParticleState& s, bool snowFlake)
{
    Put<int16_t>(at, kTailLength, s.tailLength);
    Put<int16_t>(at, kTimeStamp, s.timeStamp);
    Put<uint32_t>(at, kColor, s.color);
    Put<uint16_t>(at, kType, s.type);
    Put<int32_t>(at, kLifeSpan, s.lifeSpan);
    Put<int32_t>(at, kPosX, s.posX);
    Put<int32_t>(at, kPosY, s.posY);
    Put<int32_t>(at, kPosZ, s.posZ);
    Put<int32_t>(at, kVelX, s.velX);
    Put<int32_t>(at, kVelY, s.velY);
    Put<int32_t>(at, kVelZ, s.velZ);
    Put<int32_t>(at, kGravity, s.gravity);
    if (snowFlake) {
        at[kDriftWidth] = s.driftWidth;
        at[kDriftCounter] = s.driftCounter;
        Put<uint16_t>(at, kMeltTime, s.meltTime);
        Put<int32_t>(at, kLastDriftVelocity, s.lastDriftVelocity);
    }
}

std::string StateText(const uint8_t* at, size_t size)
{
    return Bytes(at, size);
}

void RunSnowFlakeUpdate(CaseContext& ctx, TimerFixture& timer, const std::string& name,
    const ViewPorts& ports, const ParticleState& state, bool active)
{
    ctx.SetInputs(name);
    timer.SetActive(active);

    uint8_t originalBytes[kSnowFlakeSize];
    uint8_t originalReturn = 0;
    ctx.CallOriginal([&] {
        uint8_t* block = OriginalBlock(kSnowFlakeSize);
        OriginalSrand(0x51u);
        reinterpret_cast<ParticleCtorFn>(kSnowFlakeCtor)(block, nullptr);
        WriteParticle(block, state, true);
        originalReturn = reinterpret_cast<ParticleUpdateFn>(kSnowFlakeUpdate)(block, nullptr,
            &ports.oldRect, &ports.newRect);
        std::memcpy(originalBytes, block, kSnowFlakeSize);
    });

    auto* ourStorage = new uint8_t[sizeof(CSnowFlake)]();
    iwd2r_srand(0x51u);
    auto* ours = new (ourStorage) CSnowFlake();
    uint8_t* oursBytes = reinterpret_cast<uint8_t*>(ours);
    WriteParticle(oursBytes, state, true);
    const uint8_t oursReturn = ours->AsynchronousUpdate(ports.oldRect, ports.newRect);

    ctx.CountInputs(1);
    oracle::Compare(ctx, originalReturn, oursReturn);
    oracle::Compare(ctx, StateText(originalBytes, kSnowFlakeSize), StateText(oursBytes, kSnowFlakeSize));
    ::operator delete[](ourStorage);
}

void RunRainDropUpdate(CaseContext& ctx, TimerFixture& timer, const std::string& name,
    const ViewPorts& ports, const ParticleState& state, bool active)
{
    ctx.SetInputs(name);
    timer.SetActive(active);

    uint8_t originalBytes[kParticleSize];
    uint8_t originalReturn = 0;
    ctx.CallOriginal([&] {
        uint8_t* block = OriginalBlock(kParticleSize);
        OriginalSrand(0x52u);
        reinterpret_cast<ParticleCtorFn>(kRainDropCtor)(block, nullptr);
        WriteParticle(block, state, false);
        originalReturn = reinterpret_cast<ParticleUpdateFn>(kRainDropUpdate)(block, nullptr,
            &ports.oldRect, &ports.newRect);
        std::memcpy(originalBytes, block, kParticleSize);
    });

    auto* ourStorage = new uint8_t[sizeof(CRainDrop)]();
    iwd2r_srand(0x52u);
    auto* ours = new (ourStorage) CRainDrop();
    uint8_t* oursBytes = reinterpret_cast<uint8_t*>(ours);
    WriteParticle(oursBytes, state, false);
    const uint8_t oursReturn = ours->AsynchronousUpdate(ports.oldRect, ports.newRect);

    ctx.CountInputs(1);
    oracle::Compare(ctx, originalReturn, oursReturn);
    oracle::Compare(ctx, StateText(originalBytes, kParticleSize), StateText(oursBytes, kParticleSize));
    ::operator delete[](ourStorage);
}

void AddWrapInputs(std::vector<UpdateInput>& out, const ParticleState& base)
{
    const ViewPorts same { CRect(-100, -100, 100, 100), CRect(-100, -100, 100, 100) };
    const ViewPorts moved { CRect(-100, -100, 100, 100), CRect(-50, -60, 150, 140) };
    const ViewPorts moved2 { CRect(10, 20, 400, 320), CRect(40, 60, 460, 400) };

    // EqualRect arm: the wrap block is skipped entirely.
    out.push_back({ "same viewport, inside", false, same, base });

    // Horizontal reflection: x < left, x > right and inside (both inclusive
    // boundaries stay put).
    for (int posX : { -120, -100, -99, 0, 100, 101, 140 }) {
        ParticleState s = base;
        s.posX = posX;
        out.push_back({ "x=" + std::to_string(posX) + " moved viewport", false, moved, s });
    }

    // Vertical reflection: nTrueY = 3*y/4, nTrueY - z compared with top/bottom.
    for (int posY : { -80, 0, 60, 120, 200 }) {
        for (int posZ : { 0, 40, 100 }) {
            ParticleState s = base;
            s.posY = posY;
            s.posZ = posZ;
            out.push_back({ "y=" + std::to_string(posY) + " z=" + std::to_string(posZ) + " moved2", false,
                moved2, s });
        }
    }
}

void SnowFlakeUpdateCase(CaseContext& ctx)
{
    TimerFixture timer;
    std::vector<UpdateInput> inputs;
    ParticleState base;
    base.posX = 0;
    base.posY = 0;
    base.posZ = 100;
    base.driftWidth = 5;
    base.driftCounter = 0;
    base.meltTime = 30;
    base.lastDriftVelocity = 1024;
    base.type = 1;
    base.lifeSpan = 100;
    AddWrapInputs(inputs, base);

    // TIMER INACTIVE: no wrap change for same viewport, no drift/melt update.
    for (bool active : { false, true }) {
        for (int driftCounter : { 0, 3, 4, 5 }) {
            ParticleState s = base;
            s.driftCounter = static_cast<uint8_t>(driftCounter);
            s.velX = 77;
            inputs.push_back({ std::string("drift velx=77 counter=") + std::to_string(driftCounter)
                    + (active ? " active" : " inactive"),
                active, { CRect(0, 0, 0, 0), CRect(0, 0, 0, 0) }, s });
        }
        for (int velX : { 0, 77, -300 }) {
            ParticleState s = base;
            s.driftCounter = 4;
            s.velX = velX;
            s.velY = 11;
            s.velZ = 22;
            inputs.push_back({ std::string("drift flip velx=") + std::to_string(velX)
                    + (active ? " active" : " inactive"),
                active, { CRect(0, 0, 0, 0), CRect(0, 0, 0, 0) }, s });
        }
        // CParticle::AsynchronousUpdate arms: airborne (z > 0), grounded
        // (z <= 0 with tail), dead lifespan. Flake meltTime counts down only
        // when the returned state is not AIRBORN.
        for (int lifeSpan : { 0, 1, 100 }) {
            for (int posZ : { -1, 0, 1, 5000 }) {
                for (int tail : { 0, 1, 2 }) {
                    for (int melt : { 0, 1, 2, 29 }) {
                        ParticleState s = base;
                        s.lifeSpan = lifeSpan;
                        s.posZ = posZ;
                        s.tailLength = static_cast<int16_t>(tail);
                        s.meltTime = static_cast<uint16_t>(melt);
                        s.gravity = 500;
                        s.velZ = 0;
                        s.type = 1;
                        inputs.push_back({ "life=" + std::to_string(lifeSpan) + " z=" + std::to_string(posZ)
                                + " tail=" + std::to_string(tail) + " melt=" + std::to_string(melt)
                                + (active ? " active" : " inactive"),
                            active, { CRect(0, 0, 0, 0), CRect(0, 0, 0, 0) }, s });
                    }
                }
            }
        }
        // Non-constant-velocity gravity update of CParticle.
        for (int velZ : { -600, -500, 0, 500 }) {
            ParticleState s = base;
            s.type = 2; // NORMAL_VELOCITY, no CONSTANT_VELOCITY bit
            s.posZ = 100;
            s.velZ = velZ;
            s.lifeSpan = 10;
            inputs.push_back({ "normal velocity velz=" + std::to_string(velZ)
                    + (active ? " active" : " inactive"),
                active, { CRect(0, 0, 0, 0), CRect(0, 0, 0, 0) }, s });
        }
    }
    for (const UpdateInput& in : inputs) {
        RunSnowFlakeUpdate(ctx, timer, "SnowFlake::AsynchronousUpdate " + in.name, in.ports, in.state,
            in.active);
    }
}

void RainDropUpdateCase(CaseContext& ctx)
{
    TimerFixture timer;
    std::vector<UpdateInput> inputs;
    ParticleState base;
    base.posX = 0;
    base.posY = 0;
    base.posZ = 100;
    base.type = 2;
    base.lifeSpan = 100;
    AddWrapInputs(inputs, base);

    // Wind acceleration threshold: m_vel.x < VELOCITY_LIGHT_WIND (1024 at
    // 0x8E207C), adding VELOCITY_LIGHT_WIND_INC (100) before the timer check.
    for (int velX : { -2000, -1, 0, 99, 923, 924, 1023, 1024, 1025, 4096 }) {
        for (bool active : { false, true }) {
            ParticleState s = base;
            s.velX = velX;
            s.velY = 10;
            s.velZ = 20;
            s.type = 2;
            s.posZ = 100;
            s.lifeSpan = 50;
            s.gravity = 500;
            inputs.push_back({ std::string("wind velx=") + std::to_string(velX)
                    + (active ? " active" : " inactive"),
                active, { CRect(0, 0, 0, 0), CRect(0, 0, 0, 0) }, s });
        }
    }
    // Timer active: CParticle::AsynchronousUpdate's lifespans/z/tail arms.
    for (bool active : { false, true }) {
        for (int lifeSpan : { 0, 1, 100 }) {
            for (int posZ : { -1, 0, 1, 5000 }) {
                for (int tail : { 0, 1, 2 }) {
                    ParticleState s = base;
                    s.lifeSpan = lifeSpan;
                    s.posZ = posZ;
                    s.tailLength = static_cast<int16_t>(tail);
                    s.gravity = 500;
                    s.velZ = 0;
                    s.type = 2;
                    s.velX = 2000;
                    inputs.push_back({ "life=" + std::to_string(lifeSpan) + " z=" + std::to_string(posZ)
                            + " tail=" + std::to_string(tail) + (active ? " active" : " inactive"),
                        active, { CRect(0, 0, 0, 0), CRect(0, 0, 0, 0) }, s });
                }
            }
        }
    }
    for (const UpdateInput& in : inputs) {
        RunRainDropUpdate(ctx, timer, "RainDrop::AsynchronousUpdate " + in.name, in.ports, in.state,
            in.active);
    }
}

} // namespace

ORACLE_CASE("weather_particles/snow_flake_ctor", SnowFlakeCtorCase);
ORACLE_CASE("weather_particles/snow_flake_update", SnowFlakeUpdateCase);
ORACLE_CASE("weather_particles/rain_drop_ctor", RainDropCtorCase);
ORACLE_CASE("weather_particles/rain_drop_update", RainDropUpdateCase);

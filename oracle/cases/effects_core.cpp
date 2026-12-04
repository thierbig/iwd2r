// The gameplay core's effect bodies, the original's against ours:
// CGameEffect::ResolveEffect (0x4A3030), CGameEffectHeal::ApplyEffect
// (0x4AE200), CGameEffectVisible / CGameEffectDispelInvisible::ApplyEffect
// (0x4B2900, one folded body through both vtable entries),
// CGameEffectSlay::ApplyEffect (0x4B2F10) and
// CGameEffectRegeneration::OnAddSpecific (0x4B65B0).
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Fixtures. Every case that needs the engine gets both sides' g_pBaldurChitin
// (0x8CF6DC) -> m_pObjectGame (0x1C54) and g_pChitin (0x8CF6D8) pointing at a
// zeroed chitin block whose m_pObjectGame is a zeroed game block. A zeroed
// game answers GetCharacterPortraitNum with -1 (the sprite's m_id is -1) and
// the inlined InControl with TRUE (the network's service provider is 0), so
// the heal's healed-amount display and UpdatePortrait stay out while the
// sprite update flag is still written. The original's blocks are zeroed
// storage from its operator new (0x7FC95B) with only the read fields written
// by raw exe offset; ours are zeroed storage with the named members set. The
// original's world timer (game +0x1B78) and cut-scene flag (game +0x43E6)
// are raw offsets.
//
// A zeroed CGameSprite block gets a fake vtable: slot +0x10 answers GetAIType
// with the block's own m_typeAI, slot +0x78 records AddEffect (the slay case).
// The original's __thiscall call sites expect the callee to pop their stack
// arguments, so every stub that takes arguments is declared __stdcall with
// exactly the caller's stack arguments (the slot holds a plain function
// address; ecx, the object, is not needed by the stubs).
//
// The state each body writes is compared through our members and the
// original's exe offsets. The heal rolls dice, so each side is srand()ed with
// the same seed before its call and the draw after the call is compared too
// (both sides use the VC6 generator; compat/msvc_rand.h).
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CAIObjectType.h"
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CDerivedStats.h"
#include "CGameEffect.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CSound.h"
#include "msvc_rand.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/generators.h"
#include "oracle/runner/registry.h"
#include "vanilla_config.h"

#include <cstdint>
#include <cstring>
#include <initializer_list>
#include <new>
#include <string>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;
using OriginalSrandFn = void(__cdecl*)(unsigned int);
using OriginalRandFn = int(__cdecl*)();
using OriginalCStringCtorFn = void(__fastcall*)(void* self, void* edx, const char* text);
constexpr uintptr_t kOriginalCStringCtor = 0x7FCC88;

constexpr uintptr_t kChitinGlobal = 0x8CF6D8;
constexpr uintptr_t kBaldurChitinGlobal = 0x8CF6DC;
constexpr size_t kObjectGameOffset = 0x1C54;
constexpr size_t kChitinBlockSize = 0x1C58;
constexpr size_t kGameBlockSize = 0x4820;
constexpr size_t kSpriteBlockSize = 0x7800;
constexpr size_t kEffectBlockSize = 0x190;
constexpr size_t kAITypeSize = 0x3C;

// CGameEffect offsets in the exe: vtable at +0, CGameEffectBase at +4.
constexpr size_t kEffectIDOffset = 0x0C;
constexpr size_t kEffectAmountOffset = 0x18;
constexpr size_t kEffectDWFlagsOffset = 0x1C;
constexpr size_t kEffectDurationTypeOffset = 0x20;
constexpr size_t kEffectDurationOffset = 0x24;
constexpr size_t kEffectNumDiceOffset = 0x34;
constexpr size_t kEffectDiceSizeOffset = 0x38;
constexpr size_t kEffectSourceOffset = 0x7C;
constexpr size_t kEffectCasterLevelOffset = 0xC4;
constexpr size_t kEffectSecondaryTypeOffset = 0xCC;
constexpr size_t kEffectSourceIDOffset = 0x10C;
constexpr size_t kEffectDoneOffset = 0x110;
constexpr size_t kEffectField118Offset = 0x118;

// CGameSprite offsets in the exe.
constexpr size_t kSpriteAITypeOffset = 0x20;
constexpr size_t kSpriteIdOffset = 0x5C;
constexpr size_t kSpriteBaseStatsOffset = 0x5A4;
constexpr size_t kSpriteBaseFlagsOffset = 0x5AC;
constexpr size_t kSpriteBaseGeneralStateOffset = 0x5BC;
constexpr size_t kSpriteBaseHitPointsOffset = 0x5C0;
constexpr size_t kSpriteDerivedStatsOffset = 0x920;
constexpr size_t kSpriteDerivedGeneralStateOffset = 0x920;
constexpr size_t kSpriteDerivedMaxHitPointsOffset = 0x924;
constexpr size_t kSpriteTempStatsOffset = 0x1778;
constexpr size_t kSpriteTempGeneralStateOffset = 0x1778;
constexpr size_t kSpriteTempMaxHitPointsOffset = 0x177C;
constexpr size_t kSpriteTempLuckOffset = 0x17B4;
constexpr size_t kSpriteSendSpriteUpdateOffset = 0x752E;

// The exe's game block (g_pBaldurChitin's m_pObjectGame).
constexpr size_t kGameWorldTimeOffset = 0x1B78;
constexpr size_t kGameCutSceneOffset = 0x43E6;

// The exe's CAIObjectType::NOT_SPRITE (0x8C76C8): ResolveEffect compares the
// sprite's GetAIType against it field for field.
constexpr uintptr_t kOriginalNotSprite = 0x8C76C8;

// Fake-vtable slots in bytes; both layouts number the virtuals the same way
// (CGameEffect: ApplyEffect +8, OnRemove +0x24; CGameObject: GetAIType +0x10;
// CGameAIBase: AddEffect +0x78).
constexpr size_t kVtableApplyEffect = 0x08;
constexpr size_t kVtableGetAIType = 0x10;
constexpr size_t kVtableOnRemove = 0x24;
constexpr size_t kVtableAddEffect = 0x78;
// The arrays are indexed by byte offset / 4; kNoSlot disables a slot.
constexpr size_t kVtableSlots = 0x80 / 4;
constexpr size_t kNoSlot = 0x80;

void* OriginalNew(size_t size)
{
    return reinterpret_cast<OriginalNewFn>(kOriginalNew)(size);
}

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(OriginalNew(size));
    std::memset(at, 0, size);
    return at;
}

uint32_t Address(const void* p)
{
    return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(p));
}

template <class T>
void Put(uint8_t* at, T value)
{
    std::memcpy(at, &value, sizeof(T));
}

template <class T>
T Get(const uint8_t* at)
{
    T value;
    std::memcpy(&value, at, sizeof(T));
    return value;
}

void OriginalSrand(unsigned int seed)
{
    reinterpret_cast<OriginalSrandFn>(static_cast<uintptr_t>(kVanillaSrand))(seed);
}

int OriginalRand()
{
    return reinterpret_cast<OriginalRandFn>(static_cast<uintptr_t>(kVanillaRand))();
}

uintptr_t __fastcall NeutralStub(const void*, void*)
{
    return 0;
}

// The virtuals the covered bodies dispatch on the effect object. All are
// __thiscall with one stack argument, so a __stdcall stub pops exactly it.
int g_applyResult = FALSE;
int g_applyCalls = 0;
int g_onRemoveCalls = 0;

int __stdcall ApplyEffectStub(const void*)
{
    ++g_applyCalls;
    return g_applyResult;
}

void __stdcall OnRemoveStub(const void*)
{
    ++g_onRemoveCalls;
}

// CGameAIBase::AddEffect(effect, list, noSave, immediateApply): four stack
// arguments under the sprite's this.
struct AddRecord {
    void* effect;
    int list;
    int noSave;
    int immediateApply;
};
constexpr int kMaxAddRecords = 4;
AddRecord g_addRecords[kMaxAddRecords];
int g_addCount = 0;

void __stdcall AddEffectStub(void* effect, int list, int noSave, int immediateApply)
{
    if (g_addCount < kMaxAddRecords) {
        AddRecord& record = g_addRecords[g_addCount];
        record.effect = effect;
        record.list = list;
        record.noSave = noSave;
        record.immediateApply = immediateApply;
    }
    ++g_addCount;
}

void ResetCalls()
{
    g_applyCalls = 0;
    g_onRemoveCalls = 0;
    g_addCount = 0;
    std::memset(g_addRecords, 0, sizeof(g_addRecords));
}

size_t g_oursAITypeOffset = 0;

void* __fastcall OriginalAITypeStub(void* self, void* edx)
{
    (void)edx;
    return static_cast<uint8_t*>(self) + kSpriteAITypeOffset;
}

void* __fastcall OursAITypeStub(void* self, void* edx)
{
    (void)edx;
    return static_cast<uint8_t*>(self) + g_oursAITypeOffset;
}

void* g_effectVtable[kVtableSlots];
void* g_originalSpriteVtable[kVtableSlots];
void* g_oursSpriteVtable[kVtableSlots];
// The zeroed original chitin block gets an all-neutral vtable too: nothing
// the covered bodies reach is supposed to dispatch on it, but a NULL vtable
// would fault outright if some callee (CSound's constructor, say) does.
void* g_chitinVtable[kVtableSlots];

void FillVtable(void* (&vtable)[kVtableSlots], size_t applyEffect, size_t getAIType, size_t onRemove, size_t addEffect,
    void* applyEffectStub, void* getAITypeStub, void* onRemoveStub, void* addEffectStub)
{
    for (size_t slot = 0; slot < kVtableSlots; ++slot) {
        vtable[slot] = reinterpret_cast<void*>(&NeutralStub);
    }
    if (applyEffect < kNoSlot) {
        vtable[applyEffect / 4] = applyEffectStub;
    }
    if (getAIType < kNoSlot) {
        vtable[getAIType / 4] = getAITypeStub;
    }
    if (onRemove < kNoSlot) {
        vtable[onRemove / 4] = onRemoveStub;
    }
    if (addEffect < kNoSlot) {
        vtable[addEffect / 4] = addEffectStub;
    }
}

void BuildVtables()
{
    FillVtable(g_effectVtable, kVtableApplyEffect, kNoSlot, kVtableOnRemove, kNoSlot,
        reinterpret_cast<void*>(&ApplyEffectStub), nullptr, reinterpret_cast<void*>(&OnRemoveStub), nullptr);
    FillVtable(g_originalSpriteVtable, kNoSlot, kVtableGetAIType, kNoSlot, kVtableAddEffect,
        nullptr, reinterpret_cast<void*>(&OriginalAITypeStub), nullptr, reinterpret_cast<void*>(&AddEffectStub));
    FillVtable(g_oursSpriteVtable, kNoSlot, kVtableGetAIType, kNoSlot, kVtableAddEffect,
        nullptr, reinterpret_cast<void*>(&OursAITypeStub), nullptr, reinterpret_cast<void*>(&AddEffectStub));
    FillVtable(g_chitinVtable, kNoSlot, kNoSlot, kNoSlot, kNoSlot, nullptr, nullptr, nullptr, nullptr);
}

// Puts our globals back when the case ends, however it ends.
struct GlobalsRestore {
    CChitin* chitin = g_pChitin;
    CBaldurChitin* baldurChitin = g_pBaldurChitin;
    CSoundMixer* soundMixer = CSound::m_pSoundMixer;
    ~GlobalsRestore()
    {
        g_pChitin = chitin;
        g_pBaldurChitin = baldurChitin;
        CSound::m_pSoundMixer = soundMixer;
    }
};

struct EngineFixture {
    uint8_t* originalChitin = nullptr;
    uint8_t* originalGame = nullptr;
    CBaldurChitin* oursChitin = nullptr;
    CInfGame* oursGame = nullptr;
};

// One chitin block per side with both globals pointing at it and its
// m_pObjectGame at a zeroed game block. The original's live in its heap and
// are never freed; ours in ours (the case leaks its fixture too).
EngineFixture MakeEngineFixture(CaseContext& ctx)
{
    EngineFixture fixture;
    auto* oursChitin = static_cast<uint8_t*>(::operator new(sizeof(CBaldurChitin)));
    std::memset(oursChitin, 0, sizeof(CBaldurChitin));
    auto* oursGame = static_cast<uint8_t*>(::operator new(sizeof(CInfGame)));
    std::memset(oursGame, 0, sizeof(CInfGame));
    fixture.oursChitin = reinterpret_cast<CBaldurChitin*>(oursChitin);
    fixture.oursGame = reinterpret_cast<CInfGame*>(oursGame);
    fixture.oursChitin->m_pObjectGame = fixture.oursGame;
    g_pChitin = fixture.oursChitin;
    g_pBaldurChitin = fixture.oursChitin;

    ctx.SetInputs("building both sides' chitin and game blocks");
    ctx.CallOriginal([&] {
        fixture.originalChitin = OriginalBlock(kChitinBlockSize);
        fixture.originalGame = OriginalBlock(kGameBlockSize);
        Put<uint32_t>(fixture.originalChitin, Address(g_chitinVtable));
        Put<uint32_t>(fixture.originalChitin + kObjectGameOffset, Address(fixture.originalGame));
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kBaldurChitinGlobal), Address(fixture.originalChitin));
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kChitinGlobal), Address(fixture.originalChitin));
    });
    return fixture;
}

struct SpriteFixture {
    uint8_t* original = nullptr;
    CGameSprite* ours = nullptr;
};

SpriteFixture MakeSpriteFixture(CaseContext& ctx, void* originalVtable, void* oursVtable)
{
    SpriteFixture fixture;
    ctx.SetInputs("building both sides' sprite blocks");
    ctx.CallOriginal([&] {
        fixture.original = OriginalBlock(kSpriteBlockSize);
        Put<uint32_t>(fixture.original, Address(originalVtable));
    });
    auto* storage = static_cast<uint8_t*>(::operator new(sizeof(CGameSprite)));
    std::memset(storage, 0, sizeof(CGameSprite));
    Put<uint32_t>(storage, Address(oursVtable));
    fixture.ours = reinterpret_cast<CGameSprite*>(storage);
    g_oursAITypeOffset = static_cast<size_t>(reinterpret_cast<uint8_t*>(&fixture.ours->m_typeAI) - storage);
    return fixture;
}

struct EffectFixture {
    uint8_t* original = nullptr;
    CGameEffect* ours = nullptr;
};

EffectFixture MakeEffectFixture(CaseContext& ctx, void* vtable)
{
    EffectFixture fixture;
    ctx.SetInputs("building both sides' effect blocks");
    ctx.CallOriginal([&] {
        fixture.original = OriginalBlock(kEffectBlockSize);
        Put<uint32_t>(fixture.original, Address(vtable));
    });
    auto* storage = static_cast<uint8_t*>(::operator new(sizeof(CGameEffect)));
    std::memset(storage, 0, sizeof(CGameEffect));
    Put<uint32_t>(storage, Address(vtable));
    fixture.ours = reinterpret_cast<CGameEffect*>(storage);
    return fixture;
}

template <class T, class U>
bool CompareField(CaseContext& ctx, const std::string& inputs, const char* field, const T& original, const U& ours)
{
    ctx.SetInputs(inputs + ", " + field);
    return oracle::Compare(ctx, original, ours);
}

// ---------------------------------------------------------------------------
// effects_core/resolve_effect: CGameEffect::ResolveEffect (0x4A3030)

using ResolveEffectFn = int32_t(__fastcall*)(void* self, void* edx, void* sprite);
constexpr uintptr_t kResolveEffect = 0x4A3030;

struct ResolveFixture {
    EngineFixture engine;
    SpriteFixture sprite;
    EffectFixture effect;
};

struct ResolveInput {
    uint32_t durationType;
    uint32_t duration;
    uint32_t done;
    uint32_t secondaryType;
    int32_t field118;
    uint32_t gameTime;
    bool notSprite;
    bool applyResult;
};

std::string Describe(const ResolveInput& in)
{
    return "durationType " + std::to_string(in.durationType) + ", duration " + std::to_string(in.duration)
        + ", game time " + std::to_string(in.gameTime) + ", m_done " + std::to_string(in.done)
        + ", m_secondaryType " + std::to_string(in.secondaryType) + ", field_118 " + std::to_string(in.field118)
        + ", AI " + (in.notSprite ? "NOT_SPRITE" : "zeroed") + ", ApplyEffect "
        + (in.applyResult ? "TRUE" : "FALSE");
}

void SetOursAIType(CAIObjectType& type, bool notSprite)
{
    std::memset(&type, 0, sizeof(type));
    if (!notSprite) {
        return;
    }
    type.m_nEnemyAlly = CAIObjectType::NOT_SPRITE.m_nEnemyAlly;
    type.m_nGeneral = CAIObjectType::NOT_SPRITE.m_nGeneral;
    type.m_nRace = CAIObjectType::NOT_SPRITE.m_nRace;
    type.m_nSubRace = CAIObjectType::NOT_SPRITE.m_nSubRace;
    type.m_nClassMask = CAIObjectType::NOT_SPRITE.m_nClassMask;
    type.m_nSpecific = CAIObjectType::NOT_SPRITE.m_nSpecific;
    type.m_nAlignment = CAIObjectType::NOT_SPRITE.m_nAlignment;
    type.m_nGender = CAIObjectType::NOT_SPRITE.m_nGender;
    type.m_nInstance = CAIObjectType::NOT_SPRITE.m_nInstance;
}

void PutOriginalResolveInput(const ResolveFixture& fixture, const ResolveInput& in)
{
    if (in.notSprite) {
        std::memcpy(fixture.sprite.original + kSpriteAITypeOffset, reinterpret_cast<const void*>(kOriginalNotSprite),
            kAITypeSize);
    } else {
        std::memset(fixture.sprite.original + kSpriteAITypeOffset, 0, kAITypeSize);
    }
    Put<uint32_t>(fixture.effect.original + kEffectDurationTypeOffset, in.durationType);
    Put<uint32_t>(fixture.effect.original + kEffectDurationOffset, in.duration);
    Put<uint32_t>(fixture.effect.original + kEffectDoneOffset, in.done);
    Put<uint32_t>(fixture.effect.original + kEffectSecondaryTypeOffset, in.secondaryType);
    Put<int32_t>(fixture.effect.original + kEffectField118Offset, in.field118);
    Put<uint32_t>(fixture.engine.originalGame + kGameWorldTimeOffset, in.gameTime);
}

void PutOursResolveInput(const ResolveFixture& fixture, const ResolveInput& in)
{
    SetOursAIType(fixture.sprite.ours->m_typeAI, in.notSprite);
    fixture.effect.ours->m_durationType = in.durationType;
    fixture.effect.ours->m_duration = in.duration;
    fixture.effect.ours->m_done = static_cast<BOOL>(in.done);
    fixture.effect.ours->m_secondaryType = in.secondaryType;
    fixture.effect.ours->field_118 = in.field118;
    fixture.engine.oursGame->m_worldTime.m_gameTime = in.gameTime;
}

void CheckResolve(CaseContext& ctx, const ResolveFixture& fixture, const ResolveInput& in)
{
    const std::string inputs = "ResolveEffect(" + Describe(in) + ")";
    ctx.SetInputs(inputs);
    g_applyResult = in.applyResult ? TRUE : FALSE;

    int32_t originalResult = 0;
    int originalApplyCalls = 0;
    int originalOnRemoveCalls = 0;
    uint32_t originalDurationType = 0;
    uint32_t originalDuration = 0;
    uint32_t originalDone = 0;
    uint32_t originalSecondaryType = 0;
    ResetCalls();
    ctx.CallOriginal([&] {
        PutOriginalResolveInput(fixture, in);
        originalResult = reinterpret_cast<ResolveEffectFn>(kResolveEffect)(
            fixture.effect.original, nullptr, fixture.sprite.original);
    });
    originalApplyCalls = g_applyCalls;
    originalOnRemoveCalls = g_onRemoveCalls;
    originalDurationType = Get<uint32_t>(fixture.effect.original + kEffectDurationTypeOffset);
    originalDuration = Get<uint32_t>(fixture.effect.original + kEffectDurationOffset);
    originalDone = Get<uint32_t>(fixture.effect.original + kEffectDoneOffset);
    originalSecondaryType = Get<uint32_t>(fixture.effect.original + kEffectSecondaryTypeOffset);

    ResetCalls();
    PutOursResolveInput(fixture, in);
    const int32_t oursResult = fixture.effect.ours->CGameEffect::ResolveEffect(fixture.sprite.ours);

    ctx.CountInputs(1);
    CompareField(ctx, inputs, "the return", originalResult, oursResult);
    CompareField(ctx, inputs, "the ApplyEffect calls", originalApplyCalls, g_applyCalls);
    CompareField(ctx, inputs, "the OnRemove calls", originalOnRemoveCalls, g_onRemoveCalls);
    CompareField(ctx, inputs, "m_durationType", originalDurationType,
        static_cast<uint32_t>(fixture.effect.ours->m_durationType));
    CompareField(ctx, inputs, "m_duration", originalDuration, static_cast<uint32_t>(fixture.effect.ours->m_duration));
    CompareField(ctx, inputs, "m_done", originalDone, static_cast<uint32_t>(fixture.effect.ours->m_done));
    CompareField(ctx, inputs, "m_secondaryType", originalSecondaryType,
        static_cast<uint32_t>(fixture.effect.ours->m_secondaryType));
    ctx.SetInputs(inputs);
}

void ResolveEffectCase(CaseContext& ctx)
{
    GlobalsRestore restore;
    BuildVtables();
    ResolveFixture fixture;
    fixture.engine = MakeEngineFixture(ctx);
    fixture.sprite = MakeSpriteFixture(ctx, g_originalSpriteVtable, g_oursSpriteVtable);
    fixture.effect = MakeEffectFixture(ctx, g_effectVtable);

    auto check = [&](uint32_t durationType, uint32_t duration, uint32_t gameTime, uint32_t secondaryType,
                     bool notSprite, bool applyResult, int32_t field118) {
        ResolveInput in = {};
        in.durationType = durationType;
        in.duration = duration;
        in.done = 0;
        in.secondaryType = secondaryType;
        in.field118 = field118;
        in.gameTime = gameTime;
        in.notSprite = notSprite;
        in.applyResult = applyResult;
        CheckResolve(ctx, fixture, in);
    };

    // The duration-type conversions: 0 falls through to ApplyEffect after the
    // rewrite, 3/4/5 return TRUE at once, and m_duration's arithmetic wraps.
    const uint32_t times[] = { 0, 1, 100, 0x7FFFFFFF };
    const uint32_t durations[] = { 0, 1, 15, 100, 0xFFFFFFFE };
    for (const uint32_t durationType : { 0u, 3u, 4u, 5u }) {
        const bool applies = durationType == 0;
        for (const uint32_t gameTime : times) {
            for (const uint32_t duration : durations) {
                for (const uint32_t secondaryType : { 0u, 1u }) {
                    if (applies) {
                        check(durationType, duration, gameTime, secondaryType, false, true, 0);
                        check(durationType, duration, gameTime, secondaryType, false, false, 0);
                    } else {
                        check(durationType, duration, gameTime, secondaryType, false, true, 0);
                    }
                }
            }
        }
    }

    // 0x1000: expired (m_done, OnRemove, no ApplyEffect) and not expired (the
    // ordinary ApplyEffect tail), around the unsigned compare with the world
    // time.
    for (const uint32_t gameTime : times) {
        for (const uint32_t duration : { 0u, 1u, 100u, 0x7FFFFFFFu, 0xFFFFFFFEu, 0x80000000u }) {
            for (const uint32_t secondaryType : { 0u, 1u }) {
                check(0x1000u, duration, gameTime, secondaryType, false, true, 0);
                check(0x1000u, duration, gameTime, secondaryType, false, false, 0);
            }
        }
    }

    // 6/7/8 on the not-yet arm only: their expiry arm calls sub_4A3FF0 and
    // DisplayString, which stay out of the case.
    for (const uint32_t durationType : { 6u, 7u, 8u }) {
        for (const uint32_t gameTime : { 0u, 1u, 100u, 0x7FFFFFFEu }) {
            check(durationType, gameTime + 1, gameTime, 1, false, true, 0);
            check(durationType, gameTime + 1, gameTime, 0, false, false, 0);
            check(durationType, gameTime + 1000, gameTime, 1, false, true, 0x1234);
        }
    }

    // Other duration types take the ordinary ApplyEffect tail unchanged.
    for (const uint32_t durationType : { 1u, 2u, 9u, 0xFFFFu, 0xFFFFFFFFu }) {
        check(durationType, 50, 100, 1, false, true, 0);
        check(durationType, 50, 100, 0, false, false, 0);
    }

    // The NOT_SPRITE early FALSE, before the world timer is read.
    for (const uint32_t durationType : { 0u, 3u, 0x1000u, 9u }) {
        check(durationType, 10, 100, 1, true, true, 0);
        check(durationType, 10, 100, 0, true, false, 0);
    }

    // Random combinations; 6/7/8 stay on the not-yet arm.
    uint64_t state = ctx.seed ^ 0x5265736F6C766500ull; // "Resolv"
    auto bits = [&] { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };
    for (int i = 0; i < ctx.iterations; ++i) {
        ResolveInput in = {};
        const uint32_t durationTypes[] = { 0, 3, 4, 5, 6, 7, 8, 0x1000, 1, 2, 9 };
        in.durationType = durationTypes[bits() % (sizeof(durationTypes) / sizeof(durationTypes[0]))];
        in.gameTime = times[bits() % (sizeof(times) / sizeof(times[0]))];
        in.duration = bits();
        if (in.durationType >= 6 && in.durationType <= 8) {
            in.duration = in.gameTime + 1 + (bits() % 1000);
        }
        in.done = bits() & 1;
        in.secondaryType = (bits() % 3 == 0) ? 1 : 0;
        in.field118 = static_cast<int32_t>(bits());
        in.notSprite = bits() % 16 == 0;
        in.applyResult = (bits() & 1) != 0;
        CheckResolve(ctx, fixture, in);
    }
}

// ---------------------------------------------------------------------------
// effects_core/heal: CGameEffectHeal::ApplyEffect (0x4AE200)

using HealEffectFn = int32_t(__fastcall*)(void* self, void* edx, void* sprite);
constexpr uintptr_t kHealEffect = 0x4AE200;

struct HealFixture {
    EngineFixture engine;
    SpriteFixture sprite;
    EffectFixture effect;
};

struct HealInput {
    int32_t effectAmount;
    uint32_t numDice;
    uint32_t diceSize;
    uint32_t dwFlags;
    uint32_t durationType;
    uint32_t secondaryType;
    int32_t baseHitPoints;
    int32_t derivedMaxHitPoints;
    int32_t tempMaxHitPoints;
    int32_t luck;
    unsigned int seed;
};

std::string Describe(const HealInput& in)
{
    return "mode " + std::to_string(in.dwFlags) + ", amount " + std::to_string(in.effectAmount) + ", dice "
        + std::to_string(in.numDice) + "d" + std::to_string(in.diceSize) + ", luck " + std::to_string(in.luck)
        + ", hp " + std::to_string(in.baseHitPoints) + "/" + std::to_string(in.derivedMaxHitPoints) + "/"
        + std::to_string(in.tempMaxHitPoints) + ", durationType " + std::to_string(in.durationType)
        + ", m_secondaryType " + std::to_string(in.secondaryType) + ", srand(" + std::to_string(in.seed) + ")";
}

void PutOriginalHealInput(const HealFixture& fixture, const HealInput& in)
{
    Put<int32_t>(fixture.effect.original + kEffectAmountOffset, in.effectAmount);
    Put<uint32_t>(fixture.effect.original + kEffectNumDiceOffset, in.numDice);
    Put<uint32_t>(fixture.effect.original + kEffectDiceSizeOffset, in.diceSize);
    Put<uint32_t>(fixture.effect.original + kEffectDWFlagsOffset, in.dwFlags);
    Put<uint32_t>(fixture.effect.original + kEffectDurationTypeOffset, in.durationType);
    Put<uint32_t>(fixture.effect.original + kEffectSecondaryTypeOffset, in.secondaryType);
    Put<int32_t>(fixture.sprite.original + kSpriteIdOffset, -1);
    Put<int16_t>(fixture.sprite.original + kSpriteBaseHitPointsOffset, static_cast<int16_t>(in.baseHitPoints));
    Put<int16_t>(fixture.sprite.original + kSpriteDerivedMaxHitPointsOffset,
        static_cast<int16_t>(in.derivedMaxHitPoints));
    Put<int16_t>(fixture.sprite.original + kSpriteTempMaxHitPointsOffset,
        static_cast<int16_t>(in.tempMaxHitPoints));
    Put<int16_t>(fixture.sprite.original + kSpriteTempLuckOffset, static_cast<int16_t>(in.luck));
}

void PutOursHealInput(const HealFixture& fixture, const HealInput& in)
{
    fixture.effect.ours->m_effectAmount = in.effectAmount;
    fixture.effect.ours->m_numDice = in.numDice;
    fixture.effect.ours->m_diceSize = in.diceSize;
    fixture.effect.ours->m_dwFlags = in.dwFlags;
    fixture.effect.ours->m_durationType = in.durationType;
    fixture.effect.ours->m_secondaryType = in.secondaryType;
    fixture.sprite.ours->m_id = -1;
    fixture.sprite.ours->m_baseStats.m_hitPoints = static_cast<SHORT>(in.baseHitPoints);
    fixture.sprite.ours->m_derivedStats.m_nMaxHitPoints = static_cast<SHORT>(in.derivedMaxHitPoints);
    fixture.sprite.ours->m_tempStats.m_nMaxHitPoints = static_cast<SHORT>(in.tempMaxHitPoints);
    fixture.sprite.ours->m_tempStats.m_nLuck = static_cast<SHORT>(in.luck);
    fixture.sprite.ours->m_bSendSpriteUpdate = FALSE;
}

void CheckHeal(CaseContext& ctx, const HealFixture& fixture, const HealInput& in)
{
    const std::string inputs = "CGameEffectHeal::ApplyEffect(" + Describe(in) + ")";
    ctx.SetInputs(inputs);

    int32_t originalResult = 0;
    int originalNextRand = 0;
    int32_t originalHitPoints = 0;
    int32_t originalAmount = 0;
    uint32_t originalDone = 0;
    uint32_t originalSendUpdate = 0;
    int32_t originalDerivedMaxHitPoints = 0;
    ctx.CallOriginal([&] {
        PutOriginalHealInput(fixture, in);
        OriginalSrand(in.seed);
        originalResult = reinterpret_cast<HealEffectFn>(kHealEffect)(
            fixture.effect.original, nullptr, fixture.sprite.original);
        originalNextRand = OriginalRand();
        originalHitPoints = Get<int16_t>(fixture.sprite.original + kSpriteBaseHitPointsOffset);
        originalAmount = Get<int32_t>(fixture.effect.original + kEffectAmountOffset);
        originalDone = Get<uint32_t>(fixture.effect.original + kEffectDoneOffset);
        originalSendUpdate = Get<uint32_t>(fixture.sprite.original + kSpriteSendSpriteUpdateOffset);
        originalDerivedMaxHitPoints = Get<int16_t>(fixture.sprite.original + kSpriteDerivedMaxHitPointsOffset);
    });

    PutOursHealInput(fixture, in);
    iwd2r_srand(in.seed);
    const int32_t oursResult = static_cast<CGameEffectHeal*>(fixture.effect.ours)
                                   ->CGameEffectHeal::ApplyEffect(fixture.sprite.ours);
    const int oursNextRand = iwd2r_rand();

    ctx.CountInputs(1);
    CompareField(ctx, inputs, "the return", originalResult, oursResult);
    CompareField(ctx, inputs, "m_baseStats.m_hitPoints", originalHitPoints,
        static_cast<int32_t>(fixture.sprite.ours->m_baseStats.m_hitPoints));
    CompareField(ctx, inputs, "m_effectAmount", originalAmount,
        static_cast<int32_t>(fixture.effect.ours->m_effectAmount));
    CompareField(ctx, inputs, "m_done", originalDone, static_cast<uint32_t>(fixture.effect.ours->m_done));
    CompareField(ctx, inputs, "m_bSendSpriteUpdate", originalSendUpdate,
        static_cast<uint32_t>(fixture.sprite.ours->m_bSendSpriteUpdate));
    CompareField(ctx, inputs, "m_derivedStats.m_nMaxHitPoints", originalDerivedMaxHitPoints,
        static_cast<int32_t>(fixture.sprite.ours->m_derivedStats.m_nMaxHitPoints));
    CompareField(ctx, inputs, "the next rand", originalNextRand, oursNextRand);
    ctx.SetInputs(inputs);
}

void HealCase(CaseContext& ctx)
{
    GlobalsRestore restore;
    BuildVtables();
    HealFixture fixture;
    fixture.engine = MakeEngineFixture(ctx);
    fixture.sprite = MakeSpriteFixture(ctx, g_originalSpriteVtable, g_oursSpriteVtable);
    fixture.effect = MakeEffectFixture(ctx, g_effectVtable);

    uint64_t state = ctx.seed ^ 0x4865616C00000000ull; // "Heal"
    auto bits = [&] { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };

    auto check = [&](uint32_t mode, int32_t amount, uint32_t numDice, uint32_t diceSize, uint32_t secondaryType,
                     int32_t hitPoints, int32_t derivedMaxHitPoints, int32_t tempMaxHitPoints, int32_t luck) {
        HealInput in = {};
        in.effectAmount = amount;
        in.numDice = numDice;
        in.diceSize = diceSize;
        in.dwFlags = mode;
        in.durationType = 0;
        in.secondaryType = secondaryType;
        in.baseHitPoints = hitPoints;
        in.derivedMaxHitPoints = derivedMaxHitPoints;
        in.tempMaxHitPoints = tempMaxHitPoints;
        in.luck = luck;
        in.seed = bits();
        CheckHeal(ctx, fixture, in);
    };

    // The dice: no draw, one, and a few with the temp-stats luck (the static
    // UtilRandInt clamps a negative weight to 0).
    const int32_t amounts[] = { -100, -1, 0, 1, 50, 100, 200, 0x7FFF };
    const int32_t luckValues[] = { -5, 0, 5 };
    for (const uint32_t numDice : { 0u, 1u, 3u }) {
        for (const uint32_t diceSize : { 1u, 6u }) {
            for (const int32_t luck : luckValues) {
                check(0, 10, numDice, diceSize, 1, 10, 100, 100, luck);
            }
        }
    }

    // Mode 0 (add), secondary clear and set, below/at/over the maximum and
    // the 0x7FFF clamp of the unsigned compare; mode 1 (set) reading a value
    // below and above the current hit points; mode 2 (percentage) with its
    // recomputed add and the temp-stats clamp; modes 3/4/5 with an amount
    // only (their m_secondaryType 1 arms share an object and read the rule
    // tables, so they stay out).
    for (const int32_t amount : amounts) {
        for (const uint32_t secondaryType : { 0u, 1u }) {
            check(0, amount, 0, 6, secondaryType, 10, 100, 100, 0);
            check(0, amount, 0, 6, secondaryType, 100, 10, 10, 0);
            check(0, amount, 0, 6, secondaryType, 0x7FFF, 0x7FFF, 0x7FFF, 0);
        }
        check(1, amount, 0, 6, 0, 10, 100, 5, 0);
        check(1, amount, 0, 6, 1, 10, 100, 5, 0);
        check(1, amount, 0, 6, 0, 100, 100, 100, 0);
        check(2, amount, 0, 6, 0, 10, 100, 100, 0);
        check(2, amount, 0, 6, 0, 100, 100, 100, 0);
        check(2, amount, 0, 6, 1, 10, 100, 100, 0);
        for (const uint32_t mode : { 3u, 4u, 5u }) {
            check(mode, amount, 0, 6, 0, 10, 100, 100, 0);
            check(mode, amount, 0, 6, 0, 100, 100, 100, 0);
        }
    }

    // An unknown mode takes the ordinary clamp tail with the hit points
    // untouched.
    for (const uint32_t mode : { 6u, 7u, 0xFFu, 0xFFFFu }) {
        check(mode, 50, 0, 6, 0, 10, 100, 100, 0);
        check(mode, 50, 0, 6, 0, 100, 100, 100, 0);
    }

    // Random combinations over the covered arms (hp >= 1 keeps the raise-dead
    // arm out; modes 3/4/5 keep m_secondaryType 0).
    for (int i = 0; i < ctx.iterations; ++i) {
        HealInput in = {};
        in.dwFlags = bits() % 6;
        in.effectAmount = amounts[bits() % (sizeof(amounts) / sizeof(amounts[0]))];
        in.numDice = bits() % 4;
        in.diceSize = bits() % 2 == 0 ? 1 : 6;
        in.durationType = bits() & 1;
        in.secondaryType = in.dwFlags >= 3 ? 0 : bits() % 2;
        in.baseHitPoints = 1 + static_cast<int32_t>(bits() % 0x7FFF);
        in.derivedMaxHitPoints = static_cast<int32_t>(bits() % 0x8000);
        in.tempMaxHitPoints = static_cast<int32_t>(bits() % 0x8000);
        in.luck = static_cast<int32_t>(bits() % 11) - 5;
        in.seed = bits();
        CheckHeal(ctx, fixture, in);
    }
}

// ---------------------------------------------------------------------------
// effects_core/invisible: CGameEffectVisible / CGameEffectDispelInvisible::
// ApplyEffect (0x4B2900, one folded body)

// The exe's body is void (the decompile ends `return;` after m_done = 1); the
// ported BOOL signatures are called qualified, and only the written fields
// are compared.
using VisibleEffectFn = void(__fastcall*)(void* self, void* edx, void* sprite);
constexpr uintptr_t kVisibleEffect = 0x4B2900;

struct InvisibleFixture {
    SpriteFixture sprite;
    EffectFixture effect;
};

struct InvisibleInput {
    uint32_t tempGeneralState;
    uint32_t baseGeneralState;
    uint32_t derivedGeneralState;
};

std::string Describe(const InvisibleInput& in)
{
    return "temp state " + std::to_string(in.tempGeneralState) + ", base state " + std::to_string(in.baseGeneralState)
        + ", derived state " + std::to_string(in.derivedGeneralState);
}

void PutOriginalInvisibleInput(const InvisibleFixture& fixture, const InvisibleInput& in)
{
    Put<uint32_t>(fixture.sprite.original + kSpriteTempGeneralStateOffset, in.tempGeneralState);
    Put<uint32_t>(fixture.sprite.original + kSpriteBaseGeneralStateOffset, in.baseGeneralState);
    Put<uint32_t>(fixture.sprite.original + kSpriteDerivedGeneralStateOffset, in.derivedGeneralState);
    Put<uint32_t>(fixture.effect.original + kEffectDoneOffset, 0);
}

void PutOursInvisibleInput(const InvisibleFixture& fixture, const InvisibleInput& in)
{
    fixture.sprite.ours->m_tempStats.m_generalState = in.tempGeneralState;
    fixture.sprite.ours->m_baseStats.m_generalState = in.baseGeneralState;
    fixture.sprite.ours->m_derivedStats.m_generalState = in.derivedGeneralState;
    fixture.effect.ours->m_done = FALSE;
}

void CompareInvisibleRun(CaseContext& ctx, const std::string& inputs, uint32_t originalBaseState,
    uint32_t originalDerivedState, uint32_t originalDone, uint32_t baseState, uint32_t derivedState, uint32_t done)
{
    CompareField(ctx, inputs, "m_baseStats.m_generalState", originalBaseState, baseState);
    CompareField(ctx, inputs, "m_derivedStats.m_generalState", originalDerivedState, derivedState);
    CompareField(ctx, inputs, "m_done", originalDone, done);
}

void CheckInvisible(CaseContext& ctx, const InvisibleFixture& fixture, const InvisibleInput& in)
{
    const std::string inputs = "ApplyEffect(" + Describe(in) + ")";
    ctx.SetInputs(inputs);

    uint32_t originalBaseState = 0;
    uint32_t originalDerivedState = 0;
    uint32_t originalDone = 0;
    ctx.CallOriginal([&] {
        PutOriginalInvisibleInput(fixture, in);
        reinterpret_cast<VisibleEffectFn>(kVisibleEffect)(
            fixture.effect.original, nullptr, fixture.sprite.original);
        originalBaseState = Get<uint32_t>(fixture.sprite.original + kSpriteBaseGeneralStateOffset);
        originalDerivedState = Get<uint32_t>(fixture.sprite.original + kSpriteDerivedGeneralStateOffset);
        originalDone = Get<uint32_t>(fixture.effect.original + kEffectDoneOffset);
    });

    // Both vtable entries fold to the one original body; each runs from the
    // same re-seeded input.
    PutOursInvisibleInput(fixture, in);
    static_cast<CGameEffectVisible*>(fixture.effect.ours)
        ->CGameEffectVisible::ApplyEffect(fixture.sprite.ours);
    const uint32_t visibleBaseState = fixture.sprite.ours->m_baseStats.m_generalState;
    const uint32_t visibleDerivedState = fixture.sprite.ours->m_derivedStats.m_generalState;
    const uint32_t visibleDone = fixture.effect.ours->m_done;

    PutOursInvisibleInput(fixture, in);
    static_cast<CGameEffectDispelInvisible*>(fixture.effect.ours)
        ->CGameEffectDispelInvisible::ApplyEffect(fixture.sprite.ours);
    const uint32_t dispelBaseState = fixture.sprite.ours->m_baseStats.m_generalState;
    const uint32_t dispelDerivedState = fixture.sprite.ours->m_derivedStats.m_generalState;
    const uint32_t dispelDone = fixture.effect.ours->m_done;

    ctx.CountInputs(1);
    CompareInvisibleRun(ctx, inputs + ", CGameEffectVisible::ApplyEffect", originalBaseState, originalDerivedState,
        originalDone, visibleBaseState, visibleDerivedState, visibleDone);
    CompareInvisibleRun(ctx, inputs + ", CGameEffectDispelInvisible::ApplyEffect", originalBaseState,
        originalDerivedState, originalDone, dispelBaseState, dispelDerivedState, dispelDone);
    ctx.SetInputs(inputs);
}

void InvisibleCase(CaseContext& ctx)
{
    GlobalsRestore restore;
    BuildVtables();
    InvisibleFixture fixture;
    fixture.sprite = MakeSpriteFixture(ctx, g_originalSpriteVtable, g_oursSpriteVtable);
    fixture.effect = MakeEffectFixture(ctx, g_effectVtable);

    const uint32_t baseStates[] = {
        0,
        0x10,
        0x400000,
        0x400010,
        0xFFFFFFFF,
        0x400010 | 0x08,
    };
    const uint32_t tempStates[] = { 0, 0x200000, 0x200000 | 0x10, 0x10 };
    for (const uint32_t tempState : tempStates) {
        for (const uint32_t baseState : baseStates) {
            for (const uint32_t derivedState : baseStates) {
                InvisibleInput in = {};
                in.tempGeneralState = tempState;
                in.baseGeneralState = baseState;
                in.derivedGeneralState = derivedState;
                CheckInvisible(ctx, fixture, in);
            }
        }
    }
}

// ---------------------------------------------------------------------------
// effects_core/slay: CGameEffectSlay::ApplyEffect (0x4B2F10)

using SlayEffectFn = int32_t(__fastcall*)(void* self, void* edx, void* sprite);
constexpr uintptr_t kSlayEffect = 0x4B2F10;

struct SlayFixture {
    EngineFixture engine;
    SpriteFixture sprite;
    EffectFixture effect;
};

struct SlayInput {
    uint32_t cutScene;
    uint32_t baseFlags;
    uint32_t mode;
    int32_t amount;
    uint8_t enemyAlly;
    uint8_t general;
    uint8_t race;
    uint8_t specific;
    uint8_t gender;
    uint8_t alignment;
    uint32_t classMask;
    int32_t sourceX;
    int32_t sourceY;
    int32_t sourceID;
    int32_t casterLevel;
};

std::string Describe(const SlayInput& in)
{
    return "cut scene " + std::to_string(in.cutScene) + ", base flags " + std::to_string(in.baseFlags) + ", mode "
        + std::to_string(in.mode) + ", amount " + std::to_string(in.amount) + ", AI enemyAlly "
        + std::to_string(in.enemyAlly) + " general " + std::to_string(in.general) + " race "
        + std::to_string(in.race) + " specific " + std::to_string(in.specific) + " gender "
        + std::to_string(in.gender) + " alignment " + std::to_string(in.alignment) + " class mask "
        + std::to_string(in.classMask);
}

void PutOriginalSlayInput(const SlayFixture& fixture, const SlayInput& in)
{
    Put<uint32_t>(fixture.engine.originalGame + kGameCutSceneOffset, in.cutScene);
    Put<uint32_t>(fixture.sprite.original + kSpriteBaseFlagsOffset, in.baseFlags);
    // The AI type's CString at +0 keeps the valid empty string the fixture
    // installed; only the compared fields are seeded.
    fixture.sprite.original[kSpriteAITypeOffset + 4] = in.enemyAlly;
    fixture.sprite.original[kSpriteAITypeOffset + 5] = in.general;
    fixture.sprite.original[kSpriteAITypeOffset + 6] = in.race;
    fixture.sprite.original[kSpriteAITypeOffset + 0x13] = in.specific;
    fixture.sprite.original[kSpriteAITypeOffset + 0x14] = in.gender;
    fixture.sprite.original[kSpriteAITypeOffset + 0x15] = in.alignment;
    Put<uint32_t>(fixture.sprite.original + kSpriteAITypeOffset + 0x18, in.classMask);
    Put<uint32_t>(fixture.effect.original + kEffectDWFlagsOffset, in.mode);
    Put<int32_t>(fixture.effect.original + kEffectAmountOffset, in.amount);
    Put<int32_t>(fixture.effect.original + kEffectSourceOffset, in.sourceX);
    Put<int32_t>(fixture.effect.original + kEffectSourceOffset + 4, in.sourceY);
    Put<int32_t>(fixture.effect.original + kEffectSourceIDOffset, in.sourceID);
    Put<int32_t>(fixture.effect.original + kEffectCasterLevelOffset, in.casterLevel);
}

void PutOursSlayInput(const SlayFixture& fixture, const SlayInput& in)
{
    fixture.engine.oursGame->m_gameSave.m_cutScene = static_cast<BOOL>(in.cutScene);
    fixture.sprite.ours->m_baseStats.m_flags = in.baseFlags;
    fixture.sprite.ours->m_typeAI.m_nEnemyAlly = in.enemyAlly;
    fixture.sprite.ours->m_typeAI.m_nGeneral = in.general;
    fixture.sprite.ours->m_typeAI.m_nRace = in.race;
    fixture.sprite.ours->m_typeAI.m_nSpecific = in.specific;
    fixture.sprite.ours->m_typeAI.m_nGender = in.gender;
    fixture.sprite.ours->m_typeAI.m_nAlignment = in.alignment;
    fixture.sprite.ours->m_typeAI.m_nClassMask = static_cast<int>(in.classMask);
    fixture.effect.ours->m_dwFlags = in.mode;
    fixture.effect.ours->m_effectAmount = in.amount;
    fixture.effect.ours->m_source.x = in.sourceX;
    fixture.effect.ours->m_source.y = in.sourceY;
    fixture.effect.ours->m_sourceID = in.sourceID;
    fixture.effect.ours->m_casterLevel = static_cast<DWORD>(in.casterLevel);
}

void CompareAddRecord(CaseContext& ctx, const std::string& inputs, const char* what, const AddRecord& original,
    const AddRecord& ours)
{
    CompareField(ctx, inputs, (std::string("the AddEffect ") + what + " list").c_str(), original.list, ours.list);
    CompareField(ctx, inputs, (std::string("the AddEffect ") + what + " noSave").c_str(), original.noSave,
        ours.noSave);
    CompareField(ctx, inputs, (std::string("the AddEffect ") + what + " immediateApply").c_str(),
        original.immediateApply, ours.immediateApply);
    CompareField(ctx, inputs, (std::string("the AddEffect ") + what + " effect null").c_str(),
        original.effect != nullptr, ours.effect != nullptr);
    if (original.effect == nullptr || ours.effect == nullptr) {
        return;
    }
    const auto* originalEffect = static_cast<const uint8_t*>(original.effect);
    const auto* oursEffect = static_cast<const CGameEffect*>(ours.effect);
    CompareField(ctx, inputs, (std::string("the Death effect's m_effectID of ") + what).c_str(),
        Get<uint32_t>(originalEffect + kEffectIDOffset), static_cast<uint32_t>(oursEffect->m_effectID));
    CompareField(ctx, inputs, (std::string("the Death effect's m_dwFlags of ") + what).c_str(),
        Get<uint32_t>(originalEffect + kEffectDWFlagsOffset), static_cast<uint32_t>(oursEffect->m_dwFlags));
    CompareField(ctx, inputs, (std::string("the Death effect's m_source.x of ") + what).c_str(),
        Get<int32_t>(originalEffect + kEffectSourceOffset), static_cast<int32_t>(oursEffect->m_source.x));
    CompareField(ctx, inputs, (std::string("the Death effect's m_source.y of ") + what).c_str(),
        Get<int32_t>(originalEffect + kEffectSourceOffset + 4), static_cast<int32_t>(oursEffect->m_source.y));
    CompareField(ctx, inputs, (std::string("the Death effect's m_sourceID of ") + what).c_str(),
        Get<int32_t>(originalEffect + kEffectSourceIDOffset), static_cast<int32_t>(oursEffect->m_sourceID));
    CompareField(ctx, inputs, (std::string("the Death effect's m_casterLevel of ") + what).c_str(),
        Get<int32_t>(originalEffect + kEffectCasterLevelOffset), static_cast<int32_t>(oursEffect->m_casterLevel));
}

void CheckSlay(CaseContext& ctx, const SlayFixture& fixture, const SlayInput& in)
{
    const std::string inputs = "CGameEffectSlay::ApplyEffect(" + Describe(in) + ")";
    ctx.SetInputs(inputs);

    int32_t originalResult = 0;
    uint32_t originalDone = 0;
    int originalAddCount = 0;
    AddRecord originalRecords[kMaxAddRecords] = {};
    ResetCalls();
    ctx.CallOriginal([&] {
        PutOriginalSlayInput(fixture, in);
        originalResult = reinterpret_cast<SlayEffectFn>(kSlayEffect)(
            fixture.effect.original, nullptr, fixture.sprite.original);
        originalDone = Get<uint32_t>(fixture.effect.original + kEffectDoneOffset);
    });
    originalAddCount = g_addCount;
    std::memcpy(originalRecords, g_addRecords, sizeof(originalRecords));

    ResetCalls();
    PutOursSlayInput(fixture, in);
    const int32_t oursResult = static_cast<CGameEffectSlay*>(fixture.effect.ours)
                                   ->CGameEffectSlay::ApplyEffect(fixture.sprite.ours);

    ctx.CountInputs(1);
    CompareField(ctx, inputs, "the return", originalResult, oursResult);
    CompareField(ctx, inputs, "m_done", originalDone, static_cast<uint32_t>(fixture.effect.ours->m_done));
    CompareField(ctx, inputs, "the AddEffect count", originalAddCount, g_addCount);
    const int comparedRecords = originalAddCount < g_addCount ? originalAddCount : g_addCount;
    for (int i = 0; i < comparedRecords && i < kMaxAddRecords; ++i) {
        CompareAddRecord(ctx, inputs, ("#" + std::to_string(i)).c_str(), originalRecords[i], g_addRecords[i]);
    }
    ctx.SetInputs(inputs);
}

void SlayCase(CaseContext& ctx)
{
    GlobalsRestore restore;
    BuildVtables();
    SlayFixture fixture;
    fixture.engine = MakeEngineFixture(ctx);
    fixture.sprite = MakeSpriteFixture(ctx, g_originalSpriteVtable, g_oursSpriteVtable);
    fixture.effect = MakeEffectFixture(ctx, g_effectVtable);

    // The AI type's CString: the original's copy in CAIObjectType::Set reads
    // it, so the original sprite's m_typeAI gets a valid empty MFC CString
    // (the exe's own constructor) and ours gets a placement-new'd empty
    // CString (the fixture zeroes the block, whose NULL would be freed).
    ctx.SetInputs("building the AI types' name strings");
    ctx.CallOriginal([&] {
        reinterpret_cast<OriginalCStringCtorFn>(kOriginalCStringCtor)(
            fixture.sprite.original + kSpriteAITypeOffset, nullptr, "");
    });
    new (&fixture.sprite.ours->m_typeAI.m_sName) CString();

    uint64_t state = ctx.seed ^ 0x536C617900000000ull; // "Slay"
    auto bits = [&] { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };

    auto check = [&](uint32_t cutScene, uint32_t baseFlags, uint32_t mode, int32_t amount, int enemyAlly,
                     int general, int race, int specific, int gender, int alignment, uint32_t classMask) {
        SlayInput in = {};
        in.cutScene = cutScene;
        in.baseFlags = baseFlags;
        in.mode = mode;
        in.amount = amount;
        in.enemyAlly = static_cast<uint8_t>(enemyAlly);
        in.general = static_cast<uint8_t>(general);
        in.race = static_cast<uint8_t>(race);
        in.specific = static_cast<uint8_t>(specific);
        in.gender = static_cast<uint8_t>(gender);
        in.alignment = static_cast<uint8_t>(alignment);
        in.classMask = classMask;
        in.sourceX = static_cast<int32_t>(bits() % 0x7FFF);
        in.sourceY = static_cast<int32_t>(bits() % 0x7FFF);
        in.sourceID = static_cast<int32_t>(bits());
        in.casterLevel = static_cast<int32_t>(bits() % 40);
        CheckSlay(ctx, fixture, in);
    };

    // The two early TRUE arms: the cut-scene flag and the sprite's 0x20000
    // base flag (with the flag bit plus other bits).
    check(1, 0, 4, 0, 0, 0, 0, 0, 0, 0, 0);
    check(1, 0x20000, 4, 0, 0, 0, 0, 0, 0, 0, 0);
    check(0, 0x20000, 4, 0, 0, 0, 0, 0, 0, 0, 0);
    check(0, 0x20000 | 0x1234, 4, 0, 0, 0, 0, 0, 0, 0, 0);
    check(2, 0x20000, 4, 0, 0, 0, 0, 0, 0, 0, 0);

    // Every mode: the exact match, a mismatch, and the amount 0 wildcard.
    // Mode 5 is a class-mask intersection; its zero mask never matches.
    const int fieldValues[] = { 0, 1, 2, 3, 4, 5, 6, 7, 0x11, 0x7F, 0xFF };
    for (const int fieldValue : fieldValues) {
        for (const int32_t amount : { 0, 1, fieldValue, fieldValue + 1 }) {
            check(0, 0, 2, amount, fieldValue, 0, 0, 0, 0, 0, 0);
            check(0, 0, 3, amount, 0, fieldValue, 0, 0, 0, 0, 0);
            check(0, 0, 4, amount, 0, 0, fieldValue, 0, 0, 0, 0);
            check(0, 0, 5, amount, 0, 0, 0, 0, 0, 0, fieldValue);
            check(0, 0, 6, amount, 0, 0, 0, fieldValue, 0, 0, 0);
            check(0, 0, 7, amount, 0, 0, 0, 0, fieldValue, 0, 0);
            check(0, 0, 8, amount, 0, 0, 0, 0, 0, fieldValue, 0);
        }
    }

    // Mode 5's intersection: every class bit against every class mask.
    for (const uint32_t classMask : { 0u, 1u, 0x10u, 0x400u, 0x410u }) {
        for (const int32_t amount : { 0, 1, 0x10, 0x400, 0x800, 0x410 }) {
            check(0, 0, 5, amount, 0, 0, 0, 0, 0, 0, classMask);
        }
    }

    // Mode 8's alignment axes: the exact byte match plus the good-evil
    // (1..3) and law-chaos (0x10/0x20/0x30) arms; alignment 1 and amount 1
    // add the same death twice.
    const int alignments[] = { 0, 1, 2, 3, 0x10, 0x11, 0x12, 0x13, 0x20, 0x21, 0x30, 0x31, 0x33, 0xFF };
    for (const int alignment : alignments) {
        for (const int32_t amount : { 0, 1, 2, 3, 0x10, 0x20, 0x30, 0x11, 0x21, 0x31 }) {
            check(0, 0, 8, amount, 0, 0, 0, 0, 0, alignment, 0);
        }
    }

    // The modes that never add: default 0/1/9, an unknown mode, and a mode
    // with no matching amount.
    for (const uint32_t mode : { 0u, 1u, 9u, 0xFFFFu }) {
        check(0, 0, mode, 0, 0, 0, 0, 0, 0, 0, 0);
        check(0, 0, mode, 4, 1, 2, 3, 4, 1, 0x11, 0x10);
    }

    // Random inputs over all the arms.
    for (int i = 0; i < ctx.iterations; ++i) {
        SlayInput in = {};
        in.cutScene = bits() % 8 == 0 ? 1 : 0;
        in.baseFlags = bits() % 8 == 0 ? 0x20000 : (bits() & 0xFFFF);
        in.mode = bits() % 10;
        in.amount = static_cast<int32_t>(bits() % 12);
        in.enemyAlly = static_cast<uint8_t>(bits());
        in.general = static_cast<uint8_t>(bits());
        in.race = static_cast<uint8_t>(bits());
        in.specific = static_cast<uint8_t>(bits());
        in.gender = static_cast<uint8_t>(bits());
        in.alignment = static_cast<uint8_t>(bits());
        in.classMask = bits();
        in.sourceX = static_cast<int32_t>(bits());
        in.sourceY = static_cast<int32_t>(bits());
        in.sourceID = static_cast<int32_t>(bits());
        in.casterLevel = static_cast<int32_t>(bits() % 40);
        CheckSlay(ctx, fixture, in);
    }
}

// ---------------------------------------------------------------------------
// effects_core/regeneration: CGameEffectRegeneration::OnAddSpecific (0x4B65B0)

using RegenerationFn = void(__fastcall*)(void* self, void* edx, void* sprite);
constexpr uintptr_t kRegeneration = 0x4B65B0;

struct RegenerationFixture {
    EngineFixture engine;
    SpriteFixture sprite;
    EffectFixture effect;
};

struct RegenerationInput {
    uint32_t gameTime;
    uint32_t duration;
    uint32_t dwFlags;
    int32_t amount;
    int32_t hitPoints;
};

std::string Describe(const RegenerationInput& in)
{
    return "game time " + std::to_string(in.gameTime) + ", m_duration " + std::to_string(in.duration)
        + ", flags " + std::to_string(in.dwFlags) + ", amount " + std::to_string(in.amount) + ", hp "
        + std::to_string(in.hitPoints);
}

void CheckRegeneration(CaseContext& ctx, const RegenerationFixture& fixture, const RegenerationInput& in)
{
    const std::string inputs = "CGameEffectRegeneration::OnAddSpecific(" + Describe(in) + ")";
    ctx.SetInputs(inputs);

    uint32_t originalDuration = 0;
    ctx.CallOriginal([&] {
        Put<uint32_t>(fixture.engine.originalGame + kGameWorldTimeOffset, in.gameTime);
        Put<uint32_t>(fixture.effect.original + kEffectDurationOffset, in.duration);
        Put<uint32_t>(fixture.effect.original + kEffectDWFlagsOffset, in.dwFlags);
        Put<int32_t>(fixture.effect.original + kEffectAmountOffset, in.amount);
        Put<int16_t>(fixture.sprite.original + kSpriteBaseHitPointsOffset, static_cast<int16_t>(in.hitPoints));
        reinterpret_cast<RegenerationFn>(kRegeneration)(
            fixture.effect.original, nullptr, fixture.sprite.original);
        originalDuration = Get<uint32_t>(fixture.effect.original + kEffectDurationOffset);
    });

    fixture.engine.oursGame->m_worldTime.m_gameTime = in.gameTime;
    fixture.effect.ours->m_duration = in.duration;
    fixture.effect.ours->m_dwFlags = in.dwFlags;
    fixture.effect.ours->m_effectAmount = in.amount;
    fixture.sprite.ours->m_baseStats.m_hitPoints = static_cast<SHORT>(in.hitPoints);
    static_cast<CGameEffectRegeneration*>(fixture.effect.ours)
        ->CGameEffectRegeneration::OnAddSpecific(fixture.sprite.ours);

    ctx.CountInputs(1);
    CompareField(ctx, inputs, "m_duration", originalDuration,
        static_cast<uint32_t>(fixture.effect.ours->m_duration));
    ctx.SetInputs(inputs);
}

void RegenerationCase(CaseContext& ctx)
{
    GlobalsRestore restore;
    BuildVtables();
    RegenerationFixture fixture;
    fixture.engine = MakeEngineFixture(ctx);
    fixture.sprite = MakeSpriteFixture(ctx, g_originalSpriteVtable, g_oursSpriteVtable);
    fixture.effect = MakeEffectFixture(ctx, g_effectVtable);

    uint64_t state = ctx.seed ^ 0x5265676500000000ull; // "Rege"
    auto bits = [&] { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };

    auto check = [&](uint32_t gameTime, uint32_t duration, uint32_t flags, int32_t amount, int32_t hitPoints) {
        RegenerationInput in = {};
        in.gameTime = gameTime;
        in.duration = duration;
        in.dwFlags = flags;
        in.amount = amount;
        in.hitPoints = hitPoints;
        CheckRegeneration(ctx, fixture, in);
    };

    // The world-timer read and the signed time-left subtraction (a duration
    // before the timer goes negative).
    const uint32_t times[] = { 0, 1, 100, 0x7FFFFFFF, 0xFFFFFFFE, 0xFFFFFFFF };
    const uint32_t durations[] = { 0, 1, 100, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFE, 0xFFFFFFFF };
    const int32_t amounts[] = { 0, 1, 2, 3, 100, -1, 0x7FFF, -0x8000 };
    const int32_t hitPointValues[] = { 0, 1, 100, 0x7FFF, -1, -0x8000 };

    // Mode 0: the cap is amount * 15, applied when it is <= the time left
    // (including equal, a signed jl).
    for (const uint32_t gameTime : times) {
        for (const uint32_t duration : durations) {
            for (const int32_t amount : amounts) {
                check(gameTime, duration, 0, amount, 1);
            }
        }
    }

    // Mode 1: the cap is hp * amount / 100, the hit points read as a signed
    // SHORT.
    for (const uint32_t gameTime : times) {
        for (const uint32_t duration : durations) {
            for (const int32_t amount : { 0, 1, 100, -100, 0x7FFF, -0x8000 }) {
                for (const int32_t hitPoints : hitPointValues) {
                    if (amount == -100 && hitPoints == -0x8000) {
                        continue; // the signed division's INT_MIN/-1 overflow hazard
                    }
                    check(gameTime, duration, 1, amount, hitPoints);
                }
            }
        }
    }

    // Every other mode leaves the duration as it was (rebuilt from the same
    // timer read).
    for (const uint32_t flags : { 2u, 3u, 4u, 5u, 0x8000u, 0xFFFFu, 0x10000u }) {
        for (const uint32_t duration : { 0u, 1u, 0x7FFFFFFFu, 0xFFFFFFFEu }) {
            check(100, duration, flags, 50, 100);
            check(0, duration, flags, -1, 0);
        }
    }

    // Random combinations.
    for (int i = 0; i < ctx.iterations; ++i) {
        RegenerationInput in = {};
        in.gameTime = times[bits() % (sizeof(times) / sizeof(times[0]))];
        in.duration = durations[bits() % (sizeof(durations) / sizeof(durations[0]))];
        in.dwFlags = bits() % 4 == 0 ? 2 : (bits() % 2);
        in.amount = amounts[bits() % (sizeof(amounts) / sizeof(amounts[0]))];
        in.hitPoints = hitPointValues[bits() % (sizeof(hitPointValues) / sizeof(hitPointValues[0]))];
        if (in.amount == -0x8000 && in.hitPoints == -0x8000) {
            in.hitPoints = 0;
        }
        CheckRegeneration(ctx, fixture, in);
    }
}

} // namespace

ORACLE_CASE("effects_core/resolve_effect", ResolveEffectCase);
ORACLE_CASE("effects_core/heal", HealCase);
ORACLE_CASE("effects_core/invisible", InvisibleCase);
ORACLE_CASE("effects_core/slay", SlayCase);
ORACLE_CASE("effects_core/regeneration", RegenerationCase);

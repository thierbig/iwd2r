// CGameEffectColorTintSolid::ApplyEffect (0x4A7000) and
// CGameEffectColorLightSolid::ApplyEffect (0x4A71B0), the original's against
// ours.
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Both bodies read the effect's m_effectAmount (+0x18), m_dwFlags (+0x1C) and
// m_slotNum (+0xA0), and the sprite's weapon set (+0x4C68, through inlined
// CGameSprite::sub_726800 = 2 * set + 0x2C), its m_animation pointer (+0x50F0)
// and its m_appliedColorEffects CObList (+0xEB0 = the derived stats' +0x590).
// The animation is a fake CGameAnimationType block whose vtable's slot +0x9C
// is a stub that records (effect type, range, tint, period); the sprite is a
// zeroed 0xA000 block from the original's operator new with only those members
// set, and ours is zeroed sizeof(CGameSprite) storage with the named members
// set (never a sprite constructor: a CRE would be needed). The original's
// CObList needs its node block size (+0x18) seeded to 10; ours is a
// placement-new CColorEffects. The dwFlags == 0xFF branch walks the 17-entry
// range table - the loop whose missing `range++` made the port add
// CColorEffects forever (the ~29 GB runs) - so the call log and the list's
// count pin one color effect per range.
//
// Calling convention (objdump of the vanilla exe): __thiscall(this = effect,
// CGameSprite*), `ret 4`, BOOL in eax; called through a __fastcall pointer
// whose edx argument is unused. SetColorEffect is __thiscall with four stack
// arguments and callee cleanup, which the recording __fastcall stub mirrors by
// taking a dummy edx and four stack arguments; the byte arguments are masked
// because the original pushes them from stack slots whose upper bytes are not
// written.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CGameEffect.h"
#include "CGameSprite.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/generators.h"
#include "oracle/runner/registry.h"

#include <cstddef>
#include <cstdint>
#include <cstring>
#include <new>
#include <string>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;

using ApplyEffectFn = int32_t(__fastcall*)(void* self, void* edx, void* sprite);

// The original's CGameEffectColorTintSolid::ApplyEffect and
// CGameEffectColorLightSolid::ApplyEffect.
constexpr uintptr_t kColorTintSolid = 0x4A7000;
constexpr uintptr_t kColorLightSolid = 0x4A71B0;

// Original offsets: sizeof(CGameSprite) is 0xA000, and the members the body
// reads (the derived stats' m_appliedColorEffects CObList at +0xEB0, its
// m_nBlockSize at +0x18).
constexpr size_t kSpriteBlockSize = 0xA000;
constexpr size_t kWeaponSetOffset = 0x4C68;
constexpr size_t kAnimationOffset = 0x50F0;
constexpr size_t kHasColorEffectsOffset = 0x5638;
constexpr size_t kAppliedColorEffectsOffset = 0xEB0;
constexpr size_t kMfcListHeadOffset = 0x04;
constexpr size_t kMfcListCountOffset = 0x0C;
constexpr size_t kMfcListBlockSizeOffset = 0x18;
constexpr int32_t kMfcListBlockSize = 10;
// CColorEffect: effect type +0, range +1, tint +2 (COLORREF), period +6.
constexpr size_t kColorEffectTintOffset = 2;
constexpr size_t kColorEffectPeriodOffset = 6;

// CGameEffect member offsets in the original, and the effect block size.
constexpr size_t kEffectBlockSize = 0x190;
constexpr size_t kEffectAmountOffset = 0x18;
constexpr size_t kEffectDwFlagsOffset = 0x1C;
constexpr size_t kEffectSlotNumOffset = 0xA0;

// The fake CGameAnimationType's vtable: CGameAnimationType::SetColorEffect is
// slot +0x9C, and only that slot is ever dispatched on it.
constexpr size_t kAnimationBlockSize = 0x10;
constexpr size_t kSetColorEffectSlot = 0x9C;
constexpr size_t kAnimationVtableBytes = 0x100;

struct AnimationCall {
    int32_t effectType;
    int32_t range;
    int32_t tint;
    int32_t period;
};

constexpr size_t kMaxAnimationCalls = 32;

struct AnimationLog {
    size_t count = 0;
    AnimationCall calls[kMaxAnimationCalls] = {};
};

AnimationLog g_animationLog;

// The neutral stub every fake-vtable slot but SetColorEffect points at; the
// same stack-argument shape so a stray dispatch still cleans up.
uintptr_t __fastcall NeutralAnimationSlot(const void*, void*, int32_t, int32_t, int32_t, int32_t)
{
    return 0;
}

// Records one SetColorEffect call. The byte arguments are masked: the
// original pushes them from stack slots whose upper bytes are never written.
void __fastcall RecordSetColorEffect(const void* self, void* edx, int32_t effectType, int32_t range,
    int32_t tint, int32_t period)
{
    (void)self;
    (void)edx;
    if (g_animationLog.count >= kMaxAnimationCalls) {
        return;
    }
    AnimationCall& call = g_animationLog.calls[g_animationLog.count];
    call.effectType = effectType & 0xFF;
    call.range = range & 0xFF;
    call.tint = tint;
    call.period = period & 0xFF;
    ++g_animationLog.count;
}

void* g_animationVtable[kAnimationVtableBytes / sizeof(void*)];

void** AnimationVtable()
{
    static bool initialized = false;
    if (!initialized) {
        for (size_t slot = 0; slot < kAnimationVtableBytes / sizeof(void*); ++slot) {
            g_animationVtable[slot] = reinterpret_cast<void*>(&NeutralAnimationSlot);
        }
        g_animationVtable[kSetColorEffectSlot / sizeof(void*)] = reinterpret_cast<void*>(&RecordSetColorEffect);
        initialized = true;
    }
    return g_animationVtable;
}

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

void WriteU32(uint8_t* at, uint32_t value)
{
    std::memcpy(at, &value, sizeof(value));
}

void WriteI32(uint8_t* at, int32_t value)
{
    std::memcpy(at, &value, sizeof(value));
}

uint32_t ReadU32(const uint8_t* at)
{
    uint32_t value;
    std::memcpy(&value, at, sizeof(value));
    return value;
}

int32_t ReadI32(const uint8_t* at)
{
    int32_t value;
    std::memcpy(&value, at, sizeof(value));
    return value;
}

const uint8_t* ReadPtr(const uint8_t* at)
{
    const uint8_t* value;
    std::memcpy(&value, at, sizeof(value));
    return value;
}

// m_slotNum is compared against the BYTE-valued sub_726800 result, so the
// range table's -1 terminator and every slot are in 0..0xFF for the match.
struct ColorInput {
    uint32_t dwFlags;
    int32_t effectAmount;
    int32_t slotNum;
    uint8_t weaponSet;
};

// The 17-entry table's ranges plus the non-0xFF branch, the RANGE_WEAPON ->
// RANGE_SHIELD rewrite (sub_726800 = 2 * set + 0x2C) and its misses, and the
// tint extraction, which shifts the signed amount arithmetically.
const ColorInput kColorInputs[] = {
    { 0xFF, 0x12345678, 0, 0 }, // the 17-entry table and a tint
    { 0xFF, 0, 0, 0 },
    { 0xFF, static_cast<int32_t>(0xFFFFFFFFu), 44, 0 }, // tint -1; the slot matches but the nibble does not
    { 0xFF, 0x00FF0000, 45, 0 },
    { 0x00, 0x0000FF00, 0, 0 },
    { 0x01, 0x00000001, 0, 0 },
    { 0x02, static_cast<int32_t>(0xFFFFFFFFu), 0, 0 },
    { 0x03, 0x7F00FF00, 0, 0 },
    { 0x04, static_cast<int32_t>(0x80000000u), 0, 0 },
    { 0x05, 0x1234, 0, 0 },
    { 0x06, 0, 0, 0 },
    { 0x10, 0x00000100, 44, 0 }, // rewrite 0x10 -> 0x20
    { 0x10, 0x00000100, 45, 0 }, // slot miss, no rewrite
    { 0x11, 1, 46, 1 }, // rewrite 0x11 -> 0x21 (set 1 -> 46)
    { 0x12, 0, 48, 2 }, // rewrite 0x12 -> 0x22 (set 2 -> 48)
    { 0x14, 0, 50, 3 }, // rewrite 0x14 -> 0x24 (set 3 -> 50)
    { 0x1F, 0, 46, 1 }, // rewrite 0x1F -> 0x2F
    { 0x110, 0, 44, 0 }, // rewrite 0x110 -> 0x20
    { 0x110, 0, 45, 0 }, // slot miss, no rewrite
    { 0xFFFFFF10u, 0, 44, 0 }, // rewrite 0xFFFFFF10 -> 0x20
    { 0x20, 0, 44, 0 }, // nibble 0x20, no rewrite
    { 0x21, 0, 0, 0 },
    { 0x24, 0, 0, 0 },
    { 0x25, 0, 0, 0 },
    { 0x31, 0, 0, 0 },
    { 0x32, 0, 0, 0 },
    { 0x34, 0, 0, 0 },
    { 0x35, 0, 0, 0 },
    { 0x3F, 0, 0, 0 },
    { 0x77, 0, 0, 0 },
    { 0x80, 0, 0, 0 },
    { 0xF0, 0, 0, 0 },
    { 0x1F0, 0, 0, 0 },
    { 0x100, 0, 0, 0 },
    { 0x7FFFFFFF, 0, 0, 0 },
    { 0xFFFFFFFFu, 0, 0, 0 },
    { 0x12345678, 0, 0, 0 },
};

std::string DescribeColorEffect(uint32_t type, uint32_t range, uint32_t tint, uint32_t period)
{
    return "type " + std::to_string(type) + ", range " + std::to_string(range) + ", tint "
        + std::to_string(tint) + ", period " + std::to_string(period);
}

// The original's CColorEffect list, walked through the MFC CObList nodes
// (head +0x04, count +0x0C; a node's data pointer at +0x08).
std::string OriginalColorEffects(const uint8_t* sprite)
{
    const uint8_t* list = sprite + kAppliedColorEffectsOffset;
    std::string text = "count " + std::to_string(ReadI32(list + kMfcListCountOffset));
    const uint8_t* node = ReadPtr(list + kMfcListHeadOffset);
    while (node != nullptr) {
        const uint8_t* effect = ReadPtr(node + 8);
        if (effect == nullptr) {
            text += " [null effect]";
            break;
        }
        text += " [" + DescribeColorEffect(static_cast<uint32_t>(effect[0]), static_cast<uint32_t>(effect[1]),
                           ReadU32(effect + kColorEffectTintOffset),
                           static_cast<uint32_t>(effect[kColorEffectPeriodOffset]))
            + "]";
        node = ReadPtr(node);
    }
    return text;
}

// Ours, through the ported list API.
std::string OursColorEffects(const CGameSprite* sprite)
{
    const CColorEffects& list = sprite->m_derivedStats.m_appliedColorEffects;
    std::string text = "count " + std::to_string(list.GetCount());
    POSITION position = list.GetHeadPosition();
    while (position != nullptr) {
        const CColorEffect* effect = list.GetNext(position);
        text += " [" + DescribeColorEffect(static_cast<uint32_t>(effect->m_effectType),
                           static_cast<uint32_t>(effect->m_range), effect->m_tintColor,
                           static_cast<uint32_t>(effect->m_periodLength))
            + "]";
    }
    return text;
}

std::string DescribeAnimationLog(const AnimationLog& log)
{
    std::string text = "count " + std::to_string(log.count);
    for (size_t i = 0; i < log.count; ++i) {
        const AnimationCall& call = log.calls[i];
        text += " [" + DescribeColorEffect(static_cast<uint32_t>(call.effectType),
                           static_cast<uint32_t>(call.range), static_cast<uint32_t>(call.tint),
                           static_cast<uint32_t>(call.period))
            + "]";
    }
    return text;
}

std::string Describe(const ColorInput& in)
{
    return "dwFlags " + std::to_string(in.dwFlags) + ", amount " + std::to_string(in.effectAmount)
        + ", slot " + std::to_string(in.slotNum) + ", weapon set " + std::to_string(in.weaponSet);
}

void CheckColor(CaseContext& ctx, uintptr_t applyEffect, bool lightSolid, const ColorInput& in)
{
    ctx.SetInputs(Describe(in));

    // Ours: zeroed CGameSprite storage with the named members set, the list
    // placement-constructed and the animation a fake CGameAnimationType whose
    // vtable records the dispatched calls.
    auto* spriteStorage = static_cast<unsigned char*>(::operator new(sizeof(CGameSprite)));
    std::memset(spriteStorage, 0, sizeof(CGameSprite));
    auto* oursSprite = reinterpret_cast<CGameSprite*>(spriteStorage);
    new (&oursSprite->m_derivedStats.m_appliedColorEffects) CColorEffects();

    auto* oursAnimation = static_cast<unsigned char*>(::operator new(kAnimationBlockSize));
    std::memset(oursAnimation, 0, kAnimationBlockSize);
    *reinterpret_cast<void**>(oursAnimation) = AnimationVtable();
    oursSprite->m_nWeaponSet = in.weaponSet;
    oursSprite->m_animation.m_animation = reinterpret_cast<CGameAnimationType*>(oursAnimation);

    ITEM_EFFECT itemEffect;
    std::memset(&itemEffect, 0, sizeof(itemEffect));
    itemEffect.effectAmount = in.effectAmount;
    itemEffect.dwFlags = in.dwFlags;

    CGameEffect* oursEffect = nullptr;
    if (lightSolid) {
        oursEffect = new CGameEffectColorLightSolid(&itemEffect, CPoint(0, 0), 0, CPoint(0, 0));
    } else {
        oursEffect = new CGameEffectColorTintSolid(&itemEffect, CPoint(0, 0), 0, CPoint(0, 0));
    }
    oursEffect->m_slotNum = in.slotNum;

    g_animationLog = AnimationLog();
    const int32_t oursReturn = oursEffect->ApplyEffect(oursSprite);
    const AnimationLog oursCalls = g_animationLog;
    const int32_t oursHasColorEffects = oursSprite->m_hasColorEffects;
    const uint32_t oursDwFlags = oursEffect->m_dwFlags;
    const std::string oursColorEffects = OursColorEffects(oursSprite);

    // The original: a zeroed 0xA000 sprite block from its operator new, the
    // fake animation and the CObList node block size seeded, and the effect
    // block's three read fields set.
    int32_t originalReturn = 0;
    int32_t originalHasColorEffects = 0;
    uint32_t originalDwFlags = 0;
    std::string originalColorEffects;
    AnimationLog originalCalls;
    ctx.CallOriginal([&] {
        auto* sprite = OriginalBlock(kSpriteBlockSize);
        sprite[kWeaponSetOffset] = in.weaponSet;

        auto* animation = OriginalBlock(kAnimationBlockSize);
        WriteU32(animation, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(AnimationVtable())));
        WriteU32(sprite + kAnimationOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(animation)));

        WriteI32(sprite + kAppliedColorEffectsOffset + kMfcListBlockSizeOffset, kMfcListBlockSize);

        auto* effect = OriginalBlock(kEffectBlockSize);
        WriteI32(effect + kEffectAmountOffset, in.effectAmount);
        WriteU32(effect + kEffectDwFlagsOffset, in.dwFlags);
        WriteI32(effect + kEffectSlotNumOffset, in.slotNum);

        g_animationLog = AnimationLog();
        originalReturn = reinterpret_cast<ApplyEffectFn>(applyEffect)(effect, nullptr, sprite);
        originalCalls = g_animationLog;
        originalHasColorEffects = ReadI32(sprite + kHasColorEffectsOffset);
        originalDwFlags = ReadU32(effect + kEffectDwFlagsOffset);
        originalColorEffects = OriginalColorEffects(sprite);
    });
    g_animationLog = AnimationLog();

    ctx.CountInputs(1);
    oracle::Compare(ctx, originalReturn, oursReturn);

    const std::string inputs = ctx.Inputs();
    ctx.SetInputs(inputs + ", m_hasColorEffects");
    oracle::Compare(ctx, originalHasColorEffects, oursHasColorEffects);
    ctx.SetInputs(inputs + ", the effect's m_dwFlags");
    oracle::Compare(ctx, originalDwFlags, oursDwFlags);
    ctx.SetInputs(inputs + ", the SetColorEffect calls");
    oracle::Compare(ctx, DescribeAnimationLog(originalCalls), DescribeAnimationLog(oursCalls));
    ctx.SetInputs(inputs + ", m_appliedColorEffects");
    oracle::Compare(ctx, originalColorEffects, oursColorEffects);
    ctx.SetInputs(inputs);
}

void RunColor(CaseContext& ctx, uintptr_t applyEffect, bool lightSolid)
{
    for (const ColorInput& in : kColorInputs) {
        CheckColor(ctx, applyEffect, lightSolid, in);
    }
}

void ColorTintSolid(CaseContext& ctx)
{
    RunColor(ctx, kColorTintSolid, false);
}

void ColorLightSolid(CaseContext& ctx)
{
    RunColor(ctx, kColorLightSolid, true);
}

} // namespace

ORACLE_CASE("effects_color/tint_solid", ColorTintSolid);
ORACLE_CASE("effects_color/light_solid", ColorLightSolid);

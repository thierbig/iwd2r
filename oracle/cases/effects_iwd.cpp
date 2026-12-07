// IcewindCGameEffect opcode bodies of IcewindCGameEffects.cpp, the original's
// against ours, one case per row.
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// The fixture is the one docs/survey-218.md gives for the effect rows. The
// sprite: ours is zeroed CGameSprite storage from ::operator new (the ctor
// needs a CRE, so it is never called) with both member sets written; the
// original's is a 0xA000-byte block from its operator new whose derived stats
// are constructed in place by the original CDerivedStats ctor (0x443B30) and
// whose members are written by exe raw offset. Both get one shared fake
// vtable whose slots are the virtuals the bodies dispatch (GetObjectType,
// GetAIType, GetPos, AddEffect) and a fake CGameAnimationType (its
// SetColorEffectAll/SetColorRangeAll slots stub, recording the arguments).
// The effect: ours goes through its class constructor from a cleared
// ITEM_EFFECT; the original's is a 0x190-byte block from its operator new
// filled with effects.cpp's FillSource offsets. Derived stats are compared
// field by field through our members against the exe offsets (general state
// +0x920, spell states +0xA0C, visual effects +0xA2C, immunity levels
// +0xB00.., stone skins +0xA08, natural immunities +0xDA0, when-struck
// +0xDB0, damage reductions +0xDBC, regenerated persistant list +0xE74).
//
// Engine singletons: g_pBaldurChitin (0x8CF6DC) -> m_pObjectGame (+0x1C54)
// -> a zeroed CInfGame; the original gets the same as raw blocks.
//
// Calling conventions (objdump of the vanilla exe): ApplyEffect is
// __thiscall with one stack argument, plain `ret 4`, BOOL in eax; called
// here through a __fastcall pointer whose edx argument is unused.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CAIObjectType.h"
#include "CBaldurChitin.h"
#include "CCreatureFile.h"
#include "CDerivedStats.h"
#include "CGameAIBase.h"
#include "CGameAnimationType.h"
#include "CGameEffect.h"
#include "CGameEffectList.h"
#include "CGameObjectArray.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CTimerWorld.h"
#include "Icewind586B70.h"
#include "IcewindCGameEffects.h"
#include "IcewindMisc.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/registry.h"

#include <cstdint>
#include <cstring>
#include <new>
#include <set>
#include <string>
#include <vector>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;

constexpr uintptr_t kBaldurChitin = 0x8CF6DC;
constexpr size_t kChitinSize = 0x1C58;
constexpr size_t kObjectGameOffset = 0x1C54;
constexpr size_t kGameSize = 0x4820;
constexpr size_t kObjectArrayOffset = 0x372C;
constexpr size_t kWorldTimeOffset = 0x1B78;
constexpr uintptr_t kChitinSingleton = 0x8CF6D8;

// The original's embedded CDerivedStats (sprite +0x920) and its ctor.
constexpr uintptr_t kDStatsCtor = 0x443B30;
constexpr size_t kDerivedStatsOffset = 0x920;
constexpr size_t kSpriteBlockSize = 0xA000;

// Exe offsets of the sprite members the rows read or write.
constexpr size_t kIdOffset = 0x5C;
constexpr size_t kPosOffset = 0x06;
constexpr size_t kTypeAIOffset = 0x20;
constexpr size_t kBaseStatsOffset = 0x5A4;
constexpr size_t kAnimationTypePointerOffset = 0x50F0;
constexpr size_t kSequenceOffset = 0x5348;
constexpr size_t kTimedEffectListOffset = 0x5526;
constexpr size_t kEquipedEffectListOffset = 0x54FA;
constexpr size_t kPortraitIconsOffset = 0x7130;
constexpr size_t kField9D15Offset = 0x9D15;
constexpr size_t kHasColorEffectsOffset = 0x5638;
constexpr size_t kHasColorRangeEffectsOffset = 0x563C;
constexpr size_t kTempStatsOffset = 0x1778;
constexpr size_t kBonusStatsOffset = 0x25D0;

// CDerivedStats members in the exe, from the sprite base.
constexpr size_t kGeneralState = 0x920;
constexpr size_t kMaxHitPoints = 0x924;
constexpr size_t kField6 = 0x926;
constexpr size_t kField8 = 0x928;
constexpr size_t kFieldA = 0x92A;
constexpr size_t kFieldC = 0x92C;
constexpr size_t kACMods = 0x92E;
constexpr size_t kCriticalHitBonus = 0x936;
constexpr size_t kTHAC0 = 0x938;
constexpr size_t kNumberOfAttacks = 0x93A;
constexpr size_t kSaves = 0x93C;
constexpr size_t kResists = 0x942;
constexpr size_t kFatigue = 0x958;
constexpr size_t kIntoxication = 0x95A;
constexpr size_t kLuck = 0x95C;
constexpr size_t kSubRace = 0x95E;
constexpr size_t kClassMask = 0x962;
constexpr size_t kLevel = 0x966;
constexpr size_t kClassLevels = 0x967;
constexpr size_t kSex = 0x972;
constexpr size_t kAttributes = 0x974;
constexpr size_t kXPValue = 0x980;
constexpr size_t kXP = 0x984;
constexpr size_t kGold = 0x988;
constexpr size_t kMoraleBreak = 0x98C;
constexpr size_t kReputation = 0x994;
constexpr size_t kDamageBonus = 0x9A6;
constexpr size_t kStoneSkins = 0xA08;
constexpr size_t kSpellStates = 0xA0C;
constexpr size_t kVisualEffects = 0xA2C;
constexpr size_t kDamageMods = 0xA30;
constexpr size_t kField124 = 0xA44;
constexpr size_t kMirrorImages = 0xA60;
constexpr size_t kImmunityLevels = 0xAFC;
constexpr size_t kNaturalImmunities = 0xDA0;
constexpr size_t kWhenStruck = 0xDB0;
constexpr size_t kDamageReductions = 0xDBC;
constexpr size_t kRegeneratedList = 0xE74;
constexpr size_t kAppliedColorRanges = 0xE94;
constexpr size_t kAppliedColorEffects = 0xEB0;

// The exotic STL containers: VC6 std::set<int> nodes and the nil sentinels.
constexpr uintptr_t kNil13F0 = 0x8D13F0; // std::set<int> (natural immunities)
constexpr uintptr_t kNil13F4 = 0x8D13F4; // std::set<INT> (damage types)
constexpr uintptr_t kNil48B4 = 0x8D48B4; // std::set<void*> (persistant excluded ids)
constexpr size_t kSetHead = 0x04;
constexpr size_t kSetSize = 0x0C;
constexpr size_t kTreeNodeLeft = 0x00;
constexpr size_t kTreeNodeRight = 0x08;
constexpr size_t kTreeNodeValue = 0x0C;
// VC6 std::list (when-struck list): allocator byte, head, size.
constexpr size_t kListHead = 0x04;
constexpr size_t kListSize = 0x08;
constexpr size_t kListNodeNext = 0x00;
constexpr size_t kListNodeValue = 0x08;
// MFC 4.2 CObList: head, tail, count, free, blocks, block size.
constexpr size_t kObListHead = 0x04;
constexpr size_t kObListCount = 0x0C;
constexpr size_t kObListNodeData = 0x08;
// VC6 std::vector: allocator byte, first, last, end.
constexpr size_t kVectorFirst = 0x04;
constexpr size_t kVectorLast = 0x08;
constexpr size_t kDamageReductionSize = 0x24;

// The exe's effect object members (effects.cpp's FillSource offsets).
constexpr size_t kEffectSize = 0x190;

// Fake animation type: CGameAnimationType's vtable slots.
constexpr size_t kAnimationVtableBytes = 0xE0;

// CInfGame::m_cObjectArray and its entry.
constexpr size_t kObjectArrayEntrySize = 0x0C;
constexpr size_t kArrayPointer = 0x20;
constexpr size_t kArraySize = 0x24;
constexpr size_t kArrayMaxIndex = 0x28;
constexpr size_t kArrayNextId = 0x2A;

} // namespace

namespace {

// ---------------------------------------------------------------------------
// Small helpers

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

template <typename T, typename U>
void Put(uint8_t* at, U value)
{
    T typed = static_cast<T>(value);
    std::memcpy(at, &typed, sizeof(T));
}

template <typename T>
T Get(const uint8_t* at)
{
    T value;
    std::memcpy(&value, at, sizeof(T));
    return value;
}

uint32_t AddressOf(const void* p)
{
    return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(p));
}

void PutResRef(uint8_t* at, const char* text)
{
    std::memset(at, 0, 8);
    if (text != nullptr) {
        const size_t length = std::strlen(text);
        std::memcpy(at, text, length < 8 ? length : 8);
    }
}

std::string ResRefText(const uint8_t* at)
{
    char text[9];
    std::memcpy(text, at, 8);
    text[8] = '\0';
    return std::string(text);
}

// ---------------------------------------------------------------------------
// Fake vtables

uintptr_t __fastcall NeutralStub(const void*, void*) { return 0; }

uint8_t __fastcall GetObjectTypeStub(const void*, void*) { return 0; }

CPoint* __fastcall GetPosStub(void* self, void*)
{
    return reinterpret_cast<CPoint*>(static_cast<uint8_t*>(self) + kPosOffset);
}

const CAIObjectType* __fastcall GetAITypeStub(void* self, void*)
{
    return reinterpret_cast<const CAIObjectType*>(static_cast<uint8_t*>(self) + kTypeAIOffset);
}

// One AddEffect call, as the bodies make it.
struct RecordedAdd {
    void* effect;
    uint32_t list;
    uint32_t noSave;
    uint32_t immediate;
};

RecordedAdd g_added[64];
int g_addedCount = 0;
void* g_lastColorEffect[8];
uint32_t g_colorEffectArgs[8][4];
int g_colorEffectCount = 0;
uint32_t g_colorRangeArgs[8];
int g_colorRangeCount = 0;

void __fastcall AddEffectStub(void*, void*, void* effect, uint32_t list, uint32_t noSave, uint32_t immediate)
{
    if (g_addedCount < static_cast<int>(sizeof(g_added) / sizeof(g_added[0]))) {
        g_added[g_addedCount].effect = effect;
        g_added[g_addedCount].list = list;
        g_added[g_addedCount].noSave = noSave;
        g_added[g_addedCount].immediate = immediate;
        ++g_addedCount;
    }
}

// CGameAnimationType::SetColorEffectAll(BYTE, COLORREF, BYTE): the caller
// pushed three dwords.
void __fastcall ColorEffectAllStub(void* self, void*, uint32_t effectType, uint32_t tint, uint32_t period)
{
    if (g_colorEffectCount < 8) {
        g_lastColorEffect[g_colorEffectCount] = self;
        g_colorEffectArgs[g_colorEffectCount][0] = effectType;
        g_colorEffectArgs[g_colorEffectCount][1] = tint;
        g_colorEffectArgs[g_colorEffectCount][2] = period;
        ++g_colorEffectCount;
    }
}

// CGameAnimationType::SetColorRangeAll(BYTE): one pushed dword.
void __fastcall ColorRangeAllStub(void*, void*, uint32_t range)
{
    if (g_colorRangeCount < 8) {
        g_colorRangeArgs[g_colorRangeCount] = range;
        ++g_colorRangeCount;
    }
}

void* g_spriteVtable[64];
uint8_t* g_animationType = nullptr;
void* g_animationVtable[kAnimationVtableBytes / 4];

void InitFakes()
{
    static bool initialized = false;
    if (initialized) {
        return;
    }
    for (void*& slot : g_spriteVtable) {
        slot = reinterpret_cast<void*>(&NeutralStub);
    }
    g_spriteVtable[0x04 / 4] = reinterpret_cast<void*>(&GetObjectTypeStub);
    g_spriteVtable[0x10 / 4] = reinterpret_cast<void*>(&GetAITypeStub);
    g_spriteVtable[0x1C / 4] = reinterpret_cast<void*>(&GetPosStub);
    g_spriteVtable[0x78 / 4] = reinterpret_cast<void*>(&AddEffectStub);

    for (void*& slot : g_animationVtable) {
        slot = reinterpret_cast<void*>(&NeutralStub);
    }
    g_animationVtable[0xA0 / 4] = reinterpret_cast<void*>(&ColorEffectAllStub);
    g_animationVtable[0xA8 / 4] = reinterpret_cast<void*>(&ColorRangeAllStub);

    // The animation type object: vtable at +0, m_animationID at +4.
    g_animationType = static_cast<uint8_t*>(::operator new(16));
    std::memset(g_animationType, 0, 16);
    Put<uint32_t>(g_animationType, AddressOf(g_animationVtable));
    initialized = true;
}

void ResetRecording()
{
    g_addedCount = 0;
    g_colorEffectCount = 0;
    g_colorRangeCount = 0;
    for (uint32_t* args : g_colorEffectArgs) {
        args[0] = args[1] = args[2] = args[3] = 0;
    }
    for (uint32_t& arg : g_colorRangeArgs) {
        arg = 0;
    }
}

// ---------------------------------------------------------------------------
// Fixture seeds

struct StatsSeed {
    uint32_t generalState = 0;
    int16_t maxHitPoints = 0;
    int16_t field_6 = 0;
    int16_t field_8 = 0;
    int16_t field_A = 0;
    int16_t field_C = 0;
    int16_t ac[4] = {};
    int16_t criticalHitBonus = 0;
    int16_t thac0 = 0;
    int16_t numberOfAttacks = 0;
    int16_t saves[3] = {};
    // fire, cold, electricity, acid, magic, magic fire, magic cold,
    // slashing, crushing, piercing, missile
    int16_t resists[11] = {};
    int16_t fatigue = 0;
    int16_t intoxication = 0;
    int16_t luck = 0;
    uint32_t subRace = 0;
    uint32_t classMask = 0;
    uint16_t level = 0;
    uint8_t classLevels[11] = {};
    int16_t sex = 0;
    // STR, INT, WIS, DEX, CON, CHR
    int16_t attributes[6] = {};
    uint32_t xpValue = 0;
    uint32_t xp = 0;
    uint32_t gold = 0;
    uint32_t moraleBreak = 0;
    int16_t reputation = 0;
    int16_t damageBonus = 0;
    int32_t stoneSkins = 0;
    int16_t damageMods[10] = {};
    int32_t field_124 = 0;
    int32_t field_128 = 0;
    int32_t field_12C = 0;
    int32_t field_130 = 0;
    int32_t field_134 = 0;
    int32_t field_138 = 0;
    int32_t mirrorImages = 0;
    uint32_t immunityLevels[10] = {};
    uint32_t spellStates[8] = {};
    uint32_t visualEffects = 0;
    // The sprite's temp/bonus stats blocks (raw short fields only): STR, INT,
    // WIS, DEX, CON, CHR and the damage bonus.
    int16_t tempAttributes[6] = {};
    int16_t bonusAttributes[6] = {};
    int16_t bonusDamageBonus = 0;
};

struct SpriteSeed {
    StatsSeed stats;
    int32_t id = 123;
    int32_t posX = 11;
    int32_t posY = 22;
    uint8_t aiEnemyAlly = 0;
    uint8_t aiGeneral = 0;
    uint8_t aiRace = 0;
    uint8_t aiSubRace = 0;
    uint8_t aiClass = 0;
    uint8_t aiSpecific = 0;
    uint8_t aiGender = 0;
    uint8_t aiAlignment = 0;
    uint32_t aiClassMask = 0;
    uint32_t baseFlags = 0;
    uint32_t baseGeneralState = 0;
    int16_t baseHitPoints = 0;
    uint8_t characterLevel = 0;
    uint8_t baseClassLevels[11] = {};
    uint16_t animationID = 0x6000;
    int16_t sequence = CGameSprite::SEQ_SLEEP;
    // The world clock both engines report (the persistant-effect ctors read
    // it; in a game it is at least the effect's m_special stamp).
    uint32_t gameTime = 0;
    uint8_t field9D15 = 0;
    uint32_t hasColorEffects = 0;
    uint32_t hasColorRangeEffects = 0;
};

struct EffectSetup {
    uint32_t effectID = 0;
    uint32_t targetType = 0;
    uint32_t spellLevel = 0;
    int32_t effectAmount = 0;
    uint32_t dwFlags = 0;
    uint32_t durationType = 0;
    int32_t duration = 0;
    uint32_t probabilityUpper = 100;
    uint32_t probabilityLower = 0;
    const char* res = "";
    uint32_t numDice = 0;
    uint32_t diceSize = 0;
    uint32_t savingThrow = 0;
    int32_t saveMod = 0;
    uint32_t special = 0;
    uint32_t school = 0;
    int32_t field48 = 0;
    uint32_t minLevel = 0;
    uint32_t maxLevel = 0;
    uint32_t flags = 0;
    int32_t amounts[4] = {};
    const char* res2 = "";
    const char* res3 = "";
    int32_t sourceX = -1;
    int32_t sourceY = -1;
    int32_t targetX = -1;
    int32_t targetY = -1;
    uint32_t sourceType = 0;
    const char* sourceRes = "";
    uint32_t sourceFlags = 0;
    uint32_t projectileType = 0;
    int32_t slotNum = 0;
    uint32_t casterLevel = 0;
    uint32_t spellPenetrationBonus = 0;
    uint32_t secondaryType = 0;
    int32_t sourceID = -1;
    int32_t field18C = 0;
    uint32_t vtable = 0;
    int32_t done = 0;
    int32_t field118 = 0;
    // The original ApplyEffect to call.
    uint32_t applyAddress = 0;
    // The source object registered in the game's object array (for the rows
    // that share the source): the id the effect carries, and the object.
    bool withSource = false;
};

// ---------------------------------------------------------------------------
// The sprite fixture

void SetOriginalStats(uint8_t* sprite, const StatsSeed& s)
{
    Put<uint32_t>(sprite + kGeneralState, s.generalState);
    Put<int16_t>(sprite + kMaxHitPoints, s.maxHitPoints);
    Put<int16_t>(sprite + kField6, s.field_6);
    Put<int16_t>(sprite + kField8, s.field_8);
    Put<int16_t>(sprite + kFieldA, s.field_A);
    Put<int16_t>(sprite + kFieldC, s.field_C);
    for (int i = 0; i < 4; ++i) {
        Put<int16_t>(sprite + kACMods + 2 * i, s.ac[i]);
    }
    Put<int16_t>(sprite + kCriticalHitBonus, s.criticalHitBonus);
    Put<int16_t>(sprite + kTHAC0, s.thac0);
    Put<int16_t>(sprite + kNumberOfAttacks, s.numberOfAttacks);
    for (int i = 0; i < 3; ++i) {
        Put<int16_t>(sprite + kSaves + 2 * i, s.saves[i]);
    }
    for (int i = 0; i < 11; ++i) {
        Put<int16_t>(sprite + kResists + 2 * i, s.resists[i]);
    }
    Put<int16_t>(sprite + kFatigue, s.fatigue);
    Put<int16_t>(sprite + kIntoxication, s.intoxication);
    Put<int16_t>(sprite + kLuck, s.luck);
    Put<uint32_t>(sprite + kSubRace, s.subRace);
    Put<uint32_t>(sprite + kClassMask, s.classMask);
    Put<uint8_t>(sprite + kLevel, s.level);
    std::memcpy(sprite + kClassLevels, s.classLevels, sizeof(s.classLevels));
    Put<int16_t>(sprite + kSex, s.sex);
    for (int i = 0; i < 6; ++i) {
        Put<int16_t>(sprite + kAttributes + 2 * i, s.attributes[i]);
    }
    Put<uint32_t>(sprite + kXPValue, s.xpValue);
    Put<uint32_t>(sprite + kXP, s.xp);
    Put<uint32_t>(sprite + kGold, s.gold);
    Put<uint32_t>(sprite + kMoraleBreak, s.moraleBreak);
    Put<int16_t>(sprite + kReputation, s.reputation);
    Put<int16_t>(sprite + kDamageBonus, s.damageBonus);
    Put<int32_t>(sprite + kStoneSkins, s.stoneSkins);
    for (int i = 0; i < 10; ++i) {
        Put<int16_t>(sprite + kDamageMods + 2 * i, s.damageMods[i]);
    }
    Put<int32_t>(sprite + kField124, s.field_124);
    Put<int32_t>(sprite + kField124 + 4, s.field_128);
    Put<int32_t>(sprite + kField124 + 8, s.field_12C);
    Put<int32_t>(sprite + kField124 + 12, s.field_130);
    Put<int32_t>(sprite + kField124 + 16, s.field_134);
    Put<int32_t>(sprite + kField124 + 20, s.field_138);
    Put<int32_t>(sprite + kMirrorImages, s.mirrorImages);
    for (int i = 0; i < 10; ++i) {
        Put<uint32_t>(sprite + kImmunityLevels + 4 * i, s.immunityLevels[i]);
    }
    std::memcpy(sprite + kSpellStates, s.spellStates, sizeof(s.spellStates));
    Put<uint32_t>(sprite + kVisualEffects, s.visualEffects);
    // The temp/bonus stats blocks: STR +0x54, INT +0x56, WIS +0x58,
    // DEX +0x5A, CON +0x5C, CHR +0x5E.
    static const size_t attrOffsets[6] = { 0x54, 0x56, 0x58, 0x5A, 0x5C, 0x5E };
    for (int i = 0; i < 6; ++i) {
        Put<int16_t>(sprite + kTempStatsOffset + attrOffsets[i], s.tempAttributes[i]);
        Put<int16_t>(sprite + kBonusStatsOffset + attrOffsets[i], s.bonusAttributes[i]);
    }
    Put<int16_t>(sprite + kBonusStatsOffset + 0x86, s.bonusDamageBonus);
}

void SetOurStats(CDerivedStats& stats, const StatsSeed& s)
{
    stats.m_generalState = s.generalState;
    stats.m_nMaxHitPoints = s.maxHitPoints;
    stats.field_6 = s.field_6;
    stats.field_8 = s.field_8;
    stats.field_A = s.field_A;
    stats.field_C = s.field_C;
    stats.m_nACCrushingMod = s.ac[0];
    stats.m_nACMissileMod = s.ac[1];
    stats.m_nACPiercingMod = s.ac[2];
    stats.m_nACSlashingMod = s.ac[3];
    stats.m_nCriticalHitBonus = s.criticalHitBonus;
    stats.m_nTHAC0 = s.thac0;
    stats.m_nNumberOfAttacks = s.numberOfAttacks;
    stats.m_nSaveVSFortitude = s.saves[0];
    stats.m_nSaveVSReflex = s.saves[1];
    stats.m_nSaveVSWill = s.saves[2];
    SHORT* const resistFields[11] = {
        &stats.m_nResistFire, &stats.m_nResistCold, &stats.m_nResistElectricity,
        &stats.m_nResistAcid, &stats.m_nResistMagic, &stats.m_nResistMagicFire,
        &stats.m_nResistMagicCold, &stats.m_nResistSlashing, &stats.m_nResistCrushing,
        &stats.m_nResistPiercing, &stats.m_nResistMissile
    };
    for (int i = 0; i < 11; ++i) {
        *resistFields[i] = s.resists[i];
    }
    stats.m_nFatigue = s.fatigue;
    stats.m_nIntoxication = s.intoxication;
    stats.m_nLuck = s.luck;
    stats.m_nSubRace = s.subRace;
    stats.m_classMask = s.classMask;
    stats.m_nLevel = static_cast<BYTE>(s.level);
    std::memcpy(stats.m_nClassLevels, s.classLevels, sizeof(s.classLevels));
    stats.m_nSex = s.sex;
    stats.m_nSTR = s.attributes[0];
    stats.m_nINT = s.attributes[1];
    stats.m_nWIS = s.attributes[2];
    stats.m_nDEX = s.attributes[3];
    stats.m_nCON = s.attributes[4];
    stats.m_nCHR = s.attributes[5];
    stats.m_nXPValue = s.xpValue;
    stats.m_nXP = s.xp;
    stats.m_nGold = s.gold;
    stats.m_nMoraleBreak = s.moraleBreak;
    stats.m_nReputation = s.reputation;
    stats.m_nDamageBonus = s.damageBonus;
    stats.m_nStoneSkins = s.stoneSkins;
    SHORT* const damageMods[10] = {
        &stats.m_nDamageModFire, &stats.m_nDamageModCold, &stats.m_nDamageModElectricity,
        &stats.m_nDamageModAcid, &stats.m_nDamageModMagic, &stats.m_nDamageModPoison,
        &stats.m_nDamageModSlashing, &stats.m_nDamageModPiercing, &stats.m_nDamageModCrushing,
        &stats.m_nDamageModMissile
    };
    for (int i = 0; i < 10; ++i) {
        *damageMods[i] = s.damageMods[i];
    }
    stats.field_124 = s.field_124;
    stats.field_128 = s.field_128;
    stats.field_12C = s.field_12C;
    stats.field_130 = s.field_130;
    stats.field_134 = s.field_134;
    stats.field_138 = s.field_138;
    stats.m_nMirrorImages = s.mirrorImages;
    for (int i = 0; i < 10; ++i) {
        stats.m_cImmunitiesSpellLevel.m_levels[i] = static_cast<BOOL>(s.immunityLevels[i]);
    }
    for (int word = 0; word < 8; ++word) {
        for (int bit = 0; bit < 32; ++bit) {
            stats.m_spellStates.set(static_cast<size_t>(word * 32 + bit),
                (s.spellStates[word] & (1u << bit)) != 0);
        }
    }
    for (int bit = 0; bit < 32; ++bit) {
        stats.m_visualEffects.set(static_cast<size_t>(bit),
            (s.visualEffects & (1u << bit)) != 0);
    }
}

// A round of the original's engine: g_pBaldurChitin -> zeroed CInfGame.
struct OriginalEngine {
    uint8_t* chitin = nullptr;
    uint8_t* game = nullptr;
};

OriginalEngine MakeOriginalEngine(uint32_t gameTime)
{
    OriginalEngine engine;
    engine.chitin = OriginalBlock(kChitinSize);
    engine.game = OriginalBlock(kGameSize);
    Put<uint32_t>(engine.chitin + kObjectGameOffset, AddressOf(engine.game));
    Put<uint32_t>(engine.game + kWorldTimeOffset, gameTime);
    Put<uint32_t>(reinterpret_cast<uint8_t*>(kBaldurChitin), AddressOf(engine.chitin));
    // g_pChitin (0x8CF6D8) is read by the message-posting arms; a zeroed
    // block leaves its service provider at SERV_PROV_NULL, the single
    // player gate the port omits.
    uint8_t* chitinSingleton = OriginalBlock(0x1000);
    Put<uint32_t>(reinterpret_cast<uint8_t*>(kChitinSingleton), AddressOf(chitinSingleton));
    return engine;
}

struct OurEngine {
    CBaldurChitin* chitin = nullptr;
    CInfGame* game = nullptr;
};

OurEngine MakeOurEngine(uint32_t gameTime)
{
    auto* chitin = static_cast<uint8_t*>(::operator new(sizeof(CBaldurChitin)));
    std::memset(chitin, 0, sizeof(CBaldurChitin));
    auto* game = static_cast<uint8_t*>(::operator new(sizeof(CInfGame)));
    std::memset(game, 0, sizeof(CInfGame));
    OurEngine engine;
    engine.game = reinterpret_cast<CInfGame*>(game);
    engine.chitin = reinterpret_cast<CBaldurChitin*>(chitin);
    engine.chitin->m_pObjectGame = engine.game;
    engine.game->GetWorldTimer()->m_gameTime = gameTime;
    g_pBaldurChitin = engine.chitin;
    return engine;
}

struct OurChitinReset {
    ~OurChitinReset() { g_pBaldurChitin = nullptr; }
};

// The original CDerivedStats ctor is __thiscall, plain ret.
using DStatsCtorFnSignature = void(__fastcall*)(void* self, void* edx);

// The original's sprite block, with the members the fixture seeds.
uint8_t* MakeOriginalSprite(const SpriteSeed& s)
{
    uint8_t* sprite = OriginalBlock(kSpriteBlockSize);
    Put<uint32_t>(sprite, AddressOf(g_spriteVtable));
    Put<int32_t>(sprite + kIdOffset, s.id);
    Put<int32_t>(sprite + kPosOffset, s.posX);
    Put<int32_t>(sprite + kPosOffset + 4, s.posY);
    Put<uint8_t>(sprite + kTypeAIOffset + 0x04, s.aiEnemyAlly);
    Put<uint8_t>(sprite + kTypeAIOffset + 0x05, s.aiGeneral);
    Put<uint8_t>(sprite + kTypeAIOffset + 0x06, s.aiRace);
    Put<uint8_t>(sprite + kTypeAIOffset + 0x07, s.aiSubRace);
    Put<uint8_t>(sprite + kTypeAIOffset + 0x08, s.aiClass);
    Put<uint8_t>(sprite + kTypeAIOffset + 0x13, s.aiSpecific);
    Put<uint8_t>(sprite + kTypeAIOffset + 0x14, s.aiGender);
    Put<uint8_t>(sprite + kTypeAIOffset + 0x15, s.aiAlignment);
    Put<uint32_t>(sprite + kTypeAIOffset + 0x18, s.aiClassMask);
    Put<uint32_t>(sprite + kBaseStatsOffset + 0x08, s.baseFlags);
    Put<uint32_t>(sprite + kBaseStatsOffset + 0x18, s.baseGeneralState);
    Put<int16_t>(sprite + kBaseStatsOffset + 0x1C, s.baseHitPoints);
    Put<uint8_t>(sprite + kBaseStatsOffset + 0x82, s.characterLevel);
    std::memcpy(sprite + kBaseStatsOffset + 0x83, s.baseClassLevels, sizeof(s.baseClassLevels));
    Put<uint32_t>(sprite + kAnimationTypePointerOffset, AddressOf(g_animationType));
    Put<uint16_t>(g_animationType + 4, s.animationID);
    Put<int16_t>(sprite + kSequenceOffset, s.sequence);
    Put<uint8_t>(sprite + kField9D15Offset, s.field9D15);
    Put<uint32_t>(sprite + kHasColorEffectsOffset, s.hasColorEffects);
    Put<uint32_t>(sprite + kHasColorRangeEffectsOffset, s.hasColorRangeEffects);
    // The MFC CObLists the bodies touch need a block size (10 in MFC's
    // default ctor) or their AddTail allocates a zero-size block.
    Put<int32_t>(sprite + kPortraitIconsOffset + 0x18, 10);
    Put<int32_t>(sprite + kTimedEffectListOffset + 0x18, 10);
    Put<int32_t>(sprite + kEquipedEffectListOffset + 0x18, 10);
    reinterpret_cast<DStatsCtorFnSignature>(kDStatsCtor)(sprite + kDerivedStatsOffset, nullptr);
    SetOriginalStats(sprite, s.stats);
    return sprite;
}

// Our sprite: zeroed CGameSprite storage (no ctor) with the members set.
CGameSprite* MakeOurSprite(const SpriteSeed& s)
{
    auto* storage = static_cast<uint8_t*>(::operator new(sizeof(CGameSprite)));
    std::memset(storage, 0, sizeof(CGameSprite));
    auto* sprite = reinterpret_cast<CGameSprite*>(storage);
    Put<uint32_t>(storage, AddressOf(g_spriteVtable));
    sprite->m_id = s.id;
    sprite->m_pos = CPoint(s.posX, s.posY);
    sprite->m_typeAI.m_nEnemyAlly = s.aiEnemyAlly;
    sprite->m_typeAI.m_nGeneral = s.aiGeneral;
    sprite->m_typeAI.m_nRace = s.aiRace;
    sprite->m_typeAI.m_nSubRace = s.aiSubRace;
    sprite->m_typeAI.m_nClass = s.aiClass;
    sprite->m_typeAI.m_nSpecific = s.aiSpecific;
    sprite->m_typeAI.m_nGender = s.aiGender;
    sprite->m_typeAI.m_nAlignment = s.aiAlignment;
    sprite->m_typeAI.m_nClassMask = s.aiClassMask;
    sprite->m_baseStats.m_flags = s.baseFlags;
    sprite->m_baseStats.m_generalState = s.baseGeneralState;
    sprite->m_baseStats.m_hitPoints = s.baseHitPoints;
    sprite->m_baseStats.m_characterLevel = s.characterLevel;
    std::memcpy(sprite->m_baseStats.m_classLevels, s.baseClassLevels, sizeof(s.baseClassLevels));
    sprite->m_animation.m_animation = reinterpret_cast<CGameAnimationType*>(g_animationType);
    Put<uint16_t>(g_animationType + 4, s.animationID);
    sprite->m_nSequence = s.sequence;
    sprite->field_9D15 = s.field9D15;
    sprite->m_hasColorEffects = static_cast<BOOL>(s.hasColorEffects);
    sprite->m_hasColorRangeEffects = static_cast<BOOL>(s.hasColorRangeEffects);
    new (&sprite->m_derivedStats) CDerivedStats();
    new (&sprite->m_equipedEffectList) CGameEffectList();
    new (&sprite->m_timedEffectList) CGameEffectList();
    new (&sprite->m_portraitIcons) CTypedPtrList<CPtrList, int*>();
    SetOurStats(sprite->m_derivedStats, s.stats);
    SHORT* const tempFields[6] = { &sprite->m_tempStats.m_nSTR, &sprite->m_tempStats.m_nINT,
        &sprite->m_tempStats.m_nWIS, &sprite->m_tempStats.m_nDEX, &sprite->m_tempStats.m_nCON,
        &sprite->m_tempStats.m_nCHR };
    SHORT* const bonusFields[6] = { &sprite->m_bonusStats.m_nSTR, &sprite->m_bonusStats.m_nINT,
        &sprite->m_bonusStats.m_nWIS, &sprite->m_bonusStats.m_nDEX, &sprite->m_bonusStats.m_nCON,
        &sprite->m_bonusStats.m_nCHR };
    for (int i = 0; i < 6; ++i) {
        *tempFields[i] = s.stats.tempAttributes[i];
        *bonusFields[i] = s.stats.bonusAttributes[i];
    }
    sprite->m_bonusStats.m_nDamageBonus = s.stats.bonusDamageBonus;
    return sprite;
}

// ---------------------------------------------------------------------------
// The effect fixture

void FillOriginalEffect(uint8_t* at, const EffectSetup& s)
{
    std::memset(at, 0, kEffectSize);
    Put<uint32_t>(at, s.vtable);
    Put<uint32_t>(at + 0x0C, s.effectID);
    Put<uint32_t>(at + 0x10, s.targetType);
    Put<uint32_t>(at + 0x14, s.spellLevel);
    Put<int32_t>(at + 0x18, s.effectAmount);
    Put<uint32_t>(at + 0x1C, s.dwFlags);
    Put<uint32_t>(at + 0x20, s.durationType);
    Put<int32_t>(at + 0x24, s.duration);
    Put<uint32_t>(at + 0x28, s.probabilityUpper);
    Put<uint32_t>(at + 0x2A, s.probabilityLower);
    PutResRef(at + 0x2C, s.res);
    Put<uint32_t>(at + 0x34, s.numDice);
    Put<uint32_t>(at + 0x38, s.diceSize);
    Put<uint32_t>(at + 0x3C, s.savingThrow);
    Put<int32_t>(at + 0x40, s.saveMod);
    Put<uint32_t>(at + 0x44, s.special);
    Put<uint32_t>(at + 0x48, s.school);
    Put<int32_t>(at + 0x4C, s.field48);
    Put<uint32_t>(at + 0x50, s.minLevel);
    Put<uint32_t>(at + 0x54, s.maxLevel);
    Put<uint32_t>(at + 0x58, s.flags);
    std::memcpy(at + 0x5C, s.amounts, sizeof(s.amounts));
    PutResRef(at + 0x6C, s.res2);
    PutResRef(at + 0x74, s.res3);
    Put<int32_t>(at + 0x7C, s.sourceX);
    Put<int32_t>(at + 0x80, s.sourceY);
    Put<int32_t>(at + 0x84, s.targetX);
    Put<int32_t>(at + 0x88, s.targetY);
    Put<uint32_t>(at + 0x8C, s.sourceType);
    PutResRef(at + 0x90, s.sourceRes);
    Put<uint32_t>(at + 0x98, s.sourceFlags);
    Put<uint32_t>(at + 0x9C, s.projectileType);
    Put<int32_t>(at + 0xA0, s.slotNum);
    Put<uint32_t>(at + 0xC4, s.casterLevel);
    Put<uint32_t>(at + 0xC8, s.spellPenetrationBonus);
    Put<uint32_t>(at + 0xCC, s.secondaryType);
    Put<int32_t>(at + 0x10C, s.sourceID);
    Put<int32_t>(at + 0x110, s.done);
    Put<int32_t>(at + 0x118, s.field118);
}

void ApplyToOurEffect(CGameEffect* effect, const EffectSetup& s)
{
    effect->m_res = s.res;
    effect->m_source = CPoint(s.sourceX, s.sourceY);
    effect->m_target = CPoint(s.targetX, s.targetY);
    effect->m_sourceType = s.sourceType;
    effect->m_sourceRes = s.sourceRes;
    effect->m_sourceFlags = s.sourceFlags;
    effect->m_projectileType = s.projectileType;
    effect->m_slotNum = s.slotNum;
    effect->m_casterLevel = s.casterLevel;
    effect->m_spellPenetrationBonus = s.spellPenetrationBonus;
    effect->m_secondaryType = s.secondaryType;
    effect->m_sourceID = s.sourceID;
    effect->m_res2 = s.res2;
    effect->m_res3 = s.res3;
    effect->m_school = s.school;
    effect->field_48 = s.field48;
    effect->m_minLevel = s.minLevel;
    effect->m_maxLevel = s.maxLevel;
    effect->m_flags = s.flags;
    effect->m_effectAmount2 = s.amounts[0];
    effect->m_effectAmount3 = s.amounts[1];
    effect->m_effectAmount4 = s.amounts[2];
    effect->m_effectAmount5 = s.amounts[3];
    effect->m_done = s.done;
    effect->field_118 = s.field118;
}

template <class T>
T* MakeOurEffect(const EffectSetup& s)
{
    ITEM_EFFECT itemEffect;
    std::memset(&itemEffect, 0, sizeof(itemEffect));
    CGameEffect::ClearItemEffect(&itemEffect, static_cast<WORD>(s.effectID));
    itemEffect.targetType = static_cast<BYTE>(s.targetType);
    itemEffect.spellLevel = static_cast<BYTE>(s.spellLevel);
    itemEffect.effectAmount = s.effectAmount;
    itemEffect.dwFlags = s.dwFlags;
    itemEffect.durationType = static_cast<WORD>(s.durationType);
    itemEffect.duration = s.duration;
    itemEffect.probabilityUpper = static_cast<BYTE>(s.probabilityUpper);
    itemEffect.probabilityLower = static_cast<BYTE>(s.probabilityLower);
    PutResRef(itemEffect.res, s.res);
    itemEffect.numDice = s.numDice;
    itemEffect.diceSize = s.diceSize;
    itemEffect.savingThrow = s.savingThrow;
    itemEffect.saveMod = s.saveMod;
    itemEffect.special = s.special;
    T* effect = new T(&itemEffect, CPoint(s.sourceX, s.sourceY), s.sourceID,
        CPoint(s.targetX, s.targetY));
    ApplyToOurEffect(effect, s);
    return effect;
}

uint8_t* MakeOriginalEffect(const EffectSetup& s)
{
    uint8_t* effect = OriginalBlock(kEffectSize);
    FillOriginalEffect(effect, s);
    return effect;
}

// Registers a source object in the game's object array at index 0 (object id
// 1: high word 0, low word 1).
constexpr int32_t kSourceObjectId = 1;

void RegisterOriginalSource(uint8_t* game, uint8_t* source)
{
    uint8_t* entries = OriginalBlock(kObjectArrayEntrySize);
    Put<int16_t>(entries + 0x06, static_cast<int16_t>(kSourceObjectId));
    Put<uint32_t>(entries + 0x08, AddressOf(source));
    uint8_t* array = game + kObjectArrayOffset;
    Put<uint32_t>(array + kArrayPointer, AddressOf(entries));
    Put<int16_t>(array + kArraySize, 1);
    Put<int16_t>(array + kArrayMaxIndex, 0);
    Put<int16_t>(array + kArrayNextId, 2);
}

void RegisterOurSource(CInfGame* game, uint8_t* source)
{
    auto* entries = new CGameObjectArrayEntry[1];
    std::memset(entries, 0, sizeof(CGameObjectArrayEntry));
    entries[0].m_objectId = static_cast<SHORT>(kSourceObjectId);
    entries[0].m_objectPtr = reinterpret_cast<CGameObject*>(source);
    CGameObjectArray* array = &game->m_cObjectArray;
    array->m_pArray = entries;
    array->m_nArraySize = 1;
    array->m_nMaxArrayIndex = 0;
    array->m_nNextObjectId = 2;
}

} // namespace

namespace {

// ---------------------------------------------------------------------------
// The observation both sides are compared through

struct WhenStruckObserved {
    uint8_t sourceRes[8] = {};
    uint8_t res[8] = {};
    uint32_t casterLevel = 0;
    int32_t targetX = 0;
    int32_t targetY = 0;
};

struct DamageReductionObserved {
    int32_t amount = 0;
    int32_t enchantment = 0;
    int typeCount = 0;
    int32_t types[8] = {};
};

struct PersistantObserved {
    int32_t sourceID = 0;
    int32_t field_18 = 0;
    int32_t field_1C = 0;
    int32_t field_20 = 0;
    int32_t field_24 = 0;
    uint32_t field_28 = 0;
    std::string field_29Text;
    std::string res;
    int32_t field_34 = 0;
    int32_t field_38 = 0;
    int32_t field_54 = 0;
    int setCount = 0;
    int32_t setValues[8] = {};
};

struct QueuedEffectObserved {
    int32_t effectID = 0;
    int32_t targetType = 0;
    int32_t spellLevel = 0;
    int32_t effectAmount = 0;
    uint32_t dwFlags = 0;
    uint32_t durationType = 0;
    int32_t duration = 0;
    uint32_t numDice = 0;
    uint32_t diceSize = 0;
    uint32_t savingThrow = 0;
    int32_t saveMod = 0;
    uint32_t special = 0;
    uint32_t casterLevel = 0;
    uint32_t secondaryType = 0;
    uint8_t res[8] = {};
    uint8_t sourceRes[8] = {};
    int32_t sourceID = 0;
    int32_t targetX = 0;
    int32_t targetY = 0;
};

struct Observed {
    uint32_t ret = 0;
    int32_t done = 0;
    uint32_t gameTime = 0;
    uint32_t generalState = 0;
    int32_t maxHitPoints = 0;
    int32_t field6 = 0;
    int32_t field8 = 0;
    int32_t fieldA = 0;
    int32_t fieldC = 0;
    int32_t ac[4] = {};
    int32_t criticalHitBonus = 0;
    int32_t thac0 = 0;
    int32_t numberOfAttacks = 0;
    int32_t saves[3] = {};
    int32_t resists[11] = {};
    int32_t fatigue = 0;
    int32_t intoxication = 0;
    int32_t luck = 0;
    uint32_t subRace = 0;
    uint32_t classMask = 0;
    int32_t level = 0;
    uint8_t classLevels[11] = {};
    int32_t sex = 0;
    int32_t attributes[6] = {};
    uint32_t xpValue = 0;
    uint32_t xp = 0;
    uint32_t gold = 0;
    uint32_t moraleBreak = 0;
    int32_t reputation = 0;
    int32_t damageBonus = 0;
    int32_t stoneSkins = 0;
    int32_t damageMods[10] = {};
    int32_t field124 = 0;
    int32_t field128 = 0;
    int32_t field12C = 0;
    int32_t field130 = 0;
    int32_t field134 = 0;
    int32_t field138 = 0;
    int32_t mirrorImages = 0;
    uint32_t immunityLevels[10] = {};
    uint32_t spellStates[8] = {};
    uint32_t visualEffects = 0;
    int32_t tempAttributes[6] = {};
    int32_t bonusAttributes[6] = {};
    int32_t bonusDamageBonus = 0;
    int naturalCount = 0;
    int32_t naturalValues[16] = {};
    int whenStruckCount = 0;
    WhenStruckObserved whenStruck[8];
    int drCount = 0;
    DamageReductionObserved damageReductions[4];
    int regeneratedCount = 0;
    // The appended persistant effects (at most four).
    int persistantCount = 0;
    PersistantObserved persistant[4];
    int colorRangeCount = 0;
    int colorEffectCount = 0;
    int portraitCount = 0;
    int32_t portraitIcons[16] = {};
    int field9D15 = 0;
    int sequence = 0;
    int hasColorEffects = 0;
    int hasColorRangeEffects = 0;
    int timedCount = 0;
    int32_t timedIDs[8] = {};
    int addedCount = 0;
    QueuedEffectObserved added[8];
    uint32_t addedList[8] = {};
    uint32_t addedNoSave[8] = {};
    uint32_t addedImmediate[8] = {};
    int colorEffectCalls = 0;
    uint32_t colorEffectArgs[8][4] = {};
    int colorRangeCalls = 0;
    uint32_t colorRangeArgs[8] = {};
};

// Reads a VC6 std::set<int>'s contents in order from its rb-tree.
void WalkOriginalSet(uint32_t node, uint32_t nil, int32_t* out, int& count, int max)
{
    if (node == nil || node == 0 || count >= max) {
        return;
    }
    const uint8_t* at = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(node));
    WalkOriginalSet(Get<uint32_t>(at + kTreeNodeLeft), nil, out, count, max);
    if (count < max) {
        out[count++] = Get<int32_t>(at + kTreeNodeValue);
    }
    WalkOriginalSet(Get<uint32_t>(at + kTreeNodeRight), nil, out, count, max);
}

void ReadOriginalSet(uint8_t* set, uintptr_t nilAddress, int32_t* out, int& count, int max)
{
    count = 0;
    const uint32_t nil = Get<uint32_t>(reinterpret_cast<const uint8_t*>(nilAddress));
    uint32_t head = Get<uint32_t>(set + kSetHead);
    if (head == 0) {
        return;
    }
    uint32_t root = Get<uint32_t>(reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(head)) + 4);
    WalkOriginalSet(root, nil, out, count, max);
}

void ReadOurSet(const std::set<int>& set, int32_t* out, int& count, int max)
{
    count = 0;
    for (int value : set) {
        if (count < max) {
            out[count++] = value;
        }
    }
}

void ObserveOriginalSprite(uint8_t* sprite, Observed& o)
{
    o.generalState = Get<uint32_t>(sprite + kGeneralState);
    o.maxHitPoints = Get<int16_t>(sprite + kMaxHitPoints);
    o.field6 = Get<int16_t>(sprite + kField6);
    o.field8 = Get<int16_t>(sprite + kField8);
    o.fieldA = Get<int16_t>(sprite + kFieldA);
    o.fieldC = Get<int16_t>(sprite + kFieldC);
    for (int i = 0; i < 4; ++i) {
        o.ac[i] = Get<int16_t>(sprite + kACMods + 2 * i);
    }
    o.criticalHitBonus = Get<int16_t>(sprite + kCriticalHitBonus);
    o.thac0 = Get<int16_t>(sprite + kTHAC0);
    o.numberOfAttacks = Get<int16_t>(sprite + kNumberOfAttacks);
    for (int i = 0; i < 3; ++i) {
        o.saves[i] = Get<int16_t>(sprite + kSaves + 2 * i);
    }
    for (int i = 0; i < 11; ++i) {
        o.resists[i] = Get<int16_t>(sprite + kResists + 2 * i);
    }
    o.fatigue = Get<int16_t>(sprite + kFatigue);
    o.intoxication = Get<int16_t>(sprite + kIntoxication);
    o.luck = Get<int16_t>(sprite + kLuck);
    o.subRace = Get<uint32_t>(sprite + kSubRace);
    o.classMask = Get<uint32_t>(sprite + kClassMask);
    o.level = Get<uint8_t>(sprite + kLevel);
    std::memcpy(o.classLevels, sprite + kClassLevels, sizeof(o.classLevels));
    o.sex = Get<int16_t>(sprite + kSex);
    for (int i = 0; i < 6; ++i) {
        o.attributes[i] = Get<int16_t>(sprite + kAttributes + 2 * i);
    }
    o.xpValue = Get<uint32_t>(sprite + kXPValue);
    o.xp = Get<uint32_t>(sprite + kXP);
    o.gold = Get<uint32_t>(sprite + kGold);
    o.moraleBreak = Get<uint32_t>(sprite + kMoraleBreak);
    o.reputation = Get<int16_t>(sprite + kReputation);
    o.damageBonus = Get<int16_t>(sprite + kDamageBonus);
    o.stoneSkins = Get<int32_t>(sprite + kStoneSkins);
    for (int i = 0; i < 10; ++i) {
        o.damageMods[i] = Get<int16_t>(sprite + kDamageMods + 2 * i);
    }
    o.field124 = Get<int32_t>(sprite + kField124);
    o.field128 = Get<int32_t>(sprite + kField124 + 4);
    o.field12C = Get<int32_t>(sprite + kField124 + 8);
    o.field130 = Get<int32_t>(sprite + kField124 + 12);
    o.field134 = Get<int32_t>(sprite + kField124 + 16);
    o.field138 = Get<int32_t>(sprite + kField124 + 20);
    o.mirrorImages = Get<int32_t>(sprite + kMirrorImages);
    for (int i = 0; i < 10; ++i) {
        o.immunityLevels[i] = Get<uint32_t>(sprite + kImmunityLevels + 4 * i);
    }
    std::memcpy(o.spellStates, sprite + kSpellStates, sizeof(o.spellStates));
    o.visualEffects = Get<uint32_t>(sprite + kVisualEffects);
    ReadOriginalSet(sprite + kNaturalImmunities, kNil13F0, o.naturalValues, o.naturalCount, 16);

    // The when-struck list.
    o.whenStruckCount = 0;
    uint32_t head = Get<uint32_t>(sprite + kWhenStruck + kListHead);
    uint32_t size = Get<uint32_t>(sprite + kWhenStruck + kListSize);
    uint32_t node = head != 0 ? Get<uint32_t>(reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(head))) : 0;
    for (uint32_t i = 0; i < size && i < 8 && node != 0; ++i) {
        const uint8_t* at = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(node));
        WhenStruckObserved& entry = o.whenStruck[o.whenStruckCount++];
        std::memcpy(entry.sourceRes, at + kListNodeValue, 8);
        std::memcpy(entry.res, at + kListNodeValue + 8, 8);
        entry.casterLevel = Get<uint32_t>(at + kListNodeValue + 0x10);
        entry.targetX = Get<int32_t>(at + kListNodeValue + 0x14);
        entry.targetY = Get<int32_t>(at + kListNodeValue + 0x18);
        node = Get<uint32_t>(at + kListNodeNext);
    }

    // The damage reduction vector.
    o.drCount = 0;
    const uint32_t first = Get<uint32_t>(sprite + kDamageReductions + kVectorFirst);
    const uint32_t last = Get<uint32_t>(sprite + kDamageReductions + kVectorLast);
    if (first != 0 && last >= first) {
        const uint32_t count = (last - first) / kDamageReductionSize;
        for (uint32_t i = 0; i < count && i < 4; ++i) {
            const uint8_t* element = reinterpret_cast<const uint8_t*>(
                static_cast<uintptr_t>(first + i * kDamageReductionSize));
            DamageReductionObserved& dr = o.damageReductions[o.drCount++];
            dr.amount = Get<int32_t>(element);
            dr.enchantment = Get<int32_t>(element + 4);
            ReadOriginalSet(const_cast<uint8_t*>(element + 8), kNil13F4, dr.types, dr.typeCount, 8);
        }
    }

    // The regenerated persistant list: MFC CObList of CPersistantEffect*.
    o.regeneratedCount = Get<int32_t>(sprite + kRegeneratedList + kObListCount);
    o.persistantCount = 0;
    {
        uint32_t listNode = Get<uint32_t>(sprite + kRegeneratedList + kObListHead);
        while (listNode != 0 && o.persistantCount < 4) {
            const uint8_t* at = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(listNode));
            o.persistant[o.persistantCount++].sourceID = Get<int32_t>(at + kObListNodeData + 0x10);
            listNode = Get<uint32_t>(at);
        }
    }

    o.colorRangeCount = Get<int32_t>(sprite + kAppliedColorRanges + kObListCount);
    o.colorEffectCount = Get<int32_t>(sprite + kAppliedColorEffects + kObListCount);
    o.portraitCount = Get<int32_t>(sprite + kPortraitIconsOffset + kObListCount);
    {
        int count = 0;
        uint32_t listNode = Get<uint32_t>(sprite + kPortraitIconsOffset + kObListHead);
        while (listNode != 0 && count < 16) {
            const uint8_t* at = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(listNode));
            const uint32_t value = Get<uint32_t>(at + kObListNodeData);
            o.portraitIcons[count++] = static_cast<int32_t>(value);
            listNode = Get<uint32_t>(at);
        }
    }
    o.field9D15 = static_cast<int>(sprite[kField9D15Offset]);
    o.sequence = Get<int16_t>(sprite + kSequenceOffset);
    o.hasColorEffects = static_cast<int>(Get<uint32_t>(sprite + kHasColorEffectsOffset));
    o.hasColorRangeEffects = static_cast<int>(Get<uint32_t>(sprite + kHasColorRangeEffectsOffset));
    o.timedCount = Get<int32_t>(sprite + kTimedEffectListOffset + kObListCount);
    {
        int count = 0;
        uint32_t listNode = Get<uint32_t>(sprite + kTimedEffectListOffset + kObListHead);
        while (listNode != 0 && count < 8) {
            const uint8_t* at = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(listNode));
            const uint32_t effect = Get<uint32_t>(at + kObListNodeData);
            o.timedIDs[count++] = effect != 0
                ? Get<int32_t>(reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(effect)) + 0x0C)
                : -1;
            listNode = Get<uint32_t>(at);
        }
    }
    for (int i = 0; i < 6; ++i) {
        static const size_t attrOffsets[6] = { 0x54, 0x56, 0x58, 0x5A, 0x5C, 0x5E };
        o.tempAttributes[i] = Get<int16_t>(sprite + kTempStatsOffset + attrOffsets[i]);
        o.bonusAttributes[i] = Get<int16_t>(sprite + kBonusStatsOffset + attrOffsets[i]);
    }
    o.bonusDamageBonus = Get<int16_t>(sprite + kBonusStatsOffset + 0x86);
}

void ObserveOurSprite(CGameSprite* sprite, Observed& o)
{
    const CDerivedStats& stats = sprite->m_derivedStats;
    o.generalState = stats.m_generalState;
    o.maxHitPoints = stats.m_nMaxHitPoints;
    o.field6 = stats.field_6;
    o.field8 = stats.field_8;
    o.fieldA = stats.field_A;
    o.fieldC = stats.field_C;
    o.ac[0] = stats.m_nACCrushingMod;
    o.ac[1] = stats.m_nACMissileMod;
    o.ac[2] = stats.m_nACPiercingMod;
    o.ac[3] = stats.m_nACSlashingMod;
    o.criticalHitBonus = stats.m_nCriticalHitBonus;
    o.thac0 = stats.m_nTHAC0;
    o.numberOfAttacks = stats.m_nNumberOfAttacks;
    o.saves[0] = stats.m_nSaveVSFortitude;
    o.saves[1] = stats.m_nSaveVSReflex;
    o.saves[2] = stats.m_nSaveVSWill;
    SHORT const* const resistFields[11] = {
        &stats.m_nResistFire, &stats.m_nResistCold, &stats.m_nResistElectricity,
        &stats.m_nResistAcid, &stats.m_nResistMagic, &stats.m_nResistMagicFire,
        &stats.m_nResistMagicCold, &stats.m_nResistSlashing, &stats.m_nResistCrushing,
        &stats.m_nResistPiercing, &stats.m_nResistMissile
    };
    for (int i = 0; i < 11; ++i) {
        o.resists[i] = *resistFields[i];
    }
    o.fatigue = stats.m_nFatigue;
    o.intoxication = stats.m_nIntoxication;
    o.luck = stats.m_nLuck;
    o.subRace = stats.m_nSubRace;
    o.classMask = stats.m_classMask;
    o.level = stats.m_nLevel;
    std::memcpy(o.classLevels, stats.m_nClassLevels, sizeof(o.classLevels));
    o.sex = stats.m_nSex;
    o.attributes[0] = stats.m_nSTR;
    o.attributes[1] = stats.m_nINT;
    o.attributes[2] = stats.m_nWIS;
    o.attributes[3] = stats.m_nDEX;
    o.attributes[4] = stats.m_nCON;
    o.attributes[5] = stats.m_nCHR;
    o.xpValue = stats.m_nXPValue;
    o.xp = stats.m_nXP;
    o.gold = stats.m_nGold;
    o.moraleBreak = stats.m_nMoraleBreak;
    o.reputation = stats.m_nReputation;
    o.damageBonus = stats.m_nDamageBonus;
    o.stoneSkins = stats.m_nStoneSkins;
    SHORT const* const damageMods[10] = {
        &stats.m_nDamageModFire, &stats.m_nDamageModCold, &stats.m_nDamageModElectricity,
        &stats.m_nDamageModAcid, &stats.m_nDamageModMagic, &stats.m_nDamageModPoison,
        &stats.m_nDamageModSlashing, &stats.m_nDamageModPiercing, &stats.m_nDamageModCrushing,
        &stats.m_nDamageModMissile
    };
    for (int i = 0; i < 10; ++i) {
        o.damageMods[i] = *damageMods[i];
    }
    o.field124 = stats.field_124;
    o.field128 = stats.field_128;
    o.field12C = stats.field_12C;
    o.field130 = stats.field_130;
    o.field134 = stats.field_134;
    o.field138 = stats.field_138;
    o.mirrorImages = stats.m_nMirrorImages;
    for (int i = 0; i < 10; ++i) {
        o.immunityLevels[i] = stats.m_cImmunitiesSpellLevel.m_levels[i];
    }
    for (int word = 0; word < 8; ++word) {
        uint32_t bits = 0;
        for (int bit = 0; bit < 32; ++bit) {
            if (stats.m_spellStates.test(static_cast<size_t>(word * 32 + bit))) {
                bits |= 1u << bit;
            }
        }
        o.spellStates[word] = bits;
    }
    {
        uint32_t bits = 0;
        for (int bit = 0; bit < 32; ++bit) {
            if (stats.m_visualEffects.test(static_cast<size_t>(bit))) {
                bits |= 1u << bit;
            }
        }
        o.visualEffects = bits;
    }
    ReadOurSet(stats.m_naturalImmunities, o.naturalValues, o.naturalCount, 16);

    o.whenStruckCount = 0;
    for (const CWhenStruckEntry& entry : stats.m_whenStruckList) {
        if (o.whenStruckCount >= 8) {
            break;
        }
        WhenStruckObserved& out = o.whenStruck[o.whenStruckCount++];
        std::memcpy(out.sourceRes, entry.m_sourceRes.GetResRef(), 8);
        std::memcpy(out.res, entry.m_res.GetResRef(), 8);
        out.casterLevel = entry.m_casterLevel;
        out.targetX = entry.m_target.x;
        out.targetY = entry.m_target.y;
    }

    o.drCount = 0;
    for (const CDamageReduction& dr : stats.m_damageReductions) {
        if (o.drCount >= 4) {
            break;
        }
        DamageReductionObserved& out = o.damageReductions[o.drCount++];
        out.amount = dr.m_nAmount;
        out.enchantment = dr.m_nEnchantment;
        out.typeCount = 0;
        for (int type : dr.m_damageTypes) {
            if (out.typeCount < 8) {
                out.types[out.typeCount++] = type;
            }
        }
    }

    o.regeneratedCount = stats.m_cRegeneratedPersistantEffectList.GetCount();
    o.colorRangeCount = stats.m_appliedColorRanges.GetCount();
    o.colorEffectCount = stats.m_appliedColorEffects.GetCount();
    o.portraitCount = sprite->m_portraitIcons.GetCount();
    {
        int count = 0;
        POSITION pos = sprite->m_portraitIcons.GetHeadPosition();
        while (pos != nullptr && count < 16) {
            o.portraitIcons[count++] = static_cast<int32_t>(
                reinterpret_cast<INT_PTR>(sprite->m_portraitIcons.GetNext(pos)));
        }
    }
    o.field9D15 = sprite->field_9D15;
    o.sequence = sprite->m_nSequence;
    o.hasColorEffects = sprite->m_hasColorEffects;
    o.hasColorRangeEffects = sprite->m_hasColorRangeEffects;
    o.timedCount = sprite->m_timedEffectList.GetCount();
    {
        int count = 0;
        POSITION pos = sprite->m_timedEffectList.GetHeadPosition();
        while (pos != nullptr && count < 8) {
            const CGameEffect* effect = sprite->m_timedEffectList.GetNext(pos);
            o.timedIDs[count++] = effect != nullptr ? static_cast<int32_t>(effect->m_effectID) : -1;
        }
    }
    o.tempAttributes[0] = sprite->m_tempStats.m_nSTR;
    o.tempAttributes[1] = sprite->m_tempStats.m_nINT;
    o.tempAttributes[2] = sprite->m_tempStats.m_nWIS;
    o.tempAttributes[3] = sprite->m_tempStats.m_nDEX;
    o.tempAttributes[4] = sprite->m_tempStats.m_nCON;
    o.tempAttributes[5] = sprite->m_tempStats.m_nCHR;
    o.bonusAttributes[0] = sprite->m_bonusStats.m_nSTR;
    o.bonusAttributes[1] = sprite->m_bonusStats.m_nINT;
    o.bonusAttributes[2] = sprite->m_bonusStats.m_nWIS;
    o.bonusAttributes[3] = sprite->m_bonusStats.m_nDEX;
    o.bonusAttributes[4] = sprite->m_bonusStats.m_nCON;
    o.bonusAttributes[5] = sprite->m_bonusStats.m_nCHR;
    o.bonusDamageBonus = sprite->m_bonusStats.m_nDamageBonus;
}

void ObserveOriginalAddedEffects(Observed& o)
{
    o.addedCount = g_addedCount < 8 ? g_addedCount : 8;
    for (int i = 0; i < o.addedCount; ++i) {
        QueuedEffectObserved& q = o.added[i];
        o.addedList[i] = g_added[i].list;
        o.addedNoSave[i] = g_added[i].noSave;
        o.addedImmediate[i] = g_added[i].immediate;
        const uint8_t* at = static_cast<const uint8_t*>(g_added[i].effect);
        if (at == nullptr) {
            continue;
        }
        q.effectID = Get<int32_t>(at + 0x0C);
        q.targetType = Get<int32_t>(at + 0x10);
        q.spellLevel = Get<int32_t>(at + 0x14);
        q.effectAmount = Get<int32_t>(at + 0x18);
        q.dwFlags = Get<uint32_t>(at + 0x1C);
        q.durationType = Get<uint32_t>(at + 0x20);
        q.duration = Get<int32_t>(at + 0x24);
        std::memcpy(q.res, at + 0x2C, 8);
        q.numDice = Get<uint32_t>(at + 0x34);
        q.diceSize = Get<uint32_t>(at + 0x38);
        q.savingThrow = Get<uint32_t>(at + 0x3C);
        q.saveMod = Get<int32_t>(at + 0x40);
        q.special = Get<uint32_t>(at + 0x44);
        q.targetX = Get<int32_t>(at + 0x84);
        q.targetY = Get<int32_t>(at + 0x88);
        std::memcpy(q.sourceRes, at + 0x90, 8);
        q.casterLevel = Get<uint32_t>(at + 0xC4);
        q.secondaryType = Get<uint32_t>(at + 0xCC);
        q.sourceID = Get<int32_t>(at + 0x10C);
    }
}

void ObserveOurAddedEffects(Observed& o)
{
    o.addedCount = g_addedCount < 8 ? g_addedCount : 8;
    for (int i = 0; i < o.addedCount; ++i) {
        QueuedEffectObserved& q = o.added[i];
        o.addedList[i] = g_added[i].list;
        o.addedNoSave[i] = g_added[i].noSave;
        o.addedImmediate[i] = g_added[i].immediate;
        const auto* effect = static_cast<const CGameEffect*>(g_added[i].effect);
        if (effect == nullptr) {
            continue;
        }
        q.effectID = static_cast<int32_t>(effect->m_effectID);
        q.targetType = static_cast<int32_t>(effect->m_targetType);
        q.spellLevel = static_cast<int32_t>(effect->m_spellLevel);
        q.effectAmount = effect->m_effectAmount;
        q.dwFlags = effect->m_dwFlags;
        q.durationType = effect->m_durationType;
        q.duration = effect->m_duration;
        std::memcpy(q.res, effect->m_res.GetResRef(), 8);
        q.numDice = effect->m_numDice;
        q.diceSize = effect->m_diceSize;
        q.savingThrow = effect->m_savingThrow;
        q.saveMod = effect->m_saveMod;
        q.special = effect->m_special;
        q.targetX = effect->m_target.x;
        q.targetY = effect->m_target.y;
        std::memcpy(q.sourceRes, effect->m_sourceRes.GetResRef(), 8);
        q.casterLevel = effect->m_casterLevel;
        q.secondaryType = effect->m_secondaryType;
        q.sourceID = effect->m_sourceID;
    }
}

void ObserveColorCalls(Observed& o)
{
    o.colorEffectCalls = g_colorEffectCount < 8 ? g_colorEffectCount : 8;
    for (int i = 0; i < o.colorEffectCalls; ++i) {
        for (int arg = 0; arg < 4; ++arg) {
            o.colorEffectArgs[i][arg] = g_colorEffectArgs[i][arg];
        }
    }
    o.colorRangeCalls = g_colorRangeCount < 8 ? g_colorRangeCount : 8;
    for (int i = 0; i < o.colorRangeCalls; ++i) {
        o.colorRangeArgs[i] = g_colorRangeArgs[i];
    }
}

void ObserveOriginalPersistant(uint8_t* object, PersistantObserved& p, int kind)
{
    p.sourceID = Get<int32_t>(object + 0x10);
    p.field_18 = Get<int32_t>(object + 0x18);
    p.field_1C = Get<int32_t>(object + 0x1C);
    p.field_20 = Get<int32_t>(object + 0x20);
    p.field_24 = Get<int32_t>(object + 0x24);
    p.field_28 = Get<uint8_t>(object + 0x28);
    {
        char text[11];
        std::memcpy(text, object + 0x29, 10);
        text[10] = '\0';
        p.field_29Text = std::string(text);
    }
    if (kind == 4) {
        p.field_34 = Get<int32_t>(object + 0x34);
        p.field_38 = Get<int32_t>(object + 0x38);
    } else {
        const uint32_t text = Get<uint32_t>(object + 0x38);
        const uint32_t length = Get<uint32_t>(object + 0x3C);
        p.res.clear();
        if (text != 0 && length < 64) {
            p.res.assign(reinterpret_cast<const char*>(static_cast<uintptr_t>(text)), length);
        }
        if (kind == 1 || kind == 3) {
            p.field_54 = Get<int32_t>(object + 0x54);
            p.setCount = Get<int32_t>(object + 0x64);
            int32_t values[8] = {};
            ReadOriginalSet(object + 0x58, kNil48B4, values, p.setCount, 8);
            for (int i = 0; i < 8; ++i) {
                p.setValues[i] = values[i];
            }
        }
    }
}

void ObserveOurPersistant(const CPersistantEffect* object, PersistantObserved& p, int kind)
{
    if (object == nullptr) {
        return;
    }
    p.sourceID = object->m_sourceID;
    const auto* base = static_cast<const CPersistantEffect84C4A4*>(object);
    p.field_18 = base->field_18;
    p.field_1C = base->field_1C;
    p.field_20 = base->field_20;
    p.field_24 = base->field_24;
    p.field_28 = base->field_28;
    {
        char text[11];
        std::memcpy(text, base->field_29, 10);
        text[10] = '\0';
        p.field_29Text = std::string(text);
    }
    if (kind == 4) {
        const auto* effect = static_cast<const CPersistantEffect84C420*>(object);
        p.field_34 = effect->field_34;
        p.field_38 = effect->field_38;
    } else {
        if (kind == 1) {
            const auto* effect = static_cast<const CPersistantEffect84C4B4*>(object);
            p.res = effect->field_34;
        } else if (kind == 2) {
            const auto* effect = static_cast<const CPersistantEffect84C4C4*>(object);
            p.res = effect->field_34;
        } else {
            const auto* effect = static_cast<const CPersistantEffect84C4D4*>(object);
            p.res = effect->field_34;
        }
        if (kind == 1 || kind == 3) {
            const auto* effect = static_cast<const CPersistantEffect84C4B4*>(object);
            p.field_54 = effect->field_54;
            p.setCount = static_cast<int>(effect->field_58.size());
            int count = 0;
            for (void* value : effect->field_58) {
                if (count < 8) {
                    p.setValues[count++] = static_cast<int32_t>(reinterpret_cast<INT_PTR>(value));
                }
            }
        }
    }
}

void ObserveOriginalRegenerated(uint8_t* sprite, Observed& o, int kind)
{
    o.persistantCount = 0;
    uint32_t listNode = Get<uint32_t>(sprite + kRegeneratedList + kObListHead);
    while (listNode != 0 && o.persistantCount < 4) {
        const uint8_t* at = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(listNode));
        const uint32_t object = Get<uint32_t>(at + kObListNodeData);
        if (object != 0) {
            ObserveOriginalPersistant(
                reinterpret_cast<uint8_t*>(static_cast<uintptr_t>(object)),
                o.persistant[o.persistantCount], kind);
            ++o.persistantCount;
        }
        listNode = Get<uint32_t>(at);
    }
}

void ObserveOurRegenerated(CGameSprite* sprite, Observed& o, int kind)
{
    o.persistantCount = 0;
    POSITION pos = sprite->m_derivedStats.m_cRegeneratedPersistantEffectList.GetHeadPosition();
    while (pos != nullptr && o.persistantCount < 4) {
        CPersistantEffect* effect = sprite->m_derivedStats.m_cRegeneratedPersistantEffectList.GetNext(pos);
        if (effect != nullptr) {
            ObserveOurPersistant(effect, o.persistant[o.persistantCount], kind);
            ++o.persistantCount;
        }
    }
}

// ---------------------------------------------------------------------------
// The comparison

void CompareObserved(CaseContext& ctx, const std::string& prefix, const Observed& original, const Observed& ours,
    int persistantKind, bool compareAddedRes)
{
    auto cmp = [&](const char* name, int64_t o, int64_t u) {
        ctx.SetInputs(prefix + ", " + name);
        oracle::Compare(ctx, o, u);
    };
    auto cmpText = [&](const char* name, const std::string& o, const std::string& u) {
        ctx.SetInputs(prefix + ", " + name);
        oracle::Compare(ctx, o, u);
    };

    cmp("ret", original.ret, ours.ret);
    cmp("m_done", original.done, ours.done);
    cmp("game time", original.gameTime, ours.gameTime);
    cmp("general state", original.generalState, ours.generalState);
    cmp("max hit points", original.maxHitPoints, ours.maxHitPoints);
    cmp("field_6", original.field6, ours.field6);
    cmp("field_8", original.field8, ours.field8);
    cmp("field_A", original.fieldA, ours.fieldA);
    cmp("field_C", original.fieldC, ours.fieldC);
    for (int i = 0; i < 4; ++i) {
        ctx.SetInputs(prefix + ", AC mod " + std::to_string(i));
        oracle::Compare(ctx, original.ac[i], ours.ac[i]);
    }
    cmp("critical hit bonus", original.criticalHitBonus, ours.criticalHitBonus);
    cmp("THAC0", original.thac0, ours.thac0);
    cmp("attacks", original.numberOfAttacks, ours.numberOfAttacks);
    for (int i = 0; i < 3; ++i) {
        ctx.SetInputs(prefix + ", save " + std::to_string(i));
        oracle::Compare(ctx, original.saves[i], ours.saves[i]);
    }
    for (int i = 0; i < 11; ++i) {
        ctx.SetInputs(prefix + ", resist " + std::to_string(i));
        oracle::Compare(ctx, original.resists[i], ours.resists[i]);
    }
    cmp("fatigue", original.fatigue, ours.fatigue);
    cmp("intoxication", original.intoxication, ours.intoxication);
    cmp("luck", original.luck, ours.luck);
    cmp("sub race", original.subRace, ours.subRace);
    cmp("class mask", original.classMask, ours.classMask);
    cmp("level", original.level, ours.level);
    for (int i = 0; i < 11; ++i) {
        ctx.SetInputs(prefix + ", class level " + std::to_string(i));
        oracle::Compare(ctx, original.classLevels[i], ours.classLevels[i]);
    }
    cmp("sex", original.sex, ours.sex);
    for (int i = 0; i < 6; ++i) {
        ctx.SetInputs(prefix + ", attribute " + std::to_string(i));
        oracle::Compare(ctx, original.attributes[i], ours.attributes[i]);
    }
    cmp("xp value", original.xpValue, ours.xpValue);
    cmp("xp", original.xp, ours.xp);
    cmp("gold", original.gold, ours.gold);
    cmp("morale break", original.moraleBreak, ours.moraleBreak);
    cmp("reputation", original.reputation, ours.reputation);
    cmp("damage bonus", original.damageBonus, ours.damageBonus);
    cmp("stone skins", original.stoneSkins, ours.stoneSkins);
    for (int i = 0; i < 10; ++i) {
        ctx.SetInputs(prefix + ", damage mod " + std::to_string(i));
        oracle::Compare(ctx, original.damageMods[i], ours.damageMods[i]);
    }
    cmp("field_124", original.field124, ours.field124);
    cmp("field_128", original.field128, ours.field128);
    cmp("field_12C", original.field12C, ours.field12C);
    cmp("field_130", original.field130, ours.field130);
    cmp("field_134", original.field134, ours.field134);
    cmp("field_138", original.field138, ours.field138);
    cmp("mirror images", original.mirrorImages, ours.mirrorImages);
    for (int i = 0; i < 10; ++i) {
        ctx.SetInputs(prefix + ", immunity level " + std::to_string(i));
        oracle::Compare(ctx, original.immunityLevels[i], ours.immunityLevels[i]);
    }
    for (int i = 0; i < 8; ++i) {
        ctx.SetInputs(prefix + ", spell states word " + std::to_string(i));
        oracle::Compare(ctx, original.spellStates[i], ours.spellStates[i]);
    }
    cmp("visual effects", original.visualEffects, ours.visualEffects);
    for (int i = 0; i < 6; ++i) {
        ctx.SetInputs(prefix + ", temp attribute " + std::to_string(i));
        oracle::Compare(ctx, original.tempAttributes[i], ours.tempAttributes[i]);
        ctx.SetInputs(prefix + ", bonus attribute " + std::to_string(i));
        oracle::Compare(ctx, original.bonusAttributes[i], ours.bonusAttributes[i]);
    }
    cmp("bonus damage bonus", original.bonusDamageBonus, ours.bonusDamageBonus);

    cmp("natural immunity count", original.naturalCount, ours.naturalCount);
    for (int i = 0; i < 16; ++i) {
        ctx.SetInputs(prefix + ", natural immunity " + std::to_string(i));
        oracle::Compare(ctx, original.naturalValues[i], ours.naturalValues[i]);
    }
    cmp("when struck count", original.whenStruckCount, ours.whenStruckCount);
    for (int i = 0; i < 8; ++i) {
        const WhenStruckObserved& o = original.whenStruck[i];
        const WhenStruckObserved& u = ours.whenStruck[i];
        ctx.SetInputs(prefix + ", when struck " + std::to_string(i) + " source res");
        oracle::Compare(ctx, ResRefText(o.sourceRes), ResRefText(u.sourceRes));
        ctx.SetInputs(prefix + ", when struck " + std::to_string(i) + " res");
        oracle::Compare(ctx, ResRefText(o.res), ResRefText(u.res));
        ctx.SetInputs(prefix + ", when struck " + std::to_string(i) + " caster level");
        oracle::Compare(ctx, o.casterLevel, u.casterLevel);
        ctx.SetInputs(prefix + ", when struck " + std::to_string(i) + " target x");
        oracle::Compare(ctx, o.targetX, u.targetX);
        ctx.SetInputs(prefix + ", when struck " + std::to_string(i) + " target y");
        oracle::Compare(ctx, o.targetY, u.targetY);
    }
    cmp("damage reduction count", original.drCount, ours.drCount);
    for (int i = 0; i < 4; ++i) {
        const DamageReductionObserved& o = original.damageReductions[i];
        const DamageReductionObserved& u = ours.damageReductions[i];
        ctx.SetInputs(prefix + ", damage reduction " + std::to_string(i) + " amount");
        oracle::Compare(ctx, o.amount, u.amount);
        ctx.SetInputs(prefix + ", damage reduction " + std::to_string(i) + " enchantment");
        oracle::Compare(ctx, o.enchantment, u.enchantment);
        ctx.SetInputs(prefix + ", damage reduction " + std::to_string(i) + " type count");
        oracle::Compare(ctx, o.typeCount, u.typeCount);
        for (int t = 0; t < 8; ++t) {
            ctx.SetInputs(prefix + ", damage reduction " + std::to_string(i) + " type " + std::to_string(t));
            oracle::Compare(ctx, o.types[t], u.types[t]);
        }
    }
    cmp("regenerated count", original.regeneratedCount, ours.regeneratedCount);
    cmp("persistant count", original.persistantCount, ours.persistantCount);
    for (int i = 0; i < 4; ++i) {
        const PersistantObserved& o = original.persistant[i];
        const PersistantObserved& u = ours.persistant[i];
        const std::string at = prefix + ", persistant " + std::to_string(i) + " ";
        cmp((at + "source id").c_str(), o.sourceID, u.sourceID);
        cmp((at + "field_18").c_str(), o.field_18, u.field_18);
        cmp((at + "field_1C").c_str(), o.field_1C, u.field_1C);
        cmp((at + "field_20").c_str(), o.field_20, u.field_20);
        cmp((at + "field_24").c_str(), o.field_24, u.field_24);
        cmp((at + "field_28").c_str(), o.field_28, u.field_28);
        if (persistantKind != 4) {
            cmpText((at + "field_29").c_str(), o.field_29Text, u.field_29Text);
        }
        if (persistantKind == 4) {
            cmp((at + "field_34").c_str(), o.field_34, u.field_34);
            cmp((at + "field_38").c_str(), o.field_38, u.field_38);
            continue;
        }
        cmpText((at + "res").c_str(), o.res, u.res);
        if (persistantKind == 1 || persistantKind == 3) {
            cmp((at + "field_54").c_str(), o.field_54, u.field_54);
            cmp((at + "set count").c_str(), o.setCount, u.setCount);
            for (int v = 0; v < 8; ++v) {
                cmp((at + "set value " + std::to_string(v)).c_str(), o.setValues[v], u.setValues[v]);
            }
        }
    }
    cmp("color range count", original.colorRangeCount, ours.colorRangeCount);
    cmp("color effect count", original.colorEffectCount, ours.colorEffectCount);
    cmp("portrait icon count", original.portraitCount, ours.portraitCount);
    for (int i = 0; i < 16; ++i) {
        ctx.SetInputs(prefix + ", portrait icon " + std::to_string(i));
        oracle::Compare(ctx, original.portraitIcons[i], ours.portraitIcons[i]);
    }
    cmp("field_9D15", original.field9D15, ours.field9D15);
    cmp("sequence", original.sequence, ours.sequence);
    cmp("has color effects", original.hasColorEffects, ours.hasColorEffects);
    cmp("has color range effects", original.hasColorRangeEffects, ours.hasColorRangeEffects);
    cmp("timed list count", original.timedCount, ours.timedCount);
    for (int i = 0; i < 8; ++i) {
        ctx.SetInputs(prefix + ", timed effect " + std::to_string(i));
        oracle::Compare(ctx, original.timedIDs[i], ours.timedIDs[i]);
    }
    cmp("added count", original.addedCount, ours.addedCount);
    for (int i = 0; i < 8; ++i) {
        const QueuedEffectObserved& o = original.added[i];
        const QueuedEffectObserved& u = ours.added[i];
        const std::string at = prefix + ", added " + std::to_string(i) + " ";
        cmp((at + "list").c_str(), original.addedList[i], ours.addedList[i]);
        cmp((at + "no save").c_str(), original.addedNoSave[i], ours.addedNoSave[i]);
        cmp((at + "immediate").c_str(), original.addedImmediate[i], ours.addedImmediate[i]);
        cmp((at + "effect id").c_str(), o.effectID, u.effectID);
        cmp((at + "target type").c_str(), o.targetType, u.targetType);
        cmp((at + "spell level").c_str(), o.spellLevel, u.spellLevel);
        cmp((at + "amount").c_str(), o.effectAmount, u.effectAmount);
        cmp((at + "dw flags").c_str(), o.dwFlags, u.dwFlags);
        cmp((at + "duration type").c_str(), o.durationType, u.durationType);
        cmp((at + "duration").c_str(), o.duration, u.duration);
        cmp((at + "num dice").c_str(), o.numDice, u.numDice);
        cmp((at + "dice size").c_str(), o.diceSize, u.diceSize);
        cmp((at + "saving throw").c_str(), o.savingThrow, u.savingThrow);
        cmp((at + "save mod").c_str(), o.saveMod, u.saveMod);
        cmp((at + "special").c_str(), o.special, u.special);
        cmp((at + "caster level").c_str(), o.casterLevel, u.casterLevel);
        cmp((at + "secondary type").c_str(), o.secondaryType, u.secondaryType);
        cmp((at + "source id").c_str(), o.sourceID, u.sourceID);
        cmp((at + "target x").c_str(), o.targetX, u.targetX);
        cmp((at + "target y").c_str(), o.targetY, u.targetY);
        if (compareAddedRes) {
            cmpText((at + "res").c_str(), ResRefText(o.res), ResRefText(u.res));
        }
        cmpText((at + "source res").c_str(), ResRefText(o.sourceRes), ResRefText(u.sourceRes));
    }
    cmp("color effect calls", original.colorEffectCalls, ours.colorEffectCalls);
    for (int i = 0; i < 8; ++i) {
        for (int arg = 0; arg < 4; ++arg) {
            ctx.SetInputs(prefix + ", color effect " + std::to_string(i) + " arg " + std::to_string(arg));
            oracle::Compare(ctx, original.colorEffectArgs[i][arg], ours.colorEffectArgs[i][arg]);
        }
    }
    cmp("color range calls", original.colorRangeCalls, ours.colorRangeCalls);
    for (int i = 0; i < 8; ++i) {
        ctx.SetInputs(prefix + ", color range " + std::to_string(i));
        oracle::Compare(ctx, original.colorRangeArgs[i], ours.colorRangeArgs[i]);
    }
}

} // namespace

namespace {

// ---------------------------------------------------------------------------
// The runner

using ApplyEffectFn = uint32_t(__fastcall*)(void* self, void* edx, void* sprite);

// Applies each effect of `effects` in turn to one target sprite and compares
// the sprite, both effects and everything the AddEffect stub recorded.
// `compareEach` compares after every application (for the idempotence arms);
// otherwise only after the last.
template <class T>
void CheckEffectRow(CaseContext& ctx, const std::string& name, const SpriteSeed& target,
    const std::vector<EffectSetup>& effects, bool compareEach, int persistantKind, const SpriteSeed* source,
    bool compareAddedRes = true)
{
    InitFakes();
    OurChitinReset reset;
    ctx.SetInputs(name);

    OurEngine oursEngine = MakeOurEngine(target.gameTime);
    CGameSprite* oursSprite = MakeOurSprite(target);
    if (source != nullptr) {
        CGameSprite* ourSource = MakeOurSprite(*source);
        RegisterOurSource(oursEngine.game, reinterpret_cast<uint8_t*>(ourSource));
    }
    std::vector<T*> oursEffects;
    for (const EffectSetup& setup : effects) {
        oursEffects.push_back(MakeOurEffect<T>(setup));
    }

    uint8_t* originalSprite = nullptr;
    uint8_t* originalGame = nullptr;
    std::vector<uint8_t*> originalEffects;
    ctx.CallOriginal([&] {
        OriginalEngine engine = MakeOriginalEngine(target.gameTime);
        originalGame = engine.game;
        originalSprite = MakeOriginalSprite(target);
        if (source != nullptr) {
            uint8_t* originalSource = MakeOriginalSprite(*source);
            RegisterOriginalSource(engine.game, originalSource);
        }
        for (const EffectSetup& setup : effects) {
            originalEffects.push_back(MakeOriginalEffect(setup));
        }
    });

    for (size_t i = 0; i < effects.size(); ++i) {
        const uint32_t address = effects[i].applyAddress;
        Observed original;
        ctx.CallOriginal([&] {
            ResetRecording();
            original.ret = reinterpret_cast<ApplyEffectFn>(address)(originalEffects[i], nullptr, originalSprite);
            original.done = Get<int32_t>(originalEffects[i] + 0x110);
            original.gameTime = Get<uint32_t>(originalGame + kWorldTimeOffset);
            ObserveOriginalSprite(originalSprite, original);
            ObserveColorCalls(original);
            ObserveOriginalAddedEffects(original);
            ObserveOriginalRegenerated(originalSprite, original, persistantKind);
            // The appended persistant objects' fields (the list holds them).
            if (persistantKind != 0) {
                uint32_t listNode = Get<uint32_t>(originalSprite + kRegeneratedList + kObListHead);
                int index = 0;
                while (listNode != 0 && index < original.persistantCount) {
                    const uint8_t* at = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(listNode));
                    const uint32_t object = Get<uint32_t>(at + kObListNodeData);
                    if (object != 0) {
                        ObserveOriginalPersistant(
                            reinterpret_cast<uint8_t*>(static_cast<uintptr_t>(object)),
                            original.persistant[index], persistantKind);
                        ++index;
                    }
                    listNode = Get<uint32_t>(at);
                }
            }
        });

        ResetRecording();
        Observed ours;
        ours.ret = static_cast<uint32_t>(oursEffects[i]->ApplyEffect(oursSprite));
        ours.done = oursEffects[i]->m_done;
        ours.gameTime = oursEngine.game->GetWorldTimer()->m_gameTime;
        ObserveOurSprite(oursSprite, ours);
        ObserveColorCalls(ours);
        ObserveOurAddedEffects(ours);
        ObserveOurRegenerated(oursSprite, ours, persistantKind);

        if (compareEach || i + 1 == effects.size()) {
            CompareObserved(ctx, name, original, ours, persistantKind, compareAddedRes);
        }
    }
    ctx.CountInputs(1);
}

// ---------------------------------------------------------------------------
// Random fixture helpers

int32_t Pick(uint64_t* state, int32_t lo, int32_t hi)
{
    const uint32_t span = static_cast<uint32_t>(hi - lo + 1);
    return lo + static_cast<int32_t>(oracle::SplitMix64(state) % span);
}

SpriteSeed RandomSprite(uint64_t* state)
{
    SpriteSeed sprite;
    sprite.id = Pick(state, 1, 100000);
    sprite.posX = Pick(state, -1000, 1000);
    sprite.posY = Pick(state, -1000, 1000);
    StatsSeed& stats = sprite.stats;
    stats.generalState = static_cast<uint32_t>(oracle::SplitMix64(state)) & 0x1FFC3FFFu;
    stats.maxHitPoints = static_cast<int16_t>(Pick(state, 0, 500));
    stats.field_6 = static_cast<int16_t>(Pick(state, -10, 20));
    stats.field_8 = static_cast<int16_t>(Pick(state, -10, 20));
    stats.field_A = static_cast<int16_t>(Pick(state, -10, 20));
    stats.field_C = static_cast<int16_t>(Pick(state, -10, 20));
    for (int i = 0; i < 4; ++i) {
        stats.ac[i] = static_cast<int16_t>(Pick(state, -20, 20));
    }
    stats.criticalHitBonus = static_cast<int16_t>(Pick(state, 0, 10));
    stats.thac0 = static_cast<int16_t>(Pick(state, 0, 30));
    stats.numberOfAttacks = static_cast<int16_t>(Pick(state, 0, 5));
    for (int i = 0; i < 3; ++i) {
        stats.saves[i] = static_cast<int16_t>(Pick(state, -10, 20));
    }
    for (int i = 0; i < 11; ++i) {
        // Around the 100 immunity boundary and the SHORT bounds.
        static const int16_t options[] = { 0, 50, 99, 100, 101, -1, 32767, -32768, 25 };
        stats.resists[i] = options[Pick(state, 0, 8)];
    }
    stats.fatigue = static_cast<int16_t>(Pick(state, 0, 100));
    stats.intoxication = static_cast<int16_t>(Pick(state, 0, 100));
    stats.luck = static_cast<int16_t>(Pick(state, -10, 10));
    stats.subRace = static_cast<uint32_t>(oracle::SplitMix64(state));
    stats.classMask = static_cast<uint32_t>(oracle::SplitMix64(state));
    stats.level = static_cast<uint16_t>(Pick(state, 0, 40));
    for (int i = 0; i < 11; ++i) {
        stats.classLevels[i] = static_cast<uint8_t>(Pick(state, 0, 30));
    }
    stats.sex = static_cast<int16_t>(Pick(state, 0, 2));
    for (int i = 0; i < 6; ++i) {
        stats.attributes[i] = static_cast<int16_t>(Pick(state, -5, 30));
    }
    stats.xpValue = static_cast<uint32_t>(oracle::SplitMix64(state));
    stats.xp = static_cast<uint32_t>(oracle::SplitMix64(state));
    stats.gold = static_cast<uint32_t>(oracle::SplitMix64(state));
    stats.moraleBreak = static_cast<uint32_t>(oracle::SplitMix64(state));
    stats.reputation = static_cast<int16_t>(Pick(state, -5, 20));
    stats.damageBonus = static_cast<int16_t>(Pick(state, -5, 10));
    stats.stoneSkins = Pick(state, 0, 12);
    for (int i = 0; i < 10; ++i) {
        stats.damageMods[i] = static_cast<int16_t>(Pick(state, -50, 50));
    }
    stats.field_124 = Pick(state, -5, 5);
    stats.field_128 = Pick(state, -5, 5);
    stats.field_12C = Pick(state, -5, 5);
    stats.field_130 = Pick(state, -5, 5);
    stats.field_134 = Pick(state, -5, 5);
    stats.field_138 = Pick(state, -5, 5);
    stats.mirrorImages = Pick(state, 0, 8);
    for (int i = 0; i < 10; ++i) {
        stats.immunityLevels[i] = static_cast<uint32_t>(oracle::SplitMix64(state) & 1u);
    }
    for (int i = 0; i < 8; ++i) {
        stats.spellStates[i] = static_cast<uint32_t>(oracle::SplitMix64(state));
    }
    stats.visualEffects = static_cast<uint32_t>(oracle::SplitMix64(state));
    for (int i = 0; i < 6; ++i) {
        stats.tempAttributes[i] = static_cast<int16_t>(Pick(state, -5, 25));
    }
    for (int i = 0; i < 6; ++i) {
        stats.bonusAttributes[i] = static_cast<int16_t>(Pick(state, -5, 25));
    }
    stats.bonusDamageBonus = static_cast<int16_t>(Pick(state, -5, 10));
    sprite.aiEnemyAlly = static_cast<uint8_t>(Pick(state, 0, 5));
    sprite.aiGeneral = static_cast<uint8_t>(Pick(state, 0, 255));
    sprite.aiRace = static_cast<uint8_t>(Pick(state, 0, 255));
    sprite.aiSubRace = static_cast<uint8_t>(Pick(state, 0, 255));
    sprite.aiClass = static_cast<uint8_t>(Pick(state, 0, 255));
    sprite.aiSpecific = static_cast<uint8_t>(Pick(state, 0, 255));
    sprite.aiGender = static_cast<uint8_t>(Pick(state, 0, 2));
    sprite.aiAlignment = static_cast<uint8_t>(Pick(state, 0, 9));
    sprite.aiClassMask = static_cast<uint32_t>(oracle::SplitMix64(state));
    sprite.baseFlags = static_cast<uint32_t>(oracle::SplitMix64(state));
    sprite.baseGeneralState = static_cast<uint32_t>(oracle::SplitMix64(state) & 0x1FFC3FFFu);
    sprite.baseHitPoints = static_cast<int16_t>(Pick(state, 0, 200));
    sprite.characterLevel = static_cast<uint8_t>(Pick(state, 0, 30));
    for (int i = 0; i < 11; ++i) {
        sprite.baseClassLevels[i] = static_cast<uint8_t>(Pick(state, 0, 30));
    }
    static const uint16_t animationIDs[] = { 0x6000, 0x7200, 0xE308, 0xE708, 0xE218,
        0xF308, 0xE138, 0xEC1D, 0xE308, 0x9000, 0x0 };
    sprite.animationID = animationIDs[Pick(state, 0, 10)];
    static const int16_t sequences[] = { CGameSprite::SEQ_SLEEP, CGameSprite::SEQ_DIE,
        CGameSprite::SEQ_TWITCH };
    sprite.sequence = sequences[Pick(state, 0, 2)];
    sprite.field9D15 = static_cast<uint8_t>(Pick(state, 0, 1));
    sprite.hasColorEffects = static_cast<uint32_t>(Pick(state, 0, 1));
    sprite.hasColorRangeEffects = static_cast<uint32_t>(Pick(state, 0, 1));
    return sprite;
}

// ---------------------------------------------------------------------------
// 0x5644D0 IcewindCGameEffectImmunityToEffectAndResource::ApplyEffect (261)

void Opcode261(CaseContext& ctx)
{
    constexpr uint32_t kAddress = 0x5644D0;
    auto run = [&](const std::string& name, const std::vector<uint32_t>& flags) {
        std::vector<EffectSetup> effects;
        for (uint32_t flag : flags) {
            EffectSetup setup;
            setup.effectID = 261;
            setup.dwFlags = flag;
            setup.secondaryType = 0;
            setup.applyAddress = kAddress;
            effects.push_back(setup);
        }
        SpriteSeed target;
        CheckEffectRow<IcewindCGameEffectImmunityToEffectAndResource>(ctx, name, target, effects, true, 0, nullptr);
    };
    for (uint32_t flag : { 0u, 1u, 2u, 3u, 4u, 5u, 6u, 7u, 0xFFu, 0x100u, 0x7FFFFFFFu,
             0xFFFFFFFFu, 0x80000000u, 0x80000001u }) {
        run("flag " + std::to_string(flag), { flag });
        // A second call with the same opcode must not grow the set.
        run("flag " + std::to_string(flag) + " twice", { flag, flag });
    }
    // An ascending run: the set's order is compared element by element.
    run("ascending 1..5", { 1, 2, 3, 4, 5 });
    run("descending 5..1", { 5, 4, 3, 2, 1 });

    const long long iterations = ctx.iterations > 80 ? 80 : ctx.iterations;
    uint64_t state = ctx.seed ^ 0x5644D0ull;
    for (long long n = 0; n < iterations; ++n) {
        const uint32_t flag = static_cast<uint32_t>(Pick(&state, 0, 300));
        std::vector<uint32_t> flags;
        const int repeats = static_cast<int>(Pick(&state, 1, 3));
        for (int r = 0; r < repeats; ++r) {
            flags.push_back(flag);
        }
        run("random flag " + std::to_string(flag) + " x" + std::to_string(repeats), flags);
    }
}

// ---------------------------------------------------------------------------
// 0x567450 IcewindCGameEffectHopelessness::ApplyEffect

void Hopelessness(CaseContext& ctx)
{
    constexpr uint32_t kAddress = 0x567450;
    auto run = [&](const std::string& name, uint32_t generalState, uint32_t spellStateBits,
                   uint8_t field9D15, int calls) {
        SpriteSeed target;
        target.stats.generalState = generalState;
        target.stats.spellStates[0] = spellStateBits;
        target.field9D15 = field9D15;
        std::vector<EffectSetup> effects;
        for (int i = 0; i < calls; ++i) {
            EffectSetup setup;
            setup.effectID = 0;
            setup.dwFlags = 0;
            setup.secondaryType = 0;
            setup.done = 1; // the row clears it on the write arm
            setup.applyAddress = kAddress;
            effects.push_back(setup);
        }
        CheckEffectRow<IcewindCGameEffectHopelessness>(ctx, name, target, effects, true, 0, nullptr);
    };
    // The spell state the row sets is bit 0 (SPLSTATE_HOPELESSNESS).
    run("clear state", 0, 0, 0, 1);
    run("state already set", 0, 1u, 0, 1);
    run("general state seeded, clear", 0xDEADBEEFu, 0, 0, 1);
    run("field_9D15 already 1", 0, 0, 1, 1);
    run("twice", 0, 0, 0, 2);

    const long long iterations = ctx.iterations > 80 ? 80 : ctx.iterations;
    uint64_t state = ctx.seed ^ 0x567450ull;
    for (long long n = 0; n < iterations; ++n) {
        SpriteSeed target = RandomSprite(&state);
        std::vector<EffectSetup> effects;
        const int calls = static_cast<int>(Pick(&state, 1, 2));
        for (int i = 0; i < calls; ++i) {
            EffectSetup setup;
            setup.effectID = 0;
            setup.secondaryType = 0;
            setup.applyAddress = kAddress;
            effects.push_back(setup);
        }
        CheckEffectRow<IcewindCGameEffectHopelessness>(ctx, "random " + std::to_string(n), target, effects, true, 0, nullptr);
    }
}

// ---------------------------------------------------------------------------
// 0x568930 IcewindCGameEffectArmorOfFaith::ApplyEffect

void ArmorOfFaith(CaseContext& ctx)
{
    constexpr uint32_t kAddress = 0x568930;
    auto run = [&](const std::string& name, uint32_t spellStateBits, const int16_t resist[8]) {
        SpriteSeed target;
        target.stats.spellStates[0] = spellStateBits;
        static const int resistIndex[8] = { 0, 1, 2, 3, 4, 5, 6, 7 };
        for (int i = 0; i < 8; ++i) {
            target.stats.resists[resistIndex[i]] = resist[i];
        }
        std::vector<EffectSetup> effects;
        for (int call = 0; call < 2; ++call) {
            EffectSetup setup;
            setup.effectID = 0;
            setup.secondaryType = 0;
            setup.done = 1; // the row clears it on the write arm
            setup.applyAddress = kAddress;
            effects.push_back(setup);
        }
        CheckEffectRow<IcewindCGameEffectArmorOfFaith>(ctx, name, target, effects, true, 0, nullptr);
    };
    const int16_t zero[8] = {};
    run("states clear", 0, zero);
    run("state already set", 1u << 2, zero);
    const int16_t bounds[8] = { 32767, 32766, -32768, -1, 0, 100, 32767, 32767 };
    run("SHORT bounds", 0, bounds);

    const long long iterations = ctx.iterations > 80 ? 80 : ctx.iterations;
    uint64_t state = ctx.seed ^ 0x568930ull;
    for (long long n = 0; n < iterations; ++n) {
        SpriteSeed target = RandomSprite(&state);
        std::vector<EffectSetup> effects;
        for (int i = 0; i < 2; ++i) {
            EffectSetup setup;
            setup.effectID = 0;
            setup.secondaryType = 0;
            setup.done = 1; // the row clears it on the write arm
            setup.applyAddress = kAddress;
            effects.push_back(setup);
        }
        CheckEffectRow<IcewindCGameEffectArmorOfFaith>(ctx, "random " + std::to_string(n), target, effects, true, 0, nullptr);
    }
}

// ---------------------------------------------------------------------------
// 0x568A00 IcewindCGameEffectNausea::ApplyEffect

void Nausea(CaseContext& ctx)
{
    constexpr uint32_t kAddress = 0x568A00;
    auto run = [&](const std::string& name, uint32_t flags, uint32_t generalState, uint32_t spellStateBits,
                   int16_t sequence) {
        SpriteSeed target;
        target.stats.generalState = generalState;
        target.stats.spellStates[0] = spellStateBits;
        target.sequence = sequence;
        EffectSetup setup;
        setup.effectID = 0;
        setup.dwFlags = flags;
        setup.secondaryType = 0;
        setup.applyAddress = kAddress;
        CheckEffectRow<IcewindCGameEffectNausea>(ctx, name, target, { setup }, false, 0, nullptr);
    };
    const int16_t sequences[] = { CGameSprite::SEQ_SLEEP, CGameSprite::SEQ_DIE, CGameSprite::SEQ_TWITCH };
    for (uint32_t flags : { 0u, 1u }) {
        for (int16_t sequence : sequences) {
            run("flags " + std::to_string(flags) + " seq " + std::to_string(sequence), flags, 0, 0, sequence);
            run("flags " + std::to_string(flags) + " general state seeded", flags, 0xDEADBEEFu, 0, sequence);
        }
    }
    run("flags 0 state 36 set", 0, 0, 1u << 4, CGameSprite::SEQ_SLEEP);

    const long long iterations = ctx.iterations > 80 ? 80 : ctx.iterations;
    uint64_t state = ctx.seed ^ 0x568A00ull;
    for (long long n = 0; n < iterations; ++n) {
        SpriteSeed target = RandomSprite(&state);
        EffectSetup setup;
        setup.effectID = 0;
        setup.dwFlags = static_cast<uint32_t>(Pick(&state, 0, 1));
        setup.secondaryType = 0;
        setup.applyAddress = kAddress;
        CheckEffectRow<IcewindCGameEffectNausea>(ctx, "random " + std::to_string(n), target, { setup }, false, 0, nullptr);
    }
}

// ---------------------------------------------------------------------------
// 0x569090 IcewindCGameEffectDeathWard::ApplyEffect (opcode 407)

void DeathWard(CaseContext& ctx)
{
    constexpr uint32_t kAddress = 0x569090;
    auto run = [&](const std::string& name, uint32_t spellStateBits, uint32_t visualBits,
                   const std::vector<uint32_t>& calls) {
        SpriteSeed target;
        target.stats.spellStates[0] = spellStateBits;
        target.stats.visualEffects = visualBits;
        std::vector<EffectSetup> effects;
        for (size_t i = 0; i < calls.size(); ++i) {
            EffectSetup setup;
            setup.effectID = 0;
            setup.secondaryType = 0;
            setup.done = 1; // the row clears it on the write arm
            setup.applyAddress = kAddress;
            effects.push_back(setup);
        }
        CheckEffectRow<IcewindCGameEffectDeathWard>(ctx, name, target, effects, true, 0, nullptr);
    };
    run("state clear", 0, 0, { 0 });
    run("state clear twice", 0, 0, { 0, 0 });
    run("state already set (bit 8)", 1u << 8, 0xFFFFFFFFu, { 0 });
    run("state set twice", 1u << 8, 0, { 0, 0 });
    run("visual effects seeded", 0, 0x00000080u, { 0 });

    const long long iterations = ctx.iterations > 80 ? 80 : ctx.iterations;
    uint64_t state = ctx.seed ^ 0x569090ull;
    for (long long n = 0; n < iterations; ++n) {
        SpriteSeed target = RandomSprite(&state);
        std::vector<EffectSetup> effects;
        const int count = static_cast<int>(Pick(&state, 1, 2));
        for (int i = 0; i < count; ++i) {
            EffectSetup setup;
            setup.effectID = 0;
            setup.secondaryType = 0;
            setup.done = 1; // the row clears it on the write arm
            setup.applyAddress = kAddress;
            effects.push_back(setup);
        }
        CheckEffectRow<IcewindCGameEffectDeathWard>(ctx, "random " + std::to_string(n), target, effects, true, 0, nullptr);
    }
}

// ---------------------------------------------------------------------------
// 0x5692D0 IcewindCGameEffectVisualEffect::ApplyEffect (opcode 413)

void VisualEffect(CaseContext& ctx)
{
    constexpr uint32_t kAddress = 0x5692D0;
    auto run = [&](const std::string& name, uint32_t flags, uint32_t visualBits) {
        SpriteSeed target;
        target.stats.visualEffects = visualBits;
        EffectSetup setup;
        setup.effectID = 0;
        setup.dwFlags = flags;
        setup.secondaryType = 0;
        setup.applyAddress = kAddress;
        CheckEffectRow<IcewindCGameEffectVisualEffect>(ctx, name, target, { setup }, false, 0, nullptr);
    };
    for (uint32_t bit = 0; bit < 32; ++bit) {
        run("bit " + std::to_string(bit), bit, 0);
        run("bit " + std::to_string(bit) + " seeded", bit, 0xFFFFFFFFu);
    }
    // The three alias pairs set their second bit too.
    for (uint32_t alias : { 18u, 20u, 22u }) {
        run("alias " + std::to_string(alias), alias, 0);
    }
}

// ---------------------------------------------------------------------------
// 0x569A30 IcewindCGameEffectBleedingWounds::ApplyEffect (opcode 416)
//
// The row builds a CPersistantEffect84C420 whose period is the row's own
// 105/15/15*amount. The persistant base ctor divides by that period, so a
// zero period (flag 2 with amount 0) is a division by zero in the original
// too and is excluded. The clock is seeded ahead of m_special as it is in a
// game (the stamped special is at most the current time); the base ctor
// divides signed, ours unsigned, and the two differ only for a negative
// delta, which a game cannot produce.

void BleedingWounds(CaseContext& ctx)
{
    constexpr uint32_t kAddress = 0x569A30;
    auto run = [&](const std::string& name, const EffectSetup& setup, int calls, uint32_t generalState) {
        SpriteSeed target;
        target.stats.generalState = generalState;
        target.gameTime = 1000000;
        std::vector<EffectSetup> effects;
        for (int i = 0; i < calls; ++i) {
            EffectSetup copySetup = setup;
            copySetup.applyAddress = kAddress;
            copySetup.secondaryType = 0;
            effects.push_back(copySetup);
        }
        CheckEffectRow<IcewindCGameEffectBleedingWounds>(ctx, name, target, effects, false, 4, nullptr);
    };
    // Flags 0 and 1 have a fixed period; flag 2's is 15*amount, so amount 0
    // divides by zero in both implementations and stays out.
    for (uint32_t flags : { 0u, 1u, 2u }) {
        for (int32_t amount : { 0, 1, 5, 7, -1, -5 }) {
            if (flags == 2 && amount <= 0) {
                continue;
            }
            for (uint32_t durationType : { 1u, 4u }) {
                EffectSetup setup;
                setup.effectID = 0;
                setup.dwFlags = flags;
                setup.effectAmount = amount;
                setup.durationType = durationType;
                setup.duration = 600;
                setup.special = 42;
                setup.sourceID = -1;
                setup.res = "SPWI123";
                setup.sourceRes = "SPIN110";
                run("flags " + std::to_string(flags) + " amount " + std::to_string(amount) + " duration type "
                        + std::to_string(durationType),
                    setup, 1, 0);
            }
        }
    }
    // The delta == 0 and delta == 1 arms of the persistant ctor.
    for (uint32_t special : { 1000000u, 999999u, 0u }) {
        EffectSetup setup;
        setup.effectID = 0;
        setup.dwFlags = 0;
        setup.effectAmount = 3;
        setup.durationType = 4;
        setup.duration = 600;
        setup.special = special;
        run("special " + std::to_string(special), setup, 1, 0);
    }
    {
        EffectSetup setup;
        setup.effectID = 0;
        setup.dwFlags = 0;
        setup.effectAmount = 3;
        setup.durationType = 4;
        setup.duration = 600;
        setup.special = 42;
        run("two entries", setup, 2, 0);
        run("general state seeded", setup, 1, 0xDEADBEEFu);
        run("special 999999 twice", setup, 2, 0);
    }

    const long long iterations = ctx.iterations > 100 ? 100 : ctx.iterations;
    uint64_t state = ctx.seed ^ 0x569A30ull;
    for (long long n = 0; n < iterations; ++n) {
        SpriteSeed target = RandomSprite(&state);
        target.gameTime = 1000000;
        int32_t amount = Pick(&state, -60, 120);
        const uint32_t flags = static_cast<uint32_t>(Pick(&state, 0, 2));
        if (flags == 2 && amount <= 0) {
            amount = 1;
        }
        EffectSetup setup;
        setup.effectID = 0;
        setup.dwFlags = flags;
        setup.effectAmount = amount;
        setup.durationType = Pick(&state, 0, 1) == 0 ? 1u : 4u;
        setup.duration = Pick(&state, -600, 600);
        setup.special = static_cast<uint32_t>(Pick(&state, 0, 999999));
        setup.res = "SPWI123";
        setup.sourceRes = "SPIN110";
        setup.applyAddress = kAddress;
        setup.secondaryType = 0;
        CheckEffectRow<IcewindCGameEffectBleedingWounds>(ctx, "random " + std::to_string(n), target, { setup }, false, 4, nullptr);
    }
}

// ---------------------------------------------------------------------------
// 0x56A5A0 IcewindCGameEffectWhenStruck::ApplyEffect (opcode 429)

void WhenStruck(CaseContext& ctx)
{
    constexpr uint32_t kAddress = 0x56A5A0;
    auto run = [&](const std::string& name, const EffectSetup& setup, int calls) {
        SpriteSeed target;
        std::vector<EffectSetup> effects;
        for (int i = 0; i < calls; ++i) {
            EffectSetup copySetup = setup;
            copySetup.applyAddress = kAddress;
            effects.push_back(copySetup);
        }
        CheckEffectRow<IcewindCGameEffectWhenStruck>(ctx, name, target, effects, false, 0, nullptr);
    };
    for (int32_t caster : { 0, 1, 255, 256, -1 }) {
        for (int32_t x : { 0, -1, -12345, 32767 }) {
            EffectSetup setup;
            setup.effectID = 0;
            setup.sourceRes = "SPIN110";
            setup.res = "SPWI302";
            setup.casterLevel = static_cast<uint32_t>(caster);
            setup.targetX = x;
            setup.targetY = -x;
            run("caster " + std::to_string(caster) + " target " + std::to_string(x), setup, 1);
        }
    }
    {
        EffectSetup setup;
        setup.effectID = 0;
        setup.sourceRes = "SPIN110";
        setup.res = "SPWI302";
        setup.casterLevel = 7;
        setup.targetX = 100;
        setup.targetY = -200;
        run("two entries", setup, 2);
    }

    const long long iterations = ctx.iterations > 80 ? 80 : ctx.iterations;
    uint64_t state = ctx.seed ^ 0x56A5A0ull;
    for (long long n = 0; n < iterations; ++n) {
        EffectSetup setup;
        setup.effectID = 0;
        static const char* const resrefs[] = { "", "SPIN110", "SPWI302", "ABCDEFGH" };
        setup.sourceRes = resrefs[Pick(&state, 0, 3)];
        setup.res = resrefs[Pick(&state, 0, 3)];
        setup.casterLevel = static_cast<uint32_t>(Pick(&state, 0, 300));
        setup.targetX = Pick(&state, -30000, 30000);
        setup.targetY = Pick(&state, -30000, 30000);
        setup.applyAddress = kAddress;
        run("random " + std::to_string(n), setup, static_cast<int>(Pick(&state, 1, 2)));
    }
}

// ---------------------------------------------------------------------------
// 0x56AC20 IcewindCGameEffectPersistantEffect::ApplyEffect (opcode 434)
//
// The CPersistantEffect84C4C4 period is 15*amount; amount 0 is a division by
// zero in the original persistant base ctor (0x4C18F9) as well, so the case
// stays on amount >= 1. The clock is seeded ahead of m_special.

void PersistantEffect(CaseContext& ctx)
{
    constexpr uint32_t kAddress = 0x56AC20;
    auto run = [&](const std::string& name, const EffectSetup& setup, int calls,
                   uint32_t gameTime = 1000000) {
        SpriteSeed target;
        target.gameTime = gameTime;
        std::vector<EffectSetup> effects;
        for (int i = 0; i < calls; ++i) {
            EffectSetup copySetup = setup;
            copySetup.applyAddress = kAddress;
            copySetup.secondaryType = 0;
            effects.push_back(copySetup);
        }
        CheckEffectRow<IcewindCGameEffectPersistantEffect>(ctx, name, target, effects, false, 2, nullptr);
    };
    for (uint32_t durationType : { 1u, 4u }) {
        for (int32_t amount : { 1, 2, 7, 100 }) {
            EffectSetup setup;
            setup.effectID = 0;
            setup.res = "SPWI123";
            setup.sourceRes = "SPIN110";
            setup.effectAmount = amount;
            setup.special = 42;
            setup.durationType = durationType;
            setup.duration = 600;
            setup.sourceID = 77;
            run("duration type " + std::to_string(durationType) + " amount " + std::to_string(amount), setup, 1);
        }
    }
    for (uint32_t special : { 0u, 999999u, 1000000u }) {
        EffectSetup setup;
        setup.effectID = 0;
        setup.res = "SPWI123";
        setup.sourceRes = "SPIN110";
        setup.effectAmount = 2;
        setup.special = special;
        setup.durationType = 4;
        setup.duration = 600;
        setup.sourceID = 77;
        run("special " + std::to_string(special), setup, 1);
    }
    {
        EffectSetup setup;
        setup.effectID = 0;
        setup.res = "SPWI123";
        setup.sourceRes = "SPIN110";
        setup.effectAmount = 2;
        setup.special = 3;
        setup.durationType = 4;
        setup.duration = 600;
        setup.sourceID = 77;
        run("two entries", setup, 2);
        setup.secondaryType = 1; // stamps m_special with the world clock
        run("secondary type stamps the special", setup, 1);
    }
    // The constructor's division (0x4C18A0) is signed: with the clock behind
    // the effect's m_special stamp the delta is negative. Period 105 (15 * 7),
    // special 42, clock 0: the exe stores field_20 147, an unsigned division
    // 101.
    {
        EffectSetup setup;
        setup.effectID = 0;
        setup.res = "SPWI123";
        setup.sourceRes = "SPIN110";
        setup.effectAmount = 7;
        setup.special = 42;
        setup.durationType = 4;
        setup.duration = 600;
        setup.sourceID = 77;
        run("clock behind the special (0x4C18A0 signed division)", setup, 1, 0);
    }

    const long long iterations = ctx.iterations > 80 ? 80 : ctx.iterations;
    uint64_t state = ctx.seed ^ 0x56AC20ull;
    for (long long n = 0; n < iterations; ++n) {
        EffectSetup setup;
        setup.effectID = 0;
        setup.res = "SPWI123";
        setup.sourceRes = "SPIN110";
        setup.effectAmount = Pick(&state, 1, 40);
        setup.special = static_cast<uint32_t>(Pick(&state, 0, 999999));
        setup.durationType = Pick(&state, 0, 1) == 0 ? 1u : 4u;
        setup.duration = Pick(&state, -600, 600);
        setup.sourceID = Pick(&state, -2, 100);
        setup.applyAddress = kAddress;
        run("random " + std::to_string(n), setup, static_cast<int>(Pick(&state, 1, 2)));
    }
}

// ---------------------------------------------------------------------------
// 0x4C18A0 CPersistantEffect84C4A4::CPersistantEffect84C4A4 (the base ctor the
// persistant-effect family and the effect bodies chain to)

using PersistantCtorFn = void(__fastcall*)(void* self, void* edx, int period, int special,
    int duration);

void PersistantEffectCtor(CaseContext& ctx)
{
    auto run = [&](const std::string& name, uint32_t gameTime, int period, int special,
                   int duration) {
        ctx.SetInputs(name);
        OurChitinReset reset;
        MakeOurEngine(gameTime);
        // The base class is abstract (ApplyEffect is pure), so build through
        // the cheapest concrete subclass; its own field is a resref string
        // and the ctor under test is the base ctor it chains to.
        auto* ours = new CPersistantEffect84C4C4("", period, special, duration);

        uint8_t* original = nullptr;
        ctx.CallOriginal([&] {
            MakeOriginalEngine(gameTime);
            original = OriginalBlock(0x40);
            // __thiscall: `this` in ecx and three int arguments on the stack
            // (`ret 0xc`), called through a __fastcall pointer whose edx is
            // unused.
            reinterpret_cast<PersistantCtorFn>(static_cast<uintptr_t>(0x4C18A0))(
                original, nullptr, period, special, duration);
        });

        const auto cmp = [&](const std::string& field, auto originalValue, auto oursValue) {
            ctx.SetInputs(name + " " + field);
            oracle::Compare(ctx, originalValue, oursValue);
        };
        cmp("m_done", Get<int32_t>(original + 0x04), static_cast<int32_t>(ours->m_done));
        cmp("m_deleted", Get<int32_t>(original + 0x08), static_cast<int32_t>(ours->m_deleted));
        cmp("m_numDamage", Get<int16_t>(original + 0x0C),
            static_cast<int16_t>(ours->m_numDamage));
        cmp("m_persistantType", Get<int16_t>(original + 0x0E),
            static_cast<int16_t>(ours->m_persistantType));
        cmp("m_sourceID", Get<int32_t>(original + 0x10),
            static_cast<int32_t>(ours->m_sourceID));
        cmp("m_counter", Get<int32_t>(original + 0x14), static_cast<int32_t>(ours->m_counter));
        cmp("field_18", Get<int32_t>(original + 0x18), ours->field_18);
        cmp("field_1C", Get<int32_t>(original + 0x1C), ours->field_1C);
        cmp("field_20", Get<int32_t>(original + 0x20), ours->field_20);
        cmp("field_24", Get<int32_t>(original + 0x24), ours->field_24);
        cmp("field_28", Get<uint8_t>(original + 0x28), ours->field_28);
        ctx.CountInputs(1);
    };

    // The finding's probe input: the clock is behind the effect's m_special
    // stamp, so the delta is negative and the exe's signed division differs
    // from the unsigned one (field_20 147, not 101).
    run("probe: clock 0, special 42, period 105", 0, 105, 42, 600);
    run("probe: duration 0", 0, 105, 42, 0);

    // The delta values either side of the ctor's `delta == 0` and
    // `delta == 1` arms, and around whole periods.
    run("clock 0, special 0", 0, 105, 0, 600); // delta 0
    run("clock 0, special 1", 0, 105, 1, 600); // delta -1
    run("clock 0, special 2", 0, 105, 2, 600); // delta -2
    run("clock 0, special 104", 0, 105, 104, 600); // -1 < quotient < 0
    run("clock 0, special 105", 0, 105, 105, 600); // delta = -period
    run("clock 0, special 106", 0, 105, 106, 600); // just past -period
    run("clock 0, special 210", 0, 105, 210, 600); // delta = -2 periods
    run("clock 0, special 211", 0, 105, 211, 600);
    run("clock 0, special 1000000", 0, 105, 1000000, 600);
    // The clock-equals-stamp arms (delta 0 and 1).
    run("clock 1000000, special 1000000", 1000000, 105, 1000000, 600);
    run("clock 1000000, special 999999", 1000000, 105, 999999, 600);
    // Positive deltas, where a signed and an unsigned division agree: the
    // arms still pin the arithmetic.
    run("clock 1000000, special 1", 1000000, 105, 1, 600);
    run("clock 1000000, special 0", 1000000, 105, 0, 600);
    // The period is 15 * m_effectAmount in the effect bodies, negative for a
    // negative amount.
    run("negative period, positive delta", 1000000, -105, 999000, 600);
    run("negative period, zero delta", 42, -105, 42, 600);
    run("negative period, negative delta", 0, -105, 42, 600);
    run("period -1, positive delta", 1000000, -1, 999000, 600);
    // Small periods, where truncating the quotient moves field_20 the most.
    for (int period : { 1, 2, 3, 7, 15, 105, 600 }) {
        for (int special : { 0, 1, 2, 3, 42, 100 }) {
            run("period " + std::to_string(period) + ", clock 0, special "
                    + std::to_string(special),
                0, period, special, 60);
        }
    }
    // A clock past 2^31: the exe subtracts with `sub` and reads the delta as
    // signed, so these are large negative deltas.
    run("clock 0xF0000000, special 42", 0xF0000000u, 105, 42, 600);
    run("clock 0xFFFFFFFF, special 0", 0xFFFFFFFFu, 105, 0, 600);

    // Random inputs over the reachable shape: both signs of the delta, both
    // signs of the period, and magnitudes that cannot overflow the int
    // multiplication.
    const long long iterations = ctx.iterations > 200 ? 200 : ctx.iterations;
    uint64_t state = ctx.seed ^ 0x4C18A0ull;
    for (long long n = 0; n < iterations; ++n) {
        const int period = static_cast<int>(Pick(&state, 1, 200))
            * (Pick(&state, 0, 1) == 0 ? 1 : -1);
        const int special = Pick(&state, -1000000, 1000000);
        const uint32_t gameTime = static_cast<uint32_t>(Pick(&state, -1000000, 1000000));
        run("random " + std::to_string(n), gameTime, period, special,
            Pick(&state, 0, 600));
    }
}

// ---------------------------------------------------------------------------
// 0x56ADC0 IcewindCGameEffectDamageReduction::ApplyEffect (opcode 436)

void DamageReduction(CaseContext& ctx)
{
    constexpr uint32_t kAddress = 0x56ADC0;
    auto run = [&](const std::string& name, uint32_t flags, int calls) {
        SpriteSeed target;
        std::vector<EffectSetup> effects;
        for (int i = 0; i < calls; ++i) {
            EffectSetup setup;
            setup.effectID = 0;
            setup.dwFlags = flags;
            setup.effectAmount = 0; // the amount arm is the documented M3-8 deviation
            setup.secondaryType = 0;
            setup.applyAddress = kAddress;
            effects.push_back(setup);
        }
        CheckEffectRow<IcewindCGameEffectDamageReduction>(ctx, name, target, effects, false, 0, nullptr);
    };
    for (uint32_t flags = 0; flags <= 7; ++flags) {
        run("flags " + std::to_string(flags), flags, 1);
    }
    for (uint32_t flags : { 0u, 1u, 5u, 6u }) {
        run("flags " + std::to_string(flags) + " twice", flags, 2);
    }
    // The flags are modified in place by the flags-6 fold; pin that too.
    {
        SpriteSeed target;
        std::vector<EffectSetup> effects;
        for (uint32_t flags : { 6u, 6u, 0u, 1u, 2u, 5u, 7u }) {
            EffectSetup setup;
            setup.effectID = 0;
            setup.dwFlags = flags;
            setup.effectAmount = 0;
            setup.secondaryType = 0;
            setup.applyAddress = kAddress;
            effects.push_back(setup);
        }
        CheckEffectRow<IcewindCGameEffectDamageReduction>(ctx, "seven pushes", target, effects, false, 0, nullptr);
    }
}

// ---------------------------------------------------------------------------
// 0x56AF80 IcewindCGameEffectProtectionFromArrows::ApplyEffect (opcode 443)

void ProtectionFromArrows(CaseContext& ctx)
{
    constexpr uint32_t kAddress = 0x56AF80;
    auto run = [&](const std::string& name, uint32_t flags, int calls) {
        SpriteSeed target;
        std::vector<EffectSetup> effects;
        for (int i = 0; i < calls; ++i) {
            EffectSetup setup;
            setup.effectID = 0;
            setup.dwFlags = flags;
            setup.secondaryType = 0;
            setup.applyAddress = kAddress;
            effects.push_back(setup);
        }
        CheckEffectRow<IcewindCGameEffectProtectionFromArrows>(ctx, name, target, effects, false, 0, nullptr);
    };
    for (uint32_t flags : { 0u, 1u, 2u, 5u, 255u, 0xFFFFFFFFu, 0x100u }) {
        run("flags " + std::to_string(flags), flags, 1);
    }
    run("flags 5 twice", 5, 2);

    const long long iterations = ctx.iterations > 60 ? 60 : ctx.iterations;
    uint64_t state = ctx.seed ^ 0x56AF80ull;
    for (long long n = 0; n < iterations; ++n) {
        run("random " + std::to_string(n), static_cast<uint32_t>(oracle::SplitMix64(&state)),
            static_cast<int>(Pick(&state, 1, 3)));
    }
}

// ---------------------------------------------------------------------------
// 0x56B520 IcewindCGameEffectGlobeOfInvulnerability::ApplyEffect

void GlobeOfInvulnerability(CaseContext& ctx)
{
    constexpr uint32_t kAddress = 0x56B520;
    auto run = [&](const std::string& name, uint32_t flags, const uint32_t levels[10],
                   uint32_t spellStateBits, uint32_t visualBits) {
        SpriteSeed target;
        for (int i = 0; i < 10; ++i) {
            target.stats.immunityLevels[i] = levels[i];
        }
        target.stats.spellStates[0] = spellStateBits;
        target.stats.visualEffects = visualBits;
        std::vector<EffectSetup> effects;
        for (int i = 0; i < 2; ++i) {
            EffectSetup setup;
            setup.effectID = 0;
            setup.dwFlags = flags;
            setup.secondaryType = 0;
            setup.applyAddress = kAddress;
            effects.push_back(setup);
        }
        CheckEffectRow<IcewindCGameEffectGlobeOfInvulnerability>(ctx, name, target, effects, true, 0, nullptr);
    };
    uint32_t clear[10] = {};
    uint32_t seeded[10] = { 1, 0, 1, 1, 0, 1, 0, 0, 1, 1 };
    run("flag 0", 0, clear, 0, 0);
    run("flag 1", 1, clear, 0, 0);
    run("flag 0 seeded levels", 0, seeded, 0, 0xFFFFFFFFu);
    run("flag 1 seeded levels", 1, seeded, 0, 0);
    run("flag 0 state set", 0, clear, 1u << 28, 0);
    run("flag 1 state set", 1, clear, 1u << 9, 0);

    const long long iterations = ctx.iterations > 60 ? 60 : ctx.iterations;
    uint64_t state = ctx.seed ^ 0x56B520ull;
    for (long long n = 0; n < iterations; ++n) {
        SpriteSeed target = RandomSprite(&state);
        EffectSetup setup;
        setup.effectID = 0;
        setup.dwFlags = static_cast<uint32_t>(Pick(&state, 0, 1));
        setup.secondaryType = 0;
        setup.applyAddress = kAddress;
        CheckEffectRow<IcewindCGameEffectGlobeOfInvulnerability>(ctx, "random " + std::to_string(n), target,
            { setup, setup }, true, 0, nullptr);
    }
}

} // namespace

namespace {

// ---------------------------------------------------------------------------
// Hand-built original effects for the removal path: the list's RemoveEffect
// deletes the effect through its vtable's scalar deleting destructor.

using OriginalDeleteFn = void(__cdecl*)(void*);
constexpr uintptr_t kOriginalDelete = 0x7FC984;

void* __fastcall DeletingDtorStub(void* self, void*, uint32_t flags)
{
    if ((flags & 1) != 0) {
        reinterpret_cast<OriginalDeleteFn>(kOriginalDelete)(self);
    }
    return self;
}

void* g_removableVtable[0x40];
void* g_ourRemovableVtable[0x40];

// CGameEffect::OnRemove(CGameSprite*): the disease removal arm dispatches it.
void __fastcall OnRemoveStub(void*, void*, void*) { }

void* __fastcall OurDeletingDtorStub(void* self, void*, uint32_t flags)
{
    if ((flags & 1) != 0) {
        ::operator delete(self);
    }
    return self;
}

void InitRemovableVtable()
{
    static bool initialized = false;
    if (initialized) {
        return;
    }
    for (void*& slot : g_removableVtable) {
        slot = reinterpret_cast<void*>(&NeutralStub);
    }
    g_removableVtable[0] = reinterpret_cast<void*>(&DeletingDtorStub);
    g_removableVtable[0x24 / 4] = reinterpret_cast<void*>(&OnRemoveStub);
    for (void*& slot : g_ourRemovableVtable) {
        slot = reinterpret_cast<void*>(&NeutralStub);
    }
    g_ourRemovableVtable[0] = reinterpret_cast<void*>(&OurDeletingDtorStub);
    g_ourRemovableVtable[0x24 / 4] = reinterpret_cast<void*>(&OnRemoveStub);
    initialized = true;
}

// Our side's hand-built effect block (no CGameEffect constructor: its CSound
// needs a live chitin and its destructor would run on the removal path).
CGameEffect* MakeOurPlainEffect(uint32_t effectID, uint32_t dwFlags, int32_t amount)
{
    auto* effect = static_cast<uint8_t*>(::operator new(sizeof(CGameEffect)));
    std::memset(effect, 0, sizeof(CGameEffect));
    Put<uint32_t>(effect, AddressOf(g_ourRemovableVtable));
    Put<uint32_t>(effect + 0x0C, effectID);
    Put<int32_t>(effect + 0x18, amount);
    Put<uint32_t>(effect + 0x1C, dwFlags);
    return reinterpret_cast<CGameEffect*>(effect);
}

uint8_t* MakeOriginalPlainEffect(uint32_t effectID, uint32_t dwFlags, int32_t amount)
{
    uint8_t* effect = OriginalBlock(kEffectSize);
    Put<uint32_t>(effect, AddressOf(g_removableVtable));
    Put<uint32_t>(effect + 0x0C, effectID);
    Put<int32_t>(effect + 0x18, amount);
    Put<uint32_t>(effect + 0x1C, dwFlags);
    return effect;
}

EffectSetup EffectSetupForRow(uint32_t address)
{
    EffectSetup setup;
    setup.effectID = 0;
    setup.secondaryType = 0;
    setup.applyAddress = address;
    return setup;
}

// ---------------------------------------------------------------------------
// 0x564580 IcewindCGameEffectDominate::OnRemove
//
// Only the sprite id and the six-entry Icewind586B70 registry are read: ours
// is the class instance with its std::vector<Entry>; the original gets its
// ctor (0x586B70) on a block, its static pointer 0x8E6400 pointed at it and
// the entries written through the VC6 vector's (allocator byte, _First,
// _Last, _End) header. The entries are 0xA bytes in the exe.

using RegistryCtorFn = void(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kRegistryCtor = 0x586B70;
constexpr uintptr_t kRegistryInstance = 0x8E6400;
constexpr size_t kRegistryEntrySize = 0x0A;

struct RegistrySeed {
    int32_t field0[6] = {};
    int32_t field4[6] = {};
    uint8_t field8[6] = {};
    int32_t spriteId = 0;
};

void DominateOnRemove(CaseContext& ctx)
{
    InitFakes();
    OurChitinReset reset;

    // 0x586F80 (Icewind586B70::Remove): 0x586F92 scans for the first entry
    // whose field_0 matches and stops there, and 0x586FA2 clears that entry
    // only when its field_8 is set. The two-entry shapes below are the ones
    // a clear-every-match port gets wrong; the rest of the inputs cover the
    // agreeing arms.
    auto run = [&](const std::string& name, const RegistrySeed& seed) {
        ctx.SetInputs(name);
        SpriteSeed target;
        target.id = seed.spriteId;
        CGameSprite* oursSprite = MakeOurSprite(target);
        auto* oursRegistry = new Icewind586B70();
        oursRegistry->mEntries.resize(6);
        for (int i = 0; i < 6; ++i) {
            oursRegistry->mEntries[i].field_0 = seed.field0[i];
            oursRegistry->mEntries[i].field_4 = seed.field4[i];
            oursRegistry->mEntries[i].field_8 = seed.field8[i] != 0;
        }
        Icewind586B70::mInstance = oursRegistry;
        auto* oursEffect = MakeOurEffect<IcewindCGameEffectDominate>(EffectSetupForRow(0x564580));

        uint8_t* originalRegistry = nullptr;
        ctx.CallOriginal([&] {
            MakeOriginalEngine(0);
            uint8_t* originalSprite = OriginalBlock(0x100);
            Put<int32_t>(originalSprite + kIdOffset, seed.spriteId);
            originalRegistry = OriginalBlock(0x20);
            reinterpret_cast<RegistryCtorFn>(kRegistryCtor)(originalRegistry, nullptr);
            const uint32_t first = Get<uint32_t>(originalRegistry + 4);
            for (int i = 0; i < 6; ++i) {
                uint8_t* entry = reinterpret_cast<uint8_t*>(static_cast<uintptr_t>(first + i * kRegistryEntrySize));
                Put<int32_t>(entry, seed.field0[i]);
                Put<int32_t>(entry + 4, seed.field4[i]);
                Put<uint8_t>(entry + 8, seed.field8[i]);
            }
            Put<uint32_t>(reinterpret_cast<uint8_t*>(kRegistryInstance), AddressOf(originalRegistry));
            uint8_t* effect = OriginalBlock(kEffectSize);
            reinterpret_cast<ApplyEffectFn>(0x564580)(effect, nullptr, originalSprite);
        });

        oursEffect->OnRemove(oursSprite);
        ctx.CountInputs(1);
        const uint32_t first = Get<uint32_t>(originalRegistry + 4);
        const std::string at = name + ", entry ";
        for (int i = 0; i < 6; ++i) {
            const uint8_t* entry = reinterpret_cast<const uint8_t*>(
                static_cast<uintptr_t>(first + i * kRegistryEntrySize));
            ctx.SetInputs(at + std::to_string(i) + " field_0");
            oracle::Compare(ctx, Get<int32_t>(entry), oursRegistry->mEntries[i].field_0);
            ctx.SetInputs(at + std::to_string(i) + " field_4");
            oracle::Compare(ctx, Get<int32_t>(entry + 4), oursRegistry->mEntries[i].field_4);
            ctx.SetInputs(at + std::to_string(i) + " field_8");
            oracle::Compare(ctx, static_cast<int>(Get<uint8_t>(entry + 8)),
                static_cast<int>(oursRegistry->mEntries[i].field_8));
        }
    };

    // No matching entry: nothing is cleared on either side.
    {
        RegistrySeed seed;
        seed.spriteId = 10;
        for (int i = 0; i < 6; ++i) {
            seed.field0[i] = 100 + i;
            seed.field4[i] = 200 + i;
            seed.field8[i] = 1;
        }
        run("no matching entry", seed);
    }
    // A single match with field_8 set, at each index.
    for (int match = 0; match < 6; ++match) {
        RegistrySeed seed;
        seed.spriteId = 10;
        for (int i = 0; i < 6; ++i) {
            const bool isMatch = i == match;
            seed.field0[i] = isMatch ? 10 : 100 + i;
            seed.field4[i] = isMatch ? 20 : 200 + i;
            seed.field8[i] = 1;
        }
        run("single match at " + std::to_string(match), seed);
    }
    // All six populated, one match with field_8 set.
    {
        RegistrySeed seed;
        seed.spriteId = 10;
        for (int i = 0; i < 6; ++i) {
            seed.field0[i] = i + 1;
            seed.field4[i] = 100 + i;
            seed.field8[i] = static_cast<uint8_t>(i % 2);
        }
        seed.field0[3] = 10;
        seed.field4[3] = 103;
        seed.field8[3] = 1;
        run("all six populated, one matching", seed);
    }
    // Two entries with the same id: the exe clears the first match only
    // (0x586F92 stops scanning there), so the later match is kept. This is
    // the reported failing input: sprite 10 against entries 0 {10,20,1} and
    // 5 {10,25,1} -- the original keeps entry 5 where the clear-every-match
    // port emptied it too.
    {
        RegistrySeed seed;
        seed.spriteId = 10;
        seed.field0[0] = 10;
        seed.field4[0] = 20;
        seed.field8[0] = 1;
        seed.field0[1] = 11;
        seed.field4[1] = 21;
        seed.field8[1] = 1;
        seed.field0[5] = 10;
        seed.field4[5] = 25;
        seed.field8[5] = 1;
        run("two matches, both field_8 set", seed);
    }
    // The first match has field_8 clear and a later entry matches with
    // field_8 set: 0x586FA2 sees the first match's clear field_8 and returns,
    // so the later match is kept untouched.
    {
        RegistrySeed seed;
        seed.spriteId = 10;
        seed.field0[0] = 10;
        seed.field4[0] = 20;
        seed.field8[0] = 0;
        seed.field0[1] = 11;
        seed.field4[1] = 21;
        seed.field8[1] = 1;
        seed.field0[5] = 10;
        seed.field4[5] = 25;
        seed.field8[5] = 1;
        run("first match field_8 clear, later match set", seed);
    }

    uint64_t state = ctx.seed ^ 0x564580ull;
    const long long iterations = ctx.iterations > 80 ? 80 : ctx.iterations;
    for (long long n = 0; n < iterations; ++n) {
        RegistrySeed seed;
        seed.spriteId = Pick(&state, 1, 30);
        const int firstMatch = Pick(&state, -1, 5);
        // Half the draws get a second, distinct matching entry so the
        // first-match rule is exercised in both directions.
        int secondMatch = -1;
        if (firstMatch != -1 && Pick(&state, 0, 1) == 0) {
            secondMatch = (firstMatch + Pick(&state, 1, 5)) % 6;
        }
        for (int i = 0; i < 6; ++i) {
            const bool isMatch = i == firstMatch || i == secondMatch;
            seed.field0[i] = isMatch ? seed.spriteId : seed.spriteId + 1 + Pick(&state, 0, 20);
            seed.field4[i] = Pick(&state, 0, 100);
            seed.field8[i] = static_cast<uint8_t>(Pick(&state, 0, 1));
        }
        run("random " + std::to_string(n), seed);
    }
}

// ---------------------------------------------------------------------------
// The Copy() rows: 0x564D40 (264), 0x564F80 (449), 0x5651A0 (265)
//
// The copy loop dispatches the class Copy() on `this`, so the original's
// object needs the class vtable (Copy at +4). The source share fails with
// m_sourceID -1, taking the no-source done path; the projectile arms need a
// live area and the spell resource.

template <class T>
void CopyRow(CaseContext& ctx, uint32_t address, uint32_t vtable, bool checksDead)
{
    auto run = [&](const std::string& name, const EffectSetup& setup, const SpriteSeed& target) {
        CheckEffectRow<T>(ctx, name, target, { setup }, false, 0, nullptr);
    };
    for (int32_t amount : { 0, 1, 2, 3, 9, -1 }) {
        for (uint32_t generalState : { 0u, 0x800u, 0xDEADBEEFu }) {
            if (!checksDead && generalState != 0) {
                continue;
            }
            SpriteSeed target;
            target.stats.generalState = generalState;
            EffectSetup setup;
            setup.effectAmount = amount;
            setup.duration = 123;
            setup.durationType = 2;
            setup.dwFlags = 0x55;
            setup.casterLevel = 7;
            setup.res = "SPWI123";
            setup.sourceRes = "SPIN110";
            setup.sourceID = -1;
            setup.vtable = vtable;
            setup.applyAddress = address;
            run("amount " + std::to_string(amount) + " general state " + std::to_string(generalState),
                setup, target);
        }
    }
    uint64_t state = ctx.seed ^ address;
    const long long iterations = ctx.iterations > 40 ? 40 : ctx.iterations;
    for (long long n = 0; n < iterations; ++n) {
        SpriteSeed target = RandomSprite(&state);
        if (checksDead && Pick(&state, 0, 1) == 0) {
            target.stats.generalState |= STATE_DEAD;
        }
        EffectSetup setup;
        setup.effectAmount = Pick(&state, 0, 8);
        setup.duration = Pick(&state, -50, 500);
        setup.durationType = static_cast<uint32_t>(Pick(&state, 0, 3));
        setup.dwFlags = static_cast<uint32_t>(Pick(&state, 0, 255));
        setup.casterLevel = static_cast<uint32_t>(Pick(&state, 0, 40));
        setup.res = "SPWI123";
        setup.sourceRes = "SPIN110";
        setup.sourceID = -1;
        setup.vtable = vtable;
        setup.applyAddress = address;
        run("random " + std::to_string(n), setup, target);
    }
}

void StaticCharge(CaseContext& ctx) { CopyRow<IcewindCGameEffectStaticCharge>(ctx, 0x564D40, 0x84B818, true); }
void CallLightning(CaseContext& ctx) { CopyRow<IcewindCGameEffectCallLightning>(ctx, 0x564F80, 0x84B840, false); }
void CloakOfFear(CaseContext& ctx) { CopyRow<IcewindCGameEffectCloakOfFear>(ctx, 0x5651A0, 0x84B868, true); }

// ---------------------------------------------------------------------------
// 0x565CB0 IcewindCGameEffectShroudOfFlame::ApplyEffect (opcode 278)

void ShroudOfFlame(CaseContext& ctx)
{
    constexpr uint32_t kAddress = 0x565CB0;
    auto run = [&](const std::string& name, const SpriteSeed& target, const EffectSetup& setup, int calls) {
        std::vector<EffectSetup> effects;
        for (int i = 0; i < calls; ++i) {
            effects.push_back(setup);
        }
        CheckEffectRow<IcewindCGameEffectShroudOfFlame>(ctx, name, target, effects, false, 3, nullptr);
    };
    auto base = [&]() {
        EffectSetup setup;
        setup.effectID = 0;
        setup.secondaryType = 0;
        setup.special = 42;
        setup.duration = 600;
        setup.sourceID = 77;
        setup.sourceRes = "SPIN110";
        setup.done = 1; // the dead / already-set arms set it
        setup.applyAddress = kAddress;
        return setup;
    };
    {
        SpriteSeed target;
        target.gameTime = 1000000;
        run("fresh sprite", target, base(), 1);
        run("fresh sprite twice", target, base(), 2);
    }
    {
        SpriteSeed target;
        target.gameTime = 1000000;
        target.stats.spellStates[SPLSTATE_SHROUD_OF_FLAME / 32] = 1u << (SPLSTATE_SHROUD_OF_FLAME % 32);
        run("spell state already set", target, base(), 1);
    }
    {
        SpriteSeed target;
        target.gameTime = 1000000;
        target.stats.generalState = STATE_DEAD;
        run("dead sprite", target, base(), 1);
    }
    {
        SpriteSeed target;
        target.gameTime = 1000000;
        target.stats.generalState = 0xDEADBEEFu;
        for (uint32_t& bits : target.stats.spellStates) {
            bits = 0xFFFFFFFFu;
        }
        EffectSetup setup = base();
        setup.special = 0;
        setup.duration = -600;
        run("state already set, negative duration", target, setup, 1);
    }
    {
        const long long iterations = ctx.iterations > 60 ? 60 : ctx.iterations;
        uint64_t state = ctx.seed ^ 0x565CB0ull;
        for (long long n = 0; n < iterations; ++n) {
            SpriteSeed target = RandomSprite(&state);
            target.gameTime = 1000000;
            EffectSetup setup = base();
            setup.special = static_cast<uint32_t>(Pick(&state, 0, 999999));
            setup.duration = Pick(&state, -600, 600);
            setup.sourceID = Pick(&state, -1, 100);
            run("random " + std::to_string(n), target, setup, 1);
        }
    }
}

// ---------------------------------------------------------------------------
// 0x5663F0 IcewindCGameEffectVitriolicSphere::ApplyEffect (opcode 281)

void VitriolicSphere(CaseContext& ctx)
{
    constexpr uint32_t kAddress = 0x5663F0;
    auto run = [&](const std::string& name, const SpriteSeed& target, const EffectSetup& setup,
                   const SpriteSeed* source) {
        CheckEffectRow<IcewindCGameEffectVitriolicSphere>(ctx, name, target, { setup }, false, 0, source, false);
    };
    SpriteSeed source;
    source.id = kSourceObjectId;
    source.posX = 111;
    source.posY = -222;
    auto base = [&]() {
        EffectSetup setup;
        setup.effectID = 0;
        setup.secondaryType = 0;
        setup.sourceID = kSourceObjectId;
        setup.spellLevel = 3;
        setup.diceSize = 6;
        setup.savingThrow = 0;
        setup.vtable = 0x84BAC0;
        setup.applyAddress = kAddress;
        return setup;
    };
    for (uint32_t numDice : { 0u, 1u, 2u, 3u, 5u, 9u }) {
        for (uint32_t spellLevel : { 0u, 1u, 9u }) {
            SpriteSeed target;
            EffectSetup setup = base();
            setup.numDice = numDice;
            setup.spellLevel = spellLevel;
            run("dice " + std::to_string(numDice) + " level " + std::to_string(spellLevel), target, setup, &source);
        }
    }
    {
        SpriteSeed target;
        EffectSetup setup = base();
        setup.sourceID = -1;
        run("no source", target, setup, nullptr);
        SpriteSeed deadTarget;
        deadTarget.stats.generalState = STATE_DEAD;
        run("no source dead", deadTarget, setup, nullptr);
    }
    {
        const long long iterations = ctx.iterations > 40 ? 40 : ctx.iterations;
        uint64_t state = ctx.seed ^ 0x5663F0ull;
        for (long long n = 0; n < iterations; ++n) {
            SpriteSeed target = RandomSprite(&state);
            SpriteSeed randomSource = RandomSprite(&state);
            randomSource.id = kSourceObjectId;
            EffectSetup setup = base();
            setup.numDice = static_cast<uint32_t>(Pick(&state, 0, 12));
            setup.diceSize = static_cast<uint32_t>(Pick(&state, 1, 12));
            setup.spellLevel = static_cast<uint32_t>(Pick(&state, 0, 9));
            run("random " + std::to_string(n), target, setup, &randomSource);
        }
    }
}

// ---------------------------------------------------------------------------
// 0x5675E0 IcewindCGameEffectApplyEffectsList::ApplyEffect (opcode 402)

SpriteSeed PredicateProfile(int profile)
{
    SpriteSeed sprite;
    sprite.id = 42;
    switch (profile) {
    case 0:
        break;
    case 1: // undead
        sprite.aiGeneral = CAIOBJECTTYPE_G_UNDEAD;
        sprite.aiRace = CAIOBJECTTYPE_R_GHOUL;
        sprite.aiAlignment = CAIOBJECTTYPE_NEUTRAL_EVIL;
        sprite.animationID = 0xE308;
        sprite.stats.generalState = STATE_DEAD;
        break;
    case 2: // humanoid human paladin
        sprite.aiGeneral = CAIOBJECTTYPE_G_HUMANOID;
        sprite.aiRace = CAIOBJECTTYPE_R_HUMAN;
        sprite.aiClassMask = CLASSMASK_PALADIN;
        sprite.aiAlignment = CAIOBJECTTYPE_LAWFUL_GOOD;
        sprite.aiGender = CAIOBJECTTYPE_SEX_MALE;
        sprite.animationID = 0x6100;
        break;
    case 3: // animal drow elf
        sprite.aiGeneral = CAIOBJECTTYPE_G_ANIMAL;
        sprite.aiRace = CAIOBJECTTYPE_R_ELF;
        sprite.aiSubRace = CAIOBJECTTYPE_SUBRACE_ELF_DROW;
        sprite.aiAlignment = CAIOBJECTTYPE_CHAOTIC_NEUTRAL;
        sprite.animationID = 0x7200;
        break;
    case 4: // gray dwarf and the large frame
        sprite.aiRace = CAIOBJECTTYPE_R_DWARF;
        sprite.aiSubRace = CAIOBJECTTYPE_SUBRACE_DWARF_GRAY;
        sprite.aiAlignment = CAIOBJECTTYPE_CHAOTIC_EVIL;
        sprite.animationID = ANIM_UMBER_HULK;
        break;
    case 5: // immune to fire and cold, blind and summoned
        sprite.stats.resists[0] = 100;
        sprite.stats.resists[1] = 150;
        sprite.baseGeneralState = STATE_BLIND | STATE_SUMMONED_CREATURE;
        sprite.stats.generalState = STATE_BLIND;
        break;
    case 6: // deafened and below the hit point amount
        sprite.stats.spellStates[SPLSTATE_DEAFENED / 32] |= 1u << (SPLSTATE_DEAFENED % 32);
        sprite.baseHitPoints = 5;
        sprite.animationID = ANIM_MINOTAUR;
        break;
    case 7: // outsider with the elemental race
        sprite.aiRace = CAIOBJECTTYPE_R_ELEMENTAL;
        sprite.animationID = ANIM_DJINNI;
        sprite.aiGeneral = CAIOBJECTTYPE_G_MONSTER;
        break;
    case 8: // golem, immune to fire and cold
        sprite.aiRace = CAIOBJECTTYPE_R_GOLEM;
        sprite.stats.resists[0] = 100;
        sprite.stats.resists[1] = 100;
        sprite.animationID = ANIM_GOLEM_IRON;
        break;
    case 9: // goblin humanoid male, large frame
        sprite.aiRace = CAIOBJECTTYPE_R_GOBLIN;
        sprite.animationID = ANIM_UMBER_HULK;
        sprite.aiAlignment = CAIOBJECTTYPE_LAWFUL_GOOD;
        sprite.aiGeneral = CAIOBJECTTYPE_G_HUMANOID;
        sprite.aiGender = CAIOBJECTTYPE_SEX_MALE;
        break;
    default:
        break;
    }
    return sprite;
}

void ApplyEffectsList(CaseContext& ctx)
{
    constexpr uint32_t kAddress = 0x5675E0;
    auto run = [&](const std::string& name, const SpriteSeed& target, uint32_t flags, int32_t amount,
                   int32_t sourceID) {
        EffectSetup setup;
        setup.effectID = 0;
        setup.dwFlags = flags;
        setup.effectAmount = amount;
        setup.sourceID = sourceID;
        setup.secondaryType = 0;
        setup.applyAddress = kAddress;
        CheckEffectRow<IcewindCGameEffectApplyEffectsList>(ctx, name, target, { setup }, false, 0, nullptr);
    };
    const int32_t amounts[] = { -5, 0, 5, 50, 100 };
    for (int profile = 0; profile < 10; ++profile) {
        SpriteSeed target = PredicateProfile(profile);
        for (uint32_t flags = 0; flags <= 92; ++flags) {
            const int32_t amount = amounts[flags % 5];
            const int32_t sourceID = (flags == 43 || flags == 44)
                ? (flags == 43 ? target.id : target.id + 1)
                : -1;
            run("profile " + std::to_string(profile) + " flag " + std::to_string(flags),
                target, flags, amount, sourceID);
        }
        run("profile " + std::to_string(profile) + " flag 43 self", target, 43, 0, target.id);
        run("profile " + std::to_string(profile) + " flag 44 self", target, 44, 0, target.id);
        run("profile " + std::to_string(profile) + " flag 43 other", target, 43, 0, target.id + 1);
        run("profile " + std::to_string(profile) + " flag 44 other", target, 44, 0, target.id + 1);
    }
}

// ---------------------------------------------------------------------------
// 0x568D00 IcewindCGameEffectFireshield::ApplyEffect (opcode 406)

void Fireshield(CaseContext& ctx)
{
    constexpr uint32_t kAddress = 0x568D00;
    auto run = [&](const std::string& name, const SpriteSeed& target, const EffectSetup& setup, int calls) {
        std::vector<EffectSetup> effects;
        for (int i = 0; i < calls; ++i) {
            effects.push_back(setup);
        }
        CheckEffectRow<IcewindCGameEffectFireshield>(ctx, name, target, effects, false, 0, nullptr);
    };
    auto base = [&]() {
        EffectSetup setup;
        setup.effectID = 0;
        setup.secondaryType = 0;
        setup.sourceRes = "SPIN110";
        setup.res = "SPWI302";
        setup.casterLevel = 7;
        setup.targetX = 111;
        setup.targetY = -222;
        setup.sourceID = 77;
        setup.done = 1; // the row clears it at the end
        setup.applyAddress = kAddress;
        return setup;
    };
    for (uint32_t flags : { 0u, 1u, 2u, 3u, 255u }) {
        SpriteSeed target;
        EffectSetup setup = base();
        setup.dwFlags = flags;
        run("flags " + std::to_string(flags), target, setup, 1);
    }
    for (uint32_t flags : { 0u, 1u }) {
        {
            SpriteSeed target;
            target.stats.spellStates[0] = flags == 0
                ? (1u << SPLSTATE_RED_FIRESHIELD)
                : (1u << SPLSTATE_BLUE_FIRESHIELD);
            EffectSetup setup = base();
            setup.dwFlags = flags;
            run("flags " + std::to_string(flags) + " state set", target, setup, 1);
        }
        {
            SpriteSeed target;
            EffectSetup setup = base();
            setup.dwFlags = flags;
            run("flags " + std::to_string(flags) + " two entries", target, setup, 2);
        }
    }
    {
        const long long iterations = ctx.iterations > 60 ? 60 : ctx.iterations;
        uint64_t state = ctx.seed ^ 0x568D00ull;
        for (long long n = 0; n < iterations; ++n) {
            SpriteSeed target = RandomSprite(&state);
            EffectSetup setup = base();
            setup.dwFlags = static_cast<uint32_t>(Pick(&state, 0, 3));
            setup.casterLevel = static_cast<uint32_t>(Pick(&state, 0, 40));
            setup.targetX = Pick(&state, -1000, 1000);
            setup.targetY = Pick(&state, -1000, 1000);
            run("random " + std::to_string(n), target, setup, static_cast<int>(Pick(&state, 1, 2)));
        }
    }
}

// ---------------------------------------------------------------------------
// 0x569470 IcewindCGameEffectAreaOfEffect::ApplyEffect (opcode 417)

void AreaOfEffect(CaseContext& ctx)
{
    constexpr uint32_t kAddress = 0x569470;
    auto run = [&](const std::string& name, const SpriteSeed& target, const EffectSetup& setup, int calls) {
        std::vector<EffectSetup> effects;
        for (int i = 0; i < calls; ++i) {
            effects.push_back(setup);
        }
        CheckEffectRow<IcewindCGameEffectAreaOfEffect>(ctx, name, target, effects, false, 1, nullptr);
    };
    auto base = [&]() {
        EffectSetup setup;
        setup.effectID = 0;
        setup.res = "SPWI123";
        setup.sourceRes = "SPIN110";
        setup.effectAmount = 3;
        setup.special = 42;
        setup.sourceID = 77;
        setup.applyAddress = kAddress;
        return setup;
    };
    for (uint32_t flags : { 0u, 1u, 2u, 3u, 4u, 255u }) {
        for (uint32_t durationType : { 1u, 4u }) {
            SpriteSeed target;
            target.gameTime = 1000000;
            EffectSetup setup = base();
            setup.dwFlags = flags;
            setup.durationType = durationType;
            setup.duration = 600;
            setup.secondaryType = 0;
            run("flags " + std::to_string(flags) + " duration type " + std::to_string(durationType),
                target, setup, 1);
        }
    }
    {
        SpriteSeed target;
        target.gameTime = 1000000;
        EffectSetup setup = base();
        setup.dwFlags = 1;
        setup.durationType = 4;
        setup.duration = 600;
        run("flags 1 two entries", target, setup, 2);
        EffectSetup stamped = setup;
        stamped.secondaryType = 1;
        run("flags 1 secondary type stamps the special", target, stamped, 1);
        SpriteSeed dead;
        dead.gameTime = 1000000;
        dead.stats.generalState = STATE_DEAD;
        run("dead sprite", dead, setup, 1);
    }
    {
        const long long iterations = ctx.iterations > 60 ? 60 : ctx.iterations;
        uint64_t state = ctx.seed ^ 0x569470ull;
        for (long long n = 0; n < iterations; ++n) {
            SpriteSeed target = RandomSprite(&state);
            target.gameTime = 1000000;
            EffectSetup setup = base();
            setup.dwFlags = static_cast<uint32_t>(Pick(&state, 0, 4));
            setup.durationType = Pick(&state, 0, 1) == 0 ? 1u : 4u;
            setup.duration = Pick(&state, -600, 600);
            setup.effectAmount = Pick(&state, -3, 10);
            setup.special = static_cast<uint32_t>(Pick(&state, 0, 999999));
            setup.secondaryType = 0;
            run("random " + std::to_string(n), target, setup, 1);
        }
    }
}

// ---------------------------------------------------------------------------
// 0x56A230 IcewindCGameEffectAegis::ApplyEffect (opcode 426)

void Aegis(CaseContext& ctx)
{
    constexpr uint32_t kAddress = 0x56A230;
    auto run = [&](const std::string& name, const SpriteSeed& target, const EffectSetup& setup, int calls) {
        std::vector<EffectSetup> effects;
        for (int i = 0; i < calls; ++i) {
            effects.push_back(setup);
        }
        CheckEffectRow<IcewindCGameEffectAegis>(ctx, name, target, effects, false, 0, nullptr);
    };
    auto base = [&]() {
        EffectSetup setup;
        setup.effectID = 0;
        setup.secondaryType = 0;
        setup.applyAddress = kAddress;
        return setup;
    };
    for (uint32_t stateSet : { 0u, 1u }) {
        for (uint32_t secondaryType : { 0u, 1u }) {
            for (int32_t amount : { 0, 3, 8, 12 }) {
                for (int32_t stoneSkins : { 0, 4, 8, 20 }) {
                    SpriteSeed target;
                    target.stats.spellStates[SPLSTATE_AEGIS / 32] = stateSet << (SPLSTATE_AEGIS % 32);
                    target.stats.stoneSkins = stoneSkins;
                    EffectSetup setup = base();
                    setup.secondaryType = secondaryType;
                    setup.effectAmount = amount;
                    run("state " + std::to_string(stateSet) + " secondary " + std::to_string(secondaryType)
                            + " amount " + std::to_string(amount) + " skins " + std::to_string(stoneSkins),
                        target, setup, 1);
                }
            }
        }
    }
    {
        SpriteSeed target;
        target.stats.field_8 = 7;
        EffectSetup setup = base();
        setup.effectAmount = 2;
        run("field_8 above the maximum", target, setup, 1);
        run("two calls", target, setup, 2);
    }
    {
        const long long iterations = ctx.iterations > 60 ? 60 : ctx.iterations;
        uint64_t state = ctx.seed ^ 0x56A230ull;
        for (long long n = 0; n < iterations; ++n) {
            SpriteSeed target = RandomSprite(&state);
            EffectSetup setup = base();
            setup.effectAmount = Pick(&state, -5, 20);
            setup.secondaryType = static_cast<uint32_t>(Pick(&state, 0, 1));
            run("random " + std::to_string(n), target, setup, static_cast<int>(Pick(&state, 1, 2)));
        }
    }
}

// ---------------------------------------------------------------------------
// 0x56B240 IcewindCGameEffectRestoration::ApplyEffect (opcode 447)
//
// The sprite's timed effect list carries hand-built CGameEffects: ours a
// CGameEffectList built by the engine's own lists, the original's MFC CObList
// nodes over 0x190-byte original effect blocks with a fake vtable whose slot
// 0 frees them (the removal path deletes the effect). sub_56B340 reads the
// effect's opcode/flags/amount and the sprite's temp stats only, and its
// UTIL_ASSERT arm is unreachable for the inputs chosen.

struct TimedEffectSeed {
    uint32_t effectID;
    uint32_t dwFlags;
    int32_t amount;
};

void Restoration(CaseContext& ctx)
{
    constexpr uint32_t kAddress = 0x56B240;
    InitFakes();
    InitRemovableVtable();
    auto run = [&](const std::string& name, const SpriteSeed& seed,
                   const std::vector<TimedEffectSeed>& effects, uint32_t generalState) {
        ctx.SetInputs(name);
        OurChitinReset reset;
        SpriteSeed target = seed;
        target.stats.generalState = generalState;
        MakeOurEngine(0);
        CGameSprite* oursSprite = MakeOurSprite(target);
        for (const TimedEffectSeed& timed : effects) {
            oursSprite->m_timedEffectList.AddTail(
                MakeOurPlainEffect(timed.effectID, timed.dwFlags, timed.amount));
        }
        auto* oursEffect = MakeOurEffect<IcewindCGameEffectRestoration>(EffectSetupForRow(kAddress));

        uint8_t* originalSprite = nullptr;
        uint8_t* originalThis = nullptr;
        uint32_t originalRet = 0;
        ctx.CallOriginal([&] {
            MakeOriginalEngine(0);
            originalSprite = MakeOriginalSprite(target);
            uint8_t* list = originalSprite + kTimedEffectListOffset;
            uint32_t head = 0;
            uint32_t tail = 0;
            for (const TimedEffectSeed& timed : effects) {
                uint8_t* effect = MakeOriginalPlainEffect(timed.effectID, timed.dwFlags, timed.amount);
                uint8_t* node = OriginalBlock(0x0C);
                Put<uint32_t>(node + 0x08, AddressOf(effect));
                if (head == 0) {
                    head = AddressOf(node);
                } else {
                    Put<uint32_t>(reinterpret_cast<uint8_t*>(static_cast<uintptr_t>(tail)), AddressOf(node));
                    Put<uint32_t>(node + 0x04, tail);
                }
                tail = AddressOf(node);
            }
            Put<uint32_t>(list + kObListHead, head);
            Put<uint32_t>(list + 0x08, tail);
            Put<int32_t>(list + kObListCount, static_cast<int32_t>(effects.size()));
            originalThis = MakeOriginalPlainEffect(0, 0, 0);
            originalRet = reinterpret_cast<ApplyEffectFn>(kAddress)(originalThis, nullptr, originalSprite);
        });

        const uint32_t oursRet = static_cast<uint32_t>(oursEffect->ApplyEffect(oursSprite));
        ctx.CountInputs(1);
        std::vector<int32_t> oursIDs;
        {
            POSITION pos = oursSprite->m_timedEffectList.GetHeadPosition();
            while (pos != nullptr) {
                oursIDs.push_back(static_cast<int32_t>(oursSprite->m_timedEffectList.GetNext(pos)->m_effectID));
            }
        }
        std::vector<int32_t> originalIDs;
        {
            const uint32_t head = Get<uint32_t>(originalSprite + kTimedEffectListOffset + kObListHead);
            uint32_t node = head;
            while (node != 0 && originalIDs.size() < 8) {
                const uint8_t* at = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(node));
                const uint32_t effect = Get<uint32_t>(at + kObListNodeData);
                originalIDs.push_back(effect != 0
                        ? Get<int32_t>(reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(effect)) + 0x0C)
                        : -1);
                node = Get<uint32_t>(at);
            }
        }
        ctx.SetInputs(name + ", ret");
        oracle::Compare(ctx, originalRet, oursRet);
        ctx.SetInputs(name + ", m_done");
        oracle::Compare(ctx, Get<int32_t>(originalThis + 0x110), static_cast<int32_t>(oursEffect->m_done));
        ctx.SetInputs(name + ", timed count");
        oracle::Compare(ctx, static_cast<int>(originalIDs.size()), static_cast<int>(oursIDs.size()));
        for (size_t i = 0; i < 8; ++i) {
            ctx.SetInputs(name + ", timed effect " + std::to_string(i));
            oracle::Compare(ctx, i < originalIDs.size() ? originalIDs[i] : -1,
                i < oursIDs.size() ? oursIDs[i] : -1);
        }
    };

    // The opcodes sub_56B340 recognizes: STR 44, DEX 15, CON 10, INT 19,
    // WIS 49, CHR 6; any other id is left on the list. Flags 0 with a
    // negative amount, flags 0/1 with an amount under the temp stat and
    // flags 2 with an amount under 100 are removed; the assert arms are
    // avoided by construction.
    SpriteSeed seed;
    seed.stats.tempAttributes[0] = 10; // STR
    seed.stats.tempAttributes[1] = 12; // INT
    seed.stats.tempAttributes[2] = 14; // WIS
    seed.stats.tempAttributes[3] = 16; // DEX
    seed.stats.tempAttributes[4] = 18; // CON
    seed.stats.tempAttributes[5] = 20; // CHR
    run("empty list", seed, {}, 0);
    run("a non-stat effect", seed, { { 12, 0, 5 } }, 0);
    run("STR negative amount", seed, { { CGAMEEFFECT_STR, 0, -5 } }, 0);
    run("STR under the temp stat", seed, { { CGAMEEFFECT_STR, 0, 5 }, { 12, 0, 5 } }, 0);
    run("DEX under the temp stat", seed, { { CGAMEEFFECT_DEX, 1, 5 } }, 0);
    run("CON flags 2 under 100", seed, { { CGAMEEFFECT_CON, 2, 50 } }, 0);
    run("all six stats matched and one left", seed,
        { { CGAMEEFFECT_STR, 0, -1 }, { CGAMEEFFECT_DEX, 0, 1 }, { CGAMEEFFECT_CON, 0, 1 },
            { CGAMEEFFECT_INT, 0, 1 }, { CGAMEEFFECT_WIS, 0, 1 }, { CGAMEEFFECT_CHR, 0, 1 },
            { 12, 0, 0 } },
        0);
    run("diseased, empty list", seed, {}, STATE_DISEASED);
    // CGameEffectList::RemoveAllOfType's fourth argument is compared with
    // the effect's +0x1C (our port compares m_effectAmount there: a finding
    // against 0x4C08E0). The disease rows carry the disease type in
    // m_dwFlags, so the agreeing inputs set flags and amount alike.
    run("diseased, matching disease effect", seed, { { CGAMEEFFECT_DISEASE, 13, 13 }, { 12, 0, 5 } },
        STATE_DISEASED);
    run("diseased, non-matching disease effect", seed, { { CGAMEEFFECT_DISEASE, 99, 99 }, { 12, 0, 5 } },
        STATE_DISEASED);

    uint64_t state = ctx.seed ^ 0x56B240ull;
    const long long iterations = ctx.iterations > 60 ? 60 : ctx.iterations;
    static const uint32_t statIDs[] = { CGAMEEFFECT_STR, CGAMEEFFECT_DEX, CGAMEEFFECT_CON,
        CGAMEEFFECT_INT, CGAMEEFFECT_WIS, CGAMEEFFECT_CHR, 12, 0, 3 };
    for (long long n = 0; n < iterations; ++n) {
        SpriteSeed randomSeed = RandomSprite(&state);
        std::vector<TimedEffectSeed> effects;
        const int count = static_cast<int>(Pick(&state, 0, 4));
        for (int i = 0; i < count; ++i) {
            TimedEffectSeed timed;
            timed.effectID = statIDs[Pick(&state, 0, 8)];
            timed.dwFlags = static_cast<uint32_t>(Pick(&state, 0, 2));
            if (timed.dwFlags == 2) {
                timed.amount = Pick(&state, -5, 99);
            } else {
                timed.amount = Pick(&state, -20, 99);
            }
            effects.push_back(timed);
        }
        const uint32_t generalState = Pick(&state, 0, 1) == 0 ? 0u : STATE_DISEASED;
        run("random " + std::to_string(n), randomSeed, effects, generalState);
    }
}

} // namespace

ORACLE_CASE("effects_iwd/dominate_on_remove", DominateOnRemove);
ORACLE_CASE("effects_iwd/opcode_264", StaticCharge);
ORACLE_CASE("effects_iwd/opcode_449", CallLightning);
ORACLE_CASE("effects_iwd/opcode_265", CloakOfFear);
ORACLE_CASE("effects_iwd/shroud_of_flame", ShroudOfFlame);
ORACLE_CASE("effects_iwd/opcode_281", VitriolicSphere);
ORACLE_CASE("effects_iwd/opcode_402", ApplyEffectsList);
ORACLE_CASE("effects_iwd/fireshield", Fireshield);
ORACLE_CASE("effects_iwd/opcode_417", AreaOfEffect);
ORACLE_CASE("effects_iwd/aegis", Aegis);
ORACLE_CASE("effects_iwd/restoration", Restoration);

ORACLE_CASE("effects_iwd/opcode_261", Opcode261);
ORACLE_CASE("effects_iwd/hopelessness", Hopelessness);
ORACLE_CASE("effects_iwd/armor_of_faith", ArmorOfFaith);
ORACLE_CASE("effects_iwd/nausea", Nausea);
ORACLE_CASE("effects_iwd/death_ward", DeathWard);
ORACLE_CASE("effects_iwd/visual_effect", VisualEffect);
ORACLE_CASE("effects_iwd/bleeding_wounds", BleedingWounds);
ORACLE_CASE("effects_iwd/when_struck", WhenStruck);
ORACLE_CASE("effects_iwd/persistant_effect", PersistantEffect);
ORACLE_CASE("effects_iwd/persistant_effect_ctor", PersistantEffectCtor);
ORACLE_CASE("effects_iwd/damage_reduction", DamageReduction);
ORACLE_CASE("effects_iwd/protection_from_arrows", ProtectionFromArrows);
ORACLE_CASE("effects_iwd/globe_of_invulnerability", GlobeOfInvulnerability);

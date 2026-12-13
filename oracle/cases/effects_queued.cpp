// Four opcode ApplyEffect bodies that queue messages: 0x566520
// (IcewindCGameEffectFloatText, 283), 0x566580
// (IcewindCGameEffectMaceOfDisruption, 284), 0x566960
// (IcewindCGameEffectRodOfSmiting, 291) and 0x567230
// (IcewindCGameEffectSetGlobal, 296), the original's against ours.
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Fixtures. Every row reaches the game through g_pBaldurChitin (0x8CF6DC)
// -> m_pObjectGame (+0x1C54) -> the object array (+0x372C) and the variables
// (+0x47FC), and posts through the embedded CMessageHandler (+0x4980 on
// g_pBaldurChitin, whose head is at +4 and count at +0xC; a zeroed MFC
// CPtrList needs m_nBlockSize seeded at +0x18 for AddTail). g_pChitin
// (0x8CF6D8) is read by the message handlers' single-player arm, but a zeroed
// chitin block answers it (service provider 0). The original's chitin, game
// and array are zeroed blocks from its operator new, filled by raw offset; its
// messages and effects are the original's own objects, so their real vtables
// identify the classes (CMessageFloatText 0x848724, CMessageAddEffect
// 0x8487CC, CMessageSetVariable 0x84882C). The sprite is a zeroed block with
// a fake vtable for the three virtuals the bodies dispatch on: GetObjectType
// (slot +0x04) answers TYPE_SPRITE, GetAIType (+0x10) returns +0x20 (the
// exe's m_typeAI), GetPos (+0x1C) returns +0x06 (the exe's m_pos); ours gets
// the same stubs with its own member offsets. Both fixtures are zeroed, so
// the derived-stats reads behind the type-49 arm answer 0 on both sides.
//
// Ours is built the same way: zeroed CBaldurChitin/ CInfGame/ CGameSprite
// storage with only the CMessageHandler, arrays and members the row reads
// filled in, g_pBaldurChitin and g_pChitin pointing at it, and the effect
// under test constructed from a zeroed ITEM_EFFECT.
//
// Compared per row: the return, m_done, the queued message list described
// field by field (class, caller/target and every payload field, effects
// through the CGameEffect base members), and where the body draws, the next
// rand() value so the draw count is pinned too. CGameEffect::m_res is left
// out of the effect description: the bodies build their ITEM_EFFECT with
// ClearItemEffect, which does not write ITEM_EFFECT::res, so that one CResRef
// is uninitialized memory in the original and in the port alike - not a
// behaviour to pin.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CGameObjectArray.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CMessage.h"
#include "CVariableHash.h"
#include "IcewindCGameEffects.h"
#include "msvc_rand.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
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
constexpr uintptr_t kOriginalNew = 0x7FC95B;

using SrandFn = void(__cdecl*)(unsigned int);
using RandFn = int(__cdecl*)();

constexpr uintptr_t kBaldurChitinGlobal = 0x8CF6DC;
constexpr uintptr_t kChitinGlobal = 0x8CF6D8;

// The original's CBaldurChitin/CInfGame blocks: the game holds the variables
// (+0x47FC) and the object array (+0x372C); the message handler sits at
// +0x4980 of the chitin block.
constexpr size_t kOriginalChitinSize = 0x4F44;
constexpr size_t kObjectGameOffset = 0x1C54;
constexpr size_t kOriginalGameSize = 0x4820;
constexpr size_t kOriginalVariablesOffset = 0x47FC;
constexpr size_t kOriginalObjectArrayOffset = 0x372C;
constexpr size_t kOriginalMessageHandlerOffset = 0x4980;
constexpr size_t kMfcBlockSizeOffset = 0x18;
constexpr size_t kMfcHeadOffset = 0x04;
constexpr size_t kMfcCountOffset = 0x0C;
constexpr size_t kMfcNodeDataOffset = 0x08;
constexpr int kMfcBlockSize = 10;

// The exe's CGameObjectArray members and 0xC-byte entries.
constexpr size_t kArrayPointerOffset = 0x20;
constexpr size_t kArraySizeOffset = 0x24;
constexpr size_t kArrayMaxIndexOffset = 0x28;
constexpr size_t kArrayNextIdOffset = 0x2A;
constexpr size_t kEntrySize = 0xC;
constexpr size_t kEntryIdOffset = 0x06;
constexpr size_t kEntryPointerOffset = 0x08;

// The exe's CGameSprite block: m_pos (+0x06), m_typeAI (+0x20, race at +0x26),
// m_id (+0x5C) and m_baseStats.m_characterLevel (+0x626).
constexpr size_t kOriginalSpriteSize = 0x7800;
constexpr size_t kOriginalSpritePosOffset = 0x06;
constexpr size_t kOriginalSpriteAITypeOffset = 0x20;
constexpr size_t kOriginalSpriteRaceOffset = 0x26;
constexpr size_t kOriginalSpriteIdOffset = 0x5C;
constexpr size_t kOriginalSpriteLevelOffset = 0x626;

// CGameEffect runtime offsets the bodies read and write (CGameEffectBase has
// no vtable, so the runtime offsets are the same in both engines' layouts).
constexpr size_t kEffectSpellLevelOffset = 0x14;
constexpr size_t kEffectAmountOffset = 0x18;
constexpr size_t kEffectDwFlagsOffset = 0x1C;
constexpr size_t kEffectSourceResOffset = 0x90;
constexpr size_t kEffectSourceIdOffset = 0x10C;
constexpr size_t kEffectDoneOffset = 0x110;
constexpr size_t kOriginalEffectSize = 0x18C;

// CMessage: vtable +0, m_targetId +4, m_sourceId +8. The subclass payloads.
constexpr uint32_t kFloatTextVtable = 0x848724;
constexpr uint32_t kAddEffectVtable = 0x8487CC;
constexpr uint32_t kSetVariableVtable = 0x84882C;
constexpr size_t kMessageTargetOffset = 0x04;
constexpr size_t kMessageSourceOffset = 0x08;
constexpr size_t kFloatTextStrRefOffset = 0x0C;
constexpr size_t kFloatTextSpellOffset = 0x10;
constexpr size_t kAddEffectPointerOffset = 0x0C;
constexpr size_t kSetVariableScopeOffset = 0x0C;
constexpr size_t kSetVariableNameOffset = 0x10;
constexpr size_t kSetVariableValueOffset = 0x14;
constexpr size_t kSetVariableIncrementOffset = 0x18;
constexpr size_t kSetVariableFlagsOffset = 0x1A;

// CVariableHash: vtable +0, m_nTableEntries +4, m_hashEntries +8; a CVariable
// is 0x54 bytes with the 32-byte name at +0 and m_intValue at +0x28.
constexpr size_t kVariableSize = 0x54;
constexpr size_t kVariableNameSize = 32;
constexpr size_t kVariableIntValueOffset = 0x28;
constexpr uintptr_t kVariableHashCtor = 0x54FB40;

using HashCtorFn = void(__fastcall*)(void* self, void* edx, int32_t size);
using AddKeyFn = int32_t(__fastcall*)(void* self, void* edx, void* variable);

// The four ApplyEffect bodies: __thiscall, the sprite at [esp+4], `ret 4`,
// 1 in eax (the decompiler types 0x566520/0x566580/0x566960 void, but their
// asm returns 1 like ours).
using ApplyEffectFn = uint32_t(__fastcall*)(void* self, void* edx, void* sprite);
constexpr uintptr_t kFloatTextApply = 0x566520;
constexpr uintptr_t kMaceOfDisruptionApply = 0x566580;
constexpr uintptr_t kRodOfSmitingApply = 0x566960;
constexpr uintptr_t kSetGlobalApply = 0x567230;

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

uint32_t Address(const void* pointer)
{
    return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(pointer));
}

uint8_t* Pointer(uint32_t value)
{
    return reinterpret_cast<uint8_t*>(static_cast<uintptr_t>(value));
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

int32_t ObjectId(int index)
{
    return (index << 16) | (index + 1);
}

std::string AddressText(uint32_t value)
{
    char text[16];
    std::snprintf(text, sizeof(text), "0x%X", value);
    return text;
}

// Saves and restores both game globals around a case.
struct OurGlobalsReset {
    CBaldurChitin* baldur = g_pBaldurChitin;
    CChitin* chitin = g_pChitin;

    ~OurGlobalsReset()
    {
        g_pBaldurChitin = baldur;
        g_pChitin = chitin;
    }
};

void SeedOriginalRand(unsigned int seed)
{
    reinterpret_cast<SrandFn>(static_cast<uintptr_t>(kVanillaSrand))(seed);
}

int OriginalNextRand()
{
    return reinterpret_cast<RandFn>(static_cast<uintptr_t>(kVanillaRand))();
}

// ---------------------------------------------------------------------------
// The fake sprite-facing vtables

size_t g_oursAITypeOffset = 0;
size_t g_oursPosOffset = 0;

uintptr_t __fastcall NeutralStub(const void*, void*)
{
    return 0;
}

uint8_t __fastcall ObjectTypeStub(const void*, void*)
{
    return CGameObject::TYPE_SPRITE;
}

void* __fastcall OriginalAiTypeStub(void* self, void* edx)
{
    (void)edx;
    return static_cast<uint8_t*>(self) + kOriginalSpriteAITypeOffset;
}

void* __fastcall OriginalPosStub(void* self, void* edx)
{
    (void)edx;
    return static_cast<uint8_t*>(self) + kOriginalSpritePosOffset;
}

void* __fastcall OursAiTypeStub(void* self, void* edx)
{
    (void)edx;
    return static_cast<uint8_t*>(self) + g_oursAITypeOffset;
}

void* __fastcall OursPosStub(void* self, void* edx)
{
    (void)edx;
    return static_cast<uint8_t*>(self) + g_oursPosOffset;
}

// A CGameSprite block needs only five of its virtual slots; every slot points
// at a neutral stub so a dispatch through any other index returns 0.
void* SpriteVtable(bool original)
{
    static void* originalVtable[0x20];
    static void* oursVtable[0x20];
    static bool filled = false;
    if (!filled) {
        for (void*& slot : originalVtable) {
            slot = reinterpret_cast<void*>(&NeutralStub);
        }
        for (void*& slot : oursVtable) {
            slot = reinterpret_cast<void*>(&NeutralStub);
        }
        originalVtable[1] = reinterpret_cast<void*>(&ObjectTypeStub); // +0x04
        oursVtable[1] = reinterpret_cast<void*>(&ObjectTypeStub);
        originalVtable[4] = reinterpret_cast<void*>(&OriginalAiTypeStub); // +0x10
        oursVtable[4] = reinterpret_cast<void*>(&OursAiTypeStub);
        originalVtable[7] = reinterpret_cast<void*>(&OriginalPosStub); // +0x1C
        oursVtable[7] = reinterpret_cast<void*>(&OursPosStub);
        filled = true;
    }
    return original ? originalVtable : oursVtable;
}

// ---------------------------------------------------------------------------
// Ours: zeroed storage with only the members the rows read

struct OursWorld {
    CBaldurChitin* chitin = nullptr;
    CInfGame* game = nullptr;
};

// The virtual GetAIType/GetPos stubs need our members' offsets; measure them
// once on a throwaway block (never constructed, only its addresses taken).
void InitOursSpriteOffsets()
{
    static bool measured = false;
    if (measured) {
        return;
    }
    auto* storage = static_cast<uint8_t*>(::operator new(sizeof(CGameSprite)));
    std::memset(storage, 0, sizeof(CGameSprite));
    auto* sprite = reinterpret_cast<CGameSprite*>(storage);
    g_oursAITypeOffset = static_cast<size_t>(reinterpret_cast<uint8_t*>(&sprite->m_typeAI) - storage);
    g_oursPosOffset = static_cast<size_t>(reinterpret_cast<uint8_t*>(&sprite->m_pos) - storage);
    measured = true;
}

OursWorld BuildOursWorld()
{
    InitOursSpriteOffsets();
    auto* chitinBytes = static_cast<uint8_t*>(::operator new(sizeof(CBaldurChitin)));
    std::memset(chitinBytes, 0, sizeof(CBaldurChitin));
    auto* chitin = reinterpret_cast<CBaldurChitin*>(chitinBytes);
    new (&chitin->m_cMessageHandler) CMessageHandler();

    auto* gameBytes = static_cast<uint8_t*>(::operator new(sizeof(CInfGame)));
    std::memset(gameBytes, 0, sizeof(CInfGame));
    auto* game = reinterpret_cast<CInfGame*>(gameBytes);

    chitin->m_pObjectGame = game;
    g_pBaldurChitin = chitin;
    g_pChitin = reinterpret_cast<CChitin*>(chitinBytes);
    return OursWorld { chitin, game };
}

CGameSprite* BuildOursSprite(uint32_t id, CPoint pos, uint8_t race, uint8_t level)
{
    auto* storage = static_cast<uint8_t*>(::operator new(sizeof(CGameSprite)));
    std::memset(storage, 0, sizeof(CGameSprite));
    auto* sprite = reinterpret_cast<CGameSprite*>(storage);
    Put<uint32_t>(storage, Address(SpriteVtable(false)));
    sprite->m_id = static_cast<LONG>(id);
    sprite->m_pos = pos;
    sprite->m_typeAI.m_nRace = race;
    sprite->m_baseStats.m_characterLevel = level;
    return sprite;
}

void InstallOursArray(CInfGame* game, const std::vector<int32_t>& ids, const std::vector<CGameObject*>& objects)
{
    if (ids.empty()) {
        return;
    }
    auto* entries = new CGameObjectArrayEntry[ids.size()];
    for (size_t i = 0; i < ids.size(); ++i) {
        std::memset(&entries[i], 0, sizeof(entries[i]));
        entries[i].m_objectId = static_cast<SHORT>(ids[i] & 0xFFFF);
        entries[i].m_objectPtr = objects[i];
    }
    CGameObjectArray* array = &game->m_cObjectArray;
    array->m_pArray = entries;
    array->m_nArraySize = static_cast<SHORT>(ids.size());
    array->m_nMaxArrayIndex = static_cast<SHORT>(ids.size() - 1);
    array->m_nNextObjectId = static_cast<SHORT>(ids.size() + 1);
}

// ---------------------------------------------------------------------------
// The original: zeroed blocks filled by raw offset, real objects for messages

struct OriginalWorld {
    uint8_t* chitin = nullptr;
    uint8_t* game = nullptr;
};

OriginalWorld BuildOriginalWorld()
{
    uint8_t* game = OriginalBlock(kOriginalGameSize);
    uint8_t* chitin = OriginalBlock(kOriginalChitinSize);
    Put<uint32_t>(Pointer(kBaldurChitinGlobal), Address(chitin));
    Put<uint32_t>(Pointer(kChitinGlobal), Address(chitin));
    Put<uint32_t>(chitin + kObjectGameOffset, Address(game));
    Put<uint32_t>(chitin + kOriginalMessageHandlerOffset + kMfcBlockSizeOffset, kMfcBlockSize);
    return OriginalWorld { chitin, game };
}

uint8_t* BuildOriginalSprite(uint32_t id, CPoint pos, uint8_t race, uint8_t level)
{
    uint8_t* block = OriginalBlock(kOriginalSpriteSize);
    Put<uint32_t>(block, Address(SpriteVtable(true)));
    Put<int32_t>(block + kOriginalSpritePosOffset, pos.x);
    Put<int32_t>(block + kOriginalSpritePosOffset + 4, pos.y);
    block[kOriginalSpriteRaceOffset] = race;
    Put<uint32_t>(block + kOriginalSpriteIdOffset, id);
    block[kOriginalSpriteLevelOffset] = level;
    return block;
}

void InstallOriginalArray(uint8_t* game, const std::vector<int32_t>& ids, const std::vector<uint8_t*>& objects)
{
    if (ids.empty()) {
        return;
    }
    uint8_t* entries = OriginalBlock(ids.size() * kEntrySize);
    for (size_t i = 0; i < ids.size(); ++i) {
        Put<int16_t>(entries + i * kEntrySize + kEntryIdOffset, static_cast<int16_t>(ids[i] & 0xFFFF));
        Put<uint32_t>(entries + i * kEntrySize + kEntryPointerOffset, Address(objects[i]));
    }
    uint8_t* array = game + kOriginalObjectArrayOffset;
    Put<uint32_t>(array + kArrayPointerOffset, Address(entries));
    Put<int16_t>(array + kArraySizeOffset, static_cast<int16_t>(ids.size()));
    Put<int16_t>(array + kArrayMaxIndexOffset, static_cast<int16_t>(ids.size() - 1));
    Put<int16_t>(array + kArrayNextIdOffset, static_cast<int16_t>(ids.size() + 1));
}

// A CVariable of `name`/`value` added to the original hash through its own
// AddKey virtual (its first slot).
void OriginalAddKey(uint8_t* hash, const std::string& name, int32_t value)
{
    uint8_t* variable = OriginalBlock(kVariableSize);
    std::strncpy(reinterpret_cast<char*>(variable), name.c_str(), kVariableNameSize);
    Put<int32_t>(variable + kVariableIntValueOffset, value);
    const uint32_t vtable = Get<uint32_t>(hash);
    const uint32_t addKey = Get<uint32_t>(Pointer(vtable));
    reinterpret_cast<AddKeyFn>(static_cast<uintptr_t>(addKey))(hash, nullptr, variable);
}

uint8_t* OriginalHash(uint8_t* game)
{
    uint8_t* hash = game + kOriginalVariablesOffset;
    reinterpret_cast<HashCtorFn>(kVariableHashCtor)(hash, nullptr, 512);
    return hash;
}

// ---------------------------------------------------------------------------
// Effect descriptions: the same member list, raw offsets on the original's
// CGameEffect, named members on ours

struct EffectText {
    std::string text;

    void Add(const char* name, long long value)
    {
        text += std::string(name) + "=" + std::to_string(value) + " ";
    }

    void Add(const char* name, const std::string& value)
    {
        text += std::string(name) + "=\"" + value + "\" ";
    }
};

std::string ResRefText(const uint8_t* bytes)
{
    std::string text;
    for (size_t i = 0; i < 8; ++i) {
        if (bytes[i] == 0) {
            break;
        }
        text += static_cast<char>(bytes[i]);
    }
    return text;
}

std::string ScriptNameText(const char* bytes)
{
    std::string text;
    for (size_t i = 0; i < 32; ++i) {
        if (bytes[i] == 0) {
            break;
        }
        text += bytes[i];
    }
    return text;
}

std::string OriginalEffectText(uint32_t block)
{
    if (block == 0) {
        return "null";
    }
    const uint8_t* at = Pointer(block);
    EffectText out;
    out.Add("id", Get<int32_t>(at + 0x0C));
    out.Add("targetType", Get<int32_t>(at + 0x10));
    out.Add("spellLevel", Get<int32_t>(at + 0x14));
    out.Add("amount", Get<int32_t>(at + 0x18));
    out.Add("dwFlags", Get<uint32_t>(at + 0x1C));
    out.Add("durationType", Get<int32_t>(at + 0x20));
    out.Add("duration", Get<int32_t>(at + 0x24));
    out.Add("probUpper", Get<int16_t>(at + 0x28));
    out.Add("probLower", Get<int16_t>(at + 0x2A));
    out.Add("numDice", Get<int32_t>(at + 0x34));
    out.Add("diceSize", Get<int32_t>(at + 0x38));
    out.Add("savingThrow", Get<int32_t>(at + 0x3C));
    out.Add("saveMod", Get<int32_t>(at + 0x40));
    out.Add("special", Get<int32_t>(at + 0x44));
    out.Add("school", Get<int32_t>(at + 0x48));
    out.Add("field48", Get<int32_t>(at + 0x4C));
    out.Add("minLevel", Get<int32_t>(at + 0x50));
    out.Add("maxLevel", Get<int32_t>(at + 0x54));
    out.Add("flags", Get<int32_t>(at + 0x58));
    out.Add("amount2", Get<int32_t>(at + 0x5C));
    out.Add("amount3", Get<int32_t>(at + 0x60));
    out.Add("amount4", Get<int32_t>(at + 0x64));
    out.Add("amount5", Get<int32_t>(at + 0x68));
    out.Add("res2", ResRefText(at + 0x6C));
    out.Add("res3", ResRefText(at + 0x74));
    out.Add("source", std::to_string(Get<int32_t>(at + 0x7C)) + "," + std::to_string(Get<int32_t>(at + 0x80)));
    out.Add("target", std::to_string(Get<int32_t>(at + 0x84)) + "," + std::to_string(Get<int32_t>(at + 0x88)));
    out.Add("sourceType", Get<int32_t>(at + 0x8C));
    out.Add("sourceRes", ResRefText(at + 0x90));
    out.Add("sourceFlags", Get<int32_t>(at + 0x98));
    out.Add("projectileType", Get<int32_t>(at + 0x9C));
    out.Add("slotNum", Get<int32_t>(at + 0xA0));
    out.Add("script", ScriptNameText(reinterpret_cast<const char*>(at + 0xA4)));
    out.Add("casterLevel", Get<int32_t>(at + 0xC4));
    out.Add("spellPenBonus", Get<int32_t>(at + 0xC8));
    out.Add("secondaryType", Get<int32_t>(at + 0xCC));
    out.Add("sourceID", Get<int32_t>(at + kEffectSourceIdOffset));
    out.Add("done", Get<int32_t>(at + kEffectDoneOffset));
    return out.text;
}

std::string OursEffectText(const CGameEffect& effect)
{
    EffectText out;
    out.Add("id", static_cast<int32_t>(effect.m_effectID));
    out.Add("targetType", static_cast<int32_t>(effect.m_targetType));
    out.Add("spellLevel", static_cast<int32_t>(effect.m_spellLevel));
    out.Add("amount", effect.m_effectAmount);
    out.Add("dwFlags", effect.m_dwFlags);
    out.Add("durationType", static_cast<int32_t>(effect.m_durationType));
    out.Add("duration", static_cast<int32_t>(effect.m_duration));
    out.Add("probUpper", static_cast<int>(effect.m_probabilityUpper));
    out.Add("probLower", static_cast<int>(effect.m_probabilityLower));
    out.Add("numDice", static_cast<int32_t>(effect.m_numDice));
    out.Add("diceSize", static_cast<int32_t>(effect.m_diceSize));
    out.Add("savingThrow", static_cast<int32_t>(effect.m_savingThrow));
    out.Add("saveMod", effect.m_saveMod);
    out.Add("special", static_cast<int32_t>(effect.m_special));
    out.Add("school", static_cast<int32_t>(effect.m_school));
    out.Add("field48", effect.field_48);
    out.Add("minLevel", static_cast<int32_t>(effect.m_minLevel));
    out.Add("maxLevel", static_cast<int32_t>(effect.m_maxLevel));
    out.Add("flags", static_cast<int32_t>(effect.m_flags));
    out.Add("amount2", effect.m_effectAmount2);
    out.Add("amount3", effect.m_effectAmount3);
    out.Add("amount4", effect.m_effectAmount4);
    out.Add("amount5", effect.m_effectAmount5);
    out.Add("res2", ResRefText(effect.m_res2.GetResRef()));
    out.Add("res3", ResRefText(effect.m_res3.GetResRef()));
    out.Add("source", std::to_string(effect.m_source.x) + "," + std::to_string(effect.m_source.y));
    out.Add("target", std::to_string(effect.m_target.x) + "," + std::to_string(effect.m_target.y));
    out.Add("sourceType", static_cast<int32_t>(effect.m_sourceType));
    out.Add("sourceRes", ResRefText(effect.m_sourceRes.GetResRef()));
    out.Add("sourceFlags", static_cast<int32_t>(effect.m_sourceFlags));
    out.Add("projectileType", static_cast<int32_t>(effect.m_projectileType));
    out.Add("slotNum", effect.m_slotNum);
    out.Add("script", ScriptNameText(effect.m_scriptName));
    out.Add("casterLevel", static_cast<int32_t>(effect.m_casterLevel));
    out.Add("spellPenBonus", static_cast<int32_t>(effect.m_spellPenetrationBonus));
    out.Add("secondaryType", static_cast<int32_t>(effect.m_secondaryType));
    out.Add("sourceID", effect.m_sourceID);
    out.Add("done", effect.m_done);
    return out.text;
}

// A CString member holds one pointer to the characters.
std::string ReadOriginalCString(uint32_t memberAddress)
{
    const char* data = reinterpret_cast<const char*>(static_cast<uintptr_t>(memberAddress));
    return data != nullptr ? std::string(data) : std::string();
}

std::string DescribeOriginalMessage(uint32_t block)
{
    if (block == 0) {
        return "null";
    }
    const uint8_t* message = Pointer(block);
    const uint32_t vtable = Get<uint32_t>(message);
    EffectText out;
    out.Add("target", Get<int32_t>(message + kMessageTargetOffset));
    out.Add("source", Get<int32_t>(message + kMessageSourceOffset));
    if (vtable == kFloatTextVtable) {
        out.text = "floattext " + out.text;
        out.Add("strRef", Get<int32_t>(message + kFloatTextStrRefOffset));
        out.Add("bSpell", static_cast<int>(message[kFloatTextSpellOffset]));
    } else if (vtable == kAddEffectVtable) {
        out.text = "addeffect " + out.text;
        out.Add("effect", OriginalEffectText(Get<uint32_t>(message + kAddEffectPointerOffset)));
    } else if (vtable == kSetVariableVtable) {
        out.text = "setvariable " + out.text;
        out.Add("scope", ReadOriginalCString(Get<uint32_t>(message + kSetVariableScopeOffset)));
        out.Add("name", ReadOriginalCString(Get<uint32_t>(message + kSetVariableNameOffset)));
        out.Add("value", Get<int32_t>(message + kSetVariableValueOffset));
        out.Add("bIncrement", static_cast<int>(message[kSetVariableIncrementOffset]));
        out.Add("dwFlags", Get<int32_t>(message + kSetVariableFlagsOffset));
    } else {
        out.text = "vtable " + AddressText(vtable) + " " + out.text;
    }
    return out.text;
}

std::string DescribeOursMessage(CMessage* message)
{
    const BYTE subType = message->GetMsgSubType();
    EffectText out;
    out.Add("target", message->m_targetId);
    out.Add("source", message->m_sourceId);
    if (subType == CBaldurMessage::MSG_SUBTYPE_CMESSAGE_FLOAT_TEXT) {
        auto* text = static_cast<CMessageFloatText*>(message);
        out.text = "floattext " + out.text;
        out.Add("strRef", static_cast<int32_t>(text->m_strRef));
        out.Add("bSpell", static_cast<int>(text->m_bSpell));
    } else if (subType == CBaldurMessage::MSG_SUBTYPE_CMESSAGE_ADD_EFFECT) {
        auto* effect = static_cast<CMessageAddEffect*>(message);
        out.text = "addeffect " + out.text;
        out.Add("effect", effect->m_effect != nullptr ? OursEffectText(*effect->m_effect) : std::string("null"));
    } else if (subType == 53) { // CMessageSetVariable
        auto* variable = static_cast<CMessageSetVariable*>(message);
        out.text = "setvariable " + out.text;
        out.Add("scope", std::string(static_cast<const char*>(variable->m_sScope)));
        out.Add("name", std::string(static_cast<const char*>(variable->m_sName)));
        out.Add("value", variable->m_nValue);
        out.Add("bIncrement", static_cast<int>(variable->m_bIncrement));
        out.Add("dwFlags", static_cast<int32_t>(variable->m_dwFlags));
    } else {
        out.text = "subtype " + std::to_string(subType) + " " + out.text;
    }
    return out.text;
}

std::string DescribeOriginalMessages(uint8_t* chitin)
{
    std::string text;
    uint8_t* handler = chitin + kOriginalMessageHandlerOffset;
    int count = 0;
    uint32_t node = Get<uint32_t>(handler + kMfcHeadOffset);
    while (node != 0) {
        const uint32_t message = Get<uint32_t>(Pointer(node) + kMfcNodeDataOffset);
        text += (text.empty() ? "" : "; ") + DescribeOriginalMessage(message);
        node = Get<uint32_t>(Pointer(node));
        ++count;
    }
    return std::to_string(count) + " [" + text + "]";
}

std::string DescribeOursMessages(CMessageHandler* handler)
{
    std::string text;
    CMessageHandler* messages = handler;
    const int count = messages->m_messageList.GetCount();
    POSITION pos = messages->m_messageList.GetHeadPosition();
    while (pos != nullptr) {
        text += (text.empty() ? "" : "; ") + DescribeOursMessage(messages->m_messageList.GetNext(pos));
    }
    return std::to_string(count) + " [" + text + "]";
}

// The original's variables: every non-empty slot of m_hashEntries.
std::string DescribeOriginalVariables(uint8_t* game)
{
    const uint8_t* hash = game + kOriginalVariablesOffset;
    const int32_t count = Get<int32_t>(hash + 4);
    const uint8_t* entries = Pointer(Get<uint32_t>(hash + 8));
    std::string text;
    int found = 0;
    std::string lonely;
    for (int32_t i = 0; i < count; ++i) {
        const uint8_t* variable = entries + static_cast<size_t>(i) * kVariableSize;
        const std::string name = ScriptNameText(reinterpret_cast<const char*>(variable));
        if (name.empty()) {
            continue;
        }
        ++found;
        if (name == "RETURN_TO_LONELYWOOD") {
            lonely = " value=" + std::to_string(Get<int32_t>(variable + kVariableIntValueOffset));
        }
    }
    return std::to_string(found) + " entries, RETURN_TO_LONELYWOOD" + (lonely.empty() ? " absent" : lonely);
}

std::string DescribeOursVariables(CInfGame* game)
{
    const CVariableHash& hash = game->m_variables;
    std::string text;
    int found = 0;
    std::string lonely;
    for (int32_t i = 0; i < hash.m_nTableEntries; ++i) {
        const CVariable& variable = hash.m_hashEntries[i];
        const std::string name = ScriptNameText(variable.m_name);
        if (name.empty()) {
            continue;
        }
        ++found;
        if (name == "RETURN_TO_LONELYWOOD") {
            lonely = " value=" + std::to_string(variable.m_intValue);
        }
    }
    return std::to_string(found) + " entries, RETURN_TO_LONELYWOOD" + (lonely.empty() ? " absent" : lonely);
}

void CompareAt(CaseContext& ctx, const std::string& inputs, const char* what, const std::string& original,
    const std::string& ours)
{
    ctx.SetInputs(inputs + ", " + what);
    oracle::Compare(ctx, original, ours);
    ctx.SetInputs(inputs);
}

void CompareAt(CaseContext& ctx, const std::string& inputs, const char* what, int original, int ours)
{
    ctx.SetInputs(inputs + ", " + what);
    oracle::Compare(ctx, original, ours);
    ctx.SetInputs(inputs);
}

// ---------------------------------------------------------------------------
// 0x566520 IcewindCGameEffectFloatText::ApplyEffect (283)

struct FloatTextInput {
    int flags;
    int amount;
    uint32_t spriteId;
    bool registered;
};

std::string Describe(const FloatTextInput& in)
{
    return "flags " + std::to_string(in.flags) + ", amount " + std::to_string(in.amount) + ", sprite id "
        + AddressText(in.spriteId) + (in.registered ? " (registered)" : " (not registered)");
}

void CheckFloatText(CaseContext& ctx, const FloatTextInput& in)
{
    const std::string inputs = Describe(in);
    const CPoint spritePos(10, 20);

    uint32_t originalReturn = 0;
    int32_t originalDone = 0x7FFFFFFF;
    std::string originalMessages;
    ctx.SetInputs(inputs + ": building the original's fixture");
    ctx.CallOriginal([&] {
        OriginalWorld world = BuildOriginalWorld();
        uint8_t* sprite = BuildOriginalSprite(in.spriteId, spritePos, 0, 0);
        if (in.registered) {
            InstallOriginalArray(world.game, { ObjectId(1) }, { sprite });
        }
        uint8_t* effect = OriginalBlock(kOriginalEffectSize);
        Put<int32_t>(effect + kEffectAmountOffset, in.amount);
        Put<int32_t>(effect + kEffectDwFlagsOffset, in.flags);
        Put<int32_t>(effect + kEffectDoneOffset, 0x7FFFFFFF);
        originalReturn = reinterpret_cast<ApplyEffectFn>(kFloatTextApply)(effect, nullptr, sprite);
        originalDone = Get<int32_t>(effect + kEffectDoneOffset);
        originalMessages = DescribeOriginalMessages(world.chitin);
    });

    OursWorld world = BuildOursWorld();
    CGameSprite* sprite = BuildOursSprite(in.spriteId, spritePos, 0, 0);
    if (in.registered) {
        InstallOursArray(world.game, { ObjectId(1) }, { sprite });
    }
    ITEM_EFFECT itemEffect;
    std::memset(&itemEffect, 0, sizeof(itemEffect));
    IcewindCGameEffectFloatText effect(&itemEffect, CPoint(-1, -1), -1, CPoint(-1, -1));
    effect.m_effectAmount = in.amount;
    effect.m_dwFlags = static_cast<DWORD>(in.flags);
    effect.m_done = FALSE;
    const uint32_t oursReturn = effect.ApplyEffect(sprite) ? 1 : 0;
    const int32_t oursDone = effect.m_done;
    const std::string oursMessages = DescribeOursMessages(world.chitin->GetMessageHandler());

    ctx.CountInputs(1);
    CompareAt(ctx, inputs, "return", static_cast<int>(originalReturn), static_cast<int>(oursReturn));
    CompareAt(ctx, inputs, "m_done", static_cast<int>(originalDone), static_cast<int>(oursDone));
    CompareAt(ctx, inputs, "queued messages", originalMessages, oursMessages);
}

void FloatText(CaseContext& ctx)
{
    OurGlobalsReset reset;

    const uint32_t valid = static_cast<uint32_t>(ObjectId(1));
    const FloatTextInput inputs[] = {
        // flags 0 queues, anything else does not.
        { 0, 0, valid, true },
        { 0, 1, valid, true },
        { 0, -1, valid, true },
        { 0, 0x7FFFFFFF, valid, true },
        { 0, static_cast<int>(0x80000000u), valid, true },
        { 1, 7, valid, true },
        { 2, 0, valid, true },
        { -1, -1, valid, true },
        // The target is the sprite id: a registered id shares successfully, an
        // unregistered one early-outs BAD_INDEX, both queue.
        { 0, 5, valid, false },
        { 0, 5, 0, true },
        { 0, 5, 0, false },
        { 0, 5, 0x00020003u, true },
        { 0x7FFFFFFF, -2, 0x00020003u, false },
    };
    for (const FloatTextInput& in : inputs) {
        CheckFloatText(ctx, in);
    }

    // A seeded sweep over flags 0 and non-zero, every amount shape, and a
    // registered/unregistered sprite id.
    uint64_t state = ctx.seed ^ 0x566520ull;
    const int rounds = ctx.iterations < 30 ? 30 : (ctx.iterations > 120 ? 120 : ctx.iterations);
    for (int round = 0; round < rounds; ++round) {
        auto next = [&]() { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };
        FloatTextInput in;
        const uint32_t flagsPick = next() % 4;
        in.flags = flagsPick == 0 ? 0 : flagsPick == 1 ? 1
                                                       : static_cast<int>(next());
        switch (next() % 5) {
        case 0:
            in.amount = 0;
            break;
        case 1:
            in.amount = -1;
            break;
        case 2:
            in.amount = 0x7FFFFFFF;
            break;
        case 3:
            in.amount = static_cast<int>(0x80000000u);
            break;
        default:
            in.amount = static_cast<int>(next());
            break;
        }
        in.registered = next() % 2 == 0;
        in.spriteId = in.registered ? valid : next() & 0x7FFFFFFFu;
        CheckFloatText(ctx, in);
    }
}

// ---------------------------------------------------------------------------
// 0x566580 IcewindCGameEffectMaceOfDisruption::ApplyEffect (284)

struct MaceInput {
    uint8_t race;
    uint8_t level;
    int32_t sourceId;
    uint32_t spellLevel;
    unsigned seed;
};

std::string Describe(const MaceInput& in)
{
    return "race " + std::to_string(in.race) + ", level " + std::to_string(in.level) + ", sourceID "
        + std::to_string(in.sourceId) + ", spellLevel " + std::to_string(in.spellLevel) + ", seed "
        + std::to_string(in.seed);
}

void CheckMace(CaseContext& ctx, const MaceInput& in)
{
    const std::string inputs = Describe(in);
    const CPoint sourcePos(12, 34);
    const CPoint spritePos(5, 6);
    const uint32_t spriteId = static_cast<uint32_t>(ObjectId(1));

    uint32_t originalReturn = 0;
    int32_t originalDone = 0x7FFFFFFF;
    std::string originalMessages;
    int originalNextRand = 0;
    ctx.SetInputs(inputs + ": building the original's fixture");
    ctx.CallOriginal([&] {
        OriginalWorld world = BuildOriginalWorld();
        uint8_t* source = BuildOriginalSprite(static_cast<uint32_t>(ObjectId(0)), sourcePos, 0, 0);
        uint8_t* sprite = BuildOriginalSprite(spriteId, spritePos, in.race, in.level);
        InstallOriginalArray(world.game, { ObjectId(0), ObjectId(1) }, { source, sprite });

        uint8_t* effect = OriginalBlock(kOriginalEffectSize);
        Put<int32_t>(effect + kEffectSpellLevelOffset, static_cast<int32_t>(in.spellLevel));
        Put<int32_t>(effect + kEffectSourceIdOffset, in.sourceId);
        Put<int32_t>(effect + kEffectDoneOffset, 0x7FFFFFFF);

        SeedOriginalRand(in.seed);
        originalReturn = reinterpret_cast<ApplyEffectFn>(kMaceOfDisruptionApply)(effect, nullptr, sprite);
        originalDone = Get<int32_t>(effect + kEffectDoneOffset);
        originalNextRand = OriginalNextRand();
        originalMessages = DescribeOriginalMessages(world.chitin);
    });

    OursWorld world = BuildOursWorld();
    CGameObject* source = BuildOursSprite(static_cast<uint32_t>(ObjectId(0)), sourcePos, 0, 0);
    CGameSprite* sprite = BuildOursSprite(spriteId, spritePos, in.race, in.level);
    InstallOursArray(world.game, { ObjectId(0), ObjectId(1) }, { source, sprite });

    ITEM_EFFECT itemEffect;
    std::memset(&itemEffect, 0, sizeof(itemEffect));
    IcewindCGameEffectMaceOfDisruption effect(&itemEffect, CPoint(-1, -1), in.sourceId, CPoint(-1, -1));
    effect.m_spellLevel = in.spellLevel;
    effect.m_sourceID = in.sourceId;
    effect.m_done = FALSE;
    iwd2r_srand(in.seed);
    const uint32_t oursReturn = effect.ApplyEffect(sprite) ? 1 : 0;
    const int32_t oursDone = effect.m_done;
    const int oursNextRand = iwd2r_rand();
    const std::string oursMessages = DescribeOursMessages(world.chitin->GetMessageHandler());

    ctx.CountInputs(1);
    CompareAt(ctx, inputs, "return", static_cast<int>(originalReturn), static_cast<int>(oursReturn));
    CompareAt(ctx, inputs, "m_done", static_cast<int>(originalDone), static_cast<int>(oursDone));
    CompareAt(ctx, inputs, "next rand", originalNextRand, oursNextRand);
    CompareAt(ctx, inputs, "queued messages", originalMessages, oursMessages);
}

void MaceOfDisruption(CaseContext& ctx)
{
    OurGlobalsReset reset;

    // Races 108 (ghoul), 115 (skeleton) and 167 (undead) take the level
    // ladder; 164 (tanar'ri) is 5%; anything else queues nothing.
    const uint8_t undeadRaces[] = { 108, 115, 167 };
    const uint8_t levels[] = { 0, 1, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 255 };
    std::vector<MaceInput> inputs;
    for (const uint8_t race : undeadRaces) {
        for (const uint8_t level : levels) {
            // Two seeds: one low enough to pass a 5% chance, one high.
            inputs.push_back(MaceInput { race, level, ObjectId(0), 5, 1 });
            inputs.push_back(MaceInput { race, level, ObjectId(0), 0, 12345 });
        }
    }
    inputs.push_back(MaceInput { 164, 1, ObjectId(0), 3, 1 });
    inputs.push_back(MaceInput { 164, 1, ObjectId(0), 3, 42 });
    inputs.push_back(MaceInput { 1, 1, ObjectId(0), 0, 1 });
    inputs.push_back(MaceInput { 0, 20, ObjectId(0), 0, 7 });
    // The source share fails: the whole destroy branch is skipped.
    inputs.push_back(MaceInput { 108, 1, -1, 5, 1 });
    inputs.push_back(MaceInput { 108, 1, -1, 5, 42 });
    inputs.push_back(MaceInput { 164, 1, -1, 5, 1 });

    for (const MaceInput& in : inputs) {
        CheckMace(ctx, in);
    }

    // Sweep the first rand()%100 over 0..99 for a few chance values, then
    // --iterations random configurations.
    for (int seed = 1; seed <= 100; seed += 3) {
        CheckMace(ctx, MaceInput { 108, 7, ObjectId(0), 5, static_cast<unsigned>(seed) });
        CheckMace(ctx, MaceInput { 164, 1, ObjectId(0), 5, static_cast<unsigned>(seed) });
    }
    uint64_t state = ctx.seed ^ 0x566580ull;
    const int rounds = ctx.iterations < 40 ? 40 : (ctx.iterations > 120 ? 120 : ctx.iterations);
    const uint8_t sweepRaces[] = { 108, 115, 167, 164, 1, 0 };
    for (int round = 0; round < rounds; ++round) {
        auto next = [&]() { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };
        MaceInput in;
        in.race = sweepRaces[next() % 6];
        in.level = static_cast<uint8_t>(next() % 15);
        in.sourceId = next() % 4 == 0 ? -1 : ObjectId(0);
        in.spellLevel = next() % 12;
        in.seed = next();
        CheckMace(ctx, in);
    }
}

// ---------------------------------------------------------------------------
// 0x566960 IcewindCGameEffectRodOfSmiting::ApplyEffect (291)

struct RodInput {
    uint8_t race;
    unsigned seed;
    std::string sourceRes;
};

std::string Describe(const RodInput& in)
{
    return "race " + std::to_string(in.race) + ", seed " + std::to_string(in.seed) + ", sourceRes \""
        + in.sourceRes + "\"";
}

void PutResRef(uint8_t* at, const std::string& text)
{
    std::memset(at, 0, 8);
    const size_t length = text.size() < 8 ? text.size() : 8;
    std::memcpy(at, text.data(), length);
}

void CheckRod(CaseContext& ctx, const RodInput& in)
{
    const std::string inputs = Describe(in);
    const CPoint spritePos(7, 8);
    const uint32_t spriteId = static_cast<uint32_t>(ObjectId(1));

    uint32_t originalReturn = 0;
    int32_t originalDone = 0x7FFFFFFF;
    std::string originalMessages;
    int originalNextRand = 0;
    ctx.SetInputs(inputs + ": building the original's fixture");
    ctx.CallOriginal([&] {
        OriginalWorld world = BuildOriginalWorld();
        uint8_t* sprite = BuildOriginalSprite(spriteId, spritePos, in.race, 1);
        InstallOriginalArray(world.game, { ObjectId(1) }, { sprite });

        uint8_t* effect = OriginalBlock(kOriginalEffectSize);
        Put<int32_t>(effect + kEffectSourceIdOffset, ObjectId(0));
        PutResRef(effect + kEffectSourceResOffset, in.sourceRes);
        Put<int32_t>(effect + kEffectDoneOffset, 0x7FFFFFFF);

        SeedOriginalRand(in.seed);
        originalReturn = reinterpret_cast<ApplyEffectFn>(kRodOfSmitingApply)(effect, nullptr, sprite);
        originalDone = Get<int32_t>(effect + kEffectDoneOffset);
        originalNextRand = OriginalNextRand();
        originalMessages = DescribeOriginalMessages(world.chitin);
    });

    OursWorld world = BuildOursWorld();
    CGameSprite* sprite = BuildOursSprite(spriteId, spritePos, in.race, 1);
    InstallOursArray(world.game, { ObjectId(1) }, { sprite });

    ITEM_EFFECT itemEffect;
    std::memset(&itemEffect, 0, sizeof(itemEffect));
    IcewindCGameEffectRodOfSmiting effect(&itemEffect, CPoint(-1, -1), ObjectId(0), CPoint(-1, -1));
    effect.m_sourceID = ObjectId(0);
    PutResRef(const_cast<BYTE*>(effect.m_sourceRes.GetResRef()), in.sourceRes);
    effect.m_done = FALSE;
    iwd2r_srand(in.seed);
    const uint32_t oursReturn = effect.ApplyEffect(sprite) ? 1 : 0;
    const int32_t oursDone = effect.m_done;
    const int oursNextRand = iwd2r_rand();
    const std::string oursMessages = DescribeOursMessages(world.chitin->GetMessageHandler());

    ctx.CountInputs(1);
    CompareAt(ctx, inputs, "return", static_cast<int>(originalReturn), static_cast<int>(oursReturn));
    CompareAt(ctx, inputs, "m_done", static_cast<int>(originalDone), static_cast<int>(oursDone));
    CompareAt(ctx, inputs, "next rand", originalNextRand, oursNextRand);
    CompareAt(ctx, inputs, "queued messages", originalMessages, oursMessages);
}

void RodOfSmiting(CaseContext& ctx)
{
    OurGlobalsReset reset;

    std::vector<RodInput> inputs;
    // Golem (156): the 5% death roll, then the 1d8+3 damage arm. Tanar'ri
    // (164): the 5% 8d3 arm. Other races draw no rand at all.
    for (int seed = 1; seed <= 100; seed += 3) {
        inputs.push_back(RodInput { 156, static_cast<unsigned>(seed), "RODSMIT1" });
        inputs.push_back(RodInput { 164, static_cast<unsigned>(seed), "RODSMIT1" });
    }
    inputs.push_back(RodInput { 1, 1, "RODSMIT1" });
    inputs.push_back(RodInput { 0, 42, "RODSMIT1" });
    inputs.push_back(RodInput { 108, 12345, "RODSMIT1" });
    inputs.push_back(RodInput { 156, 7, "" });
    inputs.push_back(RodInput { 156, 7, "ABCDEFGH" });
    inputs.push_back(RodInput { 164, 7, "spwi112" });
    for (const RodInput& in : inputs) {
        CheckRod(ctx, in);
    }

    uint64_t state = ctx.seed ^ 0x566960ull;
    const int rounds = ctx.iterations < 40 ? 40 : (ctx.iterations > 120 ? 120 : ctx.iterations);
    const uint8_t sweepRaces[] = { 156, 164, 1, 0, 108, 199 };
    const char* const resrefs[] = { "RODSMIT1", "", "ABCDEFGH", "spwi112", "RODSMIT" };
    for (int round = 0; round < rounds; ++round) {
        auto next = [&]() { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };
        RodInput in;
        in.race = sweepRaces[next() % 6];
        in.seed = next();
        in.sourceRes = resrefs[next() % 5];
        CheckRod(ctx, in);
    }
}

// ---------------------------------------------------------------------------
// 0x567230 IcewindCGameEffectSetGlobal::ApplyEffect (296)

struct SetGlobalInput {
    int32_t amount;
    int preseed; // 0: empty hash, 1: the key present, 2: the key plus others
    unsigned seed;
};

std::string Describe(const SetGlobalInput& in)
{
    return "amount " + std::to_string(in.amount) + ", preseed " + std::to_string(in.preseed) + ", seed "
        + std::to_string(in.seed);
}

void OriginalPreseedVariables(uint8_t* game, int preseed)
{
    uint8_t* hash = OriginalHash(game);
    if (preseed >= 1) {
        OriginalAddKey(hash, "RETURN_TO_LONELYWOOD", 41);
    }
    if (preseed >= 2) {
        OriginalAddKey(hash, "CHAPTER", 2);
        OriginalAddKey(hash, "AR1000_VISITED", 1);
    }
}

void CheckSetGlobal(CaseContext& ctx, const SetGlobalInput& in)
{
    const std::string inputs = Describe(in);
    const uint32_t spriteId = static_cast<uint32_t>(ObjectId(1));

    uint32_t originalReturn = 0;
    int32_t originalDone = 0x7FFFFFFF;
    std::string originalMessages;
    std::string originalVariables;
    ctx.SetInputs(inputs + ": building the original's fixture");
    ctx.CallOriginal([&] {
        OriginalWorld world = BuildOriginalWorld();
        OriginalPreseedVariables(world.game, in.preseed);
        uint8_t* sprite = BuildOriginalSprite(spriteId, CPoint(1, 2), 0, 0);
        InstallOriginalArray(world.game, { ObjectId(1) }, { sprite });

        uint8_t* effect = OriginalBlock(kOriginalEffectSize);
        Put<int32_t>(effect + kEffectAmountOffset, in.amount);
        Put<int32_t>(effect + kEffectDwFlagsOffset, 0);
        Put<int32_t>(effect + kEffectDoneOffset, 0x7FFFFFFF);

        originalReturn = reinterpret_cast<ApplyEffectFn>(kSetGlobalApply)(effect, nullptr, sprite);
        originalDone = Get<int32_t>(effect + kEffectDoneOffset);
        originalMessages = DescribeOriginalMessages(world.chitin);
        originalVariables = DescribeOriginalVariables(world.game);
    });

    OursWorld world = BuildOursWorld();
    new (&world.game->m_variables) CVariableHash(512);
    if (in.preseed >= 1) {
        CVariable variable;
        std::memset(&variable, 0, sizeof(variable));
        variable.SetName(CString("RETURN_TO_LONELYWOOD"));
        variable.m_intValue = 41;
        world.game->m_variables.AddKey(variable);
    }
    if (in.preseed >= 2) {
        CVariable variable;
        std::memset(&variable, 0, sizeof(variable));
        variable.SetName(CString("CHAPTER"));
        variable.m_intValue = 2;
        world.game->m_variables.AddKey(variable);
        CVariable visited;
        std::memset(&visited, 0, sizeof(visited));
        visited.SetName(CString("AR1000_VISITED"));
        visited.m_intValue = 1;
        world.game->m_variables.AddKey(visited);
    }
    CGameSprite* sprite = BuildOursSprite(spriteId, CPoint(1, 2), 0, 0);
    InstallOursArray(world.game, { ObjectId(1) }, { sprite });

    ITEM_EFFECT itemEffect;
    std::memset(&itemEffect, 0, sizeof(itemEffect));
    IcewindCGameEffectSetGlobal effect(&itemEffect, CPoint(-1, -1), -1, CPoint(-1, -1));
    effect.m_effectAmount = in.amount;
    effect.m_dwFlags = 0;
    effect.m_done = FALSE;
    const uint32_t oursReturn = effect.ApplyEffect(sprite) ? 1 : 0;
    const int32_t oursDone = effect.m_done;
    const std::string oursMessages = DescribeOursMessages(world.chitin->GetMessageHandler());
    const std::string oursVariables = DescribeOursVariables(world.game);

    ctx.CountInputs(1);
    CompareAt(ctx, inputs, "return", static_cast<int>(originalReturn), static_cast<int>(oursReturn));
    CompareAt(ctx, inputs, "m_done", static_cast<int>(originalDone), static_cast<int>(oursDone));
    CompareAt(ctx, inputs, "variables", originalVariables, oursVariables);
    CompareAt(ctx, inputs, "queued messages", originalMessages, oursMessages);
}

void SetGlobal(CaseContext& ctx)
{
    OurGlobalsReset reset;

    const int32_t amounts[] = { 0, 1, -1, 42, 0x7FFFFFFF, static_cast<int32_t>(0x80000000u) };
    std::vector<SetGlobalInput> inputs;
    for (const int32_t amount : amounts) {
        for (int preseed = 0; preseed <= 2; ++preseed) {
            inputs.push_back(SetGlobalInput { amount, preseed, 1 });
        }
    }
    for (const SetGlobalInput& in : inputs) {
        CheckSetGlobal(ctx, in);
    }

    uint64_t state = ctx.seed ^ 0x567230ull;
    const int rounds = ctx.iterations < 30 ? 30 : (ctx.iterations > 120 ? 120 : ctx.iterations);
    for (int round = 0; round < rounds; ++round) {
        auto next = [&]() { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };
        SetGlobalInput in;
        switch (next() % 4) {
        case 0:
            in.amount = 0;
            break;
        case 1:
            in.amount = -1;
            break;
        case 2:
            in.amount = 0x7FFFFFFF;
            break;
        default:
            in.amount = static_cast<int32_t>(next());
            break;
        }
        in.preseed = static_cast<int>(next() % 3);
        in.seed = next();
        CheckSetGlobal(ctx, in);
    }
}

} // namespace

ORACLE_CASE("effects_queued/float_text", FloatText);
ORACLE_CASE("effects_queued/mace_of_disruption", MaceOfDisruption);
ORACLE_CASE("effects_queued/rod_of_smiting", RodOfSmiting);
ORACLE_CASE("effects_queued/set_global", SetGlobal);

// The immunity-appending effects, the original's against ours:
//
//   0x4BE9A0 CGameEffectApplyEffectEquipItem::ApplyEffect      (opcode 182)
//   0x4BEB60 CGameEffectApplyEffectEquipItemType::ApplyEffect  (opcode 183)
//   0x4BFE20 CGameEffectImmunitySpell::ApplyEffect             (opcodes 206/290)
//   0x564200 IcewindCGameEffectImmunityToResource::ApplyEffect (opcode 258)
//
// 0x564200 builds the inserted string from the resref at effect+0x90
// (m_sourceRes, `lea ecx,[esi+0x90]` at 0x56424B); its mode-1 variable lookup
// reads +0x2C (m_res, 0x5642E9). The earlier probe of this row was a finding
// (ours inserted +0x2C); src now matches and the row is registered below.
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// The first two allocate a CImmunitiesItemEquip (+0xBB0 = the derived stats'
// field_290) or a CImmunitiesItemTypeEquip (+0xBCC = field_2AC) and AddTail it
// to that list; with an empty m_res2/m_res no key lookup happens, so the entry
// (its item resref or type, the -1/m_effectAmount error and the NULL decoded
// effect) and the list are all hand-buildable on both sides. The original's
// CObList needs m_nBlockSize (+0x18) seeded to 10. 0x4BFE20 inserts a
// resref into a std::set<std::string> at +0xD90 (the derived stats'
// m_resourceImmunities, derived +0x470): the empty resource sets m_done and
// inserts nothing, a non-empty one inserts. That MSVC6 _Tree is built as an
// empty tree - a 0x20-byte header node whose _Left/_Right are itself and whose
// _Parent is the original's global nil node (0x8D13E8) - with the set's
// _Myhead (+0x04) pointed at it and _Mysize (+0x0C) zero; the value is walked
// back through node+0x10 (pointer) and node+0x14 (length). Ours has a
// placement-new std::set, a placement-new list and members set by name.
//
// Calling convention (objdump of the vanilla exe): __thiscall(this = effect,
// CGameSprite*), `ret 4`, BOOL in eax; called through a __fastcall pointer
// whose edx argument is unused.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CGameEffect.h"
#include "CGameSprite.h"
#include "IcewindCGameEffects.h"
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
#include <set>
#include <string>
#include <vector>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;

using ApplyEffectFn = int32_t(__fastcall*)(void* self, void* edx, void* sprite);

constexpr uintptr_t kApplyEquipItem = 0x4BE9A0;
constexpr uintptr_t kApplyEquipItemType = 0x4BEB60;
constexpr uintptr_t kImmunitySpell = 0x4BFE20;
constexpr uintptr_t kImmunityToResource = 0x564200;

// The original's sizeof(CGameSprite).
constexpr size_t kSpriteBlockSize = 0xA000;
// sizeof(CGameEffect) and the members these bodies read.
constexpr size_t kEffectBlockSize = 0x190;
constexpr size_t kEffectIDOffset = 0x0C;
constexpr size_t kEffectAmountOffset = 0x18;
constexpr size_t kEffectDwFlagsOffset = 0x1C;
constexpr size_t kEffectResOffset = 0x2C;
constexpr size_t kEffectSourceResOffset = 0x90;
constexpr size_t kEffectSecondaryTypeOffset = 0xCC;
constexpr size_t kEffectDoneOffset = 0x110;

// The two lists: sprite + 0xBB0 = derived + 0x290 (CImmunitiesItemEquipList)
// and sprite + 0xBCC = derived + 0x2AC (CImmunitiesItemTypeEquipList).
constexpr size_t kEquipListOffset = 0xBB0;
constexpr size_t kEquipTypeListOffset = 0xBCC;
// MFC CObList: head +0x04, count +0x0C, node block size +0x18; a node carries
// its data pointer at +0x08 and its next node at +0.
constexpr size_t kMfcListHeadOffset = 0x04;
constexpr size_t kMfcListCountOffset = 0x0C;
constexpr size_t kMfcListBlockSizeOffset = 0x18;
constexpr size_t kMfcNodeDataOffset = 0x08;
constexpr int32_t kMfcListBlockSize = 10;

// CImmunitiesItemEquip: m_res (8 bytes) +0, m_error +8, m_pEffect +0xC.
constexpr size_t kEquipEntryResOffset = 0x00;
constexpr size_t kEquipEntryErrorOffset = 0x08;
constexpr size_t kEquipEntryEffectOffset = 0x0C;
// CImmunitiesItemTypeEquip: m_type +0, m_error +4, m_pEffect +8.
constexpr size_t kEquipTypeEntryErrorOffset = 0x04;
constexpr size_t kEquipTypeEntryEffectOffset = 0x08;

// The derived stats' m_resourceImmunities std::set<std::string>: sprite+0xD90
// = derived +0x470. VC6 _Tree: _Myhead at +0x04 and _Mysize at +0x0C; a node
// is _Left +0, _Parent +4, _Right +8, the TString value +0xC with its pointer
// at +0x10 and length at +0x14, and the color/_Isnil dword at +0x1C.
constexpr size_t kResourceImmunitiesOffset = 0xD90;
constexpr size_t kSetBytes = 0x10;
constexpr size_t kSetHeadOffset = 0x04;
constexpr size_t kSetSizeOffset = 0x0C;
constexpr size_t kSetNodeSize = 0x20;
constexpr size_t kSetNodeLeftOffset = 0x00;
constexpr size_t kSetNodeParentOffset = 0x04;
constexpr size_t kSetNodeRightOffset = 0x08;
constexpr size_t kSetNodeTextOffset = 0x10;
constexpr size_t kSetNodeLengthOffset = 0x14;
constexpr size_t kSetNodeFlagsOffset = 0x1C;
// The original's global nil _Tree node pointer, created by the first _Tree
// construction and kept across the runner's .data restores.
constexpr uintptr_t kOriginalNilNode = 0x8D13E8;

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

// A resref is 8 bytes, NUL padded.
void PutResRef(uint8_t* at, const char* text)
{
    std::memset(at, 0, 8);
    const size_t length = std::strlen(text);
    std::memcpy(at, text, length < 8 ? length : 8);
}

// The original's fixture effect is a zeroed block whose resref bytes are put
// in as they are, while ours is a real object whose constructor has already
// run CResRef::operator=(BYTE*), which uppercases. Overwrite the member with
// the same raw bytes so both sides read the same field.
void SetRawResRef(CResRef& resRef, const char* text)
{
    uint8_t bytes[8];
    PutResRef(bytes, text);
    std::memcpy(const_cast<BYTE*>(resRef.GetResRef()), bytes, sizeof(bytes));
}

std::string HexBytes(const uint8_t* at, size_t count)
{
    const char digits[] = "0123456789ABCDEF";
    std::string text;
    for (size_t i = 0; i < count; ++i) {
        text += digits[at[i] >> 4];
        text += digits[at[i] & 0xF];
    }
    return text;
}

std::string NullOrSet(const uint8_t* pointer)
{
    return pointer == nullptr ? "null" : "set";
}

CGameSprite* NewOurSprite()
{
    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CGameSprite)));
    std::memset(storage, 0, sizeof(CGameSprite));
    return reinterpret_cast<CGameSprite*>(storage);
}

//
// 0x4BE9A0 CGameEffectApplyEffectEquipItem::ApplyEffect
//

struct EquipItemInput {
    const char* first;
    const char* second; // nullptr: one call
};

const EquipItemInput kEquipItemInputs[] = {
    { "00SWDL01", nullptr },
    { "AX1H01", nullptr },
    { "", nullptr },
    { "spwi112", nullptr },
    { "SPWI112", nullptr },
    { "00SWDL01", "AX1H01" },
    { "00SWDL01", "00SWDL01" },
    { "", "00SWDL01" },
};

std::string OriginalEquipItemEntries(const uint8_t* sprite)
{
    const uint8_t* list = sprite + kEquipListOffset;
    std::string text = "count " + std::to_string(ReadI32(list + kMfcListCountOffset));
    const uint8_t* node = ReadPtr(list + kMfcListHeadOffset);
    while (node != nullptr) {
        const uint8_t* entry = ReadPtr(node + kMfcNodeDataOffset);
        if (entry == nullptr) {
            text += " [null entry]";
            break;
        }
        text += " [res " + HexBytes(entry + kEquipEntryResOffset, 8) + ", error "
            + std::to_string(ReadI32(entry + kEquipEntryErrorOffset)) + ", effect "
            + NullOrSet(ReadPtr(entry + kEquipEntryEffectOffset)) + "]";
        node = ReadPtr(node);
    }
    return text;
}

std::string OursEquipItemEntries(const CGameSprite* sprite)
{
    const CImmunitiesItemEquipList& list = sprite->m_derivedStats.field_290;
    std::string text = "count " + std::to_string(list.GetCount());
    POSITION position = list.GetHeadPosition();
    while (position != nullptr) {
        const CImmunitiesItemEquip* entry = list.GetNext(position);
        text += " [res " + HexBytes(entry->m_res.GetResRef(), 8) + ", error " + std::to_string(static_cast<int32_t>(entry->m_error))
            + ", effect " + (entry->m_pEffect == nullptr ? "null" : "set") + "]";
    }
    return text;
}

void CheckApplyEquipItem(CaseContext& ctx, const EquipItemInput& in)
{
    ctx.SetInputs(std::string("m_res \"") + in.first + "\""
        + (in.second != nullptr ? std::string(", second \"") + in.second + "\"" : ""));

    auto* ours = NewOurSprite();
    new (&ours->m_derivedStats.field_290) CImmunitiesItemEquipList();

    const char* resrefs[2] = { in.first, in.second };
    const int calls = in.second != nullptr ? 2 : 1;
    int32_t oursReturns[2] = { 0, 0 };
    int32_t oursDone = 0;
    for (int i = 0; i < calls; ++i) {
        ITEM_EFFECT itemEffect;
        std::memset(&itemEffect, 0, sizeof(itemEffect));
        auto* effect = new CGameEffectApplyEffectEquipItem(&itemEffect, CPoint(0, 0), 0, CPoint(0, 0));
        SetRawResRef(effect->m_res, resrefs[i]);
        oursReturns[i] = effect->ApplyEffect(ours);
        oursDone = effect->m_done;
    }
    const std::string oursEntries = OursEquipItemEntries(ours);

    int32_t originalReturns[2] = { 0, 0 };
    int32_t originalDone = 0;
    std::string originalEntries;
    ctx.CallOriginal([&] {
        auto* sprite = OriginalBlock(kSpriteBlockSize);
        WriteI32(sprite + kEquipListOffset + kMfcListBlockSizeOffset, kMfcListBlockSize);
        for (int i = 0; i < calls; ++i) {
            auto* effect = OriginalBlock(kEffectBlockSize);
            PutResRef(effect + kEffectResOffset, resrefs[i]);
            originalReturns[i] = reinterpret_cast<ApplyEffectFn>(kApplyEquipItem)(effect, nullptr, sprite);
            originalDone = ReadI32(effect + kEffectDoneOffset);
        }
        originalEntries = OriginalEquipItemEntries(sprite);
    });

    ctx.CountInputs(1);
    for (int i = 0; i < calls; ++i) {
        const std::string inputs = ctx.Inputs();
        ctx.SetInputs(inputs + ", call " + std::to_string(i + 1));
        oracle::Compare(ctx, originalReturns[i], oursReturns[i]);
        ctx.SetInputs(inputs);
    }
    const std::string inputs = ctx.Inputs();
    ctx.SetInputs(inputs + ", m_done");
    oracle::Compare(ctx, originalDone, oursDone);
    ctx.SetInputs(inputs + ", field_290");
    oracle::Compare(ctx, originalEntries, oursEntries);
    ctx.SetInputs(inputs);
}

//
// 0x4BEB60 CGameEffectApplyEffectEquipItemType::ApplyEffect
//

struct EquipTypeInput {
    uint32_t type;
    int32_t error;
    uint32_t secondType;
    int32_t secondError;
    bool second;
};

const EquipTypeInput kEquipTypeInputs[] = {
    { 0, 0, 0, 0, false },
    { 1, 0, 0, 0, false },
    { 0xFFFFFFFFu, static_cast<int32_t>(0xFFFFFFFFu), 0, 0, false },
    { 0x12345678, -2, 0, 0, false },
    { 0, 1, 1, 0, true },
    { 0x10, 7, 0, 0, true },
    { 0xFFFFFFFFu, -1, 0xFFFFFFFFu, -1, true },
};

std::string OriginalEquipTypeEntries(const uint8_t* sprite)
{
    const uint8_t* list = sprite + kEquipTypeListOffset;
    std::string text = "count " + std::to_string(ReadI32(list + kMfcListCountOffset));
    const uint8_t* node = ReadPtr(list + kMfcListHeadOffset);
    while (node != nullptr) {
        const uint8_t* entry = ReadPtr(node + kMfcNodeDataOffset);
        if (entry == nullptr) {
            text += " [null entry]";
            break;
        }
        text += " [type " + std::to_string(ReadU32(entry)) + ", error "
            + std::to_string(ReadI32(entry + kEquipTypeEntryErrorOffset)) + ", effect "
            + NullOrSet(ReadPtr(entry + kEquipTypeEntryEffectOffset)) + "]";
        node = ReadPtr(node);
    }
    return text;
}

std::string OursEquipTypeEntries(const CGameSprite* sprite)
{
    const CImmunitiesItemTypeEquipList& list = sprite->m_derivedStats.field_2AC;
    std::string text = "count " + std::to_string(list.GetCount());
    POSITION position = list.GetHeadPosition();
    while (position != nullptr) {
        const CImmunitiesItemTypeEquip* entry = list.GetNext(position);
        text += " [type " + std::to_string(entry->m_type) + ", error " + std::to_string(static_cast<int32_t>(entry->m_error))
            + ", effect " + (entry->m_pEffect == nullptr ? "null" : "set") + "]";
    }
    return text;
}

void CheckApplyEquipItemType(CaseContext& ctx, const EquipTypeInput& in)
{
    ctx.SetInputs("type " + std::to_string(in.type) + ", error " + std::to_string(in.error)
        + (in.second ? ", second type " + std::to_string(in.secondType) + ", second error "
                    + std::to_string(in.secondError)
                     : ""));

    auto* ours = NewOurSprite();
    new (&ours->m_derivedStats.field_2AC) CImmunitiesItemTypeEquipList();

    const int calls = in.second ? 2 : 1;
    int32_t oursReturns[2] = { 0, 0 };
    int32_t oursDone = 0;
    for (int i = 0; i < calls; ++i) {
        ITEM_EFFECT itemEffect;
        std::memset(&itemEffect, 0, sizeof(itemEffect));
        itemEffect.effectAmount = i == 0 ? in.error : in.secondError;
        itemEffect.dwFlags = i == 0 ? in.type : in.secondType;
        auto* effect = new CGameEffectApplyEffectEquipItemType(&itemEffect, CPoint(0, 0), 0, CPoint(0, 0));
        oursReturns[i] = effect->ApplyEffect(ours);
        oursDone = effect->m_done;
    }
    const std::string oursEntries = OursEquipTypeEntries(ours);

    int32_t originalReturns[2] = { 0, 0 };
    int32_t originalDone = 0;
    std::string originalEntries;
    ctx.CallOriginal([&] {
        auto* sprite = OriginalBlock(kSpriteBlockSize);
        WriteI32(sprite + kEquipTypeListOffset + kMfcListBlockSizeOffset, kMfcListBlockSize);
        for (int i = 0; i < calls; ++i) {
            auto* effect = OriginalBlock(kEffectBlockSize);
            WriteI32(effect + kEffectAmountOffset, i == 0 ? in.error : in.secondError);
            WriteU32(effect + kEffectDwFlagsOffset, i == 0 ? in.type : in.secondType);
            // m_res stays empty: the EFF file lookup is the missing-resource path.
            originalReturns[i] = reinterpret_cast<ApplyEffectFn>(kApplyEquipItemType)(effect, nullptr, sprite);
            originalDone = ReadI32(effect + kEffectDoneOffset);
        }
        originalEntries = OriginalEquipTypeEntries(sprite);
    });

    ctx.CountInputs(1);
    for (int i = 0; i < calls; ++i) {
        const std::string inputs = ctx.Inputs();
        ctx.SetInputs(inputs + ", call " + std::to_string(i + 1));
        oracle::Compare(ctx, originalReturns[i], oursReturns[i]);
        ctx.SetInputs(inputs);
    }
    const std::string inputs = ctx.Inputs();
    ctx.SetInputs(inputs + ", m_done");
    oracle::Compare(ctx, originalDone, oursDone);
    ctx.SetInputs(inputs + ", field_2AC");
    oracle::Compare(ctx, originalEntries, oursEntries);
    ctx.SetInputs(inputs);
}

//
// 0x4BFE20 CGameEffectImmunitySpell::ApplyEffect
//

struct SetCall {
    const char* res;
    const char* sourceRes;
};

struct SetInput {
    SetCall first;
    SetCall second;
    bool two;
};

// m_dwFlags 0 skips the mode-1 variable lookup (and, for 0x4BFE20, makes
// Evaluate return FALSE without touching the sprite); m_secondaryType 0 skips
// the item/spell feedback. So the resource-set insert and the empty-resource
// m_done are all that runs.
const SetInput kSetInputs[] = {
    { { "SPWI112", "" }, { "", "" }, false },
    { { "", "SPWI112" }, { "", "" }, false },
    { { "SPWI112", "SPWI112" }, { "", "" }, false },
    { { "SPWI112", "SPPR101" }, { "", "" }, false },
    { { "SPWI112", "" }, { "SPWI112", "" }, true },
    { { "SPWI112", "" }, { "SPPR101", "" }, true },
    { { "spwi112", "" }, { "SPWI112", "" }, true },
    { { "", "" }, { "", "" }, false },
    { { "SPWI1", "" }, { "", "" }, false },
    { { "SPWI112", "" }, { "SPWI112", "" }, true },
};

uint32_t OriginalNilNodePointer()
{
    uint32_t value = 0;
    std::memcpy(&value, reinterpret_cast<const void*>(static_cast<uintptr_t>(kOriginalNilNode)), sizeof(value));
    return value;
}

// The empty MSVC6 _Tree the insert expects: a header node whose _Left/_Right
// are itself, its _Parent the original's nil node, the color/_Isnil dword 0;
// the set's _Myhead points at it and _Mysize is zero.
void BuildOriginalEmptySet(uint8_t* sprite)
{
    const uint32_t nil = OriginalNilNodePointer();
    uint8_t* header = OriginalBlock(kSetNodeSize);
    WriteU32(header + kSetNodeLeftOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(header)));
    WriteU32(header + kSetNodeParentOffset, nil);
    WriteU32(header + kSetNodeRightOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(header)));
    WriteU32(header + kSetNodeFlagsOffset, 0);
    uint8_t* set = sprite + kResourceImmunitiesOffset;
    std::memset(set, 0, kSetBytes);
    WriteU32(set + kSetHeadOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(header)));
}

void CollectSetNode(const uint8_t* node, const uint8_t* nil, std::vector<std::string>& values)
{
    if (node == nil) {
        return;
    }
    CollectSetNode(ReadPtr(node + kSetNodeLeftOffset), nil, values);
    const uint8_t* text = ReadPtr(node + kSetNodeTextOffset);
    const size_t length = ReadU32(node + kSetNodeLengthOffset);
    values.push_back(text != nullptr ? std::string(reinterpret_cast<const char*>(text), length) : std::string());
    CollectSetNode(ReadPtr(node + kSetNodeRightOffset), nil, values);
}

std::string OriginalResourceImmunities(const uint8_t* sprite)
{
    const uint8_t* set = sprite + kResourceImmunitiesOffset;
    const auto* nil = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(OriginalNilNodePointer()));
    std::vector<std::string> values;
    const uint8_t* header = ReadPtr(set + kSetHeadOffset);
    if (header != nullptr) {
        CollectSetNode(ReadPtr(header + kSetNodeParentOffset), nil, values);
    }
    std::string text = "size " + std::to_string(ReadI32(set + kSetSizeOffset));
    for (const std::string& value : values) {
        text += " [" + value + "]";
    }
    return text;
}

std::string OursResourceImmunities(const CGameSprite* sprite)
{
    const std::set<std::string>& set = sprite->m_derivedStats.m_resourceImmunities;
    std::string text = "size " + std::to_string(set.size());
    for (const std::string& value : set) {
        text += " [" + value + "]";
    }
    return text;
}

// MakeEffect builds ours; icewind selects the 0x564200 class.
CGameEffect* NewOurSetEffect(bool icewind, const SetCall& call)
{
    ITEM_EFFECT itemEffect;
    std::memset(&itemEffect, 0, sizeof(itemEffect));
    itemEffect.effectID = static_cast<WORD>(icewind ? 258 : 290);
    itemEffect.dwFlags = 0;

    CGameEffect* effect;
    if (icewind) {
        effect = new IcewindCGameEffectImmunityToResource(&itemEffect, CPoint(0, 0), 0, CPoint(0, 0));
    } else {
        effect = new CGameEffectImmunitySpell(&itemEffect, CPoint(0, 0), 0, CPoint(0, 0));
    }
    effect->m_secondaryType = 0;
    SetRawResRef(effect->m_res, call.res);
    SetRawResRef(effect->m_sourceRes, call.sourceRes);
    return effect;
}

void CheckSetInsert(CaseContext& ctx, uintptr_t applyEffect, bool icewind, const SetInput& in)
{
    ctx.SetInputs("m_res \"" + std::string(in.first.res) + "\", m_sourceRes " + std::string("\"")
        + in.first.sourceRes + "\""
        + (in.two ? std::string(", second m_res \"") + in.second.res + "\", second m_sourceRes \""
                    + in.second.sourceRes + "\""
                  : ""));

    auto* ours = NewOurSprite();
    new (&ours->m_derivedStats.m_resourceImmunities) std::set<std::string>();

    const SetCall calls[2] = { in.first, in.second };
    const int callCount = in.two ? 2 : 1;
    int32_t oursReturns[2] = { 0, 0 };
    int32_t oursDone[2] = { 0, 0 };
    for (int i = 0; i < callCount; ++i) {
        CGameEffect* effect = NewOurSetEffect(icewind, calls[i]);
        oursReturns[i] = effect->ApplyEffect(ours);
        oursDone[i] = effect->m_done;
    }
    const std::string oursSet = OursResourceImmunities(ours);

    int32_t originalReturns[2] = { 0, 0 };
    int32_t originalDone[2] = { 0, 0 };
    std::string originalSet;
    ctx.CallOriginal([&] {
        auto* sprite = OriginalBlock(kSpriteBlockSize);
        BuildOriginalEmptySet(sprite);
        for (int i = 0; i < callCount; ++i) {
            auto* effect = OriginalBlock(kEffectBlockSize);
            WriteU32(effect + kEffectIDOffset, static_cast<uint32_t>(icewind ? 258u : 290u));
            WriteI32(effect + kEffectDwFlagsOffset, 0);
            WriteU32(effect + kEffectSecondaryTypeOffset, 0);
            PutResRef(effect + kEffectResOffset, calls[i].res);
            PutResRef(effect + kEffectSourceResOffset, calls[i].sourceRes);
            originalReturns[i] = reinterpret_cast<ApplyEffectFn>(applyEffect)(effect, nullptr, sprite);
            originalDone[i] = ReadI32(effect + kEffectDoneOffset);
        }
        originalSet = OriginalResourceImmunities(sprite);
    });

    ctx.CountInputs(1);
    for (int i = 0; i < callCount; ++i) {
        const std::string inputs = ctx.Inputs();
        ctx.SetInputs(inputs + ", call " + std::to_string(i + 1));
        oracle::Compare(ctx, originalReturns[i], oursReturns[i]);
        ctx.SetInputs(inputs + ", call " + std::to_string(i + 1) + " m_done");
        oracle::Compare(ctx, originalDone[i], oursDone[i]);
        ctx.SetInputs(inputs);
    }
    const std::string inputs = ctx.Inputs();
    ctx.SetInputs(inputs + ", m_resourceImmunities");
    oracle::Compare(ctx, originalSet, oursSet);
    ctx.SetInputs(inputs);
}

void RunEquipItem(CaseContext& ctx)
{
    for (const EquipItemInput& in : kEquipItemInputs) {
        CheckApplyEquipItem(ctx, in);
    }
}

void RunEquipItemType(CaseContext& ctx)
{
    for (const EquipTypeInput& in : kEquipTypeInputs) {
        CheckApplyEquipItemType(ctx, in);
    }
}

void RunImmunitySpell(CaseContext& ctx)
{
    for (const SetInput& in : kSetInputs) {
        CheckSetInsert(ctx, kImmunitySpell, false, in);
    }
}

void RunImmunityToResource(CaseContext& ctx)
{
    for (const SetInput& in : kSetInputs) {
        CheckSetInsert(ctx, kImmunityToResource, true, in);
    }
}

} // namespace

ORACLE_CASE("effect_immunities/apply_equip_item", RunEquipItem);
ORACLE_CASE("effect_immunities/apply_equip_item_type", RunEquipItemType);
ORACLE_CASE("effect_immunities/immunity_spell", RunImmunitySpell);
ORACLE_CASE("effect_immunities/immunity_to_resource", RunImmunityToResource);

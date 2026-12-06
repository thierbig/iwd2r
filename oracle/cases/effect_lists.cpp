// CGameEffectList::RemoveAllOfType (0x4C08E0) and
// IcewindCGameEffectRemoveEffectOfResource::ApplyEffect (0x563A20), the
// original's against ours.
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// RemoveAllOfType. The original walks an MFC CObList (28-byte CPtrList header
// 0x7FBE4E's AddTail builds; `sizeof(CGameEffectList)` is 0x2C with m_posNext
// at +0x1C), filters each effect by `(WORD)effectID == +0xC` and by the
// runtime dword at +0x1C (m_dwFlags in our layout: CGameEffectBase has no
// vtable, so the member headers sit one pointer below the runtime offsets -
// the opcode match at +0xC = m_effectID fixes the shift), then
// CPtrList_RemoveAt + OnRemove (vtable +0x24) + scalar deleting dtor (vtable
// +0). Both are fake vtable slots here: stubs that only record the call, so
// the original's blocks are leaked rather than freed.
//
// Ours is a real CGameEffectList of recording CGameEffect subclasses. Both
// get the same effects at the same list order and the same posLeave node
// (NULL, head, middle or tail, mapped to each side's own node addresses).
// Compared: the surviving effect ids in order, GetCount, whether m_posNext
// was written and which node it names, and the OnRemove and dtor call order.
//
// The second filter compares the argument against the effect's m_dwFlags
// (fixed in src/CGameEffectList.cpp: the runtime +0x1C is m_dwFlags, not
// m_effectAmount at +0x18; 0x4C0941), so the probe inputs where the two
// fields differ are compared like the rest and are that fix's regression
// test. The node-to-leave dangling-pointer behaviour (the original removes
// the skipped node and leaves the matching effect's node dangling; the port
// deliberately removes the effect's own node, ruling P4-10) is not driven:
// every compared input keeps the effect right after posLeave out of the match.
//
// ApplyEffect (0x563A20). The original reads the effect's m_res (+0x2C) and
// m_dwFlags (+0x1C), then for list 0 (sprite +0x54FA) when the type is 0 or 1
// and list 1 (sprite +0x5526) when it is 0 or 2, walks the MFC list comparing
// the lowercased resrefs and removes + deletes every effect whose
// lowercased m_sourceRes (+0x90) equals it; then writes m_done (+0x110) and
// returns 1. Ours is the same port over a zeroed CGameSprite block whose two
// CGameEffectList members are placement-newed. Compared: the return, m_done,
// the surviving ids per list, the counts and the dtor order.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CChitin.h"
#include "CGameEffect.h"
#include "CGameEffectList.h"
#include "CGameSprite.h"
#include "IcewindCGameEffects.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/generators.h"
#include "oracle/runner/registry.h"

#include <cstdint>
#include <cstring>
#include <map>
#include <new>
#include <string>
#include <vector>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;

// MFC CPtrList::AddTail (0x7FBE4E): __thiscall, the value at [esp+4], `ret 4`.
using AddTailFn = void*(__fastcall*)(void* list, void* edx, void* value);
constexpr uintptr_t kCPtrListAddTail = 0x7FBE4E;

// CGameEffectList::RemoveAllOfType (0x4C08E0): __thiscall with four stack
// arguments (pSprite, WORD effectID, POSITION posLeave, LONG effectAmount),
// `ret 0x10`, no return value.
using RemoveAllOfTypeFn = void(__fastcall*)(void* self, void* edx, void* sprite, uint32_t effectID,
    void* posLeave, int32_t effectAmount);
constexpr uintptr_t kRemoveAllOfType = 0x4C08E0;

// IcewindCGameEffectRemoveEffectOfResource::ApplyEffect (0x563A20):
// __thiscall, the sprite at [esp+4], `ret 4`, 1 in eax.
using ApplyRemoveEffectOfResourceFn = uint32_t(__fastcall*)(void* self, void* edx, void* sprite);
constexpr uintptr_t kApplyRemoveEffectOfResource = 0x563A20;

// The exe's CGameEffectList: a 28-byte CObList header (m_nBlockSize at
// +0x18) followed by m_posNext (+0x1C), m_posCurrent (+0x20), m_newEffect
// (+0x24) and m_retry (+0x28).
constexpr size_t kOriginalEffectListSize = 0x2C;
constexpr size_t kMfcBlockSizeOffset = 0x18;
constexpr size_t kMfcHeadOffset = 0x04;
constexpr size_t kMfcTailOffset = 0x08;
constexpr size_t kMfcCountOffset = 0x0C;
constexpr size_t kMfcNodeDataOffset = 0x08;
constexpr size_t kEffectPosNextOffset = 0x1C;
constexpr uint32_t kPosNextSentinel = 0xFFFFFFFFu;
constexpr int kMfcBlockSize = 10;

// A fake CGameEffect block: only the vtable (+0), m_effectID (+0xC),
// m_effectAmount (+0x18) and m_dwFlags (+0x1C) are read by the row.
constexpr size_t kOriginalEffectBlockSize = 0x30;
constexpr size_t kEffectIDOffset = 0x0C;
constexpr size_t kEffectAmountOffset = 0x18;
constexpr size_t kEffectDwFlagsOffset = 0x1C;

// The 0x563A20 fixture: the two effect lists in the exe's sprite block and
// the fields it reads on the effect under test and the list entries.
constexpr size_t kOriginalSpriteSize = 0x5600;
constexpr size_t kEquipedListOffset = 0x54FA;
constexpr size_t kTimedListOffset = 0x5526;
constexpr size_t kEffectMResOffset = 0x2C;
constexpr size_t kEffectSourceResOffset = 0x90;
constexpr size_t kEffectDoneOffset = 0x110;
constexpr size_t kOriginalEffectSize = 0x18C;

// g_pChitin (0x8CF6D8) is read by the CSound member our CGameEffect
// constructor builds (it stores &g_pChitin->cSoundMixer), and by the dtor of
// every effect the port deletes. A zeroed CChitin block is enough.
constexpr uintptr_t kChitinGlobal = 0x8CF6D8;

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

// Puts our g_pChitin back when the case ends, however it ends.
struct OurChitinReset {
    CChitin* saved = g_pChitin;

    ~OurChitinReset()
    {
        g_pChitin = saved;
    }
};

void InstallOurChitin()
{
    auto* chitin = static_cast<uint8_t*>(::operator new(sizeof(CChitin)));
    std::memset(chitin, 0, sizeof(CChitin));
    g_pChitin = reinterpret_cast<CChitin*>(chitin);
}

// The id an original effect block was built with, for the survivors walk and
// the recording stubs: a deleted effect's block is never freed by the stubs,
// but its node may be, so the map - not the block - is what the walk reads.
std::map<uint32_t, int> g_originalIds;

int OriginalIdOf(uint32_t block)
{
    const auto it = g_originalIds.find(block);
    return it == g_originalIds.end() ? -1 : it->second;
}

std::vector<int> g_oursOnRemove;

// A real CGameEffect whose virtual OnRemove/dtor record the call; the row
// deletes through both.
struct RecordingEffect : CGameEffect {
    explicit RecordingEffect(DWORD effectID)
        : CGameEffect()
    {
        m_effectID = effectID;
    }

    ~RecordingEffect() override
    {
        g_oursDeleted.push_back(static_cast<int>(m_effectID));
    }

    void OnRemove(CGameSprite*) override
    {
        g_oursOnRemove.push_back(static_cast<int>(m_effectID));
    }

    static std::vector<int> g_oursDeleted;
};

std::vector<int> RecordingEffect::g_oursDeleted;

// The original's fake effect vtable: slot 0 the scalar deleting dtor, slot 9
// (byte +0x24) OnRemove, everything else a neutral stub.
std::vector<int> g_originalOnRemove;
std::vector<int> g_originalDeleted;

uintptr_t __fastcall NeutralStub(const void*, void*)
{
    return 0;
}

void __fastcall OriginalDtorStub(void* self, void* edx, int flags)
{
    (void)edx;
    (void)flags;
    g_originalDeleted.push_back(OriginalIdOf(Address(self)));
}

void __fastcall OriginalOnRemoveStub(void* self, void* edx, void* sprite)
{
    (void)edx;
    (void)sprite;
    g_originalOnRemove.push_back(OriginalIdOf(Address(self)));
}

void* OriginalEffectVtable()
{
    static void* vtable[10];
    static bool filled = false;
    if (!filled) {
        for (void*& slot : vtable) {
            slot = reinterpret_cast<void*>(&NeutralStub);
        }
        vtable[0] = reinterpret_cast<void*>(&OriginalDtorStub);
        vtable[9] = reinterpret_cast<void*>(&OriginalOnRemoveStub); // +0x24
        filled = true;
    }
    return vtable;
}

// The list-removal dtor stub only (no OnRemove): 0x563A20's walk deletes
// through vtable[0] alone.
void* OriginalDtorOnlyVtable()
{
    static void* vtable[2];
    static bool filled = false;
    if (!filled) {
        vtable[0] = reinterpret_cast<void*>(&OriginalDtorStub);
        vtable[1] = reinterpret_cast<void*>(&NeutralStub);
        filled = true;
    }
    return vtable;
}

std::string Join(const std::vector<int>& values)
{
    std::string text;
    for (int value : values) {
        text += (text.empty() ? "" : ",") + std::to_string(value);
    }
    return "[" + text + "]";
}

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

void PutResRef(uint8_t* at, const std::string& text)
{
    std::memset(at, 0, 8);
    const size_t length = text.size() < 8 ? text.size() : 8;
    std::memcpy(at, text.data(), length);
}

// ---------------------------------------------------------------------------
// 0x4C08E0 CGameEffectList::RemoveAllOfType

struct EffectSpec {
    int id;
    int amount;
    int flags;
};

struct RemoveAllInput {
    std::vector<EffectSpec> effects;
    uint32_t effectID;
    int amount;
    int posLeave; // -1: NULL, else an index into effects
};

std::string Describe(const RemoveAllInput& in)
{
    std::string text = "effects [";
    for (size_t i = 0; i < in.effects.size(); ++i) {
        const EffectSpec& e = in.effects[i];
        text += (i ? ", " : "") + std::string("id ") + std::to_string(e.id) + " amount "
            + std::to_string(e.amount) + " flags " + std::to_string(e.flags);
    }
    text += std::string("], effectID ") + std::to_string(in.effectID) + ", amount "
        + std::to_string(in.amount) + ", posLeave " + std::to_string(in.posLeave);
    return text;
}

// The ids of the effects still linked in the original's list. A deleted
// effect's block is leaked by the stubs, so a dangling node's data pointer is
// mapped through g_originalIds, never dereferenced.
std::vector<int> OriginalSurvivors(uint8_t* list)
{
    std::vector<int> ids;
    uint32_t node = Get<uint32_t>(list + kMfcHeadOffset);
    while (node != 0) {
        ids.push_back(OriginalIdOf(Get<uint32_t>(Pointer(node) + kMfcNodeDataOffset)));
        node = Get<uint32_t>(Pointer(node));
    }
    return ids;
}

uint32_t OriginalNodeAt(uint8_t* list, int index)
{
    uint32_t node = Get<uint32_t>(list + kMfcHeadOffset);
    for (int i = 0; node != 0 && i < index; ++i) {
        node = Get<uint32_t>(Pointer(node));
    }
    return node;
}

int OriginalPositionIndex(uint8_t* list, uint32_t position)
{
    uint32_t node = Get<uint32_t>(list + kMfcHeadOffset);
    int index = 0;
    while (node != 0) {
        if (node == position) {
            return index;
        }
        node = Get<uint32_t>(Pointer(node));
        ++index;
    }
    return -1;
}

std::vector<POSITION> OursPositions(CGameEffectList& list)
{
    std::vector<POSITION> positions;
    POSITION pos = list.GetHeadPosition();
    while (pos != nullptr) {
        positions.push_back(pos);
        list.GetNext(pos);
    }
    return positions;
}

std::vector<int> OursSurvivors(CGameEffectList& list)
{
    std::vector<int> ids;
    POSITION pos = list.GetHeadPosition();
    while (pos != nullptr) {
        ids.push_back(static_cast<int>(list.GetNext(pos)->m_effectID));
    }
    return ids;
}

int OursPositionIndex(CGameEffectList& list, POSITION position)
{
    POSITION pos = list.GetHeadPosition();
    int index = 0;
    while (pos != nullptr) {
        if (pos == position) {
            return index;
        }
        list.GetNext(pos);
        ++index;
    }
    return -1;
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

void CheckRemoveAll(CaseContext& ctx, const RemoveAllInput& in)
{
    const std::string inputs = Describe(in);

    int originalCount = 0;
    int originalNextWritten = 0;
    int originalNextIndex = -1;
    std::string originalSurvivors;
    std::string originalOnRemove;
    std::string originalDeleted;

    ctx.SetInputs(inputs + ": building the original's list");
    ctx.CallOriginal([&] {
        g_originalIds.clear();
        g_originalOnRemove.clear();
        g_originalDeleted.clear();

        uint8_t* list = OriginalBlock(kOriginalEffectListSize);
        Put<uint32_t>(list + kMfcBlockSizeOffset, kMfcBlockSize);
        Put<uint32_t>(list + kEffectPosNextOffset, kPosNextSentinel);
        for (const EffectSpec& spec : in.effects) {
            uint8_t* effect = OriginalBlock(kOriginalEffectBlockSize);
            Put<uint32_t>(effect, Address(OriginalEffectVtable()));
            Put<uint32_t>(effect + kEffectIDOffset, static_cast<uint32_t>(spec.id));
            Put<uint32_t>(effect + kEffectAmountOffset, static_cast<uint32_t>(spec.amount));
            Put<uint32_t>(effect + kEffectDwFlagsOffset, static_cast<uint32_t>(spec.flags));
            g_originalIds[Address(effect)] = spec.id;
            reinterpret_cast<AddTailFn>(kCPtrListAddTail)(list, nullptr, effect);
        }

        void* posLeave = nullptr;
        if (in.posLeave >= 0) {
            posLeave = Pointer(OriginalNodeAt(list, in.posLeave));
        }
        reinterpret_cast<RemoveAllOfTypeFn>(kRemoveAllOfType)(list, nullptr, nullptr, in.effectID, posLeave,
            in.amount);

        originalCount = static_cast<int>(Get<uint32_t>(list + kMfcCountOffset));
        originalSurvivors = Join(OriginalSurvivors(list));
        const uint32_t next = Get<uint32_t>(list + kEffectPosNextOffset);
        originalNextWritten = next != kPosNextSentinel;
        originalNextIndex = originalNextWritten ? OriginalPositionIndex(list, next) : -1;
        originalOnRemove = Join(g_originalOnRemove);
        originalDeleted = Join(g_originalDeleted);
    });

    g_oursOnRemove.clear();
    RecordingEffect::g_oursDeleted.clear();
    auto* listStorage = static_cast<uint8_t*>(::operator new(sizeof(CGameEffectList)));
    std::memset(listStorage, 0, sizeof(CGameEffectList));
    auto* oursList = new (listStorage) CGameEffectList();
    for (const EffectSpec& spec : in.effects) {
        auto* effect = new RecordingEffect(static_cast<DWORD>(spec.id));
        effect->m_effectAmount = spec.amount;
        effect->m_dwFlags = static_cast<DWORD>(spec.flags);
        oursList->AddTail(effect);
    }
    POSITION oursPosLeave = nullptr;
    if (in.posLeave >= 0) {
        oursPosLeave = OursPositions(*oursList)[static_cast<size_t>(in.posLeave)];
    }
    oursList->m_posNext = reinterpret_cast<POSITION>(static_cast<uintptr_t>(kPosNextSentinel));
    oursList->RemoveAllOfType(nullptr, static_cast<WORD>(in.effectID), oursPosLeave, in.amount);

    const int oursCount = oursList->GetCount();
    const std::string oursSurvivors = Join(OursSurvivors(*oursList));
    const int oursNextWritten = oursList->m_posNext != reinterpret_cast<POSITION>(static_cast<uintptr_t>(kPosNextSentinel));
    const int oursNextIndex = oursNextWritten ? OursPositionIndex(*oursList, oursList->m_posNext) : -1;
    const std::string oursOnRemove = Join(g_oursOnRemove);
    const std::string oursDeleted = Join(RecordingEffect::g_oursDeleted);

    ctx.CountInputs(1);
    CompareAt(ctx, inputs, "surviving ids", originalSurvivors, oursSurvivors);
    CompareAt(ctx, inputs, "count", originalCount, oursCount);
    CompareAt(ctx, inputs, "m_posNext written", originalNextWritten, oursNextWritten);
    CompareAt(ctx, inputs, "m_posNext node", originalNextIndex, oursNextIndex);
    CompareAt(ctx, inputs, "OnRemove order", originalOnRemove, oursOnRemove);
    CompareAt(ctx, inputs, "dtor order", originalDeleted, oursDeleted);
}

RemoveAllInput MakeInput(std::vector<EffectSpec> effects, uint32_t effectID, int amount, int posLeave)
{
    RemoveAllInput in;
    in.effects = std::move(effects);
    in.effectID = effectID;
    in.amount = amount;
    in.posLeave = posLeave;
    return in;
}

void RemoveAllOfType(CaseContext& ctx)
{
    OurChitinReset reset;
    InstallOurChitin();

    // The effect ids, amounts and flags are arbitrary; every posLeave keeps
    // the effect right after the skipped node out of the match (see the file
    // comment).
    const EffectSpec a { 3, 1, 1 };
    const EffectSpec b { 4, 2, 2 };
    const EffectSpec c { 3, 3, 3 };
    const EffectSpec d { 5, -1, -1 };
    const EffectSpec e { 3, 0, 0 };

    const RemoveAllInput inputs[] = {
        // Empty list, every filter arm.
        MakeInput({}, 3, -1, -1),
        MakeInput({}, 3, 0, -1),
        MakeInput({}, 3, 1, -1),
        // A single effect: remove it, or leave it.
        MakeInput({ a }, 3, -1, -1),
        MakeInput({ a }, 3, 1, -1),
        MakeInput({ a }, 3, 2, -1),
        MakeInput({ a }, 4, -1, -1),
        // Head, middle and tail of a three-effect list with different ids.
        MakeInput({ a, b, c }, 3, -1, -1),
        MakeInput({ a, b, c }, 3, 1, -1),
        MakeInput({ a, b, c }, 3, 3, -1),
        MakeInput({ a, b, c }, 4, -1, -1),
        MakeInput({ a, b, c }, 9, -1, -1),
        MakeInput({ a, b, c }, 3, 5, -1),
        // posLeave: head, middle, tail. The effect after posLeave never
        // matches, so both bodies remove the same nodes.
        MakeInput({ a, b, c }, 3, -1, 0),
        MakeInput({ a, b, c }, 4, -1, 1),
        MakeInput({ a, b, c }, 3, -1, 2),
        MakeInput({ a, b, c }, 3, 1, 1),
        MakeInput({ a, b, c }, 4, 2, 2),
        MakeInput({ a, b, c }, 3, 3, 0),
        // Two effects, posLeave is the tail: the node before it is filtered.
        MakeInput({ a, b }, 3, 1, 1),
        MakeInput({ a, b }, 4, -1, 1),
        MakeInput({ a, b }, 3, -1, 0),
        // Duplicates: remove both, the middle only, the tail only.
        MakeInput({ a, c }, 3, -1, -1),
        MakeInput({ a, e, c }, 3, 0, -1),
        MakeInput({ a, c }, 3, 1, 1),
        // An amount filter that matches no effect.
        MakeInput({ a, b, c }, 3, 42, -1),
        MakeInput({ a, b, c }, 7, 1, -1),
        MakeInput({ d }, 5, -1, -1),
        MakeInput({ d }, 5, -1, 0),
    };
    for (const RemoveAllInput& in : inputs) {
        CheckRemoveAll(ctx, in);
    }

    // A seeded sweep over the same shapes (the posLeave quirk avoided): list
    // sizes 0..4, ids 3..6, amounts -1..3.
    uint64_t state = ctx.seed ^ 0x4C08E0ull;
    const int rounds = ctx.iterations < 40 ? 40 : (ctx.iterations > 200 ? 200 : ctx.iterations);
    for (int round = 0; round < rounds; ++round) {
        auto next = [&]() { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };
        const int count = static_cast<int>(next() % 5);
        std::vector<EffectSpec> effects;
        for (int i = 0; i < count; ++i) {
            const int amount = static_cast<int>(next() % 5) - 1;
            effects.push_back(EffectSpec { static_cast<int>(next() % 4) + 3, amount, amount });
        }
        const uint32_t effectID = next() % 5 + 3;
        const int amount = next() % 2 == 0 ? -1 : static_cast<int>(next() % 5) - 1;
        auto matches = [&](const EffectSpec& spec) {
            return static_cast<uint32_t>(spec.id) == effectID && (amount == -1 || spec.amount == amount);
        };
        const int posLeave = next() % 3 == 0 || count == 0
            ? -1
            : static_cast<int>(next() % static_cast<uint32_t>(count));
        if (posLeave >= 0 && posLeave < count - 1 && matches(effects[static_cast<size_t>(posLeave) + 1])) {
            continue; // the dangling-node path the port bounds deliberately
        }
        CheckRemoveAll(ctx, MakeInput(std::move(effects), effectID, amount, posLeave));
    }

    // The probe the row's WSO leaves open: m_effectAmount != m_dwFlags.
    // The original filters the runtime dword at +0x1C (m_dwFlags in our
    // layout); src/CGameEffectList.cpp does the same now (0x4C0941), so these
    // inputs are compared like the rest and are the regression test for the
    // fix. Before it, ours filtered m_effectAmount and these failed.
    const RemoveAllInput probes[] = {
        MakeInput({ { 3, 5, 7 } }, 3, 5, -1),
        MakeInput({ { 3, 7, 5 } }, 3, 5, -1),
        MakeInput({ { 3, 5, 7 }, { 3, 7, 5 } }, 3, 5, -1),
        MakeInput({ { 3, 5, 7 }, { 4, 5, 5 }, { 3, 7, 5 } }, 3, 5, -1),
        MakeInput({ { 3, 0, 1 }, { 3, 1, 0 } }, 3, 0, -1),
    };
    for (const RemoveAllInput& in : probes) {
        CheckRemoveAll(ctx, in);
    }
}

// ---------------------------------------------------------------------------
// 0x563A20 IcewindCGameEffectRemoveEffectOfResource::ApplyEffect

struct ListEntry {
    int id;
    std::string sourceRes;
};

struct RemoveEffectInput {
    std::string res;
    uint32_t type;
    std::vector<ListEntry> equiped;
    std::vector<ListEntry> timed;
};

std::string Describe(const RemoveEffectInput& in)
{
    auto describe = [](const std::vector<ListEntry>& entries) {
        std::string text = "[";
        for (size_t i = 0; i < entries.size(); ++i) {
            text += (i ? ", " : "") + std::string("id ") + std::to_string(entries[i].id) + " src \""
                + entries[i].sourceRes + "\"";
        }
        return text + "]";
    };
    return "res \"" + in.res + "\", type " + std::to_string(in.type) + ", equipped " + describe(in.equiped)
        + ", timed " + describe(in.timed);
}

void FillOriginalList(uint8_t* list, const std::vector<ListEntry>& entries)
{
    Put<uint32_t>(list + kMfcBlockSizeOffset, kMfcBlockSize);
    for (const ListEntry& entry : entries) {
        uint8_t* effect = OriginalBlock(kOriginalEffectSize);
        Put<uint32_t>(effect, Address(OriginalDtorOnlyVtable()));
        Put<uint32_t>(effect + kEffectIDOffset, static_cast<uint32_t>(entry.id));
        PutResRef(effect + kEffectSourceResOffset, entry.sourceRes);
        g_originalIds[Address(effect)] = entry.id;
        reinterpret_cast<AddTailFn>(kCPtrListAddTail)(list, nullptr, effect);
    }
}

void FillOursList(CGameEffectList& list, const std::vector<ListEntry>& entries)
{
    for (const ListEntry& entry : entries) {
        auto* effect = new RecordingEffect(static_cast<DWORD>(entry.id));
        PutResRef(const_cast<BYTE*>(effect->m_sourceRes.GetResRef()), entry.sourceRes);
        list.AddTail(effect);
    }
}

void CheckRemoveEffect(CaseContext& ctx, const RemoveEffectInput& in)
{
    const std::string inputs = Describe(in);

    uint32_t originalReturn = 0;
    uint32_t originalDone = 0xFFFFFFFFu;
    std::string originalEquiped;
    std::string originalTimed;
    int originalEquipedCount = 0;
    int originalTimedCount = 0;
    std::string originalDeleted;

    ctx.SetInputs(inputs + ": building the original's sprite and lists");
    ctx.CallOriginal([&] {
        g_originalIds.clear();
        g_originalDeleted.clear();

        uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
        FillOriginalList(sprite + kEquipedListOffset, in.equiped);
        FillOriginalList(sprite + kTimedListOffset, in.timed);

        uint8_t* effect = OriginalBlock(kOriginalEffectSize);
        Put<uint32_t>(effect + kEffectDwFlagsOffset, in.type);
        PutResRef(effect + kEffectMResOffset, in.res);
        Put<uint32_t>(effect + kEffectDoneOffset, 0xFFFFFFFFu);

        originalReturn = reinterpret_cast<ApplyRemoveEffectOfResourceFn>(kApplyRemoveEffectOfResource)(effect,
            nullptr, sprite);
        originalDone = Get<uint32_t>(effect + kEffectDoneOffset);
        originalEquiped = Join(OriginalSurvivors(sprite + kEquipedListOffset));
        originalTimed = Join(OriginalSurvivors(sprite + kTimedListOffset));
        originalEquipedCount = static_cast<int>(Get<uint32_t>(sprite + kEquipedListOffset + kMfcCountOffset));
        originalTimedCount = static_cast<int>(Get<uint32_t>(sprite + kTimedListOffset + kMfcCountOffset));
        originalDeleted = Join(g_originalDeleted);
    });

    RecordingEffect::g_oursDeleted.clear();
    auto* storage = static_cast<uint8_t*>(::operator new(sizeof(CGameSprite)));
    std::memset(storage, 0, sizeof(CGameSprite));
    auto* sprite = reinterpret_cast<CGameSprite*>(storage);
    new (&sprite->m_equipedEffectList) CGameEffectList();
    new (&sprite->m_timedEffectList) CGameEffectList();
    FillOursList(sprite->m_equipedEffectList, in.equiped);
    FillOursList(sprite->m_timedEffectList, in.timed);

    ITEM_EFFECT itemEffect;
    std::memset(&itemEffect, 0, sizeof(itemEffect));
    IcewindCGameEffectRemoveEffectOfResource effect(&itemEffect, CPoint(-1, -1), -1, CPoint(-1, -1));
    PutResRef(const_cast<BYTE*>(effect.m_res.GetResRef()), in.res);
    effect.m_dwFlags = in.type;
    effect.m_done = FALSE;

    const uint32_t oursReturn = effect.ApplyEffect(sprite) ? 1 : 0;
    const uint32_t oursDone = static_cast<uint32_t>(effect.m_done);
    const std::string oursEquiped = Join(OursSurvivors(sprite->m_equipedEffectList));
    const std::string oursTimed = Join(OursSurvivors(sprite->m_timedEffectList));
    const int oursEquipedCount = sprite->m_equipedEffectList.GetCount();
    const int oursTimedCount = sprite->m_timedEffectList.GetCount();
    const std::string oursDeleted = Join(RecordingEffect::g_oursDeleted);

    ctx.CountInputs(1);
    CompareAt(ctx, inputs, "return", static_cast<int>(originalReturn), static_cast<int>(oursReturn));
    CompareAt(ctx, inputs, "m_done", static_cast<int>(originalDone), static_cast<int>(oursDone));
    CompareAt(ctx, inputs, "equipped survivors", originalEquiped, oursEquiped);
    CompareAt(ctx, inputs, "timed survivors", originalTimed, oursTimed);
    CompareAt(ctx, inputs, "equipped count", originalEquipedCount, oursEquipedCount);
    CompareAt(ctx, inputs, "timed count", originalTimedCount, oursTimedCount);
    CompareAt(ctx, inputs, "dtor order", originalDeleted, oursDeleted);
}

RemoveEffectInput MakeInput(std::string res, uint32_t type, std::vector<ListEntry> equiped,
    std::vector<ListEntry> timed)
{
    RemoveEffectInput in;
    in.res = std::move(res);
    in.type = type;
    in.equiped = std::move(equiped);
    in.timed = std::move(timed);
    return in;
}

void RemoveEffectOfResource(CaseContext& ctx)
{
    OurChitinReset reset;
    InstallOurChitin();

    const std::vector<ListEntry> equiped = {
        { 3, "SPWI112" },
        { 4, "SPWI113" },
        { 5, "" },
        { 3, "spwi114" },
    };
    const std::vector<ListEntry> timed = {
        { 6, "spwi112" },
        { 7, "OTHER001" },
        { 8, "SPWI112" },
        { 9, "" },
    };
    const std::vector<ListEntry> singleHead = { { 3, "SPWI112" } };
    const std::vector<ListEntry> singleTail = { { 3, "OTHER001" } };

    const RemoveEffectInput inputs[] = {
        // Empty lists, every type.
        MakeInput("SPWI112", 0, {}, {}),
        MakeInput("SPWI112", 1, {}, {}),
        MakeInput("SPWI112", 2, {}, {}),
        MakeInput("SPWI112", 3, {}, {}),
        // Type 0 scans both lists; type 1 only the equipped, 2 only the
        // timed, 3 neither.
        MakeInput("SPWI112", 0, equiped, timed),
        MakeInput("SPWI112", 1, equiped, timed),
        MakeInput("SPWI112", 2, equiped, timed),
        MakeInput("SPWI112", 3, equiped, timed),
        // Case folding: the effect's own resref and the stored source
        // resrefs are both lowercased before the compare.
        MakeInput("spwi112", 0, equiped, timed),
        MakeInput("SpWi112", 0, equiped, timed),
        MakeInput("SPWI113", 0, equiped, timed),
        MakeInput("spwi114", 0, equiped, timed),
        MakeInput("spwi114", 1, equiped, timed),
        // The empty resref matches the empty stored entries.
        MakeInput("", 0, equiped, timed),
        MakeInput("", 1, equiped, timed),
        MakeInput("", 2, equiped, timed),
        // No match anywhere.
        MakeInput("SPWI999", 0, equiped, timed),
        MakeInput("SPWI999", 1, equiped, timed),
        MakeInput("SPWI999", 2, equiped, timed),
        // Head, middle and tail of a list.
        MakeInput("SPWI112", 1, singleHead, {}),
        MakeInput("SPWI112", 2, {}, singleHead),
        MakeInput("OTHER001", 1, singleTail, {}),
        MakeInput("OTHER001", 2, {}, singleTail),
        // The same resref on an equipped and a timed effect: both go.
        MakeInput("SPWI112", 0, { { 3, "SPWI112" }, { 4, "OTHER001" } },
            { { 5, "spwi112" }, { 6, "SPWI999" } }),
        // Eight characters, including a full 8-byte resref with no NUL.
        MakeInput("ABCDEFGH", 0, { { 3, "ABCDEFGH" }, { 4, "ABCDEFG" } },
            { { 5, "abcdefgh" } }),
        MakeInput("ABCDEFG", 0, { { 3, "ABCDEFGH" }, { 4, "ABCDEFG" } }, {}),
    };
    for (const RemoveEffectInput& in : inputs) {
        CheckRemoveEffect(ctx, in);
    }

    // A seeded sweep: 0..3 entries per list, source resrefs from a small
    // pool (which includes lowercase and empty), effect type 0..3.
    const char* const pool[] = { "SPWI112", "spwi112", "SpWi112", "OTHER001", "", "ABCDEFGH", "spwi113" };
    uint64_t state = ctx.seed ^ 0x563A20ull;
    const int rounds = ctx.iterations < 40 ? 40 : (ctx.iterations > 200 ? 200 : ctx.iterations);
    for (int round = 0; round < rounds; ++round) {
        auto next = [&]() { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };
        auto pick = [&](std::vector<ListEntry>& entries) {
            const uint32_t count = next() % 4;
            for (uint32_t i = 0; i < count; ++i) {
                entries.push_back(ListEntry { static_cast<int>(next() % 10), pool[next() % 7] });
            }
        };
        std::vector<ListEntry> equipedEntries;
        std::vector<ListEntry> timedEntries;
        pick(equipedEntries);
        pick(timedEntries);
        CheckRemoveEffect(ctx, MakeInput(pool[next() % 7], next() % 4, std::move(equipedEntries),
                                  std::move(timedEntries)));
    }
}

} // namespace

ORACLE_CASE("effect_lists/remove_all_of_type", RemoveAllOfType);
ORACLE_CASE("effect_lists/remove_effect_of_resource", RemoveEffectOfResource);

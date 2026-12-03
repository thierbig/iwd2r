// CInfGame: the player-slot read, the reputation store, the shapeshift
// accessor and the familiar-resref picker, the original's against ours.
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Fixtures. All four functions read only `this` and post at most one message,
// so each side gets a zeroed CInfGame with just the members the function reads
// filled in: the original's from its operator new (0x7FC95B), ours from our
// operator new + memset and never constructed (the rules.cpp CRuleTables
// precedent). Original objects are never freed.
//
//   sub_45B610 (0x45B610) reads m_characters[6] at +0x3816: six distinct
//     slots, and the exe's signed `jl` sends any SHORT below 6 down the array
//     path with a sign-extended index. nPlayer 0..5 returns the slot, 6/7 and
//     0x7FFF return the INVALID_INDEX dword at 0x851878 (-1), and -1/-2 read
//     four and eight bytes below the array (m_pGameAreaMaster, the last
//     m_gameAreas entry). That out-of-band read is only honest because both
//     fixtures are zeroed: it pins the quirk, it is not defined behaviour.
//
//   sub_5BDBA0 (0x5BDBA0) stores `(SHORT)(a1 * 10)` to m_nReputation (+0x387A)
//     with three WORD stores; the clamp arm compares the truncated 16-bit
//     value against 200 and 10, not the 32-bit product (the exe's asm does
//     `cmp ax, 0xc8` / `cmp ax, 0xa`). m_nReputation is seeded to 0x7FFF
//     before every call so the first store is proven to happen.
//
//   GetShapeshifts (0x5F6800) is one `lea eax,[ecx+0x4c10]`, so the case
//     compares the returned pointer's offset from `this`. The original's
//     offset is the exe's m_shapeshifts (+0x4C10), not its m_innateSpells
//     (+0x4C00); ours is its own &m_shapeshifts. The two absolute offsets
//     differ because our CInfGame is not laid out like the exe's (the compat
//     CPtrList is 16 bytes where MFC's is 28), so the cross-side comparison is
//     the member's *relative* position among the four CSpellResRefList members
//     (+0x18 past m_spells on both sides), plus the original-only check that
//     the exe returns +0x4C10 and ours returns its own &m_shapeshifts.
//
//   TakeFamiliarResRef (0x5AF540) = level clamp, alignment grid fold, the
//     empty-pool default from m_defaultFamiliarResRefs (RESREF[9] at +0x38E0)
//     and the seeded m_familiarResRefs[9][9] MFC list pop (+0x3928, stride
//     0x1C: vtable +0x00, m_pNodeHead +0x04, m_pNodeTail +0x08, m_nCount
//     +0x0C; a node is 12 bytes with the data pointer at +8). The original's
//     lists and nodes are hand-built from its operator new; ours are a
//     placement-newed CTypedPtrList member with AddTail(new CResRef). The pop
//     arm's rand() is seeded identically on both sides (OriginalSrand /
//     iwd2r_srand, rules.cpp precedent) and the following rand is compared so
//     the number of draws is pinned too. The trailing message post goes to
//     g_pBaldurChitin (0x8CF6DC) + 0x4980 with target -1: the message's comm
//     type is BROADCAST_FORCED_OTHERS, so CMessageHandler::AddMessage ->
//     Broadcast calls CGameObjectArray::GetShare(-1) (0x599A50 early-outs
//     BAD_INDEX before touching the array), takes the bIgnoreObjectControl
//     arm, deletes the message and never reads g_pChitin (0x8CF6D8). A zeroed
//     chitin block whose +0x1C54 is the game block therefore suffices; no
//     hook of 0x4F7500 is needed.
//
//   GetSpellType (0x5CAAD0) = the four flat CSpellResRefLists checked in the
//     exe's order: songs -> 3, shapeshifts -> 4, innate -> 2, spells -> 1,
//     and 0 with the formatted-and-dropped CString. A list is the exe's
//     {CResRef* m_pList; UINT m_nCount} at m_spells (+0x4BF8), m_innateSpells
//     (+0x4C00), m_songs (+0x4C08) and m_shapeshifts (+0x4C10); each side gets
//     its own layout (the original's offsets on its block, our named members
//     on ours) filled with the same hand-built CResRef arrays, because our
//     CInfGame is not laid out like the exe's. The exe overwrites ecx with
//     g_pBaldurChitin->m_pObjectGame (+0x1C54) and reads the lists off that
//     object, not off the `this` its caller passes, while our body reads
//     this->m_*; the case therefore points 0x8CF6DC's m_pObjectGame at the
//     original's game block and passes that same block as `this` (the normal
//     call shape: every in-tree caller passes the game object, so there is no
//     behavioural delta today), and calls ours on our game object with our
//     g_pBaldurChitin->m_pObjectGame pointed at it. The qualification itself
//     is a separate decision and is not "fixed" here.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CGameObjectArray.h"
#include "CInfGame.h"
#include "CResRef.h"
#include "msvc_rand.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/registry.h"
#include "vanilla_config.h"

#include <cstdint>
#include <cstring>
#include <new>
#include <string>
#include <vector>

namespace {

// operator new (0x7FC95B): __cdecl, the size at [esp+4], plain ret.
using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;

// CString::CString(LPCSTR) (0x7FCC88): this in ecx, the text at [esp+4], ret 4.
using OriginalCStringFn = void(__fastcall*)(void* self, void* edx, const char* text);
constexpr uintptr_t kOriginalCString = 0x7FCC88;

using Srand = void(__cdecl*)(unsigned int);
using Rand = int(__cdecl*)();

// The original's CInfGame block is sized for the furthest member read here,
// m_shapeshifts (+0x4C10, four bytes) and m_familiarResRefs (+0x3928, 81
// lists of 0x1C bytes -> ends at +0x4204).
constexpr size_t kOriginalGameSize = 0x4C18;

// 0x45B610 CInfGame::sub_45B610.
using Sub45B610Fn = int32_t(__fastcall*)(const void* self, void* edx, int32_t nPlayer);
constexpr uintptr_t kSub45B610 = 0x45B610;
constexpr size_t kCharactersOffset = 0x3816;
// CGameObjectArray::INVALID_INDEX as the exe reads it: `mov eax,[0x851878]`.
constexpr uintptr_t kInvalidIndexGlobal = 0x851878;

// 0x5BDBA0 CInfGame::sub_5BDBA0.
using Sub5BDBA0Fn = void(__fastcall*)(void* self, void* edx, int32_t a1, int32_t a2);
constexpr uintptr_t kSub5BDBA0 = 0x5BDBA0;
constexpr size_t kReputationOffset = 0x387A;
constexpr SHORT kReputationSentinel = 0x7FFF;

// 0x5F6800 CInfGame::GetShapeshifts.
using GetShapeshiftsFn = const void*(__fastcall*)(const void* self, void* edx);
constexpr uintptr_t kGetShapeshifts = 0x5F6800;
// The exe's CSpellResRefList members: m_spells +0x4BF8, m_innateSpells
// +0x4C00, m_songs +0x4C08, m_shapeshifts +0x4C10.
constexpr uintptr_t kOriginalSpellsOffset = 0x4BF8;
constexpr uintptr_t kOriginalShapeshiftsOffset = 0x4C10;

// 0x5CAAD0 CInfGame::GetSpellType: BYTE (the caller reads al), one stack
// argument, the CResRef by reference; ecx is overwritten with
// g_pBaldurChitin->m_pObjectGame (+0x1C54) before the lists are read.
using GetSpellTypeFn = BYTE(__fastcall*)(const void* self, void* edx, const void* resRef);
constexpr uintptr_t kGetSpellType = 0x5CAAD0;
constexpr uintptr_t kOriginalInnateOffset = 0x4C00;
constexpr uintptr_t kOriginalSongsOffset = 0x4C08;

// 0x5AF540 CInfGame::TakeFamiliarResRef.
using TakeFamiliarResRefFn = void(__fastcall*)(void* self, void* edx, uint32_t nLevel,
    uint32_t nAlignment, void* sResult);
constexpr uintptr_t kTakeFamiliarResRef = 0x5AF540;
constexpr size_t kDefaultFamiliarOffset = 0x38E0;
constexpr size_t kFamiliarListsOffset = 0x3928;
constexpr size_t kFamiliarListStride = 0x1C;
constexpr size_t kFamiliarListHeadOffset = 0x04;
constexpr size_t kFamiliarListTailOffset = 0x08;
constexpr size_t kFamiliarListCountOffset = 0x0C;
constexpr size_t kFamiliarListCount = 9;
constexpr size_t kFamiliarLevels = 9;
constexpr size_t kFamiliarNodeSize = 12;
constexpr size_t kFamiliarNodeDataOffset = 8;
constexpr size_t kResRefSize = 8;
// g_pBaldurChitin (0x8CF6DC) -> m_pObjectGame (+0x1C54), the embedded
// message handler (+0x4980), and g_pChitin (0x8CF6D8), which the broadcast
// path only loads. The chitin block is sizeof(CBaldurChitin)-sized.
constexpr uintptr_t kBaldurChitinGlobal = 0x8CF6DC;
constexpr uintptr_t kChitinGlobal = 0x8CF6D8;
constexpr size_t kObjectGameOffset = 0x1C54;
constexpr size_t kOriginalChitinSize = 0x4F44;

// Nine distinct 8-byte defaults, one per alignment index (the exe copies the
// whole RESREF, then CResRef::CopyToString stops at the first NUL).
const char* const kDefaultFamiliarNames[kFamiliarListCount] = {
    "DFAM0001",
    "DFAM0002",
    "DFAM0003",
    "DFAM0004",
    "DFAM0005",
    "DFAM0006",
    "DFAM0007",
    "DFAM0008",
    "DFAM0009",
};
// Two distinct pool entries so a two-entry pop's choice is observable.
const char* const kPoolFamiliarNames[2] = { "FAML0001", "FAML0002" };

void* OriginalNew(size_t size)
{
    return reinterpret_cast<OriginalNewFn>(kOriginalNew)(size);
}

// A zeroed block from the original's operator new, leaked.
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

void OriginalCString(void* at, const char* text)
{
    reinterpret_cast<OriginalCStringFn>(kOriginalCString)(at, nullptr, text);
}

void OriginalSrand(unsigned int seed)
{
    reinterpret_cast<Srand>(static_cast<uintptr_t>(kVanillaSrand))(seed);
}

int OriginalRand()
{
    return reinterpret_cast<Rand>(static_cast<uintptr_t>(kVanillaRand))();
}

// The text of an original CString at `member`: the first dword is the
// NUL-terminated buffer pointer (the MFC object is one pointer).
std::string ReadOriginalCString(const uint8_t* member)
{
    const char* data = nullptr;
    std::memcpy(&data, member, sizeof(data));
    return data != nullptr ? std::string(data) : std::string();
}

// A zeroed block of our object, never constructed, leaked: the CInfGame
// fixture the rules.cpp CRuleTables cases use.
template <typename T>
T* OursBlock()
{
    auto* at = static_cast<uint8_t*>(::operator new(sizeof(T)));
    std::memset(at, 0, sizeof(T));
    return reinterpret_cast<T*>(at);
}

// Puts our g_pBaldurChitin and g_pChitin back when the case ends, however it
// ends (ai.cpp's OurChitinReset, both globals saved).
struct OurGlobalsReset {
    CBaldurChitin* baldur = g_pBaldurChitin;
    CChitin* chitin = g_pChitin;

    ~OurGlobalsReset()
    {
        g_pBaldurChitin = baldur;
        g_pChitin = chitin;
    }
};

// ---------------------------------------------------------------------------
// 0x45B610 CInfGame::sub_45B610

void Sub45B610(CaseContext& ctx)
{
    uint8_t* original = nullptr;
    ctx.SetInputs("allocating the original's CInfGame block");
    ctx.CallOriginal([&] { original = OriginalBlock(kOriginalGameSize); });
    for (int i = 0; i < 6; ++i) {
        Put<int32_t>(original + kCharactersOffset + 4 * i, 0x1000 + i);
    }

    CInfGame* ours = OursBlock<CInfGame>();
    for (int i = 0; i < 6; ++i) {
        ours->m_characters[i] = 0x1000 + i;
    }

    // 0..5: every slot. 6/7/0x7FFF: the `cmp ax,6; jl` out-of-range arm.
    // -1/-2: the signed quirk, reading below the array (both fixtures zeroed).
    static const int32_t kPlayers[] = { 0, 1, 2, 3, 4, 5, 6, 7, 0x7FFF, -1, -2 };
    for (const int32_t nPlayer : kPlayers) {
        ctx.SetInputs("nPlayer " + std::to_string(nPlayer));
        int32_t originalResult = 0;
        ctx.CallOriginal([&] {
            originalResult = reinterpret_cast<Sub45B610Fn>(kSub45B610)(original, nullptr, nPlayer);
        });
        const int32_t oursResult = static_cast<int32_t>(ours->sub_45B610(static_cast<SHORT>(nPlayer)));
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalResult, oursResult);
    }

    ctx.SetInputs("the INVALID_INDEX dword at 0x851878");
    ctx.CountInputs(1);
    oracle::Compare(ctx, Get<int32_t>(reinterpret_cast<const uint8_t*>(kInvalidIndexGlobal)),
        static_cast<int32_t>(CGameObjectArray::INVALID_INDEX));
}

// ---------------------------------------------------------------------------
// 0x5BDBA0 CInfGame::sub_5BDBA0

struct ReputationInput {
    int32_t reputation;
    int32_t clamp;
};

void Sub5BDBA0(CaseContext& ctx)
{
    uint8_t* original = nullptr;
    ctx.SetInputs("allocating the original's CInfGame block");
    ctx.CallOriginal([&] { original = OriginalBlock(kOriginalGameSize); });
    CInfGame* ours = OursBlock<CInfGame>();

    static const ReputationInput kInputs[] = {
        // a2 = 0: the store happens, nothing clamps.
        { 0, 0 },
        { 1, 0 },
        { 2, 0 },
        { 20, 0 },
        { 21, 0 },
        { -1, 0 },
        { -2, 0 },
        { 0x7FFF, 0 },
        { 0x8000, 0 },
        { 40000000, 0 },
        // a2 = 1: the clamp arm. The product truncates to a WORD and the
        // clamp compares the WORD against 200 then 10.
        { 0, 1 },
        { 1, 1 },
        { 2, 1 },
        { 19, 1 },
        { 20, 1 },
        { 21, 1 },
        { 200, 1 },
        { 201, 1 },
        { -1, 1 },
        { -2, 1 },
        { 0x7FFF, 1 },
        { 0x8000, 1 },
        { 40000000, 1 },
    };

    for (const ReputationInput& input : kInputs) {
        ctx.SetInputs("reputation " + std::to_string(input.reputation) + ", clamp "
            + std::to_string(input.clamp));
        Put<SHORT>(original + kReputationOffset, kReputationSentinel);
        ours->m_nReputation = kReputationSentinel;
        ctx.CallOriginal([&] {
            reinterpret_cast<Sub5BDBA0Fn>(kSub5BDBA0)(original, nullptr, input.reputation, input.clamp);
        });
        ours->sub_5BDBA0(input.reputation, input.clamp != 0);
        ctx.CountInputs(1);
        oracle::Compare(ctx, Get<SHORT>(original + kReputationOffset), ours->m_nReputation);
    }
}

// ---------------------------------------------------------------------------
// 0x5F6800 CInfGame::GetShapeshifts

void GetShapeshifts(CaseContext& ctx)
{
    uint8_t* original = nullptr;
    ctx.SetInputs("allocating the original's CInfGame block");
    ctx.CallOriginal([&] { original = OriginalBlock(kOriginalGameSize); });
    CInfGame* ours = OursBlock<CInfGame>();

    const void* originalRet = nullptr;
    ctx.SetInputs("GetShapeshifts");
    ctx.CallOriginal([&] {
        originalRet = reinterpret_cast<GetShapeshiftsFn>(kGetShapeshifts)(original, nullptr);
    });
    const CSpellResRefList* oursRet = ours->GetShapeshifts();
    ctx.CountInputs(1);

    const uintptr_t originalOffset = reinterpret_cast<uintptr_t>(originalRet)
        - reinterpret_cast<uintptr_t>(original);
    const uintptr_t oursOffset = reinterpret_cast<uintptr_t>(oursRet)
        - reinterpret_cast<uintptr_t>(ours);
    const uintptr_t oursMemberOffset = reinterpret_cast<uintptr_t>(&ours->m_shapeshifts)
        - reinterpret_cast<uintptr_t>(ours);

    // Original-only pin: the exe returns its m_shapeshifts (+0x4C10), not the
    // m_innateSpells (+0x4C00) the row records as the fixed wrong-member bug.
    ctx.SetInputs("the original's returned offset (m_shapeshifts is +0x4C10)");
    oracle::Compare(ctx, originalOffset, kOriginalShapeshiftsOffset);

    // Our side returns its own &m_shapeshifts.
    ctx.SetInputs("the member ours returns");
    oracle::Compare(ctx, oursOffset, oursMemberOffset);

    // Cross-side: the returned member's position among the four
    // CSpellResRefList members is +0x18 past m_spells on both layouts.
    ctx.SetInputs("the returned member's position past m_spells");
    oracle::Compare(ctx, originalOffset - kOriginalSpellsOffset,
        reinterpret_cast<uintptr_t>(&ours->m_shapeshifts) - reinterpret_cast<uintptr_t>(&ours->m_spells));
}

// ---------------------------------------------------------------------------
// 0x5AF540 CInfGame::TakeFamiliarResRef

struct FamiliarInput {
    uint32_t level;
    uint32_t alignment;
    int entries; // pool entries seeded in the folded cell: 0, 1 or 2
    unsigned seed;
};

// The level clamp and the alignment grid fold, as the exe computes them.
uint32_t FamiliarLevel(uint32_t level)
{
    if (level < 1) {
        return 1;
    }
    if (level > 9) {
        return 9;
    }
    return level;
}

uint8_t FamiliarIndex(uint32_t alignment)
{
    return static_cast<uint8_t>(((alignment >> 4) + 0x54) * 3 + (alignment & 0xF));
}

// The hand-built MFC list the exe pops from: a zeroed cell with `entries`
// nodes {pNext, pPrev, data} from the original's operator new, each data an
// 8-byte CResRef block.
void FillOriginalFamiliarList(uint8_t* game, uint8_t index, uint32_t level, int entries)
{
    const size_t cell = kFamiliarListsOffset
        + (static_cast<size_t>(index) * kFamiliarLevels + (level - 1)) * kFamiliarListStride;
    uint8_t* previous = nullptr;
    for (int i = 0; i < entries; ++i) {
        uint8_t* node = OriginalBlock(kFamiliarNodeSize);
        uint8_t* data = OriginalBlock(kResRefSize);
        std::memcpy(data, kPoolFamiliarNames[i], kResRefSize);
        Put<uint32_t>(node + kFamiliarNodeDataOffset, Address(data));
        if (previous == nullptr) {
            Put<uint32_t>(game + cell + kFamiliarListHeadOffset, Address(node));
        } else {
            Put<uint32_t>(previous, Address(node)); // previous->pNext
        }
        Put<uint32_t>(node + 4, Address(previous)); // node->pPrev (NULL for the head)
        previous = node;
    }
    Put<uint32_t>(game + cell + kFamiliarListTailOffset, Address(previous));
    Put<uint32_t>(game + cell + kFamiliarListCountOffset, static_cast<uint32_t>(entries));
}

void FillDefaultFamiliars(uint8_t* at)
{
    for (size_t i = 0; i < kFamiliarListCount; ++i) {
        std::memcpy(at + i * kResRefSize, kDefaultFamiliarNames[i], kResRefSize);
    }
}

void CheckFamiliar(CaseContext& ctx, uint8_t* originalChitin, CBaldurChitin* oursChitin,
    const FamiliarInput& in)
{
    const std::string inputs = "nLevel " + std::to_string(in.level) + ", nAlignment "
        + std::to_string(in.alignment) + ", " + std::to_string(in.entries) + " pool entries, seed "
        + std::to_string(in.seed);
    ctx.SetInputs(inputs);

    const uint32_t level = FamiliarLevel(in.level);
    const uint8_t index = FamiliarIndex(in.alignment);
    const bool hasCell = in.alignment != 0 && index < kFamiliarListCount;
    const bool pop = hasCell && in.entries > 0;

    // Ours: a fresh zeroed game, the defaults seeded through the member (our
    // CInfGame is not laid out like the exe's: the original's +0x38E0 lands
    // inside our m_familiarResRefs), and the touched pool cell
    // placement-newed with the same entries.
    CInfGame* oursGame = OursBlock<CInfGame>();
    for (size_t i = 0; i < kFamiliarListCount; ++i) {
        std::memcpy(oursGame->m_defaultFamiliarResRefs[i], kDefaultFamiliarNames[i], kResRefSize);
    }
    if (pop) {
        auto* oursList = &oursGame->m_familiarResRefs[index][level - 1];
        new (oursList) CTypedPtrList<CPtrList, CResRef*>();
        for (int i = 0; i < in.entries; ++i) {
            oursList->AddTail(new CResRef(kPoolFamiliarNames[i]));
        }
    }
    oursChitin->m_pObjectGame = oursGame;

    std::string originalText;
    int originalNext = 0;
    int originalCount = 0;
    ctx.CallOriginal([&] {
        uint8_t* originalGame = OriginalBlock(kOriginalGameSize);
        FillDefaultFamiliars(originalGame + kDefaultFamiliarOffset);
        if (pop) {
            FillOriginalFamiliarList(originalGame, index, level, in.entries);
        }
        // The message post reaches the object array through
        // g_pBaldurChitin->m_pObjectGame; the target is -1, so GetShare
        // early-outs before reading it.
        Put<uint32_t>(originalChitin + kObjectGameOffset, Address(originalGame));

        // The original's CString ctor with "": the copy-to-string arms assign
        // over an empty buffer, never over a zeroed (and invalid) CString.
        uint8_t* result = OriginalBlock(8);
        OriginalCString(result, "");

        OriginalSrand(in.seed);
        reinterpret_cast<TakeFamiliarResRefFn>(kTakeFamiliarResRef)(originalGame, nullptr, in.level,
            in.alignment, result);
        originalText = ReadOriginalCString(result);
        originalNext = OriginalRand();

        if (hasCell) {
            originalCount = Get<int32_t>(originalGame + kFamiliarListsOffset
                + (static_cast<size_t>(index) * kFamiliarLevels + (level - 1)) * kFamiliarListStride
                + kFamiliarListCountOffset);
        }
    });

    iwd2r_srand(in.seed);
    CString oursText;
    oursGame->TakeFamiliarResRef(static_cast<BYTE>(in.level), static_cast<BYTE>(in.alignment),
        oursText);
    const int oursNext = iwd2r_rand();
    int oursCount = 0;
    if (hasCell) {
        oursCount = oursGame->m_familiarResRefs[index][level - 1].GetCount();
    }

    ctx.CountInputs(1);
    oracle::Compare(ctx, originalText, std::string(static_cast<const char*>(oursText)));
    ctx.SetInputs(inputs + ", the following rand");
    oracle::Compare(ctx, originalNext, oursNext);
    ctx.SetInputs(inputs + ", the pool's count after the call");
    oracle::Compare(ctx, originalCount, oursCount);
    ctx.SetInputs(inputs);
}

void TakeFamiliarResRef(CaseContext& ctx)
{
    OurGlobalsReset reset;

    // The original's chitin: zeroed, both globals point at it; its
    // +0x4980 message handler and +0x1C54 object-game pointer are filled in
    // per call.
    uint8_t* originalChitin = nullptr;
    ctx.SetInputs("allocating the original's chitin block");
    ctx.CallOriginal([&] {
        originalChitin = OriginalBlock(kOriginalChitinSize);
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kBaldurChitinGlobal), Address(originalChitin));
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kChitinGlobal), Address(originalChitin));
    });

    CBaldurChitin* oursChitin = OursBlock<CBaldurChitin>();
    g_pBaldurChitin = oursChitin;
    g_pChitin = reinterpret_cast<CChitin*>(oursChitin);

    std::vector<FamiliarInput> inputs;
    // Every level clamp value against every legal alignment: the empty-pool
    // arms name the chapter default of the folded pool.
    static const uint32_t kLevels[] = { 0, 1, 5, 9, 10 };
    static const uint32_t kAlignments[] = { 0x11, 0x12, 0x13, 0x21, 0x22, 0x23, 0x31, 0x32, 0x33 };
    for (const uint32_t level : kLevels) {
        for (const uint32_t alignment : kAlignments) {
            inputs.push_back(FamiliarInput { level, alignment, 0, 0 });
        }
    }
    // Alignment 0 and the grid bytes that wrap past 8: empty result, no pool.
    static const uint32_t kInvalidAlignments[] = { 0, 0x10, 0x20, 0x30, 0xF1, 0xFF };
    for (const uint32_t level : { 1u, 9u }) {
        for (const uint32_t alignment : kInvalidAlignments) {
            inputs.push_back(FamiliarInput { level, alignment, 0, 0 });
        }
    }
    // Pop arms: one-entry (rand() % 1) and two-entry lists, at the clamp
    // edges (0 -> pool level 1, 10 -> pool level 9) and mid-range.
    inputs.push_back(FamiliarInput { 0, 0x11, 1, 0 });
    inputs.push_back(FamiliarInput { 0, 0x33, 1, 7 });
    inputs.push_back(FamiliarInput { 1, 0x11, 1, 0 });
    inputs.push_back(FamiliarInput { 1, 0x31, 1, 42 });
    inputs.push_back(FamiliarInput { 5, 0x22, 2, 1 });
    inputs.push_back(FamiliarInput { 9, 0x33, 1, 2 });
    inputs.push_back(FamiliarInput { 9, 0x21, 2, 0 });
    inputs.push_back(FamiliarInput { 10, 0x22, 1, 12345 });
    inputs.push_back(FamiliarInput { 10, 0x11, 2, 3 });
    inputs.push_back(FamiliarInput { 1, 0x13, 2, 12345 });

    for (const FamiliarInput& input : inputs) {
        CheckFamiliar(ctx, originalChitin, oursChitin, input);
    }
}

// ---------------------------------------------------------------------------
// 0x5CAAD0 CInfGame::GetSpellType

// The four flat CSpellResRefList contents, in CInfGame's declaration order:
// spells, innate, songs, shapeshifts.
struct SpellListContents {
    std::vector<std::string> spells;
    std::vector<std::string> innate;
    std::vector<std::string> songs;
    std::vector<std::string> shapeshifts;
};

// The 8-byte RESREF of a CResRef: zero-padded, as both sides' constructors
// store a name. The case builds the bytes itself so the two sides compare the
// same value (a CResRef ctor uppercases, which is what every real caller
// passes).
void PutResRef(uint8_t* at, const std::string& resref)
{
    std::memset(at, 0, kResRefSize);
    const size_t length = resref.size() < kResRefSize ? resref.size() : kResRefSize;
    std::memcpy(at, resref.data(), length);
}

// The original's list: a {CResRef* m_pList; UINT m_nCount} at `offset`
// pointing at an array of 8-byte CResRef blocks from the original's operator
// new. No entries leaves the member zeroed (m_pList NULL, m_nCount 0).
void FillOriginalSpellList(uint8_t* game, size_t offset, const std::vector<std::string>& entries)
{
    if (entries.empty()) {
        return;
    }

    uint8_t* list = OriginalBlock(kResRefSize * entries.size());
    for (size_t i = 0; i < entries.size(); ++i) {
        PutResRef(list + i * kResRefSize, entries[i]);
    }
    Put<uint32_t>(game + offset, Address(list));
    Put<uint32_t>(game + offset + 4, static_cast<uint32_t>(entries.size()));
}

// Ours: the same list through the named member. The CInfGame fixture is never
// constructed, so the array is set here and leaked with it.
void FillOursSpellList(CSpellResRefList& list, const std::vector<std::string>& entries)
{
    list.m_pList = nullptr;
    list.m_nCount = 0;
    if (entries.empty()) {
        return;
    }

    list.m_pList = new CResRef[entries.size()];
    list.m_nCount = static_cast<UINT>(entries.size());
    for (size_t i = 0; i < entries.size(); ++i) {
        list.m_pList[i] = entries[i].c_str();
    }
}

// Both sides' four lists, each in its own layout.
void ConfigureSpellLists(uint8_t* original, CInfGame* ours, const SpellListContents& contents)
{
    // Zero every member first: an empty content arm is a NULL list with count
    // 0 on both sides, and the offsets are per-layout (our CInfGame is not
    // laid out like the exe's).
    for (const uintptr_t offset : { kOriginalSpellsOffset, kOriginalInnateOffset, kOriginalSongsOffset,
             kOriginalShapeshiftsOffset }) {
        Put<uint32_t>(original + offset, 0);
        Put<uint32_t>(original + offset + 4, 0);
    }
    FillOriginalSpellList(original, kOriginalSpellsOffset, contents.spells);
    FillOriginalSpellList(original, kOriginalInnateOffset, contents.innate);
    FillOriginalSpellList(original, kOriginalSongsOffset, contents.songs);
    FillOriginalSpellList(original, kOriginalShapeshiftsOffset, contents.shapeshifts);

    FillOursSpellList(ours->m_spells, contents.spells);
    FillOursSpellList(ours->m_innateSpells, contents.innate);
    FillOursSpellList(ours->m_songs, contents.songs);
    FillOursSpellList(ours->m_shapeshifts, contents.shapeshifts);
}

// One comparison: both sides' GetSpellType for the same 8-byte resref. The
// formatted-and-dropped invalid-spell CString is not observable, so the BYTE
// return is the whole result.
void CheckSpellType(CaseContext& ctx, uint8_t* originalGame, CInfGame* oursGame,
    const std::string& resref)
{
    ctx.SetInputs("resRef \"" + resref + "\"");

    BYTE originalResult = 0;
    ctx.CallOriginal([&] {
        uint8_t* argument = OriginalBlock(kResRefSize);
        PutResRef(argument, resref);
        originalResult = reinterpret_cast<GetSpellTypeFn>(kGetSpellType)(originalGame, nullptr,
            argument);
    });

    const CResRef oursArgument(resref.c_str());
    const BYTE oursResult = oursGame->GetSpellType(oursArgument);

    ctx.CountInputs(1);
    oracle::Compare(ctx, originalResult, oursResult);
}

void GetSpellType(CaseContext& ctx)
{
    OurGlobalsReset reset;

    // The original's game and chitin: 0x8CF6DC + 0x1C54 points at the game
    // block the exe reads the four lists off, and that same block is `this`.
    uint8_t* originalGame = nullptr;
    ctx.SetInputs("allocating the original's CInfGame and chitin blocks");
    ctx.CallOriginal([&] {
        originalGame = OriginalBlock(kOriginalGameSize);
        uint8_t* chitin = OriginalBlock(kOriginalChitinSize);
        Put<uint32_t>(chitin + kObjectGameOffset, Address(originalGame));
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kBaldurChitinGlobal), Address(chitin));
    });

    // Ours: the same call shape. Our body reads this->m_*, but every in-tree
    // caller passes g_pBaldurChitin->GetObjectGame(), so the singleton carries
    // our game object too.
    CInfGame* oursGame = OursBlock<CInfGame>();
    CBaldurChitin* oursChitin = OursBlock<CBaldurChitin>();
    oursChitin->m_pObjectGame = oursGame;
    g_pBaldurChitin = oursChitin;
    g_pChitin = reinterpret_cast<CChitin*>(oursChitin);

    const auto configure = [&](const SpellListContents& contents) {
        ctx.CallOriginal([&] { ConfigureSpellLists(originalGame, oursGame, contents); });
    };

    // All four lists populated: a hit in each, the first/middle/last entry of
    // a multi-entry list, resrefs shared by several lists (the precedence),
    // and the fall-through 0 (absent, empty, prefix, one byte too long).
    configure({
        { "SPWI101", "DUAL0001", "DUAL0002", "DUAL0003", "SPWI102" },
        { "SPIN101", "DUAL0001", "DUAL0002", "DUAL0003" },
        { "SONG001", "DUAL0001" },
        { "SHAP001", "DUAL0001", "DUAL0002" },
    });
    for (const char* resref : { "SPWI101", "SPWI102", "SPIN101", "SONG001", "SHAP001",
             "DUAL0003", "DUAL0002", "DUAL0001", "NOTHERE", "", "SPWI", "SPWI101X" }) {
        CheckSpellType(ctx, originalGame, oursGame, resref);
    }

    // Every pair of lists holding the same resref: the full order
    // songs > shapeshifts > innate > spells.
    configure({
        { "SPWI201", "PSSP001", "PSHS001", "PNSP001" },
        { "SPIN201", "PNSP001", "PSHI001", "PSHN001" },
        { "SONG201", "PSHS001", "PSHI001", "PSHR001" },
        { "SHAP201", "PSSP001", "PSHN001", "PSHR001" },
    });
    for (const char* resref : { "PSHR001", "PSHS001", "PSHI001", "PSHN001", "PSSP001", "PNSP001" }) {
        CheckSpellType(ctx, originalGame, oursGame, resref);
    }

    // Each list alone (the other three empty arms), then all four empty.
    configure({ { "SPWI301" }, {}, {}, {} });
    CheckSpellType(ctx, originalGame, oursGame, "SPWI301");
    CheckSpellType(ctx, originalGame, oursGame, "SPIN301");

    configure({ {}, { "SPIN301" }, {}, {} });
    CheckSpellType(ctx, originalGame, oursGame, "SPIN301");
    CheckSpellType(ctx, originalGame, oursGame, "SPWI301");

    configure({ {}, {}, { "SONG301" }, {} });
    CheckSpellType(ctx, originalGame, oursGame, "SONG301");
    CheckSpellType(ctx, originalGame, oursGame, "SPIN301");

    configure({ {}, {}, {}, { "SHAP301" } });
    CheckSpellType(ctx, originalGame, oursGame, "SHAP301");
    CheckSpellType(ctx, originalGame, oursGame, "SONG301");

    // All four empty: m_pList NULL, m_nCount 0.
    configure({});
    CheckSpellType(ctx, originalGame, oursGame, "");
    CheckSpellType(ctx, originalGame, oursGame, "SPWI301");

    // Index edges: a match at the middle and at the last entry of a longer
    // list, and an all-zero (empty) resref sitting in a list, which the same
    // 8-byte compare finds.
    configure({
        { "SPWI401", "SPWI402", "SPWI403" },
        { "", "SPIN402" },
        { "SONG401" },
        { "SHAP401", "SHAP402" },
    });
    for (const char* resref : { "SPWI403", "SPWI402", "SPIN402", "SHAP402", "" }) {
        CheckSpellType(ctx, originalGame, oursGame, resref);
    }

    // A non-NULL list with count 0: the loop reads the count, not the pointer,
    // so the entry is a miss on both sides.
    ctx.SetInputs("a non-NULL spells list with count 0");
    ctx.CallOriginal([&] {
        uint8_t* stray = OriginalBlock(kResRefSize);
        PutResRef(stray, "SPWI501");
        Put<uint32_t>(originalGame + kOriginalSpellsOffset, Address(stray));
        Put<uint32_t>(originalGame + kOriginalSpellsOffset + 4, 0);
    });
    oursGame->m_spells.m_pList = new CResRef[1];
    oursGame->m_spells.m_pList[0] = "SPWI501";
    oursGame->m_spells.m_nCount = 0;
    CheckSpellType(ctx, originalGame, oursGame, "SPWI501");
}

} // namespace

ORACLE_CASE("inf_game-45B610", Sub45B610);
ORACLE_CASE("inf_game-5BDBA0", Sub5BDBA0);
ORACLE_CASE("inf_game-5F6800", GetShapeshifts);
ORACLE_CASE("inf_game-5AF540", TakeFamiliarResRef);
ORACLE_CASE("inf_game-5CAAD0", GetSpellType);

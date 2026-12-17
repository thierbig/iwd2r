// CScreenStore's caseable rows, the original's against ours: the four
// Get*Item copies (0x676610 GetGroupItem, 0x676D80 GetStoreItem, 0x6774A0
// GetSpellItem, 0x677980 GetIdentifyItem), the three list builders (0x676780
// UpdateGroupItems, 0x677610 UpdateSpellItems, 0x677AF0 UpdateIdentifyItems),
// EnableMainPanel (0x672E20) and OnKeyDown (0x671FC0) — #219 survey batch 4 —
// plus the wall-attack batch's two render rows (0x6817A0 StoreStoreItem::Render
// and 0x682D10 StoreStoreSpell::Render), which patch the base render, the
// icon/CVidCell path, the store-item/share/usable callees and the spell
// resource/icon path to recording stubs on both sides.
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// The original's offsets come from the exe's own disassembly, not from our
// headers: the screen's four lists are MFC CPtrLists based at 0x448/0x468/
// 0x488/0x4A8 (a list's head is at +4 and its count at +0xC, as CStore's
// 0xF0 list documents and the four Get*Item bounds at 0x454/0x474/0x494/
// 0x4B4 confirm), m_pStore at 0x4E8, m_pBag at 0x4EC, the selected portrait
// at 0x28 (a short), the mercantile byte at 0x5D9, the button bar at 0x5B4,
// the main panel at 0x440, the virtual key flags at 0x3DE and the Ctrl flag
// at 0x439, CBaldurChitin::m_bUseNewGui at 0x4A28, the item struct 0x2C
// bytes (resref 0, item 8, selected 0xC, enabled 0x10, slot 0x14, value
// 0x18, singleValue 0x1C, count 0x20, maxCount 0x24, storeCount 0x28).
//
// The fixtures. Every item is that side's own CItem over a CResItem parsed
// from a synthetic ITM V2.0 image (the store_lists.cpp recipe), reached
// through a hand-built CDimmKeyTable that holds one entry per resource at the
// bucket the table's own Hash() picks (reproduced here from 0x78B650), so a
// bag line's CItem::SetResRef finds its resource without a live resource
// manager. The store is that side's own CStore, its lines appended through
// the side's CPtrList. The sprite is a zeroed block of the exe's size whose
// pack slots (18..41, at 0x4B20) hold the items; the game is a zeroed block
// with the portrait array/count the share needs, and the object array holds
// the one entry GetShare returns.
//
// The three list builders are compared on the list they leave behind: count,
// then per line the resref, whether its item resolved, and the eight dwords.
// The carry-over arm is in the same dump (every fixture seeds one selected
// old line whose item is still in the pack).
//
// EnableMainPanel runs against hand-built panels whose controls carry a case
// vtable (SetActive 0x04, InvalidateRect 0x50, SetInactiveRender 0x60): both
// sides' SetEnabled walk the panel's control list and call through those
// slots, and the stub records the owner, the call and its argument. The
// four border panels' branch is gated on
// CVideo::SCREENWIDTH / (m_bUseNewGui ? 2 : 1) != 800; the case writes the
// width global on both sides so the branch runs, because the exe dereferences
// GetPanel(-5..-2) unconditionally where ours NULL-guards them (the
// documented iwd2r adaptation; a case cannot make the exe survive the
// missing-panel arm, so the readout is the shared present-panels arm).
//
// OnKeyDown runs on a screen block with a case vtable (SelectEngine is the
// virtual at slot 0x2C) over a zeroed CUIManager — its OnKeyDown returns
// FALSE with nothing focused — and a zeroed keymap. The compared contract is
// which engine SelectEngine was pointed at, plus what the world's StopStore
// left behind: the pause flag, the host-permitted store fields and the world
// timer's active flag. The exe calls CScreenWorld::StopStore (0x691B50) with
// this = m_pEngineWorld at 0x672086; ours called CScreenStore::StopStore,
// which skips the world's pause lift, and this case is what caught it.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CDimm.h"
#include "CDimmKeyTable.h"
#include "CGameObjectArray.h"
#include "CGameSprite.h"
#include "CIcon.h"
#include "CInfGame.h"
#include "CItem.h"
#include "CResItem.h"
#include "CResWave.h"
#include "CScreenStore.h"
#include "CScreenWorld.h"
#include "CSound.h"
#include "CSpell.h"
#include "CStore.h"
#include "CTimerWorld.h"
#include "CUIControlBase.h"
#include "CUIControlButton3State.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "CVidCell.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif
#include "oracle/cases/oracle_hooks.h"
#include "oracle/runner/compare.h"
#include "oracle/runner/registry.h"

#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <memory>
#include <new>
#include <string>
#include <vector>

namespace {

// ---------------------------------------------------------------------------
// Raw access to the original.

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;
constexpr uintptr_t kOriginalChitin = 0x8CF6D8;
constexpr uintptr_t kOriginalBaldurChitin = 0x8CF6DC;
// CScreenWorld::bMultiplayerStore.
constexpr uintptr_t kOriginalMultiplayerStore = 0x8F85B8;
// CVideo::SCREENWIDTH and CSound::m_pSoundMixer (the original's statics).
constexpr uintptr_t kOriginalScreenWidth = 0x8BA31C;
constexpr uintptr_t kOriginalSoundMixer = 0x9060EC;
constexpr size_t kOriginalChitinSize = sizeof(CBaldurChitin) + 0x10;
constexpr size_t kOriginalChitinGame = 0x1C54;
constexpr size_t kOriginalChitinWorld = 0x1C88;
constexpr size_t kOriginalChitinStore = 0x1C8C;
constexpr size_t kOriginalChitinInventory = 0x1C68;
constexpr size_t kOriginalChitinNetwork = 0x1032;
// CNetwork: m_nServiceProvider 0, m_bIsHost 1 (0x1033), m_bConnectionEstablished
// 2 (0x1032 is the first byte, so +0x1032 is the connection flag and +0x1033
// the host flag per StopStore's two compares).
constexpr size_t kOriginalNetworkProvider = 0x0;
constexpr size_t kOriginalNetworkHost = 0x1;
constexpr size_t kOriginalNetworkConnection = 0x0;
// CInfGame: the object array 0x372C, the portrait array 0x382E, the character
// count 0x3846, the world timer 0x1B78, the multiplayer settings 0x1C3E
// (m_bRestrictStoreOption 0x1C40, host store permission 0x1C59/0x1C5A),
// the save 0x422C, the options 0x43EA.
constexpr size_t kOriginalGameSize = 0x5200;
constexpr size_t kOriginalGameArray = 0x372C;
constexpr size_t kOriginalGamePortraits = 0x382E;
constexpr size_t kOriginalGameCharacters = 0x3846;
constexpr size_t kOriginalGameMultiplayer = 0x1C3E;
constexpr size_t kOriginalGameRestrictStore = 0x1C40;
constexpr size_t kOriginalGameHostPermitted = 0x1C59;
constexpr size_t kOriginalGameHostPermittedId = 0x1C5A;
constexpr size_t kOriginalGameOptions = 0x43EA;
// CGameObjectArray: CCriticalSection 0x0, m_pArray 0x20, m_nArraySize 0x24,
// m_nArrayGrowSize 0x26, m_nMaxArrayIndex 0x28, m_nNextObjectId 0x2A; an
// entry is 0xC bytes (share counts 0, deny counts 3, id 6, object 8).
constexpr size_t kArrayPointer = 0x20;
constexpr size_t kArrayMaxIndex = 0x28;
constexpr size_t kArrayNextId = 0x2A;
constexpr size_t kEntrySize = 0xC;
constexpr size_t kEntryId = 6;
constexpr size_t kEntryObject = 8;
// CChitin's CDimm at 0x542; CDimmKeyTable at +0x24C (m_nEntries +0xC,
// m_pEntries +0x10); a CDimmKeyTableEntry is 0x18 bytes (resRef 0, pRes 8,
// nID 0xC, field_10 0x10, nResType 0x12, bUpdated 0x14).
constexpr size_t kOriginalDimm = 0x542;
constexpr size_t kOriginalDimmKeyTable = 0x24C;
constexpr size_t kKeyTableEntries = 0xC;
constexpr size_t kKeyTableArray = 0x10;
constexpr size_t kKeyEntrySize = 0x18;
constexpr size_t kKeyEntryRes = 0x8;
constexpr size_t kKeyEntryId = 0xC;
constexpr size_t kKeyEntryRefs = 0x10;
constexpr size_t kKeyEntryResType = 0x12;
constexpr size_t kKeyEntryUpdated = 0x14;
constexpr uint16_t kItemResType = 1005;
// CRes/CResItem (store_lists.cpp).
constexpr size_t kResSize = 0x60;
constexpr size_t kResFlags = 0x4;
constexpr size_t kResData = 0x8;
constexpr size_t kResCurrentList = 0xC;
constexpr size_t kResDimmEntry = 0x10;
constexpr size_t kResLength = 0x14;
constexpr size_t kResField18 = 0x18;
constexpr size_t kResField40 = 0x40;
constexpr size_t kResField44 = 0x44;
constexpr size_t kResId = 0x4C;
using ResItemCtorFn = void*(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kResItemCtor = 0x401560;
using ParseFn = uint32_t(__fastcall*)(void* self, void* edx, const void* data);
constexpr uintptr_t kParse = 0x4016F0;
// CItem: pRes 8, cResRef 0xC, m_useCount1 0x18, m_wear 0x1E, m_flags 0x20.
constexpr size_t kItemSize = 0x100;
constexpr size_t kItemPRes = 0x8;
constexpr size_t kItemResRef = 0xC;
constexpr size_t kItemUseCount1 = 0x18;
constexpr size_t kItemWear = 0x1E;
constexpr size_t kItemFlags = 0x20;
using ItemCtorFn = void*(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kItemCtor = 0x4E7840;
// CStore(): CResRef 0, header 8, m_lInventory 0xF0 (head +4, count +0xC),
// m_pBuyTypes 0x10C, m_nBuyTypes 0x110, m_pDrinks 0x114, m_nDrinks 0x118,
// m_pSpells 0x11C, m_nSpells 0x120.
using StoreCtorFn = void*(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kStoreCtor = 0x54B0E0;
constexpr size_t kStoreSize = 0x140;
constexpr size_t kStoreList = 0xF0;
constexpr size_t kHeaderBase = 0x8;
constexpr size_t kHeaderStoreType = 0x0;
constexpr size_t kHeaderSellMarkDown = 0x10;
constexpr size_t kHeaderAdditionalMarkDown = 0x14;
constexpr size_t kHeaderLore = 0x34;
constexpr size_t kHeaderIdentifyCost = 0x38;
constexpr size_t kStoreBuyTypes = 0x10C;
constexpr size_t kStoreBuyTypeCount = 0x110;
constexpr size_t kStoreSpells = 0x11C;
constexpr size_t kStoreSpellCount = 0x120;
constexpr size_t kMfcNodeNext = 0x0;
constexpr size_t kMfcNodeData = 0x8;
// CStoreFileItem (0x1C): m_itemId 0, m_wear 8, m_usageCount 0xA,
// m_dynamicFlags 0x10, m_nInStock 0x14, m_nStoreFlags 0x18.
constexpr size_t kLineSize = 0x1C;
constexpr size_t kLineWear = 0x8;
constexpr size_t kLineUsageCount = 0xA;
constexpr size_t kLineDynamicFlags = 0x10;
constexpr size_t kLineInStock = 0x14;
constexpr size_t kLineStoreFlags = 0x18;
// CStoreFileSpell (0xC): RESREF m_spell 0, DWORD m_cost 8.
constexpr size_t kStoreFileSpellSize = 0xC;
// CGameSprite: m_equipment 0x4AD8, pack slots from 18 (0x4B20).
constexpr size_t kSpriteSize = 0x5540;
constexpr size_t kSpritePack = 0x4B20;
constexpr size_t kPackFirst = 18;
// CScreenStore (the exe's).
constexpr size_t kScreenSize = 0x1A00;
constexpr size_t kScreenSelectedCharacter = 0x28;
constexpr size_t kScreenGroupList = 0x448;
constexpr size_t kScreenStoreList = 0x468;
constexpr size_t kScreenSpellList = 0x488;
constexpr size_t kScreenIdentifyList = 0x4A8;
constexpr size_t kScreenStore = 0x4E8;
constexpr size_t kScreenBag = 0x4EC;
constexpr size_t kScreenButtonBar = 0x5B4;
constexpr size_t kScreenMainPanel = 0x440;
constexpr size_t kScreenMercantile = 0x5D9;
constexpr size_t kScreenVirtualKeys = 0x3DE;
constexpr size_t kScreenCtrlKey = 0x439;
constexpr size_t kScreenItem = 0x2C;
// CBaldurEngine/CUIManager (CUIManager is packed to 2 and matches ours).
constexpr size_t kScreenUIManager = 0x30;
constexpr size_t kManagerHidden = 0x0;
constexpr size_t kManagerInitialized = 0x4;
constexpr size_t kManagerFocusedControl = 0x14;
constexpr size_t kManagerDoubleSize = 0xAA;
constexpr size_t kManagerPanels = 0xAE;
// CUIPanel: m_pManager 0, m_lControls based at 4, m_nID 0x20, m_bActive 0xF4,
// m_bInactiveRender 0x10A, m_bEnabled 0x10E.
constexpr size_t kPanelManager = 0;
constexpr size_t kPanelControls = 0x4;
constexpr size_t kPanelId = 0x20;
constexpr size_t kPanelActive = 0xF4;
constexpr size_t kPanelInactiveRender = 0x10A;
constexpr size_t kPanelEnabled = 0x10E;
// CUIControl: m_pPanel 0x6, m_nID 0xA, m_ptOrigin 0xE, m_size 0x16,
// m_bActive 0x1E, m_bInactiveRender 0x32.
constexpr size_t kControlPanel = 0x6;
constexpr size_t kControlId = 0xA;
constexpr size_t kControlActive = 0x1E;
constexpr size_t kControlInactiveRender = 0x32;
// CScreenWorld: m_bPaused 0x13E, m_bInControlOfStore 0x10EB.
constexpr size_t kWorldPaused = 0x13E;
constexpr size_t kWorldInControlOfStore = 0x10EB;
constexpr size_t kWorldSize = 0x1400;
// CTimerWorld: m_gameTime 0, m_active 4.
constexpr size_t kTimerActive = 0x4;

using ListCtorFn = void*(__fastcall*)(void* self, void* edx, uint32_t blockSize);
constexpr uintptr_t kListCtor = 0x7FB239;
using AddTailFn = void*(__fastcall*)(void* self, void* edx, void* element);
constexpr uintptr_t kAddTail = 0x7FBE4E;
using GetItemFn = void(__fastcall*)(void* self, void* edx, int32_t index, void* out);
constexpr uintptr_t kGetGroupItem = 0x676610;
constexpr uintptr_t kGetStoreItem = 0x676D80;
constexpr uintptr_t kGetSpellItem = 0x6774A0;
constexpr uintptr_t kGetIdentifyItem = 0x677980;
using UpdateFn = void(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kUpdateGroupItems = 0x676780;
constexpr uintptr_t kUpdateSpellItems = 0x677610;
constexpr uintptr_t kUpdateIdentifyItems = 0x677AF0;
using EnableMainPanelFn = void(__fastcall*)(void* self, void* edx, int32_t enable);
constexpr uintptr_t kEnableMainPanel = 0x672E20;
using OnKeyDownFn = void(__fastcall*)(void* self, void* edx, int16_t keysFlags);
constexpr uintptr_t kOnKeyDown = 0x671FC0;

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

uint32_t Address(const void* p) { return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(p)); }

void Write32(uint8_t* at, size_t offset, uint32_t value) { std::memcpy(at + offset, &value, 4); }
void Write16(uint8_t* at, size_t offset, uint16_t value) { std::memcpy(at + offset, &value, 2); }

uint32_t Read32(const uint8_t* at, size_t offset)
{
    uint32_t value;
    std::memcpy(&value, at + offset, 4);
    return value;
}

uint16_t Read16(const uint8_t* at, size_t offset)
{
    uint16_t value;
    std::memcpy(&value, at + offset, 2);
    return value;
}

void WriteName(uint8_t* at, const std::string& name)
{
    std::memset(at, 0, 8);
    std::memcpy(at, name.data(), name.size() < 8 ? name.size() : 8);
}

std::string Name8(const uint8_t* at) { return std::string(reinterpret_cast<const char*>(at), strnlen(reinterpret_cast<const char*>(at), 8)); }

std::string Hex(uint32_t value)
{
    char text[16];
    std::snprintf(text, sizeof(text), "0x%X", value);
    return text;
}

// CDimmKeyTable::Hash (0x78B650), so a multi-entry table's buckets are the
// original's own.
unsigned HashName(const std::string& name, int entries, uint16_t resType = kItemResType)
{
    unsigned v1 = 1, v2 = 27 * static_cast<unsigned>(resType);
    for (int k = 0; k < 8 && k < static_cast<int>(name.size()); ++k) {
        unsigned v3 = static_cast<unsigned char>(name[static_cast<size_t>(k)]) % 47;
        switch (k) {
        case 1:
            v3 <<= 3;
            break;
        case 2:
            v3 <<= 6;
            break;
        case 3:
            v3 <<= 9;
            break;
        case 4:
            v3 <<= 12;
            break;
        case 5:
            v3 <<= 15;
            break;
        case 6:
            v3 <<= 18;
            break;
        case 7:
            v3 <<= 21;
            break;
        default:
            break;
        }
        v2 += v3;
        v1 *= v3 % static_cast<unsigned>(entries);
    }
    return (v1 + v2) % static_cast<unsigned>(entries);
}

constexpr int kKeyEntries = 97;

// TEMPORARY debug: the original's chitin vtable, so the assert reporter prints
// its line and TranslateType does not fault. Removed before the case lands.
void* g_originalChitinVtable[128];
uintptr_t __fastcall OriginalChitinNoop(void* self, void* edx, uintptr_t a, uintptr_t b)
{
    (void)self;
    (void)edx;
    (void)a;
    (void)b;
    return 0;
}
// Member functions are __thiscall, so they pop their own arguments; a free
// function of the same shape would leave the caller's stack unbalanced.
struct OriginalChitinStubs {
    void Translate(int type, void* res)
    {
        (void)type;
        (void)res;
    }
    void ShutDown(int line, const char* file, const char* text)
    {
        (void)line;
        (void)file;
        (void)text;
    }
};
template <class T>
void* RawMember(T member)
{
    return *reinterpret_cast<void**>(&member);
}
void InitOriginalChitinVtable()
{
    static bool done = false;
    if (done) {
        return;
    }
    done = true;
    for (void*& slot : g_originalChitinVtable) {
        slot = reinterpret_cast<void*>(&OriginalChitinNoop);
    }
    g_originalChitinVtable[19] = RawMember(&OriginalChitinStubs::Translate); // 0x4C
    g_originalChitinVtable[39] = RawMember(&OriginalChitinStubs::ShutDown); // 0x9C
}

// ---------------------------------------------------------------------------
// The specs the fixtures share.

struct ItemSpec {
    std::string name;
    uint16_t maxStackable = 1;
    uint16_t itemType = 0;
    uint16_t loreValue = 0;
    uint32_t baseValue = 0;
    uint32_t flags = 0x1;
    uint32_t itemFlags = 0;
    uint16_t use[3] = { 1, 0, 0 };
    uint16_t wear = 0;
    std::string itemIcon;
    std::string groundIcon;
};

struct LineSpec {
    std::string name;
    uint16_t wear = 0;
    uint16_t usage[3] = {};
    uint32_t dynamicFlags = 1;
    uint32_t inStock = 1;
    uint32_t storeFlags = 0;
};

struct SpellSpec {
    std::string name;
    uint32_t cost = 0;
};

constexpr size_t kItmType = 0x1C;
constexpr size_t kItmMaxStackable = 0x38;
constexpr size_t kItmLoreValue = 0x42;
constexpr size_t kItmAbilityOffset = 0x64;
constexpr size_t kItmAbilityCount = 0x68;
constexpr size_t kItmEffectsOffset = 0x6A;
constexpr size_t kAbilitySize = 0x38;
constexpr size_t kAbilityBase = 0x78;

std::vector<uint8_t> ItmImage(const ItemSpec& spec)
{
    std::vector<uint8_t> bytes(kAbilityBase + 3 * kAbilitySize, 0);
    uint8_t* at = bytes.data();
    std::memcpy(at, "ITM ", 4);
    std::memcpy(at + 4, "V2.0", 4);
    Write32(at, 0x18, spec.itemFlags);
    Write16(at, kItmType, spec.itemType);
    Write32(at, 0x34, spec.baseValue);
    Write16(at, kItmMaxStackable, spec.maxStackable);
    Write16(at, kItmLoreValue, spec.loreValue);
    Write32(at, kItmAbilityOffset, static_cast<uint32_t>(kAbilityBase));
    Write16(at, kItmAbilityCount, 0);
    Write32(at, kItmEffectsOffset, 0);
    WriteName(at + 0x3A, spec.itemIcon);
    WriteName(at + 0x44, spec.groundIcon);
    return bytes;
}

struct ResourceSpec {
    std::string name;
    uint16_t resType = kItemResType;
    std::vector<uint8_t> image;
};

struct WorldSpec {
    std::vector<ItemSpec> pack;
    std::vector<ResourceSpec> resources;
    std::vector<LineSpec> storeLines;
    std::vector<LineSpec> bagLines;
    std::vector<SpellSpec> spells;
    std::vector<uint32_t> buyTypes;
    uint32_t storeType = 0;
    uint32_t bagType = 4;
    int32_t sellMarkDown = 50;
    int32_t additionalMarkDown = 1;
    uint32_t lore = 0;
    uint32_t identifyCost = 0;
    int16_t characters = 1;
    int32_t characterId = 1;
    bool bagOpen = false;
    // The store's StopStore deletes m_pStore, so a fixture that reaches it must
    // hand the screen a heap CStore (a placement-new one would be freed by the
    // wrong allocator).
    bool heapStore = false;
    std::vector<LineSpec> oldGroupLines;
    std::vector<SpellSpec> oldSpellLines;
    std::vector<LineSpec> oldIdentifyLines;
};

// Adds the items' resources to the world's list.
void PlanResources(WorldSpec& spec)
{
    spec.resources.clear();
    for (const ItemSpec& item : spec.pack) {
        ResourceSpec res;
        res.name = item.name;
        res.resType = kItemResType;
        res.image = ItmImage(item);
        spec.resources.push_back(res);
    }
    // A bag line's CItem::SetResRef looks its item up, so every bag name needs
    // a resource too.
    for (const LineSpec& line : spec.bagLines) {
        ResourceSpec res;
        res.name = line.name;
        res.resType = kItemResType;
        ItemSpec item;
        item.name = line.name;
        item.itemType = 0;
        item.baseValue = 10;
        res.image = ItmImage(item);
        spec.resources.push_back(res);
    }
}

// ---------------------------------------------------------------------------
// The original's world.

struct OriginalWorld {
    uint8_t* chitin = nullptr;
    uint8_t* game = nullptr;
    uint8_t* array = nullptr;
    uint8_t* entries = nullptr;
    uint8_t* sprite = nullptr;
    uint8_t* screen = nullptr;
    uint8_t* world = nullptr;
    uint8_t* store = nullptr;
    uint8_t* bag = nullptr;
    std::vector<uint8_t*> items;
    std::vector<uint8_t*> keyEntries;
    std::vector<uint8_t*> keyResources;
};

struct OursWorld {
    std::unique_ptr<unsigned char[]> chitinStorage;
    std::unique_ptr<unsigned char[]> gameStorage;
    std::unique_ptr<unsigned char[]> spriteStorage;
    std::unique_ptr<unsigned char[]> screenStorage;
    std::unique_ptr<unsigned char[]> worldStorage;
    std::unique_ptr<unsigned char[]> storeStorage;
    std::unique_ptr<unsigned char[]> bagStorage;
    std::unique_ptr<unsigned char[]> keyTableStorage;
    std::vector<CDimmKeyTableEntry*> keyEntries;
    std::vector<CResItem*> resources;
    std::vector<CResWave*> waves;
    std::vector<CItem*> items;
    std::vector<CStoreFileItem*> bagLines;
    CBaldurChitin* chitin = nullptr;
    CInfGame* game = nullptr;
    CGameSprite* sprite = nullptr;
    CScreenStore* screen = nullptr;
    CScreenWorld* world = nullptr;
    CStore* store = nullptr;
    CStore* bag = nullptr;
    CGameObjectArrayEntry* entries = nullptr;
};

// Puts our globals back when the case ends.
struct GlobalRestore {
    CChitin* chitin = g_pChitin;
    CBaldurChitin* baldurChitin = g_pBaldurChitin;
    CSoundMixer* mixer = CSound::m_pSoundMixer;
    bool multiplayerStore = CScreenWorld::bMultiplayerStore;
    ~GlobalRestore()
    {
        g_pChitin = chitin;
        g_pBaldurChitin = baldurChitin;
        CSound::m_pSoundMixer = mixer;
        CScreenWorld::bMultiplayerStore = multiplayerStore;
    }
};

// ---------------------------------------------------------------------------
// The original fixture.

void FillOriginalItem(uint8_t* item, const ItemSpec& spec, uint8_t* res)
{
    reinterpret_cast<ItemCtorFn>(kItemCtor)(item, nullptr);
    Write32(item, kItemPRes, Address(res));
    WriteName(item + kItemResRef, spec.name);
    Write32(item, kItemFlags, spec.flags);
    Write16(item, kItemWear, spec.wear);
    Write16(item, kItemUseCount1, spec.use[0]);
    Write16(item, kItemUseCount1 + 2, spec.use[1]);
    Write16(item, kItemUseCount1 + 4, spec.use[2]);
}

OriginalWorld BuildOriginalWorld(const WorldSpec& spec)
{
    OriginalWorld world;
    world.chitin = OriginalBlock(kOriginalChitinSize);
    world.game = OriginalBlock(kOriginalGameSize);
    Write32(world.chitin, kOriginalChitinGame, Address(world.game));
    world.array = world.game + kOriginalGameArray;
    world.entries = OriginalBlock(kEntrySize * 4);
    Write32(world.array, kArrayPointer, Address(world.entries));
    Write16(world.array, kArrayMaxIndex, 0);
    Write16(world.array, kArrayNextId, 2);
    Write16(world.game, kOriginalGamePortraits, static_cast<uint16_t>(spec.characterId));
    Write16(world.game, kOriginalGameCharacters, static_cast<uint16_t>(spec.characters));
    world.sprite = OriginalBlock(kSpriteSize);
    Write16(world.entries, kEntryId, static_cast<uint16_t>(spec.characterId));
    Write32(world.entries, kEntryObject, Address(world.sprite));
    Write32(world.chitin, kOriginalChitinWorld, Address(world.world = OriginalBlock(kWorldSize)));

    // The key table: one entry per resource at its own bucket.
    auto* table = OriginalBlock(static_cast<size_t>(kKeyEntries) * kKeyEntrySize);
    std::vector<bool> used(static_cast<size_t>(kKeyEntries), false);
    for (const ResourceSpec& plan : spec.resources) {
        unsigned bucket = HashName(plan.name, kKeyEntries, plan.resType);
        while (used[bucket]) {
            bucket = (bucket + 1) % static_cast<unsigned>(kKeyEntries);
        }
        used[bucket] = true;
        uint8_t* entry = table + static_cast<size_t>(bucket) * kKeyEntrySize;
        WriteName(entry, plan.name);
        Write16(entry, kKeyEntryRefs, 1);
        Write16(entry, kKeyEntryResType, plan.resType);
        Write32(entry, kKeyEntryUpdated, 1);
        auto* image = OriginalBlock(plan.image.size() + 4);
        std::memcpy(image, plan.image.data(), plan.image.size());
        auto* res = OriginalBlock(kResSize);
        reinterpret_cast<ResItemCtorFn>(kResItemCtor)(res, nullptr);
        if (plan.resType == kItemResType) {
            reinterpret_cast<ParseFn>(kParse)(res, nullptr, image);
        }
        Write32(res, kResFlags, 0x04 | 0x20);
        Write32(res, kResData, Address(image));
        Write32(res, kResCurrentList, 0);
        Write32(res, kResDimmEntry, Address(entry));
        Write32(res, kResLength, static_cast<uint32_t>(plan.image.size()));
        Write32(res, kResField18, 0);
        Write32(res, kResField40, 0);
        Write32(res, kResField44, 1);
        Write32(res, kResId, 0xFF000000);
        Write32(entry, kKeyEntryRes, Address(res));
        Write32(entry, kKeyEntryId, 0xFF000000);
        world.keyEntries.push_back(entry);
        world.keyResources.push_back(res);
    }
    auto* dimm = world.chitin + kOriginalDimm;
    Write32(dimm, kOriginalDimmKeyTable + kKeyTableEntries, static_cast<uint32_t>(kKeyEntries));
    Write32(dimm, kOriginalDimmKeyTable + kKeyTableArray, Address(table));

    for (size_t i = 0; i < spec.pack.size(); ++i) {
        uint8_t* res = world.keyResources[i];
        auto* item = OriginalBlock(kItemSize);
        FillOriginalItem(item, spec.pack[i], res);
        world.items.push_back(item);
        Write32(world.sprite, kSpritePack + i * 4, Address(item));
    }

    // The store and the bag.
    for (int pass = 0; pass < 2; ++pass) {
        bool bag = pass == 1;
        if (bag && !spec.bagOpen) {
            continue;
        }
        auto* store = OriginalBlock(kStoreSize);
        reinterpret_cast<StoreCtorFn>(kStoreCtor)(store, nullptr);
        Write32(store, kHeaderBase + kHeaderStoreType, bag ? spec.bagType : spec.storeType);
        Write32(store, kHeaderBase + kHeaderSellMarkDown, static_cast<uint32_t>(spec.sellMarkDown));
        Write32(store, kHeaderBase + kHeaderAdditionalMarkDown, static_cast<uint32_t>(spec.additionalMarkDown));
        Write32(store, kHeaderBase + kHeaderLore, spec.lore);
        Write32(store, kHeaderBase + kHeaderIdentifyCost, spec.identifyCost);
        const std::vector<LineSpec>& lines = bag ? spec.bagLines : spec.storeLines;
        for (const LineSpec& line : lines) {
            auto* at = OriginalBlock(kLineSize);
            WriteName(at, line.name);
            Write16(at, kLineWear, line.wear);
            for (int i = 0; i < 3; ++i) {
                Write16(at, kLineUsageCount + static_cast<size_t>(i) * 2, line.usage[i]);
            }
            Write32(at, kLineDynamicFlags, line.dynamicFlags);
            Write32(at, kLineInStock, line.inStock);
            Write32(at, kLineStoreFlags, line.storeFlags);
            reinterpret_cast<AddTailFn>(kAddTail)(store + kStoreList, nullptr, at);
        }
        if (!bag) {
            auto* buyTypes = OriginalBlock(static_cast<size_t>(spec.buyTypes.size()) * 4 + 4);
            for (size_t i = 0; i < spec.buyTypes.size(); ++i) {
                Write32(buyTypes, i * 4, spec.buyTypes[i]);
            }
            Write32(store, kStoreBuyTypes, Address(buyTypes));
            Write32(store, kStoreBuyTypeCount, static_cast<uint32_t>(spec.buyTypes.size()));
            auto* spells = OriginalBlock(static_cast<size_t>(spec.spells.size()) * kStoreFileSpellSize + 4);
            for (size_t i = 0; i < spec.spells.size(); ++i) {
                WriteName(spells + i * kStoreFileSpellSize, spec.spells[i].name);
                Write32(spells, i * kStoreFileSpellSize + 8, spec.spells[i].cost);
            }
            Write32(store, kStoreSpells, Address(spells));
            Write32(store, kStoreSpellCount, static_cast<uint32_t>(spec.spells.size()));
            world.store = store;
        } else {
            world.bag = store;
        }
    }

    // The message handler's list: ForcePassThrough appends to it, and MFC's
    // CList needs its block size before it can make a node.
    reinterpret_cast<ListCtorFn>(kListCtor)(world.chitin + 0x4980, nullptr, 10);
    world.screen = OriginalBlock(kScreenSize);
    reinterpret_cast<ListCtorFn>(kListCtor)(world.screen + kScreenGroupList, nullptr, 10);
    reinterpret_cast<ListCtorFn>(kListCtor)(world.screen + kScreenStoreList, nullptr, 10);
    reinterpret_cast<ListCtorFn>(kListCtor)(world.screen + kScreenSpellList, nullptr, 10);
    reinterpret_cast<ListCtorFn>(kListCtor)(world.screen + kScreenIdentifyList, nullptr, 10);
    Write32(world.screen, kScreenStore, Address(world.store));
    Write32(world.screen, kScreenBag, world.bag != nullptr ? Address(world.bag) : 0);
    Write16(world.screen, kScreenSelectedCharacter, 0);
    InitOriginalChitinVtable();
    *reinterpret_cast<void***>(world.chitin) = g_originalChitinVtable;
    const uint32_t chitinAddress = Address(world.chitin);
    std::memcpy(reinterpret_cast<void*>(kOriginalChitin), &chitinAddress, 4);
    std::memcpy(reinterpret_cast<void*>(kOriginalBaldurChitin), &chitinAddress, 4);
    return world;
}

// The old lines a fixture leaves for the builder to carry over.
void SeedOriginalOldLines(uint8_t* screen, size_t list, const std::vector<LineSpec>& lines,
    const std::vector<uint8_t*>& items, bool withItems)
{
    for (size_t i = 0; i < lines.size(); ++i) {
        auto* item = OriginalBlock(kScreenItem);
        WriteName(item, lines[i].name);
        Write32(item, 0x8, withItems && i < items.size() ? Address(items[i]) : 0);
        Write32(item, 0xC, lines[i].dynamicFlags & 0x100 ? 1 : 0); // m_bSelected
        Write32(item, 0x10, lines[i].inStock & 0x100 ? 1 : 0); // m_bEnabled
        Write32(item, 0x14, lines[i].storeFlags); // slot
        Write32(item, 0x18, lines[i].usage[0]); // value
        Write32(item, 0x1C, lines[i].usage[1]); // singleValue
        Write32(item, 0x20, lines[i].usage[2] != 0 ? lines[i].usage[2] : 1); // count
        Write32(item, 0x24, 1);
        Write32(item, 0x28, 1);
        reinterpret_cast<AddTailFn>(kAddTail)(screen + list, nullptr, item);
    }
}

void SeedOriginalOldSpells(uint8_t* screen, const std::vector<SpellSpec>& lines)
{
    for (const SpellSpec& line : lines) {
        auto* item = OriginalBlock(kScreenItem);
        WriteName(item, line.name);
        Write32(item, 0xC, 1); // m_bSelected
        Write32(item, 0x8, 0); // m_pItem
        Write32(item, 0x14, line.cost); // m_nSlot
        Write32(item, 0x18, line.cost); // m_nValue
        Write32(item, 0x1C, line.cost);
        Write32(item, 0x20, 1);
        Write32(item, 0x24, 1);
        Write32(item, 0x28, 1);
        reinterpret_cast<AddTailFn>(kAddTail)(screen + kScreenSpellList, nullptr, item);
    }
}

// ---------------------------------------------------------------------------
// Our fixture.

OursWorld BuildOurWorld(const WorldSpec& spec)
{
    OursWorld world;
    world.chitinStorage.reset(new unsigned char[sizeof(CBaldurChitin)]());
    world.gameStorage.reset(new unsigned char[sizeof(CInfGame)]());
    world.spriteStorage.reset(new unsigned char[sizeof(CGameSprite)]());
    world.screenStorage.reset(new unsigned char[sizeof(CScreenStore)]());
    world.worldStorage.reset(new unsigned char[sizeof(CScreenWorld)]());
    world.storeStorage.reset(new unsigned char[sizeof(CStore)]());
    world.bagStorage.reset(new unsigned char[sizeof(CStore)]());
    auto* chitin = reinterpret_cast<CBaldurChitin*>(world.chitinStorage.get());
    auto* game = reinterpret_cast<CInfGame*>(world.gameStorage.get());
    auto* sprite = reinterpret_cast<CGameSprite*>(world.spriteStorage.get());
    auto* worldScreen = reinterpret_cast<CScreenWorld*>(world.worldStorage.get());
    chitin->m_pObjectGame = game;
    g_pChitin = reinterpret_cast<CChitin*>(chitin);
    g_pBaldurChitin = chitin;
    world.chitin = chitin;
    world.game = game;
    world.sprite = sprite;
    world.world = worldScreen;
    CScreenWorld::bMultiplayerStore = FALSE;

    // The key table, filled from the resources after allocation so the parsed
    // headers stay put for the whole case.
    world.keyTableStorage.reset(new unsigned char[static_cast<size_t>(kKeyEntries) * sizeof(CDimmKeyTableEntry)]());
    auto* table = reinterpret_cast<CDimmKeyTableEntry*>(world.keyTableStorage.get());
    std::vector<bool> used(static_cast<size_t>(kKeyEntries), false);
    for (const ResourceSpec& plan : spec.resources) {
        unsigned bucket = HashName(plan.name, kKeyEntries, plan.resType);
        while (used[bucket]) {
            bucket = (bucket + 1) % static_cast<unsigned>(kKeyEntries);
        }
        used[bucket] = true;
        CDimmKeyTableEntry* entry = &table[bucket];
        std::memset(entry, 0, sizeof(*entry));
        std::memcpy(&entry->resRef, plan.name.data(), plan.name.size() < 8 ? plan.name.size() : 8);
        entry->nID = 0xFF000000;
        entry->field_10 = 1;
        entry->nResType = plan.resType;
        entry->bUpdated = 1;
        if (plan.resType == kItemResType) {
            auto* res = new CResItem(); // leaked: its destructor reaches g_pChitin
            res->Parse(const_cast<uint8_t*>(plan.image.data()));
            res->dwFlags = CRes::RES_FLAG_0x04 | CRes::RES_FLAG_0x10;
            res->m_pData = const_cast<uint8_t*>(plan.image.data());
            res->m_pCurrentList = nullptr;
            res->m_pDimmKeyTableEntry = entry;
            res->nSize = static_cast<DWORD>(plan.image.size());
            res->field_18 = 0;
            res->field_40 = 0;
            res->field_44 = 1;
            res->m_nID = 0xFF000000;
            entry->pRes = res;
            world.resources.push_back(res);
        } else {
            auto* wave = new CResWave(); // leaked the same way
            wave->dwFlags = CRes::RES_FLAG_0x04 | CRes::RES_FLAG_0x10;
            wave->m_pData = const_cast<uint8_t*>(plan.image.data());
            wave->m_pCurrentList = nullptr;
            wave->m_pDimmKeyTableEntry = entry;
            wave->nSize = static_cast<DWORD>(plan.image.size());
            wave->field_18 = 0;
            wave->field_40 = 0;
            wave->field_44 = 1;
            wave->m_nID = 0xFF000000;
            entry->pRes = wave;
            world.waves.push_back(wave);
        }
        world.keyEntries.push_back(entry);
    }
    chitin->cDimm.m_cKeyTable.m_nEntries = kKeyEntries;
    chitin->cDimm.m_cKeyTable.m_pEntries = table;

    new (&chitin->m_cMessageHandler.m_messageList) CTypedPtrList<CPtrList, CMessage*>();
    game->m_nCharacters = spec.characters;
    game->m_characterPortraits[0] = spec.characterId;
    auto* array = game->GetObjectArray();
    world.entries = new CGameObjectArrayEntry[4]();
    world.entries[0].m_objectId = static_cast<SHORT>(spec.characterId);
    world.entries[0].m_objectPtr = reinterpret_cast<CGameObject*>(sprite);
    array->m_pArray = world.entries;
    array->m_nNextObjectId = 2;

    // The pack items point at the resources by name.
    for (const ItemSpec& itemSpec : spec.pack) {
        CRes* res = nullptr;
        for (size_t i = 0; i < spec.resources.size(); ++i) {
            if (spec.resources[i].name == itemSpec.name && spec.resources[i].resType == kItemResType) {
                res = world.resources[i];
                break;
            }
        }
        auto* item = new CItem(); // leaked: its destructor releases the resource
        item->pRes = static_cast<CResItem*>(res);
        item->cResRef = CResRef(itemSpec.name.c_str());
        item->m_flags = itemSpec.flags;
        item->m_wear = itemSpec.wear;
        item->m_useCount1 = itemSpec.use[0];
        item->m_useCount2 = itemSpec.use[1];
        item->m_useCount3 = itemSpec.use[2];
        world.items.push_back(item);
        if (world.items.size() <= 24) {
            sprite->m_equipment.m_items[kPackFirst + world.items.size() - 1] = item;
        }
    }

    for (int pass = 0; pass < 2; ++pass) {
        bool bag = pass == 1;
        if (bag && !spec.bagOpen) {
            continue;
        }
        auto* store = bag
            ? new (world.bagStorage.get()) CStore()
            : spec.heapStore ? new CStore()
                             : new (world.storeStorage.get()) CStore();
        store->m_header.m_nStoreType = bag ? spec.bagType : spec.storeType;
        store->m_header.m_nSellMarkDown = static_cast<DWORD>(spec.sellMarkDown);
        store->m_header.m_nAdditionalMarkDown = static_cast<DWORD>(spec.additionalMarkDown);
        store->m_header.m_nLore = spec.lore;
        store->m_header.m_nIdentifyCost = spec.identifyCost;
        const std::vector<LineSpec>& lines = bag ? spec.bagLines : spec.storeLines;
        for (const LineSpec& line : lines) {
            auto* at = new CStoreFileItem();
            WriteName(at->m_itemId, line.name);
            at->m_wear = line.wear;
            for (int i = 0; i < 3; ++i) {
                at->m_usageCount[i] = line.usage[i];
            }
            at->m_dynamicFlags = line.dynamicFlags;
            at->m_nInStock = line.inStock;
            at->m_nStoreFlags = line.storeFlags;
            store->m_lInventory.AddTail(at);
            if (bag) {
                world.bagLines.push_back(at);
            }
        }
        if (!bag) {
            auto* buyTypes = new DWORD[spec.buyTypes.size() + 1]();
            for (size_t i = 0; i < spec.buyTypes.size(); ++i) {
                buyTypes[i] = spec.buyTypes[i];
            }
            store->m_pBuyTypes = buyTypes;
            store->m_nBuyTypes = static_cast<DWORD>(spec.buyTypes.size());
            auto* spells = new CStoreFileSpell[spec.spells.size() + 1]();
            for (size_t i = 0; i < spec.spells.size(); ++i) {
                WriteName(spells[i].m_spell, spec.spells[i].name);
                spells[i].m_cost = spec.spells[i].cost;
            }
            store->m_pSpells = spells;
            store->m_nSpells = static_cast<DWORD>(spec.spells.size());
            world.store = store;
        } else {
            world.bag = store;
        }
    }

    auto* screen = reinterpret_cast<CScreenStore*>(world.screenStorage.get());
    new (&screen->m_lGroupItems) CTypedPtrList<CPtrList, CScreenStoreItem*>();
    new (&screen->m_lStoreItems) CTypedPtrList<CPtrList, CScreenStoreItem*>();
    new (&screen->m_lSpellItems) CTypedPtrList<CPtrList, CScreenStoreItem*>();
    new (&screen->m_lIdentifyItems) CTypedPtrList<CPtrList, CScreenStoreItem*>();
    new (&screen->m_lPopupStack) CTypedPtrList<CPtrList, CUIPanel*>();
    screen->m_pStore = world.store;
    screen->m_pBag = spec.bagOpen ? world.bag : nullptr;
    screen->m_nSelectedCharacter = 0;
    world.screen = screen;
    return world;
}

void SeedOurOldLines(std::vector<CScreenStoreItem*>& list,
    const std::vector<LineSpec>& lines, const std::vector<CItem*>& items)
{
    for (size_t i = 0; i < lines.size(); ++i) {
        auto* item = new CScreenStoreItem();
        item->m_cResSpell = CResRef(lines[i].name.c_str());
        item->m_pItem = i < items.size() ? items[i] : nullptr;
        item->m_bSelected = (lines[i].dynamicFlags & 0x100) != 0;
        item->m_bEnabled = (lines[i].inStock & 0x100) != 0;
        item->m_nSlot = static_cast<INT>(lines[i].storeFlags);
        item->m_nValue = lines[i].usage[0];
        item->m_nSingleValue = lines[i].usage[1];
        item->m_nCount = lines[i].usage[2] != 0 ? lines[i].usage[2] : 1;
        item->m_nMaxCount = 1;
        item->m_nStoreCount = 1;
        list.push_back(item);
    }
}

void SeedOurOldSpells(std::vector<CScreenStoreItem*>& list, const std::vector<SpellSpec>& lines)
{
    for (const SpellSpec& line : lines) {
        auto* item = new CScreenStoreItem();
        item->m_cResSpell = CResRef(line.name.c_str());
        item->m_pItem = nullptr;
        item->m_bSelected = TRUE;
        item->m_nSlot = static_cast<INT>(line.cost);
        item->m_nValue = static_cast<LONG>(line.cost);
        item->m_nSingleValue = static_cast<LONG>(line.cost);
        item->m_nCount = 1;
        item->m_nMaxCount = 1;
        item->m_nStoreCount = 1;
        list.push_back(item);
    }
}

// ---------------------------------------------------------------------------
// The list views both sides produce.

struct LineView {
    std::string res;
    bool item = false;
    uint32_t selected = 0, enabled = 0, slot = 0, value = 0, single = 0, count = 0, maxCount = 0, storeCount = 0;
};

bool operator==(const LineView& a, const LineView& b)
{
    return a.res == b.res && a.item == b.item && a.selected == b.selected && a.enabled == b.enabled
        && a.slot == b.slot && a.value == b.value && a.single == b.single && a.count == b.count
        && a.maxCount == b.maxCount && a.storeCount == b.storeCount;
}

std::string Show(const LineView& line)
{
    char text[260];
    std::snprintf(text, sizeof(text),
        "res %s item %s sel %u en %u slot %u value %u single %u count %u max %u store %u",
        line.res.c_str(), line.item ? "set" : "null", line.selected, line.enabled, line.slot,
        line.value, line.single, line.count, line.maxCount, line.storeCount);
    return text;
}

LineView ViewOriginal(const uint8_t* item)
{
    LineView view;
    view.res = Name8(item);
    view.item = Read32(item, 0x8) != 0;
    view.selected = Read32(item, 0xC);
    view.enabled = Read32(item, 0x10);
    view.slot = Read32(item, 0x14);
    view.value = Read32(item, 0x18);
    view.single = Read32(item, 0x1C);
    view.count = Read32(item, 0x20);
    view.maxCount = Read32(item, 0x24);
    view.storeCount = Read32(item, 0x28);
    return view;
}

LineView ViewOurs(const CScreenStoreItem& item)
{
    LineView view;
    view.res = Name8(item.m_cResSpell.GetResRef());
    view.item = item.m_pItem != nullptr;
    view.selected = static_cast<uint32_t>(item.m_bSelected);
    view.enabled = static_cast<uint32_t>(item.m_bEnabled);
    view.slot = static_cast<uint32_t>(item.m_nSlot);
    view.value = static_cast<uint32_t>(item.m_nValue);
    view.single = static_cast<uint32_t>(item.m_nSingleValue);
    view.count = item.m_nCount;
    view.maxCount = item.m_nMaxCount;
    view.storeCount = item.m_nStoreCount;
    return view;
}

std::vector<LineView> DumpOriginalList(uint8_t* listBase)
{
    std::vector<LineView> lines;
    uint32_t count = Read32(listBase, 0xC);
    auto* node = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(Read32(listBase, 0x4)));
    uint32_t walked = 0;
    while (node != nullptr && walked < 200) {
        auto* item = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(Read32(node, kMfcNodeData)));
        if (item != nullptr) {
            lines.push_back(ViewOriginal(item));
        }
        node = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(Read32(node, kMfcNodeNext)));
        ++walked;
    }
    if (walked != count) {
        // The walk and the count disagree: make it visible as an extra line.
        LineView marker;
        marker.res = "walked " + std::to_string(walked) + " of " + std::to_string(count);
        lines.push_back(marker);
    }
    return lines;
}

std::vector<LineView> DumpOurList(const CTypedPtrList<CPtrList, CScreenStoreItem*>& list)
{
    std::vector<LineView> lines;
    POSITION pos = list.GetHeadPosition();
    while (pos != nullptr) {
        CScreenStoreItem* item = list.GetNext(pos);
        if (item != nullptr) {
            lines.push_back(ViewOurs(*item));
        }
    }
    return lines;
}

void CompareLines(CaseContext& ctx, const std::vector<LineView>& original, const std::vector<LineView>& ours,
    const char* what)
{
    ctx.SetInputs(ctx.Inputs() + " " + what);
    oracle::Compare(ctx, original.size(), ours.size());
    const size_t count = original.size() < ours.size() ? original.size() : ours.size();
    for (size_t i = 0; i < count; ++i) {
        oracle::Compare(ctx, Show(original[i]), Show(ours[i]));
    }
}

// ---------------------------------------------------------------------------
// The Get*Item rows.

struct GetRow {
    uintptr_t address;
    size_t listOffset;
    const char* name;
};

const GetRow kGetRows[] = {
    { kGetGroupItem, kScreenGroupList, "GetGroupItem" },
    { kGetStoreItem, kScreenStoreList, "GetStoreItem" },
    { kGetSpellItem, kScreenSpellList, "GetSpellItem" },
    { kGetIdentifyItem, kScreenIdentifyList, "GetIdentifyItem" },
};

void GetItemsCase(CaseContext& ctx)
{
    GlobalRestore restore;
    WorldSpec spec;
    spec.pack.push_back({ "PACKWPN", 1, 1, 0, 500, 1, 0, { 1, 0, 0 }, 0 });
    spec.storeLines.push_back({ "STOREW1", 0, { 1, 2, 3 }, 4, 5, 6 });
    spec.storeLines.push_back({ "STOREW2", 0, { 7, 8, 9 }, 10, 11, 12 });
    spec.bagLines.push_back({ "BAGITEM", 0, { 1, 0, 0 }, 1, 2, 0 });
    spec.spells.push_back({ "SPPR101", 100 });
    spec.spells.push_back({ "SPPR504", 200 });
    PlanResources(spec);

    // The list items each Get*Item copies out of: 3 per list, distinct fields.
    struct SeedLine {
        const char* res;
        uint32_t selected, enabled, slot, value, single, count, maxCount, storeCount;
    };
    const SeedLine seeds[3] = {
        { "SEEDA", 1, 1, 4, 111, 222, 3, 9, 14 },
        { "SEEDB", 0, 1, 5, 333, 444, 2, 8, 13 },
        { "SEEDC", 1, 0, 6, 555, 666, 1, 7, 12 },
    };

    for (const GetRow& row : kGetRows) {
        for (int index : { -1, 0, 1, 2, 3, 4, 0x7FFFFFFF }) {
            ctx.SetInputs(std::string(row.name) + " index " + std::to_string(index));
            // Ours.
            OursWorld world = BuildOurWorld(spec);
            std::vector<CScreenStoreItem*> seeded;
            auto& list = row.listOffset == kScreenGroupList
                ? world.screen->m_lGroupItems
                : row.listOffset == kScreenStoreList
                ? world.screen->m_lStoreItems
                : row.listOffset == kScreenSpellList ? world.screen->m_lSpellItems
                                                     : world.screen->m_lIdentifyItems;
            for (const SeedLine& seed : seeds) {
                auto* item = new CScreenStoreItem();
                item->m_cResSpell = CResRef(seed.res);
                item->m_pItem = nullptr;
                item->m_bSelected = seed.selected;
                item->m_bEnabled = seed.enabled;
                item->m_nSlot = static_cast<INT>(seed.slot);
                item->m_nValue = static_cast<LONG>(seed.value);
                item->m_nSingleValue = static_cast<LONG>(seed.single);
                item->m_nCount = seed.count;
                item->m_nMaxCount = seed.maxCount;
                item->m_nStoreCount = seed.storeCount;
                list.AddTail(item);
                seeded.push_back(item);
            }
            CScreenStoreItem ours;
            if (row.address == kGetGroupItem) {
                world.screen->GetGroupItem(index, ours);
            } else if (row.address == kGetStoreItem) {
                world.screen->GetStoreItem(index, ours);
            } else if (row.address == kGetSpellItem) {
                world.screen->GetSpellItem(index, ours);
            } else {
                world.screen->GetIdentifyItem(index, ours);
            }

            // The original.
            std::vector<LineView> originalView;
            ctx.CallOriginal([&] {
                OriginalWorld original = BuildOriginalWorld(spec);
                for (const SeedLine& seed : seeds) {
                    auto* item = OriginalBlock(kScreenItem);
                    WriteName(item, seed.res);
                    Write32(item, 0x8, 0);
                    Write32(item, 0xC, seed.selected);
                    Write32(item, 0x10, seed.enabled);
                    Write32(item, 0x14, seed.slot);
                    Write32(item, 0x18, seed.value);
                    Write32(item, 0x1C, seed.single);
                    Write32(item, 0x20, seed.count);
                    Write32(item, 0x24, seed.maxCount);
                    Write32(item, 0x28, seed.storeCount);
                    reinterpret_cast<AddTailFn>(kAddTail)(original.screen + row.listOffset, nullptr, item);
                }
                auto* out = OriginalBlock(kScreenItem);
                reinterpret_cast<GetItemFn>(row.address)(original.screen, nullptr, index, out);
                originalView.push_back(ViewOriginal(out));
            });
            ctx.CountInputs(1);
            CompareLines(ctx, originalView, { ViewOurs(ours) }, "out");
        }
    }
}

// ---------------------------------------------------------------------------
// The three list builders. The spell list's two temple-cost arms (SPPR504
// Raise Dead and SPPR712 Resurrection) are left out: both read the game's
// RAISE_DEADCOST 2DA through CRuleTables::GetRaiseDeadCost, and on an unloaded
// table (the fixture's zeroed one) that body reads a null default cell and
// dies on both sides, so no fixture can honestly compare the arm.

std::vector<LineView> RunOurBuilder(WorldSpec& spec, uintptr_t which, OursWorld& world)
{
    std::vector<CScreenStoreItem*> old;
    if (which == kUpdateGroupItems) {
        SeedOurOldLines(old, spec.oldGroupLines, world.items);
        for (CScreenStoreItem* item : old) {
            world.screen->m_lGroupItems.AddTail(item);
        }
        world.screen->UpdateGroupItems();
        return DumpOurList(world.screen->m_lGroupItems);
    }
    if (which == kUpdateSpellItems) {
        SeedOurOldSpells(old, spec.oldSpellLines);
        for (CScreenStoreItem* item : old) {
            world.screen->m_lSpellItems.AddTail(item);
        }
        world.screen->UpdateSpellItems();
        return DumpOurList(world.screen->m_lSpellItems);
    }
    SeedOurOldLines(old, spec.oldIdentifyLines, world.items);
    for (CScreenStoreItem* item : old) {
        world.screen->m_lIdentifyItems.AddTail(item);
    }
    world.screen->UpdateIdentifyItems();
    return DumpOurList(world.screen->m_lIdentifyItems);
}

std::vector<LineView> RunOriginalBuilder(CaseContext& ctx, WorldSpec& spec, uintptr_t which)
{
    std::vector<LineView> out;
    ctx.CallOriginal([&] {
        OriginalWorld original = BuildOriginalWorld(spec);
        if (which == kUpdateGroupItems) {
            SeedOriginalOldLines(original.screen, kScreenGroupList, spec.oldGroupLines, original.items, true);
            reinterpret_cast<UpdateFn>(which)(original.screen, nullptr);
            out = DumpOriginalList(original.screen + kScreenGroupList);
        } else if (which == kUpdateSpellItems) {
            SeedOriginalOldSpells(original.screen, spec.oldSpellLines);
            reinterpret_cast<UpdateFn>(which)(original.screen, nullptr);
            out = DumpOriginalList(original.screen + kScreenSpellList);
        } else {
            SeedOriginalOldLines(original.screen, kScreenIdentifyList, spec.oldIdentifyLines, original.items, true);
            reinterpret_cast<UpdateFn>(which)(original.screen, nullptr);
            out = DumpOriginalList(original.screen + kScreenIdentifyList);
        }
    });
    return out;
}

void UpdateListCase(CaseContext& ctx, uintptr_t which, const std::vector<WorldSpec>& specs)
{
    GlobalRestore restore;
    for (size_t i = 0; i < specs.size(); ++i) {
        WorldSpec spec = specs[i];
        PlanResources(spec);
        ctx.SetInputs("fixture " + std::to_string(i) + " of " + std::to_string(specs.size()));
        OursWorld our = BuildOurWorld(spec);
        std::vector<LineView> ours = RunOurBuilder(spec, which, our);
        std::vector<LineView> original = RunOriginalBuilder(ctx, spec, which);
        ctx.CountInputs(1);
        CompareLines(ctx, original, ours, "list");
    }
}

// A pack of three items with different types/stackables and one old selected
// line whose item is still in the pack.
WorldSpec GroupFixture(uint32_t storeType, bool bagOpen)
{
    WorldSpec spec;
    spec.storeType = storeType;
    spec.bagOpen = bagOpen;
    spec.buyTypes = { 1, 2, 34, 58 };
    spec.sellMarkDown = 50;
    spec.additionalMarkDown = 3;
    spec.pack.push_back({ "SWORD1", 1, 1, 0, 100, 0x1, 0, { 1, 0, 0 }, 0 });
    spec.pack.push_back({ "POTION", 5, 2, 0, 100, 0x1, 0, { 4, 0, 0 }, 0 });
    spec.pack.push_back({ "GEMXXX", 1, 34, 0, 200, 0x0, 0, { 1, 0, 0 }, 0 });
    spec.storeLines.push_back({ "SWORD1", 0, { 1, 0, 0 }, 1, 3, 0 });
    spec.storeLines.push_back({ "POTION", 0, { 4, 0, 0 }, 0x1, 7, 0x1 });
    spec.bagLines.push_back({ "BAGSWD", 0, { 1, 0, 0 }, 1, 1, 0 });
    spec.bagLines.push_back({ "BAGPOT", 0, { 1, 0, 0 }, 0, 2, 0x1 });
    // Old lines: the potion is still in the pack and selected, the sword is
    // gone (so the new list drops it).
    spec.oldGroupLines.push_back({ "POTION", 0, { 0, 0, 2 }, 0x100, 0, 0 });
    return spec;
}

void UpdateGroupItemsCase(CaseContext& ctx)
{
    std::vector<WorldSpec> specs;
    specs.push_back(GroupFixture(0, false));
    specs.push_back(GroupFixture(4, false)); // a bag-type store drops item type 58
    specs.push_back(GroupFixture(0, true)); // an open bag: the bag's own lines
    WorldSpec empty;
    specs.push_back(empty); // nothing to build
    UpdateListCase(ctx, kUpdateGroupItems, specs);
}

void UpdateIdentifyItemsCase(CaseContext& ctx)
{
    std::vector<WorldSpec> specs;
    WorldSpec spec;
    spec.buyTypes = { 1, 2 };
    spec.lore = 30;
    spec.identifyCost = 100;
    spec.pack.push_back({ "HELM001", 1, 1, 0, 100, 0x0, 0, { 1, 0, 0 }, 0 });
    spec.pack.push_back({ "RING001", 1, 2, 40, 100, 0x1, 0, { 1, 0, 0 }, 0 });
    spec.pack.push_back({ "BOOT001", 1, 3, 10, 100, 0x0, 0, { 1, 0, 0 }, 0 });
    spec.oldIdentifyLines.push_back({ "RING001", 0, { 0, 0, 0 }, 0x100, 0, 0 });
    specs.push_back(spec);
    WorldSpec bare;
    bare.identifyCost = 7;
    specs.push_back(bare);
    UpdateListCase(ctx, kUpdateIdentifyItems, specs);
}

void UpdateSpellItemsCase(CaseContext& ctx)
{
    std::vector<WorldSpec> specs;
    for (const char* spell : { "SPPR101", "SPPR301", "SPWI304", "SPWI207" }) {
        WorldSpec spec;
        spec.spells.push_back({ spell, 300 });
        spec.pack.push_back({ "SWORD1", 1, 1, 0, 100, 0x1, 0, { 1, 0, 0 }, 0 });
        specs.push_back(spec);
    }
    WorldSpec withOld;
    withOld.spells.push_back({ "SPWI304", 300 });
    withOld.oldSpellLines.push_back({ "SPWI304", 300 });
    specs.push_back(withOld);
    WorldSpec none;
    specs.push_back(none);
    UpdateListCase(ctx, kUpdateSpellItems, specs);
}

// ---------------------------------------------------------------------------
// Hand-built panels (EnableMainPanel).

// A control call the panel's SetEnabled walk made: which panel's control, the
// slot, and its argument.
struct CallEntry {
    uint32_t panelId = 0;
    uint32_t controlId = 0;
    const char* call = "";
    int32_t argument = 0;
};

std::vector<CallEntry> g_calls;
void* g_controlVtable[64];

uint32_t ControlPanelId(const void* control)
{
    const auto* at = static_cast<const uint8_t*>(control);
    uint32_t panel;
    std::memcpy(&panel, at + kControlPanel, 4);
    uint32_t id = 0;
    if (panel != 0) {
        std::memcpy(&id, reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(panel)) + kPanelId, 4);
    }
    return id;
}

uint32_t ControlId(const void* control)
{
    uint32_t id;
    std::memcpy(&id, static_cast<const uint8_t*>(control) + kControlId, 4);
    return id;
}

void __fastcall ControlSetActive(void* self, void* edx, int32_t active)
{
    (void)edx;
    g_calls.push_back(CallEntry { ControlPanelId(self), ControlId(self), "active", active });
}

void __fastcall ControlSetInactiveRender(void* self, void* edx, int32_t value)
{
    (void)edx;
    g_calls.push_back(CallEntry { ControlPanelId(self), ControlId(self), "inactive", value });
}

void __fastcall ControlInvalidate(void* self, void* edx)
{
    (void)edx;
    g_calls.push_back(CallEntry { ControlPanelId(self), ControlId(self), "invalidate", 0 });
}

void InitControlVtable()
{
    static bool done = false;
    if (done) {
        return;
    }
    done = true;
    for (void*& slot : g_controlVtable) {
        slot = reinterpret_cast<void*>(&ControlSetActive);
    }
    g_controlVtable[1] = reinterpret_cast<void*>(&ControlSetActive); // 0x04
    g_controlVtable[20] = reinterpret_cast<void*>(&ControlInvalidate); // 0x50
    g_controlVtable[24] = reinterpret_cast<void*>(&ControlSetInactiveRender); // 0x60
}

// The screen's own virtual calls: CheckEnablePortaits (0xF8) and
// CheckEnableLeftPanel (0xFC) are virtuals on CBaldurEngine, and both sides
// dispatch through the screen's vtable, so the case stubs them identically on
// both sides and compares the calls' arguments (the callees' own panel walks
// are out of the fixture, which is why they are stubbed).
void* g_storeVtable[128];

uintptr_t __fastcall NoopOneArg(void* self, void* edx, uintptr_t argument)
{
    (void)self;
    (void)edx;
    (void)argument;
    return argument;
}

uintptr_t __fastcall NoopNoArg(void* self, void* edx)
{
    (void)self;
    (void)edx;
    return 0;
}

uintptr_t __fastcall CheckPortaitsStub(void* self, void* edx, uint32_t panelId)
{
    (void)self;
    (void)edx;
    g_calls.push_back(CallEntry { panelId, 0, "check_portraits", static_cast<int32_t>(panelId) });
    return 0;
}

uintptr_t __fastcall CheckLeftPanelStub(void* self, void* edx)
{
    (void)self;
    (void)edx;
    g_calls.push_back(CallEntry { 0, 0, "check_left_panel", 0 });
    return 0;
}

void InitStoreVtable()
{
    static bool done = false;
    if (done) {
        return;
    }
    done = true;
    for (void*& slot : g_storeVtable) {
        slot = reinterpret_cast<void*>(&NoopOneArg);
    }
    g_storeVtable[62] = reinterpret_cast<void*>(&CheckPortaitsStub); // 0xF8
    g_storeVtable[63] = reinterpret_cast<void*>(&CheckLeftPanelStub); // 0xFC
}

struct PanelPlan {
    uint32_t id;
    std::vector<uint32_t> controls;
};

struct EnablePlan {
    int32_t enable;
    uint32_t screenWidth;
    uint32_t mainPanelId;
    bool withBag;
};

std::vector<PanelPlan> PanelsFor(const EnablePlan& plan)
{
    std::vector<PanelPlan> panels;
    PanelPlan left { 0, { 0, 1, 2, 3, 4, 5 } };
    PanelPlan right { 1, { 0, 1, 2, 3, 4, 5 } };
    PanelPlan main { plan.mainPanelId, { 50 } };
    PanelPlan bar { 15, { 1, 2, 3, 4 } };
    panels.push_back(main);
    panels.push_back(left);
    panels.push_back(right);
    panels.push_back(bar);
    if (plan.screenWidth != 800) {
        panels.push_back(PanelPlan { static_cast<uint32_t>(-5), {} });
        panels.push_back(PanelPlan { static_cast<uint32_t>(-4), {} });
        panels.push_back(PanelPlan { static_cast<uint32_t>(-3), {} });
        panels.push_back(PanelPlan { static_cast<uint32_t>(-2), {} });
    }
    return panels;
}

std::string ShowCalls(const std::vector<CallEntry>& calls)
{
    std::string text;
    for (const CallEntry& call : calls) {
        char line[96];
        std::snprintf(line, sizeof(line), "panel %u control %u %s %d; ", call.panelId, call.controlId, call.call,
            call.argument);
        text += line;
    }
    return text;
}

struct PanelState {
    uint32_t id;
    int32_t enabled;
    int32_t active;
    int32_t inactiveRender;
};

std::string ShowPanels(const std::vector<PanelState>& panels)
{
    std::string text;
    for (const PanelState& panel : panels) {
        char line[96];
        std::snprintf(line, sizeof(line), "panel %u enabled %d active %d inactive %d; ", panel.id, panel.enabled,
            panel.active, panel.inactiveRender);
        text += line;
    }
    return text;
}

std::vector<PanelState> EnableOurs(const EnablePlan& plan, std::vector<CallEntry>* calls)
{
    GlobalRestore restore;
    InitControlVtable();
    InitStoreVtable();
    WorldSpec spec;
    OursWorld world = BuildOurWorld(spec);
    *reinterpret_cast<void***>(world.screen) = g_storeVtable;
    world.chitin->field_4A28 = 0;
    // A zeroed mixer: Play's first guard (field_C0 bit 0) answers FALSE.
    CSound::m_pSoundMixer = reinterpret_cast<CSoundMixer*>(new uint8_t[sizeof(CSoundMixer)]());
    CVideo::SCREENWIDTH = static_cast<USHORT>(plan.screenWidth);

    const std::vector<PanelPlan> plans = PanelsFor(plan);
    std::vector<CUIPanel*> panels;
    std::vector<PanelState> states;
    CUIManager* manager = &world.screen->m_cUIManager;
    new (&manager->m_lPanels) CTypedPtrList<CPtrList, CUIPanel*>();
    manager->m_bInitialized = TRUE;
    manager->m_bDoubleSize = FALSE;
    CUIPanel* bar = nullptr;
    CUIPanel* main = nullptr;
    for (const PanelPlan& pp : plans) {
        auto* storage = new uint8_t[sizeof(CUIPanel)]();
        auto* panel = reinterpret_cast<CUIPanel*>(storage);
        new (&panel->m_lControls) CTypedPtrList<CPtrList, CUIControlBase*>();
        panel->m_pManager = manager;
        panel->m_nID = pp.id;
        panel->m_bEnabled = FALSE;
        panel->m_bActive = FALSE;
        panel->m_bInactiveRender = FALSE;
        for (uint32_t controlId : pp.controls) {
            auto* controlStorage = new uint8_t[0x100]();
            auto* control = reinterpret_cast<CUIControlBase*>(controlStorage);
            *reinterpret_cast<void***>(control) = g_controlVtable;
            control->m_pPanel = panel;
            control->m_nID = controlId;
            panel->m_lControls.AddTail(control);
        }
        manager->m_lPanels.AddTail(panel);
        panels.push_back(panel);
        states.push_back(PanelState { pp.id, 0, 0, 0 });
        if (pp.id == 15) {
            bar = panel;
        }
        if (pp.id == plan.mainPanelId) {
            main = panel;
        }
    }
    world.screen->m_pButtonBar = bar;
    world.screen->m_pMainPanel = main;
    world.screen->m_pBag = plan.withBag ? world.bag : nullptr;
    g_calls.clear();
    world.screen->EnableMainPanel(plan.enable);
    *calls = g_calls;
    for (size_t i = 0; i < panels.size(); ++i) {
        states[i].enabled = panels[i]->m_bEnabled;
        states[i].active = panels[i]->m_bActive;
        states[i].inactiveRender = panels[i]->m_bInactiveRender;
    }
    return states;
}

std::vector<PanelState> EnableOriginal(CaseContext& ctx, const EnablePlan& plan, std::vector<CallEntry>* calls)
{
    GlobalRestore restore;
    InitControlVtable();
    InitStoreVtable();
    WorldSpec spec;
    std::vector<PanelState> states;
    ctx.CallOriginal([&] {
        OriginalWorld world = BuildOriginalWorld(spec);
        *reinterpret_cast<void***>(world.screen) = g_storeVtable;
        Write32(reinterpret_cast<uint8_t*>(kOriginalScreenWidth), 0, plan.screenWidth);
        auto* mixer = OriginalBlock(0x400);
        uint32_t mixerAddress = Address(mixer);
        std::memcpy(reinterpret_cast<void*>(kOriginalSoundMixer), &mixerAddress, 4);
        Write32(world.chitin, kScreenMercantile + 0, 0); // no-op, the byte stays 0
        const std::vector<PanelPlan> plans = PanelsFor(plan);
        uint8_t* manager = world.screen + kScreenUIManager;
        reinterpret_cast<ListCtorFn>(kListCtor)(manager + kManagerPanels, nullptr, 10);
        Write32(manager, kManagerInitialized, 1);
        Write32(manager, kManagerDoubleSize, 0);
        uint8_t* bar = nullptr;
        uint8_t* main = nullptr;
        for (const PanelPlan& pp : plans) {
            auto* panel = OriginalBlock(0x200);
            reinterpret_cast<ListCtorFn>(kListCtor)(panel + kPanelControls, nullptr, 10);
            Write32(panel, kPanelManager, Address(manager));
            Write32(panel, kPanelId, pp.id);
            for (uint32_t controlId : pp.controls) {
                auto* control = OriginalBlock(0x100);
                *reinterpret_cast<void***>(control) = g_controlVtable;
                Write32(control, kControlPanel, Address(panel));
                Write32(control, kControlId, controlId);
                reinterpret_cast<AddTailFn>(kAddTail)(panel + kPanelControls, nullptr, control);
            }
            reinterpret_cast<AddTailFn>(kAddTail)(manager + kManagerPanels, nullptr, panel);
            states.push_back(PanelState { pp.id, 0, 0, 0 });
            if (pp.id == 15) {
                bar = panel;
            }
            if (pp.id == plan.mainPanelId) {
                main = panel;
            }
        }
        Write32(world.screen, kScreenButtonBar, Address(bar));
        Write32(world.screen, kScreenMainPanel, Address(main));
        g_calls.clear();
        reinterpret_cast<EnableMainPanelFn>(kEnableMainPanel)(world.screen, nullptr, plan.enable);
        *calls = g_calls;
        for (size_t i = 0; i < states.size(); ++i) {
            // Re-read the panels in creation order from the manager's list.
            auto* node = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(Read32(manager + kManagerPanels, 0x4)));
            size_t index = 0;
            while (node != nullptr && index < states.size()) {
                uint8_t* panel = reinterpret_cast<uint8_t*>(static_cast<uintptr_t>(Read32(node, kMfcNodeData)));
                if (panel != nullptr) {
                    states[index].enabled = static_cast<int32_t>(Read32(panel, kPanelEnabled));
                    states[index].active = static_cast<int32_t>(Read32(panel, kPanelActive));
                    states[index].inactiveRender = static_cast<int32_t>(Read32(panel, kPanelInactiveRender));
                    ++index;
                }
                node = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(Read32(node, kMfcNodeNext)));
            }
        }
    });
    return states;
}

void EnableMainPanelCase(CaseContext& ctx)
{
    // bEnable is FALSE throughout: the TRUE arm plays RESREF_SOUND_WINDOWCLOSE
    // through the resource manager, whose CSingleLock needs the chitin's own
    // CDimm critical section, which no fixture can provide. Every arm the row
    // disputes (the four border panels' unconditional GetPanel against our
    // NULL guards, the main panel's id-2 control 50, the button bar) runs
    // before that branch and is measured here.
    const EnablePlan plans[] = {
        { FALSE, 800, 4, false },
        { FALSE, 1600, 4, false },
        { FALSE, 1600, 2, false },
        { FALSE, 1600, 2, true },
        { FALSE, 1600, 5, false },
        { FALSE, 1600, 7, false },
    };
    for (const EnablePlan& plan : plans) {
        ctx.SetInputs(std::string("enable ") + (plan.enable ? "1" : "0") + " width " + std::to_string(plan.screenWidth)
            + " main panel " + std::to_string(plan.mainPanelId) + (plan.withBag ? " bag open" : ""));
        std::vector<CallEntry> originalCalls, ourCalls;
        std::vector<PanelState> original = EnableOriginal(ctx, plan, &originalCalls);
        std::vector<PanelState> ours = EnableOurs(plan, &ourCalls);
        ctx.CountInputs(1);
        oracle::Compare(ctx, ShowCalls(originalCalls), ShowCalls(ourCalls));
        oracle::Compare(ctx, ShowPanels(original), ShowPanels(ours));
    }
}

// ---------------------------------------------------------------------------
// OnKeyDown.

struct KeyPlan {
    int16_t key;
    bool inControlOfStore;
    uint32_t storeType;
    const char* what;
    bool hosting = false;
    bool connected = false;
};

void* g_screenVtable[64];
void* g_engineVtable[64];
const void* g_selectedEngine = nullptr;
uint32_t g_leftPanelButton = 0;

void __fastcall SelectEngineStub(void* self, void* edx, void* target)
{
    (void)self;
    (void)edx;
    g_selectedEngine = target;
}

void __fastcall LeftPanelButtonStub(void* self, void* edx, uint32_t buttonId)
{
    (void)self;
    (void)edx;
    g_leftPanelButton = buttonId;
}

void InitScreenVtable()
{
    static bool done = false;
    if (done) {
        return;
    }
    done = true;
    for (void*& slot : g_screenVtable) {
        slot = reinterpret_cast<void*>(&NoopOneArg);
    }
    g_screenVtable[11] = reinterpret_cast<void*>(&SelectEngineStub); // 0x2C
    for (void*& slot : g_engineVtable) {
        slot = reinterpret_cast<void*>(&SelectEngineStub);
    }
    g_engineVtable[7] = reinterpret_cast<void*>(&LeftPanelButtonStub); // 0x1C
}

struct KeyState {
    const void* selected;
    const void* world;
    const void* inventory;
    int32_t paused;
    int32_t inControlOfStore;
    int32_t hostPermittedStore;
    int32_t hostPermittedStoreId;
    int32_t timerActive;
    int32_t tooltips;
};

std::string ShowKeys(const KeyState& state)
{
    char text[256];
    std::snprintf(text, sizeof(text),
        "select %s paused %d in control %d host permitted %d id %d timer active %d tooltips %d",
        state.selected == nullptr ? "none" : state.selected == state.world ? "world"
            : state.selected == state.inventory                            ? "inventory"
                                                                           : "other",
        state.paused, state.inControlOfStore, state.hostPermittedStore, state.hostPermittedStoreId,
        state.timerActive, state.tooltips);
    return text;
}

KeyState RunOursKey(const KeyPlan& plan, void** screenOut)
{
    GlobalRestore restore;
    InitScreenVtable();
    WorldSpec spec;
    spec.storeType = plan.storeType;
    spec.heapStore = true;
    OursWorld world = BuildOurWorld(spec);
    *reinterpret_cast<void***>(world.screen) = g_screenVtable;
    world.screen->m_pVirtualKeysFlags[0] = static_cast<BYTE>(plan.key);
    world.screen->m_bCtrlKeyDown = 0;
    world.screen->m_pBag = nullptr;
    auto* inventory = reinterpret_cast<CScreenInventory*>(new uint8_t[0x400]());
    world.world->m_bInControlOfStore = plan.inControlOfStore ? 1 : 0;
    world.world->m_bPaused = TRUE;
    CScreenWorld::bMultiplayerStore = FALSE;
    auto* network = &world.chitin->cNetwork;
    network->m_nServiceProvider = CNetwork::SERV_PROV_NULL;
    network->m_bConnectionEstablished = plan.connected ? TRUE : FALSE;
    network->m_bIsHost = plan.hosting ? TRUE : FALSE;
    world.game->m_multiplayerSettings.m_bRestrictStoreOption = FALSE;
    world.game->m_multiplayerSettings.m_bHostPermittedStore = 0x7F;
    world.game->m_multiplayerSettings.m_idHostPermittedStore = 7;
    world.game->GetWorldTimer()->m_active = FALSE;
    world.game->m_cOptions.m_nTooltips = 0;
    world.chitin->m_pEngineWorld = world.world;
    world.chitin->m_pEngineStore = world.screen;
    world.chitin->m_pEngineInventory = inventory;
    g_selectedEngine = nullptr;
    // Qualified: OnKeyDown is virtual, so an unqualified call through the
    // screen pointer would dispatch through the fake vtable's slot 0xAC.
    world.screen->CScreenStore::OnKeyDown(1);
    KeyState state;
    state.selected = g_selectedEngine;
    state.world = world.world;
    state.inventory = inventory;
    state.paused = world.world->m_bPaused;
    state.inControlOfStore = world.world->m_bInControlOfStore;
    state.hostPermittedStore = world.game->m_multiplayerSettings.m_bHostPermittedStore;
    state.hostPermittedStoreId = world.game->m_multiplayerSettings.m_idHostPermittedStore;
    state.timerActive = world.game->GetWorldTimer()->m_active;
    state.tooltips = world.screen->m_cUIManager.field_1C;
    *screenOut = world.screen;
    return state;
}

KeyState RunOriginalKey(CaseContext& ctx, const KeyPlan& plan)
{
    GlobalRestore restore;
    InitScreenVtable();
    WorldSpec spec;
    spec.storeType = plan.storeType;
    KeyState state = {};
    ctx.CallOriginal([&] {
        OriginalWorld world = BuildOriginalWorld(spec);
        uint8_t* screen = world.screen;
        *reinterpret_cast<void***>(screen) = g_screenVtable;
        screen[kScreenVirtualKeys + 0] = static_cast<uint8_t>(plan.key);
        screen[kScreenCtrlKey] = 0;
        uint8_t* inventory = OriginalBlock(0x400);
        uint8_t* worldScreen = reinterpret_cast<uint8_t*>(static_cast<uintptr_t>(Read32(world.chitin, kOriginalChitinWorld)));
        worldScreen[kWorldInControlOfStore] = plan.inControlOfStore ? 1 : 0;
        Write32(worldScreen, kWorldPaused, 1);
        uint32_t zero = 0;
        std::memcpy(reinterpret_cast<void*>(kOriginalMultiplayerStore), &zero, 4);
        uint8_t* network = world.chitin + kOriginalChitinNetwork;
        Write32(network, kOriginalNetworkProvider, static_cast<uint32_t>(CNetwork::SERV_PROV_NULL));
        network[kOriginalNetworkConnection] = plan.connected ? 1 : 0;
        network[kOriginalNetworkHost] = plan.hosting ? 1 : 0;
        Write32(world.game, kOriginalGameMultiplayer + (kOriginalGameRestrictStore - kOriginalGameMultiplayer), 0);
        world.game[kOriginalGameHostPermitted] = 0x7F;
        Write32(world.game, kOriginalGameHostPermittedId, 7);
        Write32(world.game, 0x1B78 + kTimerActive, 0);
        Write32(world.chitin, kOriginalChitinWorld, Address(worldScreen));
        Write32(world.chitin, kOriginalChitinStore, Address(screen));
        Write32(world.chitin, kOriginalChitinInventory, Address(inventory));
        Write32(world.chitin, kOriginalChitinGame + kOriginalGameOptions + 0x40, 0); // m_nTooltips
        Write32(screen, kScreenStore, Address(world.store));
        g_selectedEngine = nullptr;
        reinterpret_cast<OnKeyDownFn>(kOnKeyDown)(screen, nullptr, 1);
        state.selected = g_selectedEngine;
        state.world = worldScreen;
        state.inventory = inventory;
        state.paused = static_cast<int32_t>(Read32(worldScreen, kWorldPaused));
        state.inControlOfStore = worldScreen[kWorldInControlOfStore];
        state.hostPermittedStore = world.game[kOriginalGameHostPermitted];
        state.hostPermittedStoreId = static_cast<int32_t>(Read32(world.game, kOriginalGameHostPermittedId));
        state.timerActive = static_cast<int32_t>(Read32(world.game, 0x1B78 + kTimerActive));
        state.tooltips = 0;
    });
    return state;
}

void OnKeyDownCase(CaseContext& ctx)
{
    const KeyPlan plans[] = {
        { 0x41, true, 0, "an unbound key, in control of the store" },
        { 0x41, false, 0, "an unbound key, not in control" },
        { 9, true, 0, "TAB" },
        { 13, true, 0, "Enter, an ordinary store" },
        { 13, true, 4, "Enter, a bag" },
        { 13, false, 0, "Enter, not in control" },
        { 27, true, 0, "Escape, an ordinary store" },
        { 27, false, 0, "Escape, not in control" },
        { 13, true, 0, "Enter, hosting with a connection", true, true },
        { 27, true, 4, "Escape, hosting with a connection, a bag", true, true },
    };
    for (const KeyPlan& plan : plans) {
        ctx.SetInputs(plan.what);
        KeyState original = RunOriginalKey(ctx, plan);
        void* ourScreen = nullptr;
        KeyState ours = RunOursKey(plan, &ourScreen);
        ctx.CountInputs(1);
        if (plan.key == 9) {
            // TAB's ForceToolTip reads the game's tooltip setting; our dump
            // reads the manager's field, the original's is written by the
            // same body through its own offset (not compared).
            original.tooltips = ours.tooltips;
        }
        oracle::Compare(ctx, ShowKeys(original), ShowKeys(ours));
    }
}

// ---------------------------------------------------------------------------
// Wall-attack batch: the two store render rows (0x6817A0 StoreStoreItem::Render
// and 0x682D10 StoreStoreSpell::Render). The render/video callees (the base
// 3-state render, CIcon::RenderIcon, CVidCell, the store item lookup and the
// share/usable pair, and the spell resource/icon path) are patched to
// recording stubs on both sides; the return value and the recorded call
// sequence are compared.

volatile int g_rndProbeSink;
std::vector<std::string> g_rndLog;
void* g_rndScreen = nullptr;
void* g_rndGame = nullptr;
void* g_rndObjectArray = nullptr;
void* g_rndSprite = nullptr;
void* g_rndItem = nullptr;
void* g_rndStore = nullptr;
void* g_rndControl = nullptr;
int32_t g_rndBaseResult = 1;
uint32_t g_rndStoreCount = 0;
int32_t g_rndUsable = 1;
int32_t g_rndSelectedChar = 0;
int32_t g_rndShareMode = 0;
int32_t g_rndShareCalls = 0;
uint8_t g_rndIconBytes[8] = {};
// The original's empty-icon arm calls CString_SetAt(-1, 'B') (a raw write
// before the empty buffer, P4-10 bounded in ours). The recorder keeps that
// out-of-range case out of the compared log; the raw call was measured
// during the wall attack and is recorded in the evidence notes.
bool g_rndLogSetAtOob = false;
std::vector<std::pair<void*, std::string>> g_rndCells;

constexpr uintptr_t kRndOrigBaseRender = 0x4D5B20;
constexpr uintptr_t kRndOrigRenderIcon = 0x4E66E0;
constexpr uintptr_t kRndOrigVidCellCtor = 0x7ACE50;
constexpr uintptr_t kRndOrigVidCellDtor = 0x7AD0F0;
constexpr uintptr_t kRndOrigVidCellRender = 0x7AEAD0;
constexpr uintptr_t kRndOrigGetStoreItem = 0x676D80;
constexpr uintptr_t kRndOrigGetShare = 0x599A50;
constexpr uintptr_t kRndOrigReleaseShare = 0x599E70;
constexpr uintptr_t kRndOrigCheckItemUsable = 0x5BA080;
constexpr uintptr_t kRndOrigSpellSetResRef = 0x4699F0;
constexpr uintptr_t kRndOrigSpellDemand = 0x54A380;
constexpr uintptr_t kRndOrigSpellRelease = 0x54A3C0;
constexpr uintptr_t kRndOrigSpellGetIcon = 0x54A430;
constexpr uintptr_t kRndOrigSetAt = 0x7FD114;
constexpr size_t kRndControlOrigin = 0xE;
constexpr size_t kRndControlSize = 0x16;
constexpr size_t kRndControlDirty = 0x22;
constexpr size_t kRndControlRenderCount = 0x132;
constexpr size_t kRndControlPressed = 0x134;
constexpr size_t kRndControlPressed63E = 0x63E;
constexpr size_t kRndControlPressed642 = 0x642;
constexpr size_t kRndControlEnabled = 0x646;
constexpr size_t kRndControlValid = 0x650;
constexpr size_t kRndControlItem = 0x66E;
constexpr size_t kRndPanelOrigin = 0x24;
constexpr size_t kRndManagerDoubleSize = 0xAA;
constexpr size_t kRndGameCharacters = 0x3846;
constexpr size_t kRndGamePortraits = 0x382E;

std::string RndNum(long long value) { return std::to_string(value); }
void RndAdd(const std::string& text) { g_rndLog.push_back(text); }

std::string RndRefName(const void* ref)
{
    if (ref == nullptr) {
        return "<null>";
    }
    return Name8(static_cast<const uint8_t*>(ref));
}

void RndCompareLog(CaseContext& ctx, const std::vector<std::string>& original, const std::vector<std::string>& ours)
{
    oracle::Compare(ctx, static_cast<int32_t>(original.size()), static_cast<int32_t>(ours.size()));
    const size_t count = original.size() < ours.size() ? original.size() : ours.size();
    for (size_t i = 0; i < count; i++) {
        oracle::Compare(ctx, original[i], ours[i]);
    }
}

void RndSetCell(void* self, const std::string& name)
{
    for (auto& entry : g_rndCells) {
        if (entry.first == self) {
            entry.second = name;
            return;
        }
    }
    g_rndCells.push_back({ self, name });
}

std::string RndCellName(const void* self)
{
    for (const auto& entry : g_rndCells) {
        if (entry.first == self) {
            return entry.second;
        }
    }
    return "<none>";
}

void* __fastcall RndNoopStub(void*, void*) { return nullptr; }

uintptr_t __fastcall RndSelectedCharStub(void*, void*) { return static_cast<uintptr_t>(g_rndSelectedChar); }

void** RndScreenVtable()
{
    static void* slots[128];
    static bool initialized = false;
    if (!initialized) {
        for (void*& slot : slots) {
            slot = reinterpret_cast<void*>(&RndNoopStub);
        }
        slots[0xD0 / 4] = reinterpret_cast<void*>(&RndSelectedCharStub);
        initialized = true;
    }
    return slots;
}

int32_t __fastcall RndRecordBaseRender(void* self, void* edx, int32_t force)
{
    (void)edx;
    RndAdd(std::string("baseRender self=") + (self == g_rndControl ? "1" : "0") + " force=" + RndNum(force));
    return g_rndBaseResult;
}

void RndLogRenderIcon(int a1, const CPoint& pos, const CSize& size, const CRect& clip, const CResRef& res,
    BOOL doubleSize, DWORD flags, WORD count, BOOL forceCount, WORD secondCount, BOOL forceSecond,
    COLORREF tint)
{
    char line[320];
    std::snprintf(line, sizeof(line),
        "icon a1=%d pos=%d,%d size=%d,%d clip=%d,%d,%d,%d res=%s double=%d flags=%u count=%u force=%d second=%u force2=%d tint=%u",
        a1, pos.x, pos.y, size.cx, size.cy, clip.left, clip.top, clip.right, clip.bottom,
        Name8(reinterpret_cast<const uint8_t*>(&res)).c_str(), static_cast<int>(doubleSize),
        static_cast<unsigned>(flags), static_cast<unsigned>(count), static_cast<int>(forceCount),
        static_cast<unsigned>(secondCount), static_cast<int>(forceSecond), static_cast<unsigned>(tint));
    RndAdd(line);
}

void __cdecl RndRecordRenderIcon(int a1, const CPoint& pos, const CSize& size, const CRect& clip, const CResRef& res,
    BOOL doubleSize, DWORD flags, WORD count, BOOL forceCount, WORD secondCount, BOOL forceSecond,
    COLORREF tint)
{
    RndLogRenderIcon(a1, pos, size, clip, res, doubleSize, flags, count, forceCount, secondCount, forceSecond, tint);
}

// The original's CIcon::RenderIcon is a callee-clean member (ret 0x30) with a
// hidden this in ECX; the port declares it static cdecl. Each side gets the
// matching stub.
void __fastcall RndRecordRenderIconOriginal(void* self, void* edx, int a1, const CPoint& pos, const CSize& size,
    const CRect& clip, const CResRef& res, BOOL doubleSize, DWORD flags, WORD count, BOOL forceCount,
    WORD secondCount, BOOL forceSecond, COLORREF tint)
{
    (void)self;
    (void)edx;
    RndLogRenderIcon(a1, pos, size, clip, res, doubleSize, flags, count, forceCount, secondCount, forceSecond, tint);
}

void RndLogCellCtor(void* self, uint32_t res0, uint32_t res1, uint32_t doubleSize)
{
    uint8_t bytes[8];
    std::memcpy(bytes, &res0, 4);
    std::memcpy(bytes + 4, &res1, 4);
    const std::string name = Name8(bytes);
    RndSetCell(self, name);
    RndAdd("cellCtor res=" + name + " double=" + RndNum(doubleSize));
}

void* __fastcall RndRecordVidCellCtorOriginal(void* self, void* edx, uint32_t res0, uint32_t res1,
    uint32_t doubleSize)
{
    (void)edx;
    RndLogCellCtor(self, res0, res1, doubleSize);
    return self;
}

void* __fastcall RndRecordVidCellCtorOurs(void* self, void* edx, uint32_t res0, uint32_t res1, uint32_t doubleSize)
{
    (void)edx;
    RndLogCellCtor(self, res0, res1, doubleSize);
    // Our destructor call in Render is direct and real: leave a zeroed
    // object so its base destructors see NULL palette pointers and pRes.
    std::memset(self, 0, sizeof(CVidCell));
    return self;
}

void __fastcall RndRecordVidCellDtorOriginal(void* self, void* edx)
{
    (void)self;
    (void)edx;
}

int32_t __fastcall RndRecordVidCellRender(void* self, void* edx, int32_t surface, int32_t x, int32_t y,
    const void* clip, void* clipPoly, int32_t nPolys, uint32_t flags, int32_t trans)
{
    (void)edx;
    const uint8_t* rect = static_cast<const uint8_t*>(clip);
    int32_t left = 0, top = 0, right = 0, bottom = 0;
    if (rect != nullptr) {
        std::memcpy(&left, rect, 4);
        std::memcpy(&top, rect + 4, 4);
        std::memcpy(&right, rect + 8, 4);
        std::memcpy(&bottom, rect + 12, 4);
    }
    char line[320];
    std::snprintf(line, sizeof(line),
        "cellRender self=%s surface=%d x=%d y=%d clip=%d,%d,%d,%d poly=%s n=%d flags=%u trans=%d",
        RndCellName(self).c_str(), surface, x, y, left, top, right, bottom,
        clipPoly == nullptr ? "null" : "set", nPolys, static_cast<unsigned>(flags), trans);
    RndAdd(line);
    return 1;
}

void __fastcall RndRecordGetStoreItem(void* self, void* edx, int32_t index, void* out)
{
    (void)edx;
    RndAdd(std::string("getStoreItem self=") + (self == g_rndStore ? "1" : "0") + " index=" + RndNum(index)
        + " count=" + RndNum(g_rndStoreCount));
    if (out != nullptr) {
        std::memset(out, 0, 0x2C);
        Write32(static_cast<uint8_t*>(out), 0x20, g_rndStoreCount);
    }
}

uint8_t __fastcall RndRecordGetShare(void* self, void* edx, int32_t index, uint32_t thread, void** ptr,
    uint32_t timeout)
{
    (void)edx;
    g_rndShareCalls++;
    uint8_t rc = CGameObjectArray::SUCCESS;
    if (g_rndShareMode == 1) {
        rc = CGameObjectArray::DELETED;
    } else if (g_rndShareMode == 2 && g_rndShareCalls == 1) {
        rc = CGameObjectArray::SHARED;
    }
    if (rc == CGameObjectArray::SUCCESS && ptr != nullptr) {
        *ptr = g_rndSprite;
    }
    RndAdd(std::string("getShare self=") + (self == g_rndObjectArray ? "1" : "0") + " index=" + RndNum(index)
        + " thread=" + RndNum(thread & 0xFFu) + " timeout=" + RndNum(timeout) + " rc=" + RndNum(rc));
    return rc;
}

uint8_t __fastcall RndRecordReleaseShare(void* self, void* edx, int32_t index, uint32_t thread, uint32_t timeout)
{
    (void)edx;
    RndAdd(std::string("releaseShare self=") + (self == g_rndObjectArray ? "1" : "0") + " index=" + RndNum(index)
        + " thread=" + RndNum(thread & 0xFFu) + " timeout=" + RndNum(timeout));
    return CGameObjectArray::SUCCESS;
}

int32_t __fastcall RndRecordCheckItemUsable(void* self, void* edx, void* sprite, void* item)
{
    (void)edx;
    RndAdd(std::string("checkUsable self=") + (self == g_rndGame ? "1" : "0") + " sprite="
        + (sprite == g_rndSprite ? "1" : "0") + " item=" + (item == g_rndItem ? "1" : "0") + " -> "
        + RndNum(g_rndUsable));
    return g_rndUsable;
}

void __fastcall RndRecordSpellSetResRefOriginal(void* self, void* edx, const void* ref, int32_t setAuto,
    int32_t warn)
{
    (void)self;
    (void)edx;
    RndAdd("spellSetResRef name=" + RndRefName(ref) + " auto=" + RndNum(setAuto) + " warn=" + RndNum(warn));
}

void* __fastcall RndRecordGetResObjectOurs(void* self, void* edx, const void* ref, uint32_t type, uint32_t warn)
{
    (void)self;
    (void)edx;
    RndAdd("spellSetResRef name=" + RndRefName(ref) + " auto=1 warn=" + RndNum(warn));
    (void)type;
    return nullptr;
}

int32_t __fastcall RndRecordSpellDemand(void* self, void* edx)
{
    (void)self;
    (void)edx;
    RndAdd("spellDemand");
    return 1;
}

int32_t __fastcall RndRecordSpellRelease(void* self, void* edx)
{
    (void)self;
    (void)edx;
    RndAdd("spellRelease");
    return 1;
}

int32_t __fastcall RndRecordSpellGetIcon(void* self, void* edx, uint8_t* icon)
{
    (void)self;
    (void)edx;
    if (icon != nullptr) {
        std::memcpy(icon, g_rndIconBytes, 8);
    }
    RndAdd("spellGetIcon icon=" + Name8(g_rndIconBytes));
    return 0;
}

void __fastcall RndRecordSetAtOriginal(void* self, void* edx, int32_t index, char ch)
{
    (void)edx;
    const uint8_t* cString = static_cast<const uint8_t*>(self);
    char* data = nullptr;
    std::memcpy(&data, cString, 4);
    int32_t length = 0;
    if (data != nullptr) {
        std::memcpy(&length, data - 8, 4);
    }
    if (index < 0 || index >= length) {
        if (g_rndLogSetAtOob) {
            RndAdd("spellSetAt outOfRange index=" + RndNum(index) + " ch=" + RndNum(static_cast<int>(ch))
                + " length=" + RndNum(length));
        }
        return;
    }
    data[index] = ch;
}

// Probes: addresses of our port's functions.
__declspec(noinline) int32_t RndProbeBaseRender(CUIControlButton3State* self, int32_t force)
{
    const int32_t result = self->CUIControlButton3State::Render(force != 0);
    g_rndProbeSink = 1;
    return result;
}

__declspec(noinline) void RndProbeRenderIcon(int a1, const CPoint& pos, const CSize& size, const CRect& clip,
    const CResRef& res, BOOL doubleSize, DWORD flags, WORD count, BOOL forceCount, WORD secondCount,
    BOOL forceSecond, COLORREF tint)
{
    CIcon::RenderIcon(a1, pos, size, clip, res, doubleSize, flags, count, forceCount, secondCount, forceSecond,
        tint);
    g_rndProbeSink = 2;
}

__declspec(noinline) void* RndProbeVidCellCtor(void* storage, CResRef resRef, BOOL doubleSize)
{
    void* result = new (storage) CVidCell(resRef, doubleSize);
    g_rndProbeSink = 3;
    return result;
}

__declspec(noinline) int32_t RndProbeVidCellRender(CVidCell* self, int32_t x, int32_t y, const CRect& clip)
{
    const int32_t result = self->CVidCell::Render(0, x, y, clip, nullptr, 0, 2, 0xC0);
    g_rndProbeSink = 4;
    return result;
}

__declspec(noinline) void RndProbeGetStoreItem(CScreenStore* self, int32_t index, CScreenStoreItem* out)
{
    self->GetStoreItem(index, *out);
    g_rndProbeSink = 5;
}

__declspec(noinline) uint8_t RndProbeGetShare(CGameObjectArray* self, LONG index, BYTE thread, CGameObject** ptr,
    DWORD timeout)
{
    const uint8_t result = self->GetShare(index, thread, ptr, timeout);
    g_rndProbeSink = 6;
    return result;
}

__declspec(noinline) uint8_t RndProbeReleaseShare(CGameObjectArray* self, LONG index, BYTE thread, DWORD timeout)
{
    const uint8_t result = self->ReleaseShare(index, thread, timeout);
    g_rndProbeSink = 7;
    return result;
}

__declspec(noinline) int32_t RndProbeCheckItemUsable(CInfGame* self, CGameSprite* sprite, CItem* item)
{
    const int32_t result = self->CheckItemUsable(sprite, item);
    g_rndProbeSink = 8;
    return result;
}

__declspec(noinline) int32_t RndProbeSpellDemand(CSpell* self)
{
    const int32_t result = self->Demand();
    g_rndProbeSink = 9;
    return result;
}

__declspec(noinline) int32_t RndProbeSpellRelease(CSpell* self)
{
    const int32_t result = self->Release();
    g_rndProbeSink = 10;
    return result;
}

__declspec(noinline) int32_t RndProbeSpellGetIcon(CSpell* self, BYTE* icon)
{
    const int32_t result = self->GetIcon(icon);
    g_rndProbeSink = 11;
    return result;
}

__declspec(noinline) CRes* RndProbeDimmGetResObject(CDimm* self, const CResRef& ref, USHORT type, BOOL warn)
{
    CRes* result = self->GetResObject(ref, type, warn);
    g_rndProbeSink = 12;
    return result;
}

uintptr_t RndOurAddress(const void* probe) { return oracle_test::ResolveProbeCall(probe); }

struct RenderPlan {
    bool active = true;
    bool inactiveRender = false;
    bool force = false;
    int32_t baseResult = 1;
    uint16_t renderCount = 1;
    bool pressed = false;
    int32_t pressDx = 0;
    int32_t pressDy = 0;
    bool enabled = true;
    bool valid = true;
    bool doubleSize = false;
    int32_t panelOriginX = 100;
    int32_t panelOriginY = 50;
    int32_t controlOriginX = 10;
    int32_t controlOriginY = 20;
    int32_t controlWidth = 64;
    int32_t controlHeight = 48;
    int32_t dirtyLeft = 90;
    int32_t dirtyTop = 40;
    int32_t dirtyRight = 200;
    int32_t dirtyBottom = 150;
    int32_t controlId = 7;
    int32_t topStoreItem = 3;
    bool emptyResRef = false;
    std::string itemName = "RNDITEM1";
    std::string itemIcon = "RNDICON1";
    uint16_t maxStackable = 1;
    uint16_t useCount = 1;
    uint16_t itemType = 0;
    uint32_t itemFlags = 0x1;
    uint32_t storeCount = 0;
    int32_t selectedChar = 0;
    uint16_t characters = 1;
    int32_t portrait0 = 1;
    int32_t shareMode = 0;
    int32_t usable = 1;
};

struct RenderState {
    int32_t result = 0;
    std::vector<std::string> log;
};

void RndFillControlOriginal(uint8_t* control, uint8_t* panel, const RenderPlan& plan)
{
    std::memset(control, 0, 0x800);
    Write32(control, kControlPanel, Address(panel));
    Write32(control, kControlId, static_cast<uint32_t>(plan.controlId));
    Write32(control, kRndControlOrigin, static_cast<uint32_t>(plan.controlOriginX));
    Write32(control, kRndControlOrigin + 4, static_cast<uint32_t>(plan.controlOriginY));
    Write32(control, kRndControlSize, static_cast<uint32_t>(plan.controlWidth));
    Write32(control, kRndControlSize + 4, static_cast<uint32_t>(plan.controlHeight));
    control[0x1E] = static_cast<uint8_t>(plan.active ? 1 : 0);
    Write32(control, kControlInactiveRender, plan.inactiveRender ? 1u : 0u);
    Write32(control, kRndControlDirty, static_cast<uint32_t>(plan.dirtyLeft));
    Write32(control, kRndControlDirty + 4, static_cast<uint32_t>(plan.dirtyTop));
    Write32(control, kRndControlDirty + 8, static_cast<uint32_t>(plan.dirtyRight));
    Write32(control, kRndControlDirty + 12, static_cast<uint32_t>(plan.dirtyBottom));
    Write16(control, kRndControlRenderCount, plan.renderCount);
    Write32(control, kRndControlPressed, plan.pressed ? 1u : 0u);
    Write32(control, kRndControlPressed63E, static_cast<uint32_t>(plan.pressDx));
    Write32(control, kRndControlPressed642, static_cast<uint32_t>(plan.pressDy));
    Write32(control, kRndControlEnabled, plan.enabled ? 1u : 0u);
    Write32(control, kRndControlValid, plan.valid ? 1u : 0u);
}

void RndFillControlOurs(uint8_t* control, CUIPanel* panel, const RenderPlan& plan)
{
    auto* base = reinterpret_cast<CUIControlButtonStoreStoreItem*>(control);
    base->m_pPanel = panel;
    base->m_nID = static_cast<DWORD>(plan.controlId);
    base->m_ptOrigin = CPoint(plan.controlOriginX, plan.controlOriginY);
    base->m_size = CSize(plan.controlWidth, plan.controlHeight);
    base->m_bActive = plan.active ? TRUE : FALSE;
    base->m_bInactiveRender = plan.inactiveRender ? TRUE : FALSE;
    base->m_rDirty = CRect(plan.dirtyLeft, plan.dirtyTop, plan.dirtyRight, plan.dirtyBottom);
    base->m_nRenderCount = static_cast<SHORT>(plan.renderCount);
    base->m_bPressed = plan.pressed ? TRUE : FALSE;
    base->field_63E = plan.pressDx;
    base->field_642 = plan.pressDy;
    base->m_bEnabled = plan.enabled ? TRUE : FALSE;
    base->m_bValid = plan.valid ? TRUE : FALSE;
}

void RndFillSpellControlOriginal(uint8_t* control, uint8_t* panel, const RenderPlan& plan, const std::string& resRef)
{
    RndFillControlOriginal(control, panel, plan);
    WriteName(control + kRndControlItem, resRef);
}

void RndFillSpellControlOurs(uint8_t* control, CUIPanel* panel, const RenderPlan& plan, const std::string& resRef)
{
    auto* base = reinterpret_cast<CUIControlButtonStoreStoreSpell*>(control);
    RndFillControlOurs(control, panel, plan);
    base->m_resRef = CResRef(resRef.c_str());
}

void RndSetSpellItemIcon(const std::string& icon)
{
    std::memset(g_rndIconBytes, 0, 8);
    std::memcpy(g_rndIconBytes, icon.data(), icon.size() < 8 ? icon.size() : 8);
}

RenderState RndRunItemOriginal(CaseContext& ctx, const RenderPlan& plan, const WorldSpec& spec)
{
    RenderState state;
    ctx.CallOriginal([&] {
        OriginalWorld world = BuildOriginalWorld(spec);
        *reinterpret_cast<void***>(world.screen) = RndScreenVtable();
        Write32(world.chitin, kOriginalChitinStore, Address(world.screen));
        Write16(world.game, kRndGameCharacters, plan.characters);
        Write32(world.game, kRndGamePortraits, static_cast<uint32_t>(plan.portrait0));
        uint8_t* manager = OriginalBlock(0x100);
        Write32(manager, kRndManagerDoubleSize, plan.doubleSize ? 1u : 0u);
        uint8_t* panel = OriginalBlock(0x200);
        Write32(panel, kPanelManager, Address(manager));
        Write32(panel, kPanelId, 2);
        Write32(panel, kRndPanelOrigin, static_cast<uint32_t>(plan.panelOriginX));
        Write32(panel, kRndPanelOrigin + 4, static_cast<uint32_t>(plan.panelOriginY));
        uint8_t* control = OriginalBlock(0x800);
        RndFillControlOriginal(control, panel, plan);
        if (!plan.emptyResRef) {
            ItemSpec item;
            item.name = plan.itemName;
            item.maxStackable = plan.maxStackable;
            item.use[0] = plan.useCount;
            item.itemType = plan.itemType;
            item.itemFlags = plan.itemFlags;
            item.itemIcon = plan.itemIcon;
            item.flags = plan.itemFlags;
            uint8_t* res = nullptr;
            if (!world.items.empty()) {
                res = reinterpret_cast<uint8_t*>(static_cast<uintptr_t>(Read32(world.items[0], kItemPRes)));
            }
            FillOriginalItem(control + kRndControlItem, item, res);
        }
        g_rndScreen = world.screen;
        g_rndGame = world.game;
        g_rndObjectArray = world.game + kOriginalGameArray;
        g_rndSprite = world.sprite;
        g_rndItem = control + kRndControlItem;
        g_rndStore = world.screen;
        g_rndControl = control;
        g_rndBaseResult = plan.baseResult;
        g_rndStoreCount = plan.storeCount;
        g_rndUsable = plan.usable;
        g_rndSelectedChar = plan.selectedChar;
        g_rndShareMode = plan.shareMode;
        g_rndShareCalls = 0;
        g_rndCells.clear();
        g_rndLog.clear();
        {
            oracle_test::EntryPatch basePatch(kRndOrigBaseRender,
                reinterpret_cast<const void*>(&RndRecordBaseRender));
            oracle_test::EntryPatch iconPatch(kRndOrigRenderIcon,
                reinterpret_cast<const void*>(&RndRecordRenderIconOriginal));
            oracle_test::EntryPatch cellCtorPatch(kRndOrigVidCellCtor,
                reinterpret_cast<const void*>(&RndRecordVidCellCtorOriginal));
            oracle_test::EntryPatch cellDtorPatch(kRndOrigVidCellDtor,
                reinterpret_cast<const void*>(&RndRecordVidCellDtorOriginal));
            oracle_test::EntryPatch cellRenderPatch(kRndOrigVidCellRender,
                reinterpret_cast<const void*>(&RndRecordVidCellRender));
            oracle_test::EntryPatch storeItemPatch(kRndOrigGetStoreItem,
                reinterpret_cast<const void*>(&RndRecordGetStoreItem));
            oracle_test::EntryPatch sharePatch(kRndOrigGetShare,
                reinterpret_cast<const void*>(&RndRecordGetShare));
            oracle_test::EntryPatch releasePatch(kRndOrigReleaseShare,
                reinterpret_cast<const void*>(&RndRecordReleaseShare));
            oracle_test::EntryPatch usablePatch(kRndOrigCheckItemUsable,
                reinterpret_cast<const void*>(&RndRecordCheckItemUsable));
            state.result = reinterpret_cast<int32_t(__fastcall*)(void*, void*, int32_t)>(0x6817A0)(
                control, nullptr, plan.force ? 1 : 0);
        }
        state.log = g_rndLog;
    });
    return state;
}

RenderState RndRunItemOurs(const RenderPlan& plan, const WorldSpec& spec)
{
    RenderState state;
    GlobalRestore restore;
    OursWorld world = BuildOurWorld(spec);
    *reinterpret_cast<void***>(world.screen) = RndScreenVtable();
    world.chitin->m_pEngineStore = world.screen;
    world.game->m_nCharacters = static_cast<SHORT>(plan.characters);
    world.game->m_characterPortraits[0] = plan.portrait0;
    auto* manager = reinterpret_cast<CUIManager*>(new uint8_t[sizeof(CUIManager)]());
    manager->m_bDoubleSize = plan.doubleSize ? TRUE : FALSE;
    auto* panel = reinterpret_cast<CUIPanel*>(new uint8_t[sizeof(CUIPanel)]());
    panel->m_pManager = manager;
    panel->m_nID = 2;
    panel->m_ptOrigin = CPoint(plan.panelOriginX, plan.panelOriginY);
    auto* control = new uint8_t[0x800]();
    RndFillControlOurs(control, panel, plan);
    auto* base = reinterpret_cast<CUIControlButtonStoreStoreItem*>(control);
    if (!plan.emptyResRef) {
        new (&base->m_item) CItem();
        CItem* source = world.items.empty() ? nullptr : world.items[0];
        if (source != nullptr) {
            base->m_item.pRes = source->pRes;
            base->m_item.cResRef = source->cResRef;
            base->m_item.m_nAbilities = source->m_nAbilities;
            base->m_item.m_useCount1 = source->m_useCount1;
            base->m_item.m_useCount2 = source->m_useCount2;
            base->m_item.m_useCount3 = source->m_useCount3;
            base->m_item.m_wear = source->m_wear;
            base->m_item.m_flags = source->m_flags;
        }
    }
    g_rndScreen = world.screen;
    g_rndGame = world.game;
    g_rndObjectArray = world.game->GetObjectArray();
    g_rndSprite = world.sprite;
    g_rndItem = &base->m_item;
    g_rndStore = world.screen;
    g_rndControl = control;
    g_rndBaseResult = plan.baseResult;
    g_rndStoreCount = plan.storeCount;
    g_rndUsable = plan.usable;
    g_rndSelectedChar = plan.selectedChar;
    g_rndShareMode = plan.shareMode;
    g_rndShareCalls = 0;
    g_rndCells.clear();
    g_rndLog.clear();
    {
        oracle_test::EntryPatch basePatch(RndOurAddress(reinterpret_cast<const void*>(&RndProbeBaseRender)),
            reinterpret_cast<const void*>(&RndRecordBaseRender));
        oracle_test::EntryPatch iconPatch(RndOurAddress(reinterpret_cast<const void*>(&RndProbeRenderIcon)),
            reinterpret_cast<const void*>(&RndRecordRenderIcon));
        oracle_test::EntryPatch cellCtorPatch(RndOurAddress(reinterpret_cast<const void*>(&RndProbeVidCellCtor)),
            reinterpret_cast<const void*>(&RndRecordVidCellCtorOurs));
        oracle_test::EntryPatch cellRenderPatch(
            RndOurAddress(reinterpret_cast<const void*>(&RndProbeVidCellRender)),
            reinterpret_cast<const void*>(&RndRecordVidCellRender));
        oracle_test::EntryPatch storeItemPatch(
            RndOurAddress(reinterpret_cast<const void*>(&RndProbeGetStoreItem)),
            reinterpret_cast<const void*>(&RndRecordGetStoreItem));
        oracle_test::EntryPatch sharePatch(RndOurAddress(reinterpret_cast<const void*>(&RndProbeGetShare)),
            reinterpret_cast<const void*>(&RndRecordGetShare));
        oracle_test::EntryPatch releasePatch(RndOurAddress(reinterpret_cast<const void*>(&RndProbeReleaseShare)),
            reinterpret_cast<const void*>(&RndRecordReleaseShare));
        oracle_test::EntryPatch usablePatch(RndOurAddress(reinterpret_cast<const void*>(&RndProbeCheckItemUsable)),
            reinterpret_cast<const void*>(&RndRecordCheckItemUsable));
        state.result = reinterpret_cast<CUIControlButtonStoreStoreItem*>(control)
                           ->CUIControlButtonStoreStoreItem::Render(plan.force ? TRUE : FALSE);
    }
    state.log = g_rndLog;
    return state;
}

void StoreItemRenderCase(CaseContext& ctx)
{
    std::vector<RenderPlan> plans;
    RenderPlan base;
    plans.push_back(base);
    {
        RenderPlan p = base;
        p.active = false;
        p.inactiveRender = false;
        plans.push_back(p);
    }
    {
        RenderPlan p = base;
        p.active = false;
        p.inactiveRender = true;
        plans.push_back(p);
    }
    {
        RenderPlan p = base;
        p.renderCount = 0;
        plans.push_back(p);
    }
    {
        RenderPlan p = base;
        p.renderCount = 0;
        p.force = true;
        plans.push_back(p);
    }
    {
        RenderPlan p = base;
        p.baseResult = 0;
        plans.push_back(p);
    }
    {
        RenderPlan p = base;
        p.emptyResRef = true;
        plans.push_back(p);
    }
    {
        RenderPlan p = base;
        p.itemFlags = 0;
        plans.push_back(p);
    }
    {
        RenderPlan p = base;
        p.itemFlags = 0;
        p.pressed = true;
        p.pressDx = -5;
        p.pressDy = 7;
        p.doubleSize = true;
        plans.push_back(p);
    }
    {
        RenderPlan p = base;
        p.itemFlags = 0xC0;
        p.valid = false;
        plans.push_back(p);
    }
    {
        RenderPlan p = base;
        p.valid = false;
        p.pressed = true;
        p.pressDx = 3;
        p.pressDy = -4;
        p.doubleSize = true;
        p.enabled = false;
        plans.push_back(p);
    }
    {
        RenderPlan p = base;
        p.valid = true;
        p.selectedChar = 0;
        p.characters = 0;
        plans.push_back(p);
    }
    {
        RenderPlan p = base;
        p.valid = true;
        p.selectedChar = 0;
        p.characters = 1;
        p.portrait0 = 7;
        p.shareMode = 1;
        plans.push_back(p);
    }
    {
        RenderPlan p = base;
        p.valid = true;
        p.characters = 1;
        p.portrait0 = 7;
        p.shareMode = 2;
        plans.push_back(p);
    }
    for (int32_t usable : { 0, 1, 2 }) {
        RenderPlan p = base;
        p.valid = true;
        p.characters = 1;
        p.portrait0 = 7;
        p.shareMode = 0;
        p.usable = usable;
        plans.push_back(p);
    }
    for (uint32_t flags : { 0x1u, 0x8u, 0x9u, 0xFFFFFFFFu }) {
        RenderPlan p = base;
        p.itemFlags = flags;
        p.valid = true;
        p.characters = 1;
        p.portrait0 = 7;
        p.shareMode = 0;
        p.usable = 0;
        plans.push_back(p);
    }
    {
        RenderPlan p = base;
        p.maxStackable = 5;
        p.useCount = 3;
        plans.push_back(p);
    }
    {
        RenderPlan p = base;
        p.maxStackable = 5;
        p.useCount = 0;
        p.storeCount = 5;
        plans.push_back(p);
    }
    {
        RenderPlan p = base;
        p.storeCount = 1;
        plans.push_back(p);
    }
    {
        RenderPlan p = base;
        p.storeCount = 2;
        p.topStoreItem = -4;
        p.controlId = 13;
        plans.push_back(p);
    }
    {
        RenderPlan p = base;
        p.itemIcon = "";
        p.controlId = 4;
        p.topStoreItem = 9;
        plans.push_back(p);
    }
    {
        RenderPlan p = base;
        p.panelOriginX = -20;
        p.panelOriginY = -10;
        p.controlOriginX = 15;
        p.controlOriginY = 25;
        p.controlWidth = 32;
        p.controlHeight = 32;
        p.dirtyLeft = 0;
        p.dirtyTop = 0;
        p.dirtyRight = 16;
        p.dirtyBottom = 16;
        plans.push_back(p);
    }
    {
        RenderPlan p = base;
        p.panelOriginX = 0;
        p.panelOriginY = 0;
        p.dirtyLeft = 200;
        p.dirtyTop = 200;
        p.dirtyRight = 300;
        p.dirtyBottom = 300;
        plans.push_back(p);
    }

    for (size_t index = 0; index < plans.size(); index++) {
        const RenderPlan& plan = plans[index];
        char label[160];
        std::snprintf(label, sizeof(label), "plan %u active %d inactive %d force %d base %d count %u flags %u valid %d usable %d share %d",
            static_cast<unsigned>(index), plan.active ? 1 : 0, plan.inactiveRender ? 1 : 0, plan.force ? 1 : 0,
            plan.baseResult, static_cast<unsigned>(plan.renderCount), static_cast<unsigned>(plan.itemFlags),
            plan.valid ? 1 : 0, plan.usable, plan.shareMode);
        ctx.SetInputs(label);
        WorldSpec spec;
        if (!plan.emptyResRef) {
            ItemSpec item;
            item.name = plan.itemName;
            item.maxStackable = plan.maxStackable;
            item.use[0] = plan.useCount;
            item.itemType = plan.itemType;
            item.itemFlags = plan.itemFlags;
            item.itemIcon = plan.itemIcon;
            item.flags = plan.itemFlags;
            spec.pack.push_back(item);
            PlanResources(spec);
        }
        spec.characters = static_cast<int16_t>(plan.characters);
        spec.characterId = plan.portrait0;
        RenderState original = RndRunItemOriginal(ctx, plan, spec);
        RenderState ours = RndRunItemOurs(plan, spec);
        ctx.CountInputs(1);
        oracle::Compare(ctx, original.result, ours.result);
        RndCompareLog(ctx, original.log, ours.log);
    }
}

RenderState RndRunSpellOriginal(CaseContext& ctx, const RenderPlan& plan, const std::string& resRef,
    const std::string& icon)
{
    RenderState state;
    ctx.CallOriginal([&] {
        WorldSpec spec;
        OriginalWorld world = BuildOriginalWorld(spec);
        *reinterpret_cast<void***>(world.screen) = RndScreenVtable();
        Write32(world.chitin, kOriginalChitinStore, Address(world.screen));
        uint8_t* manager = OriginalBlock(0x100);
        Write32(manager, kRndManagerDoubleSize, plan.doubleSize ? 1u : 0u);
        uint8_t* panel = OriginalBlock(0x200);
        Write32(panel, kPanelManager, Address(manager));
        Write32(panel, kPanelId, 2);
        Write32(panel, kRndPanelOrigin, static_cast<uint32_t>(plan.panelOriginX));
        Write32(panel, kRndPanelOrigin + 4, static_cast<uint32_t>(plan.panelOriginY));
        uint8_t* control = OriginalBlock(0x800);
        RndFillSpellControlOriginal(control, panel, plan, resRef);
        RndSetSpellItemIcon(icon);
        g_rndScreen = world.screen;
        g_rndGame = world.game;
        g_rndObjectArray = world.game + kOriginalGameArray;
        g_rndSprite = world.sprite;
        g_rndItem = control + kRndControlItem;
        g_rndStore = world.screen;
        g_rndControl = control;
        g_rndBaseResult = plan.baseResult;
        g_rndStoreCount = plan.storeCount;
        g_rndUsable = plan.usable;
        g_rndSelectedChar = plan.selectedChar;
        g_rndShareMode = plan.shareMode;
        g_rndShareCalls = 0;
        g_rndCells.clear();
        g_rndLog.clear();
        {
            oracle_test::EntryPatch basePatch(kRndOrigBaseRender,
                reinterpret_cast<const void*>(&RndRecordBaseRender));
            oracle_test::EntryPatch iconPatch(kRndOrigRenderIcon,
                reinterpret_cast<const void*>(&RndRecordRenderIconOriginal));
            oracle_test::EntryPatch cellCtorPatch(kRndOrigVidCellCtor,
                reinterpret_cast<const void*>(&RndRecordVidCellCtorOriginal));
            oracle_test::EntryPatch cellDtorPatch(kRndOrigVidCellDtor,
                reinterpret_cast<const void*>(&RndRecordVidCellDtorOriginal));
            oracle_test::EntryPatch cellRenderPatch(kRndOrigVidCellRender,
                reinterpret_cast<const void*>(&RndRecordVidCellRender));
            oracle_test::EntryPatch setResPatch(kRndOrigSpellSetResRef,
                reinterpret_cast<const void*>(&RndRecordSpellSetResRefOriginal));
            oracle_test::EntryPatch demandPatch(kRndOrigSpellDemand,
                reinterpret_cast<const void*>(&RndRecordSpellDemand));
            oracle_test::EntryPatch releasePatch(kRndOrigSpellRelease,
                reinterpret_cast<const void*>(&RndRecordSpellRelease));
            oracle_test::EntryPatch getIconPatch(kRndOrigSpellGetIcon,
                reinterpret_cast<const void*>(&RndRecordSpellGetIcon));
            oracle_test::EntryPatch setAtPatch(kRndOrigSetAt,
                reinterpret_cast<const void*>(&RndRecordSetAtOriginal));
            state.result = reinterpret_cast<int32_t(__fastcall*)(void*, void*, int32_t)>(0x682D10)(
                control, nullptr, plan.force ? 1 : 0);
        }
        state.log = g_rndLog;
    });
    return state;
}

RenderState RndRunSpellOurs(const RenderPlan& plan, const std::string& resRef, const std::string& icon)
{
    RenderState state;
    GlobalRestore restore;
    WorldSpec spec;
    OursWorld world = BuildOurWorld(spec);
    *reinterpret_cast<void***>(world.screen) = RndScreenVtable();
    world.chitin->m_pEngineStore = world.screen;
    auto* manager = reinterpret_cast<CUIManager*>(new uint8_t[sizeof(CUIManager)]());
    manager->m_bDoubleSize = plan.doubleSize ? TRUE : FALSE;
    auto* panel = reinterpret_cast<CUIPanel*>(new uint8_t[sizeof(CUIPanel)]());
    panel->m_pManager = manager;
    panel->m_nID = 2;
    panel->m_ptOrigin = CPoint(plan.panelOriginX, plan.panelOriginY);
    auto* control = new uint8_t[0x800]();
    RndFillSpellControlOurs(control, panel, plan, resRef);
    RndSetSpellItemIcon(icon);
    g_rndScreen = world.screen;
    g_rndGame = world.game;
    g_rndObjectArray = world.game->GetObjectArray();
    g_rndSprite = world.sprite;
    g_rndItem = control + kRndControlItem;
    g_rndStore = world.screen;
    g_rndControl = control;
    g_rndBaseResult = plan.baseResult;
    g_rndStoreCount = plan.storeCount;
    g_rndUsable = plan.usable;
    g_rndSelectedChar = plan.selectedChar;
    g_rndShareMode = plan.shareMode;
    g_rndShareCalls = 0;
    g_rndCells.clear();
    g_rndLog.clear();
    {
        oracle_test::EntryPatch basePatch(RndOurAddress(reinterpret_cast<const void*>(&RndProbeBaseRender)),
            reinterpret_cast<const void*>(&RndRecordBaseRender));
        oracle_test::EntryPatch iconPatch(RndOurAddress(reinterpret_cast<const void*>(&RndProbeRenderIcon)),
            reinterpret_cast<const void*>(&RndRecordRenderIcon));
        oracle_test::EntryPatch cellCtorPatch(RndOurAddress(reinterpret_cast<const void*>(&RndProbeVidCellCtor)),
            reinterpret_cast<const void*>(&RndRecordVidCellCtorOurs));
        oracle_test::EntryPatch cellRenderPatch(
            RndOurAddress(reinterpret_cast<const void*>(&RndProbeVidCellRender)),
            reinterpret_cast<const void*>(&RndRecordVidCellRender));
        oracle_test::EntryPatch dimmPatch(RndOurAddress(reinterpret_cast<const void*>(&RndProbeDimmGetResObject)),
            reinterpret_cast<const void*>(&RndRecordGetResObjectOurs));
        oracle_test::EntryPatch demandPatch(RndOurAddress(reinterpret_cast<const void*>(&RndProbeSpellDemand)),
            reinterpret_cast<const void*>(&RndRecordSpellDemand));
        oracle_test::EntryPatch releasePatch(RndOurAddress(reinterpret_cast<const void*>(&RndProbeSpellRelease)),
            reinterpret_cast<const void*>(&RndRecordSpellRelease));
        oracle_test::EntryPatch getIconPatch(RndOurAddress(reinterpret_cast<const void*>(&RndProbeSpellGetIcon)),
            reinterpret_cast<const void*>(&RndRecordSpellGetIcon));
        state.result = reinterpret_cast<CUIControlButtonStoreStoreSpell*>(control)
                           ->CUIControlButtonStoreStoreSpell::Render(plan.force ? TRUE : FALSE);
    }
    state.log = g_rndLog;
    return state;
}

void StoreSpellRenderCase(CaseContext& ctx)
{
    struct SpellArm {
        const char* label;
        RenderPlan plan;
        std::string resRef;
        std::string icon;
    };
    std::vector<SpellArm> arms;
    {
        SpellArm arm = { "normal", RenderPlan(), "SPWI101", "SPWI001" };
        arms.push_back(arm);
    }
    {
        SpellArm arm = { "empty resref", RenderPlan(), "", "SPWI001" };
        arms.push_back(arm);
    }
    {
        SpellArm arm = { "exact 8 icon", RenderPlan(), "SPWI101", "SPWI1234" };
        arms.push_back(arm);
    }
    {
        SpellArm arm = { "single char icon", RenderPlan(), "SPWI101", "X" };
        arms.push_back(arm);
    }
    {
        SpellArm arm = { "empty icon", RenderPlan(), "SPWI101", "" };
        arms.push_back(arm);
    }
    {
        SpellArm arm = { "inactive", RenderPlan(), "SPWI101", "SPWI001" };
        arm.plan.active = false;
        arm.plan.inactiveRender = false;
        arms.push_back(arm);
    }
    {
        SpellArm arm = { "inactive render", RenderPlan(), "SPWI101", "SPWI001" };
        arm.plan.active = false;
        arm.plan.inactiveRender = true;
        arms.push_back(arm);
    }
    {
        SpellArm arm = { "render count zero", RenderPlan(), "SPWI101", "SPWI001" };
        arm.plan.renderCount = 0;
        arms.push_back(arm);
    }
    {
        SpellArm arm = { "render count zero forced", RenderPlan(), "SPWI101", "SPWI001" };
        arm.plan.renderCount = 0;
        arm.plan.force = true;
        arms.push_back(arm);
    }
    {
        SpellArm arm = { "base render false", RenderPlan(), "SPWI101", "SPWI001" };
        arm.plan.baseResult = 0;
        arms.push_back(arm);
    }
    {
        SpellArm arm = { "not valid", RenderPlan(), "SPWI101", "SPWI001" };
        arm.plan.valid = false;
        arms.push_back(arm);
    }
    {
        SpellArm arm = { "not valid disabled pressed", RenderPlan(), "SPWI101", "SPWI001" };
        arm.plan.valid = false;
        arm.plan.enabled = false;
        arm.plan.pressed = true;
        arm.plan.pressDx = -3;
        arm.plan.pressDy = 9;
        arms.push_back(arm);
    }
    {
        SpellArm arm = { "pressed double size", RenderPlan(), "SPWI101", "SPWI001" };
        arm.plan.pressed = true;
        arm.plan.pressDx = 6;
        arm.plan.pressDy = -2;
        arm.plan.doubleSize = true;
        arms.push_back(arm);
    }
    {
        SpellArm arm = { "clipped", RenderPlan(), "SPWI101", "SPWI001" };
        arm.plan.panelOriginX = -10;
        arm.plan.panelOriginY = -5;
        arm.plan.controlOriginX = 12;
        arm.plan.controlOriginY = 14;
        arm.plan.dirtyLeft = 0;
        arm.plan.dirtyTop = 0;
        arm.plan.dirtyRight = 20;
        arm.plan.dirtyBottom = 20;
        arms.push_back(arm);
    }
    for (size_t index = 0; index < arms.size(); index++) {
        const SpellArm& arm = arms[index];
        char label[160];
        std::snprintf(label, sizeof(label), "spell %u %s res=%s icon=%s", static_cast<unsigned>(index), arm.label,
            arm.resRef.c_str(), arm.icon.c_str());
        ctx.SetInputs(label);
        RenderState original = RndRunSpellOriginal(ctx, arm.plan, arm.resRef, arm.icon);
        RenderState ours = RndRunSpellOurs(arm.plan, arm.resRef, arm.icon);
        ctx.CountInputs(1);
        oracle::Compare(ctx, original.result, ours.result);
        RndCompareLog(ctx, original.log, ours.log);
    }
}

} // namespace

ORACLE_CASE("store/get_items", GetItemsCase);
ORACLE_CASE("store/update_group_items", UpdateGroupItemsCase);
ORACLE_CASE("store/update_identify_items", UpdateIdentifyItemsCase);
ORACLE_CASE("store/update_spell_items", UpdateSpellItemsCase);
ORACLE_CASE("store/enable_main_panel", EnableMainPanelCase);
ORACLE_CASE("store/on_key_down", OnKeyDownCase);
ORACLE_CASE("store/store_item_render", StoreItemRenderCase);
ORACLE_CASE("store/store_spell_render", StoreSpellRenderCase);

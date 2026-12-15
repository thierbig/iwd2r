// The spellbook screen's fixture-shaped rows, the original's against ours:
// CScreenSpellbook::SetSpellLevel (0x66A100), CScreenSpell_Unknown14
// (0x66A8C0, GetMaxMemorizableSpells) and CScreenSpellbook::
// CheckMultiPlayerViewable (0x66C380).
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Fixtures:
// - SetSpellLevel: a zeroed chitin/game/object-array triple with one sprite
//   in entry 0, the screen's selected character (+0x28), spell level (+0x44E)
//   and the game's portrait table (+0x382E/+0x3846) set. The sprite's
//   m_nLastSpellbookSpellLevel (+0x3D39) and the screen's m_nSpellLevel are
//   compared after every call.
// - GetMaxMemorizableSpells: a sprite block whose vtable +0x10 answers
//   GetAIType with a hand-built CAIObjectType (+0x18 m_nClassMask), the
//   sprite's derived stats (+0x920: classMask +0x42, class levels +0x47,
//   INT/WIS/CHR +0x56/+0x58/+0x5E) and base specialization (+0x80C). The
//   CRuleTables' 2DA tables are parsed by our LoadText from synthesized text
//   and laid out by hand in the original's C2DArray (rule_tables.cpp's
//   recipe); the wizard specialization arm and the domain tab's one-slot cap
//   are swept.
// - CheckMultiPlayerViewable: the same object array, portrait table and
//   permission byte ui_screens.cpp builds for the inventory's copy, plus the
//   chitin network's service provider (+0x96E), local player id (+0x104C),
//   session/hosting flags (+0x1032/+0x1033) and the sprite's remote player
//   id (+0x62) and dead state (+0x920).
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "C2DArray.h"
#include "CAIObjectType.h"
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CDerivedStats.h"
#include "CGameObjectArray.h"
#include "CGamePermission.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CRuleTables.h"
#include "CScreenSpellbook.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/generators.h"
#include "oracle/runner/registry.h"

#include <climits>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <new>
#include <string>
#include <vector>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;
using OriginalCStringFn = void(__fastcall*)(void* self, void* edx, const char* text);
constexpr uintptr_t kOriginalCString = 0x7FCC88;

constexpr uintptr_t kBaldurChitin = 0x8CF6DC;
constexpr uintptr_t kChitin = 0x8CF6D8;
constexpr size_t kObjectGameOffset = 0x1C54;

constexpr uintptr_t kLSetSpellLevel = 0x66A100;
constexpr uintptr_t kGetMaxMemorizableSpells = 0x66A8C0;
constexpr uintptr_t kCheckViewable = 0x66C380;

constexpr size_t kScreenSize = 0x1700;
constexpr size_t kScreenSelectedCharacterOffset = 0x28;
constexpr size_t kScreenSpellLevelOffset = 0x44E;
constexpr size_t kScreenClassIndexOffset = 0x452;
constexpr size_t kScreenViewableOffset = 0x57E;
constexpr size_t kScreenClassListOffset = 0x1654;
constexpr size_t kScreenDomainIndexOffset = 0x1670;

constexpr size_t kGameSize = 0x5200;
constexpr size_t kGameObjectArrayOffset = 0x372C;
constexpr size_t kArrayPointerOffset = 0x20;
constexpr size_t kArraySizeOffset = 0x24;
constexpr size_t kArrayMaxIndexOffset = 0x28;
constexpr size_t kArrayNextIdOffset = 0x2A;
constexpr size_t kEntrySize = 0x0C;
constexpr size_t kEntryIdOffset = 0x06;
constexpr size_t kEntryObjectOffset = 0x08;
constexpr size_t kGameCharacterPortraitsOffset = 0x382E;
constexpr size_t kGameNumCharactersOffset = 0x3846;
constexpr size_t kGamePermissionsOffset = 0x1BAA;
constexpr size_t kSpriteSize = 0x7800;
constexpr size_t kSpriteRemotePlayerIdOffset = 0x62;
constexpr size_t kSpriteDerivedStatsOffset = 0x920;
constexpr size_t kSpriteSpecializationOffset = 0x80C;
constexpr size_t kSpriteSpellbookLevelOffset = 0x3D39;
constexpr size_t kDerivedClassMaskOffset = 0x42;
constexpr size_t kDerivedClassLevelsOffset = 0x47;
constexpr size_t kDerivedIntOffset = 0x56;
constexpr size_t kDerivedWisOffset = 0x58;
constexpr size_t kDerivedChrOffset = 0x5E;
constexpr size_t kAIClassMaskOffset = 0x18;

constexpr size_t kNetworkProviderOffset = 0x96E;
constexpr size_t kNetworkLocalPlayerOffset = 0x104C;
constexpr size_t kNetworkSessionOpenOffset = 0x1032;
constexpr size_t kNetworkHostingOffset = 0x1033;

// CRuleTables' tables, the original's offsets (CRuleTables.h).
constexpr size_t kRuleTablesSize = 0x1B58;
constexpr size_t kMaxSpellsBard = 0x454;
constexpr size_t kMaxSpellsCleric = 0x478;
constexpr size_t kMaxSpellsDruid = 0x49C;
constexpr size_t kMaxSpellsPaladin = 0x4C0;
constexpr size_t kMaxSpellsRanger = 0x4E4;
constexpr size_t kMaxSpellsSorcerer = 0x508;
constexpr size_t kMaxSpellsWizard = 0x52C;
constexpr size_t kMaxSpellsBonus = 0x5BC;

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

uint32_t Ptr32(const void* p)
{
    return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(p));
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

void SetOriginalPointer(uintptr_t global, const void* value)
{
    Put<uint32_t>(reinterpret_cast<uint8_t*>(global), 0, Ptr32(value));
}

struct OurGlobalsReset {
    ~OurGlobalsReset()
    {
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
};

// 2DA fixture (rule_tables.cpp's recipe).
struct UiTableData {
    std::vector<std::string> namesX;
    std::vector<std::string> namesY;
    std::vector<std::string> cells;
    std::string defaultValue;
    int sizeX = 0;
    int sizeY = 0;
};

uint32_t OriginalStringArray(const std::vector<std::string>& texts)
{
    auto* block = static_cast<uint32_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(4 + 4 * texts.size()));
    block[0] = static_cast<uint32_t>(texts.size());
    for (size_t i = 0; i < texts.size(); i++) {
        reinterpret_cast<OriginalCStringFn>(kOriginalCString)(&block[1 + i], nullptr, texts[i].c_str());
    }
    return Ptr32(block + 1);
}

void FillOriginalTable(uint8_t* at, const UiTableData& data)
{
    const uint32_t namesX = OriginalStringArray(data.namesX);
    const uint32_t namesY = OriginalStringArray(data.namesY);
    const uint32_t cells = OriginalStringArray(data.cells);
    Put<uint32_t>(at, 0x10, namesX);
    Put<uint32_t>(at, 0x14, namesY);
    Put<uint32_t>(at, 0x18, cells);
    reinterpret_cast<OriginalCStringFn>(kOriginalCString)(at + 0x1C, nullptr, data.defaultValue.c_str());
    const int16_t sizeX = static_cast<int16_t>(data.sizeX);
    const int16_t sizeY = static_cast<int16_t>(data.sizeY);
    Put<int16_t>(at, 0x20, sizeX);
    Put<int16_t>(at, 0x22, sizeY);
}

UiTableData TableDataOf(const C2DArray& table)
{
    UiTableData data;
    data.sizeX = table.GetWidth();
    data.sizeY = table.GetHeight();
    const CString* namesX = table.GetRowNames();
    const CString* namesY = table.GetColumnNames();
    for (int x = 0; x < data.sizeX; x++) {
        data.namesX.push_back(static_cast<const char*>(namesX[x]));
    }
    for (int y = 0; y < data.sizeY; y++) {
        data.namesY.push_back(static_cast<const char*>(namesY[y]));
    }
    for (int y = 0; y < data.sizeY; y++) {
        for (int x = 0; x < data.sizeX; x++) {
            data.cells.push_back(static_cast<const char*>(table.GetAt(CPoint(x, y))));
        }
    }
    data.defaultValue = static_cast<const char*>(table.GetDefault());
    return data;
}

C2DArray* LoadOursTable(C2DArray* at, const std::string& text)
{
    auto* table = new (at) C2DArray();
    table->LoadText(CString(text.c_str()));
    return table;
}

std::string PromptTableText(int rowCount, int multiplier, int offset)
{
    std::string text = "2DA V1.0\n0\n 1 2 3 4 5 6 7 8 9\n";
    for (int row = 0; row < rowCount; row++) {
        text += std::to_string(row);
        for (int col = 1; col <= 9; col++) {
            text += " " + std::to_string(row * multiplier + col * offset + col);
        }
        text += "\n";
    }
    return text;
}

std::string BonusTableText()
{
    std::string text = "2DA V1.0\n0\n 1 2 3 4 5 6 7 8 9\n";
    for (int row = 0; row <= 40; row++) {
        text += std::to_string(row);
        for (int col = 1; col <= 9; col++) {
            text += " " + std::to_string(row * 100 + col * 3);
        }
        text += "\n";
    }
    return text;
}

// ---------------------------------------------------------------------------
// 0x66A100 CScreenSpellbook::SetSpellLevel

void SetSpellLevelCase(CaseContext& ctx)
{
    OurGlobalsReset reset;

    auto check = [&](int32_t nLevel, int32_t selected, int16_t numCharacters, LONG charId, bool entryValid) {
        char label[128];
        std::snprintf(label, sizeof(label), "nLevel %d, selected %d, numCharacters %d, charId %ld, entry %s",
            nLevel, selected, numCharacters, charId, entryValid ? "valid" : "bad");
        ctx.SetInputs(label);

        int32_t originalScreenLevel = 0;
        int32_t originalSpriteLevel = 0;
        ctx.CallOriginal([&] {
            uint8_t* chitin = OriginalBlock(0x2000);
            uint8_t* game = OriginalBlock(kGameSize);
            uint8_t* entries = OriginalBlock(kEntrySize);
            uint8_t* sprite = OriginalBlock(kSpriteSize);
            uint8_t* screen = OriginalBlock(kScreenSize);
            Put<uint32_t>(chitin, kObjectGameOffset, Ptr32(game));
            SetOriginalPointer(kBaldurChitin, chitin);
            SetOriginalPointer(kChitin, chitin);

            Put<uint16_t>(game, kGameCharacterPortraitsOffset, static_cast<uint16_t>(charId));
            Put<int16_t>(game, kGameNumCharactersOffset, numCharacters);
            Put<uint32_t>(game, kGameObjectArrayOffset + kArrayPointerOffset, Ptr32(entries));
            Put<int16_t>(game, kGameObjectArrayOffset + kArraySizeOffset, 1);
            Put<int16_t>(game, kGameObjectArrayOffset + kArrayMaxIndexOffset, 0);
            Put<int16_t>(game, kGameObjectArrayOffset + kArrayNextIdOffset, 2);
            Put<int16_t>(entries, kEntryIdOffset, entryValid ? static_cast<int16_t>(1) : static_cast<int16_t>(9));
            Put<uint32_t>(entries, kEntryObjectOffset, Ptr32(sprite));
            Put<uint8_t>(sprite, kSpriteSpellbookLevelOffset, 0xAA);
            Put<int32_t>(screen, kScreenSelectedCharacterOffset, selected);
            Put<uint32_t>(screen, kScreenSpellLevelOffset, 7);

            reinterpret_cast<void(__fastcall*)(void*, void*, int32_t)>(kLSetSpellLevel)(screen, nullptr, nLevel);
            originalScreenLevel = static_cast<int32_t>(Get<uint32_t>(screen, kScreenSpellLevelOffset));
            originalSpriteLevel = Get<uint8_t>(sprite, kSpriteSpellbookLevelOffset);
        });

        std::vector<uint8_t> chitinStorage(sizeof(CBaldurChitin), 0);
        std::vector<uint8_t> gameStorage(sizeof(CInfGame), 0);
        std::vector<uint8_t> screenStorage(kScreenSize, 0);
        std::vector<uint8_t> spriteStorage(kSpriteSize, 0);
        auto* chitin = reinterpret_cast<CBaldurChitin*>(chitinStorage.data());
        auto* game = reinterpret_cast<CInfGame*>(gameStorage.data());
        auto* screen = reinterpret_cast<CScreenSpellbook*>(screenStorage.data());
        auto* sprite = reinterpret_cast<CGameSprite*>(spriteStorage.data());
        auto* entries = new CGameObjectArrayEntry[1];
        chitin->m_pObjectGame = game;
        g_pBaldurChitin = chitin;
        g_pChitin = reinterpret_cast<CChitin*>(chitin);
        game->m_nCharacters = numCharacters;
        game->m_characterPortraits[0] = charId;
        game->m_cObjectArray.m_pArray = entries;
        game->m_cObjectArray.m_nArraySize = 1;
        game->m_cObjectArray.m_nMaxArrayIndex = 0;
        game->m_cObjectArray.m_nNextObjectId = 2;
        entries[0].m_objectId = static_cast<SHORT>(entryValid ? 1 : 9);
        entries[0].m_objectPtr = reinterpret_cast<CGameObject*>(sprite);
        sprite->m_nLastSpellbookSpellLevel = 0xAA;
        screen->m_nSelectedCharacter = selected;
        screen->m_nSpellLevel = 7;

        screen->SetSpellLevel(nLevel);
        const int32_t ourScreenLevel = static_cast<int32_t>(screen->m_nSpellLevel);
        const int32_t ourSpriteLevel = sprite->m_nLastSpellbookSpellLevel;

        ctx.CountInputs(1);
        oracle::Compare(ctx, originalScreenLevel, ourScreenLevel);
        oracle::Compare(ctx, originalSpriteLevel, ourSpriteLevel);
    };

    const int32_t levels[] = { INT_MIN, -100, -1, 0, 1, 2, 7, 8, 9, 10, 255, 256 };
    for (int32_t level : levels) {
        check(level, 0, 1, 1, true);
    }
    for (int32_t selected : { 0, 1, -1 }) {
        for (int16_t count : { static_cast<int16_t>(0), static_cast<int16_t>(1), static_cast<int16_t>(2) }) {
            check(4, selected, count, 1, true);
        }
    }
    check(4, 0, 1, 1, false); // entry id mismatch: DELETED, no sprite write
    check(4, 0, 0, 1, true); // no party: GetCharacterId -1 -> BAD_INDEX
}

// ---------------------------------------------------------------------------
// 0x66A8C0 CScreenSpell_Unknown14 (GetMaxMemorizableSpells)

void* g_currentAIType = nullptr;

void* __fastcall GetAITypeStub(void*, void*)
{
    return g_currentAIType;
}
void* g_spriteVtable[0x40];

void InitSpriteVtable()
{
    if (g_spriteVtable[0] == nullptr) {
        for (void*& slot : g_spriteVtable) {
            slot = nullptr;
        }
        g_spriteVtable[0x10 / 4] = reinterpret_cast<void*>(&GetAITypeStub);
    }
}

struct SpellTables {
    std::string texts[8];
    UiTableData data[8];
};

const size_t kTableOffsets[8] = { kMaxSpellsBard, kMaxSpellsCleric, kMaxSpellsDruid, kMaxSpellsPaladin,
    kMaxSpellsRanger, kMaxSpellsSorcerer, kMaxSpellsWizard, kMaxSpellsBonus };

SpellTables BuildSpellTables()
{
    SpellTables tables;
    tables.texts[0] = PromptTableText(41, 10, 1);
    tables.texts[1] = PromptTableText(41, 10, 2);
    tables.texts[2] = PromptTableText(41, 10, 3);
    tables.texts[3] = PromptTableText(41, 10, 4);
    tables.texts[4] = PromptTableText(41, 10, 5);
    tables.texts[5] = PromptTableText(41, 10, 6);
    tables.texts[6] = PromptTableText(41, 10, 7);
    tables.texts[7] = BonusTableText();

    unsigned char* parseStorage = static_cast<unsigned char*>(::operator new(sizeof(C2DArray) * 8));
    std::memset(parseStorage, 0, sizeof(C2DArray) * 8);
    for (int i = 0; i < 8; i++) {
        C2DArray* parsed = LoadOursTable(reinterpret_cast<C2DArray*>(parseStorage + i * sizeof(C2DArray)),
            tables.texts[i]);
        tables.data[i] = TableDataOf(*parsed);
    }
    return tables;
}

void GetMaxMemorizableSpellsCase(CaseContext& ctx)
{
    InitSpriteVtable();
    OurGlobalsReset reset;
    const SpellTables tables = BuildSpellTables();

    uint8_t* originalChitin = nullptr;
    uint8_t* originalGame = nullptr;
    uint8_t* originalScreen = nullptr;
    uint8_t* originalSprite = nullptr;
    uint8_t* originalType = nullptr;
    ctx.SetInputs("building the original's tables and blocks");
    ctx.CallOriginal([&] {
        originalChitin = OriginalBlock(0x2000);
        originalGame = OriginalBlock(kGameSize);
        originalScreen = OriginalBlock(kScreenSize);
        originalSprite = OriginalBlock(kSpriteSize);
        originalType = OriginalBlock(0x100);
        Put<uint32_t>(originalChitin, kObjectGameOffset, Ptr32(originalGame));
        SetOriginalPointer(kBaldurChitin, originalChitin);
        SetOriginalPointer(kChitin, originalChitin);
        for (int i = 0; i < 8; i++) {
            FillOriginalTable(originalGame + kTableOffsets[i], tables.data[i]);
        }
        Put<uint32_t>(originalSprite, 0, Ptr32(g_spriteVtable));
    });

    std::vector<uint8_t> ourChitinStorage(sizeof(CBaldurChitin), 0);
    std::vector<uint8_t> ourGameStorage(sizeof(CInfGame), 0);
    std::vector<uint8_t> ourScreenStorage(kScreenSize, 0);
    std::vector<uint8_t> ourSpriteStorage(kSpriteSize, 0);
    std::vector<uint8_t> ourTypeStorage(0x100, 0);
    auto* ourChitin = reinterpret_cast<CBaldurChitin*>(ourChitinStorage.data());
    auto* ourGame = reinterpret_cast<CInfGame*>(ourGameStorage.data());
    auto* ourScreen = reinterpret_cast<CScreenSpellbook*>(ourScreenStorage.data());
    auto* ourSprite = reinterpret_cast<CGameSprite*>(ourSpriteStorage.data());
    auto* ourType = reinterpret_cast<CAIObjectType*>(ourTypeStorage.data());
    ourChitin->m_pObjectGame = ourGame;
    g_pBaldurChitin = ourChitin;
    g_pChitin = reinterpret_cast<CChitin*>(ourChitin);

    C2DArray* ourTables[8] = {
        reinterpret_cast<C2DArray*>(ourGameStorage.data() + kMaxSpellsBard),
        reinterpret_cast<C2DArray*>(ourGameStorage.data() + kMaxSpellsCleric),
        reinterpret_cast<C2DArray*>(ourGameStorage.data() + kMaxSpellsDruid),
        reinterpret_cast<C2DArray*>(ourGameStorage.data() + kMaxSpellsPaladin),
        reinterpret_cast<C2DArray*>(ourGameStorage.data() + kMaxSpellsRanger),
        reinterpret_cast<C2DArray*>(ourGameStorage.data() + kMaxSpellsSorcerer),
        reinterpret_cast<C2DArray*>(ourGameStorage.data() + kMaxSpellsWizard),
        reinterpret_cast<C2DArray*>(ourGameStorage.data() + kMaxSpellsBonus),
    };
    for (int i = 0; i < 8; i++) {
        LoadOursTable(ourTables[i], tables.texts[i]);
    }
    Put<uint32_t>(ourSpriteStorage.data(), 0, Ptr32(g_spriteVtable));

    auto check = [&](uint32_t classMask, const uint8_t* classLevels, int16_t intScore, int16_t wisScore,
                     int16_t chrScore, DWORD specialization, DWORD classList[7], DWORD domainIndex,
                     BYTE classIndex, UINT spellLevel) {
        char label[220];
        std::snprintf(label, sizeof(label),
            "classMask 0x%X, classIndex %u, domain %u, spellLevel %u, spec 0x%X, INT %d WIS %d CHR %d",
            classMask, classIndex, domainIndex, spellLevel, specialization, intScore, wisScore, chrScore);
        ctx.SetInputs(label);

        g_currentAIType = originalType;
        Put<uint32_t>(originalType, kAIClassMaskOffset, classMask);
        Put<uint32_t>(originalType, 0, 0);
        Put<uint32_t>(originalSprite, kSpriteDerivedStatsOffset + kDerivedClassMaskOffset, classMask);
        std::memcpy(originalSprite + kSpriteDerivedStatsOffset + kDerivedClassLevelsOffset, classLevels, 11);
        Put<int16_t>(originalSprite, kSpriteDerivedStatsOffset + kDerivedIntOffset, intScore);
        Put<int16_t>(originalSprite, kSpriteDerivedStatsOffset + kDerivedWisOffset, wisScore);
        Put<int16_t>(originalSprite, kSpriteDerivedStatsOffset + kDerivedChrOffset, chrScore);
        Put<uint32_t>(originalSprite, kSpriteSpecializationOffset, specialization);
        Put<uint32_t>(originalScreen, kScreenSpellLevelOffset, spellLevel);
        originalScreen[kScreenClassIndexOffset] = classIndex;
        Put<uint32_t>(originalScreen, kScreenDomainIndexOffset, domainIndex);
        for (int i = 0; i < 7; i++) {
            Put<uint32_t>(originalScreen, kScreenClassListOffset + i * 4, classList[i]);
        }
        int32_t originalResult = 0;
        ctx.CallOriginal([&] {
            originalResult = reinterpret_cast<int32_t(__fastcall*)(void*, void*, void*)>(kGetMaxMemorizableSpells)(
                originalScreen, nullptr, originalSprite);
        });

        g_currentAIType = ourType;
        ourType->m_nClassMask = static_cast<int>(classMask);
        ourSprite->m_derivedStats.m_classMask = classMask;
        std::memcpy(ourSprite->m_derivedStats.m_nClassLevels, classLevels, 11);
        ourSprite->m_derivedStats.m_nINT = intScore;
        ourSprite->m_derivedStats.m_nWIS = wisScore;
        ourSprite->m_derivedStats.m_nCHR = chrScore;
        ourSprite->m_baseStats.m_specialization = specialization;
        ourScreen->m_nSpellLevel = spellLevel;
        ourScreen->m_nClassIndex = classIndex;
        ourScreen->field_1670 = static_cast<int>(domainIndex);
        for (int i = 0; i < 7; i++) {
            ourScreen->field_1654[i] = static_cast<int>(classList[i]);
        }
        const INT ourResult = ourScreen->GetMaxMemorizableSpells(ourSprite);

        ctx.CountInputs(1);
        oracle::Compare(ctx, originalResult, static_cast<int32_t>(ourResult));
    };

    const DWORD classes[7] = { CAIOBJECTTYPE_C_BARD, CAIOBJECTTYPE_C_CLERIC, CAIOBJECTTYPE_C_DRUID,
        CAIOBJECTTYPE_C_PALADIN, CAIOBJECTTYPE_C_RANGER, CAIOBJECTTYPE_C_SORCERER, CAIOBJECTTYPE_C_WIZARD };
    for (int classPos = 0; classPos < 7; classPos++) {
        const DWORD selectedClass = classes[classPos];
        DWORD classList[7] = { selectedClass, selectedClass, selectedClass, selectedClass, selectedClass,
            selectedClass, selectedClass };
        uint8_t levels[11] = {};
        if (selectedClass >= 1 && selectedClass <= 11) {
            levels[selectedClass - 1] = 5;
        }
        uint32_t mask = 1u << (selectedClass - 1);
        for (BYTE classIndex = 0; classIndex < 7; classIndex++) {
            for (UINT spellLevel = 0; spellLevel <= 8; spellLevel += 2) {
                check(mask, levels, 18, 17, 19, 0, classList, 7, classIndex, spellLevel);
            }
        }
        for (UINT spellLevel = 0; spellLevel <= 8; spellLevel++) {
            check(mask, levels, 18, 17, 19, 0, classList, 7, static_cast<BYTE>(classPos), spellLevel);
        }
        for (int spec : { 0, static_cast<int>(SPECMASK_WIZARD_UNIVERSAL), static_cast<int>(SPECMASK_WIZARD_EVOKER) }) {
            check(mask, levels, 18, 17, 19, static_cast<DWORD>(spec), classList, 7, static_cast<BYTE>(classPos), 2);
        }
    }

    // Domain tab: field_1670 == m_nClassIndex takes the cleric class and caps
    // any positive count at one. Set the tab's own entry to a different class
    // so using the wrong table would show.
    {
        DWORD classList[7] = { CAIOBJECTTYPE_C_WIZARD, CAIOBJECTTYPE_C_WIZARD, CAIOBJECTTYPE_C_WIZARD,
            CAIOBJECTTYPE_C_WIZARD, CAIOBJECTTYPE_C_WIZARD, CAIOBJECTTYPE_C_WIZARD, CAIOBJECTTYPE_C_WIZARD };
        uint8_t levels[11] = {};
        levels[CAIOBJECTTYPE_C_CLERIC - 1] = 9;
        levels[CAIOBJECTTYPE_C_WIZARD - 1] = 3;
        for (UINT spellLevel = 0; spellLevel <= 8; spellLevel++) {
            check(0x7FFu, levels, 18, 17, 19, 0, classList, 2, 2, spellLevel);
            check(0x7FFu, levels, 18, 17, 19, 0, classList, 0, 2, spellLevel);
            check(0x7FFu, levels, 18, 17, 19, 0, classList, 2, 0, spellLevel);
        }
    }

    // Missing class bit: GetMaxKnownSpells answers 0 and the domain cap stays
    // zero.
    {
        DWORD classList[7] = { CAIOBJECTTYPE_C_CLERIC, CAIOBJECTTYPE_C_CLERIC, CAIOBJECTTYPE_C_CLERIC,
            CAIOBJECTTYPE_C_CLERIC, CAIOBJECTTYPE_C_CLERIC, CAIOBJECTTYPE_C_CLERIC, CAIOBJECTTYPE_C_CLERIC };
        uint8_t levels[11] = {};
        check(0, levels, 18, 17, 19, 0, classList, 7, 0, 0);
        check(0, levels, 18, 17, 19, 0, classList, 0, 0, 4);
    }

    // Ability scores across the bonus table rows, and class levels 0..40.
    {
        DWORD classList[7] = { CAIOBJECTTYPE_C_CLERIC, CAIOBJECTTYPE_C_CLERIC, CAIOBJECTTYPE_C_CLERIC,
            CAIOBJECTTYPE_C_CLERIC, CAIOBJECTTYPE_C_CLERIC, CAIOBJECTTYPE_C_CLERIC, CAIOBJECTTYPE_C_CLERIC };
        uint8_t levels[11] = {};
        for (int level = 0; level <= 40; level++) {
            levels[CAIOBJECTTYPE_C_CLERIC - 1] = static_cast<uint8_t>(level);
            check(1u << (CAIOBJECTTYPE_C_CLERIC - 1), levels, 10, static_cast<int16_t>(level + 1), 12, 0, classList,
                7, 0, static_cast<UINT>(level % 9));
        }
        levels[CAIOBJECTTYPE_C_CLERIC - 1] = 6;
        for (int ability : { 0, 1, 10, 18, 20, 30, 40 }) {
            check(1u << (CAIOBJECTTYPE_C_CLERIC - 1), levels, static_cast<int16_t>(ability), static_cast<int16_t>(ability), static_cast<int16_t>(ability), 0, classList, 7, 0, 1);
        }
    }
}

// ---------------------------------------------------------------------------
// 0x66C380 CScreenSpellbook::CheckMultiPlayerViewable

struct ViewableInput {
    const char* name;
    uint32_t serviceProvider;
    uint32_t localPlayer;
    uint32_t remotePlayer;
    bool sessionOpen;
    bool sessionHosting;
    bool leaderPermission;
    uint32_t spriteState;
    uint16_t portraits;
};

const ViewableInput kViewableInputs[] = {
    { "no-service-provider", 0, 7, 9, false, false, false, 0, 1 },
    { "local-player", 2, 7, 7, false, false, false, 0, 1 },
    { "host", 2, 7, 9, true, true, false, 0, 1 },
    { "client-leader", 2, 7, 9, true, false, true, 0, 1 },
    { "client-no-leader", 2, 7, 9, true, false, false, 0, 1 },
    { "no-session", 2, 7, 9, false, false, false, 0, 1 },
    { "dead", 0, 7, 9, false, false, false, 0x800, 1 },
    { "no-party", 2, 7, 9, true, false, false, 0, 0 },
};

void CheckMultiPlayerViewableCase(CaseContext& ctx)
{
    OurGlobalsReset reset;
    for (const ViewableInput& in : kViewableInputs) {
        ctx.SetInputs(in.name);

        int32_t originalViewable = 0;
        ctx.CallOriginal([&] {
            uint8_t* chitin = OriginalBlock(0x2000);
            uint8_t* game = OriginalBlock(kGameSize);
            uint8_t* sprite = OriginalBlock(kSpriteSize);
            uint8_t* entries = OriginalBlock(kEntrySize);
            uint8_t* screen = OriginalBlock(kScreenSize);
            Put<uint32_t>(chitin, kObjectGameOffset, Ptr32(game));
            Put<uint32_t>(chitin, kNetworkProviderOffset, in.serviceProvider);
            Put<uint32_t>(chitin, kNetworkLocalPlayerOffset, in.localPlayer);
            Put<uint8_t>(chitin, kNetworkSessionOpenOffset, in.sessionOpen ? 1 : 0);
            Put<uint8_t>(chitin, kNetworkHostingOffset, in.sessionHosting ? 1 : 0);
            SetOriginalPointer(kBaldurChitin, chitin);
            SetOriginalPointer(kChitin, chitin);

            Put<uint32_t>(game, kGameObjectArrayOffset + kArrayPointerOffset, Ptr32(entries));
            Put<int16_t>(game, kGameObjectArrayOffset + kArraySizeOffset, 1);
            Put<int16_t>(game, kGameObjectArrayOffset + kArrayMaxIndexOffset, 0);
            Put<int16_t>(game, kGameObjectArrayOffset + kArrayNextIdOffset, 2);
            Put<int16_t>(game, kGameCharacterPortraitsOffset, 1);
            Put<int16_t>(game, kGameNumCharactersOffset, static_cast<int16_t>(in.portraits));
            Put<uint8_t>(game, kGamePermissionsOffset + CGamePermission::LEADER, in.leaderPermission ? 1 : 0);
            Put<int16_t>(entries, kEntryIdOffset, 1);
            Put<uint32_t>(entries, kEntryObjectOffset, Ptr32(sprite));
            Put<uint32_t>(sprite, kSpriteRemotePlayerIdOffset, in.remotePlayer);
            Put<uint32_t>(sprite, kSpriteDerivedStatsOffset, in.spriteState);
            Put<int32_t>(screen, kScreenSelectedCharacterOffset, 0);
            Put<uint32_t>(screen, kScreenViewableOffset, 0);
            reinterpret_cast<void(__fastcall*)(void*, void*)>(kCheckViewable)(screen, nullptr);
            originalViewable = static_cast<int32_t>(Get<uint32_t>(screen, kScreenViewableOffset));
        });

        std::vector<uint8_t> chitinStorage(sizeof(CBaldurChitin), 0);
        std::vector<uint8_t> gameStorage(sizeof(CInfGame), 0);
        std::vector<uint8_t> screenStorage(kScreenSize, 0);
        std::vector<uint8_t> spriteStorage(kSpriteSize, 0);
        auto* chitin = reinterpret_cast<CBaldurChitin*>(chitinStorage.data());
        auto* game = reinterpret_cast<CInfGame*>(gameStorage.data());
        auto* screen = reinterpret_cast<CScreenSpellbook*>(screenStorage.data());
        auto* sprite = reinterpret_cast<CGameSprite*>(spriteStorage.data());
        auto* entries = new CGameObjectArrayEntry[1];
        chitin->m_pObjectGame = game;
        chitin->cNetwork.m_nServiceProvider = static_cast<INT>(in.serviceProvider);
        chitin->cNetwork.m_idLocalPlayer = in.localPlayer;
        chitin->cNetwork.m_bConnectionEstablished = in.sessionOpen ? TRUE : FALSE;
        chitin->cNetwork.m_bIsHost = in.sessionHosting ? TRUE : FALSE;
        g_pBaldurChitin = chitin;
        g_pChitin = reinterpret_cast<CChitin*>(chitin);
        game->m_cObjectArray.m_pArray = entries;
        game->m_cObjectArray.m_nArraySize = 1;
        game->m_cObjectArray.m_nMaxArrayIndex = 0;
        game->m_cObjectArray.m_nNextObjectId = 2;
        game->m_characterPortraits[0] = 1;
        game->m_nCharacters = static_cast<SHORT>(in.portraits);
        game->m_singlePlayerPermissions.m_bPermissions[CGamePermission::LEADER] = in.leaderPermission ? 1 : 0;
        entries[0].m_objectId = 1;
        entries[0].m_objectPtr = reinterpret_cast<CGameObject*>(sprite);
        sprite->m_remotePlayerID = in.remotePlayer;
        sprite->m_derivedStats.m_generalState = in.spriteState;
        Put<int32_t>(screenStorage.data(), kScreenSelectedCharacterOffset, 0);
        screen->m_bMultiPlayerViewable = FALSE;
        screen->CheckMultiPlayerViewable();
        const int32_t ourViewable = screen->m_bMultiPlayerViewable ? 1 : 0;

        ctx.CountInputs(1);
        oracle::Compare(ctx, originalViewable, ourViewable);
    }
}

} // namespace

ORACLE_CASE("spellbook/set_spell_level", SetSpellLevelCase);
ORACLE_CASE("spellbook/get_max_memorizable_spells", GetMaxMemorizableSpellsCase);
ORACLE_CASE("spellbook/check_multi_player_viewable", CheckMultiPlayerViewableCase);

// The rule tables' lookups, the original's against ours.
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// CRuleTables::GetMaxDruidShapeshifts (0x543770), __thiscall
// `ret 8`: GetMaxDruidShapeshifts(CCreatureFileHeader& bstats, INT nLevel).
// It reads bstats.m_druidLevel (a byte at +0x86), and for a druid fetches
// MxDrdShp.2DA at CPoint(nLevel - 1, 0), atol's the cell and adds
// bstats.m_featExtraShapeshifting (a byte at +0x1E6) when the cell is
// nonzero. The runner's data has no MxDrdShp.2DA, so both sides get the
// same synthesized three-by-three table (default 99) loaded through ours'
// LoadText seam on ours' side and filled byte-for-byte into the original's
// C2DArray layout (array at +0x18, default at +0x1C, sizes at +0x20/+0x22)
// on the original's. The original reads row nLevel - 1, column 0
// (m_pArray[sizeX * (nLevel - 1)], the row bound against m_nSizeY); ours
// passes CPoint(0, nLevel - 1) to GetAt(CPoint), which reads that same cell
// (m_pArray[sizeX * (nLevel - 1)] with x = 0, y = nLevel - 1), so both sides
// agree at every level and the case is green. (Before commit df03cac2 ours
// passed CPoint(nLevel - 1, 0) and read cells 0/1/2 along the top row instead
// of 0/10/20 down column 0; that was the mismatch the old note recorded.)
//
// The five table-read rows below compare a CRuleTables member table the
// original filled by hand in its C2DArray layout (0x24 bytes: labels at
// +0x10/+0x14, cells +0x18, default +0x1C, sizes +0x20/+0x22) with ours
// parsed from the same synthesized 2DA text through C2DArray::LoadText:
//
// - 0x544BF0 GetStartingReputation, __thiscall `ret 4`, returns the low byte
//   of atol(REPSTART[VALUE][alignment]) through C2DArray::GetAt(label, label)
//   (the column is the global CString "VALUE" at 0x8DF2C0, the row the
//   alignment string from GetAlignmentString 0x541C20). Only the nine valid
//   alignment codes are swept: anything else UTIL_ASSERTs on both sides.
// - 0x5457F0 GetSoundReverbMix, __thiscall `ret 8`, returns (float)atof(
//   SOUNDCHANNEL[2][channel]) times (float)atof(REVERB[4][reverb]). The x87
//   leaves the exact float product in st0, so the callee pointer returns
//   float (the caller stores dword-sized) and the case compares its bit
//   pattern.
// - 0x545890 GetSoundEnvironment, __thiscall `ret 8`, wraps nReverb by
//   REVERB's row count (m_nSizeY at 0xE06) and fills three floats from
//   columns 1..3, then looks the column-0 name up in the EAX list. The list
//   is left empty, so CAIIdList::Find (0x40A790) returns NULL and
//   dwEnvironment is not written; the case pins that and the rounding of the
//   three floats as bit patterns after poisoning the preset on both sides.
// - 0x545D80 GetSkillId, __thiscall `ret 4`, reads SKILLS[0][index] and
//   returns its number, or m_default when the column or the row is out of
//   range. The exe parses into its index argument (0x545DB6), so a cell that
//   does not parse returns the index; the ids/indices swept include 0-7, 42,
//   99 and 0xFFFFFFFF/0xFFFFFFFE, and the tables include non-numeric cells
//   and a non-numeric default.
// - 0x545DD0 GetSkillDescription, __thiscall `ret 4`, walks the SKILLS rows
//   (id in column 0, the strref in column 2) and returns the first row's
//   column-2 number, or -1. Ids, duplicate ids, a missing id, a missing
//   description column (falls back to m_default), sign/junk cells, an empty
//   table and a zero-column table are swept, and three malformed-input
//   probes pin the exe's argument reuse (0x545E1B/0x545E7C): an empty table
//   with a nonzero default, a non-numeric id cell in row 0, and a matched row
//   whose description is not a number. The parse target is the id argument,
//   so a failed parse leaves the sought id (or the last parsed row id) in
//   place; ours parses into its id argument too (0x545E1B/0x545E7C).
//
// 0x5468B0 (CInfGame_CheckUseMagicDevice) stays pending: it walks the
// sprite's item slots through CGameSprite and CItem resrefs, which a case
// cannot set up.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CGameSprite.h"
#include "CRuleTables.h"
#include "FileFormat.h"
#include "msvc_rand.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/cases/oracle_hooks.h"
#include "oracle/runner/compare.h"
#include "oracle/runner/generators.h"
#include "oracle/runner/registry.h"
#include "vanilla_config.h"

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <initializer_list>
#include <memory>
#include <new>
#include <stdexcept>
#include <string>
#include <vector>

// 0x5466F0 RuleTables_GetTrackingString5466F0 is exposed (no longer
// file-static) so this oracle case can call our port directly beside the
// original's __thiscall body at 0x5466F0.
STRREF RuleTables_GetTrackingString5466F0(
    const CRuleTables& ruleTables, CGameSprite* pSprite, CString& sAreaName);

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;
using OriginalCStringFn = void(__fastcall*)(void* self, void* edx, const char* text);
constexpr uintptr_t kOriginalCString = 0x7FCC88;

using MaxShiftsFn = int32_t(__fastcall*)(const void* self, void* edx, const void* bstats, int32_t nLevel);
constexpr uintptr_t kMaxShifts = 0x543770;

// The synthesized MxDrdShp.2DA: three columns, three rows, default 99. The
// trailing newline ends the row walk.
const char* const kSynth2da = "2DA V1.0\n"
                              "99\n"
                              " COL_A COL_B COL_C\n"
                              "ROW_A 0 1 2\n"
                              "ROW_B 10 11 12\n"
                              "ROW_C 20 21 22\n";

const char* const kCellText[9] = { "0", "1", "2", "10", "11", "12", "20", "21", "22" };

// The original's CRuleTables with the same table laid out by hand; only
// what 0x543770 touches is filled (it never reads the label arrays).
uint8_t* BuildOriginalRules()
{
    auto* rules = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(0x598 + 0x24));
    std::memset(rules, 0, 0x598 + 0x24);
    auto* cells = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(9 * 4));
    std::memset(cells, 0, 9 * 4);
    for (int i = 0; i < 9; ++i) {
        reinterpret_cast<OriginalCStringFn>(kOriginalCString)(cells + i * 4, nullptr, kCellText[i]);
    }
    uint8_t* table = rules + 0x598;
    const uint32_t cellsAddress = reinterpret_cast<uint32_t>(cells);
    std::memcpy(table + 0x18, &cellsAddress, 4); // m_pArray
    reinterpret_cast<OriginalCStringFn>(kOriginalCString)(table + 0x1C, nullptr, "99"); // m_default
    const int16_t sizeX = 3;
    const int16_t sizeY = 3;
    std::memcpy(table + 0x20, &sizeX, 2); // m_nSizeX
    std::memcpy(table + 0x22, &sizeY, 2); // m_nSizeY
    return rules;
}

void CheckMaxShifts(CaseContext& ctx, CRuleTables* rules, CCreatureFileHeader* oursHeader,
    uint8_t* originalRules, uint8_t* originalHeader, uint8_t druid, uint8_t feat, int32_t level)
{
    ctx.SetInputs("druid level " + std::to_string(druid)
        + ", extra shapeshifts " + std::to_string(feat)
        + ", class level " + std::to_string(level));

    oursHeader->m_druidLevel = druid;
    oursHeader->m_featExtraShapeshifting = feat;
    const INT oursResult = rules->GetMaxDruidShapeshifts(*oursHeader, level);

    int32_t originalResult = 0;
    ctx.CallOriginal([&] {
        originalHeader[0x86] = druid;
        originalHeader[0x1E6] = feat;
        originalResult = reinterpret_cast<MaxShiftsFn>(kMaxShifts)(originalRules, nullptr, originalHeader, level);
    });

    ctx.CountInputs(1);
    oracle::Compare(ctx, originalResult, static_cast<int32_t>(oursResult));
}

// GetMaxDruidShapeshifts over the level domain with and without the bonus
// feat, plus a non-druid and the out-of-range levels.
void RuleTablesDruidShifts(CaseContext& ctx)
{
    auto* rules = reinterpret_cast<CRuleTables*>(::operator new(sizeof(CRuleTables)));
    std::memset(rules, 0, sizeof(CRuleTables));
    // Through the member: ours' compiled offset is whatever it is, and the
    // original's +0x598 belongs to the original block above.
    auto* table = new (&rules->m_tMaxDruidShapeshifts) C2DArray();
    table->LoadText(kSynth2da);

    auto* header = reinterpret_cast<CCreatureFileHeader*>(::operator new(sizeof(CCreatureFileHeader)));
    std::memset(header, 0, sizeof(CCreatureFileHeader));

    uint8_t* originalRules = nullptr;
    uint8_t* originalHeader = nullptr;
    ctx.CallOriginal([&] {
        originalRules = BuildOriginalRules();
        originalHeader = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(0x200));
        std::memset(originalHeader, 0, 0x200);
    });

    for (const int32_t level : { 1, 2, 3, 4, 0, -1 }) {
        CheckMaxShifts(ctx, rules, header, originalRules, originalHeader, 1, 2, level);
    }
    CheckMaxShifts(ctx, rules, header, originalRules, originalHeader, 1, 0, 3);
    CheckMaxShifts(ctx, rules, header, originalRules, originalHeader, 0, 2, 2);
}

// ---------------------------------------------------------------------------
// The 2DA fixture shared by the four table-read rows below.
//
// The original parses 2DA text only inside C2DArray::Load (0x402B70), after
// its resource manager hands it the resource, so a case lays the cells out in
// the original's C2DArray by hand: ours parses a synthesized text with
// C2DArray::LoadText, the parse's plain data (labels, cells, default, sizes)
// is written into a zeroed 0x24-byte original C2DArray, and every string is
// built by the original's CString(LPCSTR) 0x7FCC88. Same shape as tables.cpp's
// file-local fixture; kept local here rather than refactored out of it.
// ---------------------------------------------------------------------------

// The original C2DArray: m_pNamesX at 0x10, m_pNamesY 0x14, m_pArray 0x18,
// m_default 0x1C, m_nSizeX 0x20, m_nSizeY 0x22; 0x24 bytes (CRuleTables'
// members are 0x24 apart).
constexpr size_t kC2DArraySize = 0x24;
// CInfGame::m_ruleTables runs from 0 to 0x1B58 (CInfGame.h).
constexpr size_t kRuleTablesSize = 0x1B58;

// The CRuleTables members the four rows read, at the original's offsets.
constexpr size_t kSkillsOffset = 0xD0; // m_tSkills
constexpr size_t kReputationStartOffset = 0xB80; // m_tReputationStart
constexpr size_t kSoundChannelOffset = 0xDC0; // m_tSoundChannel
constexpr size_t kReverbOffset = 0xDE4; // m_tReverb

struct TableData {
    std::vector<std::string> namesX; // column labels
    std::vector<std::string> namesY; // row labels
    std::vector<std::string> cells; // row by row
    std::string defaultValue;
    int sizeX = 0;
    int sizeY = 0;
};

// Our C2DArray's members, read directly so that a fixture never depends on a
// function under test. Pointers to protected members taken in a derived
// class apply to any C2DArray.
struct TableMembers : C2DArray {
    static const CString* NamesX(const C2DArray& t) { return t.*(&TableMembers::m_pNamesX); }
    static const CString* NamesY(const C2DArray& t) { return t.*(&TableMembers::m_pNamesY); }
    static const CString* Cells(const C2DArray& t) { return t.*(&TableMembers::m_pArray); }
    static const CString& Default(const C2DArray& t) { return t.*(&TableMembers::m_default); }
    static int SizeX(const C2DArray& t) { return t.*(&TableMembers::m_nSizeX); }
    static int SizeY(const C2DArray& t) { return t.*(&TableMembers::m_nSizeY); }
};

TableData DataOf(const C2DArray& table)
{
    TableData data;
    data.sizeX = TableMembers::SizeX(table);
    data.sizeY = TableMembers::SizeY(table);
    for (int x = 0; x < data.sizeX; ++x) {
        data.namesX.push_back(static_cast<const char*>(TableMembers::NamesX(table)[x]));
    }
    for (int y = 0; y < data.sizeY; ++y) {
        data.namesY.push_back(static_cast<const char*>(TableMembers::NamesY(table)[y]));
    }
    for (int i = 0; i < data.sizeX * data.sizeY; ++i) {
        data.cells.push_back(static_cast<const char*>(TableMembers::Cells(table)[i]));
    }
    data.defaultValue = static_cast<const char*>(TableMembers::Default(table));
    return data;
}

// new CString[n] as the original lays it out: the count, then n strings.
uint32_t OriginalStringArray(const std::vector<std::string>& texts)
{
    auto* block = static_cast<uint32_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(4 + 4 * texts.size()));
    block[0] = static_cast<uint32_t>(texts.size());
    for (size_t i = 0; i < texts.size(); ++i) {
        reinterpret_cast<OriginalCStringFn>(kOriginalCString)(&block[1 + i], nullptr, texts[i].c_str());
    }
    return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(block + 1));
}

// Fills the original C2DArray at `at` (zeroed by the caller).
void FillOriginalTable(uint8_t* at, const TableData& data)
{
    const uint32_t namesX = OriginalStringArray(data.namesX);
    const uint32_t namesY = OriginalStringArray(data.namesY);
    const uint32_t cells = OriginalStringArray(data.cells);
    std::memcpy(at + 0x10, &namesX, 4);
    std::memcpy(at + 0x14, &namesY, 4);
    std::memcpy(at + 0x18, &cells, 4);
    reinterpret_cast<OriginalCStringFn>(kOriginalCString)(at + 0x1C, nullptr, data.defaultValue.c_str());
    const int16_t sizeX = static_cast<int16_t>(data.sizeX);
    const int16_t sizeY = static_cast<int16_t>(data.sizeY);
    std::memcpy(at + 0x20, &sizeX, 2);
    std::memcpy(at + 0x22, &sizeY, 2);
}

// A zeroed original CRuleTables block (0x1B58), the size of CInfGame's
// member, to be filled table by table.
uint8_t* NewOriginalRules()
{
    auto* rules = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(kRuleTablesSize));
    std::memset(rules, 0, kRuleTablesSize);
    return rules;
}

// One table of the original's block: the CRuleTables member offset and the
// data to lay out there.
struct OriginalTable {
    size_t offset;
    const TableData* data;
};

void FillOriginalRuleTables(uint8_t* rules, std::initializer_list<OriginalTable> tables)
{
    for (const OriginalTable& table : tables) {
        FillOriginalTable(rules + table.offset, *table.data);
    }
}

// Our CRuleTables, zeroed storage with only the members a case constructs.
// The storage is never freed: CRuleTables' destructor would destroy members
// that were never constructed.
struct OurRules {
    unsigned char* storage = nullptr;
    CRuleTables* rules = nullptr;

    OurRules()
    {
        storage = static_cast<unsigned char*>(::operator new(sizeof(CRuleTables)));
        std::memset(storage, 0, sizeof(CRuleTables));
        rules = reinterpret_cast<CRuleTables*>(storage);
    }
};

// Parses text into our table at `at` (zeroed storage) and returns it.
C2DArray* LoadOursTable(C2DArray* at, const char* text)
{
    auto* table = new (at) C2DArray();
    table->LoadText(CString(text));
    return table;
}

// The bits of a float, for comparing what the exe stores against what we do.
uint32_t FloatBits(float value)
{
    uint32_t bits = 0;
    std::memcpy(&bits, &value, sizeof(bits));
    return bits;
}

struct NamedTable {
    const char* name;
    const char* text;
};

// ---------------------------------------------------------------------------
// 0x544BF0 CRuleTables::GetStartingReputation
// ---------------------------------------------------------------------------

// __thiscall `ret 4`: this in ecx, the alignment byte pushed. The return is
// undefined1 (the exe ends `mov %bl,%al`), so the pointer returns BYTE.
using StartingReputationFn = uint8_t(__fastcall*)(const void* self, void* edx, uint32_t alignment);
constexpr uintptr_t kGetStartingReputation = 0x544BF0;

// The nine alignment codes GetAlignmentString accepts; every other byte
// asserts on both sides, so these nine are the whole domain.
const uint32_t kAlignments[9] = { 0x11, 0x12, 0x13, 0x21, 0x22, 0x23, 0x31, 0x32, 0x33 };

// REPSTART texts. The nine alignment rows are L_G..C_E; the lookup goes
// through GetAt(VALUE, alignmentString), so a missing row returns the default
// and a missing VALUE column returns the default for every row.
const NamedTable kReputationTables[] = {
    { "normal",
        "2DA V1.0\n"
        "0\n"
        " VALUE\n"
        "L_G 50\n"
        "L_N 40\n"
        "L_E 30\n"
        "N_G 20\n"
        "N_N 10\n"
        "N_E 5\n"
        "C_G 4\n"
        "C_N 2\n"
        "C_E 0\n" },
    // The caller takes the low byte of atol, so 256 wraps to 0 and -1/-2 to
    // 255/254.
    { "cell edges",
        "2DA V1.0\n"
        "0\n"
        " VALUE\n"
        "L_G 0\n"
        "L_N 255\n"
        "L_E 256\n"
        "N_G -1\n"
        "N_N 50\n"
        "N_E -2\n"
        "C_G -1\n"
        "C_N 255\n"
        "C_E 256\n" },
    { "missing rows, default 0",
        "2DA V1.0\n"
        "0\n"
        " VALUE\n"
        "L_G 11\n"
        "N_N 22\n"
        "C_E 33\n" },
    { "missing rows, default -1",
        "2DA V1.0\n"
        "-1\n"
        " VALUE\n"
        "L_G 11\n"
        "N_N 22\n"
        "C_E 33\n" },
    { "wrong column label",
        "2DA V1.0\n"
        "0\n"
        " VALUEX\n"
        "L_G 50\n"
        "L_N 40\n"
        "L_E 30\n"
        "N_G 20\n"
        "N_N 10\n"
        "N_E 5\n"
        "C_G 4\n"
        "C_N 2\n"
        "C_E 0\n" },
    { "extra columns",
        "2DA V1.0\n"
        "7\n"
        " VALUE JUNK\n"
        "L_G 50 9\n"
        "L_N 40 9\n"
        "L_E 30 9\n"
        "N_G 20 9\n"
        "N_N 10 9\n"
        "N_E 5 9\n"
        "C_G 4 9\n"
        "C_N 2 9\n"
        "C_E 0 9\n" },
    // Load uppercases the stored labels, so the lookup (upper case, from
    // GetAlignmentString) still matches.
    { "lower-case row labels",
        "2DA V1.0\n"
        "0\n"
        " VALUE\n"
        "l_g 50\n"
        "l_n 40\n"
        "l_e 30\n"
        "n_g 20\n"
        "n_n 10\n"
        "n_e 5\n"
        "c_g 4\n"
        "c_n 2\n"
        "c_e 0\n" },
};

// The original includes GetAlignmentString (0x541C20) and C2DArray::GetAt
// (0x403340), both run on the restored original .data; only the REPSTART
// table is hand-built.
void RuleTablesStartingReputation(CaseContext& ctx)
{
    for (const NamedTable& named : kReputationTables) {
        OurRules ours;
        C2DArray* oursTable = LoadOursTable(&ours.rules->m_tReputationStart, named.text);
        const TableData data = DataOf(*oursTable);

        uint8_t* original = nullptr;
        ctx.SetInputs(std::string("REPSTART ") + named.name + ": building the original's CRuleTables");
        ctx.CallOriginal([&] {
            original = NewOriginalRules();
            FillOriginalRuleTables(original, { { kReputationStartOffset, &data } });
        });

        for (const uint32_t alignment : kAlignments) {
            char code[8];
            std::snprintf(code, sizeof(code), "0x%02X", alignment);
            ctx.SetInputs(std::string("REPSTART ") + named.name + ": GetStartingReputation(" + code + ")");

            uint8_t originalResult = 0;
            ctx.CallOriginal([&] {
                originalResult = reinterpret_cast<StartingReputationFn>(kGetStartingReputation)(
                    original, nullptr, alignment);
            });
            const BYTE oursResult = ours.rules->GetStartingReputation(static_cast<BYTE>(alignment));
            ctx.CountInputs(1);
            oracle::Compare(ctx, originalResult, static_cast<uint8_t>(oursResult));
        }
    }
}

// ---------------------------------------------------------------------------
// 0x5457F0 CRuleTables::GetSoundReverbMix
// ---------------------------------------------------------------------------

// __thiscall `ret 8`: this in ecx, two ints pushed. The exe leaves the exact
// x87 float product in st0 and returns it, so the pointer returns float (the
// game's CSound caller stores a dword) and the case compares bit patterns.
using SoundReverbMixFn = float(__fastcall*)(const void* self, void* edx, int32_t channel, int32_t reverb);
constexpr uintptr_t kGetSoundReverbMix = 0x5457F0;

// SOUNDCHANNEL (3 columns, column 2 is the mix) and REVERB (5 columns,
// column 4 is the mix). The body reads m_pArray directly: the two bounds
// checks are `m_nSizeX < 3`/"row >= m_nSizeY"/negative for the channel and
// `m_nSizeX < 5`/... for the reverb, and the miss reads m_default.
const struct SoundReverbTables {
    const char* name;
    const char* channel;
    const char* reverb;
} kSoundReverbTables[] = {
    { "normal",
        "2DA V1.0\n"
        "1.0\n"
        " A B C\n"
        "R0 0 0 0\n"
        "R1 0 0 1.5\n"
        "R2 9 9 -2\n"
        "R3 9 9 2.5\n"
        "R4 9 9 0.5\n",
        "2DA V1.0\n"
        "0.25\n"
        " A B C D E\n"
        "R0 0 0 0 0 1\n"
        "R1 0 0 0 0 2\n"
        "R2 0 0 0 0 3\n"
        "R3 0 0 0 0 10\n" },
    // Fewer than 3 channel columns and fewer than 5 reverb columns: every
    // cell read is the default.
    { "short tables",
        "2DA V1.0\n"
        "1.5\n"
        " A B\n"
        "R0 9 9\n"
        "R1 9 9\n"
        "R2 9 9\n",
        "2DA V1.0\n"
        "0.5\n"
        " A B C D\n"
        "R0 9 9 9 9\n"
        "R1 9 9 9 9\n"
        "R2 9 9 9 9\n" },
    // Rounding edges: 0.1 * 3, 3.4e38 * 10 (overflow to inf), 1e-40 * 1e-40
    // (underflow), a trailing-junk cell (atof stops at 'x') and a negative
    // factor.
    { "rounding",
        "2DA V1.0\n"
        "1.0\n"
        " A B C\n"
        "R0 0 0 0.1\n"
        "R1 0 0 3.4e38\n"
        "R2 0 0 1e-40\n"
        "R3 0 0 1.5x\n"
        "R4 0 0 -2\n",
        "2DA V1.0\n"
        "0.5\n"
        " A B C D E\n"
        "R0 0 0 0 0 3\n"
        "R1 0 0 0 0 10\n"
        "R2 0 0 0 0 1e-40\n"
        "R3 0 0 0 0 0.5\n"
        "R4 0 0 0 0 -1\n" },
};

// The index sweep: the two bounds checks' edges (negative, 0, last row, one
// past, two past) on both arguments.
void RuleTablesSoundReverbMix(CaseContext& ctx)
{
    for (const SoundReverbTables& named : kSoundReverbTables) {
        OurRules ours;
        C2DArray* oursChannel = LoadOursTable(&ours.rules->m_tSoundChannel, named.channel);
        C2DArray* oursReverb = LoadOursTable(&ours.rules->m_tReverb, named.reverb);
        const TableData channelData = DataOf(*oursChannel);
        const TableData reverbData = DataOf(*oursReverb);

        uint8_t* original = nullptr;
        ctx.SetInputs(std::string("sound ") + named.name + ": building the original's CRuleTables");
        ctx.CallOriginal([&] {
            original = NewOriginalRules();
            FillOriginalRuleTables(
                original, { { kSoundChannelOffset, &channelData }, { kReverbOffset, &reverbData } });
        });

        const int channelLast = channelData.sizeY - 1;
        const int reverbLast = reverbData.sizeY - 1;
        const int channels[5] = { -1, 0, channelLast, channelData.sizeY, channelData.sizeY + 2 };
        const int reverbs[5] = { -1, 0, reverbLast, reverbData.sizeY, 2 * reverbData.sizeY + 1 };
        for (const int channel : channels) {
            for (const int reverb : reverbs) {
                ctx.SetInputs(std::string("sound ") + named.name + ": GetSoundReverbMix(" + std::to_string(channel)
                    + ", " + std::to_string(reverb) + ")");

                float originalResult = 0.0f;
                ctx.CallOriginal([&] {
                    originalResult = reinterpret_cast<SoundReverbMixFn>(kGetSoundReverbMix)(
                        original, nullptr, channel, reverb);
                });
                const float oursResult = ours.rules->GetSoundReverbMix(channel, reverb);
                ctx.CountInputs(1);
                oracle::Compare(ctx, FloatBits(originalResult), FloatBits(oursResult));
            }
        }
    }
}

// ---------------------------------------------------------------------------
// 0x545890 CRuleTables::GetSoundEnvironment
// ---------------------------------------------------------------------------

// __thiscall `ret 8`: this in ecx, the EAXPRESET reference and nReverb pushed.
// Returns the preset index (nReverb % REVERB.m_nSizeY) in eax.
using SoundEnvironmentFn = int32_t(__fastcall*)(const void* self, void* edx, void* preset, int32_t reverb);
constexpr uintptr_t kGetSoundEnvironment = 0x545890;

// REVERB texts: column 0 is the environment name, columns 1..3 are volume,
// decay time and damping (atof each, then stored as float); the index wraps by
// m_nSizeY. Column-count variants below make the missing columns read
// m_default, as the bounds checks do.
const NamedTable kSoundEnvironmentTables[] = {
    { "five columns",
        "2DA V1.0\n"
        "0.5\n"
        " ENV VOL DECAY DAMP EXTRA\n"
        "R0 cave 0.5 1.5 2.5 9\n"
        "R1 room 1 2 3 9\n"
        "R2 hall 2.5 3.5 4.5 9\n"
        "R3 none 0 0 0 9\n" },
    { "four columns",
        "2DA V1.0\n"
        "0.5\n"
        " ENV VOL DECAY DAMP\n"
        "R0 cave 0.5 1.5 2.5\n"
        "R1 room 1 2 3\n" },
    { "three columns",
        "2DA V1.0\n"
        "0.75\n"
        " ENV VOL DECAY\n"
        "R0 cave 0.5 1.5\n"
        "R1 room 1 2\n" },
    { "two columns",
        "2DA V1.0\n"
        "0.75\n"
        " ENV VOL\n"
        "R0 cave 0.5\n"
        "R1 room 1\n" },
    { "one column",
        "2DA V1.0\n"
        "0.75\n"
        " ENV\n"
        "R0 cave\n"
        "R1 room\n" },
    { "zero columns",
        "2DA V1.0\n"
        "0.75\n"
        "\n"
        "R0\n"
        "R1\n" },
    // Rows that stop early leave the remaining cells empty (atof -> 0).
    { "empty cells",
        "2DA V1.0\n"
        "0.75\n"
        " ENV VOL DECAY DAMP\n"
        "R0 cave\n"
        "R1 room 1\n" },
};

// The preset is poisoned on both sides before the call; dwEnvironment is only
// written when the EAX list lookup finds the name, and the list at +0xE08 is
// left zeroed (CAIIdList::Find reads the list head at +0x1C = 0 and returns
// NULL), so the case pins that it stays untouched.
void RuleTablesSoundEnvironment(CaseContext& ctx)
{
    for (const NamedTable& named : kSoundEnvironmentTables) {
        OurRules ours;
        C2DArray* oursReverb = LoadOursTable(&ours.rules->m_tReverb, named.text);
        new (&ours.rules->m_lEAXEnvironment) CAIIdList();
        const TableData reverbData = DataOf(*oursReverb);

        uint8_t* original = nullptr;
        ctx.SetInputs(std::string("environment ") + named.name + ": building the original's CRuleTables");
        ctx.CallOriginal([&] {
            original = NewOriginalRules();
            FillOriginalRuleTables(original, { { kReverbOffset, &reverbData } });
        });

        const int last = reverbData.sizeY - 1;
        const int reverbs[8] = { 0, 1, last, reverbData.sizeY, reverbData.sizeY + 2, -1, -7,
            reverbData.sizeY * 3 + 1 };
        for (const int reverb : reverbs) {
            const std::string base
                = std::string("environment ") + named.name + ": GetSoundEnvironment(" + std::to_string(reverb) + ")";

            EAXPRESET originalPreset;
            EAXPRESET oursPreset;
            std::memset(&originalPreset, 0xCD, sizeof(originalPreset));
            std::memset(&oursPreset, 0xCD, sizeof(oursPreset));

            int32_t originalResult = 0;
            ctx.SetInputs(base + " building the presets");
            ctx.CallOriginal([&] {
                originalResult = reinterpret_cast<SoundEnvironmentFn>(kGetSoundEnvironment)(
                    original, nullptr, &originalPreset, reverb);
            });
            const int oursResult = ours.rules->GetSoundEnvironment(oursPreset, reverb);
            ctx.CountInputs(1);

            ctx.SetInputs(base + " return");
            oracle::Compare(ctx, originalResult, static_cast<int32_t>(oursResult));
            ctx.SetInputs(base + " dwEnvironment");
            oracle::Compare(ctx, static_cast<uint32_t>(originalPreset.dwEnvironment),
                static_cast<uint32_t>(oursPreset.dwEnvironment));
            ctx.SetInputs(base + " fVolume");
            oracle::Compare(ctx, FloatBits(originalPreset.fVolume), FloatBits(oursPreset.fVolume));
            ctx.SetInputs(base + " fDecayTime");
            oracle::Compare(ctx, FloatBits(originalPreset.fDecayTime), FloatBits(oursPreset.fDecayTime));
            ctx.SetInputs(base + " fDaming");
            oracle::Compare(ctx, FloatBits(originalPreset.fDaming), FloatBits(oursPreset.fDaming));
        }
    }
}

// ---------------------------------------------------------------------------
// 0x545D80 CRuleTables::GetSkillId (0x545DD0 GetSkillDescription)
// ---------------------------------------------------------------------------

// __thiscall `ret 4`: this in ecx, the id pushed. Returns the strref (DWORD).
using SkillDescriptionFn = uint32_t(__fastcall*)(const void* self, void* edx, uint32_t id);
constexpr uintptr_t kGetSkillDescription = 0x545DD0;

// __thiscall `ret 4`: this in ecx, the index pushed. Returns the parsed id.
using SkillIdFn = uint32_t(__fastcall*)(const void* self, void* edx, uint32_t index);
constexpr uintptr_t kGetSkillId = 0x545D80;

// SKILLS texts: column 0 is the id, column 2 the description strref; column 1
// (the name) is only there so column 2 exists. Both bodies read m_pArray
// through C2DArray::GetAt(CPoint), which bounds column 0 by m_nSizeX >= 1 and
// column 2 by m_nSizeX >= 3 and falls back to m_default when the row is out
// of range, so a narrow table returns m_default's number. Both also parse
// into their argument, whose old value survives a cell that does not parse:
// the probes at the end of the list pin that on the description.
const NamedTable kSkillTables[] = {
    { "normal",
        "2DA V1.0\n"
        "0\n"
        " ID NAME DESC\n"
        "K0 0 name0 100\n"
        "K1 1 name1 101\n"
        "K2 2 name2 102\n"
        "K3 7 name7 104\n" },
    // The first matching row wins: the second row's 5 and its nonzero strref
    // are never reached, so 5 yields -1.
    { "duplicates",
        "2DA V1.0\n"
        "0\n"
        " ID NAME DESC\n"
        "K0 5 name0 0\n"
        "K1 5 name1 205\n"
        "K2 6 name6 106\n" },
    // Fewer than 3 columns: the description column is missing and the default
    // is read instead.
    { "two columns, default 77",
        "2DA V1.0\n"
        "77\n"
        " ID NAME\n"
        "K0 0 name0\n"
        "K1 1 name1\n" },
    { "one column, default 0",
        "2DA V1.0\n"
        "0\n"
        " ID\n"
        "K0 4\n"
        "K1 5\n" },
    { "empty table",
        "2DA V1.0\n"
        "0\n" },
    // No columns but rows: every id read is the default, so only the default's
    // number can be found (and the description is then the same default).
    { "zero columns, default 7",
        "2DA V1.0\n"
        "7\n"
        "\n"
        "R0\n"
        "R1\n" },
    // sscanf's edges on cells that are still numbers: sign, leading zeros,
    // trailing junk, -0, negative ids and a description of 0 (-> -1).
    { "signs and junk",
        "2DA V1.0\n"
        "0\n"
        " ID NAME DESC\n"
        "K0 +5 name0 +42\n"
        "K1 007 name1 1234x\n"
        "K2 7x name2 -1\n"
        "K3 -0 name3 0\n"
        "K4 -1 name4 55\n" },
    // The three malformed-input probes that exposed the finding: the exe
    // parses into its id argument, so a failed parse keeps the old value.
    // - Empty table, nonzero default: the loop never runs and the guard
    //   `param_1 == iVar4` holds (the unparsed argument still equals the
    //   sought id), so every id reads the default's 77.
    { "empty table, default 77",
        "2DA V1.0\n"
        "77\n" },
    // - A non-numeric id cell in row 0: the failed parse leaves the sought id
    //   in the argument, the loop stops on row 0 and returns its description.
    { "non-numeric id cell in row 0",
        "2DA V1.0\n"
        "0\n"
        " ID NAME DESC\n"
        "K0 abc name0 42\n"
        "K1 1 name1 101\n" },
    // - A matched row whose description is not a number: the failed parse
    //   leaves the matched id in the argument, so the sought id comes back.
    { "non-numeric description on a match",
        "2DA V1.0\n"
        "0\n"
        " ID NAME DESC\n"
        "K0 5 name5 abc\n" },
};

// The ids looked up by GetSkillDescription and the indices passed to
// GetSkillId: present, absent, and the 32-bit values -1/-2 whose cells parse
// as "-1"/"-2".
const uint32_t kSkillIds[] = { 0, 1, 2, 3, 4, 5, 6, 7, 42, 99, 0xFFFFFFFFu, 0xFFFFFFFEu };

// SKILLS texts only the id reader needs: the probes above put the non-numeric
// cell in row 0, where a failed parse coincides with index 0, so these put one
// at index 1 and one in the default, where the exe returns the index and the
// pre-fix fresh local was uninitialized.
const NamedTable kSkillIdTables[] = {
    { "non-numeric cells",
        "2DA V1.0\n"
        "77\n"
        " ID NAME DESC\n"
        "K0 0 name0 100\n"
        "K1 abc name1 101\n"
        "K2 2 name2 102\n"
        "K3 - name3 103\n" },
    { "non-numeric default",
        "2DA V1.0\n"
        "xx\n"
        " ID NAME DESC\n"
        "K0 0 name0 100\n" },
};

void CheckSkillId(CaseContext& ctx, const NamedTable& named)
{
    OurRules ours;
    C2DArray* oursTable = LoadOursTable(&ours.rules->m_tSkills, named.text);
    const TableData data = DataOf(*oursTable);

    uint8_t* original = nullptr;
    ctx.SetInputs(std::string("skills ") + named.name + ": building the original's CRuleTables");
    ctx.CallOriginal([&] {
        original = NewOriginalRules();
        FillOriginalRuleTables(original, { { kSkillsOffset, &data } });
    });

    for (const uint32_t index : kSkillIds) {
        ctx.SetInputs(std::string("skills ") + named.name + ": GetSkillId("
            + std::to_string(index) + ")");

        uint32_t originalResult = 0;
        ctx.CallOriginal([&] {
            originalResult = reinterpret_cast<SkillIdFn>(kGetSkillId)(original, nullptr, index);
        });
        const DWORD oursResult = ours.rules->GetSkillId(static_cast<DWORD>(index));
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalResult, static_cast<uint32_t>(oursResult));
    }
}

void RuleTablesSkillId(CaseContext& ctx)
{
    for (const NamedTable& named : kSkillTables) {
        CheckSkillId(ctx, named);
    }
    for (const NamedTable& named : kSkillIdTables) {
        CheckSkillId(ctx, named);
    }
}

void RuleTablesSkillDescription(CaseContext& ctx)
{
    for (const NamedTable& named : kSkillTables) {
        OurRules ours;
        C2DArray* oursTable = LoadOursTable(&ours.rules->m_tSkills, named.text);
        const TableData data = DataOf(*oursTable);

        uint8_t* original = nullptr;
        ctx.SetInputs(std::string("skills ") + named.name + ": building the original's CRuleTables");
        ctx.CallOriginal([&] {
            original = NewOriginalRules();
            FillOriginalRuleTables(original, { { kSkillsOffset, &data } });
        });

        for (const uint32_t id : kSkillIds) {
            ctx.SetInputs(std::string("skills ") + named.name + ": GetSkillDescription("
                + std::to_string(id) + ")");

            uint32_t originalResult = 0;
            ctx.CallOriginal([&] {
                originalResult = reinterpret_cast<SkillDescriptionFn>(kGetSkillDescription)(
                    original, nullptr, id);
            });
            const DWORD oursResult = ours.rules->GetSkillDescription(static_cast<DWORD>(id));
            ctx.CountInputs(1);
            oracle::Compare(ctx, originalResult, static_cast<uint32_t>(oursResult));
        }
    }
}

// ---------------------------------------------------------------------------
// 0x5466F0 RuleTables_GetTrackingString5466F0
//
// __thiscall with the game (CRuleTables base, whose m_tTracking sits at
// +0x1300) in ecx and (sprite, CString& areaName) on the stack, ret 8.
// Reads the sprite's signed wilderness-lore byte at +0xA73; when > 0 it
// calls CGameSprite_GetSkillBase(15) (0x763E40, result dropped), looks up
// column 1 (Mod) for the difficulty / 5, draws one rand() % 20 + 1, calls
// CGameSprite::FeedBack(FEEDBACK_ROLL, roll + skill, difficulty / 5 + 10,
// skill, 40285, 0, 0) (0x7349A0) and returns column 0 (StrRef) when
// roll + skill reaches difficulty / 5 + 10, else 19534. Both engine methods
// are entry-patched to recording stubs on both sides so the sprite needs no
// game state. A column-label match ("StrRef"/"Mod") makes Find return with
// y == -1, the deterministic 19534 early exit (a truly missing area name is
// not driven: the original reads the uninitialized point it never set --
// the deviation noted in docs/evidence/5466F0.md; ours starts it at -1).
// ---------------------------------------------------------------------------

constexpr uintptr_t kTracking5466F0 = 0x5466F0;
constexpr uintptr_t kTrackingSkillBase = 0x763E40;
constexpr uintptr_t kTrackingFeedBack = 0x7349A0;
constexpr size_t kTrackingTableOffset = 0x1300;
constexpr size_t kTrackingSpriteSkillOffset = 0xA73;
constexpr size_t kTrackingSpriteSize = 0x8000;

using OriginalSrandFn = void(__cdecl*)(unsigned int);
using OriginalRandFn = int(__cdecl*)();

void OriginalSrand(unsigned int seed)
{
    reinterpret_cast<OriginalSrandFn>(static_cast<uintptr_t>(kVanillaSrand))(seed);
}

// The rand() after the call, compared so a wrong draw count shows.
int OriginalNextRand()
{
    return reinterpret_cast<OriginalRandFn>(static_cast<uintptr_t>(kVanillaRand))();
}

const char* const kTracking2da = "2DA V1.0\n"
                                 "19534\n"
                                 " StrRef Mod\n"
                                 "AR1000 27838 5\n"
                                 "AR2000 27743 50\n"
                                 "AR4001 29063 40\n"
                                 "AR5000 27758 0\n"
                                 "AR6000 -7 100\n"
                                 "AR7000 12345 25\n";

volatile int g_trackingProbeSink = 0;
volatile uintptr_t g_trackingExpectedSprite = 0;
std::vector<std::string> g_trackingLog;

void TrackingLog(const std::string& line)
{
    g_trackingLog.push_back(line);
}

std::string TrackingJoin()
{
    std::string out;
    for (const std::string& line : g_trackingLog) {
        if (!out.empty()) {
            out += " | ";
        }
        out += line;
    }
    return out;
}

__declspec(noinline) INT ProbeTrackingSkillBase(CGameSprite* self)
{
    const INT result = self->sub_763E40(CGAMESPRITE_SKILL_WILDERNESS_LORE);
    g_trackingProbeSink = result;
    return result;
}

__declspec(noinline) void ProbeTrackingFeedBack(CGameSprite* self)
{
    self->FeedBack(CGameSprite::FEEDBACK_ROLL, 1, 2, 3, 40285, 0, 0);
    g_trackingProbeSink = 1;
}

struct TrackingOurAddresses {
    uintptr_t skillBase;
    uintptr_t feedBack;
};

const TrackingOurAddresses& GetTrackingOurAddresses()
{
    static const TrackingOurAddresses addresses = [] {
        TrackingOurAddresses a {};
        a.skillBase = oracle_test::ResolveProbeCall(
            reinterpret_cast<const void*>(&ProbeTrackingSkillBase));
        a.feedBack = oracle_test::ResolveProbeCall(
            reinterpret_cast<const void*>(&ProbeTrackingFeedBack));
        if (a.skillBase == 0 || a.feedBack == 0) {
            throw std::runtime_error("rule_tables: could not resolve tracking hook addresses");
        }
        return a;
    }();
    return addresses;
}

INT __fastcall TrackingSkillBaseStub(void* self, void* edx, UINT skill)
{
    (void)edx;
    TrackingLog(std::string("skillBase self=")
        + (reinterpret_cast<uintptr_t>(self) == g_trackingExpectedSprite ? "ok" : "bad")
        + " skill=" + std::to_string(skill));
    return 0;
}

void __fastcall TrackingFeedBackStub(void* self, void* edx, WORD id, LONG a2, LONG a3, LONG a4,
    LONG a5, LONG a6, LONG a7)
{
    (void)edx;
    char line[192];
    std::snprintf(line, sizeof(line),
        "feedBack self=%s id=%u a2=%ld a3=%ld a4=%ld a5=%ld a6=%ld a7=%ld",
        reinterpret_cast<uintptr_t>(self) == g_trackingExpectedSprite ? "ok" : "bad",
        static_cast<unsigned>(id), a2, a3, a4, a5, a6, a7);
    TrackingLog(line);
}

using TrackingFn = uint32_t(__fastcall*)(const void* self, void* edx, const void* sprite,
    const void* areaNameCell);

struct TrackingCase {
    OurRules rules;
    uint8_t* originalRules = nullptr;
    uint8_t* originalSprite = nullptr;
    std::unique_ptr<unsigned char[]> oursSpriteStorage;
    CGameSprite* oursSprite = nullptr;
};

void CheckTracking(CaseContext& ctx, TrackingCase& fixture, const std::string& area, int skill,
    unsigned int seed)
{
    const std::string label = "area \"" + area + "\", skill " + std::to_string(skill)
        + ", srand(" + std::to_string(seed) + ")";
    fixture.originalSprite[kTrackingSpriteSkillOffset] = static_cast<uint8_t>(static_cast<int8_t>(skill));
    fixture.oursSprite->m_derivedStats.m_nSkills[CGAMESPRITE_SKILL_WILDERNESS_LORE]
        = static_cast<signed char>(skill);

    g_trackingLog.clear();
    g_trackingExpectedSprite = reinterpret_cast<uintptr_t>(fixture.originalSprite);
    uint32_t originalResult = 0;
    int originalNextRand = 0;
    ctx.SetInputs(label + ": original");
    ctx.CallOriginal([&] {
        uint32_t areaCell[4] = {};
        reinterpret_cast<OriginalCStringFn>(kOriginalCString)(
            areaCell, nullptr, area.c_str());
        OriginalSrand(seed);
        originalResult = reinterpret_cast<TrackingFn>(kTracking5466F0)(
            fixture.originalRules, nullptr, fixture.originalSprite, areaCell);
        originalNextRand = OriginalNextRand();
    });
    const std::string originalLog = TrackingJoin();

    g_trackingLog.clear();
    g_trackingExpectedSprite = reinterpret_cast<uintptr_t>(fixture.oursSprite);
    CString oursArea(area.c_str());
    iwd2r_srand(seed);
    const INT oursResult = RuleTables_GetTrackingString5466F0(
        *fixture.rules.rules, fixture.oursSprite, oursArea);
    const int oursNextRand = iwd2r_rand();
    const std::string oursLog = TrackingJoin();

    ctx.SetInputs(label);
    ctx.CountInputs(1);
    oracle::Compare(ctx, originalResult, static_cast<uint32_t>(oursResult));
    oracle::Compare(ctx, originalNextRand, oursNextRand);
    oracle::Compare(ctx, originalLog, oursLog);
}

void RuleTablesTracking(CaseContext& ctx)
{
    TrackingCase fixture;
    C2DArray* oursTable = LoadOursTable(&fixture.rules.rules->m_tTracking, kTracking2da);
    const TableData data = DataOf(*oursTable);

    ctx.SetInputs("building the original's tracking table and sprite");
    ctx.CallOriginal([&] {
        fixture.originalRules = NewOriginalRules();
        FillOriginalRuleTables(fixture.originalRules, { { kTrackingTableOffset, &data } });
        fixture.originalSprite = static_cast<uint8_t*>(
            reinterpret_cast<OriginalNewFn>(kOriginalNew)(kTrackingSpriteSize));
        std::memset(fixture.originalSprite, 0, kTrackingSpriteSize);
    });
    fixture.oursSpriteStorage.reset(new unsigned char[sizeof(CGameSprite)]());
    fixture.oursSprite = reinterpret_cast<CGameSprite*>(fixture.oursSpriteStorage.get());

    ctx.SetInputs("building the tracking hook patches");
    const TrackingOurAddresses& addresses = GetTrackingOurAddresses();
    oracle_test::EntryPatch origSkillBase(
        kTrackingSkillBase, reinterpret_cast<const void*>(&TrackingSkillBaseStub));
    oracle_test::EntryPatch origFeedBack(
        kTrackingFeedBack, reinterpret_cast<const void*>(&TrackingFeedBackStub));
    oracle_test::EntryPatch ourSkillBase(
        addresses.skillBase, reinterpret_cast<const void*>(&TrackingSkillBaseStub));
    oracle_test::EntryPatch ourFeedBack(
        addresses.feedBack, reinterpret_cast<const void*>(&TrackingFeedBackStub));

    const struct {
        const char* area;
        int skill;
    } combos[] = {
        { "AR1000", 0 },
        { "AR1000", -3 },
        { "AR1000", 1 },
        { "AR1000", 5 },
        { "AR1000", 10 },
        { "AR1000", 25 },
        { "AR2000", 1 },
        { "AR2000", 5 },
        { "AR2000", 12 },
        { "AR2000", 25 },
        { "AR4001", 1 },
        { "AR4001", 10 },
        { "AR5000", 1 },
        { "AR5000", 10 },
        { "AR6000", 25 },
        { "AR7000", 10 },
        { "ar1000", 5 },
        { "Mod", 10 },
        { "StrRef", 10 },
    };
    for (const auto& combo : combos) {
        for (unsigned int seed = 1; seed <= 12; ++seed) {
            CheckTracking(ctx, fixture, combo.area, combo.skill, seed);
        }
    }
}

} // namespace

ORACLE_CASE("rule_tables-543770", RuleTablesDruidShifts);
ORACLE_CASE("rule_tables-544BF0", RuleTablesStartingReputation);
ORACLE_CASE("rule_tables-5457F0", RuleTablesSoundReverbMix);
ORACLE_CASE("rule_tables-545890", RuleTablesSoundEnvironment);
ORACLE_CASE("rule_tables-545D80", RuleTablesSkillId);
ORACLE_CASE("rule_tables-545DD0", RuleTablesSkillDescription);
ORACLE_CASE("rule_tables-5466F0", RuleTablesTracking);
ORACLE_CASE_PENDING("rule_tables-5468B0", nullptr,
    "walks the sprite's item slots through CGameSprite and CItem resrefs, "
    "which a case cannot set up");

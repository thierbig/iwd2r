// Item resources and item names (CResItem, CItem, the random treasure
// tiers), the original's against ours.
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Fixtures. Original objects come from the original's constructors in leaked
// original memory (CResItem 0x401560, CItem 0x4E7840); ours from ours, leaked
// too (their destructors reach g_pChitin's resource manager). The item files
// are the game's, extracted from the vanilla copy by oracle.py run (TABLES)
// and read here from --tables. Engine blocks a function only reads are zeroed
// original blocks with only those members filled in.
//
// CResItem::Parse asserts on a bad header: CUtil::UtilAssert (0x780C00) calls
// g_pChitin->SuspendThreads (0x78EC20) and then the virtual
// g_pChitin->ShutDown (vtable + 0x9C) before it exits the process. To compare
// those paths both sides' g_pChitin point at a zeroed block (no threads to
// suspend) whose vtable is a table of ShutDownHook, which records the
// message and throws AssertCaught: the throw unwinds the original's frames
// through its own handlers (destroying its temporary CStrings) as it unwinds
// ours. The original's g_pChitin is .data, restored before every case; ours
// is put back when the case ends.
//
// Calling conventions (objdump of the vanilla exe): __thiscall, called here
// through __fastcall pointers whose edx argument is unused.
// The engine headers' anonymous unions (C4201) and packed members (C4121)
// are as the original lays them out; the runner's warning level does not
// hold them.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CDimmKeyTable.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CItem.h"
#include "CResItem.h"
#include "CRuleTables.h"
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
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iterator>
#include <new>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

// operator new (0x7FC95B): __cdecl, the size at [esp+4], plain ret.
using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;

// CResItem::CResItem (0x401560): this in ecx, plain ret. Calls CRes::CRes
// (0x77E250, which constructs its CCriticalSection) and zeroes 0x50-0x5C.
using ResItemCtorFn = void*(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kResItemCtor = 0x401560;
constexpr size_t kResItemSize = 0x60;
// CResItem::Parse(void* pData) (0x4016F0): `ret 4`, BOOL in eax. Stores
// pData at 0x58 before the checks; on "ITM V2.0" sets 0x54 (effects) and
// 0x50 (abilities) from the header's offsets at 0x6A and 0x64 and m_bParsed
// (0x5C). The assert paths read m_pDimmKeyTableEntry (0x10), whose CResRef
// is at 0.
using ParseFn = uint32_t(__fastcall*)(void* self, void* edx, const void* data);
constexpr uintptr_t kParse = 0x4016F0;
constexpr size_t kKeyTableEntryOffset = 0x10;
constexpr size_t kKeyTableEntrySize = 0x18;

// g_pChitin.
constexpr uintptr_t kChitin = 0x8CF6D8;
constexpr size_t kChitinSize = 0x2000;
constexpr size_t kVtableSlots = 64;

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

uint32_t Address(const void* p)
{
    return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(p));
}

std::vector<uint8_t> ReadGameFile(const CaseContext& ctx, const std::string& name)
{
    if (ctx.tables.empty()) {
        throw std::runtime_error("no --tables folder for " + name);
    }
    const std::string path = ctx.tables + "\\" + name;
    std::ifstream in(path, std::ios::binary);
    if (!in) {
        throw std::runtime_error("cannot read " + path + " (tools/oracle.py run extracts it)");
    }
    return std::vector<uint8_t>((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
}

std::string Quoted(const std::string& text)
{
    std::string out = "\"";
    for (unsigned char c : text) {
        if (c < 0x20 || c >= 0x7F) {
            char hex[8];
            std::snprintf(hex, sizeof(hex), "\\x%02X", c);
            out += hex;
        } else {
            out += static_cast<char>(c);
        }
    }
    return out + "\"";
}

std::string Hex(uint32_t value)
{
    char text[16];
    std::snprintf(text, sizeof(text), "0x%X", value);
    return text;
}

// What a ShutDown call through the hooked vtable saw.
struct AssertCaught {
    int line;
    std::string file;
    std::string text;
};

// Every slot of both fake vtables: CChitin::ShutDown(int nLineNumber, const
// char* szFileName, const char* text) is __thiscall, so ecx is this and the
// three arguments are on the stack as for a __fastcall with edx unused.
void __fastcall ShutDownHook(void* self, void* edx, int line, const char* file, const char* text)
{
    (void)self;
    (void)edx;
    throw AssertCaught { line, file ? file : "(null)", text ? text : "(null)" };
}

void* g_hookVtable[kVtableSlots];

void* HookVtable()
{
    for (void*& slot : g_hookVtable) {
        slot = reinterpret_cast<void*>(&ShutDownHook);
    }
    return g_hookVtable;
}

// Puts our g_pChitin back when the case ends.
struct ChitinRestore {
    CChitin* saved = g_pChitin;
    ~ChitinRestore() { g_pChitin = saved; }
};

// Points both sides' g_pChitin at a zeroed block whose vtable is the hook's.
// Ours is never freed.
void HookAsserts(CaseContext& ctx)
{
    void* vtable = HookVtable();
    ctx.SetInputs("hooking g_pChitin's ShutDown");
    ctx.CallOriginal([&] {
        uint8_t* chitin = OriginalBlock(kChitinSize);
        const uint32_t vptr = Address(vtable);
        std::memcpy(chitin, &vptr, 4);
        const uint32_t pointer = Address(chitin);
        std::memcpy(reinterpret_cast<void*>(kChitin), &pointer, 4);
    });
    auto* ours = static_cast<unsigned char*>(::operator new(sizeof(CChitin)));
    std::memset(ours, 0, sizeof(CChitin));
    std::memcpy(ours, &vtable, sizeof(vtable));
    g_pChitin = reinterpret_cast<CChitin*>(ours);
}

// ---------------------------------------------------------------------------
// CResItem::Parse (0x4016F0)

// The state Parse leaves, as text: the return, m_bParsed, the three pointers
// relative to `base`, the buffer of this call or, for Parse(NULL), of the
// call before (both sides parse the same buffers),
// and the assert's message if one was raised. The assert's line and file are
// not compared: the original passes its own source's (1356 or 1369,
// BalDataTypes.cpp), ours its own __LINE__ and __FILE__.
std::string ParseState(bool asserted, uint32_t result, uint32_t parsed, uint32_t header, uint32_t effects,
    uint32_t abilities, const uint8_t* base, const std::string& message)
{
    auto pointer = [&](uint32_t p) {
        if (p == 0) {
            return std::string("null");
        }
        return "data+" + Hex(p - Address(base));
    };
    std::string text = asserted ? "asserted " + Quoted(message) : "returned " + std::to_string(result);
    return text + ", m_bParsed " + std::to_string(parsed) + ", m_pHeader " + pointer(header) + ", m_pEffects "
        + pointer(effects) + ", m_pAbilities " + pointer(abilities);
}

struct ParsePair {
    uint8_t* original;
    CResItem* ours;
};

// Both sides' CResItem, from their constructors, with a key table entry
// naming `resRef` (eight bytes, NUL-padded) for the assert messages.
ParsePair MakeResItems(CaseContext& ctx, const std::string& resRef)
{
    uint8_t name[8] = {};
    std::memcpy(name, resRef.data(), resRef.size() < 8 ? resRef.size() : 8);
    ParsePair pair {};
    ctx.CallOriginal([&] {
        pair.original = OriginalBlock(kResItemSize);
        reinterpret_cast<ResItemCtorFn>(kResItemCtor)(pair.original, nullptr);
        uint8_t* entry = OriginalBlock(kKeyTableEntrySize);
        std::memcpy(entry, name, 8);
        const uint32_t pointer = Address(entry);
        std::memcpy(pair.original + kKeyTableEntryOffset, &pointer, 4);
    });
    pair.ours = new CResItem();
    auto* entry = static_cast<unsigned char*>(::operator new(sizeof(CDimmKeyTableEntry)));
    std::memset(entry, 0, sizeof(CDimmKeyTableEntry));
    std::memcpy(entry, name, 8); // CResRef's eight bytes are its first member
    pair.ours->m_pDimmKeyTableEntry = reinterpret_cast<CDimmKeyTableEntry*>(entry);
    return pair;
}

// One Parse on each side; data may be null, base is what pointers are shown
// relative to.
void CompareParse(CaseContext& ctx, const ParsePair& pair, const uint8_t* data, const uint8_t* base,
    const std::string& what)
{
    ctx.SetInputs(what);
    bool originalAsserted = false;
    uint32_t originalResult = 0;
    std::string originalMessage;
    ctx.CallOriginal([&] {
        try {
            originalResult = reinterpret_cast<ParseFn>(kParse)(pair.original, nullptr, data);
        } catch (const AssertCaught& caught) {
            originalAsserted = true;
            originalMessage = caught.text;
        }
    });
    uint32_t words[4];
    std::memcpy(words, pair.original + 0x50, sizeof(words));
    const std::string original = ParseState(originalAsserted, originalResult, words[3], words[2], words[1],
        words[0], base, originalMessage);

    bool oursAsserted = false;
    uint32_t oursResult = 0;
    std::string oursMessage;
    try {
        oursResult = static_cast<uint32_t>(pair.ours->Parse(const_cast<uint8_t*>(data)));
    } catch (const AssertCaught& caught) {
        oursAsserted = true;
        oursMessage = caught.text;
    }
    const std::string ours = ParseState(oursAsserted, oursResult, static_cast<uint32_t>(pair.ours->m_bParsed),
        Address(pair.ours->m_pHeader), Address(pair.ours->m_pEffects), Address(pair.ours->m_pAbilities), base,
        oursMessage);
    ctx.CountInputs(1);
    if (original != ours) {
        ctx.Fail(ctx.Inputs(), original, ours);
    }
}

// A buffer in leaked original memory: Parse keeps a pointer to it.
uint8_t* Leaked(CaseContext& ctx, const std::vector<uint8_t>& bytes)
{
    uint8_t* at = nullptr;
    ctx.CallOriginal([&] {
        at = OriginalBlock(bytes.size() ? bytes.size() : 1);
        std::memcpy(at, bytes.data(), bytes.size());
    });
    return at;
}

// The header Parse reads ends with the effects offset at 0x6A-0x6D; every
// buffer here is at least the 0x72-byte V2.0 header.
constexpr size_t kHeaderSize = 0x72;

// The game's items: a weapon, an armour, a scroll, a potion, an amulet, a
// gem and the item CItem's constructor special-cases.
const char* const kItems[] = { "00SWDL01", "00CHAN01", "00SCRL01", "00POTN01", "00AMUL01", "00GBGA01", "MISC07" };

// CResItem::Parse at 0x4016F0. Per item: on a fresh object Parse(NULL),
// Parse(item), Parse(NULL). Then, from the long sword's bytes: the item cut
// at every length from 0 to the header's end with the rest filled with 0xCD
// (Parse takes no size, so a short resource is read past its end; here the
// pattern stands for what follows), wrong signatures and versions (the
// byte-reversed constants an earlier port compared, lower case, V1.0, V1.1,
// V2.1, a CHR and a SPL header) and extreme offsets; each bad buffer on a
// fresh object (Parse(bad), Parse(NULL)) and after a good parse (Parse(item),
// Parse(bad), Parse(NULL): m_bParsed stays set while m_pHeader moves). The
// assert messages name the key table entry's resref, NUL-padded (MISC07)
// or full.
void ResItemParse(CaseContext& ctx)
{
    ChitinRestore restore;
    HookAsserts(ctx);

    std::vector<uint8_t> sword;
    for (const char* name : kItems) {
        std::vector<uint8_t> bytes = ReadGameFile(ctx, std::string(name) + ".ITM");
        if (bytes.size() < kHeaderSize) {
            throw std::runtime_error(std::string(name) + ".ITM is shorter than the item header");
        }
        if (sword.empty()) {
            sword = bytes;
        }
        const uint8_t* data = Leaked(ctx, bytes);
        ParsePair pair = MakeResItems(ctx, name);
        CompareParse(ctx, pair, nullptr, data, std::string(name) + ": fresh Parse(NULL)");
        CompareParse(ctx, pair, data, data, std::string(name) + ": Parse(" + name + ".ITM)");
        CompareParse(ctx, pair, data, data, std::string(name) + ": Parse(" + name + ".ITM) again");
        CompareParse(ctx, pair, nullptr, data, std::string(name) + ": Parse(NULL) after");
    }

    struct Bad {
        std::string what;
        std::vector<uint8_t> bytes;
    };
    std::vector<Bad> bad;
    for (size_t cut = 0; cut <= kHeaderSize; ++cut) {
        std::vector<uint8_t> bytes(sword.begin(), sword.begin() + static_cast<std::ptrdiff_t>(cut));
        bytes.resize(kHeaderSize, 0xCD);
        bad.push_back({ "00SWDL01.ITM cut at " + std::to_string(cut) + " bytes, 0xCD after", bytes });
    }
    const char* const signatures[] = { " MTI0.2V", "itm v2.0", "ITM v2.0", "itm V2.0", "ITM V1.0", "ITM V1.1",
        "ITM V2.1", "ITM V2.0", "ITMV2.0 ", "CHR V2.2", "SPL V2.0", "\0\0\0\0\0\0\0\0" };
    for (const char* signature : signatures) {
        std::vector<uint8_t> bytes = sword;
        std::memcpy(bytes.data(), signature, 8);
        bad.push_back({ "00SWDL01.ITM with the signature " + Quoted(std::string(signature, 8)), bytes });
    }
    const uint32_t offsets[] = { 0, 1, 0x72, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF };
    for (const uint32_t abilities : offsets) {
        for (const uint32_t effects : offsets) {
            std::vector<uint8_t> bytes = sword;
            std::memcpy(bytes.data() + 0x64, &abilities, 4);
            std::memcpy(bytes.data() + 0x6A, &effects, 4);
            bad.push_back({ "00SWDL01.ITM with ability offset " + Hex(abilities) + ", effects offset " + Hex(effects),
                bytes });
        }
    }

    const uint8_t* good = Leaked(ctx, sword);
    for (const Bad& b : bad) {
        const uint8_t* data = Leaked(ctx, b.bytes);
        for (const char* resRef : { "00SWDL01", "MISC07" }) {
            const std::string key = std::string(" (key ") + resRef + ")";
            ParsePair fresh = MakeResItems(ctx, resRef);
            CompareParse(ctx, fresh, data, data, "fresh: Parse(" + b.what + ")" + key);
            CompareParse(ctx, fresh, nullptr, data, "fresh: Parse(" + b.what + "), Parse(NULL)" + key);
            ParsePair parsed = MakeResItems(ctx, resRef);
            CompareParse(ctx, parsed, good, good, "Parse(00SWDL01.ITM)" + key);
            CompareParse(ctx, parsed, data, data, "Parse(00SWDL01.ITM), Parse(" + b.what + ")" + key);
            CompareParse(ctx, parsed, nullptr, data, "Parse(00SWDL01.ITM), Parse(" + b.what + "), Parse(NULL)" + key);
        }
    }
}

// ---------------------------------------------------------------------------
// CRuleTables::sub_5461E0 (0x5461E0)

// sub_5461E0(const CString& sResRef, const CString& sUpgrade): the CString
// comes back through the hidden pointer pushed first, `ret 0xc` at 0x54637F;
// ecx is never read. The tier letters are the CString at 0x8DE8C8, built
// from "lmrvvvvv" by the static initializer at 0x5461A0, which has run when
// the runner takes its snapshot.
using TierUpgradeFn = void*(__fastcall*)(const void* self, void* edx, void* result, const void* resRef,
    const void* upgrade);
constexpr uintptr_t kTierUpgrade = 0x5461E0;
// CString::CString(LPCSTR) (0x7FCC88): this in ecx, the text at [esp+4],
// ret 4.
using OriginalCStringFn = void(__fastcall*)(void* self, void* edx, const char* text);
constexpr uintptr_t kOriginalCString = 0x7FCC88;

// An original CString holding text, in leaked original memory.
const void* OriginalString(const std::string& text)
{
    void* at = OriginalNew(4);
    reinterpret_cast<OriginalCStringFn>(kOriginalCString)(at, nullptr, text.c_str());
    return at;
}

const char* OriginalText(const void* cstring)
{
    return *static_cast<const char* const*>(cstring);
}

// The whitespace-separated words of a 2DA text past its two header lines:
// the column labels, then each row's label and cells. Plain input words; the
// function under test reads no table.
std::vector<std::string> TableWords(const std::string& text, std::vector<std::string>* rowLabels)
{
    std::vector<std::string> words;
    size_t line = 0;
    size_t at = 0;
    while (at < text.size()) {
        size_t end = text.find('\n', at);
        if (end == std::string::npos) {
            end = text.size();
        }
        if (line >= 2) {
            bool first = true;
            size_t i = at;
            while (i < end) {
                while (i < end && (text[i] == ' ' || text[i] == '\t' || text[i] == '\r')) {
                    ++i;
                }
                size_t j = i;
                while (j < end && text[j] != ' ' && text[j] != '\t' && text[j] != '\r') {
                    ++j;
                }
                if (j > i) {
                    words.push_back(text.substr(i, j - i));
                    if (first && line >= 3 && rowLabels) {
                        rowLabels->push_back(words.back());
                    }
                    first = false;
                }
                i = j;
            }
        }
        ++line;
        at = end + 1;
    }
    return words;
}

void AddUnique(std::vector<std::string>& list, const std::string& word)
{
    for (const std::string& known : list) {
        if (known == word) {
            return;
        }
    }
    list.push_back(word);
}

void CompareTierUpgrade(CaseContext& ctx, const void* originalThis, const CRuleTables* ours,
    const std::string& resRef, const std::string& upgrade)
{
    ctx.SetInputs("sub_5461E0(" + Quoted(resRef) + ", " + Quoted(upgrade) + ")");
    std::string original;
    ctx.CallOriginal([&] {
        void* result = OriginalBlock(4);
        reinterpret_cast<TierUpgradeFn>(kTierUpgrade)(originalThis, nullptr, result, OriginalString(resRef),
            OriginalString(upgrade));
        original = OriginalText(result);
    });
    const CString result = ours->sub_5461E0(CString(resRef.c_str()), CString(upgrade.c_str()));
    ctx.CountInputs(1);
    const std::string oursText = static_cast<const char*>(result);
    if (original != oursText) {
        ctx.Fail(ctx.Inputs(), Quoted(original), Quoted(oursText));
    }
}

// CRuleTables::sub_5461E0 at 0x5461E0, the random treasure tier upgrade
// sub_5463E0 applies to an "UP" cell of RT_NORM or RT_FURY. The resrefs: the
// row labels of RT_NORM.2DA, RT_FURY.2DA and RNDTRES.2DA (each tier, l m r
// v), stems ending in "_" and every tier letter in either case, a letter not
// in any tier, a digit or another "_", and names too short or without the
// "_" second from the end. The upgrades: every cell of those tables that
// starts with "up" in any case (the game's are all "UP"), "up1" to "up3",
// "upp" and the other tails the switch refuses, "u", "", and words that are
// not upgrades. Every resref with every upgrade, then --iterations random
// pairs over the letters that matter. Ours runs on zeroed CRuleTables
// storage (it reads no member); the original gets a zeroed block.
void TierUpgrade(CaseContext& ctx)
{
    std::vector<std::string> resRefs;
    std::vector<std::string> upgrades = { "", "u", "U", "p", "up", "UP", "Up", "uP", "up1", "UP1", "up2", "Up2",
        "up3", "uP3", "up0", "up4", "up9", "upp", "UPP", "upP", "uppp", "upl", "upx", "up_", "up12", "up13",
        "up21", "upgrade", "uq1", "pu1", "down", "1", "u p1", "UP\xE9" };
    for (const char* table : { "RT_NORM.2DA", "RT_FURY.2DA", "RNDTRES.2DA" }) {
        const std::vector<uint8_t> bytes = ReadGameFile(ctx, table);
        std::vector<std::string> labels;
        for (const std::string& word : TableWords(std::string(bytes.begin(), bytes.end()), &labels)) {
            if (word.size() >= 2 && (word[0] == 'u' || word[0] == 'U') && (word[1] == 'p' || word[1] == 'P')) {
                AddUnique(upgrades, word);
            }
        }
        for (const std::string& label : labels) {
            AddUnique(resRefs, label);
        }
    }
    for (const char* stem : { "RT01_", "rt99_", "a_", "_", "__", "X_Y_" }) {
        for (const char tier : std::string("lmrvLMRVnaz0_")) {
            AddUnique(resRefs, std::string(stem) + tier);
        }
    }
    for (const char* name : { "", "l", "_l", "L_", "ab", "RT01L", "RT0_1L", "RT01_", "RT01_LL", "RT01__", "RT01_l ",
             "00SWDL01", "no_drop", "RT01_\xE9" }) {
        AddUnique(resRefs, name);
    }

    const uint8_t* originalThis = nullptr;
    ctx.CallOriginal([&] { originalThis = OriginalBlock(0x10); });
    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CRuleTables)));
    std::memset(storage, 0, sizeof(CRuleTables));
    const CRuleTables* ours = reinterpret_cast<const CRuleTables*>(storage);

    for (const std::string& resRef : resRefs) {
        for (const std::string& upgrade : upgrades) {
            CompareTierUpgrade(ctx, originalThis, ours, resRef, upgrade);
        }
    }
    uint64_t state = ctx.seed ^ 0x5469657255700000ull; // "TierUp"
    const std::string letters = "lmrvLMRVuUpP0123_ax";
    auto word = [&](size_t maxLength) {
        std::string text(static_cast<size_t>(oracle::SplitMix64(&state) % (maxLength + 1)), ' ');
        for (char& c : text) {
            c = letters[static_cast<size_t>(oracle::SplitMix64(&state) % letters.size())];
        }
        return text;
    };
    for (int i = 0; i < ctx.iterations; ++i) {
        std::string resRef = word(8);
        if (resRef.size() >= 2 && oracle::SplitMix64(&state) % 2) {
            resRef[resRef.size() - 2] = '_';
        }
        std::string upgrade = word(4);
        if (oracle::SplitMix64(&state) % 2) {
            upgrade = (oracle::SplitMix64(&state) % 2 ? "up" : "Up") + upgrade;
        }
        CompareTierUpgrade(ctx, originalThis, ours, resRef, upgrade);
    }
    ::operator delete(storage);
}

// ---------------------------------------------------------------------------
// CItem::sub_4EA4A0 (0x4EA4A0)

// CItem::CItem() (0x4E7840): this in ecx, plain ret; sets m_useCount1-3
// (0x18, 0x1A, 0x1C) to 1. CItem::sub_4EA4A0(CString& sResRef): `ret 4` at
// 0x4EA4FC; reads the name (CString::GetBuffer 0x7FCFFE, _strnicmp
// 0x7EA8C0) and m_useCount1 and m_useCount2, writes those two and may call
// rand (0x7E8160). The resource helper (pRes at 0x8, after the vtable and
// bLoading) is not read.
using ItemCtorFn = void*(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kItemCtor = 0x4E7840;
using UseCountRollFn = void(__fastcall*)(void* self, void* edx, const void* resRef);
constexpr uintptr_t kUseCountRoll = 0x4EA4A0;
// CItem is 0xEE bytes (m_numSounds at 0xEC).
constexpr size_t kItemSize = 0x100;
constexpr size_t kItemResOffset = 0x8;
constexpr size_t kUseCountsOffset = 0x18;

using Srand = void(__cdecl*)(unsigned int);
using Rand = int(__cdecl*)();

void OriginalSrand(unsigned int seed)
{
    reinterpret_cast<Srand>(static_cast<uintptr_t>(kVanillaSrand))(seed);
}

int OriginalRand()
{
    return reinterpret_cast<Rand>(static_cast<uintptr_t>(kVanillaRand))();
}

std::string UseCounts(const uint16_t (&counts)[3])
{
    return std::to_string(counts[0]) + "/" + std::to_string(counts[1]) + "/" + std::to_string(counts[2]);
}

struct ItemPair {
    uint8_t* original;
    CItem* ours;
};

// Both sides' CItem from their default constructors, each holding a parsed
// CResItem of `itemFile` the way CResHelper holds its resource (pRes), which
// the function does not read.
ItemPair MakeItems(CaseContext& ctx, const uint8_t* itemFile, const std::string& name)
{
    ItemPair pair {};
    ParsePair res = MakeResItems(ctx, name);
    ctx.CallOriginal([&] {
        reinterpret_cast<ParseFn>(kParse)(res.original, nullptr, itemFile);
        pair.original = OriginalBlock(kItemSize);
        reinterpret_cast<ItemCtorFn>(kItemCtor)(pair.original, nullptr);
        const uint32_t pointer = Address(res.original);
        std::memcpy(pair.original + kItemResOffset, &pointer, 4);
    });
    res.ours->Parse(const_cast<uint8_t*>(itemFile));
    pair.ours = new CItem();
    pair.ours->pRes = res.ours;
    return pair;
}

void CompareUseCountRoll(CaseContext& ctx, const ItemPair& items, const std::string& resRef, uint16_t useCount1,
    uint16_t useCount2, unsigned int seed)
{
    const uint16_t useCount3 = 5;
    ctx.SetInputs("srand(" + std::to_string(seed) + "), use counts " + std::to_string(useCount1) + "/"
        + std::to_string(useCount2) + "/" + std::to_string(useCount3) + ", sub_4EA4A0(" + Quoted(resRef) + ")");

    uint16_t original[3] = {};
    std::string originalName;
    int originalNext = 0;
    ctx.CallOriginal([&] {
        const uint16_t counts[3] = { useCount1, useCount2, useCount3 };
        std::memcpy(items.original + kUseCountsOffset, counts, sizeof(counts));
        const void* name = OriginalString(resRef);
        OriginalSrand(seed);
        reinterpret_cast<UseCountRollFn>(kUseCountRoll)(items.original, nullptr, name);
        originalNext = OriginalRand();
        std::memcpy(original, items.original + kUseCountsOffset, sizeof(original));
        originalName = OriginalText(name);
    });

    items.ours->m_useCount1 = useCount1;
    items.ours->m_useCount2 = useCount2;
    items.ours->m_useCount3 = useCount3;
    CString name(resRef.c_str());
    iwd2r_srand(seed);
    items.ours->sub_4EA4A0(name);
    const int oursNext = iwd2r_rand();
    const uint16_t ours[3] = { items.ours->m_useCount1, items.ours->m_useCount2, items.ours->m_useCount3 };

    ctx.CountInputs(1);
    const std::string originalText = "use counts " + UseCounts(original) + ", name " + Quoted(originalName)
        + ", next rand " + std::to_string(originalNext);
    const std::string oursText = "use counts " + UseCounts(ours) + ", name " + Quoted(static_cast<const char*>(name))
        + ", next rand " + std::to_string(oursNext);
    if (originalText != oursText) {
        ctx.Fail(ctx.Inputs(), originalText, oursText);
    }
}

// CItem::sub_4EA4A0 at 0x4EA4A0, which CItem's constructors call on the
// item's name to roll the use count of the random gem bags. Per item (the
// long sword, the scroll, MISC07, each a CItem holding its parsed CResItem):
// the names 00RTAVE1 in three cases, other 00RTAVE and 00RIITM names (the
// seven-letter 00RIITM branch reads the terminator, so it never rolls), the
// item's own name and names of other lengths, by m_useCount1 and
// m_useCount2 0, 1, 2, 7, 0x7FFF, 0x8000 and 0xFFFF (m_useCount3 5), each
// from its own srand seed; then --iterations random counts and names. The
// three use counts, the name and the rand value drawn after are compared.
void UseCountRoll(CaseContext& ctx)
{
    const char* const names[] = { "00RTAVE1", "00rtave1", "00RtAvE1", "00RTAVE2", "00RTAVE3", "00RTAVE",
        "00RTAVE10", "00RTAVE1 ", "0RTAVE1", "00RIITM", "00riitm", "00RIITM1", "00RIITM5", "00RIITM9", "00RIITM0",
        "00RIITMX", "00RIIT", "", "MISC07", "00SWDL01", "00SCRL01", "00GBGA01" };
    const uint16_t counts[] = { 0, 1, 2, 7, 0x7FFF, 0x8000, 0xFFFF };
    uint64_t state = ctx.seed ^ 0x5573654300000000ull; // "UseC"
    auto bits = [&] { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };

    for (const char* item : { "00SWDL01", "00SCRL01", "MISC07" }) {
        const uint8_t* file = Leaked(ctx, ReadGameFile(ctx, std::string(item) + ".ITM"));
        const ItemPair items = MakeItems(ctx, file, item);
        for (const char* name : names) {
            for (const uint16_t useCount1 : counts) {
                for (const uint16_t useCount2 : counts) {
                    CompareUseCountRoll(ctx, items, name, useCount1, useCount2, bits());
                }
            }
        }
        for (int i = 0; i < ctx.iterations; ++i) {
            const std::string name = names[bits() % (sizeof(names) / sizeof(names[0]))];
            const uint16_t useCount1 = static_cast<uint16_t>(bits());
            const uint16_t useCount2 = static_cast<uint16_t>(bits() % 4 == 0 ? 0 : bits());
            CompareUseCountRoll(ctx, items, name, useCount1, useCount2, bits());
        }
    }
}

// ---------------------------------------------------------------------------
// CItem::CItem() (0x4E7840)

// The original CItem: its vtable (0x84CED0) at 0, then CResHelper's
// bLoading 0x4, pRes 0x8 and cResRef 0xC, m_nAbilities 0x14, m_useCount1-3
// 0x18-0x1C, m_wear 0x1E, m_flags 0x20, m_useSound[2] from 0x24 (0x64 bytes
// each, built by the eh vector constructor iterator with CSound::CSound
// 0x7A8BB0) and m_numSounds 0xEC. A CSound: CObject's vtable (0x85E6C8),
// CResHelper's bLoading 0x4, pRes 0x8, cResRef 0xC, then the members from
// 0x14 at the offsets CSound.h gives. CSound::CSound also stores
// &g_pChitin->cSoundMixer (g_pChitin + 0x3C8) in the static
// CSound::m_pSoundMixer (0x9060EC).
constexpr size_t kItemSoundsOffset = 0x24;
constexpr size_t kSoundSize = 0x64;
constexpr uintptr_t kSoundMixer = 0x9060EC;
constexpr size_t kChitinSoundMixerOffset = 0x3C8;

// Named fields as text, one per line, so a mismatch names the field.
struct Fields {
    std::string text;
    void Add(const std::string& name, uint32_t value) { text += name + " " + Hex(value) + "\n"; }
    void AddResRef(const std::string& name, const uint8_t* bytes)
    {
        text += name + " " + Quoted(std::string(reinterpret_cast<const char*>(bytes), 8)) + "\n";
    }
};

template <class T>
uint32_t At(const uint8_t* base, size_t offset)
{
    T value;
    std::memcpy(&value, base + offset, sizeof(T));
    return static_cast<uint32_t>(value);
}

// The CSound members CSound::CSound writes, by name, from an original CSound.
void OriginalSoundFields(Fields& f, const std::string& prefix, const uint8_t* sound)
{
    f.Add(prefix + "bLoading", At<uint32_t>(sound, 0x4));
    f.Add(prefix + "pRes", At<uint32_t>(sound, 0x8));
    f.AddResRef(prefix + "cResRef", sound + 0xC);
    const struct {
        const char* name;
        size_t offset;
    } members[] = { { "m_bPositionedSound", 0x14 }, { "m_nBuffer", 0x18 }, { "m_dwFrequency", 0x1C },
        { "m_nRange", 0x20 }, { "m_nRangeVolume", 0x24 }, { "m_nXCoordinate", 0x28 }, { "m_nYCoordinate", 0x2C },
        { "m_nZCoordinate", 0x30 }, { "m_nPan", 0x34 }, { "m_nVolume", 0x38 }, { "field_3C", 0x3C },
        { "m_nChannel", 0x40 }, { "m_nPriority", 0x44 }, { "m_nLooping", 0x48 }, { "m_nPitchVariance", 0x4C },
        { "m_nVolumeVariance", 0x50 }, { "m_b3DPositioning", 0x54 }, { "pSoundBuffer", 0x58 },
        { "m_bFireForget", 0x5C }, { "m_nArea", 0x60 } };
    for (const auto& m : members) {
        f.Add(prefix + m.name, At<uint32_t>(sound, m.offset));
    }
}

void OursSoundFields(Fields& f, const std::string& prefix, const CSound& sound)
{
    f.Add(prefix + "bLoading", static_cast<uint32_t>(sound.bLoading));
    f.Add(prefix + "pRes", Address(sound.pRes));
    f.AddResRef(prefix + "cResRef", sound.cResRef.GetResRef());
    f.Add(prefix + "m_bPositionedSound", static_cast<uint32_t>(sound.m_bPositionedSound));
    f.Add(prefix + "m_nBuffer", static_cast<uint32_t>(sound.m_nBuffer));
    f.Add(prefix + "m_dwFrequency", static_cast<uint32_t>(sound.m_dwFrequency));
    f.Add(prefix + "m_nRange", static_cast<uint32_t>(sound.m_nRange));
    f.Add(prefix + "m_nRangeVolume", static_cast<uint32_t>(sound.m_nRangeVolume));
    f.Add(prefix + "m_nXCoordinate", static_cast<uint32_t>(sound.m_nXCoordinate));
    f.Add(prefix + "m_nYCoordinate", static_cast<uint32_t>(sound.m_nYCoordinate));
    f.Add(prefix + "m_nZCoordinate", static_cast<uint32_t>(sound.m_nZCoordinate));
    f.Add(prefix + "m_nPan", static_cast<uint32_t>(sound.m_nPan));
    f.Add(prefix + "m_nVolume", static_cast<uint32_t>(sound.m_nVolume));
    f.Add(prefix + "field_3C", static_cast<uint32_t>(sound.field_3C));
    f.Add(prefix + "m_nChannel", static_cast<uint32_t>(sound.m_nChannel));
    f.Add(prefix + "m_nPriority", static_cast<uint32_t>(sound.m_nPriority));
    f.Add(prefix + "m_nLooping", static_cast<uint32_t>(sound.m_nLooping));
    f.Add(prefix + "m_nPitchVariance", static_cast<uint32_t>(sound.m_nPitchVariance));
    f.Add(prefix + "m_nVolumeVariance", static_cast<uint32_t>(sound.m_nVolumeVariance));
    f.Add(prefix + "m_b3DPositioning", static_cast<uint32_t>(sound.m_b3DPositioning));
    f.Add(prefix + "pSoundBuffer", Address(sound.pSoundBuffer));
    f.Add(prefix + "m_bFireForget", static_cast<uint32_t>(sound.m_bFireForget));
    f.Add(prefix + "m_nArea", static_cast<uint32_t>(sound.m_nArea));
}

// CItem::CItem() at 0x4E7840: on storage filled with each fill byte (0x00,
// 0xCD, 0xFF), so a field the constructor leaves alone shows the fill, both
// sides construct a CItem; every field the original writes is compared by
// name (the helper's bLoading, pRes and cResRef, m_nAbilities, the three use
// counts, m_wear, m_flags, m_numSounds, and every member of both CSounds),
// and so is CSound::m_pSoundMixer, shown relative to g_pChitin (both sides'
// point at a zeroed block). The vtable pointers are not compared: ours has
// no vtable of its own (the original's CItem has a virtual destructor) and
// its CObject vtable is our build's.
void ItemConstructor(CaseContext& ctx)
{
    ChitinRestore restore;
    uint8_t* originalChitin = nullptr;
    ctx.SetInputs("pointing g_pChitin at zeroed blocks");
    ctx.CallOriginal([&] {
        originalChitin = OriginalBlock(kChitinSize);
        const uint32_t pointer = Address(originalChitin);
        std::memcpy(reinterpret_cast<void*>(kChitin), &pointer, 4);
    });
    auto* oursChitin = static_cast<unsigned char*>(::operator new(sizeof(CChitin)));
    std::memset(oursChitin, 0, sizeof(CChitin));
    g_pChitin = reinterpret_cast<CChitin*>(oursChitin);

    for (const uint8_t fill : { uint8_t { 0x00 }, uint8_t { 0xCD }, uint8_t { 0xFF } }) {
        ctx.SetInputs("CItem() on storage filled with " + Hex(fill));
        Fields original;
        ctx.CallOriginal([&] {
            const uint32_t staleMixer = 0xDEADBEEF;
            std::memcpy(reinterpret_cast<void*>(kSoundMixer), &staleMixer, 4);
            auto* item = static_cast<uint8_t*>(OriginalNew(kItemSize));
            std::memset(item, fill, kItemSize);
            reinterpret_cast<ItemCtorFn>(kItemCtor)(item, nullptr);
            original.Add("bLoading", At<uint32_t>(item, 0x4));
            original.Add("pRes", At<uint32_t>(item, 0x8));
            original.AddResRef("cResRef", item + 0xC);
            original.Add("m_nAbilities", At<uint32_t>(item, 0x14));
            original.Add("m_useCount1", At<uint16_t>(item, 0x18));
            original.Add("m_useCount2", At<uint16_t>(item, 0x1A));
            original.Add("m_useCount3", At<uint16_t>(item, 0x1C));
            original.Add("m_wear", At<uint16_t>(item, 0x1E));
            original.Add("m_flags", At<uint32_t>(item, 0x20));
            for (int i = 0; i < 2; ++i) {
                OriginalSoundFields(original, "m_useSound[" + std::to_string(i) + "].",
                    item + kItemSoundsOffset + i * kSoundSize);
            }
            original.Add("m_numSounds", At<uint16_t>(item, 0xEC));
            const uint32_t mixer = At<uint32_t>(reinterpret_cast<const uint8_t*>(kSoundMixer), 0);
            if (mixer == Address(originalChitin) + kChitinSoundMixerOffset) {
                original.text += "CSound::m_pSoundMixer &g_pChitin->cSoundMixer\n";
            } else {
                original.Add("CSound::m_pSoundMixer", mixer);
            }
        });

        CSound::m_pSoundMixer = reinterpret_cast<CSoundMixer*>(static_cast<uintptr_t>(0xDEADBEEF));
        auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CItem)));
        std::memset(storage, fill, sizeof(CItem));
        const CItem* item = new (storage) CItem(); // leaked: its destructor reaches g_pChitin's resources
        Fields ours;
        ours.Add("bLoading", static_cast<uint32_t>(item->bLoading));
        ours.Add("pRes", Address(item->pRes));
        ours.AddResRef("cResRef", item->cResRef.GetResRef());
        ours.Add("m_nAbilities", static_cast<uint32_t>(item->m_nAbilities));
        ours.Add("m_useCount1", item->m_useCount1);
        ours.Add("m_useCount2", item->m_useCount2);
        ours.Add("m_useCount3", item->m_useCount3);
        ours.Add("m_wear", item->m_wear);
        ours.Add("m_flags", static_cast<uint32_t>(item->m_flags));
        for (int i = 0; i < 2; ++i) {
            OursSoundFields(ours, "m_useSound[" + std::to_string(i) + "].", item->m_useSound[i]);
        }
        ours.Add("m_numSounds", static_cast<uint16_t>(item->m_numSounds));
        if (CSound::m_pSoundMixer == &g_pChitin->cSoundMixer) {
            ours.text += "CSound::m_pSoundMixer &g_pChitin->cSoundMixer\n";
        } else {
            ours.Add("CSound::m_pSoundMixer", Address(CSound::m_pSoundMixer));
        }
        CSound::m_pSoundMixer = nullptr;

        ctx.CountInputs(1);
        // One failure per differing field.
        size_t a = 0;
        size_t b = 0;
        while (a < original.text.size() || b < ours.text.size()) {
            const size_t ea = original.text.find('\n', a);
            const size_t eb = ours.text.find('\n', b);
            const std::string la = a < original.text.size() ? original.text.substr(a, ea - a) : "";
            const std::string lb = b < ours.text.size() ? ours.text.substr(b, eb - b) : "";
            if (la != lb) {
                ctx.Fail(ctx.Inputs(), la, lb);
            }
            a = ea == std::string::npos ? original.text.size() : ea + 1;
            b = eb == std::string::npos ? ours.text.size() : eb + 1;
        }
    }
}

//
// CGameSprite::sub_71CC90 (0x71CC90) adds the selected weapon's and the
// off-hand's weapon specialization damage to
// m_derivedStats.m_DamageBonusRight/Left: each hand's item goes through
// sub_71CEA0 (0x71CEA0), whose sub_73D440 proficiency (item type to feat
// counter, the club clamp and Tenser's Transformation) indexes a wspec.2da
// column-1 cell (CRuleTables+0xBA4) parsed with atol. The table is
// synthesized here instead of extracted, loaded into ours through
// C2DArray::LoadText and laid out in the original's C2DArray inside a zeroed
// CInfGame block g_pBaldurChitin reaches. The items are CItem pairs over a
// hand-built ITM V2.0 blob with a parsed CResItem; the CResItem is flagged
// for CDimm::InternalDemand's in-memory shortcut so Demand/Release never
// touch a resource file (the side-specific flags ui_misc.cpp documents),
// which is why the case hooks g_pChitin's asserts as the rest of this file
// does.
// ---------------------------------------------------------------------------
// The weapon specialization table and the items/sprites for 0x71CEA0 and
// 0x71CC90

// The original CString constructor and the C2DArray layout, as tables.cpp
// builds them (CString::CString(LPCSTR) is 0x7FCC88, declared above).
// The original C2DArray: m_pNamesX 0x10, m_pNamesY 0x14, m_pArray 0x18,
// m_default 0x1C, m_nSizeX 0x20, m_nSizeY 0x22; 0x24 bytes.
constexpr size_t kC2DArraySize = 0x24;
// CRuleTables::m_tWeaponSpecialization sits at CRuleTables+0xBA4 and
// CInfGame's rule tables at CInfGame+0 (0x71CF58 reads game+0xBBC..0xBC6).
constexpr size_t kWeaponSpecializationOffset = 0xBA4;
constexpr size_t kOriginalGameSize = 0x1000;
constexpr uintptr_t kBaldurChitin = 0x8CF6DC;
constexpr size_t kObjectGameOffset = 0x1C54;

// Both sprites are zeroed CGameSprite blocks; the items are the original's
// CItem ctor (0x4E7840) objects over a parsed CResItem. The CResItem is
// flagged for the in-memory CDimm::InternalDemand shortcut (the original
// takes it for (dwFlags & 4) && !(dwFlags & 0x10) && (dwFlags & 0x20); ours
// for (dwFlags & 4) && (dwFlags & 0x10), the side-specific flags ui_misc.cpp
// documents), carries field_44 1 so Release never enters a critical section
// and a high m_nID so no resource file is touched.
constexpr size_t kSpriteBlockSize = 0x7800;
constexpr size_t kResFlagsOffset = 0x04;
constexpr size_t kResDataOffset = 0x08;
constexpr size_t kResSizeOffset = 0x14;
constexpr size_t kResField44Offset = 0x44;
constexpr size_t kResIdOffset = 0x4C;
constexpr size_t kItemResRefOffset = 0x0C;
constexpr size_t kEquipmentItemsOffset = 0x4AD8;
constexpr size_t kSelectedWeaponOffset = 0x4BA4;
constexpr size_t kSelectedWeaponAbilityOffset = 0x4BA6;
constexpr size_t kEquipmentField128Offset = 0x4B00;
constexpr size_t kWeaponSetOffset = 0x4C68;
constexpr size_t kBaseFeatsOffset = 0x75C;
constexpr size_t kDamageBonusRightOffset = 0xA00;
constexpr size_t kDamageBonusLeftOffset = 0xA04;
constexpr size_t kDerivedField6Offset = 0x926;
constexpr size_t kDerivedACMissileModOffset = 0x930;
constexpr size_t kDerivedCriticalHitBonusOffset = 0x936;
constexpr size_t kDerivedPhysicalSpeedOffset = 0x9E6;

template <class T>
T GetAt(const uint8_t* at)
{
    T value;
    std::memcpy(&value, at, sizeof(T));
    return value;
}

template <class T>
void PutAt(uint8_t* at, T value)
{
    std::memcpy(at, &value, sizeof(T));
}

// A table as plain data: what our parse made of a 2DA text.
struct TableData {
    std::vector<std::string> namesX;
    std::vector<std::string> namesY;
    std::vector<std::string> cells;
    std::string defaultValue;
    int sizeX = 0;
    int sizeY = 0;
};

// Our C2DArray's members, read directly so that the fixture never depends on
// a function under test.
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
    auto* block = static_cast<uint32_t*>(OriginalNew(4 + 4 * texts.size()));
    block[0] = static_cast<uint32_t>(texts.size());
    for (size_t i = 0; i < texts.size(); ++i) {
        reinterpret_cast<OriginalCStringFn>(kOriginalCString)(&block[1 + i], nullptr, texts[i].c_str());
    }
    return Address(block + 1);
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

// A synthesized wspec.2da: row = proficiency, column 1 = the damage bonus.
// Row 0 is the unarmed column the lookup never reaches (nProficiency > 0 is
// required), rows 1..4 carry plain and negative values, 5..15 the int32
// extremes, the decimal overflow cases VC6 atol wraps and our atol saturates
// on, and text-to-number junk. The default is what an out-of-range
// proficiency gets.
const char kWeaponSpecializationTable[] = "2DA V1.0\r\n"
                                          "-3\r\n"
                                          "        ATTACKS DAMAGE\r\n"
                                          "0       0       0\r\n"
                                          "1       1       2\r\n"
                                          "2       2       -4\r\n"
                                          "3       3       7\r\n"
                                          "4       4\r\n"
                                          "5       5       +5\r\n"
                                          "6       6       2147483647\r\n"
                                          "7       7       -2147483648\r\n"
                                          "8       8       99999999999\r\n"
                                          "9       9       4294967296\r\n"
                                          "10      10      -2147483649\r\n"
                                          "11      11      32768\r\n"
                                          "12      12      -32769\r\n"
                                          "13      13      12abc\r\n"
                                          "14      14      -0\r\n";

struct WeaponTableFixture {
    CInfGame* oursGame = nullptr;
    uint8_t* originalGame = nullptr;
};

// Puts our g_pBaldurChitin back when the case ends.
struct OurBaldurChitinReset {
    ~OurBaldurChitinReset() { g_pBaldurChitin = nullptr; }
};

// Both sides' rule tables with the synthesized wspec table: ours through
// C2DArray::LoadText inside a zeroed CInfGame's CRuleTables, the original's
// laid out byte for byte in a zeroed game block g_pBaldurChitin reaches.
WeaponTableFixture MakeWeaponTable(CaseContext& ctx, const std::string& text)
{
    WeaponTableFixture f;
    auto* chitin = static_cast<unsigned char*>(::operator new(sizeof(CBaldurChitin)));
    std::memset(chitin, 0, sizeof(CBaldurChitin));
    auto* game = static_cast<unsigned char*>(::operator new(sizeof(CInfGame)));
    std::memset(game, 0, sizeof(CInfGame));
    f.oursGame = reinterpret_cast<CInfGame*>(game);
    C2DArray* table = new (&f.oursGame->m_ruleTables.m_tWeaponSpecialization) C2DArray();
    table->LoadText(CString(text.c_str()));
    reinterpret_cast<CBaldurChitin*>(chitin)->m_pObjectGame = f.oursGame;
    g_pBaldurChitin = reinterpret_cast<CBaldurChitin*>(chitin);

    const TableData data = DataOf(*table);
    ctx.SetInputs("building the original's weapon specialization table and g_pBaldurChitin");
    ctx.CallOriginal([&] {
        f.originalGame = OriginalBlock(kOriginalGameSize);
        uint8_t* at = f.originalGame + kWeaponSpecializationOffset;
        std::memset(at, 0, kC2DArraySize);
        FillOriginalTable(at, data);
        uint8_t* originalChitin = OriginalBlock(kObjectGameOffset + 4);
        const uint32_t gamePointer = Address(f.originalGame);
        std::memcpy(originalChitin + kObjectGameOffset, &gamePointer, 4);
        const uint32_t chitinPointer = Address(originalChitin);
        std::memcpy(reinterpret_cast<void*>(kBaldurChitin), &chitinPointer, 4);
    });
    return f;
}

// ---------------------------------------------------------------------------
// Item fixtures: one CItem per specification on each side.

// The synthesized ITM V2.0 resource: the 0x72-byte header, the ability array
// at 0x80 and the effect array at 0xF0, so a one- or two-ability item is
// fully inside the 0x100 bytes.
constexpr size_t kItemFileSize = 0x100;
constexpr uint32_t kItemAbilityOffset = 0x80;
constexpr uint32_t kItemEffectsOffset = 0xF0;

struct ItemSpec {
    uint16_t itemType;
    uint32_t itemFlags;
    uint16_t abilityType;
    uint16_t abilityCount;
};

std::vector<uint8_t> ItemFileBytes(const ItemSpec& spec)
{
    std::vector<uint8_t> bytes(kItemFileSize, 0);
    std::memcpy(bytes.data(), "ITM ", 4);
    std::memcpy(bytes.data() + 4, "V2.0", 4);
    std::memcpy(bytes.data() + 0x18, &spec.itemFlags, 4);
    std::memcpy(bytes.data() + 0x1C, &spec.itemType, 2);
    std::memcpy(bytes.data() + 0x64, &kItemAbilityOffset, 4);
    std::memcpy(bytes.data() + 0x68, &spec.abilityCount, 2);
    std::memcpy(bytes.data() + 0x6A, &kItemEffectsOffset, 4);
    ITEM_ABILITY ability {};
    ability.type = spec.abilityType;
    std::memcpy(bytes.data() + kItemAbilityOffset, &ability, sizeof(ability));
    ITEM_ABILITY second {}; // type 0, so GetAbility(1) returns NULL.
    std::memcpy(bytes.data() + kItemAbilityOffset + sizeof(ability), &second, sizeof(second));
    return bytes;
}

struct SpecializationItem {
    uint8_t* original = nullptr;
    CItem* ours = nullptr;
    uint8_t* originalRes = nullptr;
    CResItem* oursRes = nullptr;
};

SpecializationItem MakeSpecializationItem(CaseContext& ctx, const ItemSpec& spec, const std::string& resRef)
{
    const std::vector<uint8_t> bytes = ItemFileBytes(spec);
    uint8_t name[8] = {};
    std::memcpy(name, resRef.data(), resRef.size() < 8 ? resRef.size() : 8);
    uint8_t* blob = Leaked(ctx, bytes);

    SpecializationItem item;
    ctx.SetInputs("building the original's CItem/CResItem " + resRef);
    ctx.CallOriginal([&] {
        item.originalRes = OriginalBlock(kResItemSize);
        reinterpret_cast<ResItemCtorFn>(kResItemCtor)(item.originalRes, nullptr);
        reinterpret_cast<ParseFn>(kParse)(item.originalRes, nullptr, blob);
        const uint32_t flags = 0x04 | 0x20;
        const uint32_t data = Address(blob);
        const uint32_t size = static_cast<uint32_t>(bytes.size());
        const uint32_t field44 = 1;
        const uint32_t id = 0xFF000000u;
        std::memcpy(item.originalRes + kResFlagsOffset, &flags, 4);
        std::memcpy(item.originalRes + kResDataOffset, &data, 4);
        std::memcpy(item.originalRes + kResSizeOffset, &size, 4);
        std::memcpy(item.originalRes + kResField44Offset, &field44, 4);
        std::memcpy(item.originalRes + kResIdOffset, &id, 4);

        item.original = OriginalBlock(kItemSize);
        reinterpret_cast<ItemCtorFn>(kItemCtor)(item.original, nullptr);
        const uint32_t resPointer = Address(item.originalRes);
        std::memcpy(item.original + kItemResOffset, &resPointer, 4);
        std::memcpy(item.original + kItemResRefOffset, name, 8);
    });

    item.oursRes = new CResItem();
    item.oursRes->Parse(blob);
    item.oursRes->dwFlags = CRes::RES_FLAG_0x04 | CRes::RES_FLAG_0x10;
    item.oursRes->m_pData = blob;
    item.oursRes->nSize = static_cast<DWORD>(bytes.size());
    item.oursRes->field_18 = 0;
    item.oursRes->field_40 = 0;
    item.oursRes->field_44 = 1;
    item.oursRes->m_nID = 0xFF000000;
    item.oursRes->m_pDimmKeyTableEntry = nullptr;
    item.ours = new CItem();
    item.ours->pRes = item.oursRes;
    item.ours->cResRef = CResRef(resRef.c_str());
    return item;
}

// Every feat present, so GetFeatValue answers for any item type; the
// per-feat specialization counter stays zero, so the low wspec rows are what
// the lookup reaches.
void SetAllFeats(uint8_t* original, CGameSprite* ours)
{
    for (int i = 0; i < 3; ++i) {
        PutAt<uint32_t>(original + kBaseFeatsOffset + 4 * i, 0xFFFFFFFFu);
        ours->m_baseStats.m_feats[i] = 0xFFFFFFFFu;
    }
}

CGameSprite* NewOurSprite()
{
    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CGameSprite)));
    std::memset(storage, 0, sizeof(CGameSprite));
    return reinterpret_cast<CGameSprite*>(storage);
}

// The __fastcall pointer for the __thiscall (edx unused).
using OffhandDamageBonusFn = void(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kOffhandDamageBonus = 0x71CC90;

struct OffhandInputs {
    int weaponIndex;
    int offhandIndex; // -1: empty off-hand slot
    uint8_t selectedWeapon;
    uint8_t weaponSet;
    uint16_t selectedWeaponAbility;
    bool field128IsWeapon;
    int32_t damageRight;
    int32_t damageLeft;
    int16_t field6;
    int16_t acMissileMod;
    int16_t criticalHitBonus;
    int16_t physicalSpeed;
};

std::string Describe(const OffhandInputs& in)
{
    return "weapon " + std::to_string(in.weaponIndex) + ", offhand " + std::to_string(in.offhandIndex) + ", slot "
        + std::to_string(in.selectedWeapon) + ", weapon set " + std::to_string(in.weaponSet) + ", ability "
        + std::to_string(in.selectedWeaponAbility) + ", cached weapon " + (in.field128IsWeapon ? "yes" : "no")
        + ", damage right/left " + std::to_string(in.damageRight) + "/" + std::to_string(in.damageLeft) + ", field 6 "
        + std::to_string(in.field6) + ", AC missile " + std::to_string(in.acMissileMod) + ", crit "
        + std::to_string(in.criticalHitBonus) + ", speed " + std::to_string(in.physicalSpeed);
}

// The six derived fields the call can move: the two damage bonuses through
// sub_71CEA0 and the three style arms' targets (dead in the shipping exe, so
// they must stay put) plus the ranged arm's speed.
struct OffhandResults {
    int32_t damageRight;
    int32_t damageLeft;
    int16_t field6;
    int16_t acMissileMod;
    int16_t criticalHitBonus;
    int16_t physicalSpeed;
};

void ApplyOffhandSprite(uint8_t* original, CGameSprite* ours, const OffhandInputs& in,
    const std::vector<SpecializationItem>& items)
{
    std::memset(original, 0, kSpriteBlockSize);
    std::memset(ours, 0, sizeof(CGameSprite));

    uint8_t* originalWeapon = nullptr;
    CItem* ourWeapon = nullptr;
    if (in.weaponIndex >= 0) {
        originalWeapon = items[static_cast<size_t>(in.weaponIndex)].original;
        ourWeapon = items[static_cast<size_t>(in.weaponIndex)].ours;
    }
    ours->m_equipment.m_items[in.selectedWeapon] = ourWeapon;
    PutAt<uint32_t>(original + kEquipmentItemsOffset + 4 * in.selectedWeapon, Address(originalWeapon));

    const uint8_t nOffhandSlot = static_cast<uint8_t>((in.weaponSet + 22) * 2);
    if (in.offhandIndex >= 0) {
        uint8_t* originalOffhand = items[static_cast<size_t>(in.offhandIndex)].original;
        CItem* ourOffhand = items[static_cast<size_t>(in.offhandIndex)].ours;
        ours->m_equipment.m_items[nOffhandSlot] = ourOffhand;
        PutAt<uint32_t>(original + kEquipmentItemsOffset + 4 * nOffhandSlot, Address(originalOffhand));
    }

    ours->m_equipment.m_selectedWeapon = in.selectedWeapon;
    original[kSelectedWeaponOffset] = in.selectedWeapon;
    ours->m_equipment.m_selectedWeaponAbility = in.selectedWeaponAbility;
    PutAt<uint16_t>(original + kSelectedWeaponAbilityOffset, in.selectedWeaponAbility);
    ours->m_nWeaponSet = in.weaponSet;
    original[kWeaponSetOffset] = in.weaponSet;
    if (in.field128IsWeapon) {
        ours->m_equipment.field_128 = ourWeapon;
        PutAt<uint32_t>(original + kEquipmentField128Offset, Address(originalWeapon));
    }

    ours->m_derivedStats.m_DamageBonusRight = in.damageRight;
    ours->m_derivedStats.m_DamageBonusLeft = in.damageLeft;
    ours->m_derivedStats.field_6 = in.field6;
    ours->m_derivedStats.m_nACMissileMod = in.acMissileMod;
    ours->m_derivedStats.m_nCriticalHitBonus = in.criticalHitBonus;
    ours->m_derivedStats.m_nPhysicalSpeed = in.physicalSpeed;
    PutAt<int32_t>(original + kDamageBonusRightOffset, in.damageRight);
    PutAt<int32_t>(original + kDamageBonusLeftOffset, in.damageLeft);
    PutAt<int16_t>(original + kDerivedField6Offset, in.field6);
    PutAt<int16_t>(original + kDerivedACMissileModOffset, in.acMissileMod);
    PutAt<int16_t>(original + kDerivedCriticalHitBonusOffset, in.criticalHitBonus);
    PutAt<int16_t>(original + kDerivedPhysicalSpeedOffset, in.physicalSpeed);

    SetAllFeats(original, ours);
}

OffhandResults ReadOffhandResults(const uint8_t* original)
{
    OffhandResults results;
    results.damageRight = GetAt<int32_t>(original + kDamageBonusRightOffset);
    results.damageLeft = GetAt<int32_t>(original + kDamageBonusLeftOffset);
    results.field6 = GetAt<int16_t>(original + kDerivedField6Offset);
    results.acMissileMod = GetAt<int16_t>(original + kDerivedACMissileModOffset);
    results.criticalHitBonus = GetAt<int16_t>(original + kDerivedCriticalHitBonusOffset);
    results.physicalSpeed = GetAt<int16_t>(original + kDerivedPhysicalSpeedOffset);
    return results;
}

OffhandResults ReadOurOffhandResults(const CGameSprite* ours)
{
    OffhandResults results;
    results.damageRight = ours->m_derivedStats.m_DamageBonusRight;
    results.damageLeft = ours->m_derivedStats.m_DamageBonusLeft;
    results.field6 = ours->m_derivedStats.field_6;
    results.acMissileMod = ours->m_derivedStats.m_nACMissileMod;
    results.criticalHitBonus = ours->m_derivedStats.m_nCriticalHitBonus;
    results.physicalSpeed = ours->m_derivedStats.m_nPhysicalSpeed;
    return results;
}

std::string Show(const OffhandResults& results)
{
    return std::to_string(results.damageRight) + "/" + std::to_string(results.damageLeft) + ", field 6 "
        + std::to_string(results.field6) + ", AC missile " + std::to_string(results.acMissileMod) + ", crit "
        + std::to_string(results.criticalHitBonus) + ", speed " + std::to_string(results.physicalSpeed);
}

// CGameSprite::sub_71CC90 at 0x71CC90, the per-hand specialization damage
// add of a stats recompute: the selected weapon, the off-hand slot by BYTE
// arithmetic (2 * (weapon set + 22)), the slot-42 and item-type 47/53/49/41
// off-hand exclusions (the raw re-read behind them decides Discipline even
// when the excluded item is dropped), the two sub_71CEA0 calls, the
// m_equipment.field_128 unchanged cache and the dead fighting-style arms. The
// weapon and off-hand items are the fixture's CItem pairs (always a weapon in
// the selected slot, so SelectWeaponAbility's fist fallback never runs); the
// wspec cells are the low rows, so this case does not reach the atol overflow
// cells 0x71CEA0's case does. The six derived fields the call can move are
// compared, plus --iterations random draws over the same sets.
void OffhandDamageBonus(CaseContext& ctx)
{
    ChitinRestore chitinRestore;
    OurBaldurChitinReset baldurReset;
    HookAsserts(ctx);
    MakeWeaponTable(ctx, kWeaponSpecializationTable);

    const ItemSpec specs[] = {
        { 0, 0, 1, 1 }, // plain melee weapon
        { 28, 0, 1, 1 }, // club
        { 15, 0, 1, 1 }, // bow type
        { 0, 2, 1, 1 }, // itemFlags & 2: the ranged arm
        { 47, 0, 1, 1 }, // ammunition, excluded by type
        { 53, 0, 1, 1 },
        { 49, 0, 1, 1 },
        { 41, 0, 1, 1 },
        { 0, 0, 0, 1 }, // ability type 0
        { 0, 0, 2, 1 }, // ability type 2
    };

    std::vector<SpecializationItem> items;
    for (size_t i = 0; i < sizeof(specs) / sizeof(specs[0]); ++i) {
        char resRef[9] = {};
        std::snprintf(resRef, sizeof(resRef), "WSHAND%02u", static_cast<unsigned>(i));
        items.push_back(MakeSpecializationItem(ctx, specs[i], resRef));
    }

    uint8_t* original = nullptr;
    ctx.CallOriginal([&] { original = OriginalBlock(kSpriteBlockSize); });
    CGameSprite* ours = NewOurSprite();

    auto check = [&](const OffhandInputs& in) {
        ctx.SetInputs(Describe(in));
        OffhandResults originalResults {};
        ctx.CallOriginal([&] {
            ApplyOffhandSprite(original, ours, in, items);
            reinterpret_cast<OffhandDamageBonusFn>(kOffhandDamageBonus)(original, nullptr);
            originalResults = ReadOffhandResults(original);
        });

        ApplyOffhandSprite(original, ours, in, items);
        ours->sub_71CC90();
        const OffhandResults oursResults = ReadOurOffhandResults(ours);

        ctx.CountInputs(1);
        if (Show(originalResults) != Show(oursResults)) {
            ctx.Fail(ctx.Inputs(), Show(originalResults), Show(oursResults));
        }
    };

    const int offhands[] = { -1, 4, 5, 6, 7, 0, 1, 2 };
    const int weapons[] = { 0, 1, 2, 3, 8, 9 };
    for (const int weapon : weapons) {
        for (const int offhand : offhands) {
            for (const uint8_t weaponSet : { uint8_t { 0 }, uint8_t { 2 } }) {
                for (const bool cached : { false, true }) {
                    OffhandInputs in {};
                    in.weaponIndex = weapon;
                    in.offhandIndex = offhand;
                    in.selectedWeapon = 10;
                    in.weaponSet = weaponSet;
                    in.field128IsWeapon = cached;
                    in.damageRight = 4;
                    in.damageLeft = -1;
                    in.field6 = 3;
                    in.acMissileMod = -2;
                    in.criticalHitBonus = 1;
                    in.physicalSpeed = 7;
                    check(in);
                }
            }
        }
    }

    // The off-hand slot's BYTE arithmetic: (set + 22) * 2 wraps.
    for (const uint8_t weaponSet : { uint8_t { 1 }, uint8_t { 3 }, uint8_t { 106 }, uint8_t { 110 }, uint8_t { 112 },
             uint8_t { 117 }, uint8_t { 255 } }) {
        OffhandInputs in {};
        in.weaponIndex = 0;
        in.offhandIndex = 0;
        in.selectedWeapon = 10;
        in.weaponSet = weaponSet;
        check(in);
    }

    // The selected weapon is slot 42: the off-hand item is dropped whatever it
    // is.
    {
        OffhandInputs in {};
        in.weaponIndex = 0;
        in.offhandIndex = 0;
        in.selectedWeapon = 42;
        in.weaponSet = 0;
        in.damageRight = 2;
        in.damageLeft = 3;
        check(in);
        in.offhandIndex = -1;
        check(in);
    }

    // Ability index 1 on a one-ability item: GetAbility returns NULL.
    {
        OffhandInputs in {};
        in.weaponIndex = 0;
        in.offhandIndex = 0;
        in.selectedWeapon = 10;
        in.selectedWeaponAbility = 1;
        check(in);
    }

    uint64_t state = ctx.seed ^ 0x71CC90ull;
    auto next = [&]() { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };
    const uint8_t weaponSets[] = { 0, 1, 2, 3, 106, 110, 112, 117, 255 };
    for (int i = 0; i < ctx.iterations; ++i) {
        OffhandInputs in {};
        in.weaponIndex = weapons[next() % (sizeof(weapons) / sizeof(weapons[0]))];
        in.offhandIndex = offhands[next() % (sizeof(offhands) / sizeof(offhands[0]))];
        in.selectedWeapon = static_cast<uint8_t>(next() % 2 == 0 ? 10 : 42);
        in.weaponSet = weaponSets[next() % (sizeof(weaponSets) / sizeof(weaponSets[0]))];
        in.selectedWeaponAbility = static_cast<uint16_t>(next() % 2);
        in.field128IsWeapon = next() % 2 != 0;
        in.damageRight = static_cast<int32_t>(next() % 200) - 100;
        in.damageLeft = static_cast<int32_t>(next() % 200) - 100;
        in.field6 = static_cast<int16_t>(next());
        in.acMissileMod = static_cast<int16_t>(next());
        in.criticalHitBonus = static_cast<int16_t>(next());
        in.physicalSpeed = static_cast<int16_t>(next());
        check(in);
    }
}

//
// CGameSprite::sub_71CEA0 (0x71CEA0) adds one weapon's specialization damage
// bonus to m_derivedStats.m_DamageBonusRight/Left: the item's ability, its
// launcher, sub_73D440's item-type to feat-counter proficiency (with the
// club-clamp and Tenser's Transformation), then a wspec.2da column-1 cell
// (CRuleTables+0xBA4) parsed with atol. The table is synthesized here instead
// of extracted, loaded into ours through C2DArray::LoadText and laid out in
// the original's C2DArray inside a zeroed CInfGame block g_pBaldurChitin
// reaches. The items are CItem pairs over a hand-built ITM V2.0 blob with a
// parsed CResItem; the CResItem is flagged for CDimm::InternalDemand's
// in-memory shortcut so Demand/Release never touch a resource file (the
// side-specific flags ui_misc.cpp documents), which is why the case hooks
// g_pChitin's asserts as the rest of this file does.
// ---------------------------------------------------------------------------
// The weapon specialization table and the items/sprites for 0x71CEA0 and
// 0x71CC90

// The original CString constructor and the C2DArray layout, as tables.cpp
// builds them (CString::CString(LPCSTR) is 0x7FCC88, declared above).
// The original C2DArray: m_pNamesX 0x10, m_pNamesY 0x14, m_pArray 0x18,
// m_default 0x1C, m_nSizeX 0x20, m_nSizeY 0x22; 0x24 bytes.
constexpr size_t kC2DArraySize = 0x24;
// CRuleTables::m_tWeaponSpecialization sits at CRuleTables+0xBA4 and
// CInfGame's rule tables at CInfGame+0 (0x71CF58 reads game+0xBBC..0xBC6).
constexpr size_t kWeaponSpecializationOffset = 0xBA4;
constexpr size_t kOriginalGameSize = 0x1000;
constexpr uintptr_t kBaldurChitin = 0x8CF6DC;
constexpr size_t kObjectGameOffset = 0x1C54;

// Both sprites are zeroed CGameSprite blocks; the items are the original's
// CItem ctor (0x4E7840) objects over a parsed CResItem. The CResItem is
// flagged for the in-memory CDimm::InternalDemand shortcut (the original
// takes it for (dwFlags & 4) && !(dwFlags & 0x10) && (dwFlags & 0x20); ours
// for (dwFlags & 4) && (dwFlags & 0x10), the side-specific flags ui_misc.cpp
// documents), carries field_44 1 so Release never enters a critical section
// and a high m_nID so no resource file is touched.
constexpr size_t kSpriteBlockSize = 0x7800;
constexpr size_t kResFlagsOffset = 0x04;
constexpr size_t kResDataOffset = 0x08;
constexpr size_t kResSizeOffset = 0x14;
constexpr size_t kResField44Offset = 0x44;
constexpr size_t kResIdOffset = 0x4C;
constexpr size_t kItemResRefOffset = 0x0C;
constexpr size_t kSelectedWeaponAbilityOffset = 0x4BA6;
constexpr size_t kBaseFeatsOffset = 0x75C;
constexpr size_t kDamageBonusRightOffset = 0xA00;
constexpr size_t kDamageBonusLeftOffset = 0xA04;
constexpr size_t kDerivedSpellStatesOffset = 0xA0C;
constexpr size_t kTensersByte = kDerivedSpellStatesOffset + SPLSTATE_TENSERS_TRANSFORMATION / 8;
constexpr uint8_t kTensersBit = static_cast<uint8_t>(1u << (SPLSTATE_TENSERS_TRANSFORMATION % 8));

template <class T>
T GetAt(const uint8_t* at)
{
    T value;
    std::memcpy(&value, at, sizeof(T));
    return value;
}

template <class T>
void PutAt(uint8_t* at, T value)
{
    std::memcpy(at, &value, sizeof(T));
}

// A table as plain data: what our parse made of a 2DA text.
struct TableData {
    std::vector<std::string> namesX;
    std::vector<std::string> namesY;
    std::vector<std::string> cells;
    std::string defaultValue;
    int sizeX = 0;
    int sizeY = 0;
};

// Our C2DArray's members, read directly so that the fixture never depends on
// a function under test.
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
    auto* block = static_cast<uint32_t*>(OriginalNew(4 + 4 * texts.size()));
    block[0] = static_cast<uint32_t>(texts.size());
    for (size_t i = 0; i < texts.size(); ++i) {
        reinterpret_cast<OriginalCStringFn>(kOriginalCString)(&block[1 + i], nullptr, texts[i].c_str());
    }
    return Address(block + 1);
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

// A synthesized wspec.2da: row = proficiency, column 1 = the damage bonus.
// Row 0 is the unarmed column the lookup never reaches (nProficiency > 0 is
// required), rows 1..4 carry plain and negative values, 5..15 the int32
// extremes, the decimal overflow cases VC6 atol wraps and our atol saturates
// on, and text-to-number junk. The default is what an out-of-range
// proficiency gets.
const char kWeaponSpecializationTable[] = "2DA V1.0\r\n"
                                          "-3\r\n"
                                          "        ATTACKS DAMAGE\r\n"
                                          "0       0       0\r\n"
                                          "1       1       2\r\n"
                                          "2       2       -4\r\n"
                                          "3       3       7\r\n"
                                          "4       4\r\n"
                                          "5       5       +5\r\n"
                                          "6       6       2147483647\r\n"
                                          "7       7       -2147483648\r\n"
                                          "8       8       99999999999\r\n"
                                          "9       9       4294967296\r\n"
                                          "10      10      -2147483649\r\n"
                                          "11      11      32768\r\n"
                                          "12      12      -32769\r\n"
                                          "13      13      12abc\r\n"
                                          "14      14      -0\r\n";

struct WeaponTableFixture {
    CInfGame* oursGame = nullptr;
    uint8_t* originalGame = nullptr;
};

// Puts our g_pBaldurChitin back when the case ends.
struct OurBaldurChitinReset {
    ~OurBaldurChitinReset() { g_pBaldurChitin = nullptr; }
};

// Both sides' rule tables with the synthesized wspec table: ours through
// C2DArray::LoadText inside a zeroed CInfGame's CRuleTables, the original's
// laid out byte for byte in a zeroed game block g_pBaldurChitin reaches.
WeaponTableFixture MakeWeaponTable(CaseContext& ctx, const std::string& text)
{
    WeaponTableFixture f;
    auto* chitin = static_cast<unsigned char*>(::operator new(sizeof(CBaldurChitin)));
    std::memset(chitin, 0, sizeof(CBaldurChitin));
    auto* game = static_cast<unsigned char*>(::operator new(sizeof(CInfGame)));
    std::memset(game, 0, sizeof(CInfGame));
    f.oursGame = reinterpret_cast<CInfGame*>(game);
    C2DArray* table = new (&f.oursGame->m_ruleTables.m_tWeaponSpecialization) C2DArray();
    table->LoadText(CString(text.c_str()));
    reinterpret_cast<CBaldurChitin*>(chitin)->m_pObjectGame = f.oursGame;
    g_pBaldurChitin = reinterpret_cast<CBaldurChitin*>(chitin);

    const TableData data = DataOf(*table);
    ctx.SetInputs("building the original's weapon specialization table and g_pBaldurChitin");
    ctx.CallOriginal([&] {
        f.originalGame = OriginalBlock(kOriginalGameSize);
        uint8_t* at = f.originalGame + kWeaponSpecializationOffset;
        std::memset(at, 0, kC2DArraySize);
        FillOriginalTable(at, data);
        uint8_t* originalChitin = OriginalBlock(kObjectGameOffset + 4);
        const uint32_t gamePointer = Address(f.originalGame);
        std::memcpy(originalChitin + kObjectGameOffset, &gamePointer, 4);
        const uint32_t chitinPointer = Address(originalChitin);
        std::memcpy(reinterpret_cast<void*>(kBaldurChitin), &chitinPointer, 4);
    });
    return f;
}

// ---------------------------------------------------------------------------
// Item fixtures: one CItem per specification on each side.

// The synthesized ITM V2.0 resource: the 0x72-byte header, the ability array
// at 0x80 and the effect array at 0xF0, so a one- or two-ability item is
// fully inside the 0x100 bytes.
constexpr size_t kItemFileSize = 0x100;
constexpr uint32_t kItemAbilityOffset = 0x80;
constexpr uint32_t kItemEffectsOffset = 0xF0;

struct ItemSpec {
    uint16_t itemType;
    uint32_t itemFlags;
    uint16_t abilityType;
    uint16_t abilityCount;
};

std::vector<uint8_t> ItemFileBytes(const ItemSpec& spec)
{
    std::vector<uint8_t> bytes(kItemFileSize, 0);
    std::memcpy(bytes.data(), "ITM ", 4);
    std::memcpy(bytes.data() + 4, "V2.0", 4);
    std::memcpy(bytes.data() + 0x18, &spec.itemFlags, 4);
    std::memcpy(bytes.data() + 0x1C, &spec.itemType, 2);
    std::memcpy(bytes.data() + 0x64, &kItemAbilityOffset, 4);
    std::memcpy(bytes.data() + 0x68, &spec.abilityCount, 2);
    std::memcpy(bytes.data() + 0x6A, &kItemEffectsOffset, 4);
    ITEM_ABILITY ability {};
    ability.type = spec.abilityType;
    std::memcpy(bytes.data() + kItemAbilityOffset, &ability, sizeof(ability));
    ITEM_ABILITY second {}; // type 0, so GetAbility(1) returns NULL.
    std::memcpy(bytes.data() + kItemAbilityOffset + sizeof(ability), &second, sizeof(second));
    return bytes;
}

struct SpecializationItem {
    uint8_t* original = nullptr;
    CItem* ours = nullptr;
    uint8_t* originalRes = nullptr;
    CResItem* oursRes = nullptr;
};

SpecializationItem MakeSpecializationItem(CaseContext& ctx, const ItemSpec& spec, const std::string& resRef)
{
    const std::vector<uint8_t> bytes = ItemFileBytes(spec);
    uint8_t name[8] = {};
    std::memcpy(name, resRef.data(), resRef.size() < 8 ? resRef.size() : 8);
    uint8_t* blob = Leaked(ctx, bytes);

    SpecializationItem item;
    ctx.SetInputs("building the original's CItem/CResItem " + resRef);
    ctx.CallOriginal([&] {
        item.originalRes = OriginalBlock(kResItemSize);
        reinterpret_cast<ResItemCtorFn>(kResItemCtor)(item.originalRes, nullptr);
        reinterpret_cast<ParseFn>(kParse)(item.originalRes, nullptr, blob);
        const uint32_t flags = 0x04 | 0x20;
        const uint32_t data = Address(blob);
        const uint32_t size = static_cast<uint32_t>(bytes.size());
        const uint32_t field44 = 1;
        const uint32_t id = 0xFF000000u;
        std::memcpy(item.originalRes + kResFlagsOffset, &flags, 4);
        std::memcpy(item.originalRes + kResDataOffset, &data, 4);
        std::memcpy(item.originalRes + kResSizeOffset, &size, 4);
        std::memcpy(item.originalRes + kResField44Offset, &field44, 4);
        std::memcpy(item.originalRes + kResIdOffset, &id, 4);

        item.original = OriginalBlock(kItemSize);
        reinterpret_cast<ItemCtorFn>(kItemCtor)(item.original, nullptr);
        const uint32_t resPointer = Address(item.originalRes);
        std::memcpy(item.original + kItemResOffset, &resPointer, 4);
        std::memcpy(item.original + kItemResRefOffset, name, 8);
    });

    item.oursRes = new CResItem();
    item.oursRes->Parse(blob);
    item.oursRes->dwFlags = CRes::RES_FLAG_0x04 | CRes::RES_FLAG_0x10;
    item.oursRes->m_pData = blob;
    item.oursRes->nSize = static_cast<DWORD>(bytes.size());
    item.oursRes->field_18 = 0;
    item.oursRes->field_40 = 0;
    item.oursRes->field_44 = 1;
    item.oursRes->m_nID = 0xFF000000;
    item.oursRes->m_pDimmKeyTableEntry = nullptr;
    item.ours = new CItem();
    item.ours->pRes = item.oursRes;
    item.ours->cResRef = CResRef(resRef.c_str());
    return item;
}

// The feat whose counter sub_73D440 reads for a weapon item type, or 0 for
// the types that do not read one.
struct ItemTypeFeat {
    uint16_t itemType;
    uint32_t feat;
};
const ItemTypeFeat kItemTypeFeats[] = {
    { 15, 39 }, { 16, 57 }, { 19, 57 }, { 25, 38 }, { 26, 56 }, { 27, 53 }, { 29, 44 }, { 30, 44 },
    { 69, 18 }, { 57, 41 }, { 17, 54 }, { 22, 54 }, { 44, 54 }, { 18, 55 }, { 24, 55 }, { 20, 43 },
    { 21, 42 }, { 23, 40 },
};

uint32_t FeatForItemType(uint16_t itemType)
{
    for (const ItemTypeFeat& entry : kItemTypeFeats) {
        if (entry.itemType == itemType) {
            return entry.feat;
        }
    }
    return 0;
}

// The per-feat upgrade counters GetFeatValue reads, with both the original's
// byte offset and our member.
struct FeatCounterField {
    uint32_t feat;
    size_t originalOffset;
    uint8_t CCreatureFileHeader::*member;
};
const FeatCounterField kItemFeatCounters[] = {
    { 18, 0x78D, &CCreatureFileHeader::m_featBastardSword },
    { 38, 0x777, &CCreatureFileHeader::m_featAxe },
    { 39, 0x774, &CCreatureFileHeader::m_featBow },
    { 40, 0x779, &CCreatureFileHeader::m_featFlail },
    { 41, 0x77D, &CCreatureFileHeader::m_featGreatSword },
    { 42, 0x77B, &CCreatureFileHeader::m_featHammer },
    { 43, 0x77E, &CCreatureFileHeader::m_featLargeSword },
    { 44, 0x77A, &CCreatureFileHeader::m_featPolearm },
    { 53, 0x775, &CCreatureFileHeader::m_featCrossbow },
    { 54, 0x778, &CCreatureFileHeader::m_featMace },
    { 55, 0x776, &CCreatureFileHeader::m_featMissile },
    { 56, 0x77C, &CCreatureFileHeader::m_featQuarterStaff },
    { 57, 0x77F, &CCreatureFileHeader::m_featSmallBlade },
};

void SetFeatCounter(uint8_t* original, CGameSprite* ours, uint32_t feat, uint8_t value)
{
    for (const FeatCounterField& counter : kItemFeatCounters) {
        if (counter.feat == feat) {
            if (original != nullptr) {
                original[counter.originalOffset] = value;
            }
            if (ours != nullptr) {
                ours->m_baseStats.*(counter.member) = value;
            }
            return;
        }
    }
}

// Every feat present (so GetFeatValue reads the counter) and every counter
// zero but `feat`'s, so the specialization bonus comes from that counter
// alone. Either side may be null.
void SetAllFeats(uint8_t* original, CGameSprite* ours, uint32_t feat, uint8_t counter)
{
    for (int i = 0; i < 3; ++i) {
        if (original != nullptr) {
            PutAt<uint32_t>(original + kBaseFeatsOffset + 4 * i, 0xFFFFFFFFu);
        }
        if (ours != nullptr) {
            ours->m_baseStats.m_feats[i] = 0xFFFFFFFFu;
        }
    }
    if (feat != 0) {
        SetFeatCounter(original, ours, feat, counter);
    }
}

void SetTensersTransformation(uint8_t* original, CGameSprite* ours, bool tensers)
{
    if (!tensers) {
        return;
    }
    if (original != nullptr) {
        original[kTensersByte] |= kTensersBit;
    }
    if (ours != nullptr) {
        ours->m_derivedStats.m_spellStates.set(SPLSTATE_TENSERS_TRANSFORMATION);
    }
}

CGameSprite* NewOurSprite()
{
    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CGameSprite)));
    std::memset(storage, 0, sizeof(CGameSprite));
    return reinterpret_cast<CGameSprite*>(storage);
}

// The __fastcall pointer for the __thiscall (edx unused).
using WeaponSpecializationDamageFn = void(__fastcall*)(void* self, void* edx, void* item, int32_t bLeftHand);
constexpr uintptr_t kWeaponSpecializationDamage = 0x71CEA0;

// ---------------------------------------------------------------------------
// CGameSprite::sub_71CEA0 (0x71CEA0)

struct SpecializationInputs {
    int itemIndex; // -1: a NULL item
    uint32_t feat;
    uint8_t counter;
    bool tensers;
    int32_t bLeftHand;
    int32_t damageRight;
    int32_t damageLeft;
    uint16_t selectedWeaponAbility;
};

std::string Describe(const SpecializationInputs& in)
{
    return "item " + std::to_string(in.itemIndex) + ", feat " + std::to_string(in.feat) + " counter "
        + std::to_string(in.counter) + ", tenser's " + (in.tensers ? "on" : "off") + ", left hand "
        + std::to_string(in.bLeftHand) + ", damage right/left " + std::to_string(in.damageRight) + "/"
        + std::to_string(in.damageLeft) + ", ability " + std::to_string(in.selectedWeaponAbility);
}

// CGameSprite::sub_71CEA0 at 0x71CEA0, one weapon's specialization damage
// bonus into the right (bLeftHand 0) or left hand: the item's ability, its
// launcher (always NULL here: ability type 2 comes with launcher type 0),
// the sub_73D440 proficiency (item type to feat counter, the club clamp and
// Tenser's Transformation), then the wspec table's column-1 cell parsed with
// atol. Every item type sub_73D440 maps, every counter 0..15 (rows 0..15)
// and 200 (out of range, the default cell), a NULL item, a NULL ability,
// Tenser's Transformation on an unmapped and a mapped type, both hands and
// several starting damage bonuses; then --iterations random inputs. The two
// derived damage bonuses and each side's resource demand count after the call
// are compared.
void WeaponSpecializationDamage(CaseContext& ctx)
{
    ChitinRestore chitinRestore;
    OurBaldurChitinReset baldurReset;
    HookAsserts(ctx);
    MakeWeaponTable(ctx, kWeaponSpecializationTable);

    const ItemSpec specs[] = {
        { 0, 0, 1, 1 }, // long sword, proficiency 1
        { 28, 0, 1, 1 }, // club, proficiency 1 through the clamp
        { 15, 0, 1, 1 },
        { 1, 0, 1, 1 }, // unmapped: proficiency 0
        { 25, 0, 1, 1 },
        { 16, 0, 1, 2 }, // two abilities, so ability 1 exists (type 0)
        { 26, 0, 1, 1 },
        { 27, 0, 1, 1 },
        { 29, 0, 1, 1 },
        { 69, 0, 1, 1 },
        { 19, 0, 1, 1 },
        { 57, 0, 1, 1 },
        { 17, 0, 1, 1 },
        { 18, 0, 1, 1 },
        { 20, 0, 1, 1 },
        { 21, 0, 1, 1 },
        { 22, 0, 1, 1 },
        { 23, 0, 1, 1 },
        { 24, 0, 1, 1 },
        { 30, 0, 1, 1 },
        { 44, 0, 1, 1 },
        { 0, 0, 0, 1 }, // ability type 0: GetAbility returns NULL
        { 0, 0, 2, 1 }, // ability type 2, no launcher slot
    };

    std::vector<SpecializationItem> items;
    for (size_t i = 0; i < sizeof(specs) / sizeof(specs[0]); ++i) {
        char resRef[9] = {};
        std::snprintf(resRef, sizeof(resRef), "WSITEM%02u", static_cast<unsigned>(i));
        items.push_back(MakeSpecializationItem(ctx, specs[i], resRef));
    }

    uint8_t* original = nullptr;
    ctx.CallOriginal([&] { original = OriginalBlock(kSpriteBlockSize); });
    CGameSprite* ours = NewOurSprite();

    auto check = [&](const SpecializationInputs& in) {
        ctx.SetInputs(Describe(in));
        const SpecializationItem* item = in.itemIndex >= 0 ? &items[static_cast<size_t>(in.itemIndex)] : nullptr;
        uint32_t originalDemands = 0;
        int32_t originalBonus[2] = {};
        ctx.CallOriginal([&] {
            std::memset(original, 0, kSpriteBlockSize);
            PutAt<uint16_t>(original + kSelectedWeaponAbilityOffset, in.selectedWeaponAbility);
            PutAt<int32_t>(original + kDamageBonusRightOffset, in.damageRight);
            PutAt<int32_t>(original + kDamageBonusLeftOffset, in.damageLeft);
            SetAllFeats(original, nullptr, in.feat, in.counter);
            SetTensersTransformation(original, nullptr, in.tensers);
            uint8_t* originalItem = item != nullptr ? item->original : nullptr;
            reinterpret_cast<WeaponSpecializationDamageFn>(kWeaponSpecializationDamage)(original, nullptr,
                originalItem, in.bLeftHand);
            originalBonus[0] = GetAt<int32_t>(original + kDamageBonusRightOffset);
            originalBonus[1] = GetAt<int32_t>(original + kDamageBonusLeftOffset);
            if (item != nullptr) {
                originalDemands = GetAt<uint32_t>(item->originalRes + 0x40);
            }
        });

        std::memset(ours, 0, sizeof(CGameSprite));
        ours->m_equipment.m_selectedWeaponAbility = in.selectedWeaponAbility;
        ours->m_derivedStats.m_DamageBonusRight = in.damageRight;
        ours->m_derivedStats.m_DamageBonusLeft = in.damageLeft;
        SetAllFeats(nullptr, ours, in.feat, in.counter);
        SetTensersTransformation(nullptr, ours, in.tensers);
        CItem* ourItem = item != nullptr ? item->ours : nullptr;
        ours->sub_71CEA0(ourItem, in.bLeftHand);
        const int32_t oursBonus[2] = { ours->m_derivedStats.m_DamageBonusRight,
            ours->m_derivedStats.m_DamageBonusLeft };
        const uint32_t oursDemands = item != nullptr ? static_cast<uint32_t>(item->oursRes->field_40) : 0;

        ctx.CountInputs(1);
        const std::string originalText = std::to_string(originalBonus[0]) + "/" + std::to_string(originalBonus[1])
            + " demands " + std::to_string(originalDemands);
        const std::string oursText = std::to_string(oursBonus[0]) + "/" + std::to_string(oursBonus[1]) + " demands "
            + std::to_string(oursDemands);
        if (originalText != oursText) {
            ctx.Fail(ctx.Inputs(), originalText, oursText);
        }
    };

    for (size_t itemIndex = 0; itemIndex < items.size(); ++itemIndex) {
        const uint32_t feat = FeatForItemType(specs[itemIndex].itemType);
        SpecializationInputs in {};
        in.itemIndex = static_cast<int>(itemIndex);
        in.feat = feat;
        in.damageRight = 5;
        in.damageLeft = -2;
        if (feat == 0) {
            in.counter = 0;
            in.bLeftHand = 0;
            check(in);
            in.bLeftHand = 1;
            check(in);
        } else {
            for (uint8_t counter = 0; counter <= 15; ++counter) {
                in.counter = counter;
                in.bLeftHand = 0;
                check(in);
            }
            in.counter = 200;
            check(in);
            in.counter = 1;
            in.bLeftHand = 1;
            check(in);
        }
    }

    // A NULL item, a NULL ability and Tenser's Transformation at proficiency
    // 0 and 1.
    SpecializationInputs in {};
    in.itemIndex = -1;
    in.damageRight = 3;
    in.damageLeft = 4;
    in.bLeftHand = 0;
    check(in);
    in.bLeftHand = 1;
    check(in);

    in = SpecializationInputs {};
    in.itemIndex = 21; // ability type 0
    in.damageRight = 1;
    check(in);
    in.itemIndex = 22; // ability type 2
    check(in);
    in.itemIndex = 0;
    in.selectedWeaponAbility = 1; // out of range: NULL ability
    check(in);
    in.selectedWeaponAbility = 0;
    in.itemIndex = 3; // unmapped type, Tenser's lifts proficiency to 1
    in.tensers = true;
    check(in);
    in.itemIndex = 0;
    check(in);

    uint64_t state = ctx.seed ^ 0x71CEA0ull;
    auto next = [&]() { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };
    const uint8_t counterValues[] = { 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 200, 255 };
    for (int i = 0; i < ctx.iterations; ++i) {
        SpecializationInputs random {};
        random.itemIndex = static_cast<int>(next() % items.size());
        random.feat = FeatForItemType(specs[static_cast<size_t>(random.itemIndex)].itemType);
        random.counter = counterValues[next() % (sizeof(counterValues) / sizeof(counterValues[0]))];
        random.tensers = next() % 4 == 0;
        random.bLeftHand = static_cast<int32_t>(next() % 2);
        random.damageRight = static_cast<int32_t>(next() % 200) - 100;
        random.damageLeft = static_cast<int32_t>(next() % 200) - 100;
        random.selectedWeaponAbility = static_cast<uint16_t>(next() % 2);
        check(random);
    }
}
} // namespace

ORACLE_CASE("items/res_item_parse", ResItemParse);
ORACLE_CASE("items/tier_upgrade", TierUpgrade);
ORACLE_CASE("items/use_count_roll", UseCountRoll);
ORACLE_CASE("items/ctor", ItemConstructor);
ORACLE_CASE("items/offhand_damage_bonus", OffhandDamageBonus);
ORACLE_CASE("items/weapon_specialization_damage", WeaponSpecializationDamage);

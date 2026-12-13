// CGameArea::SetNight (0x4781B0), the original's against ours: the night half
// of the day/night ambient swap, run on a constructed area.
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Fixtures. SetNight reads the area only (offset comments of CGameArea.h, all
// confirmed against the exe's 0x4781B0): the two ambient CSounds (day at
// +0x8BC, night at +0x920, 0x64 bytes each: CResHelper's bLoading +0x4, pRes
// +0x8, cResRef +0xC, then CSound's m_nLooping +0x48, m_nChannel +0x40,
// m_nArea +0x60, ...), the sound header (m_nightAmbient +0x98,
// m_nightAmbientExtended +0xA0, the DWORD m_nightAmbientVolume +0xA8), the
// ambient volumes (+0x984 BYTE, +0x986 WORD day, +0x988 WORD night) and
// CInfinity at +0x4CC (m_areaType +0x158, m_renderDayNightCode +0x15A,
// m_dayLightIntensity +0x15C, m_requestDayNightCode +0x15D,
// m_bMovieBroadcast +0x19B, m_rgbTimeOfDayGlobalLighting +0x1B6,
// m_rgbTimeOfDayRainColor +0x1BA; relaying CInfinity::SetNight 0x5D1840).
//
// The exe's body, from the disassembly: Stop the day sound (0x7AA910); store
// the WORD at +0xA8 into +0x988 (0x4781C3/0x4781D2); if the night sound does
// not report playing (IsSoundPlaying 0x7A9AE0), take CDimm::GetMemoryAmount
// (0x786390, through g_pChitin+0x542) and pick the header resref from +0x98
// when it answers 1, from +0xA0 otherwise (a CResRef temp built by 0x78A9D0
// upper-cases the eight bytes); if that resref differs from the sound's own
// (+0x92C), cancel a loading request (CRes::CancelRequest 0x77E370),
// GetResObject the new ref (0x786DF0, type 4) and either Request it
// (0x77E610) and assign it, or clear pRes and the ref; then, when the ref is
// non-empty, SetLoopingFlag(1) 0x7AA690, SetChannel(1, this) 0x7AA4B0,
// SetVolume(nightVolume*ambientVolume/100) 0x7AA730 and Play(FALSE) 0x7A9B10;
// finally relay CInfinity::SetNight when the area type carries bit 1.
//
// The resource manager. The resref SetResRef resolves goes through
// CDimm::GetResObject -> CDimmKeyTable::FindKey, so both sides' CDimm carries
// a hand-built key table (CDimm+0x24C, i.e. chitin+0x78E: m_nEntries at +0xC,
// m_pEntries at +0x10; entry 0x18 bytes: resRef 0, pRes 8, nID 0xC, field_10
// 0x10, nResType 0x12, bUpdated 0x14). Every entry of the table holds the
// resref under test and points at the prepared CResWave, so FindKey matches at
// whichever index its Hash picks - the case does not reproduce the hash. An
// input whose resolved ref the table does not hold gets the dummy key instead
// (FindKey then walks the table and gives up, as it does for a resource the
// game does not ship); the original's warning path on that miss calls
// g_pChitin->TranslateType through the chitin's vtable, whose zeroed block has
// none, so a hook table of no-ops stands in (the warning's text is discarded,
// so the extension's content is not observable).
//
// The prepared CResWave (its constructor is not run: Request and
// CancelRequest read only fields) is zeroed with field_44 and m_nID
// 0xFF000000 (the resfile path is skipped). CDimm::Request's list work runs
// only when field_44 == 0 && field_40 == 0, so a fresh resource gets
// field_44 = 1 (Request: 1 -> 2) and a sound that already holds the resource
// (CRes::CancelRequest's arm, bLoading 1) gets field_44 = 3 (CancelRequest:
// 3 -> 2, then Request: 2 -> 3), which keeps both out of the critical section.
// An input that resolves nothing leaves the count alone.
//
// The mixer. CSound's members all guard on the CSoundMixer static
// (CSound::m_pSoundMixer, the original's at 0x9060EC): Stop, SetVolume and
// SetChannel return early while m_bMixerInitialized (+0x3C) is 0,
// IsSoundPlaying answers FALSE with no pSoundBuffer, and Play returns early
// while field_C0 has bit 0 clear. Both sides' static points at a zeroed
// CSoundMixer block, so the case exercises those guards and never a voice.
// The channel/voice arm (an initialized mixer, a buffer and the computed
// volume reaching DirectSound) needs the mixer's channel array and is not
// reachable from a driver-less fixture.
//
// Both sides' chitin is a zeroed block, the original's from its operator new,
// with g_pChitin (0x8CF6D8) and g_pBaldurChitin (0x8CF6DC) pointing at it,
// dwPlatformId (+0xFA) and CDimm::dwTotalPhysicalMemory (+0x620, pack(2)
// offsets) filled per input: CDimm::GetMemoryAmount picks the branch from
// those two numbers. Ours is restored when the case ends; the runner restores
// the original's .data before every case.
//
// Ours is zeroed CGameArea storage (its constructor reaches the engine), with
// the same members written by name; the members are compared by name, not
// offset. The two header resrefs are always different, so the memory-amount
// branch decides every input's outcome: one arm resolves "AMBNIGHT", the
// other "AMBNGHT2" (or clears the ref, when the table holds neither).
//
// Calling convention (objdump of the vanilla exe): __thiscall, plain ret.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CDimmKeyTable.h"
#include "CGameArea.h"
#include "CResWave.h"
#include "CSound.h"
#include "CSoundMixer.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/registry.h"

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <new>
#include <string>
#include <vector>

namespace {

// operator new (0x7FC95B): __cdecl, the size at [esp+4], plain ret.
using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;

// CGameArea::SetNight (0x4781B0): this in ecx, no arguments, plain ret.
using SetNightFn = void(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kSetNight = 0x4781B0;

// The original's globals (.data, restored by the runner before every case):
// g_pChitin, g_pBaldurChitin and the CSoundMixer static the CSound members
// read. CChitin's cDimm sits at +0x542 (pack(2)); its key table at +0x24C.
constexpr uintptr_t kOriginalChitin = 0x8CF6D8;
constexpr uintptr_t kOriginalBaldurChitin = 0x8CF6DC;
constexpr uintptr_t kOriginalSoundMixer = 0x9060EC;
constexpr size_t kChitinPlatformId = 0xFA; // CChitin::dwPlatformId
constexpr size_t kChitinDimm = 0x542;
constexpr size_t kChitinKeyTable = kChitinDimm + 0x24C;
constexpr size_t kDimmMemory = 0xDE; // CDimm::dwTotalPhysicalMemory
constexpr size_t kChitinSize = 0x2000;
constexpr size_t kChitinVtableSlots = 64;
constexpr size_t kMixerSize = 0x100;

// CGameArea offsets in the exe.
constexpr size_t kAreaSize = 0x990;
constexpr size_t kSounds = 0x8BC; // m_sndAmbientDay; the night one is 0x64 on
constexpr size_t kSoundSize = 0x64;
constexpr size_t kNightHeader = 0x98; // CAreaSoundsAndMusic::m_nightAmbient
constexpr size_t kNightHeaderExtended = 0xA0;
constexpr size_t kNightHeaderVolume = 0xA8; // DWORD, stored as a WORD
constexpr size_t kAmbientVolume = 0x984; // BYTE
constexpr size_t kDayVolume = 0x986; // WORD
constexpr size_t kNightVolume = 0x988; // WORD
constexpr size_t kInfinity = 0x4CC;
constexpr size_t kInfAreaType = 0x158;
constexpr size_t kInfRenderCode = 0x15A;
constexpr size_t kInfIntensity = 0x15C;
constexpr size_t kInfRequestCode = 0x15D;
constexpr size_t kInfMovieBroadcast = 0x19B;
constexpr size_t kInfGlobalLight = 0x1B6;
constexpr size_t kInfRainColor = 0x1BA;

// CSound's members (exe offsets, also this build's: CSound.h's comments).
constexpr size_t kSoundBLoading = 0x4;
constexpr size_t kSoundPRes = 0x8;
constexpr size_t kSoundResRef = 0xC;

// CRes (base of CResWave): dwFlags 4, m_pData 8, nSize 0x14, field_18 0x18,
// field_40 0x40, field_44 0x44, m_nID 0x4C.
constexpr size_t kResSize = 0x68;
constexpr size_t kResField44 = 0x44;
constexpr size_t kResId = 0x4C;
constexpr uint32_t kResIdSkip = 0xFF000000u;

// The key table entry (0x18 bytes); the table's m_nEntries is +0xC and
// m_pEntries +0x10 from the table.
constexpr size_t kKeyEntries = 64;
constexpr size_t kKeyEntrySize = 0x18;
constexpr size_t kKeyEntryPRes = 0x8;
constexpr size_t kKeyEntryId = 0xC;
constexpr size_t kKeyEntryField10 = 0x10;
constexpr size_t kKeyEntryResType = 0x12;
constexpr size_t kKeyEntryUpdated = 0x14;
constexpr uint16_t kWaveResType = 4;
const char* const kDummyKey = "ZZZZZZZZ";

// dwPlatformId's VER_PLATFORM_WIN32_NT.
constexpr uint32_t kPlatformNt = 2;

void* g_chitinVtable[kChitinVtableSlots];

// g_pChitin->TranslateType(USHORT, CString&): __thiscall, `ret 8`. The miss
// warning discards what it appends, so the no-op only has to survive.
void __fastcall TranslateTypeNoOp(void* self, void* edx, uint32_t nResType, void* sExt)
{
    (void)self;
    (void)edx;
    (void)nResType;
    (void)sExt;
}

void BuildChitinVtable()
{
    for (void*& slot : g_chitinVtable) {
        slot = reinterpret_cast<void*>(&TranslateTypeNoOp);
    }
}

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

void Write8(uint8_t* at, size_t offset, uint8_t value)
{
    at[offset] = value;
}

void Write16(uint8_t* at, size_t offset, uint16_t value)
{
    std::memcpy(at + offset, &value, 2);
}

void Write32(uint8_t* at, size_t offset, uint32_t value)
{
    std::memcpy(at + offset, &value, 4);
}

uint8_t Read8(const uint8_t* at, size_t offset)
{
    return at[offset];
}

uint16_t Read16(const uint8_t* at, size_t offset)
{
    uint16_t value;
    std::memcpy(&value, at + offset, 2);
    return value;
}

uint32_t Read32(const uint8_t* at, size_t offset)
{
    uint32_t value;
    std::memcpy(&value, at + offset, 4);
    return value;
}

// The eight bytes of a resref, NUL-padded, verbatim (no upper-casing: the
// body's own CResRef temp and ours decide that).
void NameBytes(uint8_t* at, const std::string& name)
{
    std::memset(at, 0, 8);
    std::memcpy(at, name.data(), name.size() < 8 ? name.size() : 8);
}

std::string UpperName(const std::string& name)
{
    std::string upper = name;
    for (char& c : upper) {
        if (c > '`' && c < '{') {
            c = static_cast<char>(c - 'a' + 'A');
        }
    }
    return upper;
}

std::string Hex(uint32_t value)
{
    char text[16];
    std::snprintf(text, sizeof(text), "0x%X", value);
    return text;
}

// CDimm::GetMemoryAmount (0x786390): 2 when the machine is tight, 1 for the
// middle band, 0 otherwise; the band depends on dwPlatformId.
int MemoryAmount(uint32_t platformId, uint32_t physical)
{
    if (platformId == kPlatformNt) {
        if (physical < 23u * 1024u * 1024u) {
            return 2;
        }
        if (physical < 31u * 1024u * 1024u) {
            return 1;
        }
    } else {
        if (physical < 15u * 1024u * 1024u) {
            return 2;
        }
        if (physical < 23u * 1024u * 1024u) {
            return 1;
        }
    }
    return 0;
}

// ---------------------------------------------------------------------------
// Fields compared one line at a time, so a mismatch names the field.

struct Fields {
    std::string text;
    void Add(const std::string& name, uint32_t value) { text += name + " " + Hex(value) + "\n"; }
    void AddBytes(const std::string& name, const uint8_t* bytes, size_t size)
    {
        std::string hex;
        char byte[4];
        for (size_t i = 0; i < size; ++i) {
            std::snprintf(byte, sizeof(byte), "%02X", static_cast<unsigned>(bytes[i]));
            hex += byte;
        }
        text += name + " " + hex + "\n";
    }
};

void CompareFields(CaseContext& ctx, const Fields& original, const Fields& ours)
{
    size_t a = 0;
    size_t b = 0;
    while (a < original.text.size() || b < ours.text.size()) {
        const size_t endA = original.text.find('\n', a);
        const size_t endB = ours.text.find('\n', b);
        const std::string lineA = a < original.text.size()
            ? original.text.substr(a, endA == std::string::npos ? std::string::npos : endA - a)
            : std::string();
        const std::string lineB = b < ours.text.size()
            ? ours.text.substr(b, endB == std::string::npos ? std::string::npos : endB - b)
            : std::string();
        if (lineA != lineB) {
            ctx.Fail(ctx.Inputs(), lineA, lineB);
        }
        a = endA == std::string::npos ? original.text.size() : endA + 1;
        b = endB == std::string::npos ? ours.text.size() : endB + 1;
    }
}

// Every CSound member, by name, from an original CSound (item_ctors' list).
void OriginalSoundFields(Fields& f, const std::string& prefix, const uint8_t* sound, const uint8_t* prepared)
{
    f.Add(prefix + "bLoading", Read32(sound, 0x4));
    f.Add(prefix + "pRes == prepared", Read32(sound, 0x8) == Address(prepared) ? 1u : 0u);
    f.AddBytes(prefix + "cResRef", sound + 0xC, 8);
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
        f.Add(prefix + m.name, Read32(sound, m.offset));
    }
}

void OursSoundFields(Fields& f, const std::string& prefix, const CSound& sound, const CResWave* prepared)
{
    f.Add(prefix + "bLoading", static_cast<uint32_t>(sound.bLoading));
    f.Add(prefix + "pRes == prepared", sound.pRes == prepared ? 1u : 0u);
    f.AddBytes(prefix + "cResRef", sound.cResRef.GetResRef(), 8);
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

// ---------------------------------------------------------------------------
// The fixture

struct Fixture {
    uint8_t* originalChitin = nullptr;
    uint8_t* originalEntries = nullptr;
    uint8_t* originalPrepared = nullptr;
    uint8_t* originalArea = nullptr;
    CBaldurChitin* oursChitin = nullptr;
    CDimmKeyTableEntry* oursEntries = nullptr;
    CResWave* oursPrepared = nullptr;
    CGameArea* oursArea = nullptr;
};

// Puts our globals back when the case ends, however it ends.
struct GlobalsRestore {
    CChitin* chitin = g_pChitin;
    CBaldurChitin* baldurChitin = g_pBaldurChitin;
    CSoundMixer* mixer = CSound::m_pSoundMixer;
    ~GlobalsRestore()
    {
        g_pChitin = chitin;
        g_pBaldurChitin = baldurChitin;
        CSound::m_pSoundMixer = mixer;
    }
};

// One chitin block per side with both globals pointing at it, the key table
// and a zeroed CSoundMixer reached through the CSound static.
Fixture MakeFixture(CaseContext& ctx)
{
    Fixture f;
    BuildChitinVtable();

    auto* chitinStorage = static_cast<uint8_t*>(::operator new(sizeof(CBaldurChitin)));
    std::memset(chitinStorage, 0, sizeof(CBaldurChitin));
    f.oursChitin = reinterpret_cast<CBaldurChitin*>(chitinStorage);
    g_pChitin = reinterpret_cast<CChitin*>(chitinStorage);
    g_pBaldurChitin = f.oursChitin;
    f.oursEntries = new CDimmKeyTableEntry[kKeyEntries]();
    g_pChitin->cDimm.m_cKeyTable.m_nEntries = static_cast<int>(kKeyEntries);
    g_pChitin->cDimm.m_cKeyTable.m_pEntries = f.oursEntries;
    auto* mixerStorage = static_cast<uint8_t*>(::operator new(sizeof(CSoundMixer)));
    std::memset(mixerStorage, 0, sizeof(CSoundMixer));
    CSound::m_pSoundMixer = reinterpret_cast<CSoundMixer*>(mixerStorage);

    // Leaked: the case restores the globals itself and never destructs them.
    f.oursPrepared = static_cast<CResWave*>(::operator new(sizeof(CResWave)));
    std::memset(f.oursPrepared, 0, sizeof(CResWave));
    auto* areaStorage = static_cast<uint8_t*>(::operator new(sizeof(CGameArea)));
    std::memset(areaStorage, 0, sizeof(CGameArea));
    f.oursArea = reinterpret_cast<CGameArea*>(areaStorage);

    ctx.SetInputs("building both chitins, key tables and mixers");
    ctx.CallOriginal([&] {
        f.originalChitin = OriginalBlock(kChitinSize);
        Write32(f.originalChitin, 0, Address(g_chitinVtable));
        const uint32_t chitin = Address(f.originalChitin);
        std::memcpy(reinterpret_cast<void*>(kOriginalChitin), &chitin, 4);
        std::memcpy(reinterpret_cast<void*>(kOriginalBaldurChitin), &chitin, 4);
        f.originalEntries = OriginalBlock(kKeyEntries * kKeyEntrySize);
        uint8_t* table = f.originalChitin + kChitinKeyTable;
        Write32(table, 0xC, static_cast<uint32_t>(kKeyEntries));
        Write32(table, 0x10, Address(f.originalEntries));
        uint8_t* mixer = OriginalBlock(kMixerSize);
        std::memcpy(reinterpret_cast<void*>(kOriginalSoundMixer), &mixer, 4);
        f.originalPrepared = OriginalBlock(kResSize);
        f.originalArea = OriginalBlock(kAreaSize);
    });
    return f;
}

// Every entry of a side's key table names `key` and holds that side's
// prepared resource, so FindKey matches at the index its hash picks.
void InstallOriginalLookup(const Fixture& f, const std::string& key)
{
    uint8_t name[8];
    NameBytes(name, key);
    for (size_t i = 0; i < kKeyEntries; ++i) {
        uint8_t* entry = f.originalEntries + i * kKeyEntrySize;
        std::memcpy(entry, name, 8);
        Write32(entry, kKeyEntryPRes, Address(f.originalPrepared));
        Write32(entry, kKeyEntryId, kResIdSkip);
        Write16(entry, kKeyEntryField10, 0);
        Write16(entry, kKeyEntryResType, kWaveResType);
        Write32(entry, kKeyEntryUpdated, 0);
    }
}

void InstallOursLookup(const Fixture& f, const std::string& key)
{
    const CResRef name(key.c_str());
    for (size_t i = 0; i < kKeyEntries; ++i) {
        CDimmKeyTableEntry& entry = f.oursEntries[i];
        entry.resRef = name;
        entry.pRes = f.oursPrepared;
        entry.nID = kResIdSkip;
        entry.field_10 = 0;
        entry.nResType = kWaveResType;
        entry.bUpdated = 0;
    }
}

// ---------------------------------------------------------------------------
// One input

struct Input {
    uint32_t platformId = kPlatformNt;
    uint32_t physical = 0;
    std::string nightRef = "AMBNIGHT";
    std::string extRef = "AMBNGHT2";
    std::string startRef = "";
    bool startRequested = false; // pRes = prepared, bLoading 1, count 3
    bool tableHasRef = true; // false: the table holds the dummy key
    uint32_t headerVolume = 0x00010005;
    uint8_t ambientVolume = 0x50;
    uint16_t startVolume = 0;
    uint16_t areaType = 0;
    uint8_t renderCode = 0;
    uint8_t requestCode = 0;
    uint8_t intensity = 0;
    uint32_t globalLight = 0;
    uint32_t rainColor = 0;
    bool movieBroadcast = false;
    std::string name;
};

void RunInput(CaseContext& ctx, Fixture& f, const Input& in)
{
    const int memory = MemoryAmount(in.platformId, in.physical);
    const std::string resolved = UpperName(memory == 1 ? in.nightRef : in.extRef);
    const std::string key = in.tableHasRef && !resolved.empty() ? resolved : std::string(kDummyKey);

    ctx.SetInputs(in.name + " platform " + Hex(in.platformId) + " physical " + Hex(in.physical) + " (amount "
        + std::to_string(memory) + ") night \"" + in.nightRef + "\" extended \"" + in.extRef + "\" start \""
        + in.startRef + "\"" + (in.startRequested ? " requested" : "") + (in.tableHasRef ? "" : " absent")
        + " header volume " + Hex(in.headerVolume) + " ambient volume " + Hex(in.ambientVolume)
        + " area type " + Hex(in.areaType));

    InstallOriginalLookup(f, key);
    InstallOursLookup(f, key);

    // CDimm::Request's list work runs only while field_44 (and field_40) is
    // zero; a count of 1 (Request: 1 -> 2) or 3 for a sound that already
    // holds the resource (CancelRequest: 3 -> 2, then Request: 2 -> 3) keeps
    // both out of the critical section. m_nID's top bits keep the resfile
    // path out.
    const uint32_t preparedCount = in.startRequested ? 3 : 1;
    Write32(f.originalPrepared, kResField44, preparedCount);
    Write32(f.originalPrepared, kResId, kResIdSkip);
    f.oursPrepared->field_44 = static_cast<int>(preparedCount);
    f.oursPrepared->m_nID = kResIdSkip;

    // The chitin's memory answer, then the sound header, the sounds and the
    // infinity.
    Write32(f.originalChitin, kChitinPlatformId, in.platformId);
    Write32(f.originalChitin, kChitinDimm + kDimmMemory, in.physical);
    f.oursChitin->dwPlatformId = in.platformId;
    f.oursChitin->cDimm.dwTotalPhysicalMemory = in.physical;

    NameBytes(f.originalArea + kNightHeader, in.nightRef);
    NameBytes(f.originalArea + kNightHeaderExtended, in.extRef);
    NameBytes(f.oursArea->m_headerSound.m_nightAmbient, in.nightRef);
    NameBytes(f.oursArea->m_headerSound.m_nightAmbientExtended, in.extRef);
    Write32(f.originalArea, kNightHeaderVolume, in.headerVolume);
    f.oursArea->m_headerSound.m_nightAmbientVolume = in.headerVolume;
    Write8(f.originalArea, kAmbientVolume, in.ambientVolume);
    f.oursArea->m_sndAmbientVolume = in.ambientVolume;
    Write16(f.originalArea, kNightVolume, in.startVolume);
    f.oursArea->m_sndAmbientNightVolume = in.startVolume;

    std::memset(f.originalArea + kSounds, 0, 2 * kSoundSize);
    std::memset(&f.oursArea->m_sndAmbientDay, 0, sizeof(CSound));
    std::memset(&f.oursArea->m_sndAmbientNight, 0, sizeof(CSound));
    uint8_t startName[8];
    NameBytes(startName, UpperName(in.startRef));
    std::memcpy(f.originalArea + kSounds + kSoundSize + kSoundResRef, startName, 8);
    f.oursArea->m_sndAmbientNight.cResRef = CResRef(UpperName(in.startRef).c_str());
    if (in.startRequested) {
        Write32(f.originalArea, kSounds + kSoundSize + kSoundPRes, Address(f.originalPrepared));
        Write32(f.originalArea, kSounds + kSoundSize + kSoundBLoading, 1);
        f.oursArea->m_sndAmbientNight.pRes = f.oursPrepared;
        f.oursArea->m_sndAmbientNight.bLoading = TRUE;
    }

    Write16(f.originalArea, kInfinity + kInfAreaType, in.areaType);
    f.oursArea->m_cInfinity.m_areaType = in.areaType;
    Write8(f.originalArea, kInfinity + kInfRenderCode, in.renderCode);
    f.oursArea->m_cInfinity.m_renderDayNightCode = in.renderCode;
    Write8(f.originalArea, kInfinity + kInfRequestCode, in.requestCode);
    f.oursArea->m_cInfinity.m_requestDayNightCode = in.requestCode;
    Write8(f.originalArea, kInfinity + kInfIntensity, in.intensity);
    f.oursArea->m_cInfinity.m_dayLightIntensity = in.intensity;
    Write8(f.originalArea, kInfinity + kInfMovieBroadcast, in.movieBroadcast ? 1 : 0);
    f.oursArea->m_cInfinity.m_bMovieBroadcast = in.movieBroadcast ? 1 : 0;
    Write32(f.originalArea, kInfinity + kInfGlobalLight, in.globalLight);
    f.oursArea->m_cInfinity.m_rgbTimeOfDayGlobalLighting = in.globalLight;
    Write32(f.originalArea, kInfinity + kInfRainColor, in.rainColor);
    f.oursArea->m_cInfinity.m_rgbTimeOfDayRainColor = in.rainColor;

    ctx.CallOriginal([&] { reinterpret_cast<SetNightFn>(kSetNight)(f.originalArea, nullptr); });
    f.oursArea->SetNight();
    ctx.CountInputs(1);

    Fields originalFields;
    OriginalSoundFields(originalFields, "day.", f.originalArea + kSounds, f.originalPrepared);
    OriginalSoundFields(originalFields, "night.", f.originalArea + kSounds + kSoundSize, f.originalPrepared);
    originalFields.Add("m_sndAmbientVolume", Read8(f.originalArea, kAmbientVolume));
    originalFields.Add("m_sndAmbientDayVolume", Read16(f.originalArea, kDayVolume));
    originalFields.Add("m_sndAmbientNightVolume", Read16(f.originalArea, kNightVolume));
    originalFields.Add("m_cInfinity.m_areaType", Read16(f.originalArea, kInfinity + kInfAreaType));
    originalFields.Add("m_cInfinity.m_renderDayNightCode", Read8(f.originalArea, kInfinity + kInfRenderCode));
    originalFields.Add("m_cInfinity.m_dayLightIntensity", Read8(f.originalArea, kInfinity + kInfIntensity));
    originalFields.Add("m_cInfinity.m_requestDayNightCode", Read8(f.originalArea, kInfinity + kInfRequestCode));
    originalFields.Add("m_cInfinity.m_bMovieBroadcast", Read8(f.originalArea, kInfinity + kInfMovieBroadcast));
    originalFields.Add("m_cInfinity.m_rgbTimeOfDayGlobalLighting", Read32(f.originalArea, kInfinity + kInfGlobalLight));
    originalFields.Add("m_cInfinity.m_rgbTimeOfDayRainColor", Read32(f.originalArea, kInfinity + kInfRainColor));
    originalFields.Add("prepared.field_44", Read32(f.originalPrepared, kResField44));

    Fields oursFields;
    OursSoundFields(oursFields, "day.", f.oursArea->m_sndAmbientDay, f.oursPrepared);
    OursSoundFields(oursFields, "night.", f.oursArea->m_sndAmbientNight, f.oursPrepared);
    oursFields.Add("m_sndAmbientVolume", f.oursArea->m_sndAmbientVolume);
    oursFields.Add("m_sndAmbientDayVolume", f.oursArea->m_sndAmbientDayVolume);
    oursFields.Add("m_sndAmbientNightVolume", f.oursArea->m_sndAmbientNightVolume);
    oursFields.Add("m_cInfinity.m_areaType", f.oursArea->m_cInfinity.m_areaType);
    oursFields.Add("m_cInfinity.m_renderDayNightCode", f.oursArea->m_cInfinity.m_renderDayNightCode);
    oursFields.Add("m_cInfinity.m_dayLightIntensity", f.oursArea->m_cInfinity.m_dayLightIntensity);
    oursFields.Add("m_cInfinity.m_requestDayNightCode", f.oursArea->m_cInfinity.m_requestDayNightCode);
    oursFields.Add("m_cInfinity.m_bMovieBroadcast", f.oursArea->m_cInfinity.m_bMovieBroadcast);
    oursFields.Add("m_cInfinity.m_rgbTimeOfDayGlobalLighting",
        f.oursArea->m_cInfinity.m_rgbTimeOfDayGlobalLighting);
    oursFields.Add("m_cInfinity.m_rgbTimeOfDayRainColor", f.oursArea->m_cInfinity.m_rgbTimeOfDayRainColor);
    oursFields.Add("prepared.field_44", f.oursPrepared->field_44);

    CompareFields(ctx, originalFields, oursFields);
}

// ---------------------------------------------------------------------------
// The case

struct MemorySet {
    uint32_t platformId;
    uint32_t physical;
};

// Both of GetMemoryAmount's platforms, at every threshold's edge and away
// from it (0x1700000 is 23 MB, 0x1F00000 is 31 MB, 0xF00000 is 15 MB).
const MemorySet kMemories[] = {
    { kPlatformNt, 0 },
    { kPlatformNt, 0x16FFFFF },
    { kPlatformNt, 0x1700000 },
    { kPlatformNt, 0x1EFFFFF },
    { kPlatformNt, 0x1F00000 },
    { kPlatformNt, 0xFFFFFFFF },
    { 1, 0 },
    { 1, 0xEFFFFF },
    { 1, 0xF00000 },
    { 1, 0x16FFFFF },
    { 1, 0x1700000 },
};

void SetNightCase(CaseContext& ctx)
{
    GlobalsRestore restore;
    Fixture f = MakeFixture(ctx);

    std::vector<Input> inputs;

    // The branch and the play block: both header refs resolve (different
    // values), the sound's own ref starts empty, at either of them, or at a
    // third name the body must replace.
    for (const MemorySet& memory : kMemories) {
        for (const uint16_t areaType : { uint16_t { 0 }, uint16_t { 2 } }) {
            for (const char* startRef : { "", "AMBNIGHT", "AMBNGHT2", "STALE001" }) {
                Input in;
                in.platformId = memory.platformId;
                in.physical = memory.physical;
                in.startRef = startRef;
                in.areaType = areaType;
                in.name = "branch";
                inputs.push_back(in);
            }
        }
    }

    // The resref the branch resolves is not in the table: pRes and the ref
    // are cleared (the original's FindKey gives up after the walk).
    for (const MemorySet& memory : kMemories) {
        for (const char* startRef : { "", "STALE001" }) {
            Input in;
            in.platformId = memory.platformId;
            in.physical = memory.physical;
            in.startRef = startRef;
            in.tableHasRef = false;
            in.name = "absent";
            inputs.push_back(in);
        }
    }

    // CRes::CancelRequest's arm: the sound already holds the prepared
    // resource with bLoading set, and the header names another one.
    for (const MemorySet& memory : kMemories) {
        for (const char* startRef : { "STALE001", "AMBNIGHT" }) {
            Input in;
            in.platformId = memory.platformId;
            in.physical = memory.physical;
            in.startRef = startRef;
            in.startRequested = true;
            in.name = "cancel";
            inputs.push_back(in);
        }
    }

    // Empty header resrefs: SetResRef takes the empty arm (pRes and the ref
    // cleared, no lookup) and the play block is skipped.
    for (const uint16_t areaType : { uint16_t { 0 }, uint16_t { 2 } }) {
        for (const char* startRef : { "", "AMBNIGHT" }) {
            Input in;
            in.nightRef = "";
            in.extRef = "";
            in.platformId = kPlatformNt;
            in.physical = 0x1700000;
            in.startRef = startRef;
            in.areaType = areaType;
            in.name = "empty";
            inputs.push_back(in);
        }
    }

    // One header ref empty, one named: the branch decides which arm runs.
    for (const MemorySet& memory : kMemories) {
        for (const char* startRef : { "", "AMBNIGHT" }) {
            Input in;
            in.platformId = memory.platformId;
            in.physical = memory.physical;
            in.nightRef = "";
            in.extRef = "AMBNGHT2";
            in.startRef = startRef;
            in.name = "night-empty";
            inputs.push_back(in);
            in.nightRef = "AMBNIGHT";
            in.extRef = "";
            in.name = "extended-empty";
            inputs.push_back(in);
        }
    }

    // Lower-case header resrefs: the CResRef temp upper-cases them before the
    // table lookup and before the compare with the sound's own ref.
    for (const MemorySet& memory : kMemories) {
        Input in;
        in.platformId = memory.platformId;
        in.physical = memory.physical;
        in.nightRef = "ambnight";
        in.extRef = "Ambnght2";
        in.startRef = "AMBNIGHT";
        in.name = "lowercase";
        inputs.push_back(in);
    }

    // The volume store: the DWORD header field truncates to the WORD member,
    // and the ambient BYTE is only read by the volume formula.
    for (const uint32_t headerVolume : { 0u, 1u, 0xFFFFu, 0x10005u, 0xABCD0007u }) {
        for (const uint8_t ambientVolume : { uint8_t { 0 }, uint8_t { 1 }, uint8_t { 100 }, uint8_t { 0xFF } }) {
            Input in;
            in.platformId = kPlatformNt;
            in.physical = 0;
            in.headerVolume = headerVolume;
            in.ambientVolume = ambientVolume;
            in.startVolume = 0x1234;
            in.startRef = "AMBNIGHT";
            in.name = "volume";
            inputs.push_back(in);
        }
    }

    // CInfinity::SetNight's unconditional store and the area-type guard.
    for (const uint16_t areaType : { uint16_t { 0 }, uint16_t { 1 }, uint16_t { 2 }, uint16_t { 3 },
             uint16_t { 0x40 }, uint16_t { 0x42 }, uint16_t { 0xFFFF } }) {
        Input in;
        in.platformId = kPlatformNt;
        in.physical = 0x1700000;
        in.areaType = areaType;
        in.startRef = "AMBNIGHT";
        in.renderCode = 1;
        in.requestCode = 3;
        in.intensity = 0x40;
        in.globalLight = 0x11223344;
        in.rainColor = 0x55667788;
        in.movieBroadcast = true;
        in.name = "infinity";
        inputs.push_back(in);
    }

    for (const Input& in : inputs) {
        RunInput(ctx, f, in);
    }
}

} // namespace

ORACLE_CASE("area/set_night", SetNightCase);

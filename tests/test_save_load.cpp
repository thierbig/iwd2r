#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "CAlias.h"
#include "CBaldurChitin.h"
#include "CDimm.h"
#include "CInfButtonArray.h"
#include "CMessage.h"
#include "CNetwork.h"
#include "CResFile.h"
#include "CVariableHash.h"
#include "CWorldMap.h"
#include "Icewind586B70.h"
#include "ScreenLayout.h"
#include "compat/path_hook.h"
#include "data_view.h"
#include "engine_world.h"
#include "platform/data_dir.h"
#include "platform/fs.h"
#include "platform/window.h"

#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <memory>
#include <random>
#include <string>
#include <vector>

namespace {

using engine_world::StartEngine;

std::vector<char> ReadAll(const std::filesystem::path& path)
{
    std::ifstream in(path, std::ios::binary);
    return std::vector<char>((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
}

void WriteAll(const std::filesystem::path& path, const std::vector<char>& bytes)
{
    std::ofstream out(path, std::ios::binary | std::ios::trunc);
    out.write(bytes.data(), static_cast<std::streamsize>(bytes.size()));
}

// A fresh directory under the system temp folder, removed when it goes.
class TempDir {
public:
    explicit TempDir(const char* tag)
    {
        std::random_device rd;
        m_path = std::filesystem::temp_directory_path() / (std::string("iwd2r-") + tag + "-" + std::to_string(rd()));
        std::filesystem::create_directories(m_path);
    }
    ~TempDir()
    {
        std::error_code ec;
        std::filesystem::remove_all(m_path, ec);
    }
    TempDir(const TempDir&) = delete;
    TempDir& operator=(const TempDir&) = delete;

    const std::filesystem::path& path() const { return m_path; }
    // The directory as CDimm takes it: with a trailing separator.
    CString Dir() const { return CString((m_path.string() + "/").c_str()); }

private:
    std::filesystem::path m_path;
};

// The names packed into a "SAV V1.0" archive, in order.
std::vector<std::string> SavNames(const std::vector<char>& sav)
{
    std::vector<std::string> names;
    size_t at = 8;
    while (at + 4 <= sav.size()) {
        uint32_t length = 0;
        std::memcpy(&length, sav.data() + at, 4);
        at += 4;
        names.emplace_back(sav.data() + at);
        at += length;
        uint32_t compressed = 0;
        std::memcpy(&compressed, sav.data() + at + 4, 4);
        at += 8 + compressed;
    }
    return names;
}

// The one file in `dir` whose name matches `name` ignoring case.
std::filesystem::path FindNoCase(const std::filesystem::path& dir, const std::string& name)
{
    for (const auto& entry : std::filesystem::directory_iterator(dir)) {
        if (CString(entry.path().filename().string().c_str()).CompareNoCase(name.c_str()) == 0) {
            return entry.path();
        }
    }
    return {};
}

CVariable MakeVariable(const char* name, LONG value)
{
    CVariable var;
    var.SetName(CString(name));
    var.m_intValue = value;
    return var;
}

}

// Places a variable in its hash slot as AddKey does, without AddKey's read
// of the game's state (field_1B84 of CInfGame).
static void PlaceVariable(CVariableHash& hash, const char* name, LONG value)
{
    CVariable var = MakeVariable(name, value);
    int index = hash.Hash(CString(name));
    while (hash.m_hashEntries[index].m_name[0] != '\0') {
        index = (index + 1) % hash.m_nTableEntries;
    }
    hash.m_hashEntries[index] = var;
}

TEST_CASE("CVariableHash::Marshal puts each variable in its own slot", "[vars]")
{
    CVariableHash hash(64);
    PlaceVariable(hash, "SAVE_A", 1);
    PlaceVariable(hash, "SAVE_B", 2);
    PlaceVariable(hash, "SAVE_C", 3);

    CVariable* pList = NULL;
    WORD nCount = 0;
    hash.Marshal(&pList, &nCount);
    REQUIRE(nCount == 3);
    REQUIRE(pList != NULL);

    // Every slot is filled, each with a different variable.
    std::vector<std::string> names;
    for (WORD i = 0; i < nCount; i++) {
        names.emplace_back(static_cast<const char*>(pList[i].GetName()));
        CHECK(!names.back().empty());
    }
    CHECK(names[0] != names[1]);
    CHECK(names[1] != names[2]);
    CHECK(names[0] != names[2]);

    // Unmarshal into a new table and find each value again.
    CVariableHash copy(64);
    for (WORD i = 0; i < nCount; i++) {
        PlaceVariable(copy, static_cast<const char*>(pList[i].GetName()), pList[i].m_intValue);
    }
    delete[] pList;

    const char* const kNames[] = { "SAVE_A", "SAVE_B", "SAVE_C" };
    for (LONG i = 0; i < 3; i++) {
        CVariable* pFound = copy.FindKey(CString(kNames[i]));
        REQUIRE(pFound != NULL);
        CHECK(pFound->m_intValue == i + 1);
    }
}

TEST_CASE("CVariableHash::Marshal round trips through AddKey", "[vars][data]")
{
    const char* env = std::getenv("IWD2_DATA");
    if (env == nullptr || *env == '\0') {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));

    CVariableHash hash(64);
    CVariable a = MakeVariable("SAVE_A", 1);
    CVariable b = MakeVariable("SAVE_B", 2);
    CVariable c = MakeVariable("SAVE_C", 3);
    REQUIRE(hash.AddKey(a));
    REQUIRE(hash.AddKey(b));
    REQUIRE(hash.AddKey(c));

    CVariable* pList = NULL;
    WORD nCount = 0;
    hash.Marshal(&pList, &nCount);
    REQUIRE(nCount == 3);

    // Unmarshal the way CInfGame and CGameArea do: AddKey each record.
    CVariableHash copy(64);
    for (WORD i = 0; i < nCount; i++) {
        REQUIRE(copy.AddKey(pList[i]));
    }
    delete[] pList;

    const char* const kNames[] = { "SAVE_A", "SAVE_B", "SAVE_C" };
    for (LONG i = 0; i < 3; i++) {
        CVariable* pFound = copy.FindKey(CString(kNames[i]));
        REQUIRE(pFound != NULL);
        CHECK(pFound->m_intValue == i + 1);
    }
}

TEST_CASE("Icewind586B70::sub_587510 lists the ids of the filled entries", "[icewind]")
{
    Icewind586B70 limits;
    CHECK(limits.sub_587510().empty());

    limits.mEntries[1].field_0 = 11;
    limits.mEntries[1].field_4 = 21;
    limits.mEntries[3].field_0 = 13; // no second id: not counted
    limits.mEntries[4].field_0 = 14;
    limits.mEntries[4].field_4 = 24;
    const std::vector<int> ids = limits.sub_587510();
    REQUIRE(ids.size() == 2);
    CHECK(ids[0] == 11);
    CHECK(ids[1] == 14);
}

// The constructor (0x5879E0) sets state 0 through SetState and UpdateButtons,
// which read the engine (the UI's double size and the world screen's
// panels), as the original's does inside CInfGame's constructor.
TEST_CASE("CInfButtonArray keeps the customizable buttons and the weapon set", "[buttons][data]")
{
    const char* env = std::getenv("IWD2_DATA");
    if (env == nullptr || *env == '\0') {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));

    CInfButtonArray* pButtons = new CInfButtonArray();
    INT types[9] = { 1, 2, 3, 4, 5, 6, 7, 8, 9 };
    pButtons->UpdateCustomizableButtonTypes(types);
    for (int i = 0; i < 9; i++) {
        CHECK(pButtons->m_customizableButtonTypes[i] == i + 1);
    }
    pButtons->UpdateSelectedWeaponSet(3);
    CHECK(pButtons->m_nSelectedWeaponSet == 3);
    delete pButtons;
}

namespace {

struct KeyResolver {
    std::string previous = platform::fs::DataRoot();
    bool install = compat::ResolvePath("a\\b") == "a\\b";
    explicit KeyResolver(const std::filesystem::path& root)
    {
        platform::fs::SetDataRoot(root.string());
        if (install) {
            platform::fs::InstallResolver();
        }
    }
    ~KeyResolver()
    {
        if (install) {
            compat::SetPathResolver(nullptr);
        }
        platform::fs::SetDataRoot(previous);
    }
};

struct KeyChitin : CChitin {
    TempDir dir { "key" };
    std::string path = (dir.path() / "test.key").string();
    CChitin* previous = g_pChitin;

    KeyChitin() { g_pChitin = this; }
    ~KeyChitin()
    {
        cDimm.cResCache.RemoveAllEntries();
        g_pChitin = previous;
    }
    void MessageThreadMain(void*) override { }
    void RSThreadMain(void*) override { }
    void MainAIThread(void*) override { }
    void MusicThreadMain(void*) override { }
    const char* GetKeyFileName() override { return path.c_str(); }

    BOOL Load(const std::string& name, WORD size, DWORD count = 1, DWORD offset = 36)
    {
        KEYFILE_HEADER header = {};
        std::memcpy(&header, "KEY V1  ", 8);
        header.nResFiles = count;
        header.nOffsetToFileTable = sizeof(header);
        header.nOffsetToKeyTable = sizeof(header) + sizeof(KEYFILE_RESFILENAME) + static_cast<DWORD>(name.size());
        KEYFILE_RESFILENAME file = { 0, offset, size, 1 };
        std::ofstream out(path, std::ios::binary);
        out.write(reinterpret_cast<const char*>(&header), sizeof(header));
        out.write(reinterpret_cast<const char*>(&file), sizeof(file));
        out.write(name.data(), static_cast<std::streamsize>(name.size()));
        out.close();
        REQUIRE(out.good());
        return cDimm.CreateKeyTable();
    }
};

}

TEST_CASE("KEY filenames end at a bounded NUL even with an inaccurate size", "[dimm][key]")
{
    const std::string name("data\\AR1000.bif\0", 16);
    for (WORD size : { WORD(15), WORD(16), WORD(17) }) {
        KeyChitin chitin;
        REQUIRE(chitin.Load(name, size));
        const auto* entry = chitin.cDimm.m_cKeyTable.m_pResFileNameEntries;
        CHECK(entry->nFileNameSize == size);
        CHECK(std::string(reinterpret_cast<const char*>(entry) + entry->nFileNameOffset) == name.c_str());
    }
}

TEST_CASE("KEY records and terminated names must fit the file table", "[dimm][key]")
{
    const std::string name("data\\AR1000.bif\0", 16);
    CHECK_FALSE(KeyChitin().Load(name, 16, 1, 24)); // inside the records
    CHECK_FALSE(KeyChitin().Load(name, 16, 1, 52)); // past the name
    CHECK_FALSE(KeyChitin().Load(name, 16, 3));
    CHECK_FALSE(KeyChitin().Load(name.substr(0, 15), 16));
}

TEST_CASE("A Mac WeiDU name retries the drive search only after a literal miss", "[dimm][key]")
{
    KeyChitin chitin;
    const auto& root = chitin.dir.path();
    const std::string name("Data:AR1000.BIF\0", 16);
    REQUIRE(chitin.Load(name, 16));
    CString hd(("hd0:=" + root.string()).c_str());
    REQUIRE(chitin.lAliases.AddAlias(new CAlias(hd)));
    chitin.cDimm.m_cKeyTable.m_pResFileNameEntries[0].bDrives |= 0x200;
    chitin.cDimm.m_lDirectories.AddTail(((root / "extra").string() + "\\").c_str());
    auto read = [&](WORD expectedDrive, char expected) {
        WORD drive = 0;
        CString file;
        REQUIRE(chitin.cDimm.GetResFileName(0, file, drive, FALSE));
        REQUIRE(drive == expectedDrive);
        CString resolved;
        if (chitin.lAliases.ResolveFileName(file, resolved)) {
            file = resolved;
        }
        CHECK(ReadAll(platform::fs::Resolve(file)) == std::vector<char> { expected });
    };

    std::filesystem::create_directory(root / "Data");
    const auto translated = root / "Data" / "AR1000.BIF";
    WriteAll(translated, { 'T' });
#ifndef _WIN32
    // A literal in a later search directory beats a translated HD0 name.
    std::filesystem::create_directory(root / "extra");
    const auto literal = root / "extra" / name.c_str();
    WriteAll(literal, { 'L' });
    read(0x200, 'L');
    std::filesystem::remove(translated);
    read(0x200, 'L');
    std::filesystem::remove(literal);
    WriteAll(translated, { 'T' });
#endif
    read(1, 'T');
    const auto* entry = chitin.cDimm.m_cKeyTable.m_pResFileNameEntries;
    CHECK(std::string(reinterpret_cast<const char*>(entry) + entry->nFileNameOffset) == name.c_str());
}

TEST_CASE("Mac BIFFs use an ordinary cache file through reopen and eviction", "[dimm][key]")
{
    KeyChitin chitin;
    KeyResolver resolver(chitin.dir.path());
    const auto& root = chitin.dir.path();
    std::filesystem::create_directory(root / "cache");
    std::filesystem::create_directory(root / "Data");
    CString hd(("hd0:=" + root.string()).c_str());
    CString cd(("cd2:=" + root.string()).c_str());
    REQUIRE(chitin.lAliases.AddAlias(new CAlias(hd)));
    REQUIRE(chitin.lAliases.AddAlias(new CAlias(cd)));
    REQUIRE(chitin.Load(std::string("Data:AR1000.BIF\0", 16), 16));
    auto& cache = chitin.cDimm.cResCache;
    auto& entry = chitin.cDimm.m_cKeyTable.m_pResFileNameEntries[0];
    entry.bDrives = 8;

    // One zlib block containing an empty 20-byte BIFF.
    const char packed[] = "BIFCV1.0\x14\0\0\0\x14\0\0\0\x15\0\0\0"
                          "\x78\x9c\x73\xf2\x74\x73\x0b\x33\x54\x50\x60\x80\x02\x11\x20\x06\0\x20\x28\x01\xf3";
    const auto source = root / "Data" / "AR1000.BIF";
    const auto cached = root / "cache" / "Data" / "AR1000.BIF";
    WriteAll(source, std::vector<char>(packed, packed + sizeof(packed) - 1));
    CResFile file;
    SECTION("open compressed archive")
    {
        REQUIRE(file.OpenFile());
        REQUIRE(file.CloseFile());
    }
    SECTION("explicit cache request")
    {
        REQUIRE(file.LoadCache());
    }
#ifndef _WIN32
    SECTION("a literal cache file stays separate")
    {
        const auto literal = root / "cache" / "Data:AR1000.BIF";
        std::filesystem::create_directory(cached.parent_path());
        WriteAll(cached, { 'T' });
        WriteAll(root / "Data:AR1000.BIF", std::vector<char>(packed, packed + sizeof(packed) - 1));
        REQUIRE(file.OpenFile());
        REQUIRE(file.CloseFile());
        REQUIRE(std::filesystem::file_size(literal) == 20);
        REQUIRE(cache.RefreshStatus(""));
        REQUIRE(cache.DeleteFileFromCache(0));
        CHECK_FALSE(std::filesystem::exists(literal));
        CHECK(ReadAll(cached) == std::vector<char> { 'T' });
        return;
    }
#endif
    REQUIRE(std::filesystem::is_regular_file(cached));
    REQUIRE(std::filesystem::file_size(cached) == 20);
    REQUIRE(std::filesystem::remove(source));
    REQUIRE(cache.RefreshStatus(""));
    REQUIRE((entry.bDrives & 0x200) != 0);
    REQUIRE(file.OpenFile());
    REQUIRE(file.CloseFile());
    REQUIRE(cache.DeleteFileFromCache(0));
    CHECK_FALSE(std::filesystem::exists(cached));
}

TEST_CASE("Mac BIFF fallback does not claim a second KEY entry's cache path", "[dimm][key]")
{
    auto check = [](const char* other, bool shared) {
        INFO(other);
        KeyChitin chitin;
        const auto& root = chitin.dir.path();
        KeyResolver resolver(root);
        CString hd(("hd0:=" + root.string()).c_str());
        REQUIRE(chitin.lAliases.AddAlias(new CAlias(hd)));
        const auto file = root / "cache" / "data" / "AR1000.bif";
        std::filesystem::create_directories(file.parent_path());
        WriteAll(file, { 'A' });
        const auto owner = shared ? file : root / "cache" / "other" / "AR1000.bif";
        if (!shared) {
            std::filesystem::create_directory(owner.parent_path());
            WriteAll(owner, { 'B' });
        }

        // Two 12-byte records after the header, then both ASCIIZ names.
        const WORD size = static_cast<WORD>(std::strlen(other) + 1);
        const KEYFILE_RESFILENAME second = { 0, 64, size, 8 };
        std::string tail(reinterpret_cast<const char*>(&second), sizeof(second));
        tail.append("Data:AR1000.BIF\0", 16);
        tail.append(other, size);
        REQUIRE(chitin.Load(tail, 16, 2, 48));

        auto& dimm = chitin.cDimm;
        auto& cache = dimm.cResCache;
        auto* entries = dimm.m_cKeyTable.m_pResFileNameEntries;
        CHECK(cache.m_nEntries == (shared ? 1 : 2));
        CHECK((entries[0].bDrives & 0x200) == (shared ? 0 : 0x200));
        CHECK(dimm.GetCacheFileName(0).Compare(shared ? "Data:AR1000.BIF" : "Data\\AR1000.BIF") == 0);
        CHECK(dimm.GetCacheFileName(1).Compare(other) == 0);
        auto read = [&](UINT index, char expected) {
            CString path;
            WORD drive = 0;
            REQUIRE(dimm.GetResFileName(index, path, drive, FALSE));
            REQUIRE(drive == 0x200);
            CHECK(ReadAll(platform::fs::Resolve(path)) == std::vector<char> { expected });
        };
        read(1, shared ? 'A' : 'B');
        if ((entries[0].bDrives & 0x200) != 0) {
            read(0, 'A');
            CHECK_FALSE(shared);
        }
        CHECK((cache.DeleteFileFromCache(0) != FALSE) == !shared);
        CHECK(std::filesystem::exists(file) == shared);
        CHECK(std::filesystem::exists(owner));
    };
    for (const char* name : { "data\\ar1000.bif", "\\data\\AR1000.bif", ".\\data\\AR1000.bif",
             "data//ar1000.bif", "data/./ar1000.bif", "data/../data/AR1000.bif" }) {
        check(name, true);
    }
    check("other\\AR1000.bif", false);
}

TEST_CASE("Duplicate Mac archive names do not share a translated path", "[dimm][key]")
{
    KeyChitin chitin;
    const KEYFILE_RESFILENAME second = { 1, 64, 16, 8 };
    std::string tail(reinterpret_cast<const char*>(&second), sizeof(second));
    tail.append("Data:AR1000.BIF\0data:ar1000.bif\0", 32);
    REQUIRE(chitin.Load(tail, 16, 2, 48));
    CHECK(chitin.cDimm.GetCacheFileName(0).Compare("Data:AR1000.BIF") == 0);
    CHECK(chitin.cDimm.GetCacheFileName(1).Compare("data:ar1000.bif") == 0);
}

#ifndef _WIN32
TEST_CASE("An accented KEY name never takes another archive's cache entry", "[dimm][key]")
{
    auto check = [](const char* first, const char* second) {
        TempDir root("accent");
        KeyResolver resolver(root.path());
        const auto dir = root.path() / "cache";
        std::filesystem::create_directories(dir / "data");
        const auto owner = dir / "data" / second;
        const std::string mac = std::string("data:") + first;
        const std::string ordinary = std::string("data\\") + second;
        const auto literal = dir / mac;
        WriteAll(owner, { 'O' });
        for (int launch = 0; launch < 3; ++launch) {
            INFO(launch);
            const bool withLiteral = launch == 1;
            if (withLiteral) {
                WriteAll(literal, { 'L' });
            }
            KeyChitin chitin;
            CString hd(("hd0:=" + root.path().string()).c_str());
            REQUIRE(chitin.lAliases.AddAlias(new CAlias(hd)));
            const auto size = static_cast<WORD>(mac.size() + 1);
            const KEYFILE_RESFILENAME record = { 1, 48u + size, static_cast<WORD>(ordinary.size() + 1), 8 };
            std::string tail(reinterpret_cast<const char*>(&record), sizeof(record));
            tail.append(mac.c_str(), size);
            tail.append(ordinary.c_str(), ordinary.size() + 1);
            REQUIRE(chitin.Load(tail, size, 2, 48));

            auto& dimm = chitin.cDimm;
            auto& cache = dimm.cResCache;
            CHECK(cache.m_nEntries == (withLiteral ? 2 : 1));
            CHECK(((dimm.m_cKeyTable.m_pResFileNameEntries[0].bDrives & 0x200) != 0) == withLiteral);
            auto read = [&](UINT index, char expected) {
                CString path;
                WORD drive = 0;
                REQUIRE(dimm.GetResFileName(index, path, drive, FALSE));
                REQUIRE(drive == 0x200);
                CHECK(ReadAll(platform::fs::Resolve(path)) == std::vector<char> { expected });
            };
            read(1, 'O');
            if (withLiteral) {
                read(0, 'L');
            }
            CHECK((cache.DeleteFileFromCache(0) != FALSE) == withLiteral);
            CHECK_FALSE(std::filesystem::exists(literal));
            REQUIRE(ReadAll(owner) == std::vector<char> { 'O' });
        }
    };
    SECTION("composed first")
    {
        check("caf\xc3\xa9.bif", "cafe\xcc\x81.bif");
    }
    SECTION("decomposed first")
    {
        check("cafe\xcc\x81.bif", "caf\xc3\xa9.bif");
    }
    SECTION("ASCII K and the Kelvin sign")
    {
        check("K.bif", "\xe2\x84\xaa.bif");
    }
}
#endif

TEST_CASE("CompressDirectory packs a directory that UncompressDirectory restores", "[dimm][data]")
{
    const char* env = std::getenv("IWD2_DATA");
    if (env == nullptr || *env == '\0') {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));

    TempDir source("dimm-a");
    TempDir target("dimm-b");

    std::mt19937 rng(7);
    std::vector<char> area(200000);
    for (char& c : area) {
        c = static_cast<char>(rng() % 16); // compressible, like an area file
    }
    const std::vector<char> small = { 'A', 'R', 'E', 'A', 'V', '9', '.', '1' };
    const std::vector<char> game = { 'G', 'A', 'M', 'E' };
    WriteAll(source.path() / "AR1000.ARE", area);
    WriteAll(source.path() / "AR1001.ARE", small);
    WriteAll(source.path() / "EMPTY.ARE", {});
    WriteAll(source.path() / "ICEWIND2.GAM", game);

    REQUIRE(g_pChitin->cDimm.CompressDirectory(source.Dir(), source.Dir()));

    // The packed files are gone; the game file stays and is not packed.
    CHECK(std::filesystem::exists(source.path() / "ICEWIND2.SAV"));
    CHECK(std::filesystem::exists(source.path() / "ICEWIND2.GAM"));
    CHECK_FALSE(std::filesystem::exists(source.path() / "AR1000.ARE"));
    CHECK_FALSE(std::filesystem::exists(source.path() / "AR1001.ARE"));
    CHECK_FALSE(std::filesystem::exists(source.path() / "EMPTY.ARE"));

    std::filesystem::copy_file(source.path() / "ICEWIND2.SAV", target.path() / "ICEWIND2.SAV");
    REQUIRE(g_pChitin->cDimm.UncompressDirectory(target.Dir(), target.Dir()));

    CHECK(ReadAll(target.path() / "AR1000.ARE") == area);
    CHECK(ReadAll(target.path() / "AR1001.ARE") == small);
    CHECK(std::filesystem::exists(target.path() / "EMPTY.ARE"));
    CHECK(ReadAll(target.path() / "EMPTY.ARE").empty());
    CHECK_FALSE(std::filesystem::exists(target.path() / "ICEWIND2.GAM"));
    CHECK_FALSE(std::filesystem::exists(target.path() / "ICEWIND2.SAV"));
}

// UncompressDirectory (0x785190) on archives the exe reads or writes out of
// bounds for: an empty first member, a packed form larger than the buffer the
// first member left, lengths that run past the end of the file.
TEST_CASE("UncompressDirectory stays inside its buffers on odd archives", "[dimm][data]")
{
    const char* env = std::getenv("IWD2_DATA");
    if (env == nullptr || *env == '\0') {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));

    const auto pack = [](const char* name, const std::vector<char>& bytes) {
        TempDir dir("dimm-one");
        WriteAll(dir.path() / name, bytes);
        REQUIRE(g_pChitin->cDimm.CompressDirectory(dir.Dir(), dir.Dir()));
        return ReadAll(dir.path() / "ICEWIND2.SAV");
    };
    const auto unpack = [](const TempDir& dir, const std::vector<char>& sav) {
        WriteAll(dir.path() / "ICEWIND2.SAV", sav);
        return g_pChitin->cDimm.UncompressDirectory(dir.Dir(), dir.Dir());
    };

    const std::vector<char> small = { 'A', 'R', 'E', 'A' };
    std::mt19937 rng(11);
    std::vector<char> noise(65535);
    for (char& c : noise) {
        c = static_cast<char>(rng());
    }
    const std::vector<char> smallSav = pack("AR1001.ARE", small);
    const std::vector<char> noiseSav = pack("AR1002.ARE", noise);
    REQUIRE(noiseSav.size() > 8 + noise.size());

    {
        TempDir target("dimm-empty");
        CHECK(unpack(target, pack("EMPTY.ARE", {})) == TRUE);
        CHECK(std::filesystem::exists(target.path() / "EMPTY.ARE"));
        CHECK(ReadAll(target.path() / "EMPTY.ARE").empty());
    }
    std::vector<char> both = smallSav;
    both.insert(both.end(), noiseSav.begin() + 8, noiseSav.end());
    {
        TempDir target("dimm-noise");
        CHECK(unpack(target, both) == TRUE);
        CHECK(ReadAll(target.path() / "AR1001.ARE") == small);
        CHECK(ReadAll(target.path() / "AR1002.ARE") == noise);
    }
    {
        // Cut inside the second member's data: the first stays, the load fails.
        TempDir target("dimm-cut");
        CHECK(unpack(target, std::vector<char>(both.begin(), both.end() - 100)) == FALSE);
        CHECK(ReadAll(target.path() / "AR1001.ARE") == small);
    }
    {
        std::vector<char> name = smallSav;
        std::memset(name.data() + 8, 0x7F, 4);
        TempDir target("dimm-name");
        CHECK(unpack(target, name) == FALSE);
    }
}

TEST_CASE("CompressDirectory skips the save, game, bitmap and map files in any case", "[dimm][data]")
{
    const char* env = std::getenv("IWD2_DATA");
    if (env == nullptr || *env == '\0') {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));

    TempDir source("dimm-skip");
    const std::vector<char> junk = { 'o', 'l', 'd' };
    const std::vector<char> area = { 'A', 'R', 'E', 'A' };
    WriteAll(source.path() / "icewind2.sav", junk); // a lower-case archive left behind
    WriteAll(source.path() / "AR1000.ARE", area);
    WriteAll(source.path() / "SHOT.BMP", junk);
    WriteAll(source.path() / "WORLDMAP.WMP", junk);
    WriteAll(source.path() / "EXPMAP.WMP", junk);
    WriteAll(source.path() / "ICEWIND2.GAM", junk);

    REQUIRE(g_pChitin->cDimm.CompressDirectory(source.Dir(), source.Dir()));

    const std::filesystem::path sav = FindNoCase(source.path(), "ICEWIND2.SAV");
    REQUIRE(!sav.empty());
    const std::vector<char> bytes = ReadAll(sav);
    REQUIRE(bytes.size() >= 8);
    CHECK(std::string(bytes.data(), 8) == "SAV V1.0");
    CHECK(SavNames(bytes) == std::vector<std::string> { "AR1000.ARE" });

    CHECK_FALSE(std::filesystem::exists(source.path() / "AR1000.ARE"));
    CHECK(std::filesystem::exists(source.path() / "SHOT.BMP"));
    CHECK(std::filesystem::exists(source.path() / "WORLDMAP.WMP"));
    CHECK(std::filesystem::exists(source.path() / "EXPMAP.WMP"));
    CHECK(std::filesystem::exists(source.path() / "ICEWIND2.GAM"));
}

TEST_CASE("RemoveSignalsFromQueue keeps only the live signals", "[msg][data]")
{
    const char* env = std::getenv("IWD2_DATA");
    if (env == nullptr || *env == '\0') {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));

    CBaldurMessage* pMessage = g_pBaldurChitin->GetBaldurMessage();
    const BYTE size = pMessage->m_nSignalQueueSize;
    REQUIRE(size > 2);

    // Empty slots hold 0xFF as the sender.
    for (BYTE i = 0; i < size; i++) {
        pMessage->m_pnSignalFrom[i] = 0xFF;
        pMessage->m_pnSignalType[i] = 0;
        pMessage->m_pnSignalData[i] = 0;
    }
    pMessage->m_pnSignalFrom[0] = 1;
    pMessage->m_pnSignalType[0] = 'S';
    pMessage->m_pnSignalData[0] = 7;
    pMessage->m_pnSignalFrom[1] = 2;
    pMessage->m_pnSignalType[1] = 'S';
    pMessage->m_pnSignalData[1] = 8;
    pMessage->m_nSignalQueueStart = 0;
    pMessage->m_nSignalQueueEnd = 2;

    REQUIRE(pMessage->RemoveSignalsFromQueue('S', 7));
    CHECK(pMessage->m_nSignalQueueStart == 0);
    CHECK(pMessage->m_nSignalQueueEnd == 1);
    CHECK(pMessage->m_pnSignalFrom[0] == 2);
    CHECK(pMessage->m_pnSignalData[0] == 8);
    CHECK(pMessage->m_pnSignalFrom[1] == 0xFF);

    // A full queue of other signals: the end stays inside the arrays, so the
    // next signal goes to a slot of m_pnSignalFrom, not past it.
    for (BYTE i = 0; i < size; i++) {
        pMessage->m_pnSignalFrom[i] = 3;
        pMessage->m_pnSignalType[i] = 'S';
        pMessage->m_pnSignalData[i] = 9;
    }
    pMessage->m_pnSignalData[size - 1] = 10;
    REQUIRE(pMessage->RemoveSignalsFromQueue('S', 10));
    CHECK(pMessage->m_nSignalQueueEnd == size - 1);
    CHECK(pMessage->m_pnSignalFrom[size - 1] == 0xFF);

    for (BYTE i = 0; i < size; i++) {
        pMessage->m_pnSignalFrom[i] = 0xFF;
        pMessage->m_pnSignalType[i] = 0;
        pMessage->m_pnSignalData[i] = 0;
    }
    pMessage->m_nSignalQueueStart = 0;
    pMessage->m_nSignalQueueEnd = 0;
}

TEST_CASE("CWorldMap::Marshal writes back the world map it read", "[worldmap][data]")
{
    const char* env = std::getenv("IWD2_DATA");
    if (env == nullptr || *env == '\0') {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));

    std::vector<char> original;
    {
        CWorldMapFile file;
        file.SetResRef(CResRef("WORLDMAP"), TRUE, TRUE);
        BYTE* data = file.GetData();
        REQUIRE(data != NULL);
        original.assign(data, data + file.GetDataSize());
        file.Release();
    }

    // SaveGame passes CInfGame::m_sTempDir; the engine's file writer wants
    // its backslashed form. The data folder is the test's private view.
    const std::filesystem::path written_path = engine_world::ViewPath() / "temp" / "WORLDMAP.WMP";
    std::error_code ec;
    std::filesystem::remove(written_path, ec);

    CWorldMap map;
    map.SetResRef(CResRef("WORLDMAP"));
    REQUIRE(map.m_cHeader.m_nMapCount > 0);
    map.Marshal(CString(".\\temp\\"));

    const std::vector<char> written = ReadAll(written_path);
    std::filesystem::remove(written_path, ec);
    REQUIRE(written.size() == original.size());
    CHECK(written == original);
}

TEST_CASE("NonBlockingWaitForSignal waits for each visible player's signal", "[msg][data]")
{
    const char* env = std::getenv("IWD2_DATA");
    if (env == nullptr || *env == '\0') {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));

    CNetwork& network = g_pChitin->cNetwork;
    CBaldurMessage* pMessage = g_pBaldurChitin->GetBaldurMessage();

    const BOOLEAN wasEstablished = network.m_bConnectionEstablished;
    const int wasHost = network.m_nHostPlayer;
    const BOOLEAN wasVisible[2] = { network.m_pbPlayerVisible[0], network.m_pbPlayerVisible[1] };
    const PLAYER_ID wasId[2] = { network.m_pPlayerID[0], network.m_pPlayerID[1] };

    // Without a session the original answers 0xFF.
    network.m_bConnectionEstablished = FALSE;
    CHECK(pMessage->NonBlockingWaitForSignal(CBaldurMessage::SIGNAL_SERVER, CBaldurMessage::SIGNAL_END_MAJOR_EVENT) == 0xFF);

    // Single player: the host is the only visible player.
    network.m_bConnectionEstablished = TRUE;
    network.m_nHostPlayer = 0;
    network.m_pbPlayerVisible[0] = TRUE;
    network.m_pPlayerID[0] = 1;
    network.m_pbPlayerVisible[1] = FALSE;
    network.m_pPlayerID[1] = 0;

    // The server waits for its clients only: there are none.
    CHECK(pMessage->NonBlockingWaitForSignal(CBaldurMessage::SIGNAL_SERVER, CBaldurMessage::SIGNAL_END_MAJOR_EVENT) == TRUE);

    // An empty queue, as CBaldurMessage's constructor leaves it.
    for (BYTE i = 0; i < pMessage->m_nSignalQueueSize; i++) {
        pMessage->m_pnSignalFrom[i] = 0xFF;
        pMessage->m_pnSignalType[i] = 0;
        pMessage->m_pnSignalData[i] = 0;
    }
    pMessage->m_nSignalQueueStart = 0;
    pMessage->m_nSignalQueueEnd = 0;

    // A wait for the server needs the host's signal in the queue.
    const BYTE kSignal = 66;
    CHECK(pMessage->NonBlockingWaitForSignal(CBaldurMessage::SIGNAL_ALL_CLIENTS, kSignal) == FALSE);
    pMessage->m_pnSignalFrom[pMessage->m_nSignalQueueEnd] = 0;
    pMessage->m_pnSignalType[pMessage->m_nSignalQueueEnd] = CBaldurMessage::SIGNAL_ALL_CLIENTS;
    pMessage->m_pnSignalData[pMessage->m_nSignalQueueEnd] = kSignal;
    pMessage->m_nSignalQueueEnd = static_cast<BYTE>((pMessage->m_nSignalQueueEnd + 1) % pMessage->m_nSignalQueueSize);
    CHECK(pMessage->NonBlockingWaitForSignal(CBaldurMessage::SIGNAL_ALL_CLIENTS, kSignal) == TRUE);
    // The signal it waited for is taken off the queue.
    for (BYTE i = 0; i < pMessage->m_nSignalQueueSize; i++) {
        CHECK_FALSE((pMessage->m_pnSignalType[i] == CBaldurMessage::SIGNAL_ALL_CLIENTS && pMessage->m_pnSignalData[i] == kSignal));
    }

    network.m_bConnectionEstablished = wasEstablished;
    network.m_nHostPlayer = wasHost;
    network.m_pbPlayerVisible[0] = wasVisible[0];
    network.m_pbPlayerVisible[1] = wasVisible[1];
    network.m_pPlayerID[0] = wasId[0];
    network.m_pPlayerID[1] = wasId[1];
}

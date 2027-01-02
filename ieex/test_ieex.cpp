// Tests for the IEex prototype host (IWD2R_IWD2EE): the Lua dialect, the
// bridges, the exe-image journal, and the translation of exe offsets onto
// live objects of this build.
#include <catch2/catch_test_macros.hpp>

#include <cctype>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <new>
#include <set>
#include <string>

#include "C2DArray.h"
#include "CDimm.h"
#include "CGameSpriteSpells.h"
#include "CMessage.h"
#include "CResRef.h"
#include "ieex/layout.h"
#include "ieex/runtime.h"
#include "ieex/script_text.h"
#include "ieex/ui_logic.h"
#include "lua.hpp"

using namespace iwd2r::ieex;

namespace {

// Runs `return <expr>` in the runtime's sync state.
double eval(Runtime& r, const std::string& expr)
{
    lua_State* L = r.lua();
    const std::string code = "return " + expr;
    REQUIRE(luaL_loadstring(L, code.c_str()) == LUA_OK);
    if (lua_pcall(L, 0, 1, 0) != LUA_OK) {
        FAIL(lua_tostring(L, -1));
    }
    const double v = lua_tonumber(L, -1);
    lua_pop(L, 1);
    return v;
}

std::string eval_s(Runtime& r, const std::string& expr)
{
    lua_State* L = r.lua();
    const std::string code = "return " + expr;
    REQUIRE(luaL_loadstring(L, code.c_str()) == LUA_OK);
    if (lua_pcall(L, 0, 1, 0) != LUA_OK) {
        FAIL(lua_tostring(L, -1));
    }
    std::string v = lua_tostring(L, -1) ? lua_tostring(L, -1) : "";
    lua_pop(L, 1);
    return v;
}

void exec(Runtime& r, const std::string& code)
{
    lua_State* L = r.lua();
    REQUIRE(luaL_loadstring(L, code.c_str()) == LUA_OK);
    if (lua_pcall(L, 0, 0, 0) != LUA_OK) {
        FAIL(lua_tostring(L, -1));
    }
}

void set_global(Runtime& r, const char* name, std::uint32_t v)
{
    lua_pushnumber(r.lua(), static_cast<lua_Number>(v));
    lua_setglobal(r.lua(), name);
}

// IEex's own helpers over IEex_ReadDword (IEex_Common_State.lua), which
// the tests use the way the scripts do.
const char* kReadHelpers = R"(
    function ReadByte(a) return bit.band(IEex_ReadDword(a), 0xFF) end
    function ReadWord(a) return bit.band(IEex_ReadDword(a), 0xFFFF) end
    function WriteDword(a, v)
        for i = 0, 3 do IEex_WriteByte(a + i, bit.band(bit.rshift(v, i * 8), 0xFF)) end
    end
)";

} // namespace

TEST_CASE("bit follows LuaJIT's signed 32-bit results")
{
    Options o;
    Runtime r(o);
    CHECK(eval(r, "bit.band(-1, -1)") == -1);
    CHECK(eval(r, "bit.tobit(0xFFFFFFFF)") == -1);
    CHECK(eval(r, "bit.lshift(1, 31)") == -2147483648.0);
    CHECK(eval(r, "bit.rshift(-1, 28)") == 15);
    CHECK(eval(r, "bit.arshift(-256, 4)") == -16);
    CHECK(eval(r, "bit.bor(0x10000, 0x1)") == 0x10001);
    CHECK(eval(r, "bit.band(0x12345678, 0xFF00)") == 0x5600);
    CHECK(eval(r, "bit.bnot(0)") == -1);
    CHECK(eval_s(r, "bit.tohex(255)") == "000000ff");
}

TEST_CASE("tonumber with base 16 takes a 0x prefix like LuaJIT")
{
    // IEex's assembler parses "[eax+0x76]" with tonumber(section, 16)
    Options o;
    Runtime r(o);
    CHECK(eval(r, "tonumber('0x76', 16)") == 0x76);
    CHECK(eval(r, "tonumber('76', 16)") == 0x76);
    CHECK(eval(r, "tonumber('FFFFFFFF', 16)") == 4294967295.0);
    CHECK(eval_s(r, "tostring(tonumber('eax', 16))") == "nil");
    CHECK(eval(r, "tonumber('42')") == 42);
}

TEST_CASE("bridges keep IEexHelper's semantics")
{
    Options o;
    Runtime r(o);
    r.expose_all();
    exec(r, R"(
        IEex_Helper_SetBridge("B", "a", "x", 5)
        IEex_Helper_InitBridgeFromTable("T", { one = 1, nested = { two = 2 } })
    )");
    CHECK(eval(r, R"(IEex_Helper_GetBridge("B", "a", "x"))") == 5);
    CHECK(eval(r, R"(IEex_Helper_GetBridge("T", "nested", "two"))") == 2);
    CHECK(eval_s(r, R"(tostring(IEex_Helper_GetBridge("B", "missing")))") == "nil");
    CHECK(eval(r, R"(IEex_Helper_GetBridgeNumInts("T"))") == 0);
    // SynchronizedBridgeOperation runs the function under the lock and,
    // like IEexHelper's Lua_SynchronizedBridgeOperation, returns nothing
    exec(r, R"(seen = IEex_Helper_SynchronizedBridgeOperation("B", function(b)
        got = IEex_Helper_GetBridgeNL("B", "a", "x") + 1 end))");
    CHECK(eval(r, "got") == 6);
    CHECK(eval_s(r, "tostring(seen)") == "nil");
}

TEST_CASE("exe-image writes are journaled, never applied to the host")
{
    Options o;
    Runtime r(o);
    r.expose_all();
    exec(r, "IEex_WriteByte(0x7901FE, 0xE9)");
    REQUIRE(r.vas().patches().size() == 1);
    CHECK(r.vas().patches()[0].addr == 0x7901FE);
    CHECK(r.vas().patches()[0].after == 0xE9);
    CHECK(eval(r, "bit.band(IEex_ReadDword(0x7901FE), 0xFF)") == 0xE9);
}

TEST_CASE("IEex_Malloc blocks are readable and writable through the space")
{
    Options o;
    Runtime r(o);
    r.expose_all();
    exec(r, kReadHelpers);
    // _malloc is a loader label (IEex_Common_Patch.lua's IEex_Malloc)
    set_global(r, "malloc_label", r.native_label("_malloc"));
    exec(r, R"(
        mem = IEex_Call(malloc_label, {0x20}, nil, 0x4)
        WriteDword(mem + 4, 0x11223344)
        IEex_WriteString(mem + 8, "abc")
    )");
    CHECK(eval(r, "IEex_ReadDword(mem + 4)") == 0x11223344);
    CHECK(eval_s(r, "IEex_ReadString(mem + 8)") == "abc");
}

// The key table at CDimm+0x24C (exe 0x7839e1 `lea ebp,[edi+0x24c]` in
// CDimm::CreateKeyTable), its m_nEntries at +0xC and m_pEntries at +0x10
// (exe 0x78af81 `mov eax,[esi+0xc]`, 0x78af3d `mov edx,[esi+0x10]` in
// CDimmKeyTable::AddKey), and nResType at entry +0x12 (0x78af76): the walk
// IEex_IndexAllResources (IEex_Core_State.lua) does on the original exe.
TEST_CASE("exe offsets land on this build's members: the key-table walk")
{
    Options o;
    Runtime r(o);
    r.expose_all();
    exec(r, kReadHelpers);

    CDimm dimm;
    CDimmKeyTable& kt = dimm.m_cKeyTable;
    REQUIRE(kt.BuildNewTable(64) == TRUE);
    kt.m_nEntries = kt.m_nNewEntries;
    kt.m_pEntries = kt.m_pNewEntries;
    REQUIRE(kt.AddKey(CResRef("SPWI101"), 0x3EE, 7));
    REQUIRE(kt.AddKey(CResRef("AR1000"), 0x3F2, 9));

    const ClassInfo* cls = find_class_named("CDimm");
    REQUIRE(cls != nullptr);
    CHECK(cls->w32_size == 0x2A8); // CChitin ctor 0x78e2a0 places it at +0x542 (0x78b05c)
    const Addr view = r.vas().map_object(&dimm, cls, "dimm");
    set_global(r, "dimm", view);

    exec(r, R"(
        found = {}
        local kt = dimm + 0x24C
        local entries = IEex_ReadDword(kt + 0x10)
        local limit = IEex_ReadDword(kt + 0xC)
        for i = 0, limit - 1 do
            local e = entries + i * 0x18
            local resref = IEex_ReadLString(e, 8)
            if resref ~= "" then found[resref] = ReadWord(e + 0x12) end
        end
    )");
    CHECK(eval(r, "found.SPWI101") == 0x3EE);
    CHECK(eval(r, "found.AR1000") == 0x3F2);
    CHECK(eval(r, "IEex_ReadDword(dimm + 0x24C + 0xC)") == kt.m_nEntries);
    // Past the last entry the view ends: zero and a log line, no host read
    exec(r, "past = IEex_ReadDword(IEex_ReadDword(dimm + 0x24C + 0x10) + IEex_ReadDword(dimm + 0x24C + 0xC) * 0x18)");
    CHECK(eval(r, "past") == 0);
    CHECK(r.log().count("read-unmapped") >= 1);

    // A pointer member written byte by byte (IEex_WriteDword is four
    // IEex_WriteByte calls) lands as a host pointer once all four are in.
    exec(r, "WriteDword(dimm + 0x24C + 0x18, IEex_ReadDword(dimm + 0x24C + 0x10))");
    CHECK(kt.m_pNewEntries == kt.m_pEntries);
    exec(r, "WriteDword(dimm + 0x24C + 0x18, 0)");
    CHECK(kt.m_pNewEntries == nullptr);
    kt.m_pNewEntries = kt.m_pEntries;

    kt.DestroyTable(&dimm);
}

namespace {
// Bytes that differ in every plain member of a `c` at `host`; pointers, lists
// and vectors stay empty.
void fill_plain(const ClassInfo* c, std::uint8_t* host, std::uint8_t& next);
void fill_plain(const TypeDesc* t, std::uint8_t* host, std::uint8_t& next)
{
    if (t->kind == Kind::Scalar || t->kind == Kind::Opaque) {
        for (std::uint32_t i = 0; i < t->host_size; ++i)
            host[i] = next = static_cast<std::uint8_t>(next * 5 + 77);
    } else if (t->kind == Kind::Array && t->elem) {
        for (std::uint32_t i = 0; i < t->count; ++i)
            fill_plain(t->elem, host + std::size_t(i) * t->elem->host_size, next);
    } else if (t->kind == Kind::Class && find_class(t->key)) {
        fill_plain(find_class(t->key), host, next);
    }
}
void fill_plain(const ClassInfo* c, std::uint8_t* host, std::uint8_t& next)
{
    for (std::uint32_t i = 0; i < c->member_count; ++i)
        fill_plain(c->members[i].type, host + c->members[i].host_off, next);
}
} // namespace

namespace {
std::uint64_t holes(Runtime& r)
{
    std::uint64_t n = 0;
    for (const LogEntry* e : r.log().entries())
        if (e->kind == "padding-read" || e->kind == "field-unmapped")
            n += e->count;
    return n;
}
} // namespace

// Vas::read32 and read_cstring keep what a class has at each offset; read8
// walks its members every time.
TEST_CASE("a whole dword is its four bytes, at every offset of every class")
{
    std::uint8_t next = 1;
    std::size_t wrong = 0;
    std::size_t text = 0;
    std::string first;
    for (std::size_t i = 0; i < class_count(); ++i) {
        const ClassInfo* c = class_at(i);
        Options o;
        Runtime r(o);
        // Two in a row: an array's second element has the same layout.
        std::vector<std::uint64_t> memory((std::size_t(c->host_size) * 2 + 7) / 8);
        auto* host = reinterpret_cast<std::uint8_t*>(memory.data());
        fill_plain(c, host, next);
        fill_plain(c, host + c->host_size, next);
        const Addr a = r.vas().map_object(host, c, "", 2);
        for (std::uint32_t off = 0; off < c->w32_size * 2; ++off) {
            std::uint32_t bytes = 0;
            for (int b = 0; b < 4; ++b)
                bytes |= std::uint32_t(r.vas().read8(a + off + b)) << (8 * b);
            // Asked twice: worked out, then kept. What it counts in the log is
            // what the bytes counted.
            const std::uint64_t noted = holes(r);
            const std::uint32_t whole = r.vas().read32(a + off);
            const std::uint32_t again = r.vas().read32(a + off);
            const std::uint64_t whole_noted = holes(r) - noted;
            for (int b = 0; b < 8; ++b)
                r.vas().read8(a + off + b % 4);
            if (whole != bytes || again != bytes || whole_noted != holes(r) - noted - whole_noted) {
                if (wrong++ == 0)
                    first = c->name + std::string("+") + std::to_string(off);
            }
            std::string name;
            for (int b = 0; b < 8 && r.vas().read8(a + off + b); ++b)
                name.push_back(static_cast<char>(r.vas().read8(a + off + b)));
            text += r.vas().read_cstring(a + off, 8) != name;
        }
    }
    INFO(first);
    CHECK(wrong == 0);
    CHECK(text == 0);
}

// A freed block is used again for the next one of its size, empty.
TEST_CASE("the Lua's freed blocks read nothing and come back empty")
{
    Options o;
    Runtime r(o);
    Vas& v = r.vas();
    const Addr a = v.alloc(4, RegionKind::Heap, "a");
    const Addr b = v.alloc(4, RegionKind::Heap, "b");
    v.write32(a, 0x11223344);
    v.write32(b, 0x55667788);
    CHECK(v.free(a));
    CHECK_FALSE(v.free(a));
    CHECK(v.read32(a) == 0);
    CHECK(v.to_host(a) == nullptr);
    CHECK(v.read32(b) == 0x55667788);
    CHECK(v.read32(b + 4) == 0); // past its end
    CHECK(v.alloc(9, RegionKind::Heap, "c") == a); // rounds to the same room
    CHECK(v.read32(a) == 0);
    v.write32(a + 5, 0x01020304);
    CHECK(v.read32(a + 5) == 0x01020304);
    // Another size gets its own.
    CHECK(v.free(b));
    const Addr d = v.alloc(0x30, RegionKind::Heap, "d");
    CHECK(d != b);
    CHECK(v.alloc(1, RegionKind::Heap, "e") == b);
    // More than the table of blocks holds.
    const Addr big = v.alloc(0x3000000, RegionKind::Heap, "big");
    const Addr after = v.alloc(8, RegionKind::Heap, "after");
    v.write32(after, 7);
    v.write32(big + 0x2FFFFFC, 8);
    CHECK(v.read32(after) == 7);
    CHECK(v.read32(big + 0x2FFFFFC) == 8);
    CHECK(v.free(big));
    CHECK(v.read32(big) == 0);
    CHECK(v.read32(after) == 7);
    CHECK(v.alloc(0x3000000, RegionKind::Heap, "big") == big);
    CHECK(v.read32(big + 0x2FFFFFC) == 0);
    v.write32(big + 0x10, 9);
    CHECK(v.to_view(v.to_host(big + 0x10), nullptr) == big + 0x10);
}

// Vas::object_at is what an engine call's adapter (engine_host.cpp) makes of
// an address the Lua passes: only that class's objects, never a cast.
TEST_CASE("an address of another class is no object of the asked one")
{
    Options o;
    Runtime r(o);
    CDimm dimm;
    const Addr view = r.vas().view_of(&dimm);
    CHECK(r.vas().object_at<CDimm>(view) == &dimm);
    // a member, at its exe offset
    CHECK(r.vas().object_at<CDimmKeyTable>(view + 0x24C) == &dimm.m_cKeyTable);
    CHECK(r.vas().object_at<CDimm>(view + 0x24C) == nullptr);
    CHECK(r.vas().object_at<CDimmKeyTable>(view) == nullptr);
    CHECK(r.vas().object_at<CDimmKeyTable>(view + 0x24D) == nullptr);
    CHECK(r.vas().object_at<CDimm>(view + 0x2A8) == nullptr);
    CHECK(r.vas().object_at<CString>(view) == nullptr);

    // Derived to base, not the other way, and no pointer to a wrong object
    // gets into the engine.
    C2DArray array;
    const Addr other = r.vas().view_of(&array);
    CHECK(class_is_a(find_class_named("CGameSprite")->key, find_class_named("CGameObject")->key));
    CHECK_FALSE(class_is_a(find_class_named("CGameObject")->key, find_class_named("CGameSprite")->key));
    CDimmKeyTable& kt = dimm.m_cKeyTable;
    REQUIRE(kt.BuildNewTable(8) == TRUE);
    CDimmKeyTableEntry* const entries = kt.m_pNewEntries;
    r.vas().write32(view + 0x24C + 0x18, other);
    CHECK(kt.m_pNewEntries == entries);
    CHECK(r.log().count("pointer-unresolved") == 1);
    kt.m_pEntries = kt.m_pNewEntries;
    kt.DestroyTable(&dimm);
}

// An object the Lua constructs inside a larger block (IEex_MemoryManager
// lays several into one).
TEST_CASE("an adopted object covers its own part of the block")
{
    Options o;
    Runtime r(o);
    const Addr block = r.vas().alloc(0x20, RegionKind::Heap, "block");
    r.vas().write32(block, 0x11223344);
    r.vas().write32(block + 0xC, 0x55667788);
    int disposed = 0;
    auto* text = new CString("abc");
    REQUIRE(r.vas().adopt_typed(block + 8, text, type_desc<CString>(), [&disposed, text] { ++disposed; delete text; }));
    CHECK(r.vas().object_at<CString>(block + 8) == text);
    CHECK(r.vas().read_cstring(r.vas().read32(block + 8)) == "abc");
    CHECK(r.vas().read32(block) == 0x11223344);
    CHECK(r.vas().read32(block + 0xC) == 0x55667788);
    // the block's end is the object's
    CHECK(r.vas().free(block));
    CHECK(disposed == 1);
    CHECK(r.vas().object_at<CString>(block + 8) == nullptr);
    CHECK_FALSE(r.vas().adopt_typed(block + 0x1E, &disposed, type_desc<CString>(), nullptr));
}

// The Lua makes one effect after another in one entry; the engine deletes
// each, and the next one may be made in its memory or partly over it.
TEST_CASE("a new object where a deleted one was has its own address and class")
{
    Options o;
    Runtime r(o);
    alignas(16) unsigned char memory[2 * sizeof(CMessagePartyGold)];
    const TypeDesc* any = type_desc<CMessage*>();

    CMessage* first = new (memory) CMessagePartyGold(FALSE, FALSE, 100, 1, 2);
    CHECK(r.vas().object_at<CMessagePartyGold>(r.vas().to_view(first, any)) == first);
    first->~CMessage();

    CMessage* second = new (memory) CMessageFadeColor(FALSE, 1, 2, 3, 4, 5);
    const Addr a = r.vas().to_view(second, any);
    CHECK(r.vas().object_at<CMessageFadeColor>(a) == second);
    CHECK(r.vas().object_at<CMessagePartyGold>(a) == nullptr);
    second->~CMessage();

    CMessage* third = new (memory + 0x10) CMessagePartyGold(FALSE, FALSE, 100, 6, 7);
    const Addr b = r.vas().to_view(third, any);
    CHECK(r.vas().object_at<CMessagePartyGold>(b) == third);
    CHECK(r.vas().read32(b + 4) == static_cast<Addr>(third->m_targetId));
    CHECK(r.log().count("object-overrun") == 0);

    // The last byte of an object, read as a dword, is no access past its end.
    const std::uint32_t size = find_class_type(typeid(*third))->w32_size;
    r.vas().read32(b + size - 1);
    CHECK(r.log().count("object-overrun") == 0);
    r.vas().read32(b + size);
    CHECK(r.log().count("object-overrun") > 0);
    third->~CMessage();
}

// Vas::find keeps the regions it gave last.
TEST_CASE("an address read before answers for what is there now")
{
    Options o;
    Runtime r(o);
    CMessagePartyGold message(FALSE, FALSE, 100, 1, 2);
    const ClassInfo* cls = find_class_type(typeid(message));
    const std::uint32_t target = 4; // CMessage::m_targetId

    // An object put into a block that was read before, taken out again.
    const Addr block = r.vas().alloc(cls->w32_size + 0x20, RegionKind::Heap, "test");
    r.vas().write32(block + target, 0x1234);
    CHECK(r.vas().read32(block + target) == 0x1234);
    REQUIRE(r.vas().adopt(block, &message, cls, [] {}));
    CHECK(r.vas().read32(block + target) == static_cast<Addr>(message.m_targetId));
    CHECK(r.vas().find(block)->kind == RegionKind::Object);
    CHECK(r.vas().find(block + cls->w32_size)->kind == RegionKind::Heap);
    REQUIRE(r.vas().release_adopted(block));
    CHECK(r.vas().find(block)->kind == RegionKind::Heap);

    // A freed block is nobody's.
    REQUIRE(r.vas().free(block));
    CHECK(r.vas().find(block) == nullptr);
}

TEST_CASE("a std::vector reads as VC6's: allocator, first, last, end")
{
    Options o;
    Runtime r(o);
    CGameSpriteSpellList list;
    list.m_List.push_back({ 7, 1, 2, 3 });
    list.m_List.push_back({ 9, 4, 5, 6 });
    const Addr a = r.vas().view_of(&list);
    const Addr first = r.vas().read32(a + 4);
    CHECK(r.vas().read32(a + 8) - first == 2 * 0x10);
    CHECK(r.vas().read32(first) == 7);
    CHECK(r.vas().read32(first + 0x10) == 9);
    CHECK(r.vas().read32(first + 0x1C) == 6);
    r.vas().write32(first + 0x14, 44);
    CHECK(list.m_List[1].field_4 == 44);
}

// The engine frees a creature without a word; an effect gets its memory and is
// deleted while no Lua runs. Taken for the creature, its last state was read
// 40 KB past the effect, and a vector of nonsense there became a view of 4 GB
// that answered for every address: the next read crashed.
TEST_CASE("an effect deleted where a creature was is not read as the creature")
{
    Options o;
    Runtime r(o);
    const ClassInfo* sprite = find_class_named("CGameSprite");
    const ClassInfo* effect = find_class_named("CGameEffect");
    REQUIRE(sprite != nullptr);
    REQUIRE(effect != nullptr);
    std::vector<std::uint64_t> memory(sprite->host_size / 8 + 1, 0);
    memory[1] = 0x1122334455667788;

    Addr creature = 0;
    Addr alive = 0;
    {
        Vas::Entry entry(r.vas(), 1);
        creature = r.vas().map_object(memory.data(), sprite, "CGameSprite");
        r.vas().read8(creature + 8);
    }
    r.vas().object_gone(memory.data(), effect);
    CHECK(r.vas().find(creature)->gone);
    CHECK(r.vas().find(creature)->bytes.empty());

    // An effect the Lua has in hand still reads as it was.
    {
        Vas::Entry entry(r.vas(), 1);
        alive = r.vas().map_object(memory.data(), effect, "CGameEffect");
        r.vas().read8(alive + 8);
        r.vas().object_gone(memory.data(), effect);
        CHECK(r.vas().find(alive)->gone);
        CHECK(r.vas().find(alive)->bytes.size() == effect->w32_size);
    }
}

TEST_CASE("a std::vector of impossible length reads as empty")
{
    Options o;
    Runtime r(o);
    static CGameSpriteSpellListEntry entry {};
    const TypeDesc d { Kind::Vector, false, 0, nullptr, type_desc<CGameSpriteSpellListEntry>(), 0, false, false, false,
        nullptr, [](const void*, const void** first, std::uint32_t* count) {
            *first = &entry;
            *count = static_cast<std::uint32_t>(-0x507B);
        } };
    const MemberInfo m { "m_List", 0, 0x10, 0, &d };
    ClassInfo c = *find_class_named("CGameSpriteSpellList");
    c.members = &m;
    c.member_count = 1;
    int host = 0;
    const Addr a = r.vas().map_object(&host, &c, "test");
    CHECK(r.vas().read32(a + 4) == 0);
    CHECK(r.vas().read32(a + 8) == 0);
    CHECK(r.log().count("vector-length") > 0);
}

// The compiler works out the host side of the tables, so another compiler's
// layout moves with them. What it must not break, on any build: every type
// has its own key, no member leaves its class, members that are apart in the
// exe are apart here, and a plain value has the exe's size, or the
// pointer's where the exe has 4 bytes (INT_PTR; on LP64 hosts also `long`).
TEST_CASE("the layout tables hold in this compiler's layout")
{
    std::set<const void*> keys;
    std::size_t members = 0;
    for (std::size_t i = 0; i < class_count(); ++i) {
        const ClassInfo* c = class_at(i);
        INFO(c->name);
        CHECK(keys.insert(c->key).second);
        CHECK(find_class(c->key) != nullptr);
        for (std::uint32_t m = 0; m < c->member_count; ++m, ++members) {
            const MemberInfo& a = c->members[m];
            INFO(a.name);
            CHECK(a.host_off + a.type->host_size <= c->host_size);
            const TypeDesc* t = a.type;
            std::uint32_t exe_size = a.w32_size;
            for (; t->kind == Kind::Array && t->count != 0; t = t->elem) {
                CHECK(t->host_size == t->count * t->elem->host_size);
                CHECK(exe_size % t->count == 0);
                exe_size /= t->count;
            }
            if (t->kind == Kind::Scalar)
                CHECK((t->host_size == exe_size || (t->host_size == sizeof(void*) && exe_size == 4)));
            else if (t->kind == Kind::Pointer)
                CHECK((t->host_size == sizeof(void*) && exe_size == 4));
            else if (t->kind == Kind::Class)
                if (const ClassInfo* k = find_class(t->key))
                    CHECK((k->host_size == t->host_size && k->w32_size == exe_size));
            for (std::uint32_t n = m + 1; n < c->member_count; ++n) {
                const MemberInfo& b = c->members[n];
                INFO(b.name);
                if (a.w32_off + a.w32_size <= b.w32_off)
                    CHECK((a.host_off + a.type->host_size <= b.host_off || b.host_off + b.type->host_size <= a.host_off));
            }
        }
    }
    CHECK(members > 5000);
}

// On a 32-bit build, the generated tables and this build's layout must
// agree member for member wherever the layout work matches the exe; a
// mismatch is a layout bug the 32-bit pins have not caught yet.
TEST_CASE("32-bit: exe offsets equal host offsets")
{
    if (sizeof(void*) != 4)
        SKIP("the identity holds only on the 32-bit build");
    int mismatches = 0;
    for (std::size_t i = 0; i < class_count(); ++i) {
        const ClassInfo* c = class_at(i);
        for (std::uint32_t m = 0; m < c->member_count; ++m) {
            const std::uint32_t exe = c->members[m].w32_off, host = c->members[m].host_off;
            // The classes our Win32 build pads where the exe does not
            // (REALIGNED in tools/ieex/gen_layout.py): at most 0x2C later.
            const std::string n = c->name;
            const bool padded = n == "CBaldurChitin" || n == "CGameArea" || n.rfind("CScreen", 0) == 0
                || n.rfind("CUIControl", 0) == 0;
            if (exe != host && !(padded && host > exe && host - exe <= 0x2C)) {
                UNSCOPED_INFO(c->name << "::" << c->members[m].name);
                ++mismatches;
            }
        }
    }
    CHECK(mismatches == 0);
}

// The whole IWD2EE boot, when the IWD2EE folder is present (it is never
// part of iwd2r): IWD2R_IWD2EE_OVERRIDE, else the usual reference checkout.
TEST_CASE("IWD2EE's IEex boot completes")
{
    std::string dir;
    if (const char* e = std::getenv("IWD2R_IWD2EE_OVERRIDE"))
        dir = e;
    else if (const char* h = std::getenv("HOME"))
        dir = std::string(h) + "/.local/share/iwd2r/refs/IWD2EE/iwd2ee/ieex_override";
    if (dir.empty() || !std::filesystem::is_regular_file(dir + "/M__IEex.lua"))
        SKIP("no IWD2EE ieex_override folder (set IWD2R_IWD2EE_OVERRIDE)");
    Options o;
    o.override_dir = dir;
    o.game_dir = std::filesystem::temp_directory_path().string() + "/";
    Runtime r(o);
    CHECK(r.boot());
    r.finish();
    // Hundreds of hook sites: the exact count follows IWD2EE's version.
    CHECK(r.log().count("patch") > 300);
    CHECK(r.log().count("lua-error") == 0);
    CHECK(r.log().count("hook-error") == 0);
}

// math.random must give the sequences of the LuaJIT 2.0.5 IWD2EE ships
// (lua51.dll reports "LuaJIT 2.0.5"): IWD2EE seeds it with os.time() and its
// rolls follow. Reference: the first 100 numbers per seed and form from
// LuaJIT 2.0.5 (commit 0bf80b07, x86-64), which LuaJIT 2.1 reproduced bit for
// bit. On FMA targets this holds only because third_party/luajit builds
// lib_math.c with -ffp-contract=off.
namespace {

struct RandomGolden {
    const char* seed;
    const char* expr;
    const char* numbers;
};

const RandomGolden kRandomGolden[] = {
    { "1", "string.format(\"%.17g\", math.random())",
        "0.3238105623786367 0.013613396334358319 0.91272211102583189 0.29870373331795941 0.10823745140267671 0.10534841446173493 0.23915525894522549 0.83858243215692108 0.96650617770743885 0.36145338888056777 0.56247282527095455 0.93278886511081005 0.41334155570218756 0.53753934488149313 0.94708441383522213 0.83285937269105559 0.079665801566356498 0.60909416066767719 0.4510042453183507 0.5323430242565661 0.69427900472120041 0.57250374753747835 0.041454023533122664 0.65087031193327882 0.27345900742503426 0.60251115972843472 0.81634331514032743 0.25807324762393047 0.16348685575204658 0.90333842608320158 0.56289518114525428 0.40914582455079485 0.50633442261297601 0.16339888103234324 0.27106793349917435 0.19031411588399783 0.67532323937334127 0.67910012476898318 0.11576153757647289 0.95339001624873743 0.57298984237274841 0.14741843635909646 0.079784390874788391 0.39143864229294278 0.99726243092765365 0.97029735471244472 0.52422847342264456 0.89019264429959422 0.51385486305039829 0.66378198093912411 0.36487194665343625 0.69398445207896664 0.72852306713541704 0.30675962727967532 0.14398499365071071 0.0039037838060802521 0.94462588596880659 0.74993574771645743 0.51104845383742492 0.56247393747663477 0.72005985831704122 0.29283822945234372 0.35386190583947719 0.23172169238091733 0.47901552942786174 0.78273728766943207 0.65559777769959537 0.79870227042543429 0.037853084479526622 0.63198014221073651 0.9793112068320633 0.88221859027720484 0.82102090613740075 0.86658205200513505 0.42550343611117802 0.94358143080194523 0.69922270934323816 0.074243857835939231 0.40951089206368407 0.39989774001232314 0.91834762032596129 0.15141492848113591 0.37422804041654967 0.067879496325550237 0.74521367109492709 0.10729631740144896 0.34482127959341868 0.39515660327415891 0.81411741311161689 0.67703176076103611 0.8468281800737163 0.19587067354920462 0.18779679701014507 0.41594565328782362 0.23631962968505471 0.96577190332898821 0.65456555354926271 0.48794884715128117 0.68879893540291892 0.79432809844510799" },
    { "1", "math.random(20)",
        "7 1 19 6 3 3 5 17 20 8 12 19 9 11 19 17 2 13 10 11 14 12 1 14 6 13 17 6 4 19 12 9 11 4 6 4 14 14 3 20 12 3 2 8 20 20 11 18 11 14 8 14 15 7 3 1 19 15 11 12 15 6 8 5 10 16 14 16 1 13 20 18 17 18 9 19 14 2 9 8 19 4 8 2 15 3 7 8 17 14 17 4 4 9 5 20 14 10 14 16" },
    { "1", "math.random(3, 18)",
        "8 3 17 7 4 4 6 16 18 8 11 17 9 11 18 16 4 12 10 11 14 12 3 13 7 12 16 7 5 17 12 9 11 5 7 6 13 13 4 18 12 5 4 9 18 18 11 17 11 13 8 14 14 7 5 3 18 14 11 11 14 7 8 6 10 15 13 15 3 13 18 17 16 16 9 18 14 4 9 9 17 5 8 4 14 4 8 9 16 13 16 6 6 9 6 18 13 10 14 15" },
    { "42", "string.format(\"%.17g\", math.random())",
        "0.95607928791821051 0.0089557217859255189 0.53860053951484144 0.43411331710630252 0.71972511077590862 0.81444765542994713 0.066650041047173092 0.19550931603126398 0.52703566530006829 0.68434115099468817 0.60093024223901437 0.21933974843735671 0.82245641421305193 0.73710724762292568 0.73610648510333743 0.60328860672285223 0.83195893941272137 0.31191074248126816 0.62025843941245973 0.9998795741829043 0.56095244751288287 0.19755726947695362 0.50279041893639853 0.93764674567510831 0.58442802092317359 0.86839216037485634 0.6798062397099176 0.58584560438539279 0.83416807995517051 0.42421586976053738 0.97809897820821656 0.48192498211907875 0.090988304118996055 0.77447617398482516 0.9548893917804917 0.76689969206448261 0.65710669644305564 0.30477359914633806 0.40843998506708634 0.010165538349230507 0.36471932312672894 0.22531481338848458 0.9195952890709671 0.49599392523593511 0.23079621838392428 0.65258442415291107 0.98571009429948009 0.90912050829931057 0.070684958281862054 0.080817322369900468 0.014440144243967445 0.44301698151492364 0.33769037983530392 0.16482097380544403 0.60877530920651535 0.030612720203124111 0.14030269370331361 0.9356005338829223 0.013649709375413765 0.89365907520693133 0.37900185246833185 0.87516164981587496 0.53519344495355603 0.52684974387767336 0.49899614363101041 0.82605458678523669 0.61688251626988921 0.18355629211322411 0.18828323068617681 0.059487500767615664 0.64353249556047554 0.47377352231155112 0.63514067059124057 0.66336459239133361 0.38740151579554016 0.67222205441780747 0.57359186799705508 0.52939011273043768 0.15753836275086419 0.8493034578589822 0.37258110922443688 0.23041079557379285 0.068812416483757133 0.73347022825455355 0.40753029350068926 0.05473558060281758 0.93351428616915388 0.28218768441714648 0.99055963476986597 0.004901348905079761 0.51635426719897737 0.34429934469292856 0.31701082198097397 0.91530966446154194 0.50296783546259927 0.65699815288777486 0.87428076927200338 0.81510838626669369 0.19752982355815618 0.34588713143515637" },
    { "42", "math.random(20)",
        "20 1 11 9 15 17 2 4 11 14 13 5 17 15 15 13 17 7 13 20 12 4 11 19 12 18 14 12 17 9 20 10 2 16 20 16 14 7 9 1 8 5 19 10 5 14 20 19 2 2 1 9 7 4 13 1 3 19 1 18 8 18 11 11 10 17 13 4 4 2 13 10 13 14 8 14 12 11 4 17 8 5 2 15 9 2 19 6 20 1 11 7 7 19 11 14 18 17 4 7" },
    { "42", "math.random(3, 18)",
        "18 3 11 9 14 16 4 6 11 13 12 6 16 14 14 12 16 7 12 18 11 6 11 18 12 16 13 12 16 9 18 10 4 15 18 15 13 7 9 3 8 6 17 10 6 13 18 17 4 4 3 10 8 5 12 3 5 17 3 17 9 17 11 11 10 16 12 5 6 3 13 10 13 13 9 13 12 11 5 16 8 6 4 14 9 3 17 7 18 3 11 8 8 17 11 13 16 16 6 8" },
    { "1766016000", "string.format(\"%.17g\", math.random())",
        "0.34415389956882247 0.69208896414089072 0.0018060933453714068 0.35804465870260471 0.22787641944376325 0.0049646206814120131 0.29545202319371033 0.31873429457367419 0.10253537103720189 0.2747394884909129 0.30638303533728983 0.0029175249583173191 0.43657037349072381 0.26780325017443962 0.74403624233287524 0.4691767139874945 0.43430764071611727 0.86440019947359858 0.84624761465400966 0.58563222063089682 0.019063973759091857 0.27084872066349597 0.12044931821898786 0.66564130400007127 0.73983202831508077 0.49833973230935502 0.13580984867562895 0.31433596018697063 0.69132920279340704 0.11878577670842017 0.023397317892838387 0.09650591882465398 0.062937545087117241 0.9249189163122189 0.20998538340920425 0.86060239409307693 0.78870330608683625 0.8048658600102323 0.37598951935641134 0.50264783673489566 0.93218434798492633 0.49232474219868183 0.81120883956663548 0.64899577402875219 0.60718978642310528 0.90146000343188915 0.95344882774151496 0.13907518678130826 0.74404092664475008 0.78379701198112728 0.74594879398633362 0.75763600483468441 0.34824816793459812 0.90471667228106489 0.69005919850772401 0.30236796986191217 0.029423602517762326 0.25733377498879695 0.66658400609194435 0.99508845071752727 0.67702135233353178 0.41152401320166532 0.30220093461819442 0.6071637694107006 0.15570807978915879 0.94538443199917599 0.49679335730416652 0.46824865238058266 0.67789860515275779 0.16227458174566478 0.56346560263442447 0.030817743458581015 0.32233047231327272 0.12924230593078634 0.57474745599943855 0.25534067893451562 0.69505738088924729 0.50756590305459515 0.96857933899133508 0.25768871382407732 0.58998967432082194 0.90068868913537203 0.10585116627061186 0.86717897537370736 0.084456562492944309 0.79894184697970916 0.41399193535471701 0.64492382931212777 0.24132413113060558 0.50647892624098101 0.20391304267686672 0.089015800489515406 0.035169751839615904 0.62452378592898294 0.68734525742745367 0.15557018238984521 0.2190239428738292 0.67530980481904157 0.047349446255644967 0.46206526588173968" },
    { "1766016000", "math.random(20)",
        "7 14 1 8 5 1 6 7 3 6 7 1 9 6 15 10 9 18 17 12 1 6 3 14 15 10 3 7 14 3 1 2 2 19 5 18 16 17 8 11 19 10 17 13 13 19 20 3 15 16 15 16 7 19 14 7 1 6 14 20 14 9 7 13 4 19 10 10 14 4 12 1 7 3 12 6 14 11 20 6 12 19 3 18 2 16 9 13 5 11 5 2 1 13 14 4 5 14 1 10" },
    { "1766016000", "math.random(3, 18)",
        "8 14 3 8 6 3 7 8 4 7 7 3 9 7 14 10 9 16 16 12 3 7 4 13 14 10 5 8 14 4 3 4 4 17 6 16 15 15 9 11 17 10 15 13 12 17 18 5 14 15 14 15 8 17 14 7 3 7 13 18 13 9 7 12 5 18 10 10 13 5 12 3 8 5 12 7 14 11 18 7 12 17 4 16 4 15 9 13 6 11 6 4 3 12 13 5 6 13 3 10" },
};

} // namespace

TEST_CASE("math.random repeats LuaJIT 2.0.5's sequences")
{
    Options o;
    Runtime r(o);
    for (const RandomGolden& g : kRandomGolden) {
        INFO("seed " << g.seed << ", " << g.expr);
        const std::string code = std::string("(function() math.randomseed(") + g.seed
            + ") local t = {} for i = 1, 100 do t[i] = " + g.expr
            + " end return table.concat(t, ' ') end)()";
        CHECK(eval_s(r, code) == g.numbers);
    }
    // a hot loop, so the JIT-compiled math.random runs too
    CHECK(eval(r, "(function() math.randomseed(7) local s = 0 for i = 1, 100000 do "
                  "s = s + math.random(1, 100) end return s end)()")
        == 5051432);
}

TEST_CASE("a feature's key: on unless it says off")
{
    using iwd2ee::ui::ParseSwitch;
    for (const char* on : { "on", "ON", "1", "yes", "", "true" }) {
        CHECK(ParseSwitch(on));
    }
    for (const char* off : { "off", "Off", "0", "no", "FALSE" }) {
        CHECK_FALSE(ParseSwitch(off));
    }
}

TEST_CASE("a key's name in Keymap.ini")
{
    using iwd2ee::ui::ParseKey;
    using iwd2ee::ui::WriteKey;
    const auto code = [](const char* value) { return ParseKey(value).code; };
    CHECK(code("`") == 0xC0);
    CHECK(code(";") == 0xBA);
    CHECK(code("'") == 0xDE);
    CHECK(code("q") == 'Q');
    CHECK(code("7") == '7');
    CHECK(code("Up") == 0x26);
    CHECK(code("Keypad 0") == 0x60);
    CHECK(code("Keypad 9") == 0x69);
    for (const char* none : { "", "None", "up", "Keypad", "Keypad 10", "\xe9", "CTRL-", "CTRL-None" }) {
        CHECK(ParseKey(none) == iwd2ee::ui::Key());
    }
    for (const char* ctrl : { "CTRL-", "ctrl-", "Ctrl-" }) {
        CHECK(ParseKey(ctrl + std::string("Left")).ctrl);
        CHECK(WriteKey(ParseKey(ctrl + std::string("Left"))) == "CTRL-Left");
    }
    for (const char* name : { "", "A", "0", "\\", "]", "-", "Down", "Keypad 5", "CTRL-Q", "CTRL--", "CTRL-Keypad 7" }) {
        CHECK(WriteKey(ParseKey(name)) == name);
    }
}

TEST_CASE("what a key of [IEex] does")
{
    using namespace iwd2ee::ui;
    Key keys[kCustomKeys];
    keys[kKeyUp] = ParseKey("Up");
    keys[kKeyQuickloot] = ParseKey("CTRL-Up");
    CHECK(FindCustomKey(keys, ParseKey("Up")) == kKeyUp);
    CHECK(FindCustomKey(keys, ParseKey("CTRL-Up")) == kKeyQuickloot);
    CHECK(FindCustomKey(keys, ParseKey("Down")) == -1);
    CHECK(FindCustomKey(keys, Key()) == -1);
    keys[kKeyCastBuffs] = ParseKey("Up");
    CHECK(FindCustomKey(keys, ParseKey("Up")) == kKeyCastBuffs);
}

TEST_CASE("the way that held keys scroll")
{
    using namespace iwd2ee::ui;
    const auto way = [](std::initializer_list<int> keys) {
        ScrollWay w;
        for (int key : keys) {
            w.Hold(key);
        }
        return std::make_pair(w.x, w.y);
    };
    CHECK(way({}) == std::make_pair(0, 0));
    CHECK(way({ kKeyUp }) == std::make_pair(0, -1));
    CHECK(way({ kKeyUp, kKeyRight2 }) == std::make_pair(1, -1));
    CHECK(way({ kKeyLeft, kKeyDown, kKeyRight }) == std::make_pair(1, 1));
    CHECK(way({ kKeyUp, kKeyBottomLeft2 }) == std::make_pair(-1, 1));
    CHECK(way({ kKeyCastBuffs }) == std::make_pair(0, 0));
}

TEST_CASE("the script that ends a cut scene")
{
    std::string script = "before";
    CHECK(iwd2ee::ui::ParseSkipScript("ex_current_cutscene_skip_target = 'USSKP01'", &script));
    CHECK(script == "USSKP01");
    CHECK(iwd2ee::ui::ParseSkipScript("ex_current_cutscene_skip_target = ''", &script));
    CHECK(script.empty());
    CHECK_FALSE(iwd2ee::ui::ParseSkipScript("ex_current_cutscene_skip_target = '", &script));
    CHECK_FALSE(iwd2ee::ui::ParseSkipScript("ex_current_cutscene_skip_target = 'TOOLONGNAME'", &script));
    CHECK_FALSE(iwd2ee::ui::ParseSkipScript("IEex_SetBanter()", &script));
    CHECK_FALSE(iwd2ee::ui::ParseSkipScript("", &script));
}

TEST_CASE("the text of a dialog's conditions and actions")
{
    using namespace iwd2ee::script;
    CHECK(ClosingParen("Global(\"A\",\"B\",1) True()") == 16);
    CHECK(ClosingParen("IEex_Lua(\"F(Me(It), 0)\") X()") == 23);
    CHECK(ClosingParen("IEex_Lua(\"F()") == -1);
    CHECK(ClosingParen("") == -1);

    const auto alnum = [](char c) { return std::isalnum(static_cast<unsigned char>(c)) != 0; };
    CHECK(Strip(" !Global( \"A b\" , 1 ) // no", alnum) == "!Global(\"A b\",1)");
    CHECK(Strip("IEex_Lua(\"return F({['x'] = 1}) // 2\")", alnum) == "IEex_Lua(\"return F({['x'] = 1}) // 2\")");
    CHECK(Strip("a/b=c;[1.-2]*#_", alnum) == "abc[1.-2]*#_");
}

TEST_CASE("a script's line of Lua")
{
    Runtime rt { Options() };
    bool holds = true;
    CHECK(rt.run_script(0, "seen = IEex_Lua_ActorID; IEex_Lua_ActorID = 0", 77, &holds));
    CHECK_FALSE(holds);
    CHECK(rt.run_script(0, "return seen == 77", 5, &holds));
    CHECK(holds);
    // Compiled once, asked again.
    CHECK(rt.run_script(0, "return seen == IEex_Lua_ActorID", 77, &holds));
    CHECK(holds);
    CHECK(rt.run_script(0, "return seen == IEex_Lua_ActorID", 78, &holds));
    CHECK_FALSE(holds);
    // Lines that fail, twice each: said once, and the next one runs.
    for (int i = 0; i < 2; i++) {
        CHECK_FALSE(rt.run_script(0, "return F({1}})", 1, &holds));
        CHECK_FALSE(rt.run_script(0, "return NoSuchRule()", 1, &holds));
    }
    CHECK(rt.run_script(0, "return true", 1, &holds));
    CHECK(holds);
    CHECK_FALSE(rt.run_script(1, "return true", 1, &holds)); // no such state
}

// An effect's rule applies an effect, which asks the rule again: the mod has
// such circles, and a thread's stack on Windows holds 1 MB.
TEST_CASE("the Lua and the engine calling each other without end are stopped")
{
    static Runtime* rt;
    Runtime runtime { Options() };
    rt = &runtime;
    lua_pushcfunction(runtime.lua(), [](lua_State*) {
        volatile char frame[4096]; // what the engine puts between two calls
        frame[0] = 0;
        rt->call_global(0, "Rule", {}, nullptr);
        return static_cast<int>(frame[0]);
    });
    lua_setglobal(runtime.lua(), "ApplyEffect");

    exec(runtime, "asked = 0; function Rule() asked = asked + 1; ApplyEffect() end");
    CHECK(runtime.call_global(0, "Rule", {}, nullptr));
    CHECK(eval(runtime, "asked") > 40); // more than any spell of the mod needs
    CHECK(eval(runtime, "asked") <= 128);
    CHECK(runtime.log().count("lua-circle") == 1);

    // Two at each level end as well, and the next call is a new chain.
    exec(runtime, "asked = 0; function Rule() asked = asked + 1; ApplyEffect(); ApplyEffect() end");
    CHECK(runtime.call_global(0, "Rule", {}, nullptr));
    CHECK(eval(runtime, "asked") <= 128);
    exec(runtime, "asked = 0; function Rule() asked = asked + 1; if asked < 40 then ApplyEffect() end end");
    CHECK(runtime.call_global(0, "Rule", {}, nullptr));
    CHECK(eval(runtime, "asked") == 40);
}

TEST_CASE("action indicators: the orders and their spells")
{
    using namespace iwd2ee::ui;
    CHECK(SpellFile(1101) == "SPPR101");
    CHECK(SpellFile(2005) == "SPWI005");
    CHECK(SpellFile(4999) == "SPCL999");
    CHECK(SpellFile(0).empty());
    CHECK(SpellFile(5001).empty());
    CHECK(OrderPicture(kOrderTalk) == 19);
    CHECK(OrderPicture(kOrderMove) == -1);
    CHECK(IsCast(192));
    CHECK(IsAttack(134));
    CHECK(IsItemUse(97));
}

TEST_CASE("action indicators: an order outlasts a pause, a move waits")
{
    iwd2ee::ui::OrderMemory<int> memory;
    // Nothing yet, and the first two ticks of a move show nothing.
    CHECK_FALSE(memory.Shows(0));
    CHECK(memory.Last() == nullptr);
    memory.Keep(0, false);
    for (int i = 0; i < 2; i++) {
        CHECK_FALSE(memory.Shows(23));
        CHECK(memory.Last() == nullptr);
        memory.Keep(0, false);
    }
    CHECK(memory.Shows(23));
    memory.Keep(23, true);
    // An attack at once; two ticks without an order still show it.
    CHECK(memory.Shows(3));
    memory.Keep(3, true);
    for (int i = 0; i < 2; i++) {
        CHECK_FALSE(memory.Shows(0));
        REQUIRE(memory.Last() != nullptr);
        CHECK(*memory.Last() == 3);
        memory.Keep(3, false);
    }
    CHECK_FALSE(memory.Shows(0));
    CHECK(memory.Last() == nullptr);
    memory.Keep(0, false);
    // A move between two blows is not seen: the attack stays.
    CHECK(memory.Shows(3));
    memory.Keep(3, true);
    for (int i = 0; i < 2; i++) {
        CHECK_FALSE(memory.Shows(23));
        REQUIRE(memory.Last() != nullptr);
        memory.Keep(*memory.Last(), false);
    }
    CHECK(memory.Shows(3));
}

TEST_CASE("action indicators: a picture made smaller")
{
    using namespace iwd2ee::ui;
    // Half opaque white over nothing: half as opaque, still white.
    const Picture from { 2, 2, { 0xFFFFFFFF, 0, 0xFFFFFFFF, 0 } };
    const Picture to = Fit(from, 1, 1);
    REQUIRE(to.pixels.size() == 1);
    CHECK(to.pixels[0] == 0x80FFFFFF);
    CHECK(Over(0x000000, to.pixels[0]) == 0x808080);
    CHECK(Over(0x123456, 0) == 0x123456);
    // The shape stays: 42x37 in 24x24.
    const Picture wide = Fit({ 42, 37, std::vector<std::uint32_t>(42 * 37, 0xFF204060) }, 24, 24);
    CHECK(wide.width == 24);
    CHECK(wide.height == 21);
    CHECK(wide.pixels[24 * 21 - 1] == 0xFF204060);
}

TEST_CASE("quickloot: distance on the ground and the page shown")
{
    using namespace iwd2ee::ui;
    CHECK(GroundDistance(0, 0) == 0);
    CHECK(GroundDistance(-100, 0) == 100);
    CHECK(GroundDistance(0, 75) == 100);
    CHECK(GroundDistance(30, -30) == 50);
    CHECK(GroundDistance(1, 1) == 1); // 1.67

    // Ten slots: 25 items have pages at 0, 10 and 15.
    CHECK(ClampFirst(10, 25, 10) == 10);
    CHECK(ClampFirst(20, 25, 10) == 15);
    CHECK(ClampFirst(-10, 25, 10) == 0);
    // The last page loses an item.
    CHECK(ClampFirst(15, 24, 10) == 14);
    // Everything fits.
    CHECK(ClampFirst(10, 10, 10) == 0);
    CHECK(ClampFirst(5, 0, 10) == 0);
}

TEST_CASE("level-up: how many levels the clicks on a class ask for")
{
    iwd2ee::ui::LevelChoice c;
    CHECK(c.Take(3) == 3); // no class yet: all, as the engine
    CHECK(c.Take(0) == 0);
    c.Click(5, 3);
    CHECK(c.Take(3) == 1);
    c.Click(5, 3);
    CHECK(c.Take(3) == 2);
    c.Click(5, 3);
    c.Click(5, 3); // more than the experience is enough for
    CHECK(c.Take(3) == 3);
    c.Click(9, 3); // another class starts at one
    CHECK(c.Take(3) == 1);
    c.Click(5, 3);
    CHECK(c.Take(3) == 1);
    c.Click(5, 3);
    CHECK(c.Take(1) == 1); // never more than there are
    c.Reset();
    CHECK(c.Take(3) == 3);
    c.Click(5, 1);
    c.Click(5, 1);
    CHECK(c.Take(1) == 1);
}

TEST_CASE("level-up: exchanged spells and skill points")
{
    iwd2ee::ui::ExchangeRule sorcerer;
    sorcerer.nBehind = 4;
    for (int n = 6; n <= 50; n += 2) {
        sorcerer.gains[n] = 1;
    }
    CHECK(sorcerer.Gained(6, 1) == 0); // the installer's choice is off
    sorcerer.bOn = true;
    CHECK(sorcerer.Gained(5, 1) == 0);
    CHECK(sorcerer.Gained(6, 1) == 1);
    CHECK(sorcerer.Gained(7, 1) == 0);
    CHECK(sorcerer.Gained(10, 4) == 2); // 7 to 10
    CHECK(sorcerer.Gained(4, 4) == 0);
    CHECK(sorcerer.Gained(60, 1) == 0);
    CHECK(sorcerer.LevelsBack(6, false) == 2);

    iwd2ee::ui::ExchangeRule bard;
    bard.nBehind = 6;
    CHECK(bard.LevelsBack(7, true) == 2);
    CHECK(bard.LevelsBack(10, true) == 4);

    using iwd2ee::ui::SkillPoints;
    CHECK(SkillPoints(9, 2, 3, 0, false) == 15);
    CHECK(SkillPoints(9, -4, 3, 0, false) == 3); // not below one a level
    CHECK(SkillPoints(9, -4, 3, 1, true) == 7);
}

TEST_CASE("cleric creation: only the overflow of the regular list uses row three")
{
    using iwd2ee::ui::ClericRow;
    CHECK(ClericRow::Count(0, false) == 0);
    CHECK(ClericRow::Count(12, false) == 0);
    CHECK(ClericRow::Count(13, false) == 1);
    CHECK(ClericRow::Count(18, false) == 6);
    CHECK(ClericRow::Count(19, false) == 6);
    CHECK(ClericRow::Count(18, true) == 0);
}

TEST_CASE("ability scores: a set of dice that is too low is rolled again")
{
    using iwd2ee::ui::AbilityScores;
    const int sets[4][6][4] = {
        { { 1, 1, 1, 1 }, { 1, 1, 1, 1 }, { 1, 1, 1, 1 }, { 1, 1, 1, 1 }, { 1, 1, 1, 1 }, { 1, 1, 1, 1 } },
        // 78, but none of 14
        { { 5, 1, 4, 4 }, { 5, 1, 4, 4 }, { 5, 1, 4, 4 }, { 5, 1, 4, 4 }, { 5, 1, 4, 4 }, { 5, 1, 4, 4 } },
        // 18 and 59
        { { 6, 6, 6, 6 }, { 3, 3, 3, 3 }, { 3, 3, 3, 3 }, { 3, 3, 3, 3 }, { 3, 3, 3, 3 }, { 1, 1, 2, 2 } },
        // 3, 18, 14, 9, 12, 4: 60
        { { 1, 1, 1, 1 }, { 6, 6, 1, 6 }, { 5, 4, 5, 2 }, { 3, 3, 3, 3 }, { 4, 1, 4, 4 }, { 1, 1, 1, 2 } },
    };
    int nDie = 0;
    int nSides = 0;
    const auto random = [&](int n) {
        nSides = n;
        const int i = nDie++;
        return sets[i / 24][i % 24 / 4][i % 4];
    };
    AbilityScores s;
    const int deepGnome[] = { -2, 2, 0, 0, 2, -4 };
    std::copy(deepGnome, deepGnome + 6, s.bonus);
    s.Reroll(random);
    CHECK(nDie == 96);
    CHECK(nSides == 6);
    const int expected[] = { 1, 20, 14, 9, 14, 1 };
    CHECK(std::equal(expected, expected + 6, s.now.scores));
    CHECK(s.now.open.empty());
    CHECK(!s.stored.Any());
}

TEST_CASE("ability scores: the moves keep the total")
{
    using iwd2ee::ui::AbilityRules;
    using iwd2ee::ui::AbilityScores;
    AbilityScores s;
    s.rules.nWay = AbilityRules::kAssign;
    s.Forget();
    const int deepGnome[] = { -2, 2, 0, 0, 2, -4 };
    std::copy(deepGnome, deepGnome + 6, s.bonus);
    int nDie = 0;
    const auto random = [&](int) { return nDie++ % 6 + 1; }; // 9, 13, 15, 9, 13, 15
    s.Reroll(random);
    const int nTotal = s.Total();
    CHECK(s.StoredTotal() == 0);
    s.Store();
    s.TakeAllBack();
    CHECK(s.now.open.size() == 6);
    CHECK(s.Total() == nTotal);
    CHECK(s.StoredTotal() == nTotal);
    CHECK(std::is_sorted(s.now.open.begin(), s.now.open.end()));
    const int nBest = s.Next();
    s.Give(1);
    s.Give(1); // has one already
    CHECK(s.now.scores[1] == nBest + 2);
    CHECK(s.now.open.size() == 5);
    s.TakeBack(1);
    s.TakeBack(1);
    CHECK(s.Next() == nBest);
    // The stored roll is the one on the screen until the next Reroll.
    CHECK(s.stored.open == s.now.open);
    s.Reroll(random);
    const int nSecond = s.Total();
    s.TakeAllBack();
    CHECK(s.stored.open.size() == 6);
    s.Recall();
    CHECK(s.Total() == nTotal);
    CHECK(nSecond == s.Total()); // the dice of both sets are alike
    // Never below 1: IEex writes 255 here.
    s.now.open = { 3 };
    s.now.scores[5] = 0;
    s.Give(5);
    CHECK(s.now.scores[5] == 1);
    s.Forget();
    CHECK(!s.now.Any());
    CHECK(!s.stored.Any());
    // Rules that no roll meets end.
    s.rules.nLeastBest = 19;
    s.Reroll([](int n) { return n; });
    CHECK(s.now.scores[2] == 18);

    AbilityRules buy;
    buy.costs = { 1, 1, 2, 3 };
    CHECK(buy.Cost(2) == 1);
    CHECK(buy.Cost(4) == 3);
    CHECK(buy.Cost(9) == 3);
    CHECK(buy.Cost(-1) == 1);
}

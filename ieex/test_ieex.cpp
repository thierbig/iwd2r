// Tests for the IEex prototype host (IWD2R_IWD2EE): the Lua dialect, the
// bridges, the exe-image journal, and the translation of exe offsets onto
// live objects of this build.
#include <catch2/catch_test_macros.hpp>

#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <string>

#include "CDimm.h"
#include "CResRef.h"
#include "ieex/layout.h"
#include "ieex/runtime.h"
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
            if (c->members[m].w32_off != c->members[m].host_off) {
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

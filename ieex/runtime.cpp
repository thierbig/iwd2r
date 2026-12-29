#include "ieex/runtime.h"

#include <algorithm>
#include <atomic>
#include <cctype>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <thread>
#ifdef _MSC_VER
#include <intrin.h>
#endif

#include "ieex/bridge.h"
#include "ieex/lua_api.h"

namespace iwd2r::ieex {

namespace {

    const char* const kRegistryKey = "iwd2r_ieex_runtime";

    // Each engine thread runs its own Lua state.
    thread_local lua_State* t_current = nullptr; // the state whose native is running
    thread_local int t_thread = 1; // IEex_GetCurrentThread's answer

    std::string hex(std::uint64_t v)
    {
        char buf[24];
        std::snprintf(buf, sizeof buf, "0x%llX", static_cast<unsigned long long>(v));
        return buf;
    }

    std::string lower(std::string s)
    {
        for (char& c : s)
            c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
        return s;
    }

    // The runtime of the state whose native ran last on this thread. A
    // runtime that goes takes it away from every thread by the number.
    std::atomic<unsigned> g_runtimes_gone { 0 };
    struct LastState {
        lua_State* L = nullptr;
        Runtime* r = nullptr;
        unsigned gone = 0;
    };
    thread_local LastState t_last;

    Runtime& rt(lua_State* L)
    {
        LastState& last = t_last;
        const unsigned gone = g_runtimes_gone.load(std::memory_order_acquire);
        if (last.L != L || last.gone != gone) {
            lua_getfield(L, LUA_REGISTRYINDEX, kRegistryKey);
            auto* r = static_cast<Runtime*>(lua_touserdata(L, -1));
            // (A coroutine's address may be another's later.)
            last = { lua_pushthread(L) ? L : nullptr, r, gone };
            lua_pop(L, 2);
        }
        last.r->set_current(L);
        return *last.r;
    }

    // A Lua number as a 32-bit address/value: modulo 2^32, like the vanilla
    // natives' __ftol2 of the double (IEex's numbers are always 32-bit values).
    std::uint32_t to_u32(lua_State* L, int i)
    {
        if (lua_type(L, i) == LUA_TNUMBER) {
            const double n = lua_tonumber(L, i);
            if (n > -2147483649.0 && n < 4294967296.0)
                return static_cast<std::uint32_t>(static_cast<std::int64_t>(n));
        }
        if (lua_isnoneornil(L, i))
            return 0;
        if (lua_isboolean(L, i))
            return lua_toboolean(L, i) ? 1u : 0u;
        const double n = lua_tonumber(L, i);
        if (!std::isfinite(n))
            return 0;
        const double m = std::fmod(std::trunc(n), 4294967296.0);
        return static_cast<std::uint32_t>(m < 0 ? m + 4294967296.0 : m);
    }

    // The vanilla natives return eax through fild: a signed 32-bit number.
    void push_s32(lua_State* L, std::uint32_t v) { lua_pushnumber(L, static_cast<std::int32_t>(v)); }

    std::string first_line(const std::string& s)
    {
        const auto n = s.find('\n');
        return n == std::string::npos ? s : s.substr(0, n);
    }

    // The labels IEex.dll's loader hands the Lua (IEex_AddressList): the Lua C
    // API functions the assembled code calls, the CRT helpers, the log sinks,
    // the lua_State and two imports. Read off IEex.dll's string table; the
    // Lua only ever uses them as call targets inside assembled code.
    const char* const kLoaderLabels[] = {
        "_malloc",
        "_free",
        "__ftol2_sse",
        "_g_lua",
        "_l_log_print",
        "_SDL_Log",
        "_SDL_LogV",
        "__imp__LoadLibraryA",
        "__imp__GetProcAddress",
        "_luaL_newstate",
        "_luaL_openlibs",
        "_luaL_loadfilex",
        "_luaL_loadstring",
        "_lua_createtable",
        "_lua_getfield",
        "_lua_gettop",
        "_lua_objlen",
        "_lua_pcall",
        "_lua_pushcclosure",
        "_lua_pushlightuserdata",
        "_lua_pushlstring",
        "_lua_pushnumber",
        "_lua_pushstring",
        "_lua_pushvalue",
        "_lua_rawgeti",
        "_lua_setfield",
        "_lua_settable",
        "_lua_settop",
        "_lua_toboolean",
        "_lua_tolstring",
        "_lua_tonumber",
        "_lua_touserdata",
        "_lua_type",
        "_lua_typename",
    };

    // IEexHelper's ExportFunctions: C++ entry points hook code calls by label
    // (`!call >IEex_Helper_ResolveEffectHook`). Names from IEexHelper.cpp
    // ExportFunctions (Bubb13; reuse granted with credit). Nothing here runs
    // hook code, so they are labels only; calling one is logged.
    const char* const kHelperExports[] = {
        "IEex_Helper_BlankBackBuffer",
        "IEex_Helper_BlankCCache1",
        "IEex_Helper_BlankCCache2",
        "IEex_Helper_CAIScript_ConstructCached",
        "IEex_Helper_CBaldurChitin_AsyncThread",
        "IEex_Helper_CChitin_Update",
        "IEex_Helper_CInfCursor_SetToolTipOverride",
        "IEex_Helper_CInfGame_InitHotkeyMapOverride",
        "IEex_Helper_CInfGame_UpdateKeybindMappingOverride",
        "IEex_Helper_CScreenKeys_InitDueToUserInteractionOverride",
        "IEex_Helper_CScreenKeys_OnKeyDownProcessOverride",
        "IEex_Helper_CScreenKeys_OnLButtonDownOverride",
        "IEex_Helper_CScreenKeys_OnPanel1ButtonClickOverride",
        "IEex_Helper_CScreenKeys_SetSelectedDisplayIndexOverride",
        "IEex_Helper_CScreenKeys_SetStagedKeybindOverride",
        "IEex_Helper_CScreenKeys_UpdateHoverPalettesOverride",
        "IEex_Helper_CScreenKeys_UpdateLabelPalettesOverride",
        "IEex_Helper_CScreenKeys_UpdateMainPanelOverride",
        "IEex_Helper_CSoundImp_DestructHook",
        "IEex_Helper_CUIControlButtonChargenAnimationPreview_TimerAsynchronousUpdateOverride",
        "IEex_Helper_CUIControlButtonKeys_OnLButtonClickOverride",
        "IEex_Helper_CVidCell_RenderIconOverride",
        "IEex_Helper_CommandAndWaitForSyncThreadYield",
        "IEex_Helper_Crash",
        "IEex_Helper_DebugPostRenderCharacterAnimation",
        "IEex_Helper_DumpCrashThreadStack",
        "IEex_Helper_DumpThreadStack",
        "IEex_Helper_GetAsyncKeyStateClient",
        "IEex_Helper_GetAsyncKeyStateWrapper",
        "IEex_Helper_GetBridgeDirect",
        "IEex_Helper_GetMicroseconds",
        "IEex_Helper_HeapAllocShim",
        "IEex_Helper_HeapFreeShim",
        "IEex_Helper_LockGlobal",
        "IEex_Helper_LockGlobalDirect",
        "IEex_Helper_Memset",
        "IEex_Helper_PostItemSlotRenderHook",
        "IEex_Helper_RegisterRawInput",
        "IEex_Helper_RenderFoW",
        "IEex_Helper_RenderFoWSolid",
        "IEex_Helper_ResolveEffectHook",
        "IEex_Helper_SetSyncThreadAllowedToRunWithoutSignal",
        "IEex_Helper_SignalSyncThread",
        "IEex_Helper_Sleep",
        "IEex_Helper_Trace",
        "IEex_Helper_UnlockGlobal",
        "IEex_Helper_UnlockGlobalDirect",
        "IEex_Helper_WindowProcHook",
        "IEex_Helper__CUIPanel_Render__CVidMosaic_Render",
        "IEex_Helper_sscanf",
    };

    // IEexHelper's ExposeFunctions names this host does not implement: each is
    // registered as a stub that logs `native-missing` and returns nothing, so
    // the Lua keeps running and the log counts the calls.
    const char* const kHelperStubs[] = {
        "IEex_Helper_AskResolution",
        "IEex_Helper_Crash",
        "IEex_Helper_DecrementButtonDoRender",
        "IEex_Helper_FakeKeyEvent",
        "IEex_Helper_FindLoadedModule",
        "IEex_Helper_GetAsyncKeyStateClient",
        "IEex_Helper_GetAttackItemFields",
        "IEex_Helper_GetPressedKeysStack",
        "IEex_Helper_GetPressedKeysStackNL",
        "IEex_Helper_GetUseItemFields",
        "IEex_Helper_InitAddress",
        "IEex_Helper_RegisterKeysScreenCustomBindings",
        "IEex_Helper_RegisterKeysScreenHardcodedMapDefaults",
        "IEex_Helper_RegisterSpamTrace",
        "IEex_Helper_RegisterTrace",
        "IEex_Helper_RenderButtonIcon",
        "IEex_Helper_RunWithRawInputLock",
        "IEex_Helper_SetPanelMosaicResref",
        "IEex_Helper_StartSpamTrace",
        "IEex_Helper_WriteDump",
    };

    // The IWD2.exe import slots the Lua calls through (IEex_ReadDword(slot)
    // then IEex_Call): from the exe's import directory.
    struct ImportSlot {
        Addr slot;
        const char* proc;
    };
    const ImportSlot kImportSlots[] = {
        { 0x847024, "ddraw!directdrawcreate" },
        { 0x847308, "kernel32!writeprivateprofilestringa" },
        { 0x84730C, "kernel32!getprivateprofilestringa" },
        { 0x847310, "kernel32!getprivateprofileinta" },
        { 0x8474EC, "user32!ischaralphanumerica" },
    };

    // GetPrivateProfileString's lookup, read-only: case-insensitive section and
    // key, value trimmed, a missing file or key gives nothing.
    bool ini_lookup(const std::string& game_dir, std::string file, const std::string& section,
        const std::string& key, std::string* out)
    {
        for (char& c : file)
            if (c == '\\')
                c = '/';
        if (file.empty())
            return false;
        if (file[0] != '/')
            file = game_dir + (file.rfind("./", 0) == 0 ? file.substr(2) : file);
        std::ifstream f(file);
        if (!f)
            return false;
        auto lower = [](std::string v) {
            for (char& c : v)
                c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
            return v;
        };
        auto trim = [](std::string v) {
            const auto b = v.find_first_not_of(" \t\r");
            const auto e = v.find_last_not_of(" \t\r");
            return b == std::string::npos ? std::string() : v.substr(b, e - b + 1);
        };
        const std::string want_s = lower(section), want_k = lower(key);
        std::string line;
        bool in = false;
        while (std::getline(f, line)) {
            line = trim(line);
            if (line.empty() || line[0] == ';')
                continue;
            if (line[0] == '[') {
                const auto e = line.find(']');
                in = e != std::string::npos && lower(trim(line.substr(1, e - 1))) == want_s;
                continue;
            }
            const auto eq = line.find('=');
            if (in && eq != std::string::npos && lower(trim(line.substr(0, eq))) == want_k) {
                *out = trim(line.substr(eq + 1));
                return true;
            }
        }
        return false;
    }

    std::uint64_t micros()
    {
        using namespace std::chrono;
        return static_cast<std::uint64_t>(duration_cast<microseconds>(steady_clock::now().time_since_epoch()).count());
    }

    int missing_stub(lua_State* L)
    {
        Runtime& r = rt(L);
        r.log().note("native-missing", lua_tostring(L, lua_upvalueindex(1)), "stub: returns nothing", r.site());
        return 0;
    }

    void push_stub(lua_State* L, const char* name)
    {
        lua_pushstring(L, name);
        lua_pushcclosure(L, missing_stub, 1);
    }

    // -- the natives -------------------------------------------------------------

    int l_print(lua_State* L)
    {
        // tostring may raise (__tostring): all of it before the string exists.
        const int n = lua_gettop(L);
        luaL_checkstack(L, n + 4, "print");
        lua_getglobal(L, "tostring");
        for (int i = 1; i <= n; ++i) {
            lua_pushvalue(L, n + 1);
            lua_pushvalue(L, i);
            lua_call(L, 1, 1);
        }
        std::string line;
        for (int i = 1; i <= n; ++i) {
            if (i > 1)
                line += '\t';
            const char* s = lua_type(L, n + 1 + i) == LUA_TSTRING ? lua_tostring(L, n + 1 + i) : nullptr;
            line += s ? s : "";
        }
        Runtime& r = rt(L);
        r.log().info(line);
        if (r.options().echo)
            std::printf("[lua] %s\n", line.c_str());
        return 0;
    }

    int l_init(lua_State* L)
    {
        // IEex.dll: VirtualAlloc(0, 0x1000, MEM_COMMIT|MEM_RESERVE,
        // PAGE_EXECUTE_READWRITE) for the first assembled functions.
        push_s32(L, rt(L).vas().alloc(0x1000, RegionKind::Code, "IEex_Init code page"));
        return 1;
    }

    int l_address_list(lua_State* L)
    {
        Runtime& r = rt(L);
        lua_newtable(L);
        for (const char* n : kLoaderLabels) {
            push_s32(L, r.native_label(n));
            lua_setfield(L, -2, n);
        }
        if (r.options().engine) {
            // What a patch file would assemble (engine_host.cpp): a routine of
            // IEex's, and the engine's own function behind a hook.
            for (const char* n : { "IEex_ApplyResref", "CInfGame::CheckItemUsable" }) {
                push_s32(L, r.native_label(n));
                lua_setfield(L, -2, n);
            }
        }
        return 1;
    }

    int l_write_byte(lua_State* L)
    {
        Runtime& r = rt(L);
        r.vas().write8(to_u32(L, 1), static_cast<std::uint8_t>(to_u32(L, 2)));
        return 0;
    }

    int l_read_dword(lua_State* L)
    {
        push_s32(L, rt(L).vas().read32(to_u32(L, 1)));
        return 1;
    }

    int l_read_string(lua_State* L)
    {
        const std::string s = rt(L).vas().read_cstring(to_u32(L, 1));
        lua_pushlstring(L, s.data(), s.size());
        return 1;
    }

    int l_read_lstring(lua_State* L)
    {
        Runtime& r = rt(L);
        const Addr a = to_u32(L, 1);
        const std::string s = r.vas().read_cstring(a, to_u32(L, 2));
        lua_pushlstring(L, s.data(), s.size());
        return 1;
    }

    int l_write_string(lua_State* L)
    {
        size_t n = 0;
        const char* s = luaL_checklstring(L, 2, &n);
        Runtime& r = rt(L);
        const Addr a = to_u32(L, 1);
        r.vas().write_bytes(a, s, n);
        r.vas().write8(a + static_cast<Addr>(n), 0);
        return 0;
    }

    int l_write_lstring(lua_State* L)
    {
        // copies up to maxLength bytes of the string, then NULs to maxLength
        size_t n = 0;
        const char* s = luaL_checklstring(L, 2, &n);
        Runtime& r = rt(L);
        const Addr a = to_u32(L, 1);
        const std::uint32_t max = to_u32(L, 3);
        for (std::uint32_t i = 0; i < max; ++i)
            r.vas().write8(a + i, i < n ? static_cast<std::uint8_t>(s[i]) : 0);
        return 0;
    }

    // The vectors of calls that are over, for the next ones: the Lua calls the
    // engine about 50,000 times in one AI update of a large fight.
    thread_local std::vector<Runtime::Args> t_args;

    int l_call(lua_State* L)
    {
        Runtime& r = rt(L);
        const Addr a = to_u32(L, 1);
        Runtime::Args args;
        if (!t_args.empty()) {
            args = std::move(t_args.back());
            t_args.pop_back();
        }
        if (lua_istable(L, 2)) {
            const int n = static_cast<int>(lua_objlen(L, 2));
            args.reserve(static_cast<std::size_t>(n));
            // pushed in table order: the last entry is the first parameter
            for (int i = n; i >= 1; --i) {
                lua_rawgeti(L, 2, i);
                args.push_back(to_u32(L, -1));
                lua_pop(L, 1);
            }
        }
        push_s32(L, r.call(a, args, to_u32(L, 3)));
        args.clear();
        t_args.push_back(std::move(args));
        return 1;
    }

    int l_run_with_stack(lua_State* L)
    {
        Runtime& r = rt(L);
        const std::uint32_t size = to_u32(L, 1);
        const Addr a = r.vas().alloc(size, RegionKind::Heap, "IEex_RunWithStack");
        lua_pushvalue(L, 2);
        push_s32(L, a);
        const int st = lua_pcall(L, 1, 0, 0);
        r.vas().free(a);
        if (st != 0)
            return lua_error(L);
        return 0;
    }

    // Light userdata <-> number: IEex passes bridge tables (light userdata)
    // through numbers. Host pointers do not fit 32 bits on 64-bit builds, so
    // the number is a handle.
    int l_read_userdata(lua_State* L)
    {
        Runtime& r = rt(L);
        void* p = lua_touserdata(L, 1);
        lua_getfield(L, LUA_REGISTRYINDEX, "iwd2r_ieex_ud");
        if (lua_isnil(L, -1)) {
            lua_pop(L, 1);
            lua_newtable(L);
            lua_pushvalue(L, -1);
            lua_setfield(L, LUA_REGISTRYINDEX, "iwd2r_ieex_ud");
        }
        const Addr h = r.native_label("userdata:" + hex(reinterpret_cast<std::uintptr_t>(p)));
        lua_pushlightuserdata(L, p);
        lua_rawseti(L, -2, static_cast<int>(h & 0x7FFFFFFF));
        lua_pop(L, 1);
        push_s32(L, h);
        return 1;
    }

    int l_to_light_userdata(lua_State* L)
    {
        const Addr h = to_u32(L, 1);
        lua_getfield(L, LUA_REGISTRYINDEX, "iwd2r_ieex_ud");
        if (lua_isnil(L, -1))
            return 1;
        lua_rawgeti(L, -1, static_cast<int>(h & 0x7FFFFFFF));
        return 1;
    }

    int l_get_current_thread(lua_State* L)
    {
        if (rt(L).options().engine) {
            push_s32(L, static_cast<std::uint32_t>(t_thread));
            return 1;
        }
        lua_getglobal(L, "IEex_InAsyncState");
        const bool async = lua_toboolean(L, -1);
        lua_pop(L, 1);
        push_s32(L, async ? 2 : 1);
        return 1;
    }

    int l_get_milliseconds(lua_State* L)
    {
        lua_pushnumber(L, static_cast<lua_Number>(micros() / 1000));
        return 1;
    }

    int l_get_cursor_pos(lua_State* L)
    {
        rt(L).log().note("input", "IEex_GetCursorPos", "no cursor without the engine; 0,0", rt(L).site());
        lua_pushnumber(L, 0);
        lua_pushnumber(L, 0);
        return 2;
    }

    int l_identity_point(lua_State* L)
    {
        lua_pushvalue(L, 1);
        lua_pushvalue(L, 2);
        return 2;
    }

    int l_dump_stack(lua_State* L)
    {
        rt(L).log().info("[IEex_DumpThreadStack] " + std::string(luaL_optstring(L, 1, "")));
        return 0;
    }

    int l_expose(lua_State* L);

    // tonumber(s, base) the way IWD2EE's LuaJIT 2.0.5 on Win32 does it:
    // strtoul, so base 16 accepts a "0x" prefix (IEex's assembler parses
    // "[eax+0x76]" with tonumber(section, 16)), and a 32-bit unsigned long,
    // so overflow clamps at 0xFFFFFFFF. LuaJIT 2.1's own tonumber also calls
    // strtoul, but unsigned long is 64 bits on LP64 hosts, hence this wrapper.
    int l_tonumber(lua_State* L)
    {
        if (lua_isnoneornil(L, 2)) {
            // no base: LuaJIT's own tonumber (upvalue)
            luaL_checkany(L, 1);
            lua_pushvalue(L, lua_upvalueindex(1));
            lua_pushvalue(L, 1);
            lua_call(L, 1, 1);
            return 1;
        }
        const lua_Integer base = luaL_checkinteger(L, 2);
        const char* s = luaL_checkstring(L, 1);
        luaL_argcheck(L, 2 <= base && base <= 36, 2, "base out of range");
        const char* p = s;
        while (std::isspace(static_cast<unsigned char>(*p)))
            ++p;
        bool neg = false;
        if (*p == '-' || *p == '+') {
            neg = *p == '-';
            ++p;
        }
        if (base == 16 && p[0] == '0' && (p[1] == 'x' || p[1] == 'X')
            && std::isxdigit(static_cast<unsigned char>(p[2])))
            p += 2;
        std::uint64_t v = 0;
        const char* digits = p;
        for (;; ++p) {
            int d;
            const unsigned char c = static_cast<unsigned char>(*p);
            if (std::isdigit(c))
                d = c - '0';
            else if (std::isalpha(c))
                d = std::tolower(c) - 'a' + 10;
            else
                break;
            if (d >= base)
                break;
            v = v * static_cast<std::uint64_t>(base) + static_cast<std::uint64_t>(d);
            if (v > 0xFFFFFFFFull)
                v = 0x100000000ull; // ULONG_MAX + 1 marker: overflow clamps below
        }
        if (p == digits) {
            lua_pushnil(L);
            return 1;
        }
        while (std::isspace(static_cast<unsigned char>(*p)))
            ++p;
        if (*p) {
            lua_pushnil(L);
            return 1;
        }
        std::uint32_t r = v > 0xFFFFFFFFull ? 0xFFFFFFFFu : static_cast<std::uint32_t>(v);
        if (neg && v <= 0xFFFFFFFFull)
            r = 0u - r;
        lua_pushnumber(L, static_cast<lua_Number>(r));
        return 1;
    }

    struct Native {
        const char* name;
        lua_CFunction f;
    };

    // The functions IEex.dll registers itself plus the ones the Lua assembles
    // and exposes by name (IEex_Common_Patch.lua, IEex_Helper_Patch.lua,
    // IEex_Key_Patch.lua): bound by the name IEex_ExposeToLua is given.
    const Native kNatives[] = {
        { "print", l_print },
        { "IEex_Init", l_init },
        { "IEex_AddressList", l_address_list },
        { "IEex_WriteByte", l_write_byte },
        { "IEex_ExposeToLua", l_expose },
        { "IEex_Call", l_call },
        { "IEex_ReadDword", l_read_dword },
        { "IEex_ReadString", l_read_string },
        { "IEex_ReadLString", l_read_lstring },
        { "IEex_WriteString", l_write_string },
        { "IEex_WriteLString", l_write_lstring },
        { "IEex_RunWithStack", l_run_with_stack },
        { "IEex_ReadUserdata", l_read_userdata },
        { "IEex_ToLightUserdata", l_to_light_userdata },
        { "IEex_GetCurrentThread", l_get_current_thread },
        { "IEex_GetMilliseconds", l_get_milliseconds },
        { "IEex_GetCursorPos", l_get_cursor_pos },
        { "IEex_ClientToScreen", l_identity_point },
        { "IEex_ScreenToClient", l_identity_point },
        { "IEex_DumpThreadStack", l_dump_stack },
        { "IEex_DumpCrashThreadStack", l_dump_stack },
    };

    int l_expose(lua_State* L)
    {
        Runtime& r = rt(L);
        const Addr a = to_u32(L, 1);
        const char* name = luaL_checkstring(L, 2);
        for (const Native& n : kNatives) {
            if (std::strcmp(n.name, name) == 0) {
                lua_pushcfunction(L, n.f);
                lua_setglobal(L, name);
                r.log().info(std::string("exposed ") + name + " (assembled at " + hex(a) + ", bound natively)");
                return 0;
            }
        }
        r.log().note("native-missing", name, "IEex_ExposeToLua of assembled code at " + hex(a) + "; bound to a stub",
            r.site());
        push_stub(L, name);
        lua_setglobal(L, name);
        return 0;
    }

    // -- IEexHelper's Lua functions ------------------------------------------------

    std::recursive_mutex& holder_mutex()
    {
        // never destroyed, as in bridge.cpp
        static auto& m = *new std::recursive_mutex;
        return m;
    }

    // IEexHelper's named locks (GetOrCreateGlobalLock), by name or handle.
    std::recursive_mutex& named_lock(lua_State* L)
    {
        static auto& locks = *new std::map<std::string, std::recursive_mutex>;
        const char* const name = luaL_checkstring(L, 1); // may raise: before any C++ object
        const std::string key = lua_type(L, 1) == LUA_TNUMBER ? rt(L).label_name(to_u32(L, 1))
                                                              : std::string("lock:") + name;
        std::lock_guard<std::recursive_mutex> lock(holder_mutex());
        return locks[key];
    }

    int h_lock_global(lua_State* L)
    {
        named_lock(L).lock();
        return 0;
    }
    int h_unlock_global(lua_State* L)
    {
        named_lock(L).unlock();
        return 0;
    }

    std::map<std::string, std::uint64_t>& micro_holders()
    {
        static auto& m = *new std::map<std::string, std::uint64_t>;
        return m;
    }

    int h_get_micro(lua_State* L)
    {
        lua_pushnumber(L, static_cast<lua_Number>(micros()));
        return 1;
    }
    int h_store_micro(lua_State* L)
    {
        const std::string key = luaL_checkstring(L, 1);
        std::lock_guard<std::recursive_mutex> lock(holder_mutex());
        micro_holders()[key] = micros();
        return 0;
    }
    int h_assign_micro(lua_State* L)
    {
        const char* const a = luaL_checkstring(L, 1); // both may raise: before any C++ object
        const char* const b = luaL_checkstring(L, 2);
        const std::string key = a, other = b;
        std::lock_guard<std::recursive_mutex> lock(holder_mutex());
        micro_holders()[key] = micro_holders()[other];
        return 0;
    }
    int h_exists_micro(lua_State* L)
    {
        const std::string key = luaL_checkstring(L, 1);
        std::lock_guard<std::recursive_mutex> lock(holder_mutex());
        lua_pushboolean(L, micro_holders().count(key) > 0);
        return 1;
    }
    int h_diff_micro(lua_State* L)
    {
        const char* const a = luaL_checkstring(L, 1); // both may raise: before any C++ object
        const char* const b = luaL_checkstring(L, 2);
        const std::string key = a, other = b;
        std::lock_guard<std::recursive_mutex> lock(holder_mutex());
        auto& m = micro_holders();
        lua_pushnumber(L, static_cast<lua_Number>(static_cast<std::int64_t>(m[key]) - static_cast<std::int64_t>(m[other])));
        return 1;
    }
    int h_sleep(lua_State* L)
    {
        std::this_thread::sleep_for(std::chrono::milliseconds(to_u32(L, 1)));
        return 0;
    }
    int h_lock_handle(lua_State* L)
    {
        const char* const name = luaL_checkstring(L, 1); // may raise: before any C++ object
        push_s32(L, rt(L).native_label(std::string("lock:") + name));
        return 1;
    }
    int h_game_dir(lua_State* L)
    {
        lua_pushstring(L, rt(L).options().game_dir.c_str());
        return 1;
    }
    int h_dir_exists(lua_State* L)
    {
        std::string p = luaL_checkstring(L, 1);
        std::replace(p.begin(), p.end(), '\\', '/');
        std::error_code ec;
        lua_pushboolean(L, std::filesystem::is_directory(p, ec));
        return 1;
    }
    int h_memset(lua_State* L)
    {
        Runtime& r = rt(L);
        const Addr a = to_u32(L, 1);
        const std::uint8_t v = static_cast<std::uint8_t>(to_u32(L, 2));
        const std::uint32_t n = to_u32(L, 3);
        for (std::uint32_t i = 0; i < n; ++i)
            r.vas().write8(a + i, v);
        return 0;
    }
    void deep_copy(lua_State* L, int src)
    {
        src = abs_index(L, src);
        lua_newtable(L);
        lua_pushnil(L);
        while (lua_next(L, src)) {
            lua_pushvalue(L, -2);
            if (lua_istable(L, -2))
                deep_copy(L, -2);
            else
                lua_pushvalue(L, -2);
            lua_settable(L, -5);
            lua_pop(L, 1);
        }
    }
    int h_deep_copy(lua_State* L)
    {
        luaL_checktype(L, 1, LUA_TTABLE);
        deep_copy(L, 1);
        return 1;
    }
    int h_export_functions(lua_State* L)
    {
        Runtime& r = rt(L);
        lua_newtable(L);
        for (const char* n : kHelperExports) {
            push_s32(L, r.native_label(n));
            lua_setfield(L, -2, n);
        }
        return 1;
    }
    int h_init_addresses(lua_State* L)
    {
        Runtime& r = rt(L);
        luaL_checktype(L, 1, LUA_TTABLE);
        lua_pushnil(L);
        int n = 0;
        while (lua_next(L, 1)) {
            if (lua_type(L, -2) == LUA_TSTRING) {
                ++n;
                r.log().note("helper-binding", lua_tostring(L, -2),
                    "IEexHelper binds this engine function/global natively at " + hex(to_u32(L, -1)), r.site());
            }
            lua_pop(L, 1);
        }
        r.log().info("IEex_Helper_InitAddresses: " + std::to_string(n) + " engine addresses");
        return 0;
    }

} // namespace

// -- Runtime --------------------------------------------------------------------

Runtime::Runtime(const Options& o)
    : opt_(o)
    , vas_(log_)
{
    vas_.site = [this] { return site(); };
    if (!opt_.exe_path.empty() && !vas_.load_exe_image(opt_.exe_path))
        log_.note("setup", "exe-image", "could not read " + opt_.exe_path + " as the IWD2 PE32 image", "");
    if (opt_.engine)
        vas_.set_engine_mode();
    else if (!vas_.has_exe_image())
        log_.note("setup", "no-exe-image",
            "exe reads return zeros: IEex's checks of the bytes it patches see nothing", "");
    label_region_ = vas_.alloc(0x40000, RegionKind::Native, "native labels");
    L_ = new_state();
    states_[native_label("_g_lua")] = L_;
    install_natives();
    install_dll_procs();
}

Runtime::~Runtime()
{
    if (std::find(owned_.begin(), owned_.end(), t_current) != owned_.end())
        t_current = nullptr;
    g_runtimes_gone.fetch_add(1, std::memory_order_release);
    for (lua_State* L : owned_)
        lua_close(L);
    reset_bridges();
}

void Runtime::set_current(lua_State* L) { t_current = L; }

void Runtime::set_thread(int id) { t_thread = id; }
int Runtime::thread() { return t_thread; }

lua_State* Runtime::state_for(Addr handle) const
{
    auto it = states_.find(handle);
    return it == states_.end() ? nullptr : it->second;
}

Addr Runtime::native_label(const std::string& name, CallFn fn)
{
    std::lock_guard<std::recursive_mutex> lock(mutex_);
    auto it = label_by_name_.find(name);
    if (it != label_by_name_.end()) {
        if (fn)
            labels_[it->second].second = std::move(fn);
        return it->second;
    }
    const Addr a = label_region_ + label_next_;
    label_next_ += 0x10;
    if (label_next_ >= 0x40000)
        log_.note("setup", "labels-exhausted", name, "");
    label_by_name_[name] = a;
    labels_[a] = { name, std::move(fn) };
    return a;
}

std::string Runtime::label_name(Addr a) const
{
    std::lock_guard<std::recursive_mutex> lock(mutex_);
    auto it = labels_.find(a);
    return it == labels_.end() ? std::string() : it->second.first;
}

void Runtime::bind_call(Addr exe_address, const std::string& name, CallFn fn)
{
    calls_[exe_address] = { name, std::move(fn) };
}

std::string Runtime::site(bool patch) const
{
    lua_Debug ar;
    std::string first;
    lua_State* L = t_current ? t_current : (opt_.engine ? nullptr : L_);
    for (int level = 0; L && lua_getstack(L, level, &ar); ++level) {
        if (!lua_getinfo(L, "Sl", &ar) || ar.currentline <= 0 || ar.source[0] != '@')
            continue;
        std::string src = ar.source + 1;
        const auto slash = src.find_last_of("/\\");
        if (slash != std::string::npos)
            src = src.substr(slash + 1);
        std::string here = src + ":" + std::to_string(ar.currentline);
        if (first.empty())
            first = here;
        // IEex_ReadDword and its like say nothing about who asked.
        if (!patch && src == "IEex_Common_State.lua")
            continue;
        if (!patch)
            return here;
        if (src.size() > 10 && src.compare(src.size() - 10, 10, "_Patch.lua") == 0)
            return here;
    }
    return first;
}

namespace {
    // The functions this thread called last: a bound one stays where it is.
    struct LastCall {
        const Runtime* r = nullptr;
        const Runtime::CallFn* fn = nullptr;
        Addr a = 0;
        unsigned gone = 0;
    };
    thread_local LastCall t_calls[256];
} // namespace

std::uint32_t Runtime::call(Addr a, const Args& args, std::uint32_t ecx)
{
    LastCall& last = t_calls[(a >> 4) % std::size(t_calls)];
    const unsigned gone = g_runtimes_gone.load(std::memory_order_acquire);
    if (last.a == a && last.r == this && last.gone == gone)
        return (*last.fn)(*this, args, ecx);
    if (a >= kVcallBase && a < kVcallBase + 0x1000 && vcall_)
        return vcall_(*this, a - kVcallBase, args, ecx);
    const CallFn* label = nullptr;
    if (a < kExeBase || a >= kExeEnd) {
        std::lock_guard<std::recursive_mutex> lock(mutex_);
        auto l = labels_.find(a);
        if (l != labels_.end())
            label = &l->second.second;
    }
    if (label) {
        if (*label) {
            last = { this, label, a, gone };
            return (*label)(*this, args, ecx);
        }
        log_.note("label-unbound", label_name(a), "IEex_Call of a native label this host does not implement",
            site());
        return 0;
    }
    auto c = calls_.find(a);
    if (c != calls_.end()) {
        last = { this, &c->second.second, a, gone };
        return c->second.second(*this, args, ecx);
    }
    std::string detail = std::to_string(args.size()) + " args";
    if (ecx)
        detail += ", ecx " + hex(ecx);
    log_.note(a >= kExeBase && a < kExeEnd ? "call-unbound" : "call-invalid", hex(a), detail, site());
    return 0;
}

std::string Runtime::resolve(const std::string& name) const
{
    std::string base = name;
    const auto slash = base.find_last_of("/\\");
    if (slash != std::string::npos)
        base = base.substr(slash + 1);
    const std::string want = lower(base);
    const std::string* dir = &opt_.override_dir;
    if (opt_.engine) {
        if (name.rfind("shipped/", 0) == 0)
            ; // the release's own copy of an install-specific file
        else if (want == "ieex_ini.lua" || want == "ieex_weidu.lua" || want == "ieex_tra.lua")
            dir = &opt_.install_dir;
        else if (want.rfind("iwd2r_", 0) == 0)
            dir = &opt_.boot_dir;
    }
    std::error_code ec;
    for (const auto& e : std::filesystem::directory_iterator(*dir, ec)) {
        if (lower(e.path().filename().string()) == want)
            return e.path().string();
    }
    return std::string();
}

namespace {

    // The protected dofile: resolves override/ names into the IWD2EE folder;
    // with keep_going a failing chunk is logged and dofile returns normally.
    int l_dofile(lua_State* L)
    {
        Runtime& r = rt(L);
        const char* const name = luaL_checkstring(L, 1);
        const int top = lua_gettop(L);
        const bool ok = r.run_file(L, name);
        if (!ok && !r.options().keep_going)
            return lua_error(L); // run_file left the message on the stack
        return ok ? lua_gettop(L) - top : 0;
    }

    int l_hook_error(lua_State* L)
    {
        Runtime& r = rt(L);
        const char* const name = luaL_optstring(L, 1, "?"); // both may raise: before any C++ object
        const char* const text = luaL_optstring(L, 3, "");
        const std::string fn = name;
        const std::string addr = lua_isnumber(L, 2) ? hex(to_u32(L, 2)) : "(no address)";
        r.log().note("hook-error", fn + " " + addr, first_line(text), r.site(true));
        return 0;
    }

    const char* const kWrapHooks = R"lua(
-- iwd2r prototype harness: one failing hook does not stop the file.
for _, name in ipairs({
    "IEex_WriteAssembly", "IEex_HookBeforeCall", "IEex_HookAfterCall",
    "IEex_HookBeforeAndAfterCall", "IEex_HookReturnNOPs", "IEex_HookRestore",
    "IEex_HookAfterRestore", "IEex_AttemptHook", "IEex_HookReplaceFunctionMaintainOriginal",
    "IEex_HookJump", "IEex_HookJumpOnFail", "IEex_HookJumpOnSuccess", "IEex_HookJumpAutoFail",
    "IEex_HookJumpNoReturn", "IEex_HookJumpToAutoReturn", "IEex_HookChangeRel32",
    "IEex_HookChangeRel32Auto", "IEex_HookChangeRel32AutoReturn", "IEex_WriteOpcode",
}) do
    local f = _G[name]
    if type(f) == "function" then
        _G[name] = function(...)
            local args = {...}
            local res = {xpcall(function() return f(unpack(args)) end, debug.traceback)}
            if res[1] then return unpack(res, 2) end
            iwd2r_ieex_hook_error(name, args[1], res[2])
        end
    end
end
)lua";

} // namespace

bool Runtime::run_file(lua_State* L, const std::string& name)
{
    lua_State* const saved = t_current;
    t_current = L;
    struct Restore {
        lua_State*& cur;
        lua_State* saved;
        ~Restore() { cur = saved; }
    } restore { t_current, saved };
    const std::string path = resolve(name);
    if (path.empty()) {
        log_.note("file-missing", name, "dofile target not in " + opt_.override_dir, site());
        if (!opt_.keep_going)
            lua_pushfstring(L, "cannot open %s", name.c_str());
        return false;
    }
    if (luaL_loadfile(L, path.c_str()) != LUA_OK) {
        const std::string err = lua_tostring(L, -1);
        log_.note("lua-syntax", name, err, site());
        if (opt_.keep_going)
            lua_pop(L, 1);
        return false;
    }
    bool ok = true;
    {
        lua_getglobal(L, "debug");
        lua_getfield(L, -1, "traceback");
        lua_remove(L, -2);
        lua_insert(L, -2);
        const int handler = lua_gettop(L) - 1;
        if (lua_pcall(L, 0, LUA_MULTRET, handler) != LUA_OK) {
            const std::string err = lua_tostring(L, -1) ? lua_tostring(L, -1) : "?";
            log_.note("lua-error", name + ": " + first_line(err), err, site());
            if (opt_.keep_going)
                lua_settop(L, handler - 1);
            else
                lua_remove(L, handler);
            ok = false;
        } else {
            lua_remove(L, handler);
        }
    }
    // After the common state is in, wrap the hook writers.
    if (ok && opt_.keep_going && lower(name).find("ieex_common_state.lua") != std::string::npos)
        run_string(L, kWrapHooks, "=iwd2r_wrap_hooks");
    return ok;
}

bool Runtime::run_string(lua_State* L, const std::string& code, const std::string& chunkname)
{
    if (luaL_loadbuffer(L, code.data(), code.size(), chunkname.c_str()) != LUA_OK
        || lua_pcall(L, 0, 0, 0) != LUA_OK) {
        log_.note("lua-error", chunkname, lua_tostring(L, -1), "");
        lua_pop(L, 1);
        return false;
    }
    return true;
}

bool Runtime::boot()
{
    const int top = lua_gettop(L_);
    lua_pushcfunction(L_, l_dofile);
    lua_pushstring(L_, "override/M__IEex.lua");
    if (lua_pcall(L_, 1, 0, 0) != LUA_OK) {
        const std::string err = lua_tostring(L_, -1) ? lua_tostring(L_, -1) : "?";
        log_.note("lua-error", "M__IEex.lua: " + first_line(err), err, "");
    }
    lua_settop(L_, top);
    for (const std::string& line : log_.lines())
        if (line.find("IEex startup completed successfully!") != std::string::npos)
            completed_ = true;
    return completed_;
}

void Runtime::expose_all() { expose_all_in(L_); }

void Runtime::expose_all_in(lua_State* L)
{
    for (const Native& n : kNatives) {
        lua_pushcfunction(L, n.f);
        lua_setglobal(L, n.name);
    }
    install_helper_natives(L);
}

bool Runtime::boot_state(lua_State* L, const char* which)
{
    expose_all_in(L);
    lua_pushstring(L, which);
    lua_setglobal(L, "iwd2r_state");
    if (!opt_.all_ready) {
        lua_newtable(L);
        for (const std::string& name : opt_.ready) {
            lua_pushboolean(L, 1);
            lua_setfield(L, -2, name.c_str());
        }
        lua_setglobal(L, "iwd2r_ready");
    }
    const std::uint64_t errors = log_.count("lua-error") + log_.count("lua-syntax") + log_.count("file-missing");
    return run_file(L, "iwd2r_Boot.lua")
        && log_.count("lua-error") + log_.count("lua-syntax") + log_.count("file-missing") == errors;
}

bool Runtime::boot_engine()
{
    std::lock_guard<std::recursive_mutex> lock(state_mutex_[0]);
    Vas::Entry entry(vas_, 0);
    return boot_state(L_, "sync");
}

bool Runtime::boot_engine_async()
{
    std::lock_guard<std::recursive_mutex> lock(state_mutex_[1]);
    if (!async_) {
        async_ = new_state();
        states_[native_label("_g_lua_async")] = async_;
    }
    Vas::Entry entry(vas_, 1);
    return boot_state(async_, "async");
}

namespace {
    // The Lua stack, the running state and the view epoch of one entry.
    struct StateScope {
        lua_State* L;
        int top;
        lua_State* saved;
        explicit StateScope(lua_State* l)
            : L(l)
            , top(lua_gettop(l))
            , saved(t_current)
        {
            t_current = l;
        }
        ~StateScope()
        {
            lua_settop(L, top);
            t_current = saved;
        }
    };

    const char* native_stack()
    {
#ifdef _MSC_VER
        return static_cast<const char*>(_AddressOfReturnAddress());
#else
        return static_cast<const char*>(__builtin_frame_address(0));
#endif
    }

    // The Lua calls the engine, which asks the Lua again. The mod has rules
    // that go round like this without end (MERESCON, an expired resurrection
    // that removes itself, is asked about its own removal), and LuaJIT ends
    // it only after 2.5 MB of native stack, where a thread on Windows has
    // 1 MB. One chain gets half of that; past it every further call is
    // refused until the chain has ended, or two such rules on one creature
    // would branch at each level.
    constexpr std::ptrdiff_t kChainStack = 512 * 1024;
    thread_local const char* t_chain = nullptr; // where the outermost call began
    thread_local bool t_chain_full = false;

    class ChainLink {
    public:
        ChainLink()
            : outermost_(t_chain == nullptr)
        {
            if (outermost_)
                t_chain = native_stack();
            const std::ptrdiff_t used = t_chain - native_stack();
            if (!t_chain_full && (used > kChainStack || used < -kChainStack)) {
                t_chain_full = true;
                first_ = true;
            }
        }
        ~ChainLink()
        {
            if (outermost_) {
                t_chain = nullptr;
                t_chain_full = false;
            }
        }
        ChainLink(const ChainLink&) = delete;
        ChainLink& operator=(const ChainLink&) = delete;

        bool refused() const { return t_chain_full; }
        bool first() const { return first_; } // the one that reached the limit

    private:
        bool outermost_;
        bool first_ = false;
    };
} // namespace

bool Runtime::call_global(int which, const std::string& name, const std::vector<std::uint32_t>& args,
    std::vector<std::uint32_t>* results)
{
    lua_State* L = which ? async_ : L_;
    if (!L)
        return false;
    ChainLink link;
    if (link.refused()) {
        if (link.first())
            log_.note("lua-circle", name, "the Lua and the engine call each other without end", "");
        return false;
    }
    std::lock_guard<std::recursive_mutex> lock(state_mutex_[which]);
    Vas::Entry entry(vas_, which);
    StateScope scope(L);
    lua_getglobal(L, "debug");
    lua_getfield(L, -1, "traceback");
    lua_getglobal(L, name.c_str());
    if (!lua_isfunction(L, -1)) {
        log_.note("lua-undefined", name, "called by the engine, defined by no Lua file", "");
        return false;
    }
    for (std::uint32_t a : args)
        push_s32(L, a);
    const int want = results ? static_cast<int>(results->size()) : 0;
    if (lua_pcall(L, static_cast<int>(args.size()), want, scope.top + 2) != LUA_OK) {
        const char* e = lua_tostring(L, -1);
        const std::string err = e ? e : "?";
        log_.note("lua-error", name + ": " + first_line(err), err, "");
        return false;
    }
    for (int i = 0; i < want; ++i)
        (*results)[static_cast<std::size_t>(i)] = to_u32(L, i - want);
    return true;
}

bool Runtime::call_effect(const std::string& name, const std::function<void(std::vector<std::uint32_t>&)>& args)
{
    return call_with(1, name, args);
}

bool Runtime::call_with(int which, const std::string& name,
    const std::function<void(std::vector<std::uint32_t>&)>& args, std::vector<std::uint32_t>* results)
{
    std::lock_guard<std::recursive_mutex> lock(state_mutex_[which]);
    Vas::Entry entry(vas_, which);
    std::vector<std::uint32_t> a;
    args(a);
    return call_global(which, name, a, results);
}

void Runtime::enter(int which, const std::function<void()>& fn)
{
    std::lock_guard<std::recursive_mutex> lock(state_mutex_[which]);
    Vas::Entry entry(vas_, which);
    fn();
}

bool Runtime::run_script(int which, const std::string& line, std::int32_t actor, bool* result)
{
    lua_State* L = which ? async_ : L_;
    if (!L)
        return false;
    ChainLink link;
    if (link.refused()) {
        if (link.first())
            log_.note("lua-circle", "script line: " + line, "the Lua and the engine call each other without end", "");
        return false;
    }
    std::lock_guard<std::recursive_mutex> lock(state_mutex_[which]);
    Vas::Entry entry(vas_, which);
    StateScope scope(L);
    // Scripts ask the same few lines many times a second: each is compiled
    // once and kept in the registry.
    lua_getfield(L, LUA_REGISTRYINDEX, "iwd2r_script_lines");
    if (!lua_istable(L, -1)) {
        lua_newtable(L);
        lua_pushvalue(L, -1);
        lua_setfield(L, LUA_REGISTRYINDEX, "iwd2r_script_lines");
    }
    const int lines = lua_gettop(L);
    lua_getfield(L, lines, line.c_str());
    if (lua_isnil(L, -1)) {
        if (luaL_loadbuffer(L, line.data(), line.size(), line.c_str()) != LUA_OK) {
            const char* e = lua_tostring(L, -1);
            log_.note("lua-syntax", "script line: " + line, e ? e : "?", "");
            lua_pushboolean(L, 0);
        }
        lua_pushvalue(L, -1);
        lua_setfield(L, lines, line.c_str());
    }
    if (!lua_isfunction(L, -1))
        return false;
    lua_pushnumber(L, actor);
    lua_setglobal(L, "IEex_Lua_ActorID");
    lua_getglobal(L, "debug");
    lua_getfield(L, -1, "traceback");
    lua_replace(L, -2);
    lua_insert(L, -2);
    if (lua_pcall(L, 0, 1, -2) != LUA_OK) {
        const char* e = lua_tostring(L, -1);
        log_.note("lua-error", "script line: " + line, e ? e : "?", "");
        return false;
    }
    if (result)
        *result = lua_toboolean(L, -1) != 0;
    return true;
}

bool Runtime::eval(int which, const std::string& expr, std::string* out)
{
    lua_State* L = which ? async_ : L_;
    if (!L) {
        *out = "no such Lua state";
        return false;
    }
    std::lock_guard<std::recursive_mutex> lock(state_mutex_[which]);
    Vas::Entry entry(vas_, which);
    StateScope scope(L);
    const std::string code = "return tostring((" + expr + "))";
    if (luaL_loadbuffer(L, code.data(), code.size(), "=eval") != LUA_OK || lua_pcall(L, 0, 1, 0) != LUA_OK) {
        const char* e = lua_tostring(L, -1);
        *out = e ? e : "?";
        log_.note("lua-error", "eval: " + first_line(*out), *out, "");
        return false;
    }
    const char* s = lua_tostring(L, -1);
    *out = s ? s : "";
    return true;
}

bool Runtime::start_async()
{
    // Seam 1, exe 0x7901FE (CChitin::InitInstance, before its
    // CreateThreadWrapper call 0x7E9429 starts the game thread): IEex_Core_Patch.lua makes it call
    // IEex_Extern_CreateAsyncState() in the sync state.
    t_current = L_;
    lua_getglobal(L_, "debug");
    lua_getfield(L_, -1, "traceback");
    lua_remove(L_, -2);
    lua_getglobal(L_, "IEex_Extern_CreateAsyncState");
    if (lua_pcall(L_, 0, 0, -2) != LUA_OK) {
        const std::string err = lua_tostring(L_, -1);
        log_.note("lua-error", "IEex_Extern_CreateAsyncState: " + first_line(err), err, "");
        lua_pop(L_, 2);
        return false;
    }
    lua_pop(L_, 1);
    lua_getglobal(L_, "IEex_AsyncState");
    lua_State* A = state_for(to_u32(L_, -1));
    lua_pop(L_, 1);
    lua_getglobal(L_, "IEex_AsyncSharedMemoryPtr");
    const Addr shared_ptr = to_u32(L_, -1);
    lua_pop(L_, 1);
    if (!A) {
        log_.note("async", "no-async-state", "IEex_AsyncState is not a state this host made", "");
        return false;
    }
    // Seam 2, exe 0x7928E0 (MainAIThread, the game thread's entry): expose
    // IEex_ReadDword / IEex_ReadString / IEex_ExposeToLua, run
    // override\IEex_Async.lua, call IEex_Extern_SetupAsyncState(shared).
    for (const char* n : { "IEex_ReadDword", "IEex_ReadString", "IEex_ExposeToLua" }) {
        for (const Native& nat : kNatives) {
            if (std::strcmp(nat.name, n) == 0) {
                lua_pushcfunction(A, nat.f);
                lua_setglobal(A, n);
            }
        }
    }
    if (!run_file(A, "override\\IEex_Async.lua"))
        return false;
    t_current = A;
    lua_getglobal(A, "debug");
    lua_getfield(A, -1, "traceback");
    lua_remove(A, -2);
    lua_getglobal(A, "IEex_Extern_SetupAsyncState");
    push_s32(A, vas_.read32(shared_ptr));
    const int st = lua_pcall(A, 1, 0, -3);
    bool ok = st == LUA_OK;
    if (!ok) {
        const std::string err = lua_tostring(A, -1);
        log_.note("lua-error", "IEex_Extern_SetupAsyncState: " + first_line(err), err, site());
        lua_pop(A, 1);
    }
    lua_pop(A, 1);
    t_current = nullptr;
    // IEex_Async.lua's last act: the sync thread may run on
    lua_getglobal(L_, "IEex_AsyncInitialLock");
    const Addr lock = to_u32(L_, -1);
    lua_pop(L_, 1);
    const bool released = lock && vas_.read8(lock) != 0;
    log_.info(std::string("async state ") + (ok ? "initialised" : "failed") + (released ? ", sync released" : ""));
    return ok && released;
}

void Runtime::finish()
{
    // Fold the exe-write journal into runs of adjacent addresses.
    std::map<Addr, std::uint8_t> written;
    for (const PatchByte& p : vas_.patches())
        written[p.addr] = p.after;
    Addr start = 0, prev = 0;
    std::uint32_t n = 0;
    auto flush = [&] {
        if (n)
            log_.note("patch", hex(start), std::to_string(n) + " bytes", "");
    };
    for (const auto& kv : written) {
        if (n && kv.first == prev + 1) {
            ++n;
        } else {
            flush();
            start = kv.first;
            n = 1;
        }
        prev = kv.first;
    }
    flush();
}

lua_State* Runtime::new_state()
{
    lua_State* L = luaL_newstate();
    owned_.push_back(L);
    luaL_openlibs(L);
    lua_pushlightuserdata(L, this);
    lua_setfield(L, LUA_REGISTRYINDEX, kRegistryKey);
    for (const Native& n : kNatives) {
        // Only what IEex.dll registers before any Lua runs; the rest arrive
        // through IEex_ExposeToLua like on vanilla.
        const std::string s = n.name;
        if (s == "print" || s == "IEex_Init" || s == "IEex_AddressList" || s == "IEex_WriteByte"
            || s == "IEex_ExposeToLua" || s == "IEex_Call") {
            lua_pushcfunction(L, n.f);
            lua_setglobal(L, n.name);
        }
    }
    lua_pushcfunction(L, l_dofile);
    lua_setglobal(L, "dofile");
    lua_getglobal(L, "tonumber");
    lua_pushcclosure(L, l_tonumber, 1);
    lua_setglobal(L, "tonumber");
    lua_pushcfunction(L, l_hook_error);
    lua_setglobal(L, "iwd2r_ieex_hook_error");
    return L;
}

void Runtime::install_natives()
{
    // The async state (IEex_Core_State.lua's IEex_GetLuaState block makes
    // it through the loader's Lua API labels).
    native_label("_luaL_newstate", [](Runtime& r, const Args&, std::uint32_t) {
        lua_State* L = r.new_state();
        const Addr h = r.native_label("lua_State:" + std::to_string(r.owned_.size()));
        r.states_[h] = L;
        return h;
    });
    native_label("_luaL_openlibs", [](Runtime&, const Args&, std::uint32_t) { return 0u; });

    // The CRT allocator the Lua reaches as _malloc/_free (and, after
    // IEex_IWD2_Patch.lua, as the exe's operator new/delete).
    CallFn mal = [](Runtime& r, const Args& a, std::uint32_t) {
        return r.vas().alloc(a.empty() ? 0 : a[0], RegionKind::Heap, "IEex_Malloc");
    };
    CallFn fre = [](Runtime& r, const Args& a, std::uint32_t) {
        if (!a.empty() && a[0] && !r.vas().free(a[0]))
            r.log().note("free-invalid", hex(a[0]), "", r.site());
        return 0u;
    };
    native_label("_malloc", mal);
    native_label("_free", fre);
    bind_call(0x7FC95B, "operator new", mal);
    bind_call(0x7FC984, "operator delete", fre);
    native_label("_g_lua");

    native_label("__imp__LoadLibraryA", [](Runtime& r, const Args& a, std::uint32_t) {
        std::string dll = lower(r.vas().read_cstring(a.empty() ? 0 : a[0]));
        if (dll.size() > 4 && dll.compare(dll.size() - 4, 4, ".dll") == 0)
            dll.resize(dll.size() - 4);
        const Addr h = r.native_label("module:" + dll);
        r.modules_[h] = dll;
        return h;
    });
    native_label("__imp__GetProcAddress", [](Runtime& r, const Args& a, std::uint32_t) -> std::uint32_t {
        if (a.size() < 2)
            return 0;
        auto m = r.modules_.find(a[0]);
        const std::string mod = m == r.modules_.end() ? "?" : m->second;
        const std::string key = mod + "!" + lower(r.vas().read_cstring(a[1]));
        auto p = r.dll_procs_.find(key);
        if (p != r.dll_procs_.end())
            return r.native_label(key, p->second);
        return r.native_label(key, [key](Runtime& rr, const Args& args, std::uint32_t) {
            rr.log().note("dll-unbound", key, std::to_string(args.size()) + " args", rr.site());
            return 0u;
        });
    });

    for (const ImportSlot& s : kImportSlots) {
        const std::string proc = s.proc;
        vas_.bind_global(s.slot, "IAT " + proc, [this, proc]() -> std::uint32_t {
            auto p = dll_procs_.find(proc);
            if (p != dll_procs_.end())
                return native_label(proc, p->second);
            return native_label(proc, [proc](Runtime& rr, const Args& args, std::uint32_t) {
                rr.log().note("dll-unbound", proc, std::to_string(args.size()) + " args (exe import slot)",
                    rr.site());
                return 0u;
            }); }, nullptr);
    }
}

void Runtime::install_helper_natives(lua_State* L)
{
    open_bridge(L);
    for (const char* n : kHelperStubs) {
        push_stub(L, n);
        lua_setglobal(L, n);
    }
    const Native helpers[] = {
        { "IEex_Helper_GetMicroseconds", h_get_micro },
        { "IEex_Helper_StoreMicroseconds", h_store_micro },
        { "IEex_Helper_AssignMicroseconds", h_assign_micro },
        { "IEex_Helper_ExistsMicroseconds", h_exists_micro },
        { "IEex_Helper_GetMicrosecondsDiff", h_diff_micro },
        { "IEex_Helper_Sleep", h_sleep },
        { "IEex_Helper_LockGlobal", h_lock_global },
        { "IEex_Helper_UnlockGlobal", h_unlock_global },
        { "IEex_Helper_GetOrCreateGlobalLock", h_lock_handle },
        { "IEex_Helper_GetGameDirectory", h_game_dir },
        { "IEex_Helper_DirectoryExists", h_dir_exists },
        { "IEex_Helper_Memset", h_memset },
        { "IEex_Helper_DeepCopy", h_deep_copy },
        { "IEex_Helper_ExportFunctions", h_export_functions },
        { "IEex_Helper_InitAddresses", h_init_addresses },
    };
    for (const Native& n : helpers) {
        lua_pushcfunction(L, n.f);
        lua_setglobal(L, n.name);
    }
}

void Runtime::install_dll_procs()
{
    auto& d = dll_procs_;
    d["ieexhelper!inithelperdll"] = [](Runtime& r, const Args&, std::uint32_t) {
        r.log().info("IEexHelper!InitHelperDLL (host)");
        return 0u;
    };
    d["ieexhelper!exposefunctions"] = [](Runtime& r, const Args& a, std::uint32_t) {
        // The argument is _g_lua or _g_lua_async.
        lua_State* L = a.empty() ? nullptr : r.state_for(a[0]);
        r.install_helper_natives(L ? L : r.lua());
        r.log().info("IEexHelper!ExposeFunctions (host)");
        return 0u;
    };
    d["kernel32!virtualalloc"] = [](Runtime& r, const Args& a, std::uint32_t) {
        return r.vas().alloc(a.size() > 1 ? a[1] : 0x1000, RegionKind::Code, "VirtualAlloc");
    };
    d["kernel32!virtualprotect"] = [](Runtime& r, const Args& a, std::uint32_t) {
        // (address, size, new protection, &old protection): code is never
        // executed here, so protection is moot; report the old one as RX.
        if (a.size() > 3 && a[3])
            r.vas().write32(a[3], 0x20);
        return 1u;
    };
    d["kernel32!getsysteminfo"] = [](Runtime& r, const Args& a, std::uint32_t) {
        if (!a.empty() && a[0]) {
            r.vas().write32(a[0] + 0x04, 0x1000); // dwPageSize
            r.vas().write32(a[0] + 0x1C, 0x10000); // dwAllocationGranularity
        }
        return 0u;
    };
    d["kernel32!gettickcount"] = [](Runtime&, const Args&, std::uint32_t) {
        return static_cast<std::uint32_t>(micros() / 1000);
    };
    d["user32!messageboxa"] = [](Runtime& r, const Args& a, std::uint32_t) {
        const std::string text = a.size() > 1 ? r.vas().read_cstring(a[1]) : "";
        r.log().note("messagebox", first_line(text), text, r.site());
        return 1u;
    };
    d["user32!ischaralphanumerica"] = [](Runtime&, const Args& a, std::uint32_t) {
        return static_cast<std::uint32_t>(!a.empty() && std::isalnum(static_cast<int>(a[0] & 0xFF)) ? 1 : 0);
    };
    d["kernel32!getprivateprofileinta"] = [](Runtime& r, const Args& a, std::uint32_t) {
        // (section, key, default, file)
        if (a.size() < 4 || !a[0] || !a[1] || !a[3])
            return a.size() > 2 ? a[2] : 0u;
        std::string v;
        if (!ini_lookup(r.options().game_dir, r.vas().read_cstring(a[3]), r.vas().read_cstring(a[0]),
                r.vas().read_cstring(a[1]), &v))
            return a[2];
        return static_cast<std::uint32_t>(std::strtol(v.c_str(), nullptr, 10));
    };
    d["kernel32!getprivateprofilestringa"] = [](Runtime& r, const Args& a, std::uint32_t) {
        // (section, key, default, out, size, file); the null-section and
        // null-key enumerations are not supported (IEex does not use them)
        if (a.size() < 6 || !a[3] || !a[4])
            return 0u;
        std::string v;
        if (!a[0] || !a[1] || !a[5]) {
            r.log().note("ini-enum", "", "GetPrivateProfileStringA enumeration (not supported)", r.site());
        } else if (!ini_lookup(r.options().game_dir, r.vas().read_cstring(a[5]), r.vas().read_cstring(a[0]),
                       r.vas().read_cstring(a[1]), &v)) {
            v = a[2] ? r.vas().read_cstring(a[2]) : std::string();
        }
        if (v.size() > a[4] - 1)
            v.resize(a[4] - 1);
        r.vas().write_bytes(a[3], v.c_str(), v.size() + 1);
        return static_cast<std::uint32_t>(v.size());
    };
    d["kernel32!writeprivateprofilestringa"] = [](Runtime& r, const Args& a, std::uint32_t) {
        // (section, key, value, file): never write the player's INI from here
        std::string what;
        for (std::size_t i = 0; i < a.size() && i < 4; ++i)
            what += (i ? " | " : "") + (a[i] ? r.vas().read_cstring(a[i]) : std::string("(null)"));
        r.log().note("ini-write", what, "WritePrivateProfileStringA (not performed)", r.site());
        return 1u;
    };
}

} // namespace iwd2r::ieex

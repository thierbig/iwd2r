// IEex prototype (IWD2R_IWD2EE): LuaJIT's `bit` module on Lua 5.2.
//
// IEex was written for LuaJIT 2.0, whose bit operations take any number,
// reduce it modulo 2^32 and return a SIGNED 32-bit result (bit.band(-1, -1)
// is -1, bit.tobit(0xFFFFFFFF) is -1). Lua 5.2's bit32 returns unsigned
// results, so it is not a drop-in; this is the LuaJIT contract, written
// from its documentation (http://bitop.luajit.org/api.html).
#include "ieex/bitlib.h"

#include <cmath>
#include <cstdint>
#include <cstdio>

#include "lua.hpp"

namespace iwd2r::ieex {

namespace {

    std::uint32_t tobit_u(lua_State* L, int i)
    {
        const lua_Number n = luaL_checknumber(L, i);
        // modulo 2^32 for any finite number, like LuaJIT's lj_num2bit
        const double m = std::fmod(std::floor(n), 4294967296.0);
        const double w = m < 0 ? m + 4294967296.0 : m;
        return static_cast<std::uint32_t>(w);
    }

    int push_signed(lua_State* L, std::uint32_t v)
    {
        lua_pushnumber(L, static_cast<lua_Number>(static_cast<std::int32_t>(v)));
        return 1;
    }

    int b_tobit(lua_State* L) { return push_signed(L, tobit_u(L, 1)); }
    int b_bnot(lua_State* L) { return push_signed(L, ~tobit_u(L, 1)); }

    template <class F>
    int fold(lua_State* L, F f)
    {
        std::uint32_t v = tobit_u(L, 1);
        const int n = lua_gettop(L);
        for (int i = 2; i <= n; ++i)
            v = f(v, tobit_u(L, i));
        return push_signed(L, v);
    }

    int b_band(lua_State* L)
    {
        return fold(L, [](std::uint32_t a, std::uint32_t b) { return a & b; });
    }
    int b_bor(lua_State* L)
    {
        return fold(L, [](std::uint32_t a, std::uint32_t b) { return a | b; });
    }
    int b_bxor(lua_State* L)
    {
        return fold(L, [](std::uint32_t a, std::uint32_t b) { return a ^ b; });
    }

    int b_lshift(lua_State* L) { return push_signed(L, tobit_u(L, 1) << (tobit_u(L, 2) & 31)); }
    int b_rshift(lua_State* L) { return push_signed(L, tobit_u(L, 1) >> (tobit_u(L, 2) & 31)); }
    int b_arshift(lua_State* L)
    {
        const std::int32_t v = static_cast<std::int32_t>(tobit_u(L, 1));
        const unsigned s = tobit_u(L, 2) & 31;
        // arithmetic shift without relying on implementation-defined >> of negatives
        const std::uint32_t r = v < 0 ? ~(~static_cast<std::uint32_t>(v) >> s) : static_cast<std::uint32_t>(v) >> s;
        return push_signed(L, r);
    }
    int b_rol(lua_State* L)
    {
        const std::uint32_t v = tobit_u(L, 1);
        const unsigned s = tobit_u(L, 2) & 31;
        return push_signed(L, s ? (v << s) | (v >> (32 - s)) : v);
    }
    int b_ror(lua_State* L)
    {
        const std::uint32_t v = tobit_u(L, 1);
        const unsigned s = tobit_u(L, 2) & 31;
        return push_signed(L, s ? (v >> s) | (v << (32 - s)) : v);
    }
    int b_bswap(lua_State* L)
    {
        const std::uint32_t v = tobit_u(L, 1);
        return push_signed(L, (v >> 24) | ((v >> 8) & 0xFF00) | ((v << 8) & 0xFF0000) | (v << 24));
    }
    int b_tohex(lua_State* L)
    {
        std::uint32_t v = tobit_u(L, 1);
        int n = lua_isnoneornil(L, 2) ? 8 : static_cast<int>(static_cast<std::int32_t>(tobit_u(L, 2)));
        const char* digits = "0123456789abcdef";
        if (n < 0) {
            n = -n;
            digits = "0123456789ABCDEF";
        }
        if (n > 8)
            n = 8;
        char buf[9];
        for (int i = n - 1; i >= 0; --i) {
            buf[i] = digits[v & 15];
            v >>= 4;
        }
        lua_pushlstring(L, buf, static_cast<size_t>(n));
        return 1;
    }

    const luaL_Reg kBit[] = {
        { "tobit", b_tobit },
        { "bnot", b_bnot },
        { "band", b_band },
        { "bor", b_bor },
        { "bxor", b_bxor },
        { "lshift", b_lshift },
        { "rshift", b_rshift },
        { "arshift", b_arshift },
        { "rol", b_rol },
        { "ror", b_ror },
        { "bswap", b_bswap },
        { "tohex", b_tohex },
        { nullptr, nullptr },
    };

} // namespace

void open_luajit_bit(lua_State* L)
{
    luaL_newlib(L, kBit);
    lua_setglobal(L, "bit");
}

} // namespace iwd2r::ieex

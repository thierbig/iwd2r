// IEex prototype (IWD2R_IWD2EE): what the host needs beyond LuaJIT's Lua 5.1
// C API (third_party/luajit, docs/THIRD_PARTY.md).
#pragma once

#include "lua.hpp"

namespace iwd2r::ieex {

// Lua 5.2's lua_absindex, which the 5.1 API lacks: a stack index that stays
// valid while values are pushed. Pseudo-indices (registry, upvalues) and
// positive indices are already absolute.
inline int abs_index(lua_State* L, int i)
{
    return (i > 0 || i <= LUA_REGISTRYINDEX) ? i : lua_gettop(L) + 1 + i;
}

} // namespace iwd2r::ieex

// IEex prototype (IWD2R_IWD2EE): LuaJIT's `bit` module (see bitlib.cpp).
#pragma once

struct lua_State;

namespace iwd2r::ieex {

// Sets the global `bit` to a table with LuaJIT's BitOp functions.
void open_luajit_bit(lua_State* L);

} // namespace iwd2r::ieex

// IEex prototype (IWD2R_IWD2EE): IEexHelper's "bridge" store.
//
// IEex runs two Lua states (the sync state on the main thread, the async
// state on the game thread) that share data only through named bridges:
// nested tables of int/string keys holding numbers, booleans, strings and
// tables, kept in C++. The semantics (drill-down by key path, numbers
// stored as int, tables handed back as light userdata, the Lock/NL pairs)
// follow IEexHelper by Bubb13 (IEexHelper.cpp "Bridge" section and
// IEexHelperLua.cpp), reused in iwd2r with the author's permission. This is
// a reimplementation of that behaviour, single-threaded: the NL ("no lock")
// and locking variants are the same function until the prototype runs a
// second thread.
#pragma once

struct lua_State;

namespace iwd2r::ieex {

// Registers the IEex_Helper_*Bridge* functions (both variants of each)
// and IEex_Helper_SynchronizedBridgeOperation as globals of L.
void open_bridge(lua_State* L);

// Drops every bridge (between test cases).
void reset_bridges();

} // namespace iwd2r::ieex

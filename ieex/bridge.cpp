#include "ieex/bridge.h"

#include <cstdio>
#include <map>
#include <memory>
#include <string>
#include <unordered_map>

#include "ieex/lua_api.h"

namespace iwd2r::ieex {

namespace {

    struct Data;

    struct Container {
        int type = LUA_TNIL;
        int num = 0; // numbers and booleans (IEexHelper keeps both as int)
        std::string str;
        std::shared_ptr<Data> table;
    };

    struct Data {
        std::map<int, Container> ints;
        std::map<std::string, Container> strings;
    };

    std::unordered_map<std::string, std::shared_ptr<Data>>& bridges()
    {
        static std::unordered_map<std::string, std::shared_ptr<Data>> b;
        return b;
    }

    void fill_data(lua_State* L, Data* d, int t);

    void fill_container(lua_State* L, Container* c, int idx)
    {
        c->type = lua_type(L, idx);
        switch (c->type) {
        case LUA_TNUMBER:
            c->num = static_cast<int>(lua_tointeger(L, idx));
            break;
        case LUA_TBOOLEAN:
            c->num = lua_toboolean(L, idx);
            break;
        case LUA_TSTRING:
            c->str = lua_tostring(L, idx);
            break;
        case LUA_TTABLE:
            if (!c->table)
                c->table = std::make_shared<Data>();
            fill_data(L, c->table.get(), idx);
            break;
        default:
            c->type = LUA_TNIL;
            break;
        }
    }

    void fill_data(lua_State* L, Data* d, int t)
    {
        t = abs_index(L, t);
        d->ints.clear();
        d->strings.clear();
        lua_pushnil(L);
        while (lua_next(L, t)) {
            if (lua_type(L, -2) == LUA_TNUMBER)
                fill_container(L, &d->ints[static_cast<int>(lua_tointeger(L, -2))], lua_gettop(L));
            else if (lua_type(L, -2) == LUA_TSTRING)
                fill_container(L, &d->strings[lua_tostring(L, -2)], lua_gettop(L));
            lua_pop(L, 1);
        }
    }

    void push_container(lua_State* L, const Container& c)
    {
        switch (c.type) {
        case LUA_TNUMBER:
            lua_pushinteger(L, c.num);
            break;
        case LUA_TBOOLEAN:
            lua_pushboolean(L, c.num);
            break;
        case LUA_TSTRING:
            lua_pushstring(L, c.str.c_str());
            break;
        case LUA_TTABLE:
            lua_pushlightuserdata(L, c.table.get());
            break;
        default:
            lua_pushnil(L);
            break;
        }
    }

    void read_recursive(lua_State* L, const Data* d, int t)
    {
        t = abs_index(L, t);
        auto put = [&](const Container& c) {
            if (c.type == LUA_TTABLE) {
                lua_newtable(L);
                read_recursive(L, c.table.get(), -1);
            } else {
                push_container(L, c);
            }
            lua_settable(L, t);
        };
        for (const auto& kv : d->ints) {
            lua_pushinteger(L, kv.first);
            put(kv.second);
        }
        for (const auto& kv : d->strings) {
            lua_pushstring(L, kv.first.c_str());
            put(kv.second);
        }
    }

    // The bridge named by argument 1 (a string creates it on first use, a light
    // userdata is a table handed out earlier). `created` says whether it is new.
    Data* arg_data(lua_State* L, bool* created = nullptr)
    {
        if (created)
            *created = false;
        if (lua_type(L, 1) == LUA_TSTRING) {
            auto& b = bridges()[lua_tostring(L, 1)];
            if (!b) {
                b = std::make_shared<Data>();
                if (created)
                    *created = true;
            }
            return b.get();
        }
        if (lua_type(L, 1) == LUA_TLIGHTUSERDATA)
            return static_cast<Data*>(lua_touserdata(L, 1));
        luaL_error(L, "bridge: argument 1 must be a bridge name or a bridge table");
        return nullptr;
    }

    Container* slot(lua_State* L, Data* d, int idx, bool create)
    {
        if (lua_type(L, idx) == LUA_TNUMBER) {
            const int k = static_cast<int>(lua_tointeger(L, idx));
            auto it = d->ints.find(k);
            if (it != d->ints.end())
                return &it->second;
            return create ? &d->ints[k] : nullptr;
        }
        if (lua_type(L, idx) == LUA_TSTRING) {
            const std::string k = lua_tostring(L, idx);
            auto it = d->strings.find(k);
            if (it != d->strings.end())
                return &it->second;
            return create ? &d->strings[k] : nullptr;
        }
        luaL_error(L, "bridge: invalid key type %s", luaL_typename(L, idx));
        return nullptr;
    }

    // Keys 2..limit name nested tables, created on the way like IEexHelper's
    // DrillToKey (a non-table on the path becomes a table).
    Data* drill(lua_State* L, Data* d, int limit)
    {
        for (int i = 2; i <= limit; ++i) {
            Container* c = slot(L, d, i, true);
            if (c->type != LUA_TTABLE) {
                c->type = LUA_TTABLE;
                c->table = std::make_shared<Data>();
            }
            d = c->table.get();
        }
        return d;
    }

    int get_bridge(lua_State* L)
    {
        Data* d = arg_data(L);
        const int top = lua_gettop(L);
        d = drill(L, d, top - 1);
        const Container* c = slot(L, d, top, false);
        if (c)
            push_container(L, *c);
        else
            lua_pushnil(L);
        return 1;
    }

    int get_bridge_create(lua_State* L)
    {
        Data* d = arg_data(L);
        const int top = lua_gettop(L);
        d = drill(L, d, top - 1);
        Container* c = slot(L, d, top, true);
        if (c->type != LUA_TTABLE) {
            // IEexHelper's FillTableContainer only replaces nil
            if (c->type == LUA_TNIL) {
                c->type = LUA_TTABLE;
                c->table = std::make_shared<Data>();
            }
        }
        lua_pushlightuserdata(L, c->table.get());
        return 1;
    }

    int set_bridge(lua_State* L)
    {
        Data* d = arg_data(L);
        const int top = lua_gettop(L);
        d = drill(L, d, top - 2);
        fill_container(L, slot(L, d, top - 1, true), top);
        return 0;
    }

    int clear_bridge(lua_State* L)
    {
        Data* d = drill(L, arg_data(L), lua_gettop(L));
        d->ints.clear();
        d->strings.clear();
        return 0;
    }

    int erase_bridge_key(lua_State* L)
    {
        const int top = lua_gettop(L);
        Data* d = drill(L, arg_data(L), top - 1);
        if (lua_type(L, top) == LUA_TNUMBER)
            d->ints.erase(static_cast<int>(lua_tointeger(L, top)));
        else if (lua_type(L, top) == LUA_TSTRING)
            d->strings.erase(lua_tostring(L, top));
        return 0;
    }

    int get_bridge_num_ints(lua_State* L)
    {
        Data* d = drill(L, arg_data(L), lua_gettop(L));
        lua_pushinteger(L, static_cast<lua_Integer>(d->ints.size()));
        return 1;
    }

    int get_bridge_ptr(lua_State* L)
    {
        // IEexHelper returns the container's C++ address for hook code to read;
        // nothing here executes hook code, so there is no address to give.
        lua_pushinteger(L, 0);
        return 1;
    }

    int init_bridge_from_table(lua_State* L)
    {
        bool created;
        Data* d = arg_data(L, &created);
        const char* name = lua_tostring(L, 1);
        if (created) {
            if (lua_type(L, 2) == LUA_TTABLE) {
                lua_pushvalue(L, 2);
                lua_setglobal(L, name);
                fill_data(L, d, 2);
            } else if (lua_type(L, 2) == LUA_TFUNCTION) {
                lua_newtable(L);
                lua_setglobal(L, name);
                lua_pushvalue(L, 2);
                lua_getglobal(L, name);
                if (lua_pcall(L, 1, 0, 0) != 0) {
                    std::fprintf(stderr, "ieex: InitBridgeFromTable(%s): %s\n", name, lua_tostring(L, -1));
                    lua_pop(L, 1);
                }
                lua_getglobal(L, name);
                fill_data(L, d, -1);
                lua_pop(L, 1);
            }
        } else {
            lua_newtable(L);
            read_recursive(L, d, -1);
            lua_setglobal(L, name);
        }
        return 0;
    }

    int init_bridge(lua_State* L)
    {
        bool created;
        arg_data(L, &created);
        if (created) {
            lua_pushvalue(L, 2);
            if (lua_pcall(L, 0, 0, 0) != 0) {
                std::fprintf(stderr, "ieex: InitBridge: %s\n", lua_tostring(L, -1));
                lua_pop(L, 1);
            }
        }
        return 0;
    }

    int iterate_bridge(lua_State* L)
    {
        const int top = lua_gettop(L);
        Data* d = drill(L, arg_data(L), top - 1);
        auto call = [&](auto pushkey, const Container& c) {
            lua_pushvalue(L, top);
            pushkey();
            push_container(L, c);
            if (lua_pcall(L, 2, 1, 0) != 0) {
                std::fprintf(stderr, "ieex: IterateBridge: %s\n", lua_tostring(L, -1));
                lua_pop(L, 1);
                return false;
            }
            const bool stop = lua_toboolean(L, -1);
            lua_pop(L, 1);
            return stop;
        };
        // iterate over copies: the callback may change the bridge
        const auto ints = d->ints;
        for (const auto& kv : ints)
            if (call([&] { lua_pushinteger(L, kv.first); }, kv.second))
                return 0;
        const auto strings = d->strings;
        for (const auto& kv : strings)
            if (call([&] { lua_pushstring(L, kv.first.c_str()); }, kv.second))
                return 0;
        return 0;
    }

    void print_data(const Data* d, int indent)
    {
        const std::string pad(static_cast<std::size_t>(indent) * 4, ' ');
        auto one = [&](const std::string& key, const Container& c) {
            switch (c.type) {
            case LUA_TNUMBER:
            case LUA_TBOOLEAN:
                std::printf("%s[%s] = %d,\n", pad.c_str(), key.c_str(), c.num);
                break;
            case LUA_TSTRING:
                std::printf("%s[%s] = \"%s\",\n", pad.c_str(), key.c_str(), c.str.c_str());
                break;
            case LUA_TTABLE:
                std::printf("%s[%s] = {\n", pad.c_str(), key.c_str());
                print_data(c.table.get(), indent + 1);
                std::printf("%s},\n", pad.c_str());
                break;
            default:
                break;
            }
        };
        for (const auto& kv : d->ints)
            one(std::to_string(kv.first), kv.second);
        for (const auto& kv : d->strings)
            one("\"" + kv.first + "\"", kv.second);
    }

    int print_bridge(lua_State* L)
    {
        print_data(arg_data(L), 0);
        return 0;
    }

    int read_data_from_bridge(lua_State* L)
    {
        Data* d = drill(L, arg_data(L), lua_gettop(L));
        lua_newtable(L);
        read_recursive(L, d, -1);
        return 1;
    }

    int write_data_to_bridge(lua_State* L)
    {
        Data* d = arg_data(L);
        lua_getglobal(L, lua_tostring(L, 1));
        if (lua_type(L, -1) != LUA_TTABLE)
            return luaL_error(L, "WriteDataToBridge: the global %s is not a table", lua_tostring(L, 1));
        fill_data(L, d, -1);
        lua_pop(L, 1);
        return 0;
    }

    int synchronized_bridge_operation(lua_State* L)
    {
        Data* d = arg_data(L);
        lua_getglobal(L, "debug");
        lua_getfield(L, -1, "traceback");
        lua_pushvalue(L, 2);
        lua_pushlightuserdata(L, d);
        if (lua_pcall(L, 1, 0, -3) != 0) {
            std::fprintf(stderr, "ieex: SynchronizedBridgeOperation: %s\n", lua_tostring(L, -1));
            lua_pop(L, 1);
        }
        lua_pop(L, 2);
        return 0;
    }

} // namespace

void open_bridge(lua_State* L)
{
    struct Fn {
        const char* name;
        lua_CFunction f;
    };
    const Fn fns[] = {
        { "ClearBridge", clear_bridge },
        { "EraseBridgeKey", erase_bridge_key },
        { "GetBridgeCreate", get_bridge_create },
        { "GetBridge", get_bridge },
        { "GetBridgeNumInts", get_bridge_num_ints },
        { "GetBridgePtr", get_bridge_ptr },
        { "InitBridgeFromTable", init_bridge_from_table },
        { "InitBridge", init_bridge },
        { "IterateBridge", iterate_bridge },
        { "PrintBridgeData", print_bridge },
        { "ReadDataFromBridge", read_data_from_bridge },
        { "SetBridge", set_bridge },
        { "WriteDataToBridge", write_data_to_bridge },
    };
    for (const Fn& f : fns) {
        const std::string base = std::string("IEex_Helper_") + f.name;
        lua_pushcfunction(L, f.f);
        lua_setglobal(L, base.c_str());
        lua_pushcfunction(L, f.f);
        lua_setglobal(L, (base + "NL").c_str());
    }
    lua_pushcfunction(L, synchronized_bridge_operation);
    lua_setglobal(L, "IEex_Helper_SynchronizedBridgeOperation");
}

void reset_bridges() { bridges().clear(); }

} // namespace iwd2r::ieex

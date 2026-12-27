#include "ieex/bridge.h"

#include <cstdio>
#include <map>
#include <memory>
#include <mutex>
#include <string>
#include <unordered_map>
#include <unordered_set>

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

    struct Data;
    // The statics of this file are never destroyed: the game thread may still
    // run Lua when the process ends, and a table that goes then looks itself
    // up in live().
    //
    // Every table alive: a light userdata the Lua kept is checked against
    // it, so a table replaced since is an error in Lua, not freed memory.
    std::unordered_set<const Data*>& live()
    {
        static auto& s = *new std::unordered_set<const Data*>;
        return s;
    }

    // The bridges are shared by the two Lua states, which run on two
    // engine threads. IEexHelper locks each bridge by name; here one lock
    // covers the maps for the length of one operation (never while Lua
    // runs), and SynchronizedBridgeOperation holds one per bridge name
    // around its Lua function, which may call the engine.
    std::recursive_mutex& maps_mutex()
    {
        static auto& m = *new std::recursive_mutex;
        return m;
    }

    struct Data {
        Data() { live().insert(this); }
        ~Data() { live().erase(this); }
        Data(const Data&) = delete;
        Data& operator=(const Data&) = delete;
        std::map<int, Container> ints;
        std::map<std::string, Container> strings;
    };

    std::unordered_map<std::string, std::shared_ptr<Data>>& bridges()
    {
        static auto& b = *new std::unordered_map<std::string, std::shared_ptr<Data>>;
        return b;
    }

    std::recursive_mutex& operation_mutex(const std::string& name)
    {
        static auto& m = *new std::map<std::string, std::recursive_mutex>;
        std::lock_guard<std::recursive_mutex> lock(maps_mutex());
        return m[name];
    }

    // Misuse by the Lua. Thrown while the maps are locked and turned into a
    // Lua error by op<>, once every C++ object is gone: LuaJIT's errors do
    // not run destructors on every target.
    struct BridgeError {
        std::string what;
    };

    using Lock = std::unique_lock<std::recursive_mutex>;
    using Op = int (*)(lua_State*, Lock&);

    int run_op(lua_State* L, Op f)
    {
        Lock lock(maps_mutex());
        try {
            return f(L, lock);
        } catch (const BridgeError& e) {
            lua_pushstring(L, e.what.c_str());
            return -1;
        }
    }

    template <Op F>
    int op(lua_State* L)
    {
        const int n = run_op(L, F);
        return n < 0 ? lua_error(L) : n;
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
        if (lua_type(L, 1) == LUA_TLIGHTUSERDATA) {
            auto* d = static_cast<Data*>(lua_touserdata(L, 1));
            if (live().count(d))
                return d;
        }
        throw BridgeError { "bridge: argument 1 must be a bridge name or a live bridge table" };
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
        throw BridgeError { std::string("bridge: invalid key type ") + luaL_typename(L, idx) };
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

    int get_bridge(lua_State* L, Lock&)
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

    int get_bridge_create(lua_State* L, Lock&)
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

    int set_bridge(lua_State* L, Lock&)
    {
        Data* d = arg_data(L);
        const int top = lua_gettop(L);
        d = drill(L, d, top - 2);
        fill_container(L, slot(L, d, top - 1, true), top);
        return 0;
    }

    int clear_bridge(lua_State* L, Lock&)
    {
        Data* d = drill(L, arg_data(L), lua_gettop(L));
        d->ints.clear();
        d->strings.clear();
        return 0;
    }

    int erase_bridge_key(lua_State* L, Lock&)
    {
        const int top = lua_gettop(L);
        Data* d = drill(L, arg_data(L), top - 1);
        if (lua_type(L, top) == LUA_TNUMBER)
            d->ints.erase(static_cast<int>(lua_tointeger(L, top)));
        else if (lua_type(L, top) == LUA_TSTRING)
            d->strings.erase(lua_tostring(L, top));
        return 0;
    }

    int get_bridge_num_ints(lua_State* L, Lock&)
    {
        Data* d = drill(L, arg_data(L), lua_gettop(L));
        lua_pushinteger(L, static_cast<lua_Integer>(d->ints.size()));
        return 1;
    }

    int get_bridge_ptr(lua_State* L, Lock&)
    {
        // IEexHelper returns the container's C++ address for hook code to read;
        // nothing here executes hook code, so there is no address to give.
        lua_pushinteger(L, 0);
        return 1;
    }

    int init_bridge_from_table(lua_State* L, Lock& lock)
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
                lock.unlock();
                const int status = lua_pcall(L, 1, 0, 0);
                lock.lock();
                if (status != 0) {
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

    int init_bridge(lua_State* L, Lock& lock)
    {
        bool created;
        arg_data(L, &created);
        if (created) {
            lua_pushvalue(L, 2);
            lock.unlock();
            const int status = lua_pcall(L, 0, 0, 0);
            lock.lock();
            if (status != 0) {
                std::fprintf(stderr, "ieex: InitBridge: %s\n", lua_tostring(L, -1));
                lua_pop(L, 1);
            }
        }
        return 0;
    }

    int iterate_bridge(lua_State* L, Lock& lock)
    {
        const int top = lua_gettop(L);
        Data* d = drill(L, arg_data(L), top - 1);
        auto call = [&](auto pushkey, const Container& c) {
            lua_pushvalue(L, top);
            pushkey();
            push_container(L, c);
            lock.unlock();
            const int status = lua_pcall(L, 2, 1, 0);
            lock.lock();
            if (status != 0) {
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
        const auto strings = d->strings;
        for (const auto& kv : ints)
            if (call([&] { lua_pushinteger(L, kv.first); }, kv.second))
                return 0;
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

    int print_bridge(lua_State* L, Lock&)
    {
        print_data(arg_data(L), 0);
        return 0;
    }

    int read_data_from_bridge(lua_State* L, Lock&)
    {
        Data* d = drill(L, arg_data(L), lua_gettop(L));
        lua_newtable(L);
        read_recursive(L, d, -1);
        return 1;
    }

    int write_data_to_bridge(lua_State* L, Lock&)
    {
        Data* d = arg_data(L);
        lua_getglobal(L, lua_tostring(L, 1));
        if (lua_type(L, -1) != LUA_TTABLE)
            throw BridgeError { std::string("WriteDataToBridge: the global ") + lua_tostring(L, 1) + " is not a table" };
        fill_data(L, d, -1);
        lua_pop(L, 1);
        return 0;
    }

    int synchronized_bridge_operation(lua_State* L)
    {
        const char* name = lua_type(L, 1) == LUA_TSTRING ? lua_tostring(L, 1) : "";
        std::recursive_mutex& m = operation_mutex(name);
        void* table = nullptr;
        {
            Lock lock(maps_mutex());
            try {
                table = arg_data(L);
            } catch (const BridgeError&) {
                // argument 2 runs all the same, with no table
            }
        }
        lua_getglobal(L, "debug");
        lua_getfield(L, -1, "traceback");
        lua_pushvalue(L, 2);
        lua_pushlightuserdata(L, table);
        m.lock();
        const int status = lua_pcall(L, 1, 0, -3);
        m.unlock();
        if (status != 0) {
            std::fprintf(stderr, "ieex: SynchronizedBridgeOperation(%s): %s\n", name, lua_tostring(L, -1));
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
        { "ClearBridge", op<clear_bridge> },
        { "EraseBridgeKey", op<erase_bridge_key> },
        { "GetBridgeCreate", op<get_bridge_create> },
        { "GetBridge", op<get_bridge> },
        { "GetBridgeNumInts", op<get_bridge_num_ints> },
        { "GetBridgePtr", op<get_bridge_ptr> },
        { "InitBridgeFromTable", op<init_bridge_from_table> },
        { "InitBridge", op<init_bridge> },
        { "IterateBridge", op<iterate_bridge> },
        { "PrintBridgeData", op<print_bridge> },
        { "ReadDataFromBridge", op<read_data_from_bridge> },
        { "SetBridge", op<set_bridge> },
        { "WriteDataToBridge", op<write_data_to_bridge> },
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

void reset_bridges()
{
    std::lock_guard<std::recursive_mutex> lock(maps_mutex());
    bridges().clear();
}

} // namespace iwd2r::ieex

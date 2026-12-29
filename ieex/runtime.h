// IEex prototype (IWD2R_IWD2EE): a Lua host for IWD2EE's IEex scripts.
//
// On vanilla, IEex.dll starts LuaJIT inside iwd2.exe and the Lua builds the
// rest of its native layer itself: it assembles x86 into code pages
// (IEex_ReadDword, IEex_Call...), exposes those to Lua, and patches the exe
// at fixed addresses so engine code calls back into Lua. None of that code
// can run here. This host keeps the Lua unchanged and gives it:
//
//   - the natives IEex.dll registers (IEex_Init, IEex_WriteByte,
//     IEex_ExposeToLua, IEex_Call, IEex_AddressList, print) and the ones
//     the Lua assembles, bound by name when IEex_ExposeToLua asks for them;
//   - IEexHelper's Lua functions (the bridge store, timing, paths), the
//     DLL procs IEex_DllCall reaches through LoadLibraryA/GetProcAddress,
//     and the exe's import slots the Lua calls through;
//   - a 32-bit address space (vas.h) in which the assembler's output and
//     every exe patch land as data, and live engine objects appear at their
//     exe offsets;
//   - a structured log of every gap it hits (log.h), so one run measures
//     what a port needs.
//
// The hooks the patches stand for become explicit call points in our
// source later; this host records where they are.
#pragma once

#include <cstdint>
#include <functional>
#include <map>
#include <memory>
#include <mutex>
#include <string>
#include <unordered_map>
#include <vector>

#include "ieex/log.h"
#include "ieex/vas.h"

struct lua_State;

namespace iwd2r::ieex {

struct Options {
    // The folder holding IWD2EE's ieex_override files (M__IEex.lua ...);
    // the Lua's dofile("override/X.lua") resolves there, case-insensitively.
    std::string override_dir;
    // The game folder IEex_Helper_GetGameDirectory reports (trailing '/').
    std::string game_dir;
    // Optional: the original iwd2.exe, read (never run) so IEex's checks of
    // the code it patches see the real bytes.
    std::string exe_path;
    // Keep going past a Lua error: every dofile and every IEex_Hook* /
    // IEex_WriteAssembly call runs protected, the error is logged, and the
    // boot carries on with the next one.
    bool keep_going = true;
    // Echo the Lua's print() output to stdout.
    bool echo = false;
    // Inside the engine (ieex/engine_host.cpp): no exe image and no patch
    // files. override_dir holds iwd2r's copy of the Lua (mod/iwd2ee/
    // ieex_override), boot_dir iwd2r's own bootstrap (mod/iwd2ee/iwd2r), and
    // install_dir the install's override folder, for the three files WeiDU
    // writes per install.
    bool engine = false;
    std::string boot_dir;
    std::string install_dir;
    // The names iwd2r_Boot.lua may leave among the rules the Lua runs by
    // itself, as the global iwd2r_ready; all of them when all_ready.
    std::vector<std::string> ready;
    bool all_ready = true;
};

class Runtime {
public:
    using Args = std::vector<std::uint32_t>; // C parameter order
    using CallFn = std::function<std::uint32_t(Runtime&, const Args&, std::uint32_t ecx)>;

    explicit Runtime(const Options& o);
    ~Runtime();
    Runtime(const Runtime&) = delete;
    Runtime& operator=(const Runtime&) = delete;

    lua_State* lua() const { return L_; }
    Vas& vas() { return vas_; }
    Log& log() { return log_; }
    const Options& options() const { return opt_; }

    // dofile with the override-folder resolution; false (and a logged
    // lua-error) when the chunk fails. Never raises a Lua error: without
    // keep_going the message stays on the Lua stack for the caller.
    bool run_file(lua_State* L, const std::string& name);
    // Runs a Lua string protected.
    bool run_string(lua_State* L, const std::string& code, const std::string& chunkname);
    // The vanilla boot: M__IEex.lua as IEex.dll runs it. Returns whether
    // the Lua reached "IEex startup completed successfully!".
    bool boot();
    // The engine's boot: iwd2r's Boot.lua in the sync state, then in a second,
    // async state (IEex's `_g_lua_async`), both on the calling thread. No
    // patch file runs. True when both reached their end.
    bool boot_engine();
    bool boot_engine_async();
    // The engine thread the calling thread is, as IEex_GetCurrentThread
    // tells the Lua: 1 the main (sync) thread, 2 the game (async) thread.
    static void set_thread(int id);
    static int thread();
    // Calls the global Lua function `name` with numbers in the state `which`
    // (0 sync, 1 async), protected; an error is logged (lua-error) and
    // returned as false. `results` receives as many numbers as it has room
    // for.
    bool call_global(int which, const std::string& name, const std::vector<std::uint32_t>& args,
        std::vector<std::uint32_t>* results = nullptr);
    // call_global in the async state with arguments made inside the entry,
    // as views must be to stay fresh for it.
    bool call_effect(const std::string& name, const std::function<void(std::vector<std::uint32_t>&)>& args);
    // The same in either state, with results as call_global gives them.
    bool call_with(int which, const std::string& name, const std::function<void(std::vector<std::uint32_t>&)>& args,
        std::vector<std::uint32_t>* results = nullptr);
    // Runs `fn` as one entry of that state (views made in it are fresh).
    void enter(int which, const std::function<void()>& fn);
    // Runs a line of a script in that state for the object `actor`
    // (IEex_Lua_ActorID), protected; `result` is whether it returned a true
    // value. False when it failed, which is logged once for each line.
    bool run_script(int which, const std::string& line, std::int32_t actor, bool* result);
    // `return <expr>` in that state, as text; false with the error text.
    bool eval(int which, const std::string& expr, std::string* out);
    // How a call through a vtable slot of `this` is made (slot offset in the
    // exe's vtable, arguments, ecx).
    using VcallFn = std::function<std::uint32_t(Runtime&, std::uint32_t slot, const Args&, std::uint32_t ecx)>;
    void bind_vcall(VcallFn fn) { vcall_ = std::move(fn); }
    // Binds every native (IEex.dll's, the assembled ones, IEexHelper's) in
    // the sync state at once, the state the boot reaches after
    // IEex_Common_Patch / IEex_Helper_Patch: for tests that drive the API
    // without IWD2EE's Lua.
    void expose_all();
    // The async (game-thread) state, the way IEex's two thread hooks make
    // it: IEex_Extern_CreateAsyncState() in the sync state (exe 0x7901FE),
    // then IEex_Async.lua and IEex_Extern_SetupAsyncState(shared memory) in
    // a second state (exe 0x7928E0). True when the async Lua released the
    // sync thread (its last step).
    bool start_async();
    // Folds the exe-write journal into one `patch` entry per contiguous run
    // of written bytes (call after the boot).
    void finish();

    // An engine function the Lua may IEex_Call by exe address.
    void bind_call(Addr exe_address, const std::string& name, CallFn fn);
    // A named native label (IEex_AddressList / IEex_Helper_ExportFunctions)
    // and what calling it does; returns its address.
    Addr native_label(const std::string& name, CallFn fn = nullptr);
    std::string label_name(Addr a) const;

    // The Lua location for a log entry: the innermost Lua frame, preferring
    // a *_Patch.lua frame when `patch` (hooks are written from deep inside
    // IEex_Common_State's helpers).
    std::string site(bool patch = false) const;

    std::uint32_t call(Addr a, const Args& args, std::uint32_t ecx);

    lua_State* state_for(Addr handle) const;
    void set_current(lua_State* L);

private:
    lua_State* new_state();
    void install_natives();
    void expose_all_in(lua_State* L);
    bool boot_state(lua_State* L, const char* which);
    void install_helper_natives(lua_State* L);
    void install_dll_procs();
    std::string resolve(const std::string& name) const;

    Options opt_;
    Log log_;
    Vas vas_;
    lua_State* L_ = nullptr; // the sync state
    lua_State* async_ = nullptr; // the engine boot's async state
    std::recursive_mutex state_mutex_[2];
    mutable std::recursive_mutex mutex_; // labels
    VcallFn vcall_;
    std::vector<lua_State*> owned_;
    std::map<Addr, lua_State*> states_; // _g_lua / IEex_AsyncState handles
    std::unordered_map<Addr, std::pair<std::string, CallFn>> calls_; // exe functions
    std::unordered_map<Addr, std::pair<std::string, CallFn>> labels_; // native labels
    std::map<std::string, Addr> label_by_name_;
    Addr label_region_ = 0;
    std::uint32_t label_next_ = 0;
    std::map<std::string, CallFn> dll_procs_; // "kernel32!virtualalloc"
    std::map<Addr, std::string> modules_; // fake HMODULE -> dll name
    std::map<std::string, Addr> helper_addresses_;
    bool completed_ = false;
    friend struct RuntimeAccess;
};

} // namespace iwd2r::ieex

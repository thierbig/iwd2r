// iwd2r_ieex_boot: run IWD2EE's IEex boot against the prototype host and
// report what is missing. No engine, no window: the Lua layer only.
//
//   iwd2r_ieex_boot --override DIR [--game DIR] [--exe IWD2.EXE]
//                   [--out FILE.jsonl] [--strict] [--echo] [--no-async]
//
// --override  IWD2EE's iwd2ee/ieex_override folder (the Lua is loaded from
//             there at run time; nothing of it is part of iwd2r)
// --game      what IEex_Helper_GetGameDirectory reports (default: the
//             current directory)
// --exe       the original iwd2.exe, read as data so IEex's byte checks
//             before patching see the real code
// --out       the failure list as JSON lines (default: stdout summary only)
// --strict    stop at the first Lua error like vanilla IEex does, instead
//             of logging it and carrying on with the next file / hook
// --echo      print the Lua's print() output
// --no-async  stop after the sync boot; by default the async (game
//             thread) state is then made the way IEex's two thread hooks
//             make it (Runtime::start_async)
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <map>
#include <string>

#include "ieex/engine_seam.h"
#include "ieex/runtime.h"

int main(int argc, char** argv)
{
    iwd2r::ieex::Options o;
    std::string out;
    bool no_async = false;
    for (int i = 1; i < argc; ++i) {
        const std::string a = argv[i];
        auto val = [&]() -> std::string {
            if (i + 1 >= argc) {
                std::fprintf(stderr, "iwd2r_ieex_boot: %s needs a value\n", a.c_str());
                std::exit(2);
            }
            return argv[++i];
        };
        if (a == "--override")
            o.override_dir = val();
        else if (a == "--game")
            o.game_dir = val();
        else if (a == "--exe")
            o.exe_path = val();
        else if (a == "--out")
            out = val();
        else if (a == "--strict")
            o.keep_going = false;
        else if (a == "--echo")
            o.echo = true;
        else if (a == "--no-async")
            no_async = true;
        else {
            std::fprintf(stderr, "iwd2r_ieex_boot: unknown option %s\n", a.c_str());
            return 2;
        }
    }
    if (o.override_dir.empty() || !std::filesystem::is_directory(o.override_dir)) {
        std::fprintf(stderr, "iwd2r_ieex_boot: --override DIR (IWD2EE's iwd2ee/ieex_override) is required\n");
        return 2;
    }
    if (o.game_dir.empty())
        o.game_dir = std::filesystem::current_path().string();
    if (o.game_dir.back() != '/' && o.game_dir.back() != '\\')
        o.game_dir += '/';

    iwd2r::ieex::Runtime rt(o);
    // The resource manager the async stage indexes, from --game's CHITIN.KEY.
    iwd2r::ieex::EngineSeam engine;
    engine.attach(rt, o.game_dir);
    const bool completed = rt.boot();
    const bool async = completed && !no_async ? rt.start_async() : false;
    rt.finish();

    std::map<std::string, std::pair<std::uint64_t, std::uint64_t>> kinds; // entries, hits
    for (const auto* e : rt.log().entries()) {
        kinds[e->kind].first += 1;
        kinds[e->kind].second += e->count;
    }
    std::printf("ieex boot: %s\n", completed ? "IEex startup completed" : "IEex startup did NOT complete");
    if (!no_async)
        std::printf("ieex boot: async state %s\n", async ? "initialised (sync thread released)" : "did NOT finish");
    std::printf("ieex boot: %zu print lines, %zu exe patch bytes\n", rt.log().lines().size(),
        rt.vas().patches().size());
    for (const auto& kv : kinds)
        std::printf("  %-20s %6llu distinct %8llu hits\n", kv.first.c_str(),
            static_cast<unsigned long long>(kv.second.first), static_cast<unsigned long long>(kv.second.second));
    int shown = 0;
    for (const auto* e : rt.log().entries()) {
        if (e->kind == "patch" || e->kind == "helper-binding")
            continue;
        if (shown++ == 0)
            std::printf("first failures:\n");
        std::printf("  [%s] %s (%llu) at %s%s%s\n", e->kind.c_str(), e->key.c_str(),
            static_cast<unsigned long long>(e->count), e->site.empty() ? "-" : e->site.c_str(),
            e->detail.empty() ? "" : ": ", e->detail.substr(0, 160).c_str());
        if (shown == 15)
            break;
    }
    if (!out.empty()) {
        std::ofstream f(out);
        rt.log().write_jsonl(f);
        for (const std::string& l : rt.log().lines())
            f << "{\"kind\":\"print\",\"key\":\"" << iwd2r::ieex::json_escape(l) << "\"}\n";
    }
    return 0;
}

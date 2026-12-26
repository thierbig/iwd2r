// The IWD2EE rules runtime inside the engine (IWD2R_IWD2EE): the seam
// handlers src/Iwd2eeSeam.h declares, the engine functions the Lua may call
// by exe address, and the exe globals it reads.
//
// The start-up order, the two Lua states and the opcode are IEex's
// (IEex_Core_Patch.lua, IEex_Opcode_Patch.lua, by Bubb and the IWD2EE team;
// docs/THIRD_PARTY.md); no code is copied.
#include "Iwd2eeSeam.h"

#include <bitset>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <memory>
#include <set>
#include <string>
#include <vector>

#include <SDL3/SDL_filesystem.h>

#include "C2DArray.h"
#include "CBaldurChitin.h"
#include "CBaldurEngine.h"
#include "CDerivedStats.h"
#include "CDimm.h"
#include "CGameEffect.h"
#include "CGameObjectArray.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CResItem.h"
#include "CResUI.h"
#include "IcewindMisc.h"
#include "ieex/runtime.h"
#include "platform/script.h"

namespace iwd2ee {

namespace {

    using iwd2r::ieex::Addr;
    using iwd2r::ieex::find_class;
    using iwd2r::ieex::LogEntry;
    using iwd2r::ieex::Options;
    using iwd2r::ieex::Runtime;
    using iwd2r::ieex::type_desc;
    using iwd2r::ieex::TypeKey;
    using Args = Runtime::Args;

    Options g_options;
    // Never destroyed: the game thread may still be in a seam when the
    // process ends, and the objects the Lua made need the engine to go.
    Runtime* g_runtime = nullptr;
    bool g_asyncReady = false;
    // Opcode 500's functions whose engine calls are all bound and which were
    // checked in the engine; the others stay inert, as in P1.
    // IWD2R_IWD2EE_OPCODES=all runs every one (to find what is missing),
    // none keeps all of them inert.
    const char* const kReadyFunctions[] = { "B3FEAT", "EXDAMAGE" };

    std::string Lower(std::string s)
    {
        for (char& c : s)
            c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
        return s;
    }

    // The entry of `folder` with that name in any case; empty when none.
    std::string FindEntry(const std::string& folder, const std::string& name)
    {
        std::error_code ec;
        for (const auto& e : std::filesystem::directory_iterator(folder, ec)) {
            if (Lower(e.path().filename().string()) == Lower(name)) {
                return e.path().string();
            }
        }
        return std::string();
    }

    std::uint32_t Arg(const Args& a, std::size_t i) { return i < a.size() ? a[i] : 0u; }

    // The live T a view address stands for. nullptr (logged) when the
    // address is no view, or a view of something else.
    template <class T>
    T* Object(Runtime& r, Addr a, const char* what)
    {
        void* host = r.vas().to_host(a);
        if (host == nullptr) {
            r.log().note("call-argument", what, "not the address of a live object", r.site());
        }
        return static_cast<T*>(host);
    }

    CGameSprite* Sprite(Runtime& r, Addr a, const char* what)
    {
        CGameObject* pObject = Object<CGameObject>(r, a, what);
        CGameSprite* pSprite = nullptr;
        if (pObject != nullptr) {
            pSprite = dynamic_cast<CGameSprite*>(pObject);
            if (pSprite == nullptr) {
                r.log().note("call-argument", what, "the object is no creature", r.site());
            }
        }
        return pSprite;
    }

    CResRef ReadResRef(Runtime& r, Addr a)
    {
        // The Lua's block may end at a shorter name's terminator.
        RESREF res = {};
        for (int i = 0; i < RESREF_SIZE; i++) {
            res[i] = static_cast<BYTE>(r.vas().read8(a + i));
            if (res[i] == 0) {
                break;
            }
        }
        return CResRef(res);
    }

    CPoint ReadPoint(Runtime& r, Addr a)
    {
        return CPoint(static_cast<int>(r.vas().read32(a)), static_cast<int>(r.vas().read32(a + 4)));
    }

    // Constructs a CString in the Lua's four bytes at `at`
    // (~CString 0x7FCC1A or IEex_Free ends it).
    void PlaceString(Runtime& r, Addr at, const CString& s)
    {
        CString* p = new CString(s);
        if (!r.vas().adopt_typed(at, p, type_desc<CString>(), [p] { delete p; })) {
            delete p;
            r.log().note("call-argument", "CString result", "not a block the Lua allocated", r.site());
        }
    }

    // The engine functions the Lua calls by exe address. Arguments in C
    // order; `ecx` is `this`.
    void BindCalls(Runtime& rt)
    {
        // -- game objects

        rt.bind_call(0x599A50, "CGameObjectArray::GetShare", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            auto* pArray = Object<CGameObjectArray>(r, ecx, "CGameObjectArray::GetShare");
            if (pArray == nullptr) {
                return CGameObjectArray::BAD_INDEX;
            }
            CGameObject* pObject = nullptr;
            const BYTE rc = pArray->GetShare(static_cast<LONG>(static_cast<int>(Arg(a, 0))),
                static_cast<BYTE>(Arg(a, 1)), &pObject, Arg(a, 3));
            r.vas().write32(Arg(a, 2), r.vas().view_of(pObject));
            return rc;
        });
        rt.bind_call(0x599E70, "CGameObjectArray::ReleaseShare", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            auto* pArray = Object<CGameObjectArray>(r, ecx, "CGameObjectArray::ReleaseShare");
            return pArray == nullptr ? Addr(CGameObjectArray::BAD_INDEX)
                                     : pArray->ReleaseShare(static_cast<LONG>(static_cast<int>(Arg(a, 0))),
                                           static_cast<BYTE>(Arg(a, 1)), Arg(a, 2));
        });

        // -- resources

        rt.bind_call(0x786DF0, "CDimm::GetResObject", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            auto* pDimm = Object<CDimm>(r, ecx, "CDimm::GetResObject");
            return pDimm == nullptr ? 0
                                    : r.vas().view_of(pDimm->GetResObject(ReadResRef(r, Arg(a, 0)),
                                          static_cast<USHORT>(Arg(a, 1)), static_cast<BOOL>(Arg(a, 2))));
        });
        rt.bind_call(0x787CE0, "CDimm::ReleaseResObject", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            auto* pDimm = Object<CDimm>(r, ecx, "CDimm::ReleaseResObject");
            auto* pRes = Object<CRes>(r, Arg(a, 0), "CDimm::ReleaseResObject");
            if (pDimm != nullptr && pRes != nullptr) {
                pDimm->ReleaseResObject(pRes);
            }
            return 0;
        });
        rt.bind_call(0x77E610, "CRes::Request", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            auto* pRes = Object<CRes>(r, ecx, "CRes::Request");
            return pRes == nullptr ? 0 : static_cast<Addr>(pRes->Request());
        });
        rt.bind_call(0x77E370, "CRes::CancelRequest", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            auto* pRes = Object<CRes>(r, ecx, "CRes::CancelRequest");
            return pRes == nullptr ? 0 : static_cast<Addr>(pRes->CancelRequest());
        });
        rt.bind_call(0x77E5F0, "CRes::Release", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            auto* pRes = Object<CRes>(r, ecx, "CRes::Release");
            return pRes == nullptr ? 0 : static_cast<Addr>(pRes->Release());
        });
        // The Lua ignores what Demand returns and reads m_pData.
        rt.bind_call(0x77E390, "CRes::Demand", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            auto* pRes = Object<CRes>(r, ecx, "CRes::Demand");
            return pRes != nullptr && pRes->CRes::Demand() != nullptr ? 1u : 0u;
        });
        rt.bind_call(0x401400, "CResUI::Demand", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            auto* pRes = dynamic_cast<CResUI*>(Object<CRes>(r, ecx, "CResUI::Demand"));
            return pRes != nullptr && pRes->Demand() != nullptr ? 1u : 0u;
        });
        rt.bind_call(0x4015B0, "CResItem::Demand", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            auto* pRes = dynamic_cast<CResItem*>(Object<CRes>(r, ecx, "CResItem::Demand"));
            return pRes != nullptr && pRes->Demand() != nullptr ? 1u : 0u;
        });
        // IEex_2DALoad writes a C2DArray's 0x24 bytes itself and calls Load
        // on them: the block becomes a view of a real one.
        rt.bind_call(0x402B70, "C2DArray::Load", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            auto* pArray = new C2DArray();
            if (!r.vas().adopt(ecx, pArray, find_class(&TypeKey<C2DArray>::id), [pArray] { delete pArray; })) {
                delete pArray;
                r.log().note("call-argument", "C2DArray::Load", "not a block the Lua allocated", r.site());
                return 0;
            }
            pArray->Load(ReadResRef(r, Arg(a, 0)));
            return 0;
        });

        // -- strings

        rt.bind_call(0x427B60, "CBaldurEngine::FetchString", [](Runtime& r, const Args& a, Addr) -> Addr {
            PlaceString(r, Arg(a, 0), CBaldurEngine::FetchString(Arg(a, 1)));
            return Arg(a, 0);
        });
        rt.bind_call(0x7FCC1A, "CString::~CString", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            if (!r.vas().release_adopted(ecx)) {
                r.log().note("call-argument", "CString::~CString", "not a CString made for the Lua", r.site());
            }
            return 0;
        });

        // -- creatures

        rt.bind_call(0x71F760, "CGameSprite::GetName", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            CGameSprite* pSprite = Sprite(r, ecx, "CGameSprite::GetName");
            return pSprite == nullptr ? 0 : r.vas().view_of(&pSprite->GetName());
        });
        rt.bind_call(0x4531A0, "CGameSprite::GetDerivedStats", [](Runtime&, const Args&, Addr ecx) -> Addr {
            return ecx + 0x920; // 0x4531A0: lea eax,[ecx+0x920]
        });
        rt.bind_call(0x446DD0, "CDerivedStats::GetAtOffset", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            auto* pStats = Object<CDerivedStats>(r, ecx, "CDerivedStats::GetAtOffset");
            return pStats == nullptr ? 0 : static_cast<Addr>(pStats->GetAtOffset(static_cast<SHORT>(Arg(a, 0))));
        });
        // std::bitset<256>::operator[] (0x45E380) makes a reference, two
        // dwords in the Lua's block; 0x45E390 is its operator bool.
        rt.bind_call(0x45E380, "std::bitset<256>::operator[]", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            r.vas().write32(Arg(a, 0), ecx);
            r.vas().write32(Arg(a, 0) + 4, Arg(a, 1));
            return Arg(a, 0);
        });
        rt.bind_call(0x45E390, "std::bitset<256>::reference::operator bool", [](Runtime& r, const Args&, Addr ecx) -> Addr {
            auto* pBits = Object<std::bitset<256>>(r, r.vas().read32(ecx), "std::bitset<256>");
            const Addr nBit = r.vas().read32(ecx + 4);
            return pBits != nullptr && nBit < pBits->size() && pBits->test(nBit) ? 1u : 0u;
        });
        rt.bind_call(0x762E20, "CGameSprite::GetFeatValue", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            // IEex_GetFeatCountFromBaseStats passes base stats - 0x5A4 as
            // `this`, which is the creature when they are its own.
            CGameSprite* pSprite = Sprite(r, ecx, "CGameSprite::GetFeatValue");
            return pSprite == nullptr || Arg(a, 0) >= CGAMESPRITE_FEAT_NUMFEATS
                ? 0
                : static_cast<Addr>(pSprite->GetFeatValue(Arg(a, 0)));
        });
        rt.bind_call(0x762890, "CGameSprite::SetFeatValue", [](Runtime& r, const Args& a, Addr ecx) -> Addr {
            CGameSprite* pSprite = Sprite(r, ecx, "CGameSprite::SetFeatValue");
            if (pSprite != nullptr && Arg(a, 0) < CGAMESPRITE_FEAT_NUMFEATS) {
                pSprite->SetFeatValue(Arg(a, 0), static_cast<INT>(Arg(a, 1)));
            }
            return 0;
        });

        // -- effects

        rt.bind_call(0x48C800, "CGameEffect::DecodeEffect", [](Runtime& r, const Args& a, Addr) -> Addr {
            static_assert(sizeof(ITEM_EFFECT) == 0x30, "the file's effect record");
            ITEM_EFFECT effect;
            unsigned char* p = reinterpret_cast<unsigned char*>(&effect);
            for (Addr i = 0; i < sizeof(effect); i++) {
                p[i] = r.vas().read8(Arg(a, 0) + i);
            }
            return r.vas().view_of(CGameEffect::DecodeEffect(&effect, ReadPoint(r, Arg(a, 1)),
                static_cast<LONG>(static_cast<int>(Arg(a, 2))), ReadPoint(r, Arg(a, 3))));
        });

        // IEex's own routine (IEex_Core_Patch.lua:16): every effect of a
        // spell at caster level 1 goes on the creature's timed list.
        rt.native_label("IEex_ApplyResref", [](Runtime& r, const Args& a, Addr) -> Addr {
            CGameSprite* pSprite = Sprite(r, Arg(a, 0), "IEex_ApplyResref");
            if (pSprite == nullptr) {
                return 0;
            }
            BYTE res[RESREF_SIZE + 1] = {};
            ReadResRef(r, Arg(a, 1)).GetResRef(res);
            for (CGameEffect* pEffect : IcewindMisc::GetSpellResrefEffects(pSprite, res, 1)) {
                pSprite->AddEffect(pEffect, 1, FALSE, TRUE);
            }
            return 0;
        });

        rt.bind_vcall([](Runtime& r, std::uint32_t slot, const Args& a, Addr ecx) -> Addr {
            char key[48];
            std::snprintf(key, sizeof(key), "vtable +0x%X", static_cast<unsigned>(slot));
            CGameSprite* pSprite = Sprite(r, ecx, key);
            if (pSprite == nullptr) {
                return 0;
            }
            switch (slot) {
            case 0x78:
                if (CGameEffect* pEffect = Object<CGameEffect>(r, Arg(a, 0), "CGameSprite::AddEffect")) {
                    pSprite->AddEffect(pEffect, static_cast<BYTE>(Arg(a, 1)), static_cast<BOOL>(Arg(a, 2)),
                        static_cast<BOOL>(Arg(a, 3)));
                }
                return 0;
            }
            r.log().note("vcall-unbound", key, std::to_string(a.size()) + " args", r.site());
            return 0;
        });
    }

    void BindGlobals(Runtime& rt)
    {
        auto& v = rt.vas();
        // Both name the one CBaldurChitin.
        for (Addr g : { Addr(0x8CF6D8), Addr(0x8CF6DC) }) {
            v.bind_global(
                g, g == 0x8CF6D8 ? "g_pChitin" : "g_pBaldurChitin", [&v] { return v.view_of(g_pBaldurChitin); },
                nullptr);
        }
        // afxPchNil: the empty string every empty CString points to.
        const Addr nil = v.alloc(1, iwd2r::ieex::RegionKind::Data, "afxPchNil");
        v.bind_global(0x8C1758, "afxPchNil", [nil] { return nil; }, nullptr);
    }

    // IWD2R_IWD2EE_EVAL names a text file of lines `CHECKPOINT EXPRESSION`:
    // when a scenario (IWD2R_SCRIPT) reaches that checkpoint, the
    // expression is evaluated in the sync state (after `@async ` in the
    // async one) and printed. tools/iwd2ee_boot.py uses it.
    std::vector<std::pair<std::string, std::string>> g_evals;

    void ReadEvals()
    {
        const char* path = std::getenv("IWD2R_IWD2EE_EVAL");
        if (path == nullptr || *path == '\0') {
            return;
        }
        std::ifstream in(path);
        std::string line;
        while (std::getline(in, line)) {
            const auto space = line.find(' ');
            if (space != std::string::npos && line[0] != '#') {
                g_evals.emplace_back(line.substr(0, space), line.substr(space + 1));
            }
        }
    }

    // IWD2R_IWD2EE_LOG names the file the gap list goes to (JSON lines,
    // tools/ieex/boot_report.py), rewritten at each checkpoint.
    void WriteLog()
    {
        const char* path = std::getenv("IWD2R_IWD2EE_LOG");
        if (path == nullptr || *path == '\0' || g_runtime == nullptr) {
            return;
        }
        std::ofstream out(path);
        g_runtime->log().write_jsonl(out);
    }

    void OnCheckpoint(const std::string& name)
    {
        for (const auto& e : g_evals) {
            if (e.first != name || g_runtime == nullptr) {
                continue;
            }
            std::string expr = e.second;
            int state = 0;
            if (expr.rfind("@async ", 0) == 0) {
                expr = expr.substr(7);
                state = 1;
            }
            std::string value;
            const bool ok = g_runtime->eval(state, expr, &value);
            std::printf("iwd2ee-eval: %s: %s %s %s\n", name.c_str(), e.second.c_str(), ok ? "=" : "ERROR", value.c_str());
        }
        std::fflush(stdout);
        WriteLog();
    }

} // namespace

void DetectInstall()
{
    g_iwd2eeActive = false;
    const std::string override_dir = FindEntry(".", "override");
    if (override_dir.empty() || FindEntry(override_dir, "M__IEex.lua").empty()) {
        return; // the vanilla game: no Lua starts
    }
    const char* mode = std::getenv("IWD2R_IWD2EE_LUA");
    if (mode != nullptr && std::string(mode) == "off") {
        std::fprintf(stderr, "iwd2r: IWD2EE install, rules switched off (IWD2R_IWD2EE_LUA=off)\n");
        return;
    }
    // iwd2r's Lua: IWD2R_IWD2EE_DIR, else iwd2ee/ beside the executable,
    // where the build puts a copy of mod/iwd2ee.
    std::string dir;
    if (const char* env = std::getenv("IWD2R_IWD2EE_DIR")) {
        dir = env;
    } else if (const char* base = SDL_GetBasePath()) {
        dir = std::string(base) + "iwd2ee";
    }
    g_options.engine = true;
    g_options.override_dir = dir + "/ieex_override";
    g_options.boot_dir = dir + "/iwd2r";
    g_options.install_dir = override_dir;
    // IEex_Helper_GetGameDirectory: absolute, with a separator at the end.
    g_options.game_dir = (std::filesystem::current_path() / "").string();
    g_options.echo = std::getenv("IWD2R_IWD2EE_ECHO") != nullptr;
    if (FindEntry(g_options.boot_dir, "iwd2r_Boot.lua").empty()) {
        std::fprintf(stderr, "iwd2r: IWD2EE install, but iwd2r's IWD2EE Lua is not in %s; rules not active\n", dir.c_str());
        return;
    }
    ReadEvals();
    platform::script::SetCheckpointListener(OnCheckpoint);
    g_iwd2eeActive = true;
}

void OnBeforeGameObject()
{
    Runtime::set_thread(1);
    g_runtime = new Runtime(g_options);
    g_runtime->log().on_first = [](const LogEntry& e) {
        // What stops a rule is said once; the full list is the log file.
        if (e.kind == "lua-error" || e.kind == "lua-syntax" || e.kind == "file-missing") {
            std::fprintf(stderr, "iwd2r: IWD2EE %s: %s (%s)\n", e.kind.c_str(), e.key.c_str(), e.site.c_str());
        }
    };
    BindCalls(*g_runtime);
    BindGlobals(*g_runtime);
    if (!g_runtime->boot_engine()) {
        std::fprintf(stderr, "iwd2r: IWD2EE's Lua did not start; rules not active\n");
        g_iwd2eeActive = false;
        WriteLog();
        return;
    }
    // 0x421E40, before the CBaldurChitin constructor on vanilla: it only
    // tells the bridge which thread is the sync one.
    g_runtime->call_global(0, "IEex_Extern_Stage0Startup", {});
    g_runtime->call_global(0, "IEex_Extern_Stage1Startup", {});
}

void OnInitDone()
{
    g_runtime->call_global(0, "IEex_Extern_Stage2Startup", {});
}

// On vanilla the async state loads its files on the game thread while the
// sync thread spins until it is done (IEex_Core_Patch.lua:134-200). Here
// this thread does it before the game thread exists: the same order, and
// nothing waits. For the length of it IEex_GetCurrentThread answers with
// the game thread's number, which the bridge then keeps.
void OnGameThreadCreate()
{
    Runtime::set_thread(2);
    g_asyncReady = g_runtime->boot_engine_async();
    Runtime::set_thread(1);
    std::fprintf(stderr, "iwd2r: IWD2EE rules runtime %s\n", g_asyncReady ? "started" : "failed in the game thread's state");
    WriteLog();
}

void OnGameThreadStart()
{
    Runtime::set_thread(2);
}

void InvokeLua(CGameEffect* pEffect, CGameSprite* pSprite)
{
    if (!g_asyncReady) {
        return;
    }
    BYTE res[RESREF_SIZE + 1] = {};
    pEffect->m_res.GetResRef(res);
    const std::string name = reinterpret_cast<const char*>(res);
    static const char* const env = std::getenv("IWD2R_IWD2EE_OPCODES");
    static const std::string mode = env == nullptr ? "ready" : env;
    bool ready = mode == "all";
    for (const char* f : kReadyFunctions) {
        ready = ready || (mode == "ready" && name == f);
    }
    if (!ready) {
        g_runtime->log().note("opcode-inert", name, "opcode 500 function not enabled yet", "");
        return;
    }
    g_runtime->log().note("opcode-called", name, "opcode 500", "");
    g_runtime->call_effect(name, [&](std::vector<std::uint32_t>& args) {
        args.push_back(g_runtime->vas().view_of(pEffect));
        args.push_back(g_runtime->vas().view_of(static_cast<CGameObject*>(pSprite)));
    });
}

} // namespace iwd2ee

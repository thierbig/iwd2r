#include "ieex/engine_seam.h"

#include <cstring>
#include <fstream>
#include <vector>

#include "CDimm.h"
#include "CResRef.h"
#include "ChDataTypes.h"
#include "ieex/layout.h"
#include "ieex/runtime.h"

namespace iwd2r::ieex {

struct EngineSeam::Impl {
    CDimm dimm;
};

EngineSeam::EngineSeam() = default;

EngineSeam::~EngineSeam()
{
    if (impl_)
        impl_->dimm.m_cKeyTable.DestroyTable(&impl_->dimm);
}

bool EngineSeam::attach(Runtime& rt, const std::string& game_dir)
{
    std::ifstream f(game_dir + "CHITIN.KEY", std::ios::binary);
    if (!f)
        f.open(game_dir + "chitin.key", std::ios::binary);
    if (!f) {
        rt.log().note("engine", "no-chitin-key", "no CHITIN.KEY in " + game_dir + ": no resource manager", "");
        return false;
    }
    KEYFILE_HEADER h {};
    f.read(reinterpret_cast<char*>(&h), sizeof h);
    if (!f || std::memcmp(&h.nFileType, "KEY ", 4) != 0 || std::memcmp(&h.nFileVersion, "V1  ", 4) != 0
        || h.nKeys == 0 || h.nKeys > 0x100000) {
        rt.log().note("engine", "bad-chitin-key", "CHITIN.KEY is not a KEY V1 file", "");
        return false;
    }
    impl_ = std::make_unique<Impl>();
    CDimmKeyTable& kt = impl_->dimm.m_cKeyTable;
    // CDimm::CreateKeyTable's sizing (0x783920)
    if (kt.BuildNewTable(1024 - static_cast<int>(static_cast<double>(h.nKeys) / -0.85)) != 1) {
        impl_.reset();
        return false;
    }
    kt.m_nEntries = kt.m_nNewEntries;
    kt.m_pEntries = kt.m_pNewEntries;
    f.seekg(h.nOffsetToKeyTable);
    for (DWORD i = 0; i < h.nKeys; ++i) {
        KEYFILE_KEYENTRY e {};
        f.read(reinterpret_cast<char*>(&e), sizeof e);
        if (!f)
            break;
        if (kt.AddKey(CResRef(e.resRef), e.nType, e.nID))
            ++keys_;
    }
    kt.m_bInitialized = TRUE;

    Vas& v = rt.vas();
    const ClassInfo* cls = find_class_named("CDimm");
    if (!cls) {
        rt.log().note("engine", "no-cdimm-layout",
            "CDimm has no layout table (" + std::to_string(class_count()) + " classes)", "");
        return false;
    }
    // The CChitin the Lua thinks it is reading: only +0x542 (cDimm) exists.
    const Addr chitin = v.reserve(0x10000);
    v.map_object_at(chitin + 0x542, &impl_->dimm, cls, "g_pChitin->cDimm");
    for (Addr g : { Addr(0x8CF6D8), Addr(0x8CF6DC) }) {
        v.bind_global(
            g, g == 0x8CF6D8 ? "g_pChitin" : "g_pBaldurChitin", [chitin] { return chitin; },
            nullptr);
    }
    rt.log().info("engine seam: CDimm with " + std::to_string(keys_) + " keys from CHITIN.KEY");
    return true;
}

} // namespace iwd2r::ieex

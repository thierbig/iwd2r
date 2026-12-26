// IEex prototype (IWD2R_IWD2EE): live engine objects for the Lua to read.
//
// No CBaldurChitin is made (that is the whole game). What IEex's boot reads
// first is the resource manager, `[g_pChitin] + 0x542` (CChitin::cDimm,
// pinned at exe 0x78b05c) and its key table at +0x24C: EngineSeam makes a
// real CDimm, fills its key table from the install's CHITIN.KEY with the
// engine's own CDimmKeyTable::BuildNewTable / AddKey (the loop of
// CDimm::CreateKeyTable, 0x783920, without the BIF list and override scan),
// and binds the exe globals g_pChitin (0x8CF6D8) and g_pBaldurChitin
// (0x8CF6DC) to an address whose +0x542 is that CDimm's view. Every other
// CChitin offset reads as unmapped and is logged.
#pragma once

#include <memory>
#include <string>

namespace iwd2r::ieex {

class Runtime;

class EngineSeam {
public:
    EngineSeam();
    ~EngineSeam();
    // False (and nothing bound) when CHITIN.KEY is missing or malformed.
    bool attach(Runtime& rt, const std::string& game_dir);
    unsigned keys() const { return keys_; }

private:
    struct Impl;
    std::unique_ptr<Impl> impl_;
    unsigned keys_ = 0;
};

} // namespace iwd2r::ieex

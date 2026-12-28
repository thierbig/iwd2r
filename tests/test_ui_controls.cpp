#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "CBaldurChitin.h"
#include "CResBinary.h"
#include "CResUI.h"
#include "CUIControlBase.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "engine_world.h"

#include <cstdio>
#include <cstring>
#include <fstream>
#include <map>
#include <sstream>
#include <string>
#include <tuple>
#include <typeinfo>

// Every control of the game's .CHU files through the control factory,
// CUIControlBase::CreateControl (0x76D370): the class the original makes of
// it is in tests/fixtures/ui_controls.txt.

namespace {

using Key = std::tuple<std::string, DWORD, DWORD>;

std::map<Key, std::string> ReadTable()
{
    std::map<Key, std::string> table;
    std::ifstream in(std::string(IWD2R_SOURCE_DIR) + "/tests/fixtures/ui_controls.txt");
    std::string line;
    while (std::getline(in, line)) {
        if (line.empty() || line[0] == '#')
            continue;
        std::istringstream fields(line);
        std::string screen, numbers, name;
        DWORD panel = 0;
        fields >> screen >> panel >> numbers >> name;
        std::istringstream ranges(numbers);
        std::string range;
        while (std::getline(ranges, range, ',')) {
            const DWORD first = std::stoul(range);
            const auto dash = range.find('-');
            const DWORD last = dash == std::string::npos ? first : std::stoul(range.substr(dash + 1));
            for (DWORD n = first; n <= last; n++)
                table[Key(screen, panel, n)] = name;
        }
    }
    return table;
}

// typeid's name is "17CUIControlLabel" with GCC, "class CUIControlLabel"
// with MSVC.
std::string ClassOf(const CUIControlBase* pControl)
{
    if (pControl == nullptr)
        return "-";
    const std::string name = typeid(*pControl).name();
    return name.substr(name.find('C'));
}

} // namespace

TEST_CASE("every control of the screens is made as the original's class", "[ui][factory]")
{
    if (engine_world::DataDir() == nullptr)
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    std::string error;
    INFO(error);
    REQUIRE(engine_world::StartEngine(error));

    const std::map<Key, std::string> table = ReadTable();
    REQUIRE(table.size() > 1000);
    std::map<std::string, int> screens;
    for (const auto& entry : table)
        screens[std::get<0>(entry.first)] = 0;

    std::string wrong;
    for (auto& entry : screens) {
        const std::string& screen = entry.first;
        auto& count = entry.second;
        CUIManager manager;
        UNSCOPED_INFO(screen);
        manager.fInit(g_pBaldurChitin->m_pEngineWorld, CResRef(screen.c_str()), FALSE);
        if (!manager.m_bInitialized)
            continue;

        CResUI* pRes = static_cast<CResUI*>(g_pChitin->cDimm.GetResObject(CResRef(screen.c_str()), 1002, TRUE));
        REQUIRE(pRes->Demand() != nullptr);
        for (int nPanel = 0; nPanel < pRes->GetPanelNo(); nPanel++) {
            const DWORD panel = pRes->GetPanel(nPanel)->nPanelID;
            CUIPanel* pPanel = manager.GetPanel(panel);
            if (pPanel == nullptr)
                continue;
            for (int nControl = 0; nControl < pRes->GetControlNo(nPanel); nControl++) {
                const DWORD id = pRes->GetControl(nPanel, nControl)->nID;
                const auto known = table.find(Key(screen, panel, id));
                const std::string want = id >= 0xFFFFFFF ? "CUIControlLabel" : known == table.end() ? "?"
                                                                                                    : known->second;
                const std::string made = ClassOf(pPanel->GetControl(id));
                count++;
                if (made != want)
                    wrong += screen + " " + std::to_string(panel) + " " + std::to_string(id) + ": " + made + ", not " + want + "\n";
            }
        }
        pRes->Release();
        g_pChitin->cDimm.ReleaseResObject(pRes);

        // Numbers no .CHU file has, of which the original makes nothing.
        const auto nothing = [&](DWORD panel, DWORD id) {
            UI_CONTROL_BUTTON info;
            std::memset(&info, 0, sizeof(info));
            info.base.nID = id;
            CUIPanel* pPanel = manager.m_lPanels.GetHead();
            const DWORD own = pPanel->m_nID;
            pPanel->m_nID = panel;
            const std::string made = ClassOf(CUIControlBase::CreateControl(pPanel, &info.base));
            pPanel->m_nID = own;
            if (made != "-")
                wrong += screen + " " + std::to_string(panel) + " " + std::to_string(id) + ": " + made + "\n";
        };
        if (screen == "GUIINV")
            nothing(6, 0); // 0x772162
        if (screen == "GUIKEYS")
            nothing(1, 3); // 0x775A3C
        if (screen == "GUIW08") {
            for (DWORD id = 0; id < 3; id++)
                nothing(3, id); // 0x776028
        }

        manager.fUninit();
    }
    CHECK(wrong == "");
    CHECK(screens["GUIMOVIE"] > 0);
    CHECK(screens["GUIREC"] > 0);
    CHECK(screens["GUIW08"] > 0);
}

TEST_CASE("a visual effect's file is read as the class its reader expects", "[resources]")
{
    if (engine_world::DataDir() == nullptr)
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    std::string error;
    REQUIRE(engine_world::StartEngine(error));
    // CVisualEffectFile demands .VEF files as CResBinary, whose two members
    // are past the plain CRes the factory made of them (0x4235C9, 0x423600).
    for (int nType : { 1019, 1020 }) {
        CRes* pRes = g_pChitin->AllocResObject(nType);
        CHECK(typeid(*pRes) == typeid(CResBinary));
        delete pRes;
    }
}

// Compare Items (src/CompareItems.h): better and worse only for numbers,
// nothing of an unidentified item, and the armour's limits as the engine has
// them.
#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "CBaldurChitin.h"
#include "CGameSprite.h"
#include "CItem.h"
#include "CompareItems.h"
#include "data_view.h"
#include "engine_world.h"

#include <climits>
#include <cstdlib>
#include <string>
#include <vector>

using compare_items::Differences;
using compare_items::Facts;
using compare_items::Line;

TEST_CASE("compare items: what is better", "[compare]")
{
    Facts a;
    Facts b;
    a.facts[201] = { "Damage", "1d10", { 1, 10, 5.5 } };
    b.facts[201] = { "Damage", "1d8", { 1, 8, 4.5 } };
    a.facts[202] = { "Reach", "2", { 2 }, false };
    b.facts[203] = { "Strength", "+2", { 2 } };
    a.facts[204] = b.facts[204] = { "Weight", "3", { -3 } };
    a.powers["haste"] = "x";
    a.powers["a curse"] = b.powers["a curse"] = "";
    b.powers["a power"] = "";

    std::vector<Line> lines = Differences(a, b);
    REQUIRE(lines.size() == 5);
    CHECK(lines[0].text == "Damage: 1d10 instead of 1d8");
    CHECK(lines[0].better == 1);
    CHECK(lines[1].text == "Reach: 2 instead of none");
    CHECK(lines[1].better == 0); // not every absence is a zero
    CHECK(lines[2].text == "Strength: none instead of +2");
    CHECK(lines[2].better == -1);
    CHECK(lines[3].text == "New: haste");
    CHECK(lines[3].better == 0);
    CHECK(lines[4].text == "Missing: a power");

    // 2d4 against 1d10: the least is better and the most is worse.
    a.facts[201] = { "Damage", "2d4", { 2, 8, 5 } };
    b.facts[201] = { "Damage", "1d10", { 1, 10, 5.5 } };
    CHECK(Differences(a, b)[0].better == 0);
    CHECK(Differences(a, a).empty());
}

TEST_CASE("compare items: every item that is worn", "[compare][data]")
{
    if (engine_world::DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(engine_world::StartEngine(error, DataView::Saves::None));
    INFO(error);
    engine_world::FramePump pump;
    std::vector<BYTE> cre = engine_world::FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no character file");
    }
    engine_world::NewGame();
    CGameSprite* pSprite = new CGameSprite(cre.data(), static_cast<LONG>(cre.size()), 0, 0, static_cast<DWORD>(-1), 0, 0, INT_MAX, CPoint(-1, -1), 0);
    const auto wear = [&](int slot, const char* item) {
        delete pSprite->m_equipment.m_items[slot];
        pSprite->m_equipment.m_items[slot] = item != nullptr ? new CItem(CResRef(item), 1, 0, 0, 0, 1) : NULL;
        return pSprite->m_equipment.m_items[slot];
    };

    // The armour's and the shield's limits are the engine's.
    for (const char* armor : { "00LEAT01", "00LEAT05", "00CHAN02", "00CHAN04", "00PLAT01", "00PLAT04", "00HIDE06", "00ROBE01" }) {
        CItem* pItem = wear(1, armor);
        int dexterity = 99;
        int failure = 0;
        compare_items::ArmorLimits(pItem->GetItemType(), &dexterity, &failure);
        INFO(armor);
        CHECK(dexterity == pSprite->sub_724010(99));
        CHECK(failure == pSprite->sub_724360());
    }
    wear(1, nullptr);
    const int hand = 44 + 2 * pSprite->m_nWeaponSet;
    for (const char* shield : { "00SHLD01", "00SHLD04", "00SHLD08", "00SHLD12", "00BARD04" }) {
        CItem* pItem = wear(hand, shield);
        INFO(shield);
        CHECK(compare_items::ShieldFailure(*pItem) == pSprite->sub_724270());
    }
    wear(hand, nullptr);

    struct Pair {
        const char* item;
        const char* worn;
        int slot;
    };
    std::string shown;
    for (const Pair& pair : {
             Pair { "00CWDRI2", "00AX1H05", hand - 1 },
             Pair { "00AX2H87", "00HALB01", hand - 1 },
             Pair { "41AX1HAI", "00AX1H05", hand - 1 }, // its damage is cold, and nothing else
             Pair { "00BOWC95", "00BOWL99", hand - 1 },
             Pair { "00BOWC04", "00CWDRI2", hand - 1 },
             Pair { "00AROW06", "00AROW03", 11 },
             Pair { "00SHLD12", "00SHLD01", hand },
             Pair { "00CHAN08", "00LEAT08", 1 },
             Pair { "00ROBERA", "00PLAT01", 1 },
             Pair { "00CLCK03", "00CLCK01", 4 },
             Pair { "00BOOT01", "00BOOT05", 3 },
             Pair { "00RING17", "00RING81", 7 },
             Pair { "00AMUL13", "00AMULGC", 0 },
             Pair { "60PLATAA", "00CHAN06", 1 },
         }) {
        CItem* pWorn = wear(pair.slot, pair.worn);
        CItem item(CResRef(pair.item), 1, 0, 0, 0, 1);
        INFO(pair.item << " " << pair.worn);
        const std::vector<CItem*> worn = compare_items::Worn(*pSprite, item);
        REQUIRE(worn.size() == 1);
        CHECK(worn[0] == pWorn);
        CHECK(compare_items::Worn(*pSprite, *pWorn).empty()); // not with itself

        const Facts a = compare_items::Of(item);
        const Facts b = compare_items::Of(*pWorn);
        if (std::string(pair.item) == "41AX1HAI")
            CHECK(Differences(a, b)[0].text.rfind("Damage: 1d8", 0) == 0); // IWD2EE: +2
        CHECK_FALSE(a.facts.empty());
        CHECK(Differences(a, a).empty());
        const std::vector<Line> there = Differences(a, b);
        const std::vector<Line> back = Differences(b, a);
        CHECK_FALSE(there.empty());
        CHECK(there.size() == back.size());
        int sum = 0;
        for (const Line& line : there)
            sum += line.better;
        for (const Line& line : back)
            sum += line.better;
        CHECK(sum == 0); // what is better one way is worse the other
        shown += std::string(pair.item) + " for " + pair.worn + "\n";
        for (const Line& line : there)
            shown += std::string(line.better > 0 ? " + " : (line.better < 0 ? " - " : "   ")) + line.text + "\n";

        // Nothing of an unidentified one.
        item.m_flags = 0;
        CHECK(compare_items::Of(item).facts.empty());
        CHECK(compare_items::Of(item).powers.empty());
        wear(pair.slot, nullptr);
    }
    UNSCOPED_INFO(shown);
    if (std::getenv("IWD2R_TEST_SAVES") != nullptr)
        WARN(shown);
    CHECK_FALSE(shown.empty());
}

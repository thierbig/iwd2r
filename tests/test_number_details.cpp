// Number Details (src/NumberDetails.h): the parts of the armour class, the hit
// points, the attack and the damage add up to the number the game shows, for
// the party members of saved games, for every kind of armour and weapon, and
// with spells on them.
#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "CBaldurChitin.h"
#include "CGameEffect.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CItem.h"
#include "CSpell.h"
#include "NumberDetails.h"
#include "StatParts.h"
#include "data_view.h"
#include "engine_world.h"

#include <algorithm>
#include <climits>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <map>
#include <string>
#include <utility>
#include <vector>

namespace {

namespace fs = std::filesystem;
using number_details::Number;
using number_details::Part;

std::string ReadFile(const fs::path& path)
{
    std::ifstream in(path, std::ios::binary);
    return std::string((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
}

struct Member {
    std::string name;
    std::vector<BYTE> cre;
};

// The party of every ICEWIND2.GAM under folder.
void AddParties(const fs::path& folder, std::vector<Member>* members)
{
    std::error_code ec;
    for (const auto& entry : fs::recursive_directory_iterator(folder, fs::directory_options::follow_directory_symlink, ec)) {
        if (engine_world::Lower(entry.path().filename().string()) != "icewind2.gam")
            continue;
        const std::string gam = ReadFile(entry.path());
        if (gam.size() < 0x38 || gam.compare(0, 8, "GAMEV2.2") != 0)
            continue;
        const uint32_t table = engine_world::Le32(gam, 0x20);
        const uint32_t count = engine_world::Le32(gam, 0x24);
        for (uint32_t i = 0; i < count && table + (i + 1) * 0x340 <= gam.size(); i++) {
            const uint32_t at = engine_world::Le32(gam, table + i * 0x340 + 4);
            const uint32_t size = engine_world::Le32(gam, table + i * 0x340 + 8);
            if (at + size <= gam.size() && size > 0x62E && gam.compare(at, 8, "CRE V2.2") == 0) {
                members->push_back({ entry.path().parent_path().filename().string() + " " + std::to_string(i),
                    std::vector<BYTE>(gam.begin() + at, gam.begin() + at + size) });
            }
        }
    }
}

// In the party's first place, with its effects run.
CGameSprite* InParty(std::vector<BYTE>& cre)
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameSprite* pSprite = new CGameSprite(cre.data(), static_cast<LONG>(cre.size()), 0, 0, static_cast<DWORD>(-1), 0, 0, INT_MAX, CPoint(-1, -1), 0);
    pSprite->m_bGlobal = TRUE;
    pGame->m_characters[0] = pSprite->GetId();
    pGame->UpdateCharacterSlots();
    return pSprite;
}

void Run(CGameSprite* pSprite)
{
    pSprite->field_562C = 1;
    pSprite->ProcessEffectList();
}

struct Tally {
    int numbers = 0;
    int others = 0; // of them, with a part that has no name
    std::map<std::string, int> names;
    std::string missing;
};

std::string Describe(const Number& n)
{
    std::string text = n.title + " " + n.value + ":";
    for (const Part& p : n.parts)
        text += " [" + p.name + " " + p.value + "]";
    return text;
}

// What the ledger has, for a part without a name.
std::string Ledger(const CGameSprite* pSprite)
{
    std::string text;
    for (int i = 0; i < static_cast<int>(stat_parts::Stat::kCount); i++) {
        std::vector<stat_parts::Part> parts;
        stat_parts::Of(pSprite, static_cast<stat_parts::Stat>(i), &parts);
        for (const stat_parts::Part& part : parts) {
            CResRef source = part.source;
            text += " " + std::to_string(i) + "/" + std::to_string(static_cast<int>(part.from)) + ":" + static_cast<LPCSTR>(source.GetResRefStr()) + ":" + part.function + " " + std::to_string(part.amount);
        }
    }
    return text;
}

void CheckSum(const std::string& who, const CGameSprite* pSprite, const Number& n, Tally* tally)
{
    int low = 0;
    int high = 0;
    for (const Part& p : n.parts) {
        low += p.low;
        high += p.high;
        tally->names[p.name]++;
    }
    INFO(who << ": " << Describe(n));
    CHECK(low == n.low);
    CHECK(high == n.high);
    tally->numbers++;
    if (n.others != 0) {
        tally->others++;
        if (tally->missing.size() < 6000)
            tally->missing += who + ": " + Describe(n) + Ledger(pSprite) + "\n";
    }
}

void CheckAll(const std::string& who, CGameSprite* pSprite, Tally* tally)
{
    const Number ac = number_details::ArmorClass(*pSprite);
    CHECK(ac.low == pSprite->GetAC());
    CheckSum(who, pSprite, ac, tally);
    const Number hp = number_details::HitPoints(*pSprite);
    CHECK(hp.low == pSprite->GetDerivedStats()->m_nMaxHitPoints);
    CheckSum(who, pSprite, hp, tally);
    const std::vector<Number> attacks = number_details::Attacks(*pSprite);
    for (const Number& n : attacks)
        CheckSum(who, pSprite, n, tally);
    const std::vector<Number> damages = number_details::Damages(*pSprite);
    INFO(who);
    CHECK(!attacks.empty());
    CHECK(attacks.size() == damages.size());
    for (const Number& n : damages) {
        if (!n.value.empty())
            CheckSum(who, pSprite, n, tally);
        else {
            // The record gives no range when the most comes to 0.
            int high = 0;
            for (const Part& p : n.parts)
                high += p.high;
            CHECK(high == 0);
        }
    }
}

void Wear(CGameSprite* pSprite, int slot, const char* item)
{
    CItem*& pHeld = pSprite->m_equipment.m_items[slot];
    if (pHeld != NULL)
        pHeld->Unequip(pSprite, slot, FALSE, FALSE);
    pHeld = item != nullptr ? new CItem(CResRef(item), 20, 0, 0, 0, 1) : NULL;
    if (pHeld != NULL && slot < 43)
        pHeld->Equip(pSprite, slot, FALSE);
}

void Cast(CGameSprite* pSprite, const char* res)
{
    CSpell spell { CResRef(res) };
    spell.Demand();
    const SPELL_ABILITY* pAbility = spell.GetAbility(0);
    REQUIRE(pAbility != NULL);
    for (int i = 0; i < pAbility->effectCount; i++) {
        CGameEffect* pEffect = spell.GetAbilityEffect(0, i, pSprite, CAIOBJECTTYPE_C_CLERIC, 0, 10);
        if (pEffect != NULL)
            pSprite->AddEffect(pEffect, CGameSprite::EFFECT_LIST_TIMED, FALSE, TRUE);
    }
    spell.Release();
}

}

TEST_CASE("number details: the parts of a number", "[numbers]")
{
    using stat_parts::Part;
    std::vector<Part> parts;
    const auto add = [&](int amount, int before, int after, bool best) {
        Part part;
        part.amount = amount;
        stat_parts::Add(&parts, part, before, after, best);
    };
    const auto sum = [&] {
        int all = 0;
        for (const Part& part : parts)
            all += part.amount;
        return all;
    };
    add(2, 0, 2, false);
    add(-1, 2, 1, false);
    CHECK(parts.size() == 2);
    CHECK(sum() == 1);
    add(7, 1, 7, false); // set
    CHECK(parts.size() == 1);
    CHECK(sum() == 7);
    add(3, 7, 9, false); // added up to a limit
    CHECK(parts.size() == 2);
    CHECK(sum() == 9);
    parts.clear();
    add(4, 0, 4, true); // only the best counts
    add(2, 4, 4, true);
    add(6, 4, 6, true);
    REQUIRE(parts.size() == 1);
    CHECK(parts[0].amount == 6);

    int low = 0;
    int high = 0;
    CHECK(number_details::ParseDice("2d6+3", &low, &high));
    CHECK((low == 5 && high == 15));
    CHECK(number_details::ParseDice("+1d4-1", &low, &high));
    CHECK((low == 0 && high == 3));
    CHECK(number_details::ParseDice("-2", &low, &high));
    CHECK((low == -2 && high == -2));
    CHECK_FALSE(number_details::ParseDice("Special", &low, &high));
    CHECK(number_details::ParseSigned("-3/-8", &low));
    CHECK(low == -3);
    CHECK(number_details::ParseSigned("+12/+7", &low));
    CHECK(low == 12);
}

TEST_CASE("number details: they add up for every character", "[numbers][data]")
{
    if (engine_world::DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::vector<Member> members;
    AddParties(engine_world::Child(engine_world::DataDir(), "mpsave"), &members);
    if (const char* more = std::getenv("IWD2R_TEST_SAVES")) // more saved games
        AddParties(more, &members);

    std::string error;
    REQUIRE(engine_world::StartEngine(error, DataView::Saves::None));
    INFO(error);
    engine_world::FramePump pump;
    const std::vector<BYTE> finished = engine_world::FinishedCharacter();
    if (!finished.empty())
        members.push_back({ "the first character file", finished });
    if (members.empty()) {
        SKIP("[iwd2r-skip] no saved game and no character file");
    }
    engine_world::NewGame();
    stat_parts::Track(true);
    Tally tally;

    for (Member& member : members) {
        CGameSprite* pSprite = InParty(member.cre);
        for (BYTE set = 0; set < 4; set++) {
            pSprite->sub_726810(set);
            Run(pSprite);
            CheckAll(member.name + " weapons " + std::to_string(set), pSprite, &tally);
        }
    }

    // One character with every kind of armour, then every kind of weapon, and
    // the spells that change one of the numbers.
    CGameSprite* pSprite = InParty(members.back().cre);
    for (int slot = 43; slot <= 50; slot++)
        Wear(pSprite, slot, nullptr);
    pSprite->m_baseStats.m_DEXBase = 24;
    for (const char* armor : { "00LEAT01", "00LEAT05", "00CHAN02", "00CHAN04", "00PLAT01", "00PLAT04", "00HIDE06", "00ROBE01" }) {
        Wear(pSprite, 1, armor);
        pSprite->sub_726810(0);
        Run(pSprite);
        CheckAll(armor, pSprite, &tally);
    }
    Wear(pSprite, 1, nullptr);
    struct Arms {
        const char* ammo;
        const char* right;
        const char* left;
    };
    for (const Arms& arms : {
             Arms { nullptr, nullptr, nullptr },
             Arms { nullptr, "00CWDRI2", "00SHLD01" },
             Arms { nullptr, "00CWDRI2", "00SHLD12" },
             Arms { nullptr, "00CWDRI2", "00CWDAGF" },
             Arms { nullptr, "00FLAL02", "00AX1H03" },
             Arms { nullptr, "00HALB01", nullptr },
             Arms { nullptr, "00DART02", nullptr },
             Arms { nullptr, "00AX1H05", "00SHLD08" },
             Arms { nullptr, nullptr, "00CWDAGF" },
             Arms { "00AROW03", "00BOWC04", nullptr },
             Arms { "00BOLT03", "00BWHX03", nullptr },
             Arms { "00BULL02", "00SLNG02", "00SHLD01" },
         }) {
        for (const BYTE strength : { 6, 11, 18 }) {
            pSprite->m_baseStats.m_STRBase = strength;
            Wear(pSprite, 11, arms.ammo);
            Wear(pSprite, 43, arms.right);
            Wear(pSprite, 44, arms.left);
            pSprite->sub_726810(1);
            pSprite->sub_726810(0);
            Run(pSprite);
            CheckAll(std::string(arms.right != nullptr ? arms.right : "fist") + " " + std::to_string(strength), pSprite, &tally);
        }
    }
    for (const char* spell : { "SPPR101", "SPPR202", "SPWI102", "SPWI114", "SPWI317", "SPPR406", "SPPR425", "SPWI305", "SPPR114", "SPWI421", "SPIN236" }) {
        Cast(pSprite, spell);
        Run(pSprite);
        CheckAll(spell, pSprite, &tally);
    }
    stat_parts::Track(false);

    std::string names;
    for (const auto& [name, count] : tally.names)
        names += name + " " + std::to_string(count) + "\n";
    UNSCOPED_INFO("without a name: " << tally.others << " of " << tally.numbers << "\n"
                                     << tally.missing << "names:\n"
                                     << names);
    CHECK(tally.numbers > 100);
    CHECK(tally.others * 50 < tally.numbers);
    if (std::getenv("IWD2R_TEST_SAVES") != nullptr)
        WARN("without a name: " << tally.others << " of " << tally.numbers << "\n"
                                << tally.missing << "names:\n"
                                << names);
}

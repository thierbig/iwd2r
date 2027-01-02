#include "StatParts.h"

#include "CBaldurChitin.h"
#include "CGameEffect.h"
#include "CGameSprite.h"
#include "CInfGame.h"

#include <array>
#include <atomic>
#include <map>
#include <mutex>
#include <utility>

namespace stat_parts {

namespace {

    constexpr size_t kStats = static_cast<size_t>(Stat::kCount);

    using Values = std::array<int, kStats>;

    struct Ledger {
        std::array<std::vector<Part>, kStats> parts;
        Values last {};
        bool joined = false; // the bonus stats are in
    };

    std::atomic<bool> g_on { false };
    std::mutex g_mutex;
    std::map<LONG, Ledger> g_ledgers;

    int Read(const CDerivedStats& stats, Stat stat)
    {
        switch (stat) {
        case Stat::MaxHitPoints:
            return stats.m_nMaxHitPoints;
        case Stat::Armor:
            return stats.field_6;
        case Stat::Deflection:
            return stats.field_8;
        case Stat::Shield:
            return stats.field_A;
        case Stat::Generic:
            return stats.field_C;
        case Stat::Attack:
            return stats.m_nTHAC0;
        case Stat::Missile:
            return stats.m_nMissileTHAC0Bonus;
        case Stat::Damage:
            return stats.m_nDamageBonus;
        case Stat::DamageRight:
            return stats.m_DamageBonusRight;
        case Stat::DamageLeft:
            return stats.m_DamageBonusLeft;
        case Stat::AttackRight:
            return static_cast<signed char>(stats.m_THAC0BonusRight);
        case Stat::AttackLeft:
            return static_cast<signed char>(stats.m_THAC0BonusLeft);
        default:
            return 0;
        }
    }

    // CDerivedStats::operator+= leaves these out.
    bool Joins(Stat stat)
    {
        return stat != Stat::Missile && stat != Stat::DamageRight && stat != Stat::DamageLeft
            && stat != Stat::AttackRight && stat != Stat::AttackLeft;
    }

    Values Now(const CGameSprite* pSprite, bool joined)
    {
        Values values {};
        for (size_t i = 0; i < kStats; i++) {
            const Stat stat = static_cast<Stat>(i);
            values[i] = Read(pSprite->m_derivedStats, stat);
            if (!joined && Joins(stat)) {
                values[i] += Read(pSprite->m_bonusStats, stat);
            }
        }
        return values;
    }

    bool InParty(const CGameSprite* pSprite)
    {
        return g_pBaldurChitin->GetObjectGame()->GetCharacterPortraitNum(pSprite->m_id) != -1;
    }

    // The sprite this thread is building, between Begin and the next one's.
    thread_local const CGameSprite* t_pSprite = NULL;

    void Note(const CGameSprite* pSprite, const Part& part)
    {
        if (!g_on || pSprite != t_pSprite) {
            return;
        }
        const std::lock_guard<std::mutex> lock(g_mutex);
        const auto it = g_ledgers.find(pSprite->m_id);
        if (it == g_ledgers.end()) {
            return;
        }
        Ledger& ledger = it->second;
        const Values now = Now(pSprite, ledger.joined);
        for (size_t i = 0; i < kStats; i++) {
            const Stat stat = static_cast<Stat>(i);
            const bool bestCounts = stat == Stat::Armor || stat == Stat::Deflection || stat == Stat::Shield;
            Add(&ledger.parts[i], part, ledger.last[i], now[i], bestCounts);
        }
        ledger.last = now;
    }

}

void Add(std::vector<Part>* parts, Part part, int before, int after, bool bestCounts)
{
    if (before == after) {
        return;
    }
    // An amount of its own says what the effect wanted: to add it, or to set it.
    const bool sets = part.amount != 0 && after == part.amount && after - before != part.amount;
    if ((bestCounts && after > before) || sets) {
        parts->clear();
        part.amount = after;
    } else {
        part.amount = after - before;
    }
    if (part.amount != 0) {
        parts->push_back(std::move(part));
    }
}

void Track(bool on)
{
    g_on = on;
    if (!on) {
        const std::lock_guard<std::mutex> lock(g_mutex);
        g_ledgers.clear();
    }
}

bool Tracking()
{
    return g_on;
}

void Begin(CGameSprite* pSprite)
{
    t_pSprite = NULL;
    if (!g_on || !InParty(pSprite)) {
        return;
    }
    t_pSprite = pSprite;
    Ledger ledger;
    ledger.last = Now(pSprite, false);
    // CDerivedStats::Reload has put the creature's own armour class and two
    // feats into the generic bonus.
    auto& generic = ledger.parts[static_cast<size_t>(Stat::Generic)];
    int rest = ledger.last[static_cast<size_t>(Stat::Generic)];
    const auto feat = [&](int number, int amount) {
        if (amount != 0) {
            Part part;
            part.from = Part::From::Feat;
            part.feat = number;
            part.amount = amount;
            generic.push_back(part);
            rest -= amount;
        }
    };
    const int own = pSprite->m_baseStats.field_3E - 10;
    const int dodge = pSprite->sub_763150(CGAMESPRITE_FEAT_DODGE) ? 1 : 0;
    feat(CGAMESPRITE_FEAT_DODGE, dodge);
    feat(CGAMESPRITE_FEAT_EXPERTISE, rest - own); // none with a ranged weapon
    for (const Stat stat : { Stat::MaxHitPoints, Stat::Armor, Stat::Deflection, Stat::Shield, Stat::Generic }) {
        const size_t i = static_cast<size_t>(stat);
        const int amount = stat == Stat::Generic ? rest : ledger.last[i];
        if (amount != 0) {
            Part part;
            part.from = Part::From::Creature;
            part.amount = amount;
            ledger.parts[i].insert(ledger.parts[i].begin(), part);
        }
    }
    const std::lock_guard<std::mutex> lock(g_mutex);
    g_ledgers[pSprite->m_id] = std::move(ledger);
}

void After(CGameSprite* pSprite, const CGameEffect* pEffect)
{
    if (!g_on || pSprite != t_pSprite) {
        return;
    }
    Part part;
    part.source = pEffect->m_sourceRes;
    if (pEffect->m_effectID == 500) {
        CResRef function = pEffect->m_res;
        part.function = static_cast<LPCSTR>(function.GetResRefStr());
    }
    part.amount = pEffect->m_effectAmount;
    Note(pSprite, part);
}

void Joined(CGameSprite* pSprite)
{
    if (!g_on || pSprite != t_pSprite) {
        return;
    }
    {
        const std::lock_guard<std::mutex> lock(g_mutex);
        const auto it = g_ledgers.find(pSprite->m_id);
        if (it != g_ledgers.end()) {
            it->second.joined = true;
        }
    }
    Note(pSprite, Part());
}

void AfterTraining(CGameSprite* pSprite)
{
    Part part;
    part.from = Part::From::Training;
    Note(pSprite, part);
}

bool Of(const CGameSprite* pSprite, Stat stat, std::vector<Part>* parts)
{
    const std::lock_guard<std::mutex> lock(g_mutex);
    const auto it = g_ledgers.find(pSprite->m_id);
    if (it == g_ledgers.end()) {
        parts->clear();
        return false;
    }
    *parts = it->second.parts[static_cast<size_t>(stat)];
    return true;
}

int Value(const CGameSprite* pSprite, Stat stat)
{
    return Read(pSprite->m_derivedStats, stat);
}

}

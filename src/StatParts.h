// Where a party member's numbers come from (Program Options/Number Details):
// while CGameSprite::HandleEffects builds the derived stats, the change each
// effect makes to them is written down beside it. The parts are differences of
// the engine's own sums, so they can't disagree with them.
#pragma once

#include "CResRef.h"
#include "compat/win_types.h"

#include <string>
#include <vector>

class CGameEffect;
class CGameSprite;

namespace stat_parts {

enum class Stat {
    MaxHitPoints,
    Armor, // of these three only the best effect counts
    Deflection,
    Shield,
    Generic,
    Attack,
    Missile,
    Damage,
    DamageRight,
    DamageLeft,
    AttackRight,
    AttackLeft,
    kCount,
};

struct Part {
    enum class From {
        Creature, // the creature's own, before any effect
        Feat, // feat
        Training, // with the weapon
        Effect,
    };
    From from = From::Effect;
    int feat = -1;
    CResRef source; // the item or spell of an effect
    std::string function; // the rule an IWD2EE effect runs, or ""
    int amount = 0;
};

// Off (the default), nothing is written down. Any thread.
void Track(bool on);
bool Tracking();

// The engine's, in the order of CGameSprite::HandleEffects.
void Begin(CGameSprite* pSprite); // the stats are the creature's own
void After(CGameSprite* pSprite, const CGameEffect* pEffect); // an effect was resolved
void Joined(CGameSprite* pSprite); // m_bonusStats went into m_derivedStats
void AfterTraining(CGameSprite* pSprite);

// The parts of a stat, and false while none are known (the switch is new, or
// not a party member). Any thread.
bool Of(const CGameSprite* pSprite, Stat stat, std::vector<Part>* parts);
// What the stat is now.
int Value(const CGameSprite* pSprite, Stat stat);

// A change of a stat put into its parts: what an effect sets, or what only
// counts when it is best, takes the place of the parts before it.
void Add(std::vector<Part>* parts, Part part, int before, int after, bool bestCounts);

}

#include "CompareItems.h"

#include "CBaldurChitin.h"
#include "CGameEffect.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CItem.h"
#include "CScreenInventory.h"
#include "CScreenStore.h"
#include "CSpell.h"
#include "CUIControlTextDisplay.h"
#include "CUIPanel.h"
#include "IcewindCGameEffects.h"
#include "platform/classic_look.h"
#include "platform/player_options.h"

#include <algorithm>
#include <cstdio>
#include <utility>

namespace compare_items {

namespace {

    constexpr COLORREF kHeading = RGB(200, 200, 0); // as the description's own
    constexpr COLORREF kBetter = RGB(120, 220, 110);
    constexpr COLORREF kWorse = RGB(240, 130, 110);

    // The places of the facts in the list.
    enum Order {
        kDamage,
        kShotDamage,
        kDamageType,
        kExtraDamage, // and the kinds after it
        kAttack = 20,
        kMissileAttack,
        kBaseAttack,
        kDamageBonus,
        kCritical,
        kAttacks,
        kEnchantment,
        kRange,
        kHands,
        kArmor = 30, // and the kinds after it
        kMaxDexterity = 40,
        kSpellFailure,
        kDivineFailure,
        kHitPoints,
        kRegeneration,
        kReduction,
        kSaves = 50,
        kAbilities = 60,
        kResistances = 70,
        kSkills = 90,
        kLuck = 110,
        kSpeed,
        kWeight,
        kFixed = 1000, // a stat set to a number, and not raised
    };

    std::string Text(DWORD str)
    {
        if (str == 0 || str == static_cast<DWORD>(-1)) {
            return "";
        }
        CString text = CBaldurEngine::FetchString(str);
        text.TrimRight(); // "Short Sword "
        return static_cast<LPCSTR>(text);
    }

    std::string Number(int n)
    {
        return std::to_string(n);
    }

    std::string Signed(int n)
    {
        return (n < 0 ? "" : "+") + std::to_string(n);
    }

    std::string Dice(int count, int size, int more)
    {
        if (count <= 0 || size <= 0) {
            return Number(more);
        }
        return Number(count) + "d" + Number(size) + (more != 0 ? Signed(more) : "");
    }

    // Two rolls are better or worse only when the least, the most and the
    // mean all say so.
    std::vector<double> Roll(int count, int size, int more)
    {
        const double low = count > 0 && size > 0 ? count + more : more;
        const double high = count > 0 && size > 0 ? count * size + more : more;
        return { low, high, (low + high) / 2 };
    }

    struct Stat {
        int order;
        std::string name;
        int better = 1; // -1: less is better
        const char* unit = "";
    };

    // What an effect that adds a number adds to.
    bool StatOf(const ITEM_EFFECT& effect, Stat* stat)
    {
        const CRuleTables& rules = g_pBaldurChitin->GetObjectGame()->GetRuleTables();
        const auto ability = [&](int n, DWORD name) { *stat = { kAbilities + n, Text(name) }; };
        const auto resistance = [&](int n, DWORD name) { *stat = { kResistances + n, Text(name) + " resistance" }; };
        const auto skill = [&](int id) { *stat = { kSkills + id, Text(rules.GetSkillName(static_cast<DWORD>(id))) }; };
        switch (effect.effectID) {
        case CGAMEEFFECT_STR:
            ability(0, 1145);
            return true;
        case CGAMEEFFECT_DEX:
            ability(1, 1151);
            return true;
        case CGAMEEFFECT_CON:
            ability(2, 1178);
            return true;
        case CGAMEEFFECT_INT:
            ability(3, 1179);
            return true;
        case CGAMEEFFECT_WIS:
            ability(4, 1180);
            return true;
        case CGAMEEFFECT_CHR:
            ability(5, 1181);
            return true;
        case CGAMEEFFECT_RESISTFIRE:
            resistance(0, 15545);
            return true;
        case CGAMEEFFECT_RESISTCOLD:
            resistance(1, 15546);
            return true;
        case CGAMEEFFECT_RESISTELECTRICITY:
            resistance(2, 15577);
            return true;
        case CGAMEEFFECT_RESISTACID:
            resistance(3, 15578);
            return true;
        case CGAMEEFFECT_RESISTANCETOPOISON:
            resistance(4, 38135);
            return true;
        case CGAMEEFFECT_RESISTMAGIC:
            *stat = { kResistances + 5, "Magic damage resistance" };
            return true;
        case CGAMEEFFECT_RESISTSLASHING:
            resistance(6, 11768);
            return true;
        case CGAMEEFFECT_RESISTPIERCING:
            resistance(7, 11769);
            return true;
        case CGAMEEFFECT_RESISTCRUSHING:
            resistance(8, 11770);
            return true;
        case CGAMEEFFECT_RESISTMISSILE:
            resistance(9, 11767);
            return true;
        case CGAMEEFFECT_RESISTANCETOMAGIC:
            *stat = { kResistances + 10, Text(15581) };
            return true;
        case CGAMEEFFECT_LORE:
            skill(CGAMESPRITE_SKILL_KNOWLEDGE_ARCANA);
            return true;
        case CGAMEEFFECT_SKILLSTEALTH:
            skill(CGAMESPRITE_SKILL_MOVE_SILENTLY);
            return true;
        case CGAMEEFFECT_SKILLALCHEMY:
            skill(CGAMESPRITE_SKILL_ALCHEMY);
            return true;
        case CGAMEEFFECT_SKILLLOCKPICKING:
            skill(CGAMESPRITE_SKILL_OPEN_LOCK);
            return true;
        case CGAMEEFFECT_SKILLTRAPS:
            skill(CGAMESPRITE_SKILL_SEARCH);
            return true;
        case CGAMEEFFECT_SKILLPICKPOCKET:
            skill(CGAMESPRITE_SKILL_PICK_POCKET);
            return true;
        case ICEWIND_CGAMEEFFECT_HIDEINSHADOWS:
            skill(CGAMESPRITE_SKILL_HIDE);
            return true;
        case ICEWIND_CGAMEEFFECT_SKILLUSEMAGICDEVICE:
            skill(CGAMESPRITE_SKILL_USE_MAGIC_DEVICE);
            return true;
        case CGAMEEFFECT_SAVEVSFORTITUDE:
            *stat = { kSaves, Text(17380) };
            return true;
        case CGAMEEFFECT_SAVEVSRELFEX:
            *stat = { kSaves + 1, Text(17381) };
            return true;
        case CGAMEEFFECT_SAVEVSWILL:
            *stat = { kSaves + 2, Text(17382) };
            return true;
        case CGAMEEFFECT_BASEATTACKBONUS:
            *stat = { kBaseAttack, "Base attack bonus" };
            return true;
        case CGAMEEFFECT_MISSILETHAC0BONUS:
            *stat = { kMissileAttack, "Ranged attack bonus" };
            return true;
        case CGAMEEFFECT_ATTACKNO:
            *stat = { kAttacks, "Attacks per round" };
            return true;
        case CGAMEEFFECT_LUCK:
            *stat = { kLuck, "Luck" };
            return true;
        default:
            return false;
        }
    }

    // What only shows or is heard: nothing to compare.
    bool Cosmetic(DWORD effectID)
    {
        switch (effectID) {
        case CGAMEEFFECT_COLORCHANGE:
        case CGAMEEFFECT_COLORGLOWSOLID:
        case CGAMEEFFECT_COLORGLOWPULSE:
        case CGAMEEFFECT_SPARKLE:
        case CGAMEEFFECT_SINGLECOLORPULSEALL:
        case CGAMEEFFECT_COLORTINTSOLID:
        case CGAMEEFFECT_COLORLIGHTSOLID:
        case CGAMEEFFECT_DISPLAYSTRING:
        case CGAMEEFFECT_CASTINGGLOW:
        case CGAMEEFFECT_VISUALSPELLHIT:
        case CGAMEEFFECT_PORTRAITICON:
        case CGAMEEFFECT_IMMUNITYTOPORTRAITICON:
        case CGAMEEFFECT_PLAYSOUND:
        case CGAMEEFFECT_VISUALEFFECT:
        case ICEWIND_CGAMEEFFECT_VISUALSPELLHIT:
        case ICEWIND_CGAMEEFFECT_CASTINGGLOW:
        case ICEWIND_CGAMEEFFECT_SUPPRESSHPDISPLAY:
        case ICEWIND_CGAMEEFFECT_FLOATTEXT:
        case ICEWIND_CGAMEEFFECT_VISUALEFFECT:
            return true;
        default:
            return false;
        }
    }

    // IWD2EE's own bookkeeping, on most of its items: which kind of item this
    // is, natural weapons, how a monk stands, and the hooks for a hit.
    bool Bookkeeping(const ITEM_EFFECT& effect)
    {
        const CResRef name(effect.res);
        switch (effect.effectID) {
        case 287:
            return name == "USNONSNA";
        case 288:
            return effect.dwFlags == 241;
        case 500:
            return name == "MEMONKAN" || name == "MESETAPR" || name == "MEONHIT" || name == "MEEXHIT" || name == "MESPLPRT" || name == "MESPLPR2"
                || (name == "EXDAMAGE" && (effect.savingThrow & 0x800000) != 0); // a sneak attack's
        default:
            return false;
        }
    }

    // A word for what an effect does, or what it guards against; empty when
    // there is none.
    std::string EffectWord(DWORD effectID)
    {
        switch (effectID) {
        case CGAMEEFFECT_BERSERK:
            return "berserk";
        case CGAMEEFFECT_CHARM:
        case ICEWIND_CGAMEEFFECT_CHARM:
            return "charm";
        case CGAMEEFFECT_DEATH:
            return "death";
        case CGAMEEFFECT_HASTE:
            return "haste";
        case CGAMEEFFECT_HEAL:
            return "healing";
        case CGAMEEFFECT_INVISIBLE:
            return "invisibility";
        case CGAMEEFFECT_PANIC:
        case ICEWIND_CGAMEEFFECT_PANIC:
            return "fear";
        case CGAMEEFFECT_POISON:
            return "poison";
        case CGAMEEFFECT_SILENCE:
            return "silence";
        case CGAMEEFFECT_SLEEP:
        case ICEWIND_CGAMEEFFECT_SLEEP:
            return "sleep";
        case CGAMEEFFECT_SLOW:
            return "slow";
        case CGAMEEFFECT_STUN:
            return "stun";
        case CGAMEEFFECT_INFRAVISION:
            return "infravision";
        case CGAMEEFFECT_BLUR:
            return "blur";
        case CGAMEEFFECT_NONDETECTION:
            return "non-detection";
        case CGAMEEFFECT_BLINDNESS:
            return "blindness";
        case CGAMEEFFECT_FEEBLEMINDEDNESS:
            return "feeblemind";
        case CGAMEEFFECT_DISEASE:
            return "disease";
        case CGAMEEFFECT_DEAFNESS:
            return "deafness";
        case CGAMEEFFECT_INTOXICATION:
            return "drunkenness";
        case CGAMEEFFECT_HOLDCREATURE:
            return "hold";
        case CGAMEEFFECT_CONFUSION:
            return "confusion";
        case CGAMEEFFECT_NON_CUMULATIVEBLESS:
            return "bless";
        case CGAMEEFFECT_PETRIFICATION:
            return "petrification";
        case CGAMEEFFECT_ENTANGLE:
            return "entangle";
        case CGAMEEFFECT_WEBHOLD:
            return "web";
        case CGAMEEFFECT_GREASEPOOL:
            return "grease";
        case CGAMEEFFECT_LEVELDRAIN:
        case ICEWIND_CGAMEEFFECT_ENERGYDRAIN:
            return "level drain";
        case ICEWIND_CGAMEEFFECT_VAMPIRICTOUCH:
            return "draining life";
        case ICEWIND_CGAMEEFFECT_BELTYNSBURNINGBLOOD:
            return "burning blood";
        case ICEWIND_CGAMEEFFECT_HOPELESSNESS:
            return "hopelessness";
        case ICEWIND_CGAMEEFFECT_PROTECTIONFROMEVIL:
            return "protection from evil";
        case ICEWIND_CGAMEEFFECT_DEATHWARD:
            return "death ward";
        case ICEWIND_CGAMEEFFECT_BLEEDINGWOUNDS:
            return "bleeding wounds";
        case ICEWIND_CGAMEEFFECT_FREEACTION:
            return "free action";
        case ICEWIND_CGAMEEFFECT_DISGUISE:
            return "disguise";
        case ICEWIND_CGAMEEFFECT_BANE:
            return "bane";
        default:
            return "";
        }
    }

    // The name of the spell or item behind a file.
    std::string FileName(const RESREF& res)
    {
        const CResRef name(res);
        if (name == "") {
            return "";
        }
        if (g_pBaldurChitin->cDimm.m_cKeyTable.FindKey(name, 1006, FALSE)) {
            CSpell spell(name);
            return Text(spell.GetGenericName());
        }
        return "";
    }

    std::string Signature(const ITEM_EFFECT& effect)
    {
        const CResRef name(effect.res);
        char text[160];
        std::snprintf(text, sizeof(text), "%d %d %lu %d %lu %d %d %s %lu %lu %lu %ld;",
            effect.effectID,
            effect.effectAmount,
            static_cast<unsigned long>(effect.dwFlags),
            effect.durationType,
            static_cast<unsigned long>(effect.duration),
            effect.probabilityUpper,
            effect.probabilityLower,
            static_cast<LPCSTR>(name.GetResRefStr()),
            static_cast<unsigned long>(effect.numDice),
            static_cast<unsigned long>(effect.diceSize),
            static_cast<unsigned long>(effect.savingThrow),
            static_cast<long>(effect.saveMod));
        return text;
    }

    void Add(Facts* facts, const Stat& stat, int amount)
    {
        Fact& fact = facts->facts[stat.order];
        fact.name = stat.name;
        const int sum = (fact.numbers.empty() ? 0 : static_cast<int>(fact.numbers[0]) * stat.better) + amount;
        fact.numbers = { static_cast<double>(sum * stat.better) };
        fact.text = *stat.unit != 0 ? Number(sum) + stat.unit : Signed(sum);
    }

    void Power(Facts* facts, const std::string& name, const std::string& signature)
    {
        facts->powers[name] += signature;
    }

    // An effect that lasts as long as the item is worn.
    void AddWorn(Facts* facts, const ITEM_EFFECT& effect)
    {
        const int amount = static_cast<SHORT>(effect.effectAmount);
        Stat stat;
        if (Cosmetic(effect.effectID) || Bookkeeping(effect)) {
            return;
        }
        if (StatOf(effect, &stat)) {
            if (effect.dwFlags == 0) {
                Add(facts, stat, amount);
            } else if (effect.dwFlags == 1) {
                // Whether it helps depends on what the wearer has.
                facts->facts[kFixed + stat.order] = { stat.name + ", fixed", Number(amount), {}, false };
            } else {
                Power(facts, stat.name + ", changed", Signature(effect));
            }
            return;
        }
        switch (effect.effectID) {
        case CGAMEEFFECT_AC: {
            static const DWORD kKinds[] = { 0, 11997, 33551, 12006, 11770, 11769, 11768, 11767 };
            if (effect.dwFlags < 8) {
                std::string name = Text(33553); // "Armor Class"
                if (effect.dwFlags > 0) {
                    name += (effect.dwFlags > 3 ? " against " : " (") + Text(kKinds[effect.dwFlags]) + (effect.dwFlags > 3 ? "" : ")");
                }
                Add(facts, { kArmor + static_cast<int>(effect.dwFlags), name }, amount);
                return;
            }
            break;
        }
        case ICEWIND_CGAMEEFFECT_SAVINGTHROWCHANGE:
            if (effect.dwFlags == 0) {
                Add(facts, { kSaves, Text(17380) }, amount);
                Add(facts, { kSaves + 1, Text(17381) }, amount);
                Add(facts, { kSaves + 2, Text(17382) }, amount);
                return;
            }
            break;
        case CGAMEEFFECT_HITPOINTS:
            if (effect.dwFlags == 0 || effect.dwFlags == 3) {
                Add(facts, { kHitPoints, Text(17378) }, amount); // "Maximum Hit Points"
                return;
            }
            break;
        case CGAMEEFFECT_DAMAGEMOD:
            if (effect.dwFlags == 0) {
                Add(facts, { kDamageBonus, Text(40353) }, amount); // "Damage Bonus"
                return;
            }
            break;
        case CGAMEEFFECT_CASTINGFAILURE:
            if (effect.dwFlags <= 2) {
                if (effect.dwFlags != 1) {
                    Add(facts, { kSpellFailure, "Arcane spell failure", -1, "%" }, amount);
                }
                if (effect.dwFlags != 0) {
                    Add(facts, { kDivineFailure, "Divine spell failure", -1, "%" }, amount);
                }
                return;
            }
            break;
        case CGAMEEFFECT_REGENERATION:
            if (facts->facts.count(kRegeneration) == 0 && effect.effectAmount > 0 && (effect.dwFlags == 2 || effect.dwFlags == 3)) {
                const bool each = effect.dwFlags == 3;
                Fact& fact = facts->facts[kRegeneration];
                fact.name = "Regeneration";
                fact.text = each ? "1 hit point every " + Number(effect.effectAmount) + (effect.effectAmount == 1 ? " second" : " seconds") : Number(effect.effectAmount) + (effect.effectAmount == 1 ? " hit point" : " hit points") + " every second";
                fact.numbers = { each ? 1.0 / effect.effectAmount : effect.effectAmount };
                return;
            }
            break;
        case ICEWIND_CGAMEEFFECT_DAMAGEREDUCTION:
            if (effect.effectAmount == 0 && effect.dwFlags > 0 && facts->facts.count(kReduction) == 0) {
                // 5 for each step of enchantment that it takes to get through.
                const int step = effect.dwFlags == 6 ? 3 : static_cast<int>(effect.dwFlags);
                facts->facts[kReduction] = { "Damage reduction", Number(5 * step) + "/+" + Number(step), { static_cast<double>(step) } };
                return;
            }
            break;
        case CGAMEEFFECT_MOVEMENTRATE_126:
        case CGAMEEFFECT_MOVEMENTRATE_176:
        case ICEWIND_CGAMEEFFECT_FORCEMOVEMENTRATE:
            Power(facts, "changed walking speed", Signature(effect));
            return;
        case CGAMEEFFECT_SPELLMEMORIZATIONMAGE:
        case CGAMEEFFECT_SPELLMEMOIZATIONCLERIC:
            Power(facts, "more spells a day", Signature(effect));
            return;
        case CGAMEEFFECT_DISABLEBUTTON:
        case CGAMEEFFECT_DISABLESPELLTYPE:
            Power(facts, "something the wearer can't do any more", Signature(effect));
            return;
        case ICEWIND_CGAMEEFFECT_WHENSTRUCK:
            Power(facts, "an effect when the wearer is hit", Signature(effect));
            return;
        case CGAMEEFFECT_IMMUNITYTOEFFECT:
        case ICEWIND_CGAMEEFFECT_IMMUNITYTOEFFECTRESOURCE: {
            if (Cosmetic(effect.dwFlags)) {
                return;
            }
            const std::string word = EffectWord(effect.dwFlags);
            if (!word.empty()) {
                Power(facts, "immunity to " + word, "");
                return;
            }
            break;
        }
        case CGAMEEFFECT_IMMUNITYSPELL:
        case ICEWIND_CGAMEEFFECT_IMMUNITYSPELL: {
            const std::string spell = FileName(effect.res);
            if (!spell.empty()) {
                Power(facts, "immunity to " + spell, "");
                return;
            }
            break;
        }
        default: {
            const std::string word = EffectWord(effect.effectID);
            if (!word.empty()) {
                Power(facts, word, Signature(effect));
                return;
            }
            break;
        }
        }
        Power(facts, "other powers", Signature(effect));
    }

    // An effect of a hit with the weapon.
    void AddHit(Facts* facts, const ITEM_EFFECT& wrote)
    {
        ITEM_EFFECT effect = wrote;
        if (Cosmetic(effect.effectID) || Bookkeeping(effect)) {
            return;
        }
        // IWD2EE's damage: the bonus, the die and the number of dice are in the
        // amount, one byte each.
        if (effect.effectID == 500 && CResRef(effect.res) == "EXDAMAGE") {
            const DWORD amount = static_cast<DWORD>(effect.effectAmount);
            // A weapon of fire or ice strikes with it as others do with their
            // own damage: what the wearer adds is no part of the weapon.
            const bool strikes = (effect.savingThrow & 0x60000) != 0;
            if ((effect.dwFlags & 0xFFFF) != 0 || (effect.savingThrow & ~(strikes ? 0xF0000ul : 0x10000ul)) != 0 || (!strikes && ((amount >> 24) != 0 || effect.special != 0))) {
                Power(facts, "on a hit: other damage", Signature(effect));
                return;
            }
            effect.effectID = CGAMEEFFECT_DAMAGE;
            effect.numDice = (amount >> 16) & 0xFF;
            effect.diceSize = (amount >> 8) & 0xFF;
            effect.effectAmount = effect.numDice != 0 ? static_cast<signed char>(amount & 0xFF) : static_cast<int>(amount & 0xFF);
            effect.savingThrow = 0;
        }
        if (effect.effectID == CGAMEEFFECT_DAMAGE) {
            static const std::pair<DWORD, const char*> kKinds[] = {
                { 0x1, "acid" },
                { 0x2, "cold" },
                { 0x4, "electricity" },
                { 0x8, "fire" },
                { 0x20, "poison" },
                { 0x40, "magic" },
            };
            int n = 0;
            std::string name = "Extra damage";
            for (size_t i = 0; i < std::size(kKinds); i++) {
                if ((effect.dwFlags >> 16) == kKinds[i].first) {
                    n = static_cast<int>(i) + 1;
                    name = std::string("Extra ") + kKinds[i].second + " damage";
                }
            }
            const int count = static_cast<int>(effect.numDice);
            const int size = static_cast<int>(effect.diceSize);
            const int chance = effect.probabilityUpper - effect.probabilityLower;
            const bool sure = (effect.dwFlags & 0xFFFF) == 0 && effect.savingThrow == 0 && chance >= 99;
            if ((effect.dwFlags & 0xFFFF) != 0) {
                Power(facts, "on a hit: other damage", Signature(effect));
                return;
            }
            const auto had = facts->facts.find(kExtraDamage + n);
            Fact fact { name, Dice(count, size, effect.effectAmount), Roll(count, size, effect.effectAmount) };
            if (chance < 99) {
                fact.text += " (" + Number(chance) + "% of the hits)";
            }
            if (effect.savingThrow != 0) {
                fact.text += " (less with a saving throw)";
            }
            if (!sure) {
                fact.numbers.clear();
                fact.zero = false;
            }
            if (had != facts->facts.end()) {
                fact.text = had->second.text + " and " + fact.text;
                if (fact.numbers.empty() || had->second.numbers.empty()) {
                    fact.numbers.clear();
                    fact.zero = false;
                } else {
                    for (size_t i = 0; i < fact.numbers.size(); i++) {
                        fact.numbers[i] += had->second.numbers[i];
                    }
                }
            }
            facts->facts[kExtraDamage + n] = fact;
            return;
        }
        if (effect.effectID == ICEWIND_CGAMEEFFECT_APPLYEFFECTSLIST) {
            Power(facts, "on a hit: more against some enemies", Signature(effect));
            return;
        }
        // Keeps the effect of the weapon from being laid over itself.
        if (effect.effectID == CGAMEEFFECT_IMMUNITYSPELL || effect.effectID == ICEWIND_CGAMEEFFECT_IMMUNITYSPELL || effect.effectID == ICEWIND_CGAMEEFFECT_IMMUNITYTOEFFECTRESOURCE) {
            return;
        }
        const std::string word = EffectWord(effect.effectID);
        Power(facts, "on a hit: " + (word.empty() ? "another effect" : word), Signature(effect));
    }

    // A weapon of ice or fire has no damage of its own: what its hit adds is
    // the damage.
    void Spelled(Facts* facts)
    {
        Fact& damage = facts->facts[kDamage];
        if (damage.numbers != std::vector<double>(damage.numbers.size(), 0.0)) {
            return;
        }
        const auto first = facts->facts.lower_bound(kExtraDamage);
        if (first == facts->facts.end() || first->first >= kAttack) {
            if (facts->powers.count("on a hit: other damage") != 0) {
                damage.text = "special";
                damage.numbers.clear();
                facts->facts.erase(kDamageType);
            }
            return;
        }
        damage.text = first->second.text;
        damage.numbers = first->second.numbers;
        // "Extra cold damage": cold
        const std::string& name = first->second.name;
        facts->facts[kDamageType].text = name.size() > 13 ? name.substr(6, name.size() - 13) : "special";
        facts->facts.erase(first);
    }

    std::string DamageType(int type)
    {
        const std::string piercing = Text(11769);
        const std::string crushing = Text(11770);
        const std::string slashing = Text(11768);
        switch (type) {
        case 1:
        case 4:
            return piercing;
        case 2:
        case 5:
        case 9:
            return crushing;
        case 3:
            return slashing;
        case 6:
            return piercing + "/" + crushing;
        case 7:
            return piercing + "/" + slashing;
        case 8:
            return crushing + "/" + slashing;
        default:
            return "";
        }
    }

    int Kind(const ITEM_ABILITY& ability) { return ability.type & 0xFF; }

    bool IsShield(int type) { return type == 41 || type == 47 || type == 49 || type == 53; }

    bool IsAmmunition(int type) { return type == 5 || type == 14 || type == 31; }

    void AddWeapon(Facts* facts, CItem& item, const ITEM_ABILITY& ability)
    {
        const int count = ability.damageDiceCount;
        const int size = ability.damageDice;
        const bool launcher = Kind(ability) == 4;
        if (launcher) {
            facts->facts[kShotDamage] = { "Damage added to a shot", Signed(ability.damageDiceBonus), { static_cast<double>(ability.damageDiceBonus) }, false };
            if ((ability.abilityFlags & 1) != 0) {
                Power(facts, "strength adds to its damage", "");
            }
        } else {
            facts->facts[kDamage] = { Text(39518), Dice(count, size, ability.damageDiceBonus), Roll(count, size, ability.damageDiceBonus), false };
            facts->facts[kDamageType] = { "Kind of damage", DamageType(ability.damageType), {}, false };
        }
        if (!IsAmmunition(item.GetItemType())) {
            const int beyond = item.sub_4E9840(&ability);
            const int times = static_cast<int>(item.GetCriticalHitMultiplier());
            facts->facts[kCritical] = { Text(41122), (beyond > 0 ? Number(20 - beyond) + "-20" : "20") + "/x" + Number(times), { static_cast<double>(beyond), static_cast<double>(times) }, false };
            if (Kind(ability) == 2 || launcher) {
                facts->facts[kRange] = { "Range", Number(ability.range), { static_cast<double>(ability.range) }, false };
            }
        }
        if (ability.thac0Bonus != 0 && ability.thac0Bonus != SHRT_MAX) {
            facts->facts[kAttack] = { "Attack bonus", Signed(ability.thac0Bonus), { static_cast<double>(ability.thac0Bonus) } };
        }
    }

    bool Listed()
    {
        return platform::player_options::On(platform::player_options::Option::CompareItems) && !platform::classic_look::Drawn();
    }

    bool Same(const Fact& a, const Fact& b) { return a.text == b.text && a.numbers == b.numbers; }

    int Judge(const std::vector<double>& a, const std::vector<double>& b)
    {
        bool more = false;
        bool less = false;
        for (size_t i = 0; i < a.size() && i < b.size(); i++) {
            more = more || a[i] > b[i];
            less = less || a[i] < b[i];
        }
        return more == less ? 0 : (more ? 1 : -1);
    }

}

bool ArmorLimits(int itemType, int* maxDexterity, int* spellFailure)
{
    static const struct {
        int type, maxDexterity, spellFailure;
    } kArmors[] = {
        { 60, 6, 10 },
        { 61, 5, 15 },
        { 62, 2, 30 },
        { 63, 0, 40 },
        { 64, 0, 40 },
        { 65, 1, 35 },
        { 66, 4, 20 },
        { 68, 3, 25 },
    };
    for (const auto& armor : kArmors) {
        if (armor.type == itemType) {
            *maxDexterity = armor.maxDexterity;
            *spellFailure = armor.spellFailure;
            return true;
        }
    }
    return false;
}

int ShieldFailure(CItem& item)
{
    switch (item.GetItemType()) {
    case 41:
        return item.GetResRef() == CResRef("00BARD04") || item.GetResRef() == CResRef("00HFBD04") ? 0 : 5;
    case 47:
        return 50;
    case 49:
        return 15;
    case 53:
        return 5;
    default:
        return 0;
    }
}

Facts Of(CItem& item)
{
    Facts facts;
    if ((item.m_flags & 0x1) == 0 || item.GetResRef() == "" || !item.Demand()) {
        return facts;
    }
    const int type = item.GetItemType();
    const ITEM_HEADER& header = *item.pRes->m_pHeader;

    // A weapon's first way to hit counts, by hand before thrown; what else it
    // has is named.
    int way = -1;
    for (int n = 0; n < item.GetAbilityCount(); n++) {
        const ITEM_ABILITY* ability = item.pRes->GetAbility(n);
        if (ability != NULL && Kind(*ability) != 0 && Kind(*ability) != 3 && (way == -1 || (Kind(*ability) == 1 && Kind(*item.pRes->GetAbility(way)) != 1))) {
            way = n;
        }
    }
    const bool weapon = way != -1;
    for (int n = 0; n < item.GetAbilityCount(); n++) {
        const ITEM_ABILITY* ability = item.pRes->GetAbility(n);
        if (ability == NULL || Kind(*ability) == 0) {
            continue;
        }
        std::string signature = Number(Kind(*ability)) + ":" + Number(ability->damageDiceCount) + "d" + Number(ability->damageDice) + Signed(ability->damageDiceBonus) + ";";
        const bool hits = Kind(*ability) != 3;
        const bool first = n == way;
        if (first) {
            AddWeapon(&facts, item, *ability);
        }
        for (int e = 0; e < ability->effectCount; e++) {
            const ITEM_EFFECT* effect = item.pRes->GetAbilityEffect(n, e);
            if (effect == NULL) {
                continue;
            }
            if (first) {
                AddHit(&facts, *effect);
            } else {
                signature += Signature(*effect);
            }
        }
        if (!hits) {
            Power(&facts, "a power the wearer can use", signature);
        } else if (!first) {
            Power(&facts, Kind(*ability) == 2 ? "it can be thrown" : "another way to hit", Kind(*ability) == 2 ? "" : signature);
        }
    }

    if (way != -1 && facts.facts.count(kDamage) != 0) {
        Spelled(&facts);
    }

    for (int n = 0; n < item.pRes->GetEquipedEffectNo(); n++) {
        // The equipped effects stand at their own place in the list.
        const ITEM_EFFECT* effect = item.pRes->m_pEffects != NULL ? item.pRes->GetEquipedEffect(n) : NULL;
        if (effect != NULL) {
            AddWorn(&facts, *effect);
        }
    }

    int maxDexterity;
    int failure;
    if (ArmorLimits(type, &maxDexterity, &failure)) {
        facts.facts[kMaxDexterity] = { "Most dexterity bonus", Signed(maxDexterity), { static_cast<double>(maxDexterity) }, false };
        Add(&facts, { kSpellFailure, "Arcane spell failure", -1, "%" }, failure);
    } else if (type == 67) {
        facts.facts[kMaxDexterity] = { "Most dexterity bonus", "no limit", { 99 }, false }; // a robe
    } else if (ShieldFailure(item) != 0) {
        Add(&facts, { kSpellFailure, "Arcane spell failure", -1, "%" }, ShieldFailure(item));
    }
    if (weapon && header.attributes != 0) {
        facts.facts[kEnchantment] = { "Enchantment", Signed(static_cast<int>(header.attributes)), { static_cast<double>(header.attributes) } };
    }
    if (weapon && (header.itemFlags & 0x2) != 0 && !IsAmmunition(type)) {
        facts.facts[kHands] = { "Hands", "both", {}, false };
    } else if (weapon && !IsAmmunition(type)) {
        facts.facts[kHands] = { "Hands", "one", {}, false };
    }
    if ((header.itemFlags & 0x10) != 0) {
        Power(&facts, "a curse", "");
    }
    facts.facts[kWeight] = { "Weight", Number(static_cast<int>(header.baseWeight)), { -static_cast<double>(header.baseWeight) } };

    item.Release();
    return facts;
}

std::vector<Line> Differences(const Facts& item, const Facts& worn)
{
    std::vector<Line> lines;
    const auto get = [](const Facts& facts, int key) {
        const auto i = facts.facts.find(key);
        return i == facts.facts.end() ? NULL : &i->second;
    };
    std::map<int, const Fact*> all;
    for (const auto& facts : { &worn, &item }) {
        for (const auto& [key, fact] : facts->facts) {
            all[key] = &fact;
        }
    }

    // The three saving throws are one line, when they change alike.
    bool oneSave = true;
    for (int i = 1; i < 3; i++) {
        for (const Facts* facts : { &item, &worn }) {
            const Fact* a = get(*facts, kSaves);
            const Fact* b = get(*facts, kSaves + i);
            oneSave = oneSave && (a == NULL) == (b == NULL) && (a == NULL || Same(*a, *b));
        }
    }

    for (const auto& [key, any] : all) {
        const Fact* has = get(item, key);
        const Fact* had = get(worn, key);
        if ((key == kDamageType && (has == NULL || had == NULL)) || (has != NULL && had != NULL && Same(*has, *had)) || (oneSave && (key == kSaves + 1 || key == kSaves + 2))) {
            continue;
        }
        const std::vector<double> none(any->numbers.size(), 0.0);
        // Nothing of it in either.
        if ((has == NULL || had == NULL) && any->zero && any->numbers == none) {
            continue;
        }
        Line line;
        const std::string name = oneSave && key == kSaves ? Text(17379) : any->name; // "Saving Throws"
        line.text = name + ": " + (has != NULL ? has->text : "none") + " instead of " + (had != NULL ? had->text : "none");
        if ((has != NULL && had != NULL) || any->zero) {
            const std::vector<double>& a = has != NULL ? has->numbers : none;
            const std::vector<double>& b = had != NULL ? had->numbers : none;
            line.better = a.size() == b.size() ? Judge(a, b) : 0;
        }
        lines.push_back(line);
    }

    // All immunities in one line.
    static const std::string kImmunity = "immunity to ";
    const auto immunity = [&](const std::string& name) { return name.compare(0, kImmunity.size(), kImmunity) == 0; };
    const auto immunities = [&](const Facts& facts, const Facts& other, const std::string& word) {
        std::string names;
        for (const auto& [name, signature] : facts.powers) {
            if (immunity(name) && other.powers.count(name) == 0) {
                names += (names.empty() ? "" : ", ") + name.substr(kImmunity.size());
            }
        }
        if (!names.empty()) {
            lines.push_back({ word + kImmunity + names, 0 });
        }
    };
    immunities(item, worn, "New: ");
    immunities(worn, item, "Missing: ");
    for (const auto& [name, signature] : item.powers) {
        const auto had = worn.powers.find(name);
        if (immunity(name)) {
            continue;
        }
        if (had == worn.powers.end()) {
            lines.push_back({ "New: " + name, 0 });
        } else if (had->second != signature) {
            lines.push_back({ "Not the same: " + name, 0 });
        }
    }
    for (const auto& [name, signature] : worn.powers) {
        if (!immunity(name) && item.powers.count(name) == 0) {
            lines.push_back({ "Missing: " + name, 0 });
        }
    }
    return lines;
}

std::vector<CItem*> Worn(CGameSprite& sprite, CItem& item)
{
    CGameSpriteEquipment& equipment = sprite.m_equipment;
    const int type = item.GetItemType();
    const int hand = CGameSpriteEquipment::SLOT_WEAPON + 2 * sprite.m_nWeaponSet;
    std::vector<int> slots;
    switch (type) {
    case 1:
    case 70:
        slots = { CGameSpriteEquipment::SLOT_AMULET };
        break;
    case 3:
        slots = { CGameSpriteEquipment::SLOT_BELT };
        break;
    case 4:
        slots = { CGameSpriteEquipment::SLOT_BOOTS };
        break;
    case 6:
    case 73:
        slots = { CGameSpriteEquipment::SLOT_GAUNTLETS };
        break;
    case 7:
    case 72:
        slots = { CGameSpriteEquipment::SLOT_HELMET };
        break;
    case 10:
        slots = { CGameSpriteEquipment::SLOT_RING_LEFT, CGameSpriteEquipment::SLOT_RING_RIGHT };
        break;
    case 32:
        slots = { CGameSpriteEquipment::SLOT_CLOAK };
        break;
    case 5:
    case 14:
    case 31:
        for (int n = CGameSpriteEquipment::SLOT_AMMO; n < CGameSpriteEquipment::SLOT_MISC; n++) {
            if (equipment.m_items[n] != NULL && equipment.m_items[n]->GetItemType() == type && (slots.empty() || n == equipment.m_selectedWeapon)) {
                slots = { n };
            }
        }
        break;
    case 41:
    case 47:
    case 49:
    case 53:
        if (equipment.m_items[hand + 1] != NULL && IsShield(equipment.m_items[hand + 1]->GetItemType())) {
            slots = { hand + 1 };
        }
        break;
    case 15:
    case 16:
    case 17:
    case 18:
    case 19:
    case 20:
    case 21:
    case 22:
    case 23:
    case 24:
    case 25:
    case 26:
    case 27:
    case 29:
    case 30:
    case 44:
    case 57:
    case 69:
        slots = { hand };
        // The other hand's weapon is worn too.
        if (equipment.m_items[hand + 1] == &item) {
            slots.clear();
        }
        break;
    default:
        if (type >= 60 && type <= 68) {
            slots = { CGameSpriteEquipment::SLOT_ARMOR };
        }
        break;
    }
    std::vector<CItem*> worn;
    for (const int slot : slots) {
        CItem* pWorn = equipment.m_items[slot];
        if (pWorn == &item) {
            return {};
        }
        if (pWorn != NULL) {
            worn.push_back(pWorn);
        }
    }
    return worn;
}

void Write(CUIControlTextDisplay* pText, CItem* pItem)
{
    CBaldurEngine* pEngine = g_pBaldurChitin->GetActiveEngine();
    if (!Listed() || pText == NULL || pItem == NULL || pEngine == NULL || (pItem->m_flags & 0x1) == 0) {
        return;
    }
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    const LONG nCharacterId = pGame->GetCharacterId(static_cast<SHORT>(pEngine->GetSelectedCharacter()));
    if (nCharacterId == CGameObjectArray::INVALID_INDEX) {
        return;
    }
    CGameSprite* pSprite;
    BYTE rc;
    do {
        rc = pGame->GetObjectArray()->GetShare(nCharacterId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);
    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }
    for (CItem* pWorn : Worn(*pSprite, *pItem)) {
        // Of an unidentified one nothing is said, not even that it differs.
        if ((pWorn->m_flags & 0x1) == 0) {
            continue;
        }
        const std::vector<Line> lines = Differences(Of(*pItem), Of(*pWorn));
        CBaldurEngine::UpdateTextForceColor(pText, kHeading, "%s", ("Compared with " + Text(pWorn->GetGenericName()) + ":").c_str());
        for (const Line& line : lines) {
            const COLORREF color = line.better > 0 ? kBetter : (line.better < 0 ? kWorse : pText->m_rgbTextColor);
            CBaldurEngine::UpdateTextForceColor(pText, color, "%s", ("  " + line.text).c_str());
        }
        if (lines.empty()) {
            CBaldurEngine::UpdateText(pText, "%s", "  No difference");
        }
        CBaldurEngine::UpdateText(pText, "");
    }
    pGame->GetObjectArray()->ReleaseShare(nCharacterId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
}

void Update(CUIManager* pManager)
{
    static bool shown = false;
    const bool listed = Listed();
    if (listed == shown) {
        return;
    }
    shown = listed;
    CScreenInventory* pInventory = g_pBaldurChitin->m_pEngineInventory;
    CScreenStore* pStore = g_pBaldurChitin->m_pEngineStore;
    CBaldurEngine* pEngine = g_pBaldurChitin->GetActiveEngine();
    const auto open = [&](CUIManager& manager, DWORD nPanel) {
        CUIPanel* pPanel = pManager == &manager ? manager.GetPanel(nPanel) : NULL;
        return pPanel != NULL && pPanel->m_bActive ? pPanel : NULL;
    };
    if (pEngine == pInventory && open(pInventory->m_cUIManager, 5) != NULL) {
        pInventory->UpdateHistoryPanel(TRUE);
    } else if (pEngine == pStore) {
        CUIPanel* pPanel = open(pStore->m_cUIManager, 12);
        if (pPanel != NULL) {
            pStore->sub_6734F0(pPanel);
        }
    }
}

}

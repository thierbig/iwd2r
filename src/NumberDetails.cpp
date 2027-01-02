#include "NumberDetails.h"

#include "CBaldurChitin.h"
#include "CGameEffect.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CItem.h"
#include "CScreenCharacter.h"
#include "CSpell.h"
#include "CUIControlTextDisplay.h"
#include "CUIPanel.h"
#include "Iwd2eeSeam.h"
#include "Iwd2eeUi.h"
#include "StatParts.h"

#include <algorithm>
#include <cctype>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <utility>

namespace number_details {

namespace {

    using stat_parts::Stat;
    using From = stat_parts::Part::From;

    // Lines of the game's own text.
    constexpr DWORD kOffHand = 733;
    constexpr DWORD kMainHand = 734;
    constexpr DWORD kStrength = 1145;
    constexpr DWORD kDexterity = 1151;
    constexpr DWORD kConstitution = 1178;
    constexpr DWORD kWisdom = 1180;
    constexpr DWORD kSlashing = 11768;
    constexpr DWORD kPiercing = 11769;
    constexpr DWORD kBludgeoning = 11770;
    constexpr DWORD kMissile = 11767;
    constexpr DWORD kArmorClassModifiers = 11766;
    constexpr DWORD kArmor = 11997;
    constexpr DWORD kShield = 12006;
    constexpr DWORD kBase = 31353;
    constexpr DWORD kProficiency = 32561;
    constexpr DWORD kOthers = 33548;
    constexpr DWORD kDeflection = 33551;
    constexpr DWORD kArmorClass = 33553;
    constexpr DWORD kDamage = 39518;
    constexpr DWORD kArmorPenalty = 39816;
    constexpr DWORD kShieldPenalty = 39822;
    constexpr DWORD kDamageBonus = 40353;
    constexpr DWORD kDamagePotential = 41120;
    constexpr DWORD kUnidentified = 41121;
    constexpr DWORD kCriticalHit = 41122;
    constexpr DWORD kRanged = 41123;
    constexpr DWORD kLauncher = 41408;

    const CRuleTables& Rules() { return g_pBaldurChitin->GetObjectGame()->GetRuleTables(); }

    std::string Text(DWORD str)
    {
        if (str == 0 || str == static_cast<DWORD>(-1)) {
            return "";
        }
        CString text = CBaldurEngine::FetchString(str);
        text.TrimRight(); // "Short Sword "
        return static_cast<LPCSTR>(text);
    }

    std::string FeatName(int feat) { return Text(Rules().GetFeatName(static_cast<DWORD>(feat))); }

    std::string Signed(int n)
    {
        char text[16];
        std::snprintf(text, sizeof(text), "%+d", n);
        return text;
    }

    Part Of(std::string name, int amount) { return { std::move(name), Signed(amount), amount, amount }; }

    // amount more from name: parts of the same name become one.
    void Put(std::vector<Part>* parts, const std::string& name, int amount)
    {
        if (amount == 0) {
            return;
        }
        const auto same = std::find_if(parts->begin(), parts->end(), [&](const Part& p) { return p.name == name && p.low == p.high; });
        if (same == parts->end()) {
            parts->push_back(Of(name, amount));
            return;
        }
        *same = Of(name, same->low + amount);
        if (same->low == 0) {
            parts->erase(same);
        }
    }

    // The name of a thing by its file: the item's (only what the player may
    // know of it) or the spell's.
    std::string SourceName(CGameSprite& sprite, const CResRef& source)
    {
        if (source == "") {
            return "";
        }
        for (CItem* pItem : sprite.m_equipment.m_items) {
            if (pItem != NULL && pItem->GetResRef() == source) {
                return Text(pItem->GetGenericName());
            }
        }
        if (g_pBaldurChitin->cDimm.m_cKeyTable.FindKey(source, 1005, FALSE)) {
            CItem item(source, 1, 0, 0, 0, 0);
            item.m_flags = item.GetLoreValue() == 0 ? 1 : 0;
            return Text(item.GetGenericName());
        }
        if (g_pBaldurChitin->cDimm.m_cKeyTable.FindKey(source, 1006, FALSE)) {
            CSpell spell(source);
            return Text(spell.GetGenericName());
        }
        return "";
    }

    std::string Others() { return Text(kOthers); }

    // What IWD2EE's rules are for, by the function its effects run.
    std::string FunctionName(const std::string& function)
    {
        static const std::pair<const char*, const char*> kNames[] = {
            { "MEKENSE2", "Kensai" },
            { "MEKENSEI", "Kensai" },
            { "MESHLDF2", "Shield Focus" },
            { "MESHLDFO", "Shield Focus" },
            { "METWDEF2", "Two-Weapon Defense" },
            { "METWDEFE", "Two-Weapon Defense" },
            { "MEAMBIDE", "Two-weapon feats" },
            { "MEARMMA2", "Light Armor Mastery" },
            { "MEARMMAS", "Light Armor Mastery" },
            { "MEOP16", "Haste" },
            { "MEOP40", "Slow" },
        };
        for (const auto& [name, text] : kNames) {
            if (function == name) {
                return text;
            }
        }
        return "";
    }

    // IWD2EE's spells that do the work of something with a name, and have none
    // themselves.
    std::string HelperName(const CResRef& source)
    {
        static const struct {
            const char* start;
            const char* text;
        } kNames[] = {
            { "USDVSH", "Divine Shield" },
            { "USMOBILD", "Mobility" },
            { "USDSTAND", "Defensive Stance" },
            { "USSTFI", "Fighter" },
            { "USEXPR", "Expertise" },
            { "USPHGU", "Paladin of Helm" },
            { "USSTBS", "Bard song" },
            { "USPOTNSB", "Strange Brew" },
            { "USBARD02", "Cittern of War" },
            { "USHFBD02", "Cittern of War" },
        };
        const CString name = source.GetResRefStr();
        const std::string file = static_cast<LPCSTR>(name);
        for (const auto& known : kNames) {
            if (file.compare(0, std::string(known.start).size(), known.start) == 0) {
                return known.text;
            }
        }
        return "";
    }

    std::string PartName(CGameSprite& sprite, const stat_parts::Part& part)
    {
        std::string name;
        switch (part.from) {
        case From::Creature:
            return "Natural armor";
        case From::Feat:
            return FeatName(part.feat);
        case From::Training:
            return Text(kProficiency);
        case From::Effect:
            name = SourceName(sprite, part.source);
            if (name.empty()) {
                name = HelperName(part.source);
            }
            if (name.empty()) {
                name = FunctionName(part.function);
            }
            break;
        }
        return name.empty() ? Others() : name;
    }

    // The ledger's parts of a stat under their names; what they leave of its
    // value goes to rest. Returns the value.
    int PutStat(CGameSprite& sprite, Stat stat, const std::string& rest, std::vector<Part>* parts)
    {
        const int value = stat_parts::Value(&sprite, stat);
        std::vector<stat_parts::Part> known;
        stat_parts::Of(&sprite, stat, &known);
        int left = value;
        for (const stat_parts::Part& part : known) {
            const std::string name = PartName(sprite, part);
            Put(parts, name == Others() ? rest : name, part.amount);
            left -= part.amount;
        }
        Put(parts, rest, left);
        return value;
    }

    // Puts what the parts leave of the number under "Others".
    void Finish(Number* number)
    {
        const std::string others = Others();
        int low = number->low;
        int high = number->high;
        for (const Part& part : number->parts) {
            low -= part.low;
            high -= part.high;
        }
        if (low == high) {
            Put(&number->parts, others, low);
        } else {
            number->parts.push_back({ others, Signed(low) + " to " + Signed(high), low, high });
        }
        for (size_t i = 0; i < number->parts.size(); i++) {
            if (number->parts[i].name == others) {
                number->others = number->parts[i].high;
                std::rotate(number->parts.begin() + static_cast<ptrdiff_t>(i), number->parts.begin() + static_cast<ptrdiff_t>(i) + 1, number->parts.end());
                break;
            }
        }
    }

    // An item whose file stays in memory as long as this does.
    class Loaded {
    public:
        explicit Loaded(CItem* pItem)
            : m_pItem(pItem)
        {
            m_pItem->Demand();
        }
        ~Loaded() { m_pItem->Release(); }
        Loaded(const Loaded&) = delete;
        Loaded& operator=(const Loaded&) = delete;

    private:
        CItem* m_pItem;
    };

    // -- the record's text

    struct RecordLine {
        bool indented;
        std::string label;
        std::string value;
    };

    std::string Trimmed(const std::string& text)
    {
        const size_t first = text.find_first_not_of(" \t\n\r");
        return first == std::string::npos ? "" : text.substr(first, text.find_last_not_of(" \t\n\r") - first + 1);
    }

    std::vector<RecordLine> RecordText(CGameSprite& sprite)
    {
        std::vector<RecordLine> lines;
        CScreenCharacter* pScreen = g_pBaldurChitin->m_pEngineCharacter;
        CUIPanel* pPanel = pScreen != NULL ? pScreen->m_cUIManager.GetPanel(2) : NULL;
        CUIControlTextDisplay* pText = pPanel != NULL ? static_cast<CUIControlTextDisplay*>(pPanel->GetControl(45)) : NULL;
        CItem* pWeapon = sprite.m_equipment.m_items[sprite.m_equipment.m_selectedWeapon];
        // The record takes up the fists when there is no weapon, and can't go
        // on without an ability. This only looks.
        if (pText == NULL || g_pBaldurChitin->GetActiveEngine() == pScreen || pWeapon == NULL) {
            return lines;
        }
        const Loaded loaded(pWeapon);
        if (pWeapon->GetAbility(sprite.m_equipment.m_selectedWeaponAbility) == NULL) {
            return lines;
        }
        const BYTE page = pScreen->field_1844;
        const short top = pText->field_5A;
        pText->RemoveAll();
        pScreen->field_1844 = 1;
        pScreen->UpdateEquipmentInformation(pText, &sprite);
#ifdef IWD2R_IWD2EE
        iwd2ee::CorrectRecord(pScreen, &sprite, pText);
#endif
        std::vector<std::string> whole;
        for (POSITION pos = pText->m_plstStrings->GetHeadPosition(); pos != NULL;) {
            const POSITION at = pos;
            CDisplayString* pLine = pText->m_plstStrings->GetNext(pos);
            const std::string text = static_cast<LPCSTR>(pLine->GetString());
            if (pLine->GetBossPos() == at || whole.empty()) {
                whole.push_back(text);
            } else {
                whole.back() += " " + text;
            }
        }
        pText->RemoveAll();
        pText->field_5A = top;
        pScreen->field_1844 = page;
        for (const std::string& text : whole) {
            const size_t colon = text.find(':');
            RecordLine line;
            line.indented = !text.empty() && text[0] == ' ';
            line.label = Trimmed(text.substr(0, colon));
            line.value = colon == std::string::npos ? "" : Trimmed(text.substr(colon + 1));
            lines.push_back(line);
        }
        return lines;
    }

    // -- the weapons in hand, as the record takes them

    struct Hand {
        CItem* pItem = NULL;
        const ITEM_ABILITY* ability = NULL;
        bool left = false;
        std::shared_ptr<Loaded> loaded;
    };

    bool IsShield(CItem* pItem)
    {
        const WORD type = pItem->GetItemType();
        return type == 47 || type == 53 || type == 49 || type == 41;
    }

    std::vector<Hand> Hands(CGameSprite& sprite)
    {
        std::vector<Hand> hands;
        CGameSpriteEquipment& equipment = sprite.m_equipment;
        CItem* pMain = equipment.m_items[equipment.m_selectedWeapon];
        CItem* pLeft = equipment.m_items[sprite.sub_726800() & 0xFF];
        if (equipment.m_selectedWeapon == 42 || (pLeft != NULL && IsShield(pLeft))) {
            pLeft = NULL;
        }
        if (pMain != NULL && pMain != pLeft) {
            const auto loaded = std::make_shared<Loaded>(pMain);
            hands.push_back({ pMain, pMain->GetAbility(equipment.m_selectedWeaponAbility), false, loaded });
        }
        if (pLeft != NULL) {
            CButtonData button;
            sprite.GetQuickWeapon(static_cast<BYTE>(sprite.sub_726800() - 43), button);
            const auto loaded = std::make_shared<Loaded>(pLeft);
            hands.push_back({ pLeft, pLeft->GetAbility(button.m_abilityId.m_abilityNum), true, loaded });
        }
        hands.erase(std::remove_if(hands.begin(), hands.end(), [](const Hand& hand) { return hand.ability == NULL; }), hands.end());
        return hands;
    }

    bool Shoots(const ITEM_ABILITY& ability) { return (ability.type & 0xFF) == 2 || (ability.type & 0xFF) == 4; }

    void AttackParts(CGameSprite& sprite, const Hand& hand, int base, std::vector<Part>* parts)
    {
        CItem* pItem = hand.pItem;
        const ITEM_ABILITY& ability = *hand.ability;
        const std::string weapon = Text(pItem->GetGenericName());

        int trueBase;
        int attacks;
        int step;
        Rules().sub_546B60(&sprite, trueBase, attacks, step, FALSE);
        const bool rapid = !hand.left && sprite.m_derivedStats.m_spellStates.test(SPLSTATE_FEAT_RAPID_SHOT) && Shoots(ability);
        Put(parts, Text(kBase), base + (rapid ? 2 : 0));
        Put(parts, FeatName(CGAMESPRITE_FEAT_RAPID_SHOT), rapid ? -2 : 0);

        // The weapon, its launcher and what else helps a shot.
        int left = sprite.sub_73CC40(pItem, &ability);
        const int own = ability.thac0Bonus != SHRT_MAX ? ability.thac0Bonus : 0;
        Put(parts, weapon, own);
        left -= own;
        if (Shoots(ability)) {
            left -= PutStat(sprite, Stat::Missile, Others(), parts);
        }
        SHORT slot;
        CItem* pLauncher = sprite.GetLauncher(&ability, slot);
        Put(parts, pLauncher != NULL ? Text(pLauncher->GetGenericName()) : weapon, left);

        Put(parts, "Halfling, thrown weapon", sprite.sub_73CA20(pItem, &ability));
        Put(parts, Text(kProficiency), sprite.sub_73CF10(pItem, &ability));
        Put(parts, "Two weapons", sprite.sub_73D080(hand.left));

        // The ability score, less what Power Attack and Expertise take.
        int score = sprite.sub_73CB10(pItem, &ability);
        if (!Shoots(ability)) {
            const int power = (std::max)(0, static_cast<int>(sprite.sub_726270(CGAMESPRITE_FEAT_POWER_ATTACK)));
            const int expertise = (std::max)(0, static_cast<int>(sprite.sub_726270(CGAMESPRITE_FEAT_EXPERTISE)));
            score += power + expertise;
            const bool strength = score == Rules().GetAbilityScoreModifier(sprite.m_derivedStats.m_nSTR);
            Put(parts, Text(strength ? kStrength : kDexterity), score);
            Put(parts, FeatName(CGAMESPRITE_FEAT_POWER_ATTACK), -power);
            Put(parts, FeatName(CGAMESPRITE_FEAT_EXPERTISE), -expertise);
        } else {
            Put(parts, Text(kDexterity), score);
        }
        PutStat(sprite, hand.left ? Stat::AttackLeft : Stat::AttackRight, Others(), parts);

        Put(parts, Text(kArmorPenalty), sprite.sub_7240A0());
        if (!hand.left) { // the record's sum has none for this hand
            Put(parts, Text(kShieldPenalty), sprite.sub_724170());
        }
        Put(parts, "Daylight", sprite.sub_73C7E0());
        Put(parts, "Berserk", (sprite.m_derivedStats.m_generalState & STATE_BERSERK) != 0 ? 2 : 0);
        PutStat(sprite, Stat::Attack, Others(), parts);
    }

    // The lines under the head that starts with one of the names, up to the
    // next line that isn't indented.
    const RecordLine* Head(const std::vector<RecordLine>& lines, const std::string& name, bool weapon, std::vector<RecordLine>* under)
    {
        under->clear();
        for (size_t i = 0; i < lines.size(); i++) {
            const RecordLine& line = lines[i];
            const bool here = weapon ? line.label.compare(0, name.size() + 3, name + " - ") == 0 : line.label == name && !line.value.empty();
            if (line.indented || !here) {
                continue;
            }
            for (size_t k = i + 1; k < lines.size() && lines[k].indented; k++) {
                under->push_back(lines[k]);
            }
            return &line;
        }
        return NULL;
    }

}

bool ParseSigned(const std::string& text, int* value)
{
    size_t at = 0;
    while (at < text.size() && std::isdigit(static_cast<unsigned char>(text[at])) == 0) {
        at++;
    }
    if (at == text.size()) {
        return false;
    }
    const int n = std::atoi(text.c_str() + at);
    *value = at > 0 && text[at - 1] == '-' ? -n : n;
    return true;
}

bool ParseDice(const std::string& text, int* low, int* high)
{
    int count = 0;
    int size = 0;
    int used = 0;
    const char* p = text.c_str();
    p += *p == '+' ? 1 : 0;
    if (std::sscanf(p, "%dd%d%n", &count, &size, &used) != 2) {
        if (std::sscanf(p, "%d%n", &count, &used) != 1) {
            return false;
        }
        *low = *high = count;
        return true;
    }
    *low = count;
    *high = count * size;
    int more = 0;
    if ((p[used] == '+' || p[used] == '-') && std::sscanf(p + used, "%d", &more) == 1) {
        *low += more;
        *high += more;
    }
    return true;
}

Number ArmorClass(CGameSprite& sprite)
{
    Number number;
    number.title = Text(kArmorClass);
    number.low = number.high = sprite.GetAC();
    number.value = std::to_string(number.low);
    number.parts.push_back({ Text(kBase), "10", 10, 10 });
    PutStat(sprite, Stat::Armor, Text(kArmor), &number.parts);
    PutStat(sprite, Stat::Shield, Text(kShield), &number.parts);
    PutStat(sprite, Stat::Deflection, Text(kDeflection), &number.parts);

    const int dexterity = Rules().GetAbilityScoreModifier(sprite.m_derivedStats.m_nDEX);
    const int counted = sprite.sub_723EA0();
    Put(&number.parts, Text(kDexterity), dexterity);
    if (counted != dexterity) {
        CItem* pArmor = sprite.m_equipment.m_items[CGameSpriteEquipment::SLOT_ARMOR];
        const bool blind = (sprite.m_derivedStats.m_generalState & STATE_BLIND) != 0 && counted == 0;
        Put(&number.parts, blind || pArmor == NULL ? "Blind" : Text(pArmor->GetGenericName()) + ", dexterity bonus at most " + std::to_string(counted), counted - dexterity);
    }
    Put(&number.parts, Text(kWisdom), sprite.sub_723F60());
    PutStat(sprite, Stat::Generic, Others(), &number.parts);
    Finish(&number);

    const CDerivedStats& stats = sprite.m_derivedStats;
    Put(&number.also, Text(kBludgeoning), stats.m_nACCrushingMod);
    Put(&number.also, Text(kMissile), stats.m_nACMissileMod);
    Put(&number.also, Text(kPiercing), stats.m_nACPiercingMod);
    Put(&number.also, Text(kSlashing), stats.m_nACSlashingMod);
    if (!number.also.empty()) {
        number.alsoTitle = Text(kArmorClassModifiers);
    }
    return number;
}

Number HitPoints(CGameSprite& sprite)
{
    Number number;
    number.title = Text(17378); // "Maximum Hit Points"
    number.low = number.high = sprite.m_derivedStats.m_nMaxHitPoints;
    number.value = std::to_string(number.low);
    // The creature's own hold the constitution's bonus.
    const int constitution = sprite.m_nHPCONBonusTotalOld;
    const int levels = sprite.m_baseStats.m_maxHitPointsBase - constitution;
    number.parts.push_back({ Text(kBase), std::to_string(levels), levels, levels });
    Put(&number.parts, Text(kConstitution), constitution);
    std::vector<stat_parts::Part> known;
    stat_parts::Of(&sprite, Stat::MaxHitPoints, &known);
    for (const stat_parts::Part& part : known) {
        if (part.from == From::Effect) {
            Put(&number.parts, PartName(sprite, part), part.amount);
        }
    }
    Finish(&number);
    if (!sprite.m_derivedStats.m_spellStates[SPLSTATE_SUPPRESS_HP_INFO]) {
        const int now = sprite.m_baseStats.m_hitPoints;
        if (now != number.low) {
            number.alsoTitle = "Now";
            number.alsoValue = std::to_string(now);
            number.also.push_back(Of(now < number.low ? "Wounds" : "Over the most", now - number.low));
        }
    }
    return number;
}

std::vector<Number> Attacks(CGameSprite& sprite)
{
    std::vector<Number> numbers;
    const std::vector<RecordLine> lines = RecordText(sprite);
    for (const Hand& hand : Hands(sprite)) {
        std::vector<RecordLine> under;
        const RecordLine* pHead = Head(lines, Text(hand.left ? kOffHand : kMainHand), false, &under);
        Number number;
        if (pHead == NULL || !ParseSigned(pHead->value, &number.low)) {
            continue;
        }
        number.high = number.low;
        number.title = "Attack, " + Text(hand.pItem->GetGenericName());
        number.value = pHead->value;
        int base = 0;
        const std::string baseName = Text(kBase);
        const auto own = std::find_if(under.begin(), under.end(), [&](const RecordLine& line) { return line.label == baseName; });
        if (own != under.end()) {
            ParseSigned(own->value, &base);
        }
        AttackParts(sprite, hand, base, &number.parts);
        Finish(&number);
        if (pHead->value.find('/') != std::string::npos) {
            number.note = "The parts are those of the first attack.";
        }
        numbers.push_back(number);
    }
    return numbers;
}

std::vector<Number> Damages(CGameSprite& sprite)
{
    std::vector<Number> numbers;
    const std::vector<RecordLine> lines = RecordText(sprite);
    for (const Hand& hand : Hands(sprite)) {
        std::vector<RecordLine> under;
        const bool thrown = (hand.ability->type & 0xFF) == 2;
        const RecordLine* pHead = Head(lines, Text(hand.left ? kOffHand : (thrown ? kRanged : kMainHand)), true, &under);
        if (pHead == NULL) {
            continue;
        }
        const std::string weapon = Text(hand.pItem->GetGenericName());
        Number number;
        number.title = Text(kDamage) + ", " + weapon;
        bool total = false;
        for (const RecordLine& line : under) {
            if (line.label == Text(kUnidentified)) {
                number.note = line.label;
            } else if (line.label == Text(kDamagePotential)) {
                number.value = line.value;
                number.low = number.high = std::atoi(line.value.c_str());
                const size_t dash = line.value.find('-', 1);
                if (dash != std::string::npos) {
                    number.high = std::atoi(line.value.c_str() + dash + 1);
                }
                total = true;
            } else if (line.label == Text(kCriticalHit)) {
                continue;
            } else if (line.label == Text(kProficiency)) {
                PutStat(sprite, hand.left ? Stat::DamageLeft : Stat::DamageRight, Others(), &number.parts);
            } else {
                Part part;
                part.value = line.value;
                const bool dice = ParseDice(line.value, &part.low, &part.high);
                part.name = line.label;
                if (line.label == Text(kDamage)) {
                    part.name = weapon;
                    // IWD2EE writes the bonus to every hit behind the dice.
                    part.value = line.value.substr(0, line.value.find_first_of(" ,"));
                } else if (line.label == Text(kLauncher)) {
                    SHORT slot;
                    CItem* pLauncher = sprite.GetLauncher(hand.ability, slot);
                    part.name = pLauncher != NULL ? Text(pLauncher->GetGenericName()) : line.label;
                } else if (dice && line.value.find('%') != std::string::npos) {
                    part.low = 0; // it may not happen
                }
                number.parts.push_back(part);
            }
        }
        std::vector<Part> every;
        const int bonus = PutStat(sprite, Stat::Damage, Others(), &every);
#ifdef IWD2R_IWD2EE
        // Its record has the bonus in the sum.
        const bool beside = !total;
        if (total) {
            number.parts.insert(number.parts.end(), every.begin(), every.end());
        }
#else
        const bool beside = total;
#endif
        if (beside && !every.empty()) {
            number.alsoTitle = Text(kDamageBonus);
            number.alsoValue = Signed(bonus);
            number.also = every;
        }
        if (total) {
            int low = 0;
            int high = 0;
            for (const Part& part : number.parts) {
                low += part.low;
                high += part.high;
            }
            if (number.low == 1 && low < 1) { // the least a hit does
                number.parts.push_back({ "A hit does at least 1", "", 1 - low, (std::max)(0, 1 - high) });
            }
            Finish(&number);
        }
        numbers.push_back(number);
    }
    return numbers;
}

}

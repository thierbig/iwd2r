// The arithmetic of IWD2EE's interface features (ieex/ui_*.cpp), free of
// engine types so that it is tested without game data.
#ifndef IWD2R_IEEX_UI_LOGIC_H_
#define IWD2R_IEEX_UI_LOGIC_H_

#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdint>
#include <string>
#include <vector>

namespace iwd2ee {
namespace ui {

    // A key of icewind2.ini's [Program Options]: "off", "0", "no" or "false"
    // turn the feature off, anything else leaves it on.
    inline bool ParseSwitch(std::string value)
    {
        std::transform(value.begin(), value.end(), value.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
        return value != "off" && value != "0" && value != "no" && value != "false";
    }

    // GUICG 17 has two rows of six. Spell Revisions needs one more.
    struct ClericRow {
        static constexpr unsigned kFirst = 12;
        static constexpr unsigned kColumns = 6;

        static unsigned Count(unsigned nKnown, bool bDomain)
        {
            return bDomain || nKnown <= kFirst ? 0 : (std::min)(nKnown - kFirst, kColumns);
        }
    };

    // A bard's or sorcerer's exchange of known spells at a level-up.
    struct ExchangeRule {
        static constexpr int kMostLevels = 50;
        bool bOn = false;
        int nBehind = 0; // the spells are those of this many levels ago
        int gains[kMostLevels + 1] = {}; // how many each class level gives

        int Gained(int nLevel, int nTaken) const
        {
            int nSum = 0;
            for (int n = (std::max)(1, nLevel - nTaken + 1); bOn && nLevel > nBehind && n <= (std::min)(nLevel, static_cast<int>(kMostLevels)); n++) {
                nSum += gains[n];
            }
            return nSum;
        }
        // The class level whose spell levels are open; a bard has none at 1.
        int LevelsBack(int nLevel, bool bBard) const
        {
            const int nBack = nLevel - nBehind;
            return bBard && nLevel == 7 && nBack <= 1 ? 2 : nBack;
        }
    };

    // The skill points of nLevels levels with nEach more for each (or fewer,
    // down to one a level, a human's two), on top of the nSaved ones.
    inline int SkillPoints(int nPoints, int nEach, int nLevels, int nSaved, bool bHuman)
    {
        return (std::max)(nPoints + nEach * nLevels, nSaved + nLevels * (bHuman ? 2 : 1));
    }

    // How the ability scores of a new character come about, as IWD2EE's
    // installer wrote it (IEex_WEIDU.LUA; the rules are IEex's,
    // IEex_Key_State.lua:628-810 and 1317-1484).
    struct AbilityRules {
        enum Way {
            kOriginal = 0,
            kAssign = 1, // roll, then choose which score gets which number
            kAdjust = 2, // roll, then move points
            kBuy = 3, // points, and a high score costs more of them
        };
        int nWay = kOriginal;
        int nDice = 4;
        int nSides = 6;
        int nIgnored = 1; // the lowest dice
        int nLeastTotal = 60; // of the six without the race; 0: any
        int nLeastBest = 14; // of the best one; 0: any
        int nPoints = 0;
        std::vector<int> costs; // of the step to 1, 2, ...

        int Cost(int nScore) const
        {
            return costs.empty() ? 1 : costs[static_cast<size_t>((std::min)((std::max)(nScore, 1), static_cast<int>(costs.size())) - 1)];
        }
    };

    class AbilityScores {
    public:
        static constexpr int kCount = 6;
        static constexpr int kMost = 40;
        // Rules no roll can meet end here, where IEex never stops rolling.
        static constexpr int kMostRolls = 100000;
        struct Roll {
            int scores[kCount] = {}; // with the race's; 0: not chosen yet
            std::vector<int> open; // the numbers to give out, without the race's, lowest first
            int nPoints = 0;

            bool Any() const { return scores[0] > 0 || !open.empty(); }
        };

        AbilityRules rules;
        int bonus[kCount] = {}; // the race's
        Roll now;
        Roll stored;

        // Another race or class: nothing is rolled or stored.
        void Forget()
        {
            now = Roll();
            stored = Roll();
            now.nPoints = rules.nPoints;
            m_bStoredIsNow = false;
        }
        // random(n): 1 to n, all alike.
        template <class Random>
        void Reroll(Random random)
        {
            bool bGood = false;
            for (int nTry = 0; !bGood && nTry < kMostRolls; nTry++) {
                int nTotal = 0;
                int nBest = 0;
                for (int& nScore : now.scores) {
                    std::vector<int> dice(static_cast<size_t>((std::max)(rules.nDice, 0)));
                    for (int& nDie : dice) {
                        nDie = random(rules.nSides);
                    }
                    std::sort(dice.begin(), dice.end());
                    nScore = 0;
                    for (size_t i = static_cast<size_t>((std::max)(rules.nIgnored, 0)); i < dice.size(); i++) {
                        nScore += dice[i];
                    }
                    nTotal += nScore;
                    nBest = (std::max)(nBest, nScore);
                }
                bGood = nTotal >= rules.nLeastTotal && nBest >= rules.nLeastBest;
            }
            for (int i = 0; i < kCount; i++) {
                now.scores[i] = Limit(now.scores[i] + bonus[i]);
            }
            now.open.clear();
            now.nPoints = 0;
            m_bStoredIsNow = false;
        }
        void Store()
        {
            stored = now;
            m_bStoredIsNow = true;
        }
        void Recall()
        {
            if (stored.Any()) {
                now = stored;
                m_bStoredIsNow = true;
            }
        }
        void TakeBack(int nScore)
        {
            if (now.scores[nScore] > 0 && now.open.size() < static_cast<size_t>(kCount)) {
                now.open.push_back(now.scores[nScore] - bonus[nScore]);
                std::sort(now.open.begin(), now.open.end());
                now.scores[nScore] = 0;
                Changed();
            }
        }
        void TakeAllBack()
        {
            for (int i = 0; i < kCount; i++) {
                TakeBack(i);
            }
        }
        // The highest number left. IEex keeps no lower limit here, and a
        // deep gnome's 3 for Charisma becomes 255.
        void Give(int nScore)
        {
            if (now.scores[nScore] == 0 && !now.open.empty()) {
                now.scores[nScore] = Limit(now.open.back() + bonus[nScore]);
                now.open.pop_back();
                Changed();
            }
        }
        // Points moved by the engine or bought.
        void Set(const int (&scores)[kCount], int nPoints)
        {
            std::copy(scores, scores + kCount, now.scores);
            now.nPoints = nPoints;
            Changed();
        }
        int Next() const { return now.open.empty() ? 0 : now.open.back(); }

        int Total() const { return TotalOf(now); }
        int StoredTotal() const { return stored.Any() ? TotalOf(stored) : 0; }

    private:
        static int Limit(int nScore) { return (std::min)((std::max)(nScore, 1), static_cast<int>(kMost)); }
        int TotalOf(const Roll& roll) const
        {
            int nTotal = roll.nPoints;
            for (int i = 0; i < kCount; i++) {
                nTotal += roll.scores[i] == 0 ? bonus[i] : roll.scores[i];
            }
            for (int nOpen : roll.open) {
                nTotal += nOpen;
            }
            return nTotal;
        }
        // The stored roll is the one on the screen until the next one is
        // made: what is moved in the one moves in the other.
        void Changed()
        {
            if (m_bStoredIsNow) {
                stored = now;
            }
        }
        bool m_bStoredIsNow = false;
    };

    // sText with every sToken in it replaced.
    inline std::string FillToken(std::string sText, const std::string& sToken, const std::string& sValue)
    {
        for (size_t n = sText.find(sToken); n != std::string::npos; n = sText.find(sToken, n + sValue.size())) {
            sText.replace(n, sToken.size(), sValue);
        }
        return sText;
    }

    // The keys that Keymap.ini names, besides A to Z and 0 to 9: one
    // character of a US keyboard, or IWD2EE's names for the arrows and the
    // keypad.
    struct NamedKey {
        int key;
        const char* name;
    };
    inline const NamedKey* KeyNames(int* count)
    {
        static const NamedKey kNames[] = {
            { 0xBA, ";" },
            { 0xBB, "=" },
            { 0xBC, "," },
            { 0xBD, "-" },
            { 0xBE, "." },
            { 0xBF, "/" },
            { 0xC0, "`" },
            { 0xDB, "[" },
            { 0xDC, "\\" },
            { 0xDD, "]" },
            { 0xDE, "'" },
            { 0x25, "Left" },
            { 0x26, "Up" },
            { 0x27, "Right" },
            { 0x28, "Down" },
            { 0x60, "Keypad 0" },
            { 0x61, "Keypad 1" },
            { 0x62, "Keypad 2" },
            { 0x63, "Keypad 3" },
            { 0x64, "Keypad 4" },
            { 0x65, "Keypad 5" },
            { 0x66, "Keypad 6" },
            { 0x67, "Keypad 7" },
            { 0x68, "Keypad 8" },
            { 0x69, "Keypad 9" },
        };
        *count = static_cast<int>(sizeof(kNames) / sizeof(kNames[0]));
        return kNames;
    }

    // A virtual key, 0 for none, with or without Ctrl.
    struct Key {
        int code = 0;
        bool ctrl = false;

        bool operator==(const Key& other) const { return code == other.code && ctrl == other.ctrl; }
        bool operator!=(const Key& other) const { return !(*this == other); }
    };

    // The virtual key of a name; 0 for none and for a name of no key.
    inline int ParseKeyName(const std::string& name)
    {
        if (name.size() == 1 && std::isalnum(static_cast<unsigned char>(name[0])) != 0) {
            return std::toupper(static_cast<unsigned char>(name[0]));
        }
        int count;
        const NamedKey* names = KeyNames(&count);
        const NamedKey* found = std::find_if(names, names + count, [&](const NamedKey& n) { return name == n.name; });
        return found != names + count ? found->key : 0;
    }

    inline std::string KeyName(int code)
    {
        if ((code >= 'A' && code <= 'Z') || (code >= '0' && code <= '9')) {
            return std::string(1, static_cast<char>(code));
        }
        int count;
        const NamedKey* names = KeyNames(&count);
        const NamedKey* found = std::find_if(names, names + count, [&](const NamedKey& n) { return code == n.key; });
        return found != names + count ? found->name : "";
    }

    // A value of Keymap.ini, and how it is written.
    inline Key ParseKey(const std::string& value)
    {
        Key key;
        const std::string start = value.substr(0, 5);
        key.ctrl = start == "CTRL-" || start == "ctrl-" || start == "Ctrl-";
        key.code = ParseKeyName(key.ctrl ? value.substr(5) : value);
        key.ctrl = key.ctrl && key.code != 0;
        return key;
    }
    inline std::string WriteKey(const Key& key)
    {
        return key.code == 0 ? "" : (key.ctrl ? "CTRL-" : "") + KeyName(key.code);
    }

    // The keys IWD2EE adds, [IEex] of Keymap.ini, in its order.
    enum CustomKey {
        kKeyQuickloot,
        kKeyUp,
        kKeyUp2,
        kKeyLeft,
        kKeyLeft2,
        kKeyDown,
        kKeyDown2,
        kKeyRight,
        kKeyRight2,
        kKeyTopLeft,
        kKeyTopLeft2,
        kKeyBottomLeft,
        kKeyBottomLeft2,
        kKeyBottomRight,
        kKeyBottomRight2,
        kKeyTopRight,
        kKeyTopRight2,
        kKeyRecordBuffs,
        kKeyEraseBuffs,
        kKeyCastBuffs,
        kCustomKeys
    };

    // What a key does: of two with the same key the last one (IWD2EE keeps
    // one per key). -1 for nothing.
    inline int FindCustomKey(const Key* keys, const Key& pressed)
    {
        for (int i = kCustomKeys - 1; i >= 0; i--) {
            if (pressed.code != 0 && keys[i] == pressed) {
                return i;
            }
        }
        return -1;
    }

    // The way the view goes: -1, 0 or 1 to the right and down.
    struct ScrollWay {
        int x = 0;
        int y = 0;

        // One more key is held. The four straight ones combine, of two
        // opposite ones the later counts; a diagonal key stands for itself.
        void Hold(int customKey)
        {
            switch (customKey) {
            case kKeyUp:
            case kKeyUp2:
                y = -1;
                break;
            case kKeyDown:
            case kKeyDown2:
                y = 1;
                break;
            case kKeyLeft:
            case kKeyLeft2:
                x = -1;
                break;
            case kKeyRight:
            case kKeyRight2:
                x = 1;
                break;
            case kKeyTopLeft:
            case kKeyTopLeft2:
                *this = { -1, -1 };
                break;
            case kKeyBottomLeft:
            case kKeyBottomLeft2:
                *this = { -1, 1 };
                break;
            case kKeyBottomRight:
            case kKeyBottomRight2:
                *this = { 1, 1 };
                break;
            case kKeyTopRight:
            case kKeyTopRight2:
                *this = { 1, -1 };
                break;
            default:
                break;
            }
        }
    };

    // The scripts of IWD2EE name the script that ends the cut scene under way
    // with a line of Lua, `ex_current_cutscene_skip_target = 'NAME'`; '' for
    // none. False for any other line.
    inline bool ParseSkipScript(const std::string& lua, std::string* script)
    {
        const std::string start = "ex_current_cutscene_skip_target = '";
        const std::size_t end = lua.size() - 1;
        if (lua.size() <= start.size() || lua.compare(0, start.size(), start) != 0 || lua.find('\'', start.size()) != end
            || end - start.size() > 8) {
            return false;
        }
        *script = lua.substr(start.size(), end - start.size());
        return true;
    }

    // How far a pile is from the looter on the ground, which the camera shows
    // at 4:3 (IEex_Gui_State.lua, IEex_GetGroundPilesAroundActor).
    inline int GroundDistance(int dx, int dy)
    {
        const double y = 4.0 * dy / 3.0;
        return static_cast<int>(std::floor(std::sqrt(static_cast<double>(dx) * dx + y * y)));
    }

    // The first item a strip of `slots` slots shows: never past the last page
    // that is still full, never below 0.
    inline int ClampFirst(int first, int count, int slots)
    {
        return (std::max)(0, (std::min)(first, count - slots));
    }

    // How many levels a level-up takes. A click on a class: one level, or one
    // more when that class was the chosen one, up to the levels the experience
    // is enough for.
    struct LevelChoice {
        int cls = 0;
        int levels = 0;

        void Click(int clicked, int available)
        {
            levels = clicked == cls ? levels + 1 : 1;
            cls = clicked;
            levels = (std::max)(1, (std::min)(levels, available));
        }
        void Reset()
        {
            cls = 0;
            levels = 0;
        }
        // The levels taken of `available`; all of them while nothing is
        // chosen, as the engine does.
        int Take(int available) const
        {
            return cls == 0 || available <= 0 ? available : (std::min)((std::max)(1, levels), available);
        }
    };

    // The orders the action indicators tell apart (ACTION.IDS).
    enum Order {
        kOrderPickPocket = 25,
        kOrderProtect = 27,
        kOrderRemoveTraps = 28,
        kOrderMove = 23,
        kOrderSmallWait = 83,
        kOrderFace = 84,
        kOrderLeaveArea = 91,
        kOrderLeaveAreaName = 93,
        kOrderUseContainer = 112,
        kOrderTalk = 139,
        kOrderOpenDoor = 142,
        kOrderPickLock = 145,
        kOrderBashDoor = 148,
    };
    inline bool IsMove(int order) { return order == kOrderMove || order == kOrderFace; }
    inline bool IsCast(int order)
    {
        return order == 31 || order == 95 || order == 113 || order == 114 || order == 191 || order == 192;
    }
    inline bool IsItemUse(int order) { return order == 34 || order == 97; }
    inline bool IsAttack(int order) { return order == 3 || order == 94 || order == 98 || order == 105 || order == 134; }
    // The picture in B3INDCUR of an order that always has the same; -1: none.
    inline int OrderPicture(int order)
    {
        switch (order) {
        case kOrderPickPocket:
            return 41;
        case kOrderRemoveTraps:
            return 39;
        case kOrderLeaveArea:
            return 35;
        case kOrderUseContainer:
            return 3;
        case kOrderTalk:
            return 19;
        case kOrderPickLock:
            return 25;
        case kOrderBashDoor:
            return 13;
        default:
            return -1;
        }
    }

    // The spell file of a number of SPELL.IDS; empty for none.
    inline std::string SpellFile(int id)
    {
        static const char* const kKinds[] = { "SPPR", "SPWI", "SPIN", "SPCL" };
        if (id < 1000 || id >= 5000) {
            return {};
        }
        const std::string number = std::to_string(1000 + id % 1000);
        return kKinds[id / 1000 - 1] + number.substr(1);
    }

    // An order lasts a moment longer on the screen than in the character, and
    // a move shows after a moment only: many orders begin with one, or are
    // given up for a tick and taken up again. T: what is shown of an order.
    template <class T>
    class OrderMemory {
    public:
        // Whether the order of this tick shows; if not, what Last says does.
        bool Shows(int order)
        {
            m_waits = false;
            if (IsMove(order)) {
                m_waits = m_moved < kTicks;
                m_moved += m_waits ? 1 : 0;
            } else if (order != 0) {
                m_moved = 0;
            }
            return order != 0 && !m_waits;
        }
        const T* Last() const
        {
            const auto it = std::find_if(m_last, m_last + kTicks, [](const Entry& e) { return e.valid; });
            return it != m_last + kTicks ? &it->shown : nullptr;
        }
        // At the tick's end: what is on the screen now. fresh: Shows was true.
        void Keep(const T& shown, bool fresh)
        {
            const bool valid = fresh || (m_waits && Last() != nullptr);
            m_last[1] = m_last[0];
            m_last[0] = { valid, valid ? shown : T() };
        }

    private:
        static constexpr int kTicks = 2;
        struct Entry {
            bool valid = false;
            T shown {};
        };
        Entry m_last[kTicks];
        int m_moved = 0;
        bool m_waits = false;
    };

    // A picture whose pixels are 0x00RRGGBB with alpha (0 to 255) in the top
    // byte.
    struct Picture {
        int width = 0;
        int height = 0;
        std::vector<std::uint32_t> pixels;
    };

    // It as large as fits into width x height, each pixel the average of what
    // it covers.
    inline Picture Fit(const Picture& from, int width, int height)
    {
        Picture to;
        if (from.width <= 0 || from.height <= 0 || width <= 0 || height <= 0) {
            return to;
        }
        const bool wide = from.width * height >= from.height * width;
        to.width = wide ? width : (std::max)(1, from.width * height / from.height);
        to.height = wide ? (std::max)(1, from.height * width / from.width) : height;
        to.pixels.resize(static_cast<std::size_t>(to.width) * static_cast<std::size_t>(to.height));
        const double sx = static_cast<double>(from.width) / to.width;
        const double sy = static_cast<double>(from.height) / to.height;
        for (int y = 0; y < to.height; y++) {
            for (int x = 0; x < to.width; x++) {
                double sum[4] = {}; // red, green and blue by alpha; alpha
                double area = 0;
                for (int v = static_cast<int>(y * sy); v < from.height && v < (y + 1) * sy; v++) {
                    for (int u = static_cast<int>(x * sx); u < from.width && u < (x + 1) * sx; u++) {
                        const double part = ((std::min)(v + 1.0, (y + 1) * sy) - (std::max)(static_cast<double>(v), y * sy))
                            * ((std::min)(u + 1.0, (x + 1) * sx) - (std::max)(static_cast<double>(u), x * sx));
                        const std::uint32_t p = from.pixels[static_cast<std::size_t>(v) * static_cast<std::size_t>(from.width) + static_cast<std::size_t>(u)];
                        const double alpha = part * (p >> 24);
                        sum[0] += alpha * (p >> 16 & 0xFF);
                        sum[1] += alpha * (p >> 8 & 0xFF);
                        sum[2] += alpha * (p & 0xFF);
                        sum[3] += alpha;
                        area += part;
                    }
                }
                std::uint32_t pixel = 0;
                if (sum[3] > 0) {
                    pixel = static_cast<std::uint32_t>(std::lround(sum[3] / area)) << 24;
                    for (int i = 0; i < 3; i++) {
                        pixel |= static_cast<std::uint32_t>(std::lround(sum[i] / sum[3])) << (16 - 8 * i);
                    }
                }
                to.pixels[static_cast<std::size_t>(y) * static_cast<std::size_t>(to.width) + static_cast<std::size_t>(x)] = pixel;
            }
        }
        return to;
    }

    // over laid on under.
    inline std::uint32_t Over(std::uint32_t under, std::uint32_t over)
    {
        const std::uint32_t alpha = over >> 24;
        std::uint32_t out = 0;
        for (int shift = 0; shift <= 16; shift += 8) {
            const std::uint32_t mixed = (over >> shift & 0xFF) * alpha + (under >> shift & 0xFF) * (255 - alpha);
            out |= (mixed + 127) / 255 << shift;
        }
        return out;
    }

} // namespace ui
} // namespace iwd2ee

#endif // IWD2R_IEEX_UI_LOGIC_H_

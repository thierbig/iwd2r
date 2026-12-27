// The arithmetic of IWD2EE's interface features (ieex/ui_*.cpp), free of
// engine types so that it is tested without game data.
#ifndef IWD2R_IEEX_UI_LOGIC_H_
#define IWD2R_IEEX_UI_LOGIC_H_

#include <algorithm>
#include <cctype>
#include <cmath>
#include <string>

namespace iwd2ee {
namespace ui {

    // A key of icewind2.ini's [Program Options]: "off", "0", "no" or "false"
    // turn the feature off, anything else leaves it on.
    inline bool ParseSwitch(std::string value)
    {
        std::transform(value.begin(), value.end(), value.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
        return value != "off" && value != "0" && value != "no" && value != "false";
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

} // namespace ui
} // namespace iwd2ee

#endif // IWD2R_IEEX_UI_LOGIC_H_

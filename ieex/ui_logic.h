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

    // The virtual key of a name of Keymap.ini that is one character of a US
    // keyboard; 0, no key, for anything else.
    inline int ParseKey(const std::string& name)
    {
        if (name.size() != 1) {
            return 0;
        }
        const unsigned char c = static_cast<unsigned char>(name[0]);
        if (std::isalnum(c)) {
            return std::toupper(c);
        }
        static const char kSigns[] = ";=,-./`[\\]'";
        static const int kKeys[] = { 0xBA, 0xBB, 0xBC, 0xBD, 0xBE, 0xBF, 0xC0, 0xDB, 0xDC, 0xDD, 0xDE };
        const std::size_t at = std::string(kSigns).find(static_cast<char>(c));
        return at == std::string::npos ? 0 : kKeys[at];
    }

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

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

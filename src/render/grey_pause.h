// Grey When Paused in the world's drawing (platform/grey_pause.h): whether it
// is paused, and which pixels are those of the circles on the ground.
#ifndef IWD2R_RENDER_GREY_PAUSE_H_
#define IWD2R_RENDER_GREY_PAUSE_H_

#include "compat/win_types.h"
#include "platform/grey_pause.h"

#include <cstdint>
#include <memory>
#include <vector>

class CVidMode;

namespace render::grey_pause {

// Whether the next picture of the area wants it: the world then goes to its own
// surface (render/world_zoom.h).
bool Wanted();
// The area's drawing on this thread begins; paused, when the player has paused.
void Begin(bool paused);
// It is done, in this surface. Null while the world has its colours.
std::shared_ptr<const platform::grey_pause::Scene> End(const uint32_t* world, int width, int height, int pitch);

// Lives around the drawing of a circle, which is in rect of the back surface.
class Circle {
public:
    Circle(CVidMode& vidMode, const RECT& rect);
    ~Circle();
    Circle(const Circle&) = delete;
    Circle& operator=(const Circle&) = delete;

private:
    CVidMode& m_vidMode;
    RECT m_rect = {};
    std::vector<uint32_t> m_before; // empty for nothing to do
};

}

#endif

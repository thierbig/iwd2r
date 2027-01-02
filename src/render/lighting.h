// Dynamic light (Program Options/Lighting=hd, off by default): finds
// what gives light in the world's picture while the engine draws it. The
// fires that stand in the area are known by their animations, also those just
// beside the view, and the lamps that are only painted by their places; a
// spell, a projectile or an explosion shines as brightly and in the colour it
// is drawn in (noted by render/smooth_creatures). Walls and closed doors stop
// the light, as the area's search map and wall polygons have them.
// platform/lighting.h has the arithmetic.
//
// The lit world is drawn on a surface of its own, as with the camera zoom
// (render/world_zoom.h), at zoom 1 too: so the presenter has it without the
// panels, the texts and the pointer. The game's state is only read.
#ifndef IWD2R_RENDER_LIGHTING_H_
#define IWD2R_RENDER_LIGHTING_H_

#include "compat/win_types.h"
#include "platform/creature_pack.h"
#include "platform/lighting.h"

#include <memory>
#include <vector>

class CGameArea;
class CGameStatic;

namespace render::lighting {

// Whether a lit picture of the world is being drawn on this thread.
bool Drawing();

// The world's drawing begins.
void Begin();
// It is done: its lights, in the pixels of the surface, where the world's
// point (left, top) is at (atX, atY).
std::shared_ptr<const platform::lighting::Scene> End(CGameArea& area, int left, int top, int atX, int atY);

// Lives around a static object's drawing: notes a fire, and that the cells
// drawn meanwhile are no spell.
class Static {
public:
    explicit Static(const CGameStatic& object);
    ~Static();
    Static(const Static&) = delete;
    Static& operator=(const Static&) = delete;
};

// The tint of someone at a point of the world whom infravision shows: the grey
// it gives them, but where a fire lights them what they have without it, as the
// light gives back the colours that the night took.
COLORREF InfravisionTint(const POINT& at, COLORREF grey, COLORREF tint, COLORREF global);

// An effect is copied to the surface: the arguments of
// smooth_creatures::Capture.
void Effect(const std::vector<platform::creature_pack::Cell>& cells, SIZE size, int x, int y, int nRefPointX, int nRefPointY, DWORD dwFlags);

}

#endif

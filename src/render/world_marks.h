// The marks iwd2r puts over the world: Health Bars (platform/health_bars.h)
// and Spell Area (render/spell_area.h).
// While the engine draws the area, those it draws are noted; when it is done
// they are handed to the presenter with the picture (platform/world_marks.h),
// which needs the world on a surface of its own, as with the camera zoom
// (render/world_zoom.h). Only what the engine shows gets a mark: nobody who is
// invisible or in the fog. The game's state is only read.
#ifndef IWD2R_RENDER_WORLD_MARKS_H_
#define IWD2R_RENDER_WORLD_MARKS_H_

#include "compat/win_types.h"
#include "platform/world_marks.h"

#include <memory>

class CGameArea;
class CGameSprite;
class CInfGame;

namespace render::world_marks {

// Whether one of the options that need this is on, and not hidden by the
// classic look.
bool Wanted();

// Whether the player plays: no conversation, no scene, no other screen.
bool Plays(const CInfGame& game);

// The area's drawing on this thread begins.
void Begin(CGameArea& area);
// It is done: the marks, where the world's point (left, top) is at (atX, atY)
// of the surface. Null for none.
std::shared_ptr<const platform::world_marks::Scene> End(int left, int top, int atX, int atY);

// CGameSprite::Render draws this creature at pos, its picture from size and
// reference (CGameAnimation::CalculateFxRect) at the height posZ.
void Creature(CGameSprite& sprite, const POINT& pos, LONG posZ, const POINT& reference);

}

#endif

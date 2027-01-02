// Creature Outline in the world's drawing (platform/creature_outline.h): the
// shape of each creature, from the cells it is put together of and without its
// shadow, where the engine shows it. Walls in front take their part of it, and
// so does a creature that is drawn over it later. render/world_marks hands the
// shapes on.
#ifndef IWD2R_RENDER_CREATURE_OUTLINE_H_
#define IWD2R_RENDER_CREATURE_OUTLINE_H_

#include "compat/win_types.h"
#include "platform/creature_pack.h"
#include "platform/world_marks.h"

#include <cstdint>
#include <functional>
#include <vector>

class CGameSprite;

namespace render::creature_outline {

// The area's drawing on this thread begins.
void Begin();
// It is done: the outlines and who stands where, in the surface's pixels.
void End(platform::world_marks::Scene* scene);

// Lives around the drawing of a creature's own picture, without its spells and
// its blood. own is false for its images, and for one who fades into the fog.
class Body {
public:
    explicit Body(CGameSprite& sprite, bool own = true);
    ~Body();
    Body(const Body&) = delete;
    Body& operator=(const Body&) = delete;
};

// Whether the cells that are put together now are of such a picture.
bool Wanted();

// They were copied to the surface (width x height): cells, which may be taken,
// as seen from place; rect is the part of the surface place stands for, before
// and after its pixels around the copy.
// between, if not empty, gives its finer pixels at a factor where it is shown
// between two poses (platform/limb_motion.h), or null.
using Between = std::function<const platform::creature_pack::Paints*(int factor)>;
void Take(std::vector<platform::creature_pack::Cell>& cells, const platform::creature_pack::Place& place, const RECT& rect, int width, int height,
    const std::vector<uint32_t>& before, const std::vector<uint32_t>& after, const Between& between = {});

}

#endif

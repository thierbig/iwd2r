// Spell Area (platform/spell_area.h): while the player aims a spell or an item,
// the ground it will cover and the creatures inside. The projectile it would
// fire is made and never fired: its own fields and class say how far it
// reaches, and the area is asked who is there with the calls the projectile
// makes when it bursts. Where that can't tell, nothing is shown: barrages,
// what bounces or wanders, the bursts that take one creature only. Nobody is
// counted out for a level or hit points the player doesn't know. The game's
// state is only read.
#ifndef IWD2R_RENDER_SPELL_AREA_H_
#define IWD2R_RENDER_SPELL_AREA_H_

#include "compat/win_types.h"
#include "platform/world_marks.h"

class CGameArea;
class CGameSprite;
class CScreenWorld;

namespace render::spell_area {

// Each tick of the world's asynchronous thread, also while it is paused.
void Update(CScreenWorld& world);

// Main thread, for render/world_marks: whether there is something to draw;
// the area; the ring at a creature's feet, for one that is inside.
bool Aims();
void AddArea(CGameArea& area, platform::world_marks::Scene* scene);
void AddCreature(CGameSprite& sprite, const POINT& pos, platform::world_marks::Scene* scene);

}

#endif

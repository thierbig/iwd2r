// Spell Area (Program Options/Spell Area, off by default; Ctrl+Shift+K): while
// a spell or an item is aimed, the ground it will cover and who stands in it.
// This is the option and how the game's projectiles fly and spread, in the
// whole numbers they use; src/render/spell_area finds out which projectile it
// is and asks the game who is inside, platform/world_marks draws.
#pragma once

#include "compat/win_types.h"
#include "platform/smooth_line.h"

#include <array>
#include <functional>
#include <string>
#include <vector>

namespace platform::spell_area {

// on, 1, off or 0; false, and off, for anything else.
bool ParseOption(const std::string& text, bool* on);
// Any thread.
void SetOn(bool on);
bool Toggle(); // the new state
bool On();

// Places are the world's. Its ground is seen from above at an angle: what is 4
// across is 3 down.

// Where a projectile leaves someone at pos who looks in this direction (0 to
// 15, from south over west), with an ellipse of these radii at the feet
// (CProjectile::GetSourcePosition).
POINT Launch(POINT pos, int direction, int ellipseX, int ellipseY);

// Where one that leaves from stops, as soon as it is less than a step from its
// target (CProjectileSingleTarget::UpdateBasedOnTargetPoint, and the AIUpdate
// of those that burst).
POINT Landing(POINT from, POINT target, int speed);

// The corners of a cone: the two at from, then the two at its end
// (CProjectile850DDC::Fire). All at from for a target that is there.
std::array<POINT, 4> Cone(POINT from, POINT target, int halfAtStart, int width, int length);

// The places from which a bolt strikes on its way from from to end: every other
// tick (CProjectileLightningBolt::AIUpdate). It ends where passes says no: of
// the place, and whether the bolt has come into another search square.
std::vector<POINT> Bolt(POINT from, POINT end, int speed, const std::function<bool(POINT place, bool entered)>& passes);

// The edge of what is no further than radius from centre; closed.
std::vector<smooth_line::Point> Ring(smooth_line::Point centre, double radius);
// The same around places in a row, in one line.
std::vector<smooth_line::Point> Chain(const std::vector<POINT>& places, double radius);

// Whether CProjectile::DecodeProjectile makes this type without doing more: not
// for those it doesn't know, those that talk or need more than a caster, and
// the barrages.
bool CanProbe(int missile);
// What a spell or an item does to whom it reaches: the opcode and its amount.
struct Effect {
    int opcode;
    int amount;
};
// Whether it helps them: it heals, hastes, hides, frees or strengthens, and
// does none of what hurts.
bool Helps(const std::vector<Effect>& effects);

// What the one who is inside gets.
enum class Mark {
    Inside,
    Warning, // a friend, and it will hurt
};
Mark MarkOf(bool friendly, bool harmful);

}

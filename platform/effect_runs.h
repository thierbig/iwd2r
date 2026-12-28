#pragma once

#include <string>

namespace platform::effect_runs {

// The runs of a creature's effect list inside one call of
// CGameSprite::ProcessEffectList (0x72DE60). An effect that adds another one
// while the game's clock stands asks for one more run, and effects that keep
// adding each other ask for ever: the game hangs. Real content stays far below
// the limit (the most seen is 4).
inline constexpr int kMaxRuns = 50;

// An added effect asked for one more run.
void Asked(unsigned opcode);

// Says on stderr, once per creature, that its effect list was stopped at
// kMaxRuns and which opcodes asked last. Returns whether it said so.
bool ReportStopped(long id, const std::string& name);

// The line ReportStopped writes.
std::string StoppedLine(long id, const std::string& name);

}

#pragma once

#include <string>

namespace platform::effect_runs {

// The runs of a creature's effect list inside one call of
// CGameSprite::ProcessEffectList (0x72DE60). An effect that adds another one
// while the game's clock stands asks for one more run, and effects that keep
// adding each other ask for ever: the game hangs. So a call ends after
// kMaxRuns. Fifty runs take most of a tenth of a second, and a dead party
// member's list is called every tick, so as long as the clock has not moved the
// creature's later calls end after kMaxRunsAgain.
inline constexpr int kMaxRuns = 50;
inline constexpr int kMaxRunsAgain = 5;

// An added effect asked for one more run.
void Asked(unsigned opcode);

// The most runs of a call for this creature at this game time.
int Limit(long id, unsigned long gameTime);

// The creature's call was ended by its limit. The first time for each creature
// a line on stderr says so, with the opcodes that asked last; returns whether
// it did.
bool Stopped(long id, unsigned long gameTime, const std::string& name);

// That line.
std::string StoppedLine(long id, const std::string& name);

}

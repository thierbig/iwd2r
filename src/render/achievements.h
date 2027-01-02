// Achievements, the engine's side (platform/achievements.h): it looks at the
// game and changes nothing. All on the thread of the screens' async update.
#ifndef IWD2R_RENDER_ACHIEVEMENTS_H_
#define IWD2R_RENDER_ACHIEVEMENTS_H_

class CScreenWorld;

namespace render::achievements {

// Each tick of the world screen. The note waits while a scene or a
// conversation is on.
void Update(const CScreenWorld& world);
// Each tick of the start screen, where the game's end leads to.
void UpdateStart();

// A chapter begins; what it means is looked at in the next Update.
void ChapterBegins(int nChapter);
void GameFinished();

// From here on nothing is earned until iwd2r is closed.
void Cheated();
// The same for a cheat key that changes the game.
void CheatKey(int nKey);

}

#endif

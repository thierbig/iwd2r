// iwd2r: the first area's music waits for the talk a new game begins with. The
// original's list for the docks of Targos starts with four minutes of silence,
// which the shorter pauses take away (musicSetLongestPause); without this the
// song would play over the first conversation.
#ifndef IWD2R_OPENING_MUSIC_H_
#define IWD2R_OPENING_MUSIC_H_

#include <atomic>

namespace iwd2r::opening_music {

// The waiting itself, a step for each update of the area the party is in.
class Wait {
public:
    // talking: a conversation or a cut scene is on. True while the music waits:
    // until the talk has been over for a moment, or until nobody has said
    // anything for a while. fighting ends it at once, and so does another area.
    bool Step(const void* area, bool talking, bool fighting);

private:
    const void* m_area = nullptr;
    int m_quiet = 0; // updates since the last talk, or since the start
    bool m_talked = false;
};

extern std::atomic<bool> g_waits;

// False but for the start of a new game.
inline bool Waits() { return g_waits; }

// Program Options/Short Music Pauses: without it the list's own silence is there.
void SetOn(bool on);
// A new game begins.
void NewGame();
// CGameArea::AIUpdate, while Waits() and the area's song has not started.
// inWorld: the world screen is up. The time of another one, the chapter's with
// its narrator, doesn't count.
bool Step(const void* area, bool inWorld, int mode, bool fighting);
// True once each time the world screen came up while the music waits: what
// played before it, the chapter screen's music, stops.
bool StopsOld();

}

#endif

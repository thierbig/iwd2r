// Quick Saves in the engine (platform/quick_saves.h): a quick save goes into a
// folder of its own and takes the original's name when it is complete.
#ifndef QUICKSAVES_H_
#define QUICKSAVES_H_

namespace quick_saves {

// Around the game's own save, on its thread. Begin is false when the option is
// off: then the original's way is taken, and End does nothing.
bool Begin();
void End();

}

#endif

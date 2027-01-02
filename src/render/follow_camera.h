// Follow Camera in the world screen (platform/follow_camera.h).
#ifndef IWD2R_RENDER_FOLLOW_CAMERA_H_
#define IWD2R_RENDER_FOLLOW_CAMERA_H_

class CScreenWorld;

namespace render::follow_camera {

// The player drags the view or scrolls it with keys of their own (ieex). The
// engine's own scrolling is seen by Update. Any thread.
void ByHand();

// Each tick of the world screen, after its keys, on the thread that reads
// them. Rests in a fight, a conversation, a scene and while the game is paused.
void Update(const CScreenWorld& world);

}

#endif

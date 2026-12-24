// Smooth creatures: hands platform/sprite_layer each creature as
// CInfinity::FXBltFrom copies it onto the back buffer (an iwd2r option,
// Program Options/Smooth Creatures; with it off a Capture does nothing).
#ifndef IWD2R_RENDER_SMOOTH_CREATURES_H_
#define IWD2R_RENDER_SMOOTH_CREATURES_H_

#include <vector>

#include "compat/win_types.h"
#include "platform/ddraw_shim.h"

namespace render::smooth_creatures {

// The world view starts a new frame.
void BeginFrame();

// Lives around one FXBltToBack: reads the destination before it and, in the
// destructor, after it.
class Capture {
public:
    // The blit's position: size at (x, y) less the reference point (mirrored
    // with flags 0x10 and 0x20, as FXBltToBack does), clipped to clip.
    // pSurfaces is the video mode's surface list, read only with the option on.
    Capture(IDirectDrawSurface** pSurfaces, SIZE size, int x, int y, int nRefPointX, int nRefPointY, const RECT& clip, DWORD dwFlags);
    ~Capture();
    Capture(const Capture&) = delete;
    Capture& operator=(const Capture&) = delete;

private:
    bool Read(std::vector<DWORD>* pixels);

    IDirectDrawSurface* m_pBack = nullptr;
    RECT m_rect {};
    int m_width = 0;
    int m_height = 0;
    std::vector<DWORD> m_before;
};

}

#endif

// Smooth creatures: hands platform/sprite_layer each creature as
// CInfinity::FXBltFrom copies it onto the back buffer (an iwd2r option,
// Program Options/Smooth Creatures; with it off a Capture does nothing).
#ifndef IWD2R_RENDER_SMOOTH_CREATURES_H_
#define IWD2R_RENDER_SMOOTH_CREATURES_H_

#include <vector>

#include "compat/win_types.h"
#include "platform/creature_pack.h"
#include "platform/ddraw_shim.h"
#include "platform/limb_motion.h"
#include "render/creature_cells.h"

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
    bool Read(std::vector<uint32_t>* pixels);

    IDirectDrawSurface* m_pBack = nullptr;
    RECT m_rect {};
    int m_width = 0;
    int m_height = 0;
    void Finish(); // the destructor's work
    platform::creature_pack::Place Seen() const;
    // The creature between two poses, at a factor; null when it stands.
    const platform::creature_pack::Paints* Between(int factor) const;
    bool Paint(const std::vector<uint32_t>& before, std::vector<uint32_t>* after);
    bool PaintGlow(const std::vector<uint32_t>& before, const std::vector<uint32_t>& after);
    void Write(const std::vector<uint32_t>& pixels);

    std::vector<uint32_t> m_before;
    // The creature's cells from the pack, when every one was found there;
    // else it is smoothed from its own pixels.
    std::vector<platform::creature_pack::Cell> m_cells;
    // The same cells for render/creature_outline.h; empty when it wants none.
    std::vector<platform::creature_pack::Cell> m_shape;
    bool m_noted = false;
    // With smooth limbs, when one of them is on its way: as many as cells.
    std::vector<platform::limb_motion::Moving> m_moving;
    double m_progress = 1;
    // An effect: blended with the ground by brightness, or not in the pack and
    // see-through; or no cell at all but dots.
    bool m_glow = false;
    bool m_soft = false;
    // The FX rectangle's corner on the back buffer, and its size.
    int m_left = 0;
    int m_top = 0;
    SIZE m_size {};
    bool m_mirrorX = false;
    bool m_mirrorY = false;
};

}

#endif

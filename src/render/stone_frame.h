// The stone round the 800x600 screens, at the sizes the original did not have. The original's mosaics
// (STON10L/R/T/B) are one frame for 1024x768; repeated over a wide screen they
// show its corners and edges again and again. Here they are cut into one frame
// along the edges of the whole screen, a rim round the UI, and the dark slate
// of the journal's page (GUIJRNL) between the two.
// Where the UI is as high as the screen, only the rim is left of the frame,
// and the slate beside it goes to black towards the screen's edge.
#ifndef IWD2R_RENDER_STONE_FRAME_H_
#define IWD2R_RENDER_STONE_FRAME_H_

#include "compat/win_types.h"

#include <cstdint>
#include <vector>

namespace render::stone_frame {

struct Picture {
    int width = 0;
    int height = 0;
    std::vector<uint32_t> pixels; // XRGB8888
};

struct Art {
    Picture left; // 112x768
    Picture right; // 112x768
    Picture top; // 800x84
    Picture bottom; // 800x84
    Picture slate;
};

// The frame for a screen of width x height whose UI is at ui. times is how many
// times larger than the original's the pictures of art are, and all the sizes.
Picture Compose(const Art& art, int width, int height, const RECT& ui, int times = 1);

// Reads the five mosaics, once. Only where the calling thread may demand
// resources.
void Load();

// Draws the part rClip of the frame of the current layout. False, drawing nothing, when
// the mosaics are not those of the original or not read yet.
bool Draw(int nSurface, const RECT& rClip);

}

#endif

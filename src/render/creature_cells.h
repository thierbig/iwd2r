// The two hooks of a creature pack in the engine's own drawing (part of
// render/smooth_creatures; apart from it so that CVidCell.cpp, which uses the
// min and max macros, needs no standard headers).
#ifndef IWD2R_RENDER_CREATURE_CELLS_H_
#define IWD2R_RENDER_CREATURE_CELLS_H_

#include "compat/win_types.h"
#include <cstdint>

class CVidCell;

namespace render::smooth_creatures {

// With a creature pack: CInfinity::FXPrep starts a creature, CVidCell::Render
// notes each cell drawn into it before the frame is released (its centre at
// (x, y), rgbPalette the realized palette), and the Capture ends it. Nothing
// happens without a pack.
void StartCreature();
// Whose cells are noted while one lives, for smooth limbs.
class Subject {
public:
    explicit Subject(int id);
    ~Subject();
    Subject(const Subject&) = delete;
    Subject& operator=(const Subject&) = delete;
};
// What is put together is not a creature but a see-through fill of this colour
// (0xRRGGBB, CVidPoly's 0x10).
void NoteTint(uint32_t rgb);
void NoteCell(CVidCell& cell, int x, int y, DWORD dwFlags, int nTransVal, const DWORD* rgbPalette);

}

#endif

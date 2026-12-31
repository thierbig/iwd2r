// The HD pack's chapter screens (platform/backdrop.h, an iwd2r option): puts
// the pack's picture where the chapter screen's panels draw their mosaics.
#ifndef IWD2R_RENDER_CHAPTER_ART_H_
#define IWD2R_RENDER_CHAPTER_ART_H_

#include "compat/win_types.h"

class CUIPanel;

namespace render::chapter_art {

// After a panel drew its mosaic over rDirty (screen coordinates). Does
// nothing without a pack or on another screen.
void Draw(CUIPanel* pPanel, const RECT& rDirty);

// The narrator's voice begins, for the pack's film.
void VoiceStarts();

// The chapter screen is left.
void Hide();

}

#endif

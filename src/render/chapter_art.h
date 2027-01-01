// The HD pack's chapter screens (platform/backdrop.h, an iwd2r option): puts
// the pack's picture where the chapter screen's panels draw their mosaics.
#ifndef IWD2R_RENDER_CHAPTER_ART_H_
#define IWD2R_RENDER_CHAPTER_ART_H_

#include "compat/win_types.h"

class CUIManager;
class CUIPanel;

namespace render::chapter_art {

// After a panel drew its mosaic over rDirty (screen coordinates). Does
// nothing without a pack or on another screen.
void Draw(CUIPanel* pPanel, const RECT& rDirty);

// The narrator's voice begins, for the pack's film.
void VoiceStarts();

// Before the chapter screen draws: the whole of it is drawn into both of the
// screen's buffers again when one of them missed a change. It would stay so,
// and the pack's film flicker (backdrop::TakeUneven).
void KeepEven(CUIManager& rManager);

// The chapter screen is left.
void Hide();

}

#endif

// Our own start screen (platform/main_menu.h, Program Options/Main Menu, an
// iwd2r option): draws it where CScreenConnection's main panel and the stone
// borders draw their mosaics, and moves the buttons to the stone panel's place.
#ifndef IWD2R_RENDER_MAIN_MENU_H_
#define IWD2R_RENDER_MAIN_MENU_H_

#include "compat/win_types.h"

class CUIManager;
class CUIPanel;

namespace render::main_menu {

// The start screen opens.
void Opened();
// It is left.
void Closed();

// Before it draws: follows the classic look and the window.
void Update(CUIManager& manager);
// Whether ours is the one that is drawn.
bool Drawn();
// Whether it is, and this is one of its panels (not a window over them).
bool Draws(const CUIPanel& panel);
// The panel's picture in rDirty (screen coordinates). False when the panel
// draws its own.
bool Draw(const CUIPanel& panel, const RECT& rDirty);

}

#endif

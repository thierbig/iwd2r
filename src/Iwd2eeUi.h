#ifndef IWD2EEUI_H_
#define IWD2EEUI_H_

// IWD2EE's interface features (docs/iwd2ee.md), native C++ in ieex/ui_*.cpp.
// The engine calls them through the seams of Iwd2eeSeam.h.

#ifdef IWD2R_IWD2EE

#include "Iwd2eeSeam.h"

class CScreenWorld;

namespace iwd2ee {

// Once at start-up: the features' keys in icewind2.ini. strQuickloot is the
// text of the button in the install's own dialog.tlk, -1 when it has none.
void ReadUiOptions(STRREF strQuickloot);

// Quickloot: a strip above the toolbar with what lies on the ground.

// The world screen's panels are new (a game starts or is loaded).
void OnWorldPanelsMade(CScreenWorld* pWorld);
// The player is about to hide or show the toolbar's parts.
void OnWorldPanelsChange(CScreenWorld* pWorld);
// Every tick of the game thread, and before the panels are drawn.
void OnWorldScreenTick(CScreenWorld* pWorld);
void OnWorldScreenDraw(CScreenWorld* pWorld);
// The pile whose item the mouse is on in the strip, or INVALID_INDEX.
LONG QuicklootPile();

} // namespace iwd2ee

#endif // IWD2R_IWD2EE

#endif // IWD2EEUI_H_

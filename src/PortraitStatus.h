// Portrait Status (an iwd2r option, off by default): while the mouse rests on a
// portrait, a card beside it lists what is active on the character and how long
// it lasts. The original has the icons there, and says what they mean only on
// the character record, without the time. Spells without an icon are counted
// behind the icons ("+2").
#ifndef PORTRAITSTATUS_H_
#define PORTRAITSTATUS_H_

#include "compat/mfc.h"

class CGameSprite;
class CUIManager;

namespace portrait_status {

// A turn of the shown screen's interface. The AI thread's.
void Update(CUIManager* pManager);

// The icons of a portrait have been drawn, the next one's place is pt.
void DrawMore(CGameSprite* pSprite, const CPoint& pt, const CRect& rClip, BOOL bDoubleSize);

}

#endif /* PORTRAITSTATUS_H_ */

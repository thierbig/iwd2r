// The portrait of the creature that speaks, in the dialogue panel (an iwd2r
// option for mods: every creature file has room for two portraits, and the
// original shows none but the party's). Nothing is drawn, and the panel is
// the original's, when the creature names no picture or the game has no file
// of that name, as it is for every creature of the unmodded game.
#ifndef IWD2R_RENDER_SPEAKER_PORTRAIT_H_
#define IWD2R_RENDER_SPEAKER_PORTRAIT_H_

#include "compat/win_types.h"

class CGameSprite;
class CUIPanel;

namespace render::speaker_portrait {

// Whose line comes next; NULL for nobody's.
void Show(CGameSprite* pSpeaker);

// A panel drew its mosaic over rDirty: on the dialogue panel the portrait
// comes back there.
void Draw(CUIPanel* pPanel, const RECT& rDirty);

}

#endif

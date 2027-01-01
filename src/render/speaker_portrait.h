// The portrait of the creature that speaks, in the dialogue panel. Every
// creature file has room for two portraits, which a mod can fill in; the
// original shows none but the party's. Else the HD pack's picture of that
// creature is shown (platform/portraits.h). Nothing is drawn, and the panel is
// the original's, when there is neither, as in the unmodded game without a
// pack.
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

// The world screen's bottom panels while the area is drawn. At a size whose
// panels are narrower than the screen the area goes on beside them, so it is
// drawn behind them too (iwd2r::BesidePanels). The panels draw themselves only
// when something in them changes: a Cover keeps their pixels, with the tags of
// their text, and puts them back when the area is done.
#ifndef IWD2R_RENDER_PANEL_COVER_H_
#define IWD2R_RENDER_PANEL_COVER_H_

#include "compat/win_types.h"

#include <cstdint>
#include <vector>

class CVidMode;

namespace render::panel_cover {

class Cover {
public:
    Cover(CVidMode* pVidMode, int nSurface);
    ~Cover();
    Cover(const Cover&) = delete;
    Cover& operator=(const Cover&) = delete;

private:
    CVidMode* m_pVidMode;
    int m_nSurface;
    RECT m_cover = {};
    RECT m_panels = {};
    std::vector<uint8_t> m_kept;
};

}

#endif

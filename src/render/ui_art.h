// The HD pack's interface art (platform/ui_pack.h, an iwd2r option): after the
// engine drew a mosaic or a BAM frame into its back buffer, puts the pack's
// picture of it into the finer frame beside it (platform/ui_layer.h). Whatever
// is drawn asks for it by its resource, so there is no list of screens. The
// back buffer is only read.
//
// Not in an area: the creatures and maps have packs of their own. A piece keeps
// the game's art when the pack has none, when a mod's file of the same name
// holds another picture, and when the engine blends it in a way the layer does
// not have. IWD2R_UI_ART_DEBUG=1 says which, once each.
#ifndef IWD2R_RENDER_UI_ART_H_
#define IWD2R_RENDER_UI_ART_H_

#include "compat/win_types.h"
#include "platform/ui_layer.h"
#include "platform/ui_pack.h"

#include <cstdint>
#include <memory>
#include <vector>

class CVidCell;
class CVidMosaic;

namespace render::ui_art {

// CVidMosaic::Render drew the part rMosaic of a mosaic whose corner is at
// (x, y), inside rClip. The mosaic's resource is demanded.
void Drawn(CVidMosaic& mosaic, INT nSurface, INT x, INT y, const RECT& rMosaic, const RECT& rClip, DWORD dwFlags);

// The pack's picture of a whole mosaic, demanded by the caller, at
// platform::ui_layer::kFine times its size (XRGB); empty when a part is missing.
std::vector<uint32_t> Whole(CVidMosaic& mosaic);

// A picture of width x height at (x, y) that is no resource's was drawn inside
// rClip: pixels has it at kFine times the size (XRGB; empty for none), light
// is what the engine made of the 256 levels of each channel.
void Composed(const std::vector<uint32_t>& pixels, int width, int height, int x, int y, const RECT& rClip, const DWORD* light);

// Lives round the drawing of a cell's current frame, its reference point at
// (x, y) of nSurface, or of the pixels at pSurface, a part of the back buffer
// or of the surface for the small pictures.
class Cell {
public:
    Cell(CVidCell& cell, INT nSurface, INT x, INT y, const RECT& rClip, DWORD dwFlags, INT nTransVal);
    Cell(CVidCell& cell, const void* pSurface, LONG lPitch, INT x, INT y, const RECT* pClip, DWORD dwFlags, INT nTransVal);
    ~Cell();
    Cell(const Cell&) = delete;
    Cell& operator=(const Cell&) = delete;

private:
    struct Noted;
    void Note(CVidCell& cell, INT nSurface, INT x, INT y, const RECT& rClip, DWORD dwFlags, INT nTransVal, const RECT* pLocked = NULL);
    std::unique_ptr<Noted> m_noted;
};

// Lives round the drawing of the pointer and what it carries, on whatever
// surface that is: a plane of its own, over everything.
class Pointer {
public:
    Pointer();
    ~Pointer();
    Pointer(const Pointer&) = delete;
    Pointer& operator=(const Pointer&) = delete;
};

// While it lives the pieces go to a layer of another picture than the frame's.
class Elsewhere {
public:
    explicit Elsewhere(platform::ui_layer::Layer& layer);
    ~Elsewhere();
    Elsewhere(const Elsewhere&) = delete;
    Elsewhere& operator=(const Elsewhere&) = delete;
};

// Tooltips, the spells of the book and the fog of the map are put together on
// a surface of their own first (CVidInf::FXPrep, FXBltToBack). It is empty now,
// or holds the back buffer from pt on; and its part rSrc was drawn at pt. The
// scalable text (render/text_capture.h) follows from here too.
void FxPrepared(const RECT& rFx, const POINT& pt, const RECT& rClip, DWORD dwFlags);
void FxDrawn(const RECT& rSrc, const POINT& pt, DWORD dwFlags);

// A panel that is off, all of it just drawn in rClip, gets half as dark, the
// finer art, portraits and text with it. False without a pack: then the engine
// blackens every other pixel, which shows as a net over finer art.
// bOurs: a panel whose picture is ours without a pack too (render/main_menu.h).
bool Shade(const RECT& rClip, bool bOurs = false);

// Whether interface is being drawn that a pack has art for.
bool Usable();

// What this thread draws from here on is no interface of the pack's, until
// false: the caller sees to the finer frame itself.
void Aside(bool on);

// The area is drawn from here to there, everywhere but over the panels.
void AreaBegins(const RECT& rPanels);
void AreaEnds();

}

#endif

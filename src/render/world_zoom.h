// The camera zoom (Program Options/Zoom, on by default): the mouse wheel over
// the world makes it larger or smaller, 0.5 to 1.5 at World Scale 2.
//
// Only the visible area is zoomed. While it is, its CInfinity describes what
// is seen: rViewPort is the size of the world in view, from (0, 0), and the
// view position its top left corner. Everything that draws goes on as it is;
// what compares with the pointer asks for the view on the screen
// (CInfinity::GetScreenView) and what the game's rules read asks for the view
// as it would be without the zoom (CInfinity::GetPlainView), so the world does
// not depend on the zoom. At zoom 1, or with Zoom=off, all of them are the
// members themselves and the original's path is the one that runs.
//
// The area is drawn into a surface of its own (Frame), not the back buffer.
// The arithmetic is in render/zoom_camera.h.
#ifndef IWD2R_RENDER_WORLD_ZOOM_H_
#define IWD2R_RENDER_WORLD_ZOOM_H_

#include "compat/win_types.h"
#include "mfc.h"
#include "platform/frame_times.h"
#include "render/world_lines.h"

#include <string>
#include <vector>

struct IDirectDrawSurface;
class CBaldurEngine;
class CGameArea;
class CGameObject;
class CInfinity;
class CVidMode;

namespace render::world_zoom {

// Program Options/Zoom, Zoom Min, Zoom Max and Zoom Start. A text that is not one of the
// allowed values gives the default, and error names it.
struct Option {
    bool on = true;
    double least = 0.5;
    double most = 1.5;
    double start = 1;
    std::string error;
};
Option ParseOption(const std::string& on, const std::string& least, const std::string& most, const std::string& start = "1");

// Whether the HD pack's finer art is used at World Scale 1 too: the game
// starts nearer then, so that it shows (a 1920x1080 screen).
bool FineAtOne(int worldScale, int width, bool hdPack);

// The option and its limits (main.cpp). least is at most 1, most at least 1;
// start is the zoom until the wheel is turned, held between them.
void SetRange(bool on, double least, double most, double start = 1);

// Whether a view without zoom takes the averages of the finer art
// (platform::sprites::Direct): World Scale 1, one world pixel a screen pixel.
void SetDirectAtOne(bool direct);

// How many tile surfaces the widest view of the area takes, at least nLeast:
// half as many again as it shows, as CVidMode::word_8BA320 has it.
int TileSurfaces(int nLeast);

// A wheel turn. False when it is not over the world: the engine's own handling
// goes on.
bool OnWheel(CBaldurEngine& engine, bool in, LONG ticks);

bool Zoomed(const CInfinity& infinity);
double Zoom(const CInfinity& infinity);

// See CInfinity::GetScreenView, GetPlainView and GetClearView.
CRect ScreenView(const CInfinity& infinity);
CRect PlainView(const CInfinity& infinity, bool drawn);
CRect ClearView(const CInfinity& infinity);
// rScreen, a rectangle of the screen, as the world it shows, from (0, 0).
CRect Shown(const CInfinity& infinity, const CRect& rScreen);

// The view asked for by SetViewPort, as rViewPort has it.
CRect Resized(const CInfinity& infinity, const CRect& rScreen);
// A view set up anew: it is not zoomed.
void Forget(const CInfinity& infinity);

// The world under a screen point; held inside the view for Nearest.
CPoint WorldAt(const CInfinity& infinity, const CPoint& ptScreen);
CPoint NearestWorldAt(const CInfinity& infinity, const CPoint& ptScreen);

// Where the view is seen from that is at ptPlain without the zoom.
CPoint SeenAt(const CInfinity& infinity, const CPoint& ptPlain);

// Whether a scroll under way may have ended elsewhere: the zoom has changed
// in this run, and none is left.
bool Astray(const CInfinity& infinity);

// A storm fills the view as it would be without the zoom; these are the clips
// that repeat it over what is seen from rClip on.
std::vector<CRect> WeatherViews(const CInfinity& infinity, const CRect& rClip);

// The area without its zoom for as long as this is alive (a save's picture).
class Plain {
public:
    explicit Plain(CInfinity* pInfinity);
    ~Plain();
    Plain(const Plain&) = delete;
    Plain& operator=(const Plain&) = delete;

private:
    CInfinity* m_pInfinity = nullptr;
    double m_zoom = 1;
};

// The text over heads keeps its size. In a zoomed world's drawing TextWaits
// takes it down for later and says so; it is drawn again over the finished
// picture, through a view of the frame (TextView) that PlaceText moves so that
// ptWorld lands where the zoom shows it.
bool TextWaits(const CGameObject& text);
CInfinity* TextView(CInfinity& infinity);
void PlaceText(CInfinity& view, const CPoint& ptWorld);

// One drawing of the visible area on the main thread: moves the zoom on, gives
// a zoomed area its surface, and hands the picture on when it is done.
class Frame {
public:
    Frame(CGameArea* pArea, CVidMode* pVidMode);
    ~Frame();
    Frame(const Frame&) = delete;
    Frame& operator=(const Frame&) = delete;

private:
    void DrawTexts();

    platform::frame_times::Scope m_timed { platform::frame_times::Part::World };
    CGameArea* m_pArea;
    CVidMode* m_pVidMode;
    IDirectDrawSurface* m_pBack = nullptr;
    bool m_bLit = false; // with Lighting=hd
    bool m_bGrey = false;
    bool m_bMarked = false; // with render/world_marks.h
    render::world_lines::Scope m_lines;
};

}

#endif

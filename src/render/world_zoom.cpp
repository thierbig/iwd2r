#define NOMINMAX
#include "render/smooth_motion.h"
#include "render/world_zoom.h"

#include <algorithm>
#include <atomic>
#include <cctype>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <mutex>
#include <vector>

#include "CBaldurChitin.h"
#include "CBaldurEngine.h"
#include "CGameArea.h"
#include "CGameObject.h"
#include "CGameObjectArray.h"
#include "CGameSave.h"
#include "CInfGame.h"
#include "CInfinity.h"
#include "CScreenWorld.h"
#include "CUIPanel.h"
#include "CVidInf.h"
#include "CVidMode.h"
#include "CVideo.h"
#include "ScreenLayout.h"
#include "platform/classic_look.h"
#include "platform/ddraw_shim.h"
#include "platform/present.h"
#include "platform/sprite_layer.h"
#include "platform/world_view.h"
#include "render/grey_pause.h"
#include "render/lighting.h"
#include "render/text_capture.h"
#include "render/world_marks.h"
#include "render/zoom_camera.h"

namespace render::world_zoom {

namespace camera = zoom_camera;

namespace {

    constexpr double kExact = 10000; // CInfinity::m_ptCurrentPosExact's unit

    struct Point {
        double x = 0;
        double y = 0;
    };

    // Where the running ease began.
    struct Ease {
        bool on = false;
        double from = 1;
        double to = 1;
        Point plain; // at from
        Point point; // the frame pixel, in the view, that stays where it is
        DWORD start = 0;
    };

    // The wheel's last turn, for the next frame to take up.
    struct Turn {
        bool on = false;
        Point point;
    };

    struct State {
        bool on = false;
        double least = 1;
        double most = 1;

        double wanted = 1; // what the player set, kept from area to area
        Turn turn;

        const CInfinity* pInfinity = nullptr; // the visible area's, at zoom 1 too
        double zoom = 1;
        CRect frame; // its view on the screen
        Point plain; // the plain position, unrounded and unclamped
        CPoint last; // m_ptCurrentPosExact as the zoom left it
        CPoint lastDest; // m_ptScrollDest too
        CPoint drawn; // the plain position of the last picture
        Ease ease;

        bool cut = false; // a cutscene is easing it back to 1
        bool held = false; // and its scroll waits for that
        CPoint heldDest;
    };

    State g;
    // Taken after CInfinity::m_currentPosCritSect where both are.
    std::recursive_mutex g_lock;
    // The one CInfinity that is zoomed now: anything else is left alone.
    std::atomic<const CInfinity*> g_zoomed { nullptr };

    // Whether the option is on, and whether some area was zoomed in this run.
    // Everything the engine asks looks at these and at g_zoomed first: without
    // a zoom it takes no lock.
    std::atomic<bool> g_on { false };
    std::atomic<bool> g_used { false };
    bool g_directAtOne = false; // the main thread's alone

    using Lock = std::lock_guard<std::recursive_mutex>;

    bool InCutScene()
    {
        return g_pBaldurChitin->GetObjectGame()->GetGameSave()->m_cutScene != FALSE;
    }

    camera::Axis AxisX(const CInfinity& infinity)
    {
        return { static_cast<double>(g.frame.Width()), CVideo::SCREENWIDTH / 2.0 - g.frame.left, static_cast<double>(infinity.nAreaX), true };
    }

    camera::Axis AxisY(const CInfinity& infinity)
    {
        return { static_cast<double>(CRect(iwd2r::AbovePanels(g.frame)).Height()), CVideo::SCREENHEIGHT / 2.0 - g.frame.top, static_cast<double>(infinity.nAreaY), false };
    }

    // The view as rViewPort has it: a world pixel cut by an edge counts.
    CRect ViewAt(const CRect& frame, double zoom)
    {
        if (zoom == 1) {
            return frame;
        }
        return CRect(0, 0, static_cast<int>(std::ceil(frame.Width() / zoom - 1e-6)) + 1, static_cast<int>(std::ceil(frame.Height() / zoom - 1e-6)) + 1);
    }

    // Whether exact was set since the zoom left it at last. The same whole
    // pixel set again (SetViewPort does) is no move.
    bool Moved(LONG exact, LONG last)
    {
        const LONG unit = static_cast<LONG>(kExact);
        return exact != last && !(exact % unit == 0 && exact / unit == static_cast<LONG>(std::floor(last / kExact)));
    }

    Point PlainNow(const CInfinity& infinity)
    {
        Point plain = g.plain;
        if (Moved(infinity.m_ptCurrentPosExact.x, g.last.x)) {
            plain.x = camera::Plain(AxisX(infinity), infinity.m_ptCurrentPosExact.x / kExact, g.zoom);
        }
        if (Moved(infinity.m_ptCurrentPosExact.y, g.last.y)) {
            plain.y = camera::Plain(AxisY(infinity), infinity.m_ptCurrentPosExact.y / kExact, g.zoom);
        }
        return plain;
    }

    CPoint Kept(const CInfinity& infinity, const Point& plain)
    {
        return CPoint(camera::KeepPlain(AxisX(infinity), plain.x), camera::KeepPlain(AxisY(infinity), plain.y));
    }

    // How far the corner of a view centred on a point moves from one zoom to
    // another, as the engine halves its views.
    int Shift(double view, double from, double to)
    {
        return camera::Shown(view, from) / 2 - camera::Shown(view, to) / 2;
    }

    CPoint Shifted(const CInfinity& infinity, const CPoint& pt, double from, double to)
    {
        return CPoint(pt.x + Shift(AxisX(infinity).view, from, to), pt.y + Shift(AxisY(infinity).view, from, to));
    }

    bool HasScroll(const CInfinity& infinity)
    {
        return infinity.m_ptScrollDest.x != -1 || infinity.m_ptScrollDest.y != -1;
    }

    // Gives the view its zoom and its plain position.
    void Apply(CInfinity& infinity, double zoom, const Point& plain)
    {
        const double from = g.zoom;
        CPoint exact;
        if (zoom == 1) {
            const CPoint at = Kept(infinity, plain);
            exact = CPoint(at.x * static_cast<LONG>(kExact), at.y * static_cast<LONG>(kExact));
        } else {
            exact.x = std::lround(camera::KeepSeen(AxisX(infinity), camera::Seen(AxisX(infinity), plain.x, zoom), zoom) * kExact);
            exact.y = std::lround(camera::KeepSeen(AxisY(infinity), camera::Seen(AxisY(infinity), plain.y, zoom), zoom) * kExact);
        }
        g.zoom = zoom;
        g.plain = plain;
        const CRect view = ViewAt(g.frame, zoom);
        if (infinity.rViewPort != view) {
            infinity.rViewPort = view;
            infinity.m_bResizedViewPort = TRUE;
        }
        infinity.m_ptCurrentPosExact = exact;
        infinity.nNewX = static_cast<INT>(std::floor(exact.x / kExact));
        infinity.nNewY = static_cast<INT>(std::floor(exact.y / kExact));
        infinity.m_updateListenPosition = TRUE;
        if (HasScroll(infinity) && !g.cut) {
            infinity.m_ptScrollDest = Shifted(infinity, infinity.m_ptScrollDest, from, zoom);
        }
        g.last = exact;
        g_used = true;
        g_zoomed = zoom == 1 ? nullptr : &infinity;
    }

    // What a cutscene does to the view it means for zoom 1: while the zoom
    // eases back its scroll waits, and a jump ends the ease.
    void CutScene(CInfinity& infinity)
    {
        const bool in = g.zoom != 1 && InCutScene();
        if (in) {
            if (HasScroll(infinity)) {
                const bool before = !g.cut && infinity.m_ptScrollDest == g.lastDest;
                g.heldDest = before ? Shifted(infinity, infinity.m_ptScrollDest, g.zoom, 1) : infinity.m_ptScrollDest;
                g.held = true;
                infinity.m_ptScrollDest = CPoint(-1, -1);
            }
            g.cut = true;
            if (Moved(infinity.m_ptCurrentPosExact.x, g.last.x) || Moved(infinity.m_ptCurrentPosExact.y, g.last.y)) {
                g.ease.on = false;
                Apply(infinity, 1, { infinity.m_ptCurrentPosExact.x / kExact, infinity.m_ptCurrentPosExact.y / kExact });
            }
        }
        if (g.cut && (!in || g.zoom == 1)) {
            g.cut = false;
            if (g.held) {
                infinity.m_ptScrollDest = Shifted(infinity, g.heldDest, 1, g.zoom);
                g.held = false;
            }
        }
    }

    // pInfinity if its area is still in the game: one that was left may have
    // been deleted since.
    CInfinity* Living(const CInfinity* pInfinity)
    {
        for (CGameArea* const pArea : g_pBaldurChitin->GetObjectGame()->m_gameAreas) {
            if (pArea != nullptr && pArea->GetInfinity() == pInfinity) {
                return pArea->GetInfinity();
            }
        }
        return nullptr;
    }

    // The next frame's view.
    void Step(CInfinity& infinity)
    {
        const Lock lock(g_lock);
        if (g.pInfinity == &infinity && g.zoom == 1 && !g.turn.on && (g.wanted == 1 || InCutScene())) {
            return;
        }
        bool fresh = false;
        if (g.pInfinity != &infinity) {
            // Another area came into view: it starts at the zoom the last one had.
            if (CInfinity* const left = g.zoom != 1 ? Living(g.pInfinity) : nullptr) {
                g.cut = false;
                Apply(*left, 1, PlainNow(*left));
            }
            g_zoomed = nullptr;
            g.pInfinity = &infinity;
            g.zoom = 1;
            g.ease = {};
            g.held = false;
            g.cut = false;
            fresh = true;
        }

        if (g.zoom == 1) {
            g.frame = infinity.rViewPort;
            g.plain = { infinity.m_ptCurrentPosExact.x / kExact, infinity.m_ptCurrentPosExact.y / kExact };
            g.last = infinity.m_ptCurrentPosExact;
        } else {
            CutScene(infinity);
            const Point plain = PlainNow(infinity);
            if (g.ease.on) {
                // The view moved while it eases: the ease goes on from there.
                g.ease.plain.x += plain.x - g.plain.x;
                g.ease.plain.y += plain.y - g.plain.y;
            }
            g.plain = plain;
        }

        const camera::Axis x = AxisX(infinity);
        const camera::Axis y = AxisY(infinity);
        const double to = InCutScene() ? 1 : std::max(g.wanted, camera::FullView(x, y));
        if (g.ease.on ? to != g.ease.to : to != g.zoom) {
            g.ease.on = true;
            g.ease.from = g.zoom;
            g.ease.to = to;
            g.ease.start = GetTickCount();
            g.ease.point = g.turn.on ? g.turn.point : Point { x.middle, y.middle };
            g.ease.plain = g.plain;
            if (g.turn.on && to > g.zoom && g.zoom != 1) {
                // From what is seen, which the map's edge may hold away from
                // the plain position.
                g.ease.plain = { camera::Plain(x, infinity.m_ptCurrentPosExact.x / kExact, g.zoom), camera::Plain(y, infinity.m_ptCurrentPosExact.y / kExact, g.zoom) };
            }
        }
        g.turn.on = false;
        if (g.ease.on) {
            const double zoom = fresh ? to : camera::Ease(g.ease.from, to, static_cast<double>(GetTickCount() - g.ease.start));
            Apply(infinity, zoom, { camera::About(x, g.ease.plain.x, g.ease.from, zoom, g.ease.point.x), camera::About(y, g.ease.plain.y, g.ease.from, zoom, g.ease.point.y) });
            g.ease.on = zoom != to;
        } else if (g.zoom != 1 && infinity.m_ptCurrentPosExact != g.last) {
            // Back on the map after a scroll or a change of the panels.
            Apply(infinity, g.zoom, g.plain);
        }
        CutScene(infinity);
        g.lastDest = infinity.m_ptScrollDest;
    }

}

Option ParseOption(const std::string& on, const std::string& least, const std::string& most, const std::string& start)
{
    Option option;
    const auto wrong = [&option](const std::string& key, const std::string& text, const std::string& allowed) {
        option.error += (option.error.empty() ? "" : "; ") + key + "=" + text + " is not " + allowed + ", using the default";
    };
    std::string word(on);
    std::transform(word.begin(), word.end(), word.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
    if (word == "off" || word == "0") {
        option.on = false;
    } else if (word != "on" && word != "1") {
        wrong("Zoom", on, "on or off");
    }
    const auto number = [&wrong](const std::string& key, const std::string& text, double low, double high, double* value) {
        char* end = nullptr;
        const double v = std::strtod(text.c_str(), &end);
        if (text.empty() || *end != '\0' || !(v >= low && v <= high)) {
            char allowed[64];
            std::snprintf(allowed, sizeof(allowed), "a number from %g to %g", low, high);
            wrong(key, text, allowed);
            return;
        }
        *value = v;
    };
    number("Zoom Min", least, 0.5, 1, &option.least);
    number("Zoom Max", most, 1, 2, &option.most);
    number("Zoom Start", start, 0.5, 2, &option.start);
    return option;
}

bool FineAtOne(int worldScale, int width, bool hdPack) { return worldScale == 1 && width > 800 && hdPack; }

void SetRange(bool on, double least, double most, double start)
{
    const Lock lock(g_lock);
    g = {};
    g_zoomed = nullptr;
    g.on = on;
    g_on = on;
    g_used = false;
    g.least = std::min(least, 1.0);
    g.most = std::max(most, 1.0);
    g.wanted = on ? std::clamp(start, g.least, g.most) : 1;
}

void SetDirectAtOne(bool direct) { g_directAtOne = direct; }

int TileSurfaces(int nLeast)
{
    if (!g_on) {
        return nLeast;
    }
    const Lock lock(g_lock);
    if (g.least == 1) {
        return nLeast;
    }
    const auto tiles = [](int pixels) { return (static_cast<int>(std::ceil(pixels / g.least)) + 1 + 63) / 64 + 1; };
    return std::max(nLeast, tiles(CVideo::SCREENWIDTH) * tiles(CVideo::SCREENHEIGHT) * 3 / 2);
}

bool OnWheel(CBaldurEngine& engine, bool in, LONG ticks)
{
    if (!g_on) {
        return false;
    }
    const Lock lock(g_lock);
    if (&engine != g_pBaldurChitin->m_pEngineWorld || g_pBaldurChitin->GetActiveEngine() != &engine) {
        return false;
    }
    CGameArea* const pArea = g_pBaldurChitin->GetObjectGame()->GetVisibleArea();
    if (pArea == nullptr) {
        return false;
    }
    const CInfinity& infinity = *pArea->GetInfinity();
    const CPoint pt = g_pChitin->m_ptPointer;
    const CRect screen = ScreenView(infinity);
    if (!screen.PtInRect(pt) || infinity.IsOnPanels(pt)) {
        return false;
    }
    if (!engine.GetManager()->m_bHidden) {
        POSITION pos = engine.GetManager()->m_lPanels.GetHeadPosition();
        while (pos != NULL) {
            CUIPanel* const pPanel = engine.GetManager()->m_lPanels.GetNext(pos);
            if (pPanel->m_bActive && pPanel->IsOver(pt)) {
                return false;
            }
        }
    }
    if (InCutScene()) {
        return true;
    }
    const CRect clear = iwd2r::AbovePanels(screen);
    const double full = camera::FullView({ static_cast<double>(clear.Width()), 0, static_cast<double>(infinity.nAreaX), true }, { static_cast<double>(clear.Height()), 0, static_cast<double>(infinity.nAreaY), false });
    const double least = std::max(g.least, full);
    double wanted = std::clamp(g.wanted, least, g.most);
    for (LONG i = 0; i < std::min<LONG>(ticks, 100); i++) {
        wanted = camera::Notch(wanted, in, least, g.most);
    }
    if (wanted != g.wanted) {
        g.wanted = wanted;
        g.turn.on = true;
        g.turn.point = { static_cast<double>(pt.x - screen.left), static_cast<double>(pt.y - screen.top) };
    }
    return true;
}

bool Zoomed(const CInfinity& infinity) { return g_zoomed.load() == &infinity; }

double Zoom(const CInfinity& infinity)
{
    const Lock lock(g_lock);
    return Zoomed(infinity) ? g.zoom : 1;
}

CRect ScreenView(const CInfinity& infinity)
{
    if (!Zoomed(infinity)) {
        return infinity.rViewPort;
    }
    const Lock lock(g_lock);
    return Zoomed(infinity) ? g.frame : infinity.rViewPort;
}

CRect PlainView(const CInfinity& infinity, bool drawn)
{
    if (!Zoomed(infinity)) {
        return CRect(CPoint(drawn ? infinity.nCurrentX : infinity.nNewX, drawn ? infinity.nCurrentY : infinity.nNewY), CSize(infinity.rViewPort.Width(), infinity.rViewPort.Height()));
    }
    const Lock lock(g_lock);
    CPoint at(drawn ? infinity.nCurrentX : infinity.nNewX, drawn ? infinity.nCurrentY : infinity.nNewY);
    CSize size(infinity.rViewPort.Width(), infinity.rViewPort.Height());
    if (Zoomed(infinity)) {
        at = drawn ? g.drawn : Kept(infinity, PlainNow(infinity));
        size = CSize(g.frame.Width(), g.frame.Height());
    }
    return CRect(at, size);
}

CRect Shown(const CInfinity& infinity, const CRect& rScreen)
{
    if (!Zoomed(infinity)) {
        return rScreen;
    }
    const Lock lock(g_lock);
    // A cutscene is easing the zoom back to 1: it moves the view as if it
    // were there already.
    if (!Zoomed(infinity) || InCutScene()) {
        return rScreen;
    }
    return CRect(0, 0, camera::Shown(rScreen.Width(), g.zoom), camera::Shown(rScreen.Height(), g.zoom));
}

CRect ClearView(const CInfinity& infinity)
{
    return Shown(infinity, iwd2r::AbovePanels(ScreenView(infinity)));
}

CRect Resized(const CInfinity& infinity, const CRect& rScreen)
{
    if (!Zoomed(infinity)) {
        return rScreen;
    }
    const Lock lock(g_lock);
    if (!Zoomed(infinity)) {
        return rScreen;
    }
    g.plain = PlainNow(infinity);
    g.last = infinity.m_ptCurrentPosExact;
    g.frame = rScreen;
    return ViewAt(rScreen, g.zoom);
}

void Forget(const CInfinity& infinity)
{
    if (!g_on) {
        return;
    }
    const Lock lock(g_lock);
    if (g.pInfinity == &infinity) {
        g_zoomed = nullptr;
        g.pInfinity = nullptr;
        g.zoom = 1;
        g.ease = {};
    }
}

CPoint WorldAt(const CInfinity& infinity, const CPoint& ptScreen)
{
    const Lock lock(g_lock);
    if (!Zoomed(infinity)) {
        return CPoint(ptScreen.x + infinity.nNewX - infinity.rViewPort.left, ptScreen.y + infinity.nNewY - infinity.rViewPort.top);
    }
    if (ptScreen.x < g.frame.left || ptScreen.x > g.frame.right || ptScreen.y < g.frame.top || ptScreen.y > g.frame.bottom
        || iwd2r::IsOnWorldPanels(g.frame, ptScreen)) {
        return CPoint(-1, -1);
    }
    return CPoint(static_cast<int>(std::floor(infinity.m_ptCurrentPosExact.x / kExact + (ptScreen.x - g.frame.left + 0.5) / g.zoom)),
        static_cast<int>(std::floor(infinity.m_ptCurrentPosExact.y / kExact + (ptScreen.y - g.frame.top + 0.5) / g.zoom)));
}

CPoint NearestWorldAt(const CInfinity& infinity, const CPoint& ptScreen)
{
    const Lock lock(g_lock);
    const CRect screen = ScreenView(infinity);
    const CPoint in(std::min(std::max(ptScreen.x, screen.left), screen.right - 1), std::min(std::max(ptScreen.y, screen.top), screen.bottom - 1));
    if (!Zoomed(infinity)) {
        return WorldAt(infinity, in);
    }
    return CPoint(static_cast<int>(std::floor(infinity.m_ptCurrentPosExact.x / kExact + (in.x - g.frame.left + 0.5) / g.zoom)),
        static_cast<int>(std::floor(infinity.m_ptCurrentPosExact.y / kExact + (in.y - g.frame.top + 0.5) / g.zoom)));
}

CPoint SeenAt(const CInfinity& infinity, const CPoint& ptPlain)
{
    if (!Zoomed(infinity)) {
        return ptPlain;
    }
    const Lock lock(g_lock);
    if (!Zoomed(infinity)) {
        return ptPlain;
    }
    const camera::Axis x = AxisX(infinity);
    const camera::Axis y = AxisY(infinity);
    return CPoint(static_cast<int>(std::floor(camera::KeepSeen(x, camera::Seen(x, ptPlain.x, g.zoom), g.zoom))),
        static_cast<int>(std::floor(camera::KeepSeen(y, camera::Seen(y, ptPlain.y, g.zoom), g.zoom))));
}

bool Astray(const CInfinity& infinity)
{
    if (!g_used) {
        return false;
    }
    const Lock lock(g_lock);
    return !g.held && !HasScroll(infinity);
}

std::vector<CRect> WeatherViews(const CInfinity& infinity, const CRect& rClip)
{
    if (!Zoomed(infinity)) {
        return { rClip };
    }
    const CRect plain = PlainView(infinity, false);
    std::vector<CRect> views;
    int left = plain.left;
    int top = plain.top;
    while (left > rClip.left) {
        left -= plain.Width();
    }
    while (top > rClip.top) {
        top -= plain.Height();
    }
    for (int y = top; y < rClip.bottom; y += plain.Height()) {
        for (int x = left; x < rClip.right; x += plain.Width()) {
            CRect view(rClip);
            view.OffsetRect(plain.left - x, plain.top - y);
            views.push_back(view);
        }
    }
    return views;
}

Plain::Plain(CInfinity* pInfinity)
{
    if (!Zoomed(*pInfinity)) {
        return;
    }
    pInfinity->m_currentPosCritSect.Lock();
    {
        const Lock lock(g_lock);
        if (Zoomed(*pInfinity)) {
            m_pInfinity = pInfinity;
            m_zoom = g.zoom;
            const Point plain = PlainNow(*pInfinity);
            const bool cut = g.cut;
            Apply(*pInfinity, 1, plain);
            g.cut = cut;
            // SetViewPort starts from the position of the last picture.
            pInfinity->nCurrentX = pInfinity->nNewX;
            pInfinity->nCurrentY = pInfinity->nNewY;
        }
    }
    pInfinity->m_currentPosCritSect.Unlock();
}

Plain::~Plain()
{
    if (m_pInfinity == nullptr) {
        return;
    }
    m_pInfinity->m_currentPosCritSect.Lock();
    {
        const Lock lock(g_lock);
        Apply(*m_pInfinity, m_zoom, g.plain);
        m_pInfinity->nCurrentX = m_pInfinity->nNewX;
        m_pInfinity->nCurrentY = m_pInfinity->nNewY;
    }
    m_pInfinity->m_currentPosCritSect.Unlock();
}

namespace {

    // The world's surface, as large as the widest view so far.
    IDirectDrawSurface* g_pWorld = nullptr;
    CSize g_worldSize;

    IDirectDrawSurface* WorldSurface(CSize size)
    {
        size.cx = std::max<LONG>(size.cx, CVideo::SCREENWIDTH);
        size.cy = std::max<LONG>(size.cy, CVideo::SCREENHEIGHT);
        if (g_pWorld != nullptr && g_worldSize.cx >= size.cx && g_worldSize.cy >= size.cy) {
            return g_pWorld;
        }
        size.cx = std::max(size.cx, g_worldSize.cx);
        size.cy = std::max(size.cy, g_worldSize.cy);
        platform::world_view::Clear();
        if (g_pWorld != nullptr) {
            g_pWorld->Release();
            g_pWorld = nullptr;
        }
        DDSURFACEDESC ddsd = {};
        ddsd.dwSize = sizeof(ddsd);
        ddsd.dwFlags = DDSD_CAPS | DDSD_HEIGHT | DDSD_WIDTH;
        ddsd.ddsCaps.dwCaps = DDSCAPS_SYSTEMMEMORY | DDSCAPS_OFFSCREENPLAIN;
        ddsd.dwWidth = static_cast<DWORD>(size.cx);
        ddsd.dwHeight = static_cast<DWORD>(size.cy);
        if (g_pChitin->cVideo.m_pDirectDraw2->CreateSurface(&ddsd, &g_pWorld, NULL) != DD_OK) {
            g_pWorld = nullptr;
            return nullptr;
        }
        g_worldSize = size;
        return g_pWorld;
    }

    bool LockSurface(IDirectDrawSurface* pSurface, DDSURFACEDESC* ddsd)
    {
        *ddsd = {};
        ddsd->dwSize = sizeof(*ddsd);
        return pSurface->Lock(NULL, ddsd, DDLOCK_WAIT, NULL) == DD_OK;
    }

    // The world of the picture being drawn, for the texts over it.
    struct Picture {
        bool world = false; // the area is being drawn
        std::vector<LONG> texts; // the ids of those that wait
        // Then: the world position of the view's corner.
        double left = 0;
        double top = 0;
        double zoom = 1;
    };

    // The main thread's alone, and so is the view.
    Picture g_picture;
    CInfinity* g_pTextView = nullptr;
    bool g_texts = false; // the texts are being drawn

    bool OnMainThread() { return platform::present::OnPresentThread(); }

}

bool TextWaits(const CGameObject& text)
{
    if (!OnMainThread() || !g_picture.world) {
        return false;
    }
    g_picture.texts.push_back(text.m_id);
    return true;
}

CInfinity* TextView(CInfinity& infinity)
{
    return OnMainThread() && g_texts ? g_pTextView : &infinity;
}

void PlaceText(CInfinity& view, const CPoint& ptWorld)
{
    if (&view != g_pTextView || !OnMainThread()) {
        return;
    }
    view.nCurrentX = ptWorld.x - static_cast<INT>(std::lround((ptWorld.x - g_picture.left) * g_picture.zoom));
    view.nCurrentY = ptWorld.y - static_cast<INT>(std::lround((ptWorld.y - g_picture.top) * g_picture.zoom));
    view.nNewX = view.nCurrentX;
    view.nNewY = view.nCurrentY;
}

Frame::Frame(CGameArea* pArea, CVidMode* pVidMode)
    : m_pArea(pArea)
    , m_pVidMode(pVidMode)
{
    platform::sprites::SetDirect(g_directAtOne && !platform::classic_look::Drawn());
    // Dynamic light needs the world apart from the panels at zoom 1 too.
    m_bLit = platform::lighting::Drawn() && platform::present::ActiveBackend() == platform::present::BackendKind::Gpu;
    m_bMarked = world_marks::Wanted();
    m_bGrey = grey_pause::Wanted();
    const bool apart = m_bLit || m_bMarked || m_bGrey;
    if (!g_on && !apart) {
        return;
    }
    CInfinity& infinity = *pArea->GetInfinity();
    if (g_on && !smooth_motion::Extra()) {
        infinity.m_currentPosCritSect.Lock();
        Step(infinity);
        infinity.m_currentPosCritSect.Unlock();
    }
    if ((!Zoomed(infinity) && !apart) || g_pChitin->cVideo.m_nBpp != 32) {
        return;
    }
    IDirectDrawSurface* const pWorld = WorldSurface(CSize(infinity.rViewPort.right, infinity.rViewPort.bottom));
    if (pWorld == nullptr) {
        return;
    }
    render::text_capture::SetCovered({});
    g_picture = {};
    g_picture.world = true;
    platform::sprites::SetDirect(platform::world_view::Coarse(Zoom(infinity)));
    m_pBack = pVidMode->pSurfaces[CVIDINF_SURFACE_BACK];
    pVidMode->pSurfaces[CVIDINF_SURFACE_BACK] = pWorld;
    if (m_bLit) {
        lighting::Begin();
    }
    if (m_bMarked) {
        world_marks::Begin(*pArea);
    }
    if (m_bGrey) {
        CInfGame& game = *g_pBaldurChitin->GetObjectGame();
        grey_pause::Begin(!game.GetWorldTimer()->m_active && world_marks::Plays(game));
    }
}

Frame::~Frame()
{
    if (m_pBack == nullptr) {
        platform::sprites::SetDirect(false);
        return;
    }
    m_pVidMode->pSurfaces[CVIDINF_SURFACE_BACK] = m_pBack;
    g_picture.world = false;

    const CInfinity& infinity = *m_pArea->GetInfinity();
    platform::world_view::View view;
    if (!Zoomed(infinity)) {
        g_picture.left = infinity.nCurrentX;
        g_picture.top = infinity.nCurrentY;
        g_picture.zoom = 1;
        view.frame = infinity.rViewPort;
    } else {
        const Lock lock(g_lock);
        if (!smooth_motion::Extra()) {
            g.drawn = PlainView(infinity, false).TopLeft();
        }
        // The part of a world pixel the corner is into the first one drawn.
        const auto corner = [](LONG exact, INT at) { return std::floor(exact / kExact) == at ? exact / kExact : static_cast<double>(at); };
        const double scale = platform::world_view::OutputScale();
        double left = corner(infinity.m_ptCurrentPosExact.x, infinity.nCurrentX);
        double top = corner(infinity.m_ptCurrentPosExact.y, infinity.nCurrentY);
        smooth_motion::Corner(infinity, left, top);
        g_picture.left = platform::world_view::Snapped(left, g.zoom, scale);
        g_picture.top = platform::world_view::Snapped(top, g.zoom, scale);
        g_picture.zoom = g.zoom;
        view.frame = g.frame;
    }
    view.direct = platform::sprites::Direct();
    platform::sprites::SetDirect(false);
    view.part = infinity.rViewPort;
    view.panels = iwd2r::CurrentWorldPanels().cover;
    view.floating = iwd2r::StandingRects();
    view.floating.push_back(iwd2r::FloatingPanel());
    view.zoom = g_picture.zoom;
    view.left = g_picture.left - infinity.nCurrentX + view.part.left;
    view.top = g_picture.top - infinity.nCurrentY + view.part.top;
    if (m_bLit) {
        view.light = lighting::End(*m_pArea, infinity.nCurrentX, infinity.nCurrentY, static_cast<int>(view.part.left), static_cast<int>(view.part.top));
    }
    if (m_bMarked) {
        view.marks = world_marks::End(infinity.nCurrentX, infinity.nCurrentY, static_cast<int>(view.part.left), static_cast<int>(view.part.top));
    }

    DDSURFACEDESC world;
    DDSURFACEDESC back;
    if (!LockSurface(g_pWorld, &world)) {
        return;
    }
    view.world = static_cast<const uint32_t*>(world.lpSurface);
    view.width = static_cast<int>(world.dwWidth);
    view.height = static_cast<int>(world.dwHeight);
    view.pitch = static_cast<int>(world.lPitch / 4);
    if (m_bGrey) {
        view.grey = grey_pause::End(view.world, view.width, view.height, view.pitch);
    }
    if (LockSurface(m_pBack, &back)) {
        platform::world_view::Put(view, static_cast<uint32_t*>(back.lpSurface), static_cast<int>(back.lPitch / 4));
        m_pBack->Unlock(NULL);
    }
    g_pWorld->Unlock(NULL);
    DrawTexts();
}

void Frame::DrawTexts()
{
    if (g_picture.texts.empty()) {
        return;
    }
    if (g_pTextView == nullptr) {
        g_pTextView = new CInfinity();
    }
    g_pTextView->pVidMode = m_pVidMode;
    {
        const Lock lock(g_lock);
        g_pTextView->rViewPort = Zoomed(*m_pArea->GetInfinity()) ? g.frame : m_pArea->GetInfinity()->rViewPort;
    }
    // Not the world's: nothing of it is a creature.
    const platform::sprites::Pause pause;
    CGameObjectArray* const pObjects = g_pBaldurChitin->GetObjectGame()->GetObjectArray();
    g_texts = true;
    for (const LONG id : g_picture.texts) {
        CGameObject* pObject;
        BYTE rc;
        do {
            rc = pObjects->GetShare(id, CGameObjectArray::THREAD_1, &pObject, INFINITE);
        } while (rc == CGameObjectArray::DENIED);
        if (rc != CGameObjectArray::SUCCESS) {
            continue;
        }
        PlaceText(*g_pTextView, CPoint(pObject->m_pos.x, pObject->m_pos.y - pObject->m_posZ));
        pObject->Render(m_pArea, m_pVidMode, CVIDINF_SURFACE_BACK);
        pObjects->ReleaseShare(id, CGameObjectArray::THREAD_1, INFINITE);
    }
    g_texts = false;
}

}

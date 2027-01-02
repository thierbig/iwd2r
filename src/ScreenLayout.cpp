#include "ScreenLayout.h"

#include "CBaldurChitin.h"
#include "CBaldurProjector.h"
#include "CInfinity.h"
#include "CScreenWorld.h"
#include "CVidMosaic.h"
#include "platform/present.h"
#include "platform/window.h"
#include "render/stone_frame.h"

#include <algorithm>
#include <atomic>
#include <cassert>
#include <cctype>
#include <climits>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <mutex>
#include <utility>

namespace iwd2r {

namespace {

    // The original's 800x600 UI, which every screen but the world screen
    // centres (CBaldurChitin::DEFAULT_SCREEN_WIDTH/HEIGHT).
    const int kUiWidth = 800;
    const int kUiHeight = 600;

    // The stone border mosaics (STON10L/R 112x768, STON10T/B 800x84) frame
    // the 800x600 UI inside 1024x768.
    const int kStoneSideWidth = 112;
    const int kStoneTopHeight = 84;

    const char* const kStone10[4] = { "STON10L", "STON10R", "STON10T", "STON10B" };

    LayoutRect R(int left, int top, int right, int bottom)
    {
        LayoutRect r = { left, top, right, bottom };
        return r;
    }

    // The border panels as CBaldurChitin's constructor computes them after
    // its switch (0x41E2F0 onwards), from the logical screen size.
    void OriginalBorderPanels(ScreenLayout& l)
    {
        const int side = (l.logicalWidth - kUiWidth) / 2;
        const int band = (l.logicalHeight - kUiHeight) / 2;
        l.borderPanels[BORDER_LEFT] = { 0, 0, side, l.logicalHeight, 0, 0 };
        l.borderPanels[BORDER_RIGHT] = { side + kUiWidth, 0, side, l.logicalHeight, side + kUiWidth, 0 };
        l.borderPanels[BORDER_TOP] = { side, 0, kUiWidth, band, side, 0 };
        l.borderPanels[BORDER_BOTTOM] = { side, band + kUiHeight, kUiWidth, band, side, band + kUiHeight };
    }

    void SetStoneMosaics(ScreenLayout& l, bool on)
    {
        for (int i = 0; i < 4; i++) {
            l.borderMosaic[i] = on ? kStone10[i] : "";
        }
    }

    // The original switch, value for value.
    bool OriginalLayout(int width, int height, ScreenLayout& l)
    {
        l.worldUiShiftX = 0;
        l.worldUiShiftY = 0;
        l.dialogAutoScrollRange = kOriginalDialogAutoScrollRange;
        l.field_4A28 = 0;
        l.field_4A2C = 0;

        if (width == 2048 && height == 1536) {
            l.stru_8E7538 = R(0, 0, 960, 658);
            l.stru_8E7548 = R(0, 0, 2048, 1536);
            l.stru_8E7958 = R(0, 0, 2048, 968);
            l.stru_8E7988 = R(0, 0, 2048, 1258);
            l.stru_8E79A8 = R(256, 150, 768, 534);
            l.stru_8E79B8 = R(0, 0, 2048, 1202);
            l.stru_8E79C8 = R(0, 0, 2048, 1416);
            l.stru_8E79E0 = R(0, 0, 2048, 1322);
            l.stru_8E79F8 = R(0, 0, 2048, 1288);
            l.stru_8E7A10 = R(0, 0, 960, 522);
            l.screenWidth = 2048;
            l.screenHeight = 1536;
            l.guiExt = "10";
            SetStoneMosaics(l, true);
            l.field_4A2C = 1;
            l.field_4A28 = 1;
            l.logicalWidth = 1024;
            l.logicalHeight = 768;
        } else if (width == 1600 && height == 1200) {
            l.stru_8E7538 = R(0, 0, 736, 490);
            l.stru_8E7548 = R(0, 0, 1600, 1200);
            l.stru_8E7958 = R(0, 0, 1600, 632);
            l.stru_8E7988 = R(0, 0, 1600, 922);
            l.stru_8E79A8 = R(544, 366, 1056, 750);
            l.stru_8E79B8 = R(0, 0, 1600, 866);
            l.stru_8E79C8 = R(0, 0, 1600, 1080);
            l.stru_8E79E0 = R(0, 0, 1600, 986);
            l.stru_8E79F8 = R(0, 0, 1600, 952);
            l.stru_8E7A10 = R(0, 0, 736, 354);
            l.screenWidth = 1600;
            l.screenHeight = 1200;
            l.guiExt = "08";
            SetStoneMosaics(l, false);
            l.field_4A2C = 1;
            l.field_4A28 = 1;
            l.logicalWidth = 800;
            l.logicalHeight = 600;
        } else if (width == 1024 && height == 768) {
            l.stru_8E7538 = R(0, 0, 960, 658);
            l.stru_8E7548 = R(0, 0, 1024, 768);
            l.stru_8E7958 = R(0, 0, 1024, 484);
            l.stru_8E7988 = R(0, 0, 1024, 629);
            l.stru_8E79A8 = R(256, 150, 768, 534);
            l.stru_8E79B8 = R(0, 0, 1024, 601);
            l.stru_8E79C8 = R(0, 0, 1024, 708);
            l.stru_8E79E0 = R(0, 0, 1024, 661);
            l.stru_8E79F8 = R(0, 0, 1024, 644);
            l.stru_8E7A10 = R(0, 0, 960, 522);
            l.screenWidth = 1024;
            l.screenHeight = 768;
            l.guiExt = "10";
            SetStoneMosaics(l, true);
            l.logicalWidth = 1024;
            l.logicalHeight = 768;
        } else if (width == 800 && height == 600) {
            l.stru_8E7538 = R(0, 0, 736, 490);
            l.stru_8E7548 = R(0, 0, 800, 600);
            l.stru_8E7958 = R(0, 0, 800, 316);
            l.stru_8E7988 = R(0, 0, 800, 461);
            l.stru_8E79A8 = R(144, 66, 656, 450);
            l.stru_8E79B8 = R(0, 0, 800, 433);
            l.stru_8E79C8 = R(0, 0, 800, 540);
            l.stru_8E79E0 = R(0, 0, 800, 493);
            l.stru_8E79F8 = R(0, 0, 800, 476);
            l.stru_8E7A10 = R(0, 0, 736, 354);
            l.screenWidth = 800;
            l.screenHeight = 600;
            l.guiExt = "08";
            SetStoneMosaics(l, false);
            l.logicalWidth = 800;
            l.logicalHeight = 600;
        } else {
            return false;
        }

        OriginalBorderPanels(l);
        return true;
    }

    std::string Trim(const char* value)
    {
        std::string s = value != NULL ? value : "";
        size_t begin = 0;
        while (begin < s.size() && std::isspace(static_cast<unsigned char>(s[begin]))) {
            begin++;
        }
        size_t end = s.size();
        while (end > begin && std::isspace(static_cast<unsigned char>(s[end - 1]))) {
            end--;
        }
        return s.substr(begin, end - begin);
    }

    // A positive decimal number without sign or junk, or -1.
    int PositiveNumber(const std::string& s)
    {
        if (s.empty() || s.size() > 6) {
            return -1;
        }
        for (char c : s) {
            if (c < '0' || c > '9') {
                return -1;
            }
        }
        const int value = std::atoi(s.c_str());
        return value > 0 ? value : -1;
    }

    bool EqualsIgnoreCase(const std::string& a, const char* b)
    {
        if (a.size() != std::strlen(b)) {
            return false;
        }
        for (size_t i = 0; i < a.size(); i++) {
            if (std::tolower(static_cast<unsigned char>(a[i])) != std::tolower(static_cast<unsigned char>(b[i]))) {
                return false;
            }
        }
        return true;
    }

    std::string& IniResolution()
    {
        static std::string text = "800";
        return text;
    }

    ScreenLayout& Current()
    {
        static ScreenLayout layout = ComputeScreenLayout(800, 600, 1, 1);
        return layout;
    }

    // The scales ReadScreenSize resolved last.
    double& ResolvedUiScale()
    {
        static double scale = 1;
        return scale;
    }

    bool& FitMenus()
    {
        static bool fit = false;
        return fit;
    }

    int& ResolvedWorldScale()
    {
        static int scale = 1;
        return scale;
    }

    // The bottom panels' depths at every non-original size (the 800x600 and
    // 1024x768 tables agree): the toolbar under the world viewport.
    const int kToolbarDepth = 167;

    RECT MakeRect(int left, int top, int right, int bottom)
    {
        RECT r;
        r.left = left;
        r.top = top;
        r.right = right;
        r.bottom = bottom;
        return r;
    }

    // A UI scale in hundredths: the layout counts in whole numbers.
    int Hundredths(double scale)
    {
        return static_cast<int>(std::lround(scale * 100));
    }

    bool IsWhole(double scale)
    {
        return Hundredths(scale) % 100 == 0;
    }

    // Frame pixels at worldScale as frame pixels at uiScale, rounded down.
    int AtUiScale(int size, double uiScale, int worldScale)
    {
        return static_cast<int>(static_cast<long long>(size) * worldScale * 100 / Hundredths(uiScale));
    }

    // Where the output (the frame at the world scale) shows the world screen's
    // bottom panels, and at what scale: centred on its bottom edge. Between
    // whole scales they are a whole number of pixels high, so that no line of
    // the world is left above or below them, and a column or two may be cut where they are as wide as the screen.
    platform::compose::Region PanelsRegion(const ScreenLayout& l, const RECT& panels)
    {
        const LONG outputWidth = l.screenWidth * l.worldScale;
        const LONG outputHeight = l.screenHeight * l.worldScale;
        const LONG rows = panels.bottom - panels.top;
        const LONG height = ReservedDepth(rows, l.worldUiScale, 1);
        const double scale = static_cast<double>(height) / rows;
        const LONG width = (std::min)(static_cast<LONG>((panels.right - panels.left) * scale + 1e-6), outputWidth);
        const LONG left = (outputWidth - width) / 2;
        return { panels, { left, outputHeight - height, left + width, outputHeight }, static_cast<float>(scale), true };
    }

    // The UI-scaling fields every layout carries.
    void SetRegionFields(ScreenLayout& l, double uiScale, int worldScale, const EffectiveScales& eff)
    {
        l.uiScale = uiScale;
        l.worldScale = worldScale;
        l.worldUiScale = eff.worldUi;
        l.fullUiScale = eff.fullUi;
        l.uiWidth = AtUiScale(l.screenWidth, eff.worldUi, worldScale);
        l.uiHeight = AtUiScale(l.screenHeight, eff.worldUi, worldScale);
        const int ux = (l.screenWidth - kUiWidth) / 2;
        const int uy = (l.screenHeight - kUiHeight) / 2;
        l.fullUiRect = MakeRect(ux, uy, ux + kUiWidth, uy + kUiHeight);
        l.uiPanelRects = WorldPanelRects(l, l.stru_8E79B8.bottom);
    }

}

bool IsOriginalResolution(int width, int height)
{
    return (width == 800 && height == 600)
        || (width == 1024 && height == 768)
        || (width == 1600 && height == 1200)
        || (width == 2048 && height == 1536);
}

std::string ScaleText(double scale)
{
    char text[32];
    std::snprintf(text, sizeof(text), "%g", scale);
    return text;
}

int ReservedDepth(int depth, double uiScale, int worldScale)
{
    uiScale = uiScale >= 1 ? uiScale : 1;
    worldScale = worldScale >= 1 ? worldScale : 1;
    if (depth <= 0) {
        return 0;
    }
    const int scale = (std::max)(Hundredths(uiScale), worldScale * 100);
    return (depth * scale + worldScale * 100 - 1) / (worldScale * 100);
}

EffectiveScales EffectiveUiScales(int outputWidth, int outputHeight, double uiScale, int worldScale)
{
    uiScale = uiScale >= 1 ? uiScale : 1;
    worldScale = worldScale >= 1 ? worldScale : 1;
    if (worldScale > uiScale) {
        worldScale = static_cast<int>(uiScale);
    }
    // Whole scales stay whole.
    const int steps = IsWhole(uiScale) ? 1 : 100;
    auto fit = [&](int height) {
        const int most = (std::min)(outputWidth * steps / kUiWidth, outputHeight * steps / height);
        const double s = (std::min)(uiScale, static_cast<double>(most) / steps);
        return s > worldScale ? s : worldScale;
    };
    EffectiveScales e;
    e.worldUi = fit(kDeepestWorldPanel);
    e.fullUi = fit(kUiHeight);
    return e;
}

ScreenLayout ComputeScreenLayout(int width, int height, double uiScale, int worldScale)
{
    uiScale = uiScale >= 1 ? uiScale : 1;
    worldScale = worldScale >= 1 ? worldScale : 1;
    if (worldScale > uiScale) {
        worldScale = static_cast<int>(uiScale);
    }
    const EffectiveScales eff = EffectiveUiScales(width * worldScale, height * worldScale, uiScale, worldScale);
    const bool scaled = eff.worldUi != worldScale || eff.fullUi != worldScale;

    ScreenLayout l {};
    if (!scaled && OriginalLayout(width, height, l)) {
        SetRegionFields(l, uiScale, worldScale, eff);
        return l;
    }
    // The world screen's panels' scale is the one the layout reserves for.
    const double panelScale = eff.worldUi;

    // Any other size: one engine pixel per screen pixel (no double size),
    // the 800x600 UI centred, every rectangle as the original's 800x600 and
    // 1024x768 tables have it (the two agree: each keeps its offsets from the
    // bottom and right edges), so the world viewport spans the full width and
    // the height above the bottom panels.
    //
    // With a UI scale of its own the UI is laid out for the frame at that
    // scale (uiWidth x uiHeight) and every bottom offset is the depth the
    // panel reserves at it.
    l.screenWidth = width;
    l.screenHeight = height;
    l.logicalWidth = width;
    l.logicalHeight = height;
    l.field_4A28 = 0;
    l.field_4A2C = 0;
    const int uiWidth = AtUiScale(width, panelScale, worldScale);
    const int uiHeight = AtUiScale(height, panelScale, worldScale);
    l.guiExt = uiWidth >= 1024 && uiHeight >= 768 ? "10" : "08";
    SetStoneMosaics(l, true);

    auto bottom = [&](int depth) { return height - ReservedDepth(depth, panelScale, worldScale); };
    auto right = [&](int depth) { return width - ReservedDepth(depth, panelScale, worldScale); };
    l.stru_8E7538 = R(0, 0, right(64), bottom(110));
    l.stru_8E7548 = R(0, 0, width, height);
    l.stru_8E7958 = R(0, 0, width, bottom(284));
    l.stru_8E7988 = R(0, 0, width, bottom(139));
    l.stru_8E79A8 = R((width - 512) / 2, (height - 384) / 2 - 42, (width - 512) / 2 + 512, (height - 384) / 2 - 42 + 384);
    l.stru_8E79B8 = R(0, 0, width, bottom(kToolbarDepth));
    l.stru_8E79C8 = R(0, 0, width, bottom(60));
    l.stru_8E79E0 = R(0, 0, width, bottom(107));
    l.stru_8E79F8 = R(0, 0, width, bottom(124));
    l.stru_8E7A10 = R(0, 0, right(64), bottom(246));

    // The UI's top-left corner, where every screen but the world screen
    // shifts its panels ((SCREENWIDTH - 800) / 2, (SCREENHEIGHT - 600) / 2).
    const int ux = (width - kUiWidth) / 2;
    const int uy = (height - kUiHeight) / 2;
    // The 1024x768 frame the stone mosaics were drawn for, around the UI.
    const int fx = ux - kStoneSideWidth;
    const int fy = uy - kStoneTopHeight;
    l.borderPanels[BORDER_LEFT] = { 0, 0, ux, height, fx, fy };
    l.borderPanels[BORDER_RIGHT] = { ux + kUiWidth, 0, width - ux - kUiWidth, height, ux + kUiWidth, fy };
    l.borderPanels[BORDER_TOP] = { ux, 0, kUiWidth, uy, ux, fy };
    l.borderPanels[BORDER_BOTTOM] = { ux, uy + kUiHeight, kUiWidth, height - uy - kUiHeight, ux, uy + kUiHeight };

    // The world screen's panels bottom-centred.
    const int worldWidth = l.guiExt[0] == '1' ? 1024 : 800;
    const int worldHeight = l.guiExt[0] == '1' ? 768 : 600;
    l.worldUiShiftX = (width - worldWidth) / 2;
    l.worldUiShiftY = height - worldHeight;

    // IEex_Extern_InitResolution: just outside the viewport.
    const double hw = width / 2.0;
    const double hh = height / 2.0;
    l.dialogAutoScrollRange = static_cast<long>(hw * hw + hh * hh);
    SetRegionFields(l, uiScale, worldScale, eff);
    return l;
}

ScreenLayout ComputeScreenLayout(int width, int height)
{
    return ComputeScreenLayout(width, height, ResolvedUiScale(), ResolvedWorldScale());
}

std::vector<RECT> WorldPanelRects(const ScreenLayout& l, int viewportBottom)
{
    const int reserved = l.screenHeight - viewportBottom;
    if (reserved <= 0 || viewportBottom <= 0) {
        return {};
    }
    // The deepest panel whose reserved depth fits above the viewport's
    // bottom: the panel itself when the viewport is one of the layout's.
    int depth = 1;
    while (depth < l.screenHeight && ReservedDepth(depth + 1, l.worldUiScale, l.worldScale) <= reserved) {
        depth++;
    }
    return { MakeRect(l.worldUiShiftX, l.screenHeight - depth, l.screenWidth - l.worldUiShiftX, l.screenHeight) };
}

RECT WorldPanelsCover(const ScreenLayout& l, int viewportBottom)
{
    const std::vector<RECT> panels = WorldPanelRects(l, viewportBottom);
    if (panels.empty()) {
        return MakeRect(0, 0, 0, 0);
    }
    if (!IsWhole(l.worldUiScale)) {
        const RECT shown = PanelsRegion(l, panels[0]).window;
        return MakeRect(shown.left / l.worldScale, viewportBottom, (shown.right + l.worldScale - 1) / l.worldScale, l.screenHeight);
    }
    // To both sides of the middle, as far as the presenter shows them.
    const int width = (std::min)(ReservedDepth(panels[0].right - panels[0].left, l.worldUiScale, l.worldScale), l.screenWidth);
    const int left = (l.screenWidth - width) / 2;
    return MakeRect(left, viewportBottom, left + width, l.screenHeight);
}

namespace {

    // The bottom of the view the engine asked for: written by the game's
    // thread, read by the drawing one.
    std::atomic<LONG> s_viewBottom { 0 };

    // The layout in use when its panels leave room beside them, else NULL.
    std::atomic<const ScreenLayout*> s_besideLayout { NULL };

    // The floating panel's edges, 16 bits each: read by both threads.
    std::atomic<uint64_t> s_floating { 0 };

    struct Standing {
        std::mutex mutex;
        std::vector<RECT> rects;
    };
    // How many there are, asked first: nearly always none.
    std::atomic<size_t> s_standing { 0 };
    // Never destroyed: the game thread may ask when the process ends.
    Standing& TheStanding()
    {
        static Standing* const s = new Standing;
        return *s;
    }

    bool SpansScreen(const ScreenLayout& l, const RECT& view)
    {
        return view.left == 0 && view.top == 0 && view.right == l.screenWidth;
    }

}

RECT BesidePanels(const RECT& view, bool visibleArea)
{
    const ScreenLayout* l = s_besideLayout;
    if (l == NULL || !SpansScreen(*l, view)) {
        return view;
    }
    if (visibleArea || s_viewBottom == 0) {
        s_viewBottom = view.bottom;
    }
    return MakeRect(0, 0, l->screenWidth, l->screenHeight);
}

RECT AbovePanels(const RECT& view)
{
    const ScreenLayout* l = s_besideLayout;
    if (l == NULL || !SpansScreen(*l, view) || view.bottom != l->screenHeight) {
        return view;
    }
    return MakeRect(0, 0, view.right, s_viewBottom);
}

void SetFloatingPanel(const RECT& panel)
{
    const auto edge = [](LONG at) { return static_cast<uint64_t>(static_cast<uint16_t>(at)); };
    s_floating = edge(panel.left) | edge(panel.top) << 16 | edge(panel.right) << 32 | edge(panel.bottom) << 48;
}

RECT FloatingPanel()
{
    const uint64_t edges = s_floating;
    const auto edge = [edges](int shift) { return static_cast<int>(edges >> shift & 0xFFFF); };
    return MakeRect(edge(0), edge(16), edge(32), edge(48));
}

void SetStandingRects(std::vector<RECT> rects)
{
    const std::lock_guard<std::mutex> lock(TheStanding().mutex);
    s_standing = rects.size();
    TheStanding().rects = std::move(rects);
}

std::vector<RECT> StandingRects()
{
    if (s_standing == 0) {
        return {};
    }
    const std::lock_guard<std::mutex> lock(TheStanding().mutex);
    return TheStanding().rects;
}

bool IsOnWorldPanels(const RECT& view, POINT pt)
{
    const auto on = [pt](const RECT& r) { return pt.x >= r.left && pt.x < r.right && pt.y >= r.top && pt.y < r.bottom; };
    if (on(FloatingPanel())) {
        return true;
    }
    if (s_standing != 0) {
        const std::lock_guard<std::mutex> lock(TheStanding().mutex);
        const std::vector<RECT>& rects = TheStanding().rects;
        if (std::any_of(rects.begin(), rects.end(), on)) {
            return true;
        }
    }
    const LONG bottom = AbovePanels(view).bottom;
    if (pt.y < bottom || bottom == view.bottom) {
        return false;
    }
    const RECT cover = WorldPanelsCover(*s_besideLayout, bottom);
    return pt.x >= cover.left && pt.x < cover.right;
}

WorldPanels CurrentWorldPanels()
{
    const ScreenLayout* l = s_besideLayout;
    WorldPanels w = {};
    if (l != NULL) {
        const std::vector<RECT> panels = WorldPanelRects(*l, s_viewBottom);
        if (!panels.empty()) {
            w.panels = panels[0];
            w.cover = WorldPanelsCover(*l, s_viewBottom);
        }
    }
    return w;
}

std::vector<platform::compose::Region> RegionsFor(const ScreenLayout& l, ScreenKind kind, int viewportBottom, SIZE window)
{
    using platform::compose::Region;
    SIZE frame;
    frame.cx = l.screenWidth;
    frame.cy = l.screenHeight;
    // The letterboxed output: the frame at the world scale, centred.
    SIZE output;
    output.cx = frame.cx * l.worldScale;
    output.cy = frame.cy * l.worldScale;
    const LONG ox = (window.cx - output.cx) / 2;
    const LONG oy = (window.cy - output.cy) / 2;

    std::vector<Region> regions;
    if (kind == SCREEN_FULL_UI) {
        regions = platform::compose::Layout(frame, output, l.fullUiScale, l.worldScale, {}, &l.fullUiRect);
    } else {
        regions = platform::compose::Layout(frame, output, l.worldScale, l.worldScale, {}, NULL);
        const std::vector<RECT> panels = WorldPanelRects(l, viewportBottom);
        if (l.worldUiScale != l.worldScale && !panels.empty()) {
            regions.push_back(PanelsRegion(l, panels[0]));
        }
    }
    for (Region& r : regions) {
        r.window.left += ox;
        r.window.right += ox;
        r.window.top += oy;
        r.window.bottom += oy;
    }
    return regions;
}

platform::compose::Region FloatingRegion(const ScreenLayout& l, const RECT& panel, int viewportBottom, SIZE window, bool wholeScale)
{
    const LONG outputWidth = l.screenWidth * l.worldScale;
    const LONG outputHeight = l.screenHeight * l.worldScale;
    const std::vector<RECT> panels = WorldPanelRects(l, viewportBottom);
    const LONG room = outputHeight - (panels.empty() ? 0 : ReservedDepth(panels[0].bottom - panels[0].top, l.worldUiScale, 1));
    const LONG width = panel.right - panel.left;
    const LONG height = panel.bottom - panel.top;
    float scale = (std::min)({ static_cast<float>(l.worldUiScale), static_cast<float>(outputWidth) / width, static_cast<float>(room) / height });
    if (wholeScale) {
        scale = static_cast<float>(static_cast<int>(scale));
    }
    scale = (std::max)(scale, static_cast<float>(l.worldScale));
    const LONG shownWidth = static_cast<LONG>(width * scale);
    const LONG shownHeight = static_cast<LONG>(height * scale);
    const LONG left = (window.cx - outputWidth) / 2 + (outputWidth - shownWidth) / 2;
    const LONG top = (window.cy - outputHeight) / 2 + (std::max<LONG>)(0, (room - shownHeight) / 2);
    return { panel, MakeRect(left, top, left + shownWidth, top + shownHeight), scale, true };
}

std::vector<platform::compose::Region> StandingRegions(const ScreenLayout& l, const std::vector<RECT>& rects, int viewportBottom, SIZE window)
{
    const std::vector<RECT> panels = WorldPanelRects(l, viewportBottom);
    std::vector<platform::compose::Region> regions;
    if (panels.empty()) {
        return regions;
    }
    // Where RegionsFor puts the panels.
    const platform::compose::Region on = PanelsRegion(l, panels[0]);
    const double s = on.scale;
    const double left = (window.cx - l.screenWidth * l.worldScale) / 2 + on.window.left - panels[0].left * s;
    const double top = (window.cy - l.screenHeight * l.worldScale) / 2 + on.window.top - panels[0].top * s;
    const auto at = [](double v) { return static_cast<int>(std::lround(v)); };
    for (const RECT& r : rects) {
        regions.push_back({ r, MakeRect(at(left + r.left * s), at(top + r.top * s), at(left + r.right * s), at(top + r.bottom * s)), on.scale, true });
    }
    return regions;
}

void SetFitMenus(bool fit)
{
    FitMenus() = fit;
}

FittedUi FitFullUi(const ScreenLayout& l)
{
    const LONG width = l.screenWidth * l.worldScale;
    const LONG height = l.screenHeight * l.worldScale;
    LONG shownWidth = kUiWidth;
    LONG shownHeight = kUiHeight;
    FittedUi f;
    // The columns or rows beside the UI, rounded up: the last one may be cut.
    if (height * kUiWidth <= width * kUiHeight) {
        f.scale = static_cast<float>(height) / kUiHeight;
        shownWidth = std::min<LONG>((width * kUiHeight + height - 1) / height, l.screenWidth);
    } else {
        f.scale = static_cast<float>(width) / kUiWidth;
        shownHeight = std::min<LONG>((height * kUiWidth + width - 1) / width, l.screenHeight);
    }
    const LONG left = l.fullUiRect.left - (shownWidth - kUiWidth) / 2;
    const LONG top = l.fullUiRect.top - (shownHeight - kUiHeight) / 2;
    f.frame = { left, top, left + shownWidth, top + shownHeight };
    return f;
}

namespace {

    bool MenusFitted(const ScreenLayout& l)
    {
        return FitMenus()
            && platform::present::ActiveBackend() == platform::present::BackendKind::Gpu
            && platform::present::CurrentFilter() != platform::present::Filter::Nearest
            && !IsOriginalResolution(l.screenWidth, l.screenHeight);
    }

}

RECT FullUiView()
{
    const ScreenLayout& l = Current();
    return MenusFitted(l) ? FitFullUi(l).frame : MakeRect(0, 0, l.screenWidth, l.screenHeight);
}

std::vector<platform::compose::Region> CurrentRegions(SIZE window)
{
    const ScreenLayout& l = Current();
    ScreenKind kind = SCREEN_FULL_UI;
    int viewportBottom = l.stru_8E79B8.bottom;
    // Our hook reads the engine's state rather than being called from its
    // screen switches: the active engine is the world screen and no
    // progress screen covers it.
    if (g_pBaldurChitin != NULL
        && g_pBaldurChitin->m_pEngineWorld != NULL
        && g_pBaldurChitin->pActiveEngine == g_pBaldurChitin->m_pEngineWorld
        && !g_pBaldurChitin->cProgressBar.m_bProgressBarActivated) {
        kind = SCREEN_WORLD;
        // The view size the world screen asked for last (SetNewViewSize),
        // (0, 0, 1, 1) until it first does; the toolbar's viewport before.
        const CRect& view = g_pBaldurChitin->m_pEngineWorld->m_newViewSize;
        if (view.bottom > 1) {
            viewportBottom = view.bottom;
        } else {
            viewportBottom = CInfinity::stru_8E79B8.bottom;
        }
    }
    // A movie's subtitles are laid out for the whole frame.
    if (kind == SCREEN_FULL_UI && MenusFitted(l)
        && (g_pBaldurChitin == NULL || g_pBaldurChitin->pActiveEngine != g_pBaldurChitin->m_pEngineProjector)) {
        const FittedUi f = FitFullUi(l);
        const LONG width = l.screenWidth * l.worldScale;
        const LONG height = l.screenHeight * l.worldScale;
        const LONG x = (window.cx - width) / 2;
        const LONG y = (window.cy - height) / 2;
        return { platform::compose::Region { f.frame, { x, y, x + width, y + height }, f.scale, true } };
    }
    if (l.worldUiScale == l.worldScale && l.fullUiScale == l.worldScale) {
        return {};
    }
    std::vector<platform::compose::Region> regions = RegionsFor(l, kind, viewportBottom, window);
    if (kind == SCREEN_WORLD && l.worldUiScale > l.worldScale) {
        const std::vector<platform::compose::Region> standing = StandingRegions(l, StandingRects(), viewportBottom, window);
        regions.insert(regions.end(), standing.begin(), standing.end());
    }
    const RECT floating = FloatingPanel();
    if (kind == SCREEN_WORLD && floating.right > floating.left && l.worldUiScale != l.worldScale) {
        const bool filtered = platform::present::ActiveBackend() == platform::present::BackendKind::Gpu
            && platform::present::CurrentFilter() != platform::present::Filter::Nearest;
        // Between whole scales the presenter has a filter for it anyway.
        regions.push_back(FloatingRegion(l, floating, viewportBottom, window, !filtered && IsWhole(l.worldUiScale)));
    }
    return regions;
}

int ParseResolution(const char* value)
{
    const std::string s = Trim(value);
    if (s.empty()) {
        return 800;
    }
    if (EqualsIgnoreCase(s, "desktop")) {
        return kResolutionDesktop;
    }
    const int n = PositiveNumber(s);
    return n > 0 ? n : kResolutionInvalid;
}

int ParseHeight(const char* value)
{
    const std::string s = Trim(value);
    if (s.empty()) {
        return 0;
    }
    return PositiveNumber(s);
}

double ParseScale(const char* value)
{
    const std::string s = Trim(value);
    if (s.empty()) {
        return 1;
    }
    if (EqualsIgnoreCase(s, "auto")) {
        return kScaleAuto;
    }
    const size_t point = s.find('.');
    const int whole = PositiveNumber(s.substr(0, point));
    int hundredths = 0;
    if (point != std::string::npos) {
        std::string digits = s.substr(point + 1);
        if (digits.empty() || digits.size() > 2 || digits.find_first_not_of("0123456789") != std::string::npos) {
            return kScaleInvalid;
        }
        digits.resize(2, '0');
        hundredths = std::atoi(digits.c_str());
    }
    const int n = whole * 100 + hundredths;
    return whole >= 1 && n <= kMaxScale * 100 ? n / 100.0 : kScaleInvalid;
}

int ResolveWorldScale(const char* value, double uiScale)
{
    const std::string s = Trim(value);
    if (s.empty()) {
        return static_cast<int>(uiScale);
    }
    if (EqualsIgnoreCase(s, "auto")) {
        return uiScale >= 2 ? 1 : static_cast<int>(uiScale);
    }
    const int n = PositiveNumber(s);
    return n >= 1 && n <= kMaxScale ? n : kScaleInvalid;
}

ScreenSize ResolveScreenSize(int iniWidth, int iniHeight, double iniScale, int desktopWidth, int desktopHeight,
    const char* worldScaleText)
{
    ScreenSize r;
    r.ok = false;
    r.outputWidth = 0;
    r.outputHeight = 0;
    r.scale = 1;
    r.width = 0;
    r.height = 0;
    r.uiScale = 1;
    r.worldScale = 1;
    r.worldUiScale = 1;
    r.fullUiScale = 1;

    const bool desktopKnown = desktopWidth > 0 && desktopHeight > 0;

    if (iniWidth == kResolutionInvalid || iniWidth == 0 || iniWidth < kResolutionDesktop) {
        r.error = "Resolution in icewind2.ini must be a width in pixels or \"desktop\".";
        return r;
    }
    if (iniHeight < 0) {
        r.error = "Height in icewind2.ini must be a height in pixels, or absent.";
        return r;
    }
    if (iniScale < 0 || iniScale > kMaxScale) {
        r.error = "Scale in icewind2.ini must be a number from 1 to 4, such as 1.5, or \"auto\".";
        return r;
    }

    int width;
    int height;
    if (iniWidth == kResolutionDesktop) {
        if (!desktopKnown) {
            r.error = "Resolution=desktop in icewind2.ini, but the desktop size is unknown.";
            return r;
        }
        width = desktopWidth;
        height = iniHeight > 0 ? iniHeight : desktopHeight;
    } else {
        width = iniWidth;
        if (iniHeight > 0) {
            height = iniHeight;
        } else {
            switch (width) {
            case 800:
                height = 600;
                break;
            case 1024:
                height = 768;
                break;
            case 1600:
                height = 1200;
                break;
            case 2048:
                height = 1536;
                break;
            default:
                if (desktopKnown) {
                    height = static_cast<int>((static_cast<long long>(width) * desktopHeight + desktopWidth / 2) / desktopWidth);
                } else {
                    height = width * 3 / 4;
                }
                break;
            }
        }
    }

    double scale = iniScale;
    if (scale == kScaleAuto) {
        scale = 1;
        for (int s = kMaxScale; s > 1; s--) {
            if (height / s >= 720 && width / s >= kMinScreenWidth && height / s >= kMinScreenHeight) {
                scale = s;
                break;
            }
        }
    }

    int worldScale = ResolveWorldScale(worldScaleText, scale);
    if (worldScale == kScaleInvalid) {
        r.error = "World Scale in icewind2.ini must be 1, 2, 3, 4 or \"auto\", or absent.";
        return r;
    }
    if (worldScale > scale) {
        // The UI is never smaller than the world.
        r.notices.push_back("World Scale=" + std::to_string(worldScale) + " is above Scale=" + ScaleText(scale)
            + "; using World Scale=" + std::to_string(static_cast<int>(scale)) + ".");
        worldScale = static_cast<int>(scale);
    }

    r.uiScale = scale;
    r.worldScale = worldScale;
    r.scale = worldScale;
    r.width = width / worldScale;
    r.height = height / worldScale;
    r.outputWidth = r.width * worldScale;
    r.outputHeight = r.height * worldScale;
    const EffectiveScales eff = EffectiveUiScales(r.outputWidth, r.outputHeight, scale, worldScale);
    r.worldUiScale = eff.worldUi;
    r.fullUiScale = eff.fullUi;
    const std::string size = std::to_string(r.outputWidth) + "x" + std::to_string(r.outputHeight);
    if (eff.worldUi < scale) {
        r.notices.push_back("The world screen's panels do not fit " + size + " at Scale=" + ScaleText(scale)
            + "; showing them at " + ScaleText(eff.worldUi) + ".");
    }
    if (eff.fullUi < scale) {
        r.notices.push_back("The 800x600 screens do not fit " + size + " at Scale=" + ScaleText(scale)
            + "; showing them at " + ScaleText(eff.fullUi) + ".");
    }

    if (r.width < kMinScreenWidth || r.height < kMinScreenHeight) {
        r.error = "The screen size " + std::to_string(width) + "x" + std::to_string(height);
        if (worldScale != scale) {
            r.error += " at World Scale=" + std::to_string(worldScale) + " gives an internal screen of "
                + std::to_string(r.width) + "x" + std::to_string(r.height) + ";";
        } else if (scale > 1) {
            r.error += " at Scale=" + ScaleText(scale) + " gives an internal screen of "
                + std::to_string(r.width) + "x" + std::to_string(r.height) + ";";
        } else {
            r.error += " is too small;";
        }
        r.error += " iwd2r needs at least 800x600. Set Resolution (and Height, Scale, World Scale) in"
                   " the [Program Options] section of icewind2.ini.";
        return r;
    }
    if (r.width > SHRT_MAX || r.height > SHRT_MAX) {
        r.error = "The screen size " + std::to_string(width) + "x" + std::to_string(height) + " is too large.";
        return r;
    }

    r.ok = true;
    return r;
}

ScreenSize ReadScreenSize(const char* iniFile)
{
    char resolution[64];
    char height[64];
    char scale[64];
    char worldScale[64];
    GetPrivateProfileStringA("Program Options", "Resolution", "800", resolution, sizeof(resolution), iniFile);
    GetPrivateProfileStringA("Program Options", "Height", "", height, sizeof(height), iniFile);
    GetPrivateProfileStringA("Program Options", "Scale", "1", scale, sizeof(scale), iniFile);
    GetPrivateProfileStringA("Program Options", "World Scale", "", worldScale, sizeof(worldScale), iniFile);
    IniResolution() = Trim(resolution);

    int desktopWidth = 0;
    int desktopHeight = 0;
    platform::window::NativeDesktopSize(&desktopWidth, &desktopHeight);

    const ScreenSize r = ResolveScreenSize(ParseResolution(resolution), ParseHeight(height), ParseScale(scale), desktopWidth, desktopHeight, worldScale);
    if (r.ok) {
        ResolvedUiScale() = r.uiScale;
        ResolvedWorldScale() = r.worldScale;
    }
    return r;
}

const std::string& IniResolutionText()
{
    return IniResolution();
}

void SetCurrentScreenLayout(const ScreenLayout& layout)
{
    Current() = layout;
    s_besideLayout = layout.worldUiShiftX > 0 ? &Current() : NULL;
}

const ScreenLayout& CurrentScreenLayout()
{
    return Current();
}

int BorderSideForPanelID(int nPanelID)
{
    switch (nPanelID) {
    case -5:
        return BORDER_LEFT;
    case -4:
        return BORDER_RIGHT;
    case -3:
        return BORDER_TOP;
    case -2:
        return BORDER_BOTTOM;
    default:
        return -1;
    }
}

bool RenderBorderMosaic(CVidMosaic& mosaic, int nPanelID, int nSurface, const CRect& rClip, DWORD dwFlags, BOOL bDemanded)
{
    const ScreenLayout& l = Current();
    const BorderPanelLayout* panel = NULL;
    if (const int side = BorderSideForPanelID(nPanelID); side >= 0) {
        panel = &(l.borderPanels[side]);
    }
    if (panel == NULL || IsOriginalResolution(l.screenWidth, l.screenHeight)) {
        return false;
    }
    if (mosaic.pRes == NULL) {
        return true;
    }

    // One frame for the whole screen. The mosaics are repeated only when they
    // are not the original's.
    if (!bDemanded) {
        render::stone_frame::Load();
    }
    CRect rPart;
    if (!rPart.IntersectRect(CRect(panel->x, panel->y, panel->x + panel->width, panel->y + panel->height), rClip)
        || render::stone_frame::Draw(nSurface, rPart)) {
        return true;
    }

    CSize size;
    mosaic.GetSize(size, bDemanded);

    const BorderPanelLayout& p = *panel;
    CRect rPanel(p.x, p.y, p.x + p.width, p.y + p.height);
    CRect r;
    if (!r.IntersectRect(rPanel, rClip)) {
        return true;
    }

    ForEachMosaicTile(p.anchorX, p.anchorY, size.cx, size.cy, r.left, r.top, r.right, r.bottom, [&](int x, int y) {
        CRect rMosaic(r.left - x, r.top - y, r.right - x, r.bottom - y);
        rMosaic.IntersectRect(rMosaic, CRect(0, 0, size.cx, size.cy));
        mosaic.Render(nSurface, x, y, rMosaic, r, dwFlags, bDemanded);
    });
    return true;
}

}

#define NOMINMAX
#include "platform/present.h"
#include "platform/backdrop.h"
#include "platform/bug_report.h"
#include "platform/cards.h"
#include "platform/classic_look.h"
#include "platform/frame_times.h"
#include "platform/gamepad_overlay.h"
#include "platform/main_menu.h"
#include "platform/movie.h"
#include "platform/options_panel.h"
#include "platform/os_pointer.h"
#include "platform/portraits.h"

#include "platform/gpu_probe.h"
#include "platform/present_backend.h"
#include "platform/sprite_layer.h"
#include "platform/text_layer.h"
#include "platform/text_overlay.h"
#include "platform/ui_layer.h"
#include "platform/ui_pack.h"
#include "platform/world_view.h"

#include <algorithm>
#include <atomic>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <mutex>
#include <optional>
#include <string>
#include <thread>
#include <utility>

namespace platform::present {

namespace {

    struct State {
        SDL_Window* window = nullptr;
        std::unique_ptr<Backend> backend;
        BackendKind requested = BackendKind::Classic;
        BackendKind active = BackendKind::Classic;
        Filter filter = Filter::Nearest;
        float sharpness = 0.5f;
        bool vsync = false;
        // A device loss was already answered with a rebuild (one per run).
        bool rebuilt = false;
        // The gpu backend was lost and fell back to classic: classic for the
        // rest of the run, whatever later asks for gpu (a new window, the
        // hotkey).
        bool gpuLost = false;
        // The child probe's verdict, kept for the session (probed: it ran).
        bool probed = false;
        bool probeOk = false;
        std::string probeWhy;
        std::string probeExe; // testing::SetProbeExe; empty: this executable
        std::string fallback; // why the last gpu start fell back

        int skipped = 0;
        // testing::UseOffscreen: a backend without a window.
        int offscreenWidth = 0;
        int offscreenHeight = 0;
        SIZE screen = { 1024, 768 };
        SIZE desktop = { 0, 0 };
        SIZE mode = { 0, 0 };
        int scale = 1;
        bool fullscreen = false;
        std::atomic<bool> dirty { false };
        // The thread that made the present target: the only one that draws.
        std::atomic<std::thread::id> presentThread {};
        int frames = 0;
        bool uncounted = false;
        // The engine flips a movie's frames on its AI thread
        // (CBaldurProjector::TimerAsynchronousUpdate): the swap and every
        // look at the primary take primaryMutex.
        std::mutex primaryMutex;
        const std::vector<uint32_t>* primary = nullptr;
        int primaryWidth = 0;
        int primaryHeight = 0;
        // SetRegions and Present run on the main thread (the engine draws
        // and flips in CChitin::SynchronousUpdate there), but the mouse
        // mapping is read from the AI thread too (GetCursorPos in
        // CChitin::AsynchronousUpdate): the list is replaced whole under the
        // lock, and readers keep the snapshot they took.
        std::mutex regionsMutex;
        std::atomic<float> unit { 1.0f }; // WindowUnit
        std::shared_ptr<const std::vector<compose::Region>> regions = std::make_shared<const std::vector<compose::Region>>();
    };

    State& S()
    {
        static State state;
        return state;
    }

    const int kProbeTimeoutMs = 10000;

    const uint64_t kFnvOffset = 14695981039346656037ull;
    const uint64_t kFnvPrime = 1099511628211ull;

    uint64_t Fnv1a(uint64_t hash, const void* data, size_t size)
    {
        const unsigned char* bytes = static_cast<const unsigned char*>(data);
        for (size_t i = 0; i < size; i++) {
            hash ^= bytes[i];
            hash *= kFnvPrime;
        }
        return hash;
    }

    std::string Lower(const char* text)
    {
        std::string s = text ? text : "";
        const size_t first = s.find_first_not_of(" \t");
        const size_t last = s.find_last_not_of(" \t");
        s = first == std::string::npos ? std::string() : s.substr(first, last - first + 1);
        for (char& c : s)
            c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
        return s;
    }

    std::shared_ptr<const std::vector<compose::Region>> RegionsSnapshot()
    {
        State& s = S();
        std::lock_guard<std::mutex> lock(s.regionsMutex);
        return s.regions;
    }

    bool HasTarget()
    {
        const State& s = S();
        return s.window || (s.offscreenWidth > 0 && s.offscreenHeight > 0);
    }

    void StopBackend()
    {
        State& s = S();
        if (s.backend) {
            s.backend->Shutdown();
            s.backend.reset();
        }
    }

    bool TryStart(std::unique_ptr<Backend> backend, std::string& why)
    {
        State& s = S();
        backend->offscreenWidth = s.offscreenWidth;
        backend->offscreenHeight = s.offscreenHeight;
        if (!backend->Init(s.window)) {
            why = backend->error;
            backend->Shutdown();
            return false;
        }
        s.backend = std::move(backend);
        return true;
    }

    // Whether the game's process may create a GPU device: the child probe
    // (IWD2R_GPU_PROBE skips or fails it). False with why set.
    bool ProbeAllows(std::string& why)
    {
        State& s = S();
        const char* mode = std::getenv("IWD2R_GPU_PROBE");
        const std::string m = Lower(mode);
        if (m == "skip")
            return true;
        if (m == "fail") {
            why = "probe: forced by IWD2R_GPU_PROBE=fail";
            return false;
        }
        if (!s.probed) {
            const std::string exe = s.probeExe.empty() ? gpu_probe::SelfExe() : s.probeExe;
            if (exe.empty()) {
                s.probeOk = false;
                s.probeWhy = "this executable's path is unknown";
            } else {
                const gpu_probe::Result r = gpu_probe::Run(exe, kProbeTimeoutMs);
                s.probeOk = r.outcome == gpu_probe::Outcome::Ok;
                s.probeWhy = r.reason;
                if (s.probeOk)
                    std::fprintf(stderr, "presenter: gpu probe %s\n", r.reason.c_str());
            }
            s.probed = true;
        }
        if (!s.probeOk)
            why = "probe: " + s.probeWhy;
        return s.probeOk;
    }

    // Starts the chosen backend on the current target; gpu (or auto) falls
    // back to classic, saying why.
    void StartBackend(BackendKind kind)
    {
        State& s = S();
        StopBackend();
        s.active = BackendKind::Classic;
        if (!HasTarget())
            return;
        std::string why;
        if (kind != BackendKind::Classic) {
            if (s.gpuLost)
                why = "lost earlier in this run";
            else if (ProbeAllows(why) && TryStart(MakeGpuBackend(), why)) {
                s.active = BackendKind::Gpu;
                s.fallback.clear();
                return;
            }
            s.fallback = why;
            std::fprintf(stderr, "presenter: gpu unavailable (%s), using classic\n", why.c_str());
        }
        if (!TryStart(MakeClassicBackend(), why))
            std::fprintf(stderr, "presenter: classic unavailable (%s)\n", why.c_str());
    }

    // A lost device: classic for the rest of the run (gpuLost).
    void FallBackToClassic(const std::string& reason)
    {
        State& s = S();
        std::fprintf(stderr, "presenter: gpu %s, using classic\n", reason.c_str());
        s.gpuLost = true;
        s.fallback = "gpu " + reason;
        StartBackend(BackendKind::Classic);
    }

    // A frame failed in an API call: rebuild the device once, and fall back
    // to classic when it is lost again or cannot be rebuilt.
    void HandleLoss()
    {
        State& s = S();
        if (s.active != BackendKind::Gpu)
            return;
        const std::string why = s.backend ? s.backend->error : std::string();
        if (s.rebuilt) {
            FallBackToClassic("lost again (" + why + ")");
            return;
        }
        std::fprintf(stderr, "presenter: gpu frame failed (%s), rebuilding the device\n", why.c_str());
        StopBackend();
        std::string failed;
        if (TryStart(MakeGpuBackend(), failed)) {
            s.rebuilt = true;
            return;
        }
        FallBackToClassic("could not be rebuilt (" + failed + ")");
    }

    // The HD pack's interface art (platform/ui_layer.h), and over it the
    // scalable text (platform/text_overlay.h): the glyphs the frame
    // still shows, at output resolution, over the regions just drawn. With
    // smooth creatures on (platform/sprite_layer.h) their finer pixels go
    // under the text, in the same overlay; so does the chapter screen's
    // picture (platform/backdrop.h), and the pack's portraits, on screens
    // without a world view (platform/portraits.h).
    void DrawTextOverlay(Backend& b, const uint32_t* xrgb, int width, int height, int pitchBytes)
    {
        // In the classic look (platform/classic_look.h) nothing lies over the
        // engine's frame.
        const bool fine = !classic_look::Shown();
        const bool texts = fine && text::Enabled();
        const bool chapter = fine && backdrop::Shown();
        const bool menu = main_menu::Shown() && fine;
        const bool faces = fine && portraits::Any();
        const bool ui = fine && ui_pack::Available();
        // The sprite layer also draws the HD map under its creatures.
        const bool sprites = fine && (sprites::Enabled() || map_layer::Enabled());
        // The world under the camera zoom is drawn on its own, layers and all.
        const std::shared_ptr<const world_view::View> world = world_view::Shown();
        int ow = 0;
        int oh = 0;
        if (!b.OutputSize(&ow, &oh))
            return;
        // The open panel says what a note would.
        const text::Overlay* const panel = options_panel::Compose(ow, oh);
        const text::Overlay* const note = panel ? panel : classic_look::Note(ow, oh);
        if (!texts && !sprites && !chapter && !menu && !faces && !world && !ui && !gamepad_overlay::Active() && !note && !cards::Any())
            return;
        auto drawControllerOverlay = [&]() {
            const text::Overlay* const pad = gamepad_overlay::Compose(b.placed, ow, oh);
            if (const text::Overlay* const top = cards::Compose(b.placed, ow, oh, pad ? pad : note))
                b.DrawOverlay(*top);
        };
        std::optional<frame_times::Scope> timed;
        timed.emplace(frame_times::Part::Compose);
        if (ui) {
            if (const text::Overlay* const art = ui_layer::Frame().Compose(xrgb, width, height, pitchBytes / 4, b.placed, ow, oh))
                b.DrawUi(*art);
        }
        text::Composer& composer = text::PresentComposer();
        if (texts)
            composer.Compose(text::BackLayer(), xrgb, width, height, pitchBytes / 4, b.placed, ow, oh, text::FontScale());
        if (chapter || menu) {
            static const RECT kNone = {};
            b.DrawText((chapter ? backdrop::Compose : main_menu::Compose)(xrgb, width, height, pitchBytes / 4, b.placed, ow, oh, texts ? &composer.Result() : nullptr, texts ? composer.Drawn() : kNone));
            drawControllerOverlay();
            return;
        }
        // From the top: the text, the portraits, the creatures and the map.
        const text::Overlay* over = texts ? &composer.Result() : nullptr;
        RECT overDrawn = texts ? composer.Drawn() : RECT {};
        if (const text::Overlay* const shown = !faces ? nullptr : portraits::Compose(xrgb, width, height, pitchBytes / 4, b.placed, ow, oh, over, overDrawn, &overDrawn))
            over = shown;
        timed.reset();
        if (world) {
            world_view::Draw(b, *world, xrgb, width, height, pitchBytes / 4, over, overDrawn);
            drawControllerOverlay();
            return;
        }
        if (!sprites) {
            if (over != nullptr)
                b.DrawText(*over);
            drawControllerOverlay();
            return;
        }
        sprites::Layer& layer = sprites::WorldLayer();
        timed.emplace(frame_times::Part::Picture);
        layer.Compose(xrgb, width, height, pitchBytes / 4, b.placed, ow, oh, over, overDrawn);
        timed.reset();
        b.DrawText(layer.Result());
        drawControllerOverlay();
    }

    bool IsWhole(float scale) { return std::fabs(scale - std::round(scale)) < 1e-3f; }

    // The original's hard pixels at any scale: between whole ones nearest makes
    // some wider than others.
    Filter HardFilter(float scale)
    {
        return IsWhole(scale) || S().filter == Filter::Nearest ? Filter::Nearest : Filter::Sharp;
    }

    // One frame through the backend; false when it was skipped.
    bool DrawFrame(const uint32_t* xrgb, int width, int height, int pitchBytes, bool offscreen)
    {
        State& s = S();
        Backend& b = *s.backend;
        b.letterbox = s.fullscreen;
        b.windowScale = s.scale;
        b.sharpness = s.sharpness;
        const bool classic = classic_look::Shown();
        b.chosen = classic ? Filter::Nearest : s.filter;
        b.offscreen = offscreen;
        b.lost = false;
        bool drawn = false;
        b.placed.clear();
        // A movie of the HD pack is shown from its own pictures, letterboxed
        // in the whole window (platform/movie.h).
        // So is the picture the bug report holds (platform/bug_report.h), with
        // its panel over it.
        const std::shared_ptr<const movie::Picture> still = bug_report::Still();
        const std::shared_ptr<const movie::Picture> picture = still ? still : movie::Current();
        if (picture)
            b.letterbox = true;
        if (picture && !still)
            os_pointer::Hide();
        const bool begun = b.BeginFrame();
        if (begun && picture) {
            b.Upload(picture->pixels.data(), picture->width, picture->height, picture->width * 4);
            b.DrawRegion(WholeFrameRegion(picture->width, picture->height), Filter::Smooth);
            int ow = 0;
            int oh = 0;
            const bool sized = b.OutputSize(&ow, &oh);
            if (const text::Overlay* const panel = sized && still ? bug_report::Compose(ow, oh) : nullptr)
                b.DrawOverlay(*panel);
            const text::Overlay* subtitles = sized && !still ? movie::Subtitles(ow, oh, s.fullscreen) : nullptr;
            if (subtitles)
                b.DrawText(*subtitles);
            b.EndFrame();
            drawn = !b.lost;
        } else if (begun) {
            b.Upload(xrgb, width, height, pitchBytes);
            const auto regions = RegionsSnapshot();
            const auto filter = [&](float scale) { return classic ? HardFilter(scale) : s.filter; };
            if (regions->empty()) {
                int ow = 0;
                int oh = 0;
                b.OutputSize(&ow, &oh);
                const SDL_FRect whole = WholeFrameRect(width, height, ow, oh, b.letterbox);
                b.DrawRegion(WholeFrameRegion(width, height), filter(whole.w / static_cast<float>(width)));
            } else {
                // The size the player chose for the interface is not always a
                // whole one.
                for (const compose::Region& r : *regions)
                    b.DrawRegion(r, IsWhole(r.scale) || s.filter != Filter::Nearest ? filter(r.scale) : Filter::Sharp);
            }
            for (const text::Placement& p : b.placed) {
                if (!p.ui)
                    world_view::SetOutputScale(p.sx);
            }
            DrawTextOverlay(b, xrgb, width, height, pitchBytes);
            const frame_times::Scope timed(frame_times::Part::Show);
            b.EndFrame();
            drawn = !b.lost;
        }
        b.offscreen = false;
        if (!drawn) {
            s.skipped++;
            if (b.lost)
                HandleLoss();
        }
        return drawn;
    }

}

compose::Region WholeFrameRegion(int width, int height)
{
    compose::Region r = {};
    r.frame = { 0, 0, width, height };
    r.window = { 0, 0, 0, 0 };
    r.scale = 0;
    r.ui = false;
    return r;
}

SDL_FRect WholeFrameRect(int frameW, int frameH, int outW, int outH, bool letterbox)
{
    // SDL_render.c's UpdateLogicalPresentation, for STRETCH and LETTERBOX.
    SDL_FRect r = { 0.0f, 0.0f, static_cast<float>(outW), static_cast<float>(outH) };
    const float lw = static_cast<float>(frameW);
    const float lh = static_cast<float>(frameH);
    const float ow = static_cast<float>(outW);
    const float oh = static_cast<float>(outH);
    if (!letterbox || lw <= 0.0f || lh <= 0.0f || ow <= 0.0f || oh <= 0.0f)
        return r;
    const float want = lw / lh;
    const float real = ow / oh;
    if (SDL_fabsf(want - real) < 0.0001f)
        return r;
    if (want > real) {
        const float scale = ow / lw;
        r.h = SDL_floorf(lh * scale);
        r.y = (oh - r.h) / 2.0f;
    } else {
        const float scale = oh / lh;
        r.w = SDL_floorf(lw * scale);
        r.x = (ow - r.w) / 2.0f;
    }
    return r;
}

bool FramePlacement::ToFrame(float x, float y, float* fx, float* fy) const
{
    if (frameW <= 0 || frameH <= 0 || outW <= 0 || outH <= 0)
        return false;
    const SDL_FRect r = WholeFrameRect(frameW, frameH, outW, outH, letterbox);
    if (r.w <= 0.0f || r.h <= 0.0f)
        return false;
    *fx = (x * pixelsX - r.x) * static_cast<float>(frameW) / r.w;
    *fy = (y * pixelsY - r.y) * static_cast<float>(frameH) / r.h;
    return true;
}

bool FramePlacement::ToWindow(float fx, float fy, float* x, float* y) const
{
    if (frameW <= 0 || frameH <= 0 || outW <= 0 || outH <= 0)
        return false;
    const SDL_FRect r = WholeFrameRect(frameW, frameH, outW, outH, letterbox);
    if (r.w <= 0.0f || r.h <= 0.0f)
        return false;
    *x = (r.x + fx * r.w / static_cast<float>(frameW)) / pixelsX;
    *y = (r.y + fy * r.h / static_cast<float>(frameH)) / pixelsY;
    return true;
}

bool ParseBackendKind(const char* text, BackendKind* kind)
{
    const std::string s = Lower(text);
    if (s == "auto")
        *kind = BackendKind::Auto;
    else if (s == "gpu")
        *kind = BackendKind::Gpu;
    else if (s == "classic")
        *kind = BackendKind::Classic;
    else
        return false;
    return true;
}

bool ParseFilter(const char* text, Filter* filter)
{
    const std::string s = Lower(text);
    if (s == "nearest")
        *filter = Filter::Nearest;
    else if (s == "sharp")
        *filter = Filter::Sharp;
    else if (s == "smooth")
        *filter = Filter::Smooth;
    else if (s == "fsr")
        *filter = Filter::Fsr;
    else if (s == "nis")
        *filter = Filter::Nis;
    else
        return false;
    return true;
}

bool ParseSharpness(const char* text, float* sharpness)
{
    const std::string s = Lower(text);
    if (s.empty())
        return false;
    char* end = nullptr;
    const float v = std::strtof(s.c_str(), &end);
    if (end != s.c_str() + s.size() || !(v >= 0.0f && v <= 1.0f))
        return false;
    *sharpness = v;
    return true;
}

const char* BackendKindName(BackendKind kind)
{
    switch (kind) {
    case BackendKind::Auto:
        return "auto";
    case BackendKind::Gpu:
        return "gpu";
    case BackendKind::Classic:
        return "classic";
    }
    return "classic";
}

const char* FilterName(Filter filter)
{
    switch (filter) {
    case Filter::Nearest:
        return "nearest";
    case Filter::Sharp:
        return "sharp";
    case Filter::Smooth:
        return "smooth";
    case Filter::Fsr:
        return "fsr";
    case Filter::Nis:
        return "nis";
    }
    return "nearest";
}

void SetBackend(BackendKind kind)
{
    State& s = S();
    s.requested = kind;
    if (HasTarget())
        StartBackend(kind);
}

BackendKind ActiveBackend() { return S().active; }

std::string Device() { return S().backend ? S().backend->DeviceName() : "none"; }

BackendKind ToggleBackend()
{
    SetBackend(S().active == BackendKind::Gpu ? BackendKind::Classic : BackendKind::Gpu);
    return S().active;
}

void SetFilter(Filter filter) { S().filter = filter; }

Filter CurrentFilter() { return S().filter; }

Filter NextFilter()
{
    constexpr Filter kAll[] = { Filter::Sharp, Filter::Fsr, Filter::Nis, Filter::Smooth, Filter::Nearest };
    size_t at = 0;
    while (at < std::size(kAll) && kAll[at] != S().filter)
        at++;
    SetFilter(kAll[(at + 1) % std::size(kAll)]);
    return S().filter;
}

void SetSharpness(float sharpness)
{
    S().sharpness = sharpness > 1.0f ? 1.0f : sharpness >= 0.0f ? sharpness
                                                                : 0.0f;
}

float CurrentSharpness() { return S().sharpness; }

void SetVSync(bool on) { S().vsync = on; }

bool VSync() { return S().vsync; }

bool ToggleVSync()
{
    State& s = S();
    s.vsync = !s.vsync;
    SetBackend(s.requested);
    return s.vsync;
}

void SetPresentTarget(SDL_Window* window)
{
    State& s = S();
    if (s.window == window)
        return;
    StopBackend();
    s.active = BackendKind::Classic;
    s.window = window;
    s.presentThread = window ? std::this_thread::get_id() : std::thread::id {};
    if (s.window)
        SDL_SetWindowFullscreen(s.window, s.fullscreen);
    if (HasTarget())
        StartBackend(s.requested);
}

void SetScreenSize(int w, int h)
{
    S().screen.cx = w;
    S().screen.cy = h;
}

void SetWindowScale(int scale) { S().scale = scale >= 1 ? scale : 1; }

int WindowScale() { return S().scale; }

SIZE ScreenSize()
{
    const State& s = S();
    if (s.fullscreen && s.mode.cx > 0 && s.mode.cy > 0)
        return s.mode;
    return s.screen;
}

void SetDesktopSize(int w, int h)
{
    S().desktop.cx = w;
    S().desktop.cy = h;
}

void SetWindowUnit(float unit) { S().unit = unit >= 1.0f ? unit : 1.0f; }

float WindowUnit() { return S().unit; }

SIZE DesktopSize()
{
    const State& s = S();
    if (s.desktop.cx > 0 && s.desktop.cy > 0)
        return s.desktop;
    return ScreenSize();
}

void SetFullscreen(bool fullscreen)
{
    State& s = S();
    s.fullscreen = fullscreen;
    if (s.window)
        SDL_SetWindowFullscreen(s.window, fullscreen);
}

void SetDisplayMode(int w, int h)
{
    State& s = S();
    if (w > 0 && h > 0) {
        s.mode.cx = w;
        s.mode.cy = h;
        SetFullscreen(true);
        return;
    }
    s.mode.cx = 0;
    s.mode.cy = 0;
    SetFullscreen(false);
}

void WindowToFrame(float x, float y, float* fx, float* fy)
{
    const State& s = S();
    const float unit = s.unit;
    if (compose::WindowToFrame(*RegionsSnapshot(), x * unit, y * unit, fx, fy))
        return;
    if (s.backend && s.backend->WindowToFrame(x, y, fx, fy))
        return;
    *fx = x * unit / static_cast<float>(s.scale);
    *fy = y * unit / static_cast<float>(s.scale);
}

void FrameToWindow(float fx, float fy, float* x, float* y)
{
    const State& s = S();
    const float unit = s.unit;
    if (compose::FrameToWindow(*RegionsSnapshot(), fx, fy, x, y)) {
        *x /= unit;
        *y /= unit;
        return;
    }
    if (s.backend && s.backend->FrameToWindow(fx, fy, x, y))
        return;
    *x = fx * static_cast<float>(s.scale) / unit;
    *y = fy * static_cast<float>(s.scale) / unit;
}

void SetRegions(std::vector<compose::Region> regions)
{
    auto list = std::make_shared<const std::vector<compose::Region>>(std::move(regions));
    State& s = S();
    std::lock_guard<std::mutex> lock(s.regionsMutex);
    s.regions.swap(list);
}

std::shared_ptr<const std::vector<compose::Region>> Regions() { return RegionsSnapshot(); }

bool FrameSize(int* w, int* h)
{
    const State& s = S();
    if (s.backend && s.backend->FrameSize(w, h))
        return true;
    const auto regions = RegionsSnapshot();
    if (regions->empty())
        return false;
    LONG right = 0;
    LONG bottom = 0;
    for (const compose::Region& r : *regions) {
        right = std::max(right, r.frame.right);
        bottom = std::max(bottom, r.frame.bottom);
    }
    *w = right;
    *h = bottom;
    return true;
}

void CountFrame()
{
    State& s = S();
    if (!s.uncounted)
        s.frames++;
}

void Present(const uint32_t* xrgb, int width, int height, int pitchBytes)
{
    State& s = S();
    s.dirty = false;
    CountFrame();

    if (!s.backend || width <= 0 || height <= 0)
        return;
    {
        const frame_times::Scope timed(frame_times::Part::Present);
        DrawFrame(xrgb, width, height, pitchBytes, false);
    }
    frame_times::EndFrame();
}

int SkippedFrames() { return S().skipped; }

bool ReadbackPresented(std::vector<uint32_t>* xrgb, int* width, int* height)
{
    State& s = S();
    const uint32_t* pixels = nullptr;
    int w = 0;
    int h = 0;
    int pitch = 0;
    if (!s.backend || !PrimaryFrame(&pixels, &w, &h, &pitch))
        return false;
    if (!DrawFrame(pixels, w, h, pitch, true) || !s.backend)
        return false;
    return s.backend->Readback(xrgb, width, height);
}

void MarkPrimaryDirty() { S().dirty = true; }

void PresentIfDirty()
{
    State& s = S();
    cards::Expire();
    if (!s.dirty)
        return;
    const uint32_t* pixels = nullptr;
    int width = 0;
    int height = 0;
    {
        std::lock_guard<std::mutex> lock(s.primaryMutex);
        if (s.primary) {
            pixels = s.primary->data();
            width = s.primaryWidth;
            height = s.primaryHeight;
        }
    }
    if (!pixels) {
        s.dirty = false;
        return;
    }
    Present(pixels, width, height, width * 4);
}

uint64_t HashPrimary()
{
    State& s = S();
    std::lock_guard<std::mutex> lock(s.primaryMutex);
    if (!s.primary)
        return kFnvOffset;
    return Fnv1a(kFnvOffset, s.primary->data(), s.primary->size() * sizeof(uint32_t));
}

int PresentedFrames() { return S().frames; }

void SetUncounted(bool uncounted) { S().uncounted = uncounted; }

void SwapPrimary(std::vector<uint32_t>& front, std::vector<uint32_t>& back)
{
    std::lock_guard<std::mutex> lock(S().primaryMutex);
    std::swap(front, back);
}

bool OnPresentThread()
{
    const std::thread::id thread = S().presentThread;
    return thread == std::thread::id {} || thread == std::this_thread::get_id();
}

void SetPrimary(const std::vector<uint32_t>* pixels, int width, int height)
{
    State& s = S();
    std::lock_guard<std::mutex> lock(s.primaryMutex);
    s.primary = pixels;
    s.primaryWidth = pixels ? width : 0;
    s.primaryHeight = pixels ? height : 0;
}

const std::vector<uint32_t>* Primary() { return S().primary; }

bool PrimaryFrame(const uint32_t** pixels, int* width, int* height, int* pitchBytes)
{
    State& s = S();
    std::lock_guard<std::mutex> lock(s.primaryMutex);
    if (!s.primary || s.primaryWidth <= 0 || s.primaryHeight <= 0
        || s.primary->size() < static_cast<size_t>(s.primaryWidth) * static_cast<size_t>(s.primaryHeight))
        return false;
    *pixels = s.primary->data();
    *width = s.primaryWidth;
    *height = s.primaryHeight;
    *pitchBytes = s.primaryWidth * 4;
    return true;
}

namespace testing {

    void SetProbeExe(const char* exe)
    {
        State& s = S();
        s.probeExe = exe ? exe : "";
        s.probed = false;
        s.probeOk = false;
        s.probeWhy.clear();
    }

    std::string LastFallbackReason() { return S().fallback; }

    void ForgetGpuLoss()
    {
        State& s = S();
        s.gpuLost = false;
        s.rebuilt = false;
    }

    void UseOffscreen(int w, int h)
    {
        State& s = S();
        StopBackend();
        s.active = BackendKind::Classic;
        s.offscreenWidth = w > 0 && h > 0 ? w : 0;
        s.offscreenHeight = w > 0 && h > 0 ? h : 0;
        if (HasTarget())
            StartBackend(s.requested);
    }

}

}

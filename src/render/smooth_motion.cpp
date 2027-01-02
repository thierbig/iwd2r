#define NOMINMAX
#include "render/smooth_motion.h"

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <deque>
#include <mutex>

#include "CBaldurChitin.h"
#include "CCacheStatus.h"
#include "CGameArea.h"
#include "CGameObject.h"
#include "CInfGame.h"
#include "CInfinity.h"
#include "CScreenWorld.h"
#include "CUIManager.h"
#include "CVidMode.h"
#include "compat/msvc_rand.h"
#include "platform/frame_gate.h"
#include "platform/limb_motion.h"
#include "platform/present.h"
#include "platform/replay.h"
#include "platform/smooth_motion.h"
#include "platform/window.h"
#include "render/panel_cover.h"
#include "render/world_zoom.h"

#ifdef IWD2R_IWD2EE
#include "Iwd2eeSeam.h"
#include "Iwd2eeUi.h"
#endif

extern CBaldurChitin* g_pBaldurChitin;

namespace render::smooth_motion {

namespace motion = platform::smooth_motion;

namespace {

    constexpr double kExact = 10000; // CInfinity::m_ptCurrentPosExact's unit
    // What moves this near the view counts as in it.
    constexpr LONG kMargin = 300;

    // Whether a frame has glided since the start. It stays, so that a frame
    // under way when the option goes off is drawn to its end as it began.
    std::atomic<bool> g_everDrawn { false };

    // The ticks: the AI thread begins them, the main thread reads them.
    std::mutex g_clockLock;
    motion::TickClock g_clock;

    motion::TickClock Clock()
    {
        const std::lock_guard<std::mutex> lock(g_clockLock);
        return g_clock;
    }

    double Now()
    {
        return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now().time_since_epoch()).count();
    }

    // The main thread's alone from here on.
    struct State {
        motion::Tracks things;
        motion::Tracks view;
        motion::Pacer pacer;

        // The frame being drawn, or the last one.
        int64_t tick = 0;
        double tau = 0;
        double until = 0; // when the last thing in it has arrived
        bool extra = false;
        double began = 0;

        // The own frame of the tick: the engine's view of the world in it.
        const CGameArea* pArea = nullptr;
        const CInfinity* pInfinity = nullptr;
        CRect port;
        motion::Place real;
        CPoint current; // nCurrentX and nCurrentY
        unsigned int seed = 0; // rand's state when it began

        struct Held {
            CPoint pos;
            LONG posZ;
        };
        std::deque<Held> spots; // what Drawn gave out in this frame

        motion::Place corner; // the view as drawn
        bool viewed = false; // it is set in this frame
        double refresh = 1000.0 / 60;
        double asked = -1e9; // when the screen's rate was read
    };
    State g;
    // Set while a frame of the world is drawn, on the thread that draws it.
    thread_local bool t_drawing = false;
    // The one CInfinity whose tiles stand elsewhere (Moved).
    std::atomic<const CInfinity*> g_moved { nullptr };

    int EnvNumber(const char* name, int most)
    {
        const char* const text = std::getenv(name);
        return text != nullptr ? std::clamp(std::atoi(text), 0, most) : 0;
    }

    // IWD2R_SMOOTH_TRACE=<file>: a line for each frame and for each thing on
    // its way, with the logic's place and the drawn one.
    std::FILE* Trace()
    {
        static std::FILE* const file = [] {
            const char* const name = std::getenv("IWD2R_SMOOTH_TRACE");
            return name != nullptr && *name != '\0' ? std::fopen(name, "w") : nullptr;
        }();
        return file;
    }

    void Begin(bool extra, int64_t tick, double tau)
    {
        g.extra = extra;
        g.tick = tick;
        g.tau = std::max(tau, g.tau);
        g.until = 0;
        g.viewed = false;
        g.spots.clear();
        g.began = Now();
        g_everDrawn = true;
        t_drawing = true;
        if (std::FILE* const out = Trace()) {
            std::fprintf(out, "frame %s tick %lld tau %.3f ms %.2f\n", extra ? "extra" : "own", static_cast<long long>(tick), g.tau, g.began);
        }
    }

    double Refresh()
    {
        // IWD2R_SMOOTH_HZ=<n>: as if the screen had n pictures a second.
        static const int hz = EnvNumber("IWD2R_SMOOTH_HZ", 1000);
        const double now = Now();
        if (now - g.asked > 2000) {
            g.asked = now;
            g.refresh = 1000 / (hz >= 20 ? hz : platform::window::RefreshRate());
        }
        return g.refresh;
    }

    // What an extra frame needs besides time. The engine draws the last
    // picture's area again, so nothing about it may have changed.
    bool Possible()
    {
        const CScreenWorld* const pWorld = g_pBaldurChitin->m_pEngineWorld;
        if (g_pChitin->field_1932 || !g_pChitin->m_bEngineActive || g_pChitin->m_bReInitializing || g_pChitin->m_bDisplayStale
            || g_pChitin->pActiveEngine != pWorld || g_pChitin->cVideo.Is3dAccelerated() || g_pChitin->m_nNextFullscreen != g_pChitin->m_bFullscreen
            || g_pChitin->cDimm.m_bCDSwitchActivated || g_pChitin->cProgressBar.m_bProgressBarActivated || CCacheStatus::dword_8D0BA8) {
            return false;
        }
        CGameArea* const pArea = g_pBaldurChitin->GetObjectGame()->GetVisibleArea();
        if (pArea == nullptr || pArea != g.pArea || !pArea->m_bAreaLoaded || pArea->m_firstRender != 0) {
            return false;
        }
        const CInfinity& infinity = *pArea->GetInfinity();
        return &infinity == g.pInfinity && infinity.rViewPort == g.port && !infinity.m_bResizedViewPort && !infinity.bRefreshVRamRect && !infinity.m_bRenderMessage;
    }

}

bool ParseOption(const std::string& text, bool* on)
{
    std::string word(text);
    std::transform(word.begin(), word.end(), word.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
    *on = word == "on" || word == "1";
    return *on || word == "off" || word == "0";
}

void SetOn(bool on)
{
    motion::SetOn(on);
    g = {};
    g_moved = nullptr;
}

// Never switched on, nothing but that is looked at.
bool Drawing() { return g_everDrawn && t_drawing; }

Spot Drawn(const CGameObject& object)
{
    if (!Drawing()) {
        return { object.m_pos, object.m_posZ };
    }
    const motion::Place real { static_cast<double>(object.m_pos.x), static_cast<double>(object.m_pos.y), static_cast<double>(object.m_posZ) };
    const auto kind = object.m_objectType == CGameObject::TYPE_SPRITE ? motion::Tracks::Kind::Creature : motion::Tracks::Kind::Other;
    const motion::Place at = g.things.At(object.m_id, object.m_pArea, kind, g.tick, g.tau, real);
    const auto whole = [](double v) { return static_cast<LONG>(std::floor(v + 0.5)); };
    const State::Held& held = g.spots.emplace_back(State::Held { CPoint(whole(at.x), whole(at.y)), whole(at.z) });
    const Spot spot { held.pos, held.posZ };
    const double end = g.things.End(object.m_id);
    if (end > g.tau && g.pInfinity != nullptr) {
        CRect near(CPoint(static_cast<LONG>(g.corner.x), static_cast<LONG>(g.corner.y)), CSize(g.port.Width(), g.port.Height()));
        near.InflateRect(kMargin, kMargin);
        if (near.PtInRect(spot.pos)) {
            g.until = std::max(g.until, end);
        }
    }
    if (std::FILE* const out = Trace(); out != nullptr && end >= static_cast<double>(g.tick)) {
        std::fprintf(out, "  object %d type %d logic %d,%d,%d drawn %.3f,%.3f,%.3f\n", static_cast<int>(object.m_id), object.m_objectType,
            static_cast<int>(object.m_pos.x), static_cast<int>(object.m_pos.y), static_cast<int>(object.m_posZ), at.x, at.y, at.z);
    }
    return spot;
}

CPoint Lag(const CGameObject& object)
{
    if (!Drawing()) {
        return CPoint(0, 0);
    }
    const CPoint at = Drawn(object).pos;
    return CPoint(at.x - object.m_pos.x, at.y - object.m_pos.y);
}

Frame::Frame()
{
    if (!motion::On()) {
        return;
    }
    m_mine = true;
    const motion::TickClock clock = Clock();
    const double now = Now();
    g.seed = iwd2r_rand_state();
    // Without a clock (replay) a tick's own frame is its first moment.
    Begin(false, clock.Tick(), platform::replay::Active() ? static_cast<double>(clock.Tick()) : clock.Tau(now));
    g.pacer.Own(now, clock, Refresh());
}

Frame::Frame(double tau)
    : m_mine(true)
{
    Begin(true, g.tick, tau);
}

Frame::~Frame()
{
    if (!m_mine) {
        // Switched off while playing: this frame has set the tiles up again.
        g_moved = nullptr;
        return;
    }
    t_drawing = false;
    if (g.viewed) {
        // The rules see the view as the engine has it.
        CInfinity* const pInfinity = const_cast<CInfinity*>(g.pInfinity);
        const bool moved = g.extra || pInfinity->nCurrentX != g.current.x || pInfinity->nCurrentY != g.current.y;
        pInfinity->nCurrentX = g.current.x;
        pInfinity->nCurrentY = g.current.y;
        g_moved = moved ? pInfinity : nullptr;
    }
    const double now = Now();
    if (g.extra) {
        g.pacer.Extra(g.began, now);
    } else {
        g.pacer.OwnDone(now - g.began);
        g.pArea = g.viewed ? g_pBaldurChitin->GetObjectGame()->GetVisibleArea() : nullptr;
    }
    if (std::FILE* const out = Trace()) {
        std::fprintf(out, "  done %.2f limbs %d\n", now - g.began, platform::limb_motion::TakeCount());
    }
}

bool Extra() { return Drawing() && g.extra; }

void Moment(int64_t* tick, double* tau)
{
    *tick = g.tick;
    *tau = g.tau;
}

void GoesOn(double until) { g.until = std::max(g.until, until); }

void View(const CInfinity& infinity, INT& x, INT& y)
{
    if (!Drawing()) {
        return;
    }
    if (!g.extra) {
        const CRect port = infinity.rViewPort;
        // Another view of the world, or one that is shaken: no way leads there.
        if (g.pInfinity != &infinity || g.port != port || infinity.m_bScreenShake) {
            g.view.Clear();
        }
        g.pInfinity = &infinity;
        g.port = port;
        g.current = CPoint(x, y);
        const auto exact = [](LONG at, INT whole) { return std::floor(at / kExact) == whole ? at / kExact : static_cast<double>(whole); };
        g.real = { exact(infinity.m_ptCurrentPosExact.x, x), exact(infinity.m_ptCurrentPosExact.y, y), 0 };
    }
    g.corner = g.view.At(0, &infinity, motion::Tracks::Kind::View, g.tick, g.tau, g.real);
    g.viewed = true;
    g.until = std::max(g.until, g.view.End(0));
    // Whole pixels, as the engine has them; the sum above may be a hair short.
    x = static_cast<INT>(std::floor(g.corner.x + 1e-6));
    y = static_cast<INT>(std::floor(g.corner.y + 1e-6));
    if (std::FILE* const out = Trace()) {
        std::fprintf(out, "  view logic %.3f,%.3f drawn %.3f,%.3f\n", g.real.x, g.real.y, g.corner.x, g.corner.y);
    }
}

void Corner(const CInfinity& infinity, double& x, double& y)
{
    if (Drawing() && g.viewed && g.pInfinity == &infinity) {
        x = g.corner.x;
        y = g.corner.y;
    }
}

CPoint Lag(const CInfinity& infinity)
{
    return Drawing() && g.viewed && g.pInfinity == &infinity ? CPoint(infinity.nNewX - infinity.nCurrentX, infinity.nNewY - infinity.nCurrentY) : CPoint(0, 0);
}

bool Moved(const CInfinity& infinity) { return g_moved.load() == &infinity; }

Update::Update()
{
    // Held with the option off too: it can be switched on while this update is
    // under way, and no extra frame may run beside it then.
    const double now = Now();
    motion::Gate().lock();
    const std::lock_guard<std::mutex> lock(g_clockLock);
    g_clock.Begin(now, 1000 / CChitin::TIMER_UPDATES_PER_SECOND);
}

Update::~Update()
{
    motion::Gate().unlock();
}

// CScreenWorld::TimerSynchronousUpdate's drawing once more, without what it
// counts and moves on.
void Draw(double tau)
{
    CScreenWorld* const pWorld = g_pBaldurChitin->m_pEngineWorld;
    CGameArea* const pArea = g_pBaldurChitin->GetObjectGame()->GetVisibleArea();
    CVidMode* const pVidMode = pWorld->pVidMode;
    // The dice of the own frame: what they shape (lightning, blood) looks the
    // same until the next one, and the engine's go on from where they were.
    const unsigned int seed = iwd2r_rand_state();
    iwd2r_srand(g.seed);
    platform::present::SetUncounted(true);
    {
        const Frame frame(tau);
        pWorld->GetManager()->Render();
        {
            render::panel_cover::Cover cover(pVidMode, 0);
            render::world_zoom::Frame zoom(pArea, pVidMode);
            pVidMode->EnableScissoring();
            pArea->Render(pVidMode, 0);
            pVidMode->DisableScissoring();
        }
#ifdef IWD2R_IWD2EE
        IWD2EE_SEAM(0x68DFB6, "IEex_Gui_State.lua:2092", iwd2ee::DrawIndicators(pVidMode));
        IWD2EE_SEAM(0x68DFB6, "IEex_Gui_State.lua:1373", iwd2ee::DrawSpellInfo(pWorld));
#endif
        pVidMode->Flip(TRUE);
    }
    platform::present::SetUncounted(false);
    iwd2r_srand(seed);
}

void Between()
{
    if (!motion::On() || g.until <= g.tau || platform::replay::Active()) {
        return;
    }
    const motion::TickClock clock = Clock();
    if (clock.Tick() != g.tick || !g.pacer.Due(Now(), clock)) {
        return;
    }
    // An update under way draws nothing in between; the next one waits.
    const std::unique_lock<std::mutex> gate(motion::Gate(), std::try_to_lock);
    if (!gate.owns_lock() || !Possible() || Clock().Tick() != g.tick || !platform::frame_gate::Begin()) {
        return;
    }
    g_pChitin->m_bInSynchronousUpdate = TRUE;
    Draw(clock.Tau(Now()));
    g_pChitin->m_bInSynchronousUpdate = FALSE;
    platform::frame_gate::End();
}

void ReplayFrames()
{
    if (!motion::On() || !platform::replay::Active()) {
        return;
    }
    static const int frames = EnvNumber("IWD2R_SMOOTH_FRAMES", 16);
    const std::unique_lock<std::mutex> gate(motion::Gate(), std::try_to_lock);
    for (int i = 1; i <= frames && gate.owns_lock() && g.until > g.tau && Possible(); i++) {
        Draw(static_cast<double>(g.tick) + static_cast<double>(i) / (frames + 1));
    }
}

}

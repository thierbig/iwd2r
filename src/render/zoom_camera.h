// The arithmetic of the camera zoom (render/world_zoom.h), free of the engine
// so that tests/test_zoom_camera.cpp can run it alone.
//
// At zoom z one world pixel is z frame pixels, so a view of W frame pixels
// shows W / z of the world. "Seen" is the world position of the view's top
// left corner at that zoom, "plain" the one the same view has at zoom 1: both
// have the middle of the screen over the same point of the world. The game's
// rules only ever get the plain one.
#ifndef IWD2R_RENDER_ZOOM_CAMERA_H_
#define IWD2R_RENDER_ZOOM_CAMERA_H_

#include <algorithm>
#include <cmath>

namespace render::zoom_camera {

// One axis of the view.
struct Axis {
    double view = 0; // the frame pixels of the view that no panel is on
    double middle = 0; // the middle of the screen, from the view's edge
    double area = 0; // the map's size
    bool centred = false; // the original centres a map smaller than the view
};

// The world the view shows at z.
inline int Shown(double view, double z) { return static_cast<int>(std::floor(view / z + 1e-6)); }

inline double Seen(const Axis& a, double plain, double z) { return plain + a.middle * (1 - 1 / z); }
inline double Plain(const Axis& a, double seen, double z) { return seen - a.middle * (1 - 1 / z); }

// Kept on the map; one smaller than the view is put in its middle.
inline double KeepSeen(const Axis& a, double seen, double z)
{
    const double room = a.area - a.view / z;
    return room < 0 ? room / 2 : std::clamp(seen, 0.0, room);
}

// As CInfinity::SetViewPosition has it at zoom 1.
inline int KeepPlain(const Axis& a, double plain)
{
    const int at = static_cast<int>(std::floor(plain + 1e-3));
    const int room = static_cast<int>(a.area - a.view);
    if (at > room || room < 0) {
        return room >= 0 ? room : a.centred ? room >> 1
                                            : 0;
    }
    return std::max(at, 0);
}

// The plain position once the zoom went from one to another with the world
// under the frame's pixel point in place.
inline double About(const Axis& a, double plain, double from, double to, double point)
{
    return plain + (point - a.middle) * (1 / from - 1 / to);
}

// The least zoom at which the map still fills the view both ways, never above
// 1: a map smaller than the view at 1 is not zoomed out at all.
inline double FullView(const Axis& x, const Axis& y)
{
    return std::min(1.0, std::max(x.view / x.area, y.view / y.area));
}

constexpr double kNotch = 1.12;

// One notch of the wheel. The stops are the powers of kNotch, so 1 is always
// one of them; a stop within half a notch is passed over.
inline double Notch(double zoom, bool in, double least, double most)
{
    const double at = std::log(zoom) / std::log(kNotch);
    double stop = in ? std::ceil(at + 0.5 - 1e-6) : std::floor(at - 0.5 + 1e-6);
    if ((at < -1e-6 && stop > 0) || (at > 1e-6 && stop < 0)) {
        stop = 0;
    }
    return std::clamp(stop == 0 ? 1.0 : std::pow(kNotch, stop), least, most);
}

constexpr double kEaseMs = 150;

// Between two zooms after ms: quick at first, then slower.
inline double Ease(double from, double to, double ms)
{
    if (ms >= kEaseMs) {
        return to;
    }
    const double left = 1 - std::max(ms, 0.0) / kEaseMs;
    return from * std::pow(to / from, 1 - left * left * left);
}

}

#endif

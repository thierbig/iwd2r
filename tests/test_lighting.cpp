// Dynamic light (platform/lighting.h): the arithmetic, and the presenter's lit
// world.
#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "gpu_video.h"
#include "platform/light_sources.h"
#include "platform/light_walls.h"
#include "platform/lighting.h"
#include "platform/present.h"
#include "platform/present_backend.h"
#include "platform/world_view.h"

#include <SDL3/SDL.h>

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <memory>
#include <string>
#include <utility>
#include <vector>

namespace lighting = platform::lighting;
namespace pack = platform::creature_pack;
namespace present = platform::present;
namespace world_view = platform::world_view;

namespace {

// A w x h drawing of one colour, with its middle at (20, 30).
pack::Cell Drawing(int w, int h, uint32_t rgb, pack::Blend blend)
{
    pack::Cell c;
    c.x = 20;
    c.y = 30;
    c.frame.width1 = w;
    c.frame.height1 = h;
    c.frame.centerX1 = w / 2;
    c.frame.centerY1 = h / 2;
    c.original.assign(static_cast<size_t>(w * h), 1);
    c.palette.assign(256, 0);
    c.palette[1] = rgb;
    c.key = 0x0000FF00;
    c.blend = blend;
    return c;
}

struct Texel {
    float r, g, b, air;
};
Texel At(const lighting::Map& map, int x, int y)
{
    const uint16_t* const p = map.light.data() + static_cast<size_t>(y / lighting::Map::kCell * map.width + x / lighting::Map::kCell) * 4;
    return { lighting::FromHalf(p[0]), lighting::FromHalf(p[1]), lighting::FromHalf(p[2]), lighting::FromHalf(p[3]) };
}

int Red(uint32_t rgb) { return static_cast<int>(rgb >> 16 & 0xFF); }

}

TEST_CASE("a light falls off to nothing at its radius", "[lighting]")
{
    CHECK(lighting::Falloff(0) == 1);
    CHECK(lighting::Falloff(1) == 0);
    CHECK(lighting::Falloff(4) == 0);
    float last = 1;
    for (int i = 1; i <= 100; i++) {
        const float now = lighting::Falloff(static_cast<float>(i) / 100);
        CHECK(now < last);
        last = now;
    }
    // No edge there: the last tenth of the way has next to nothing.
    CHECK(lighting::Falloff(0.81f) < 0.01f);
}

TEST_CASE("many lights together do not get endlessly bright", "[lighting]")
{
    CHECK(lighting::Together(0) == 0);
    CHECK(lighting::Together(1) == 1);
    float last = 0;
    for (int i = 1; i <= 200; i++) {
        const float now = lighting::Together(static_cast<float>(i) / 20);
        CHECK(now > last);
        last = now;
    }
    CHECK(last < 2.3f);
}

TEST_CASE("a flame flickers gently and on its own", "[lighting]")
{
    float least = 2;
    float most = 0;
    float step = 0;
    float apart = 0;
    for (int i = 0; i < 6000; i++) {
        const double t = i / 60.0;
        const float now = lighting::Burn(lighting::Way::Flame, 5, t);
        least = std::min(least, now);
        most = std::max(most, now);
        step = std::max(step, std::fabs(lighting::Burn(lighting::Way::Flame, 5, t + 1 / 60.0) - now));
        apart = std::max(apart, std::fabs(lighting::Burn(lighting::Way::Flame, 6, t) - now));
    }
    CHECK(least > 0.8f);
    CHECK(most < 1.2f);
    CHECK(most - least > 0.1f);
    CHECK(step < 0.04f);
    CHECK(apart > 0.1f);
    CHECK(lighting::Burn(lighting::Way::Flame, 5, 3.25) == lighting::Burn(lighting::Way::Flame, 5, 3.25));
}

TEST_CASE("the areas' fires are known by their animations", "[lighting]")
{
    for (const char* name : { "TORCH_L2", "TORCH_LR", "TORCH_LY", "TORCH_SY", "TORCH_SR", "FIRE_1", "FIRE_2B", "FIRE_3", "FIRE_3GS", "FIRE_4", "FPIT1S", "COALS1" }) {
        INFO(name);
        const lighting::Source* const source = lighting::FindSource(name);
        REQUIRE(source != nullptr);
        CHECK(source->radius > 0);
        CHECK(source->colour.r > source->colour.b);
    }
    const lighting::Source* const green = lighting::FindSource("FIRE_1GR");
    REQUIRE(green != nullptr);
    CHECK(green->colour.g > green->colour.r);
    // FIREBRN is the fire under a FIRE_4, which has its light already.
    for (const char* name : { "", "FIREBRN", "SMOKE", "STEAM1", "RIPPLE_2", "1000MS1", "6103SK1" })
        CHECK(lighting::FindSource(name) == nullptr);
}

TEST_CASE("a lamp burns stiller than a flame, and magic slower", "[lighting]")
{
    const auto swing = [](lighting::Way way, double step) {
        float most = 0;
        for (int i = 0; i < 3000; i++)
            most = std::max(most, std::fabs(lighting::Burn(way, 9, i * 0.1 + step) - lighting::Burn(way, 9, i * 0.1)));
        return most;
    };
    CHECK(swing(lighting::Way::Lamp, 3) < 0.1f);
    CHECK(swing(lighting::Way::Flame, 3) > 0.12f);
    CHECK(swing(lighting::Way::Magic, 3) > 0.12f);
    CHECK(swing(lighting::Way::Magic, 0.05) < swing(lighting::Way::Flame, 0.05) / 2);
}

TEST_CASE("the numbered animations have their own lights", "[lighting]")
{
    // A name that begins another one's must not take its light.
    const auto colour = [](const char* name) {
        const lighting::Source* const source = lighting::FindSource(name);
        REQUIRE(source != nullptr);
        return source->colour;
    };
    CHECK(colour("6302MS7").b > colour("6302MS7").r); // the cold flames
    CHECK(colour("6302MS3").r > colour("6302MS3").b);
    CHECK(colour("FIRE_3GS").g > colour("FIRE_3").g);
    CHECK(colour("6400MS5").b > colour("6400MS5").g);
    CHECK(lighting::FindSource("1107MS1")->way == lighting::Way::Lamp);
    CHECK(lighting::FindSource("1107MS6")->way == lighting::Way::Flame);
    for (const char* name : { "6302M", "6400MS1", "5202P01", "4101MS1", "6103MS2" })
        CHECK(lighting::FindSource(name) == nullptr);
}

TEST_CASE("painted lamps are known by their area", "[lighting]")
{
    const std::vector<lighting::Painted> house = lighting::PaintedIn("AR1003");
    CHECK(house.size() == 9);
    size_t all = 0;
    for (int i = 1000; i < 7000; i++) {
        for (const lighting::Painted& p : lighting::PaintedIn("AR" + std::to_string(i))) {
            all++;
            REQUIRE(p.source != nullptr);
            CHECK(p.source->radius > 50);
            CHECK(p.x > 0);
            CHECK(p.y > 0);
        }
    }
    CHECK(all == 264);
    CHECK(lighting::PaintedIn("AR2000").empty());
    CHECK(lighting::PaintedIn("").empty());
}

namespace {

// 40 x 40 squares of floor with a wall along row 20, whose face is painted on
// the 8 rows over it.
struct Room {
    static constexpr int kSide = 40;
    std::vector<lighting::Ground> ground = std::vector<lighting::Ground>(kSide * kSide, lighting::Ground::Open);
    std::vector<std::vector<POINT>> polygons;
    lighting::Ground& At(int x, int y) { return ground[static_cast<size_t>(y * kSide + x)]; }
    Room()
    {
        for (int x = 0; x < kSide; x++)
            At(x, 20) = lighting::Ground::Solid;
        polygons.push_back({ { 0, 12 * 12 }, { 640, 12 * 12 }, { 640, 20 * 12 }, { 0, 20 * 12 } });
    }
    lighting::Walls Make() const { return lighting::MakeWalls(kSide, kSide, ground, polygons); }
};
float AtSquare(const lighting::Reach& reach, int x, int y) { return reach.At((static_cast<float>(x) + 0.5f) * 16, (static_cast<float>(y) + 0.5f) * 12); }

}

TEST_CASE("a wall stops light", "[lighting]")
{
    const lighting::Walls walls = Room().Make();
    // From the front: the floor there and the wall's face are lit, the floor
    // behind it is not.
    const lighting::Reach front = lighting::Spread(walls, 20 * 16, 24 * 12, 300, 0);
    CHECK(AtSquare(front, 20, 25) > 0.95f);
    CHECK(AtSquare(front, 26, 28) > 0.95f);
    CHECK(AtSquare(front, 20, 15) > 0.95f);
    CHECK(AtSquare(front, 20, 9) < 0.05f);
    // From behind: that floor is lit, the face and the front are not.
    const lighting::Reach behind = lighting::Spread(walls, 20 * 16, 8 * 12, 300, 0);
    CHECK(AtSquare(behind, 20, 9) > 0.95f);
    CHECK(AtSquare(behind, 20, 16) < 0.05f);
    CHECK(AtSquare(behind, 20, 24) < 0.05f);
    // What comes through all the same.
    CHECK(AtSquare(lighting::Spread(walls, 20 * 16, 8 * 12, 300, 0.25f), 20, 24) > 0.2f);
}

TEST_CASE("the edge of a wall's shadow is soft", "[lighting]")
{
    const lighting::Reach front = lighting::Spread(Room().Make(), 20 * 16, 24 * 12, 300, 0);
    float last = front.At(320, 8 * 12);
    for (int y = 8 * 12; y < 26 * 12; y++) {
        const float now = front.At(320, static_cast<float>(y));
        CHECK(std::fabs(now - last) < 0.06f);
        last = now;
    }
    // A row at once is the same as its points.
    std::vector<float> row(100);
    front.Row(103, 150, 4, 100, row.data());
    for (int i = 0; i < 100; i++)
        CHECK(std::fabs(row[static_cast<size_t>(i)] - front.At(103 + 4 * static_cast<float>(i), 150)) < 0.001f);
}

TEST_CASE("light goes through an open door and around a pillar", "[lighting]")
{
    Room room;
    for (int x = 18; x < 23; x++)
        room.At(x, 20) = lighting::Ground::Open;
    room.polygons = { { { 0, 12 * 12 }, { 18 * 16, 12 * 12 }, { 18 * 16, 20 * 12 }, { 0, 20 * 12 } },
        { { 23 * 16, 12 * 12 }, { 640, 12 * 12 }, { 640, 20 * 12 }, { 23 * 16, 20 * 12 } } };
    // Pieces of less than 30 squares would be furniture.
    for (int y = 21; y < 36; y++)
        room.At(0, y) = room.At(39, y) = lighting::Ground::Solid;
    const auto behind = [&] { return AtSquare(lighting::Spread(room.Make(), 20.5f * 16, 24 * 12, 300, 0), 20, 14); };
    CHECK(behind() > 0.9f);
    for (int x = 18; x < 23; x++)
        room.At(x, 20) = lighting::Ground::Door;
    CHECK(behind() < 0.1f);
    for (int x = 18; x < 23; x++)
        room.At(x, 20) = lighting::Ground::Bars;
    CHECK(behind() > 0.8f);

    Room pillar;
    std::fill(pillar.ground.begin(), pillar.ground.end(), lighting::Ground::Open);
    pillar.At(20, 20) = lighting::Ground::Solid;
    pillar.polygons = { { { 320, 200 }, { 336, 200 }, { 336, 252 }, { 320, 252 } } };
    CHECK(AtSquare(lighting::Spread(pillar.Make(), 20.5f * 16, 24 * 12, 300, 0), 20, 12) > 0.6f);
}

TEST_CASE("walls of nothing and lights off the map do no harm", "[lighting]")
{
    CHECK(lighting::Spread({}, 10, 10, 200, 0).part.empty());
    CHECK(lighting::Reach {}.At(5, 5) == 1);
    CHECK(lighting::MakeWalls(0, 0, {}, {}).stop.empty());
    CHECK(lighting::MakeWalls(4, 4, {}, {}).width == 0);
    const lighting::Walls walls = Room().Make();
    for (const auto& [x, y] : { std::pair { -500.0f, -500.0f }, std::pair { 5000.0f, 100.0f }, std::pair { 320.0f, 9000.0f } }) {
        const lighting::Reach reach = lighting::Spread(walls, x, y, 300, 0);
        CHECK(std::isfinite(reach.At(x, y)));
    }
    // Nothing but rock.
    const lighting::Walls rock = lighting::MakeWalls(40, 40, std::vector<lighting::Ground>(1600, lighting::Ground::Solid), {});
    CHECK(lighting::Spread(rock, 320, 240, 300, 0).part.empty());
}

TEST_CASE("the light map has the walls", "[lighting]")
{
    lighting::Scene scene;
    scene.ambient = { 0.5f, 0.5f, 0.5f };
    scene.far = scene.ambient;
    scene.left = 100;
    scene.top = 50;
    lighting::Light light;
    light.x = 320 - 100;
    light.y = 24 * 12 - 50;
    light.radius = 300;
    light.colour = { 1, 1, 1 };
    scene.lights.push_back(light);
    const RECT part { 0, 0, 400, 300 };
    lighting::Map open;
    lighting::Draw(scene, part, &open);
    scene.lights[0].reach = std::make_shared<lighting::Reach>(lighting::Spread(Room().Make(), 320, 24 * 12, 300, 0));
    lighting::Map walled;
    lighting::Draw(scene, part, &walled);
    CHECK(At(open, 220, 9 * 12 - 50).r > 0.52f);
    CHECK(std::fabs(At(walled, 220, 9 * 12 - 50).r - 0.5f) < 0.01f);
    CHECK(std::fabs(At(walled, 220, 25 * 12 - 50).r - At(open, 220, 25 * 12 - 50).r) < 0.02f);
}

TEST_CASE("the strength is kept in its range", "[lighting]")
{
    CHECK(lighting::Strength() == 1);
    lighting::SetStrength(100);
    CHECK(lighting::Strength() == 2);
    lighting::SetStrength(-5);
    CHECK(lighting::Strength() == 0);
    lighting::SetStrength(900);
    CHECK(lighting::Strength() == 2);
    lighting::SetStrength(lighting::kUsualStrength);
}

TEST_CASE("what is blended by its brightness shines in its colour", "[lighting]")
{
    const lighting::Shine blue = lighting::ShineOf(Drawing(10, 20, 0x004080FF, pack::Blend::Brightest));
    CHECK(std::fabs(blue.energy - 200) < 1);
    CHECK(blue.colour.b == 1);
    CHECK(std::fabs(blue.colour.r - 64.0f / 255) < 0.01f);
    CHECK(std::fabs(blue.x - 19.5f) < 0.01f);
    CHECK(std::fabs(blue.y - 29.5f) < 0.01f);
    // A large one is only looked at in part, and gives the same.
    const lighting::Shine large = lighting::ShineOf(Drawing(100, 100, 0x004080FF, pack::Blend::Glow));
    CHECK(std::fabs(large.energy - 10000) < 1);
    CHECK(lighting::ShineOf(Drawing(10, 20, 0x00202020, pack::Blend::Glow)).energy < 4);
    CHECK(lighting::ShineOf(Drawing(10, 20, 0x00FFFFFF, pack::Blend::Plain)).energy == 0);
    CHECK(lighting::ShineOf(Drawing(10, 20, 0x0000FF00, pack::Blend::Glow)).energy == 0); // the key
}

TEST_CASE("the drawings of a spell are one light that rises and fades", "[lighting]")
{
    lighting::Glows glows;
    const lighting::Shine shine { 400, { 1, 0.5f, 0 }, 0, 0 };
    const auto strength = [&glows] {
        std::vector<lighting::Light> lights;
        glows.Lights(100, 50, &lights);
        return lights.empty() ? 0.0f : lights.front().colour.r;
    };
    for (int i = 0; i < 30; i++) {
        glows.Add(shine, 200, 100);
        glows.Add(shine, 220, 100);
        glows.Step(1 / 30.0f);
    }
    REQUIRE(glows.Size() == 1);
    std::vector<lighting::Light> lights;
    glows.Lights(100, 50, &lights);
    REQUIRE(lights.size() == 1);
    CHECK(std::fabs(lights[0].x - 110) < 0.5f);
    const float full = strength();
    CHECK(full > 0.5f);
    glows.Step(1 / 30.0f);
    CHECK(strength() < full);
    CHECK(strength() > full / 2);
    for (int i = 0; i < 90; i++)
        glows.Step(1 / 30.0f);
    CHECK(glows.Size() == 0);
}

TEST_CASE("half floats keep what a light map holds", "[lighting]")
{
    for (const float v : { 0.0f, 1.0f, 0.5f, 0.46f, 1.9f, 12.0f, -0.75f })
        CHECK(std::fabs(lighting::FromHalf(lighting::Half(v)) - v) <= std::fabs(v) / 1000);
    CHECK(lighting::FromHalf(lighting::Half(1e9f)) < 70000);
}

TEST_CASE("the light map is the ambient light and the lights over it", "[lighting]")
{
    lighting::Scene scene;
    scene.ambient = { 0.5f, 0.5f, 0.75f };
    scene.far = scene.ambient;
    lighting::Map map;
    lighting::Draw(scene, { 0, 0, 640, 360 }, &map);
    REQUIRE(map.width == 161);
    REQUIRE(map.height == 91);
    for (int y = 0; y < 360; y += 36) {
        for (int x = 0; x < 640; x += 64) {
            const Texel t = At(map, x, y);
            CHECK(t.r == 0.5f);
            CHECK(t.b == 0.75f);
            CHECK(t.air == 0);
        }
    }

    scene.lights.push_back({ 320, 180, 100, { 1, 0.5f, 0.25f }, 0.5f });
    scene.lights.push_back({ -500, 180, 100, { 1, 1, 1 }, 1 }); // beside the view
    lighting::Draw(scene, { 0, 0, 640, 360 }, &map);
    CHECK(At(map, 320, 180).r > 1.4f);
    CHECK(At(map, 320, 180).r - 0.5f > At(map, 320, 180).b - 0.75f);
    CHECK(At(map, 320, 180).air > 0.4f);
    CHECK(At(map, 260, 180).r > 0.5f);
    CHECK(std::fabs(At(map, 260, 180).r - At(map, 376, 180).r) < 0.01f); // both sides alike
    CHECK(At(map, 320, 250).r < At(map, 250, 180).r); // flatter than wide
    CHECK(At(map, 200, 180).r == 0.5f);
    CHECK(At(map, 0, 180).r == 0.5f);

    // At night a fire gives back what the engine's tint took, the ambient
    // light does not.
    lighting::Scene night = scene;
    night.boost = { 3, 3, 1 };
    lighting::Map dark;
    lighting::Draw(night, { 0, 0, 640, 360 }, &dark);
    CHECK(std::fabs((At(dark, 320, 180).r - 0.5f) - 3 * (At(map, 320, 180).r - 0.5f)) < 0.02f);
    CHECK(At(dark, 320, 180).b == At(map, 320, 180).b);
    CHECK(At(dark, 0, 180).r == 0.5f);

    // The glow in the air is round the flame, over the place it lights.
    lighting::Scene torch;
    torch.lights.push_back({ 320, 180, 100, { 1, 0.5f, 0.25f }, 0.5f, 40 });
    lighting::Map over;
    lighting::Draw(torch, { 0, 0, 640, 360 }, &over);
    CHECK(At(over, 320, 140).air > At(over, 320, 180).air);

    // The same world, seen from elsewhere.
    lighting::Map moved;
    lighting::Draw(scene, { 80, 40, 640, 360 }, &moved);
    CHECK(At(moved, 240, 140).r == At(map, 320, 180).r);
}

TEST_CASE("it is darker around a light and not far from all of them", "[lighting]")
{
    lighting::Scene scene;
    scene.ambient = { 0.4f, 0.4f, 0.4f };
    scene.far = { 0.9f, 0.9f, 0.9f };
    scene.lights.push_back({ 200, 300, 100, { 1, 1, 1 }, 0, 0, 1 });
    lighting::Map map;
    lighting::Draw(scene, { 0, 0, 1280, 720 }, &map);
    CHECK(std::fabs(At(map, 1000, 300).r - 0.9f) < 0.001f);
    CHECK(At(map, 310, 300).r < 0.85f); // just past its light
    float last = At(map, 310, 300).r;
    for (int x = 314; x < 700; x += 4) {
        const float now = At(map, x, 300).r;
        CHECK(now >= last - 0.002f);
        CHECK(now - last < 0.03f);
        last = now;
    }
    // A spell takes nothing.
    lighting::Scene spell = scene;
    spell.lights[0].dark = 0;
    lighting::Map bright;
    lighting::Draw(spell, { 0, 0, 1280, 720 }, &bright);
    CHECK(std::fabs(At(bright, 310, 300).r - 0.9f) < 0.001f);
    // Nor does a fire behind a wall.
    lighting::Scene walled = scene;
    auto reach = std::make_shared<lighting::Reach>();
    reach->width = 40;
    reach->height = 60;
    reach->part.assign(40 * 60, 0.0f);
    walled.lights[0].reach = reach;
    lighting::Map behind;
    lighting::Draw(walled, { 0, 0, 1280, 720 }, &behind);
    CHECK(std::fabs(At(behind, 310, 300).r - 0.9f) < 0.001f);
    // The ground does not shimmer as the view moves over it.
    scene.left = 1000;
    scene.top = 500;
    lighting::Map still;
    lighting::Draw(scene, { 0, 0, 1280, 720 }, &still);
    scene.left += 28;
    scene.top += 12;
    scene.lights[0].x -= 28;
    scene.lights[0].y -= 12;
    lighting::Map moved;
    lighting::Draw(scene, { 0, 0, 1280, 720 }, &moved);
    for (int x = 320; x < 900; x += 20)
        CHECK(std::fabs(At(still, x, 400).r - At(moved, x - 28, 388).r) < 0.002f);
}

TEST_CASE("how strongly somebody is lit is what the map shows there", "[lighting]")
{
    lighting::Scene scene;
    scene.ambient = scene.far = { 0, 0, 0 };
    scene.lights.push_back({ 200, 300, 150, { 1, 0.5f, 0.2f }, 0, 0 });
    lighting::Map map;
    lighting::Draw(scene, { 0, 0, 640, 480 }, &map);
    for (int x = 202; x < 500; x += 20)
        CHECK(std::fabs(lighting::At(scene, static_cast<float>(x), 302) - At(map, x, 302).r) < 0.01f);
    CHECK(lighting::At(scene, 400, 300) == 0);
}

TEST_CASE("Lighting is classic or hd", "[lighting]")
{
    bool hd = true;
    CHECK(lighting::ParseOption("classic", &hd));
    CHECK_FALSE(hd);
    CHECK(lighting::ParseOption("hd", &hd));
    CHECK(hd);
    CHECK_FALSE(lighting::ParseOption("bright", &hd));
    CHECK_FALSE(hd);
    CHECK_FALSE(lighting::On());
}

TEST_CASE("the gpu presenter lights the world and nothing over it", "[lighting][present]")
{
    // As test_present.cpp's OffscreenVideo.
    struct Video {
        bool ok = false;
        Video()
        {
            SDL_setenv_unsafe("IWD2R_GPU_PROBE", "skip", 1);
            ok = InitGpuVideo();
            present::testing::ForgetGpuLoss();
        }
        ~Video()
        {
            world_view::Clear();
            present::SetPresentTarget(nullptr);
            if (window != nullptr)
                SDL_DestroyWindow(window);
            present::SetBackend(present::BackendKind::Classic);
            present::SetPrimary(nullptr, 0, 0);
            present::SetWindowScale(1);
            SDL_Quit();
            SDL_ResetHint(SDL_HINT_VIDEO_DRIVER);
            SDL_unsetenv_unsafe("IWD2R_GPU_PROBE");
        }
        SDL_Window* window = nullptr;
    } video;
    if (!video.ok) {
        WARN("no video driver");
        return;
    }
    present::SetWindowScale(2);
    video.window = SDL_CreateWindow("light", 640, 480, 0);
    REQUIRE(video.window != nullptr);
    present::SetBackend(present::BackendKind::Gpu);
    present::SetPresentTarget(video.window);
    if (present::ActiveBackend() != present::BackendKind::Gpu) {
        WARN("no gpu presenter");
        return;
    }
    present::SetFilter(present::Filter::Nearest);

    // A world of one colour and a panel under it, the pointer on the world.
    std::vector<uint32_t> world(320 * 240, 0x00806040u);
    const auto shown = [&](std::shared_ptr<const lighting::Scene> light) {
        world_view::View view;
        view.world = world.data();
        view.width = 320;
        view.height = 240;
        view.pitch = 320;
        view.part = { 0, 0, 320, 200 };
        view.frame = { 0, 0, 320, 200 };
        view.light = std::move(light);
        std::vector<uint32_t> frame(320 * 240, 0x00123456u);
        world_view::Put(view, frame.data(), 320);
        frame[100 * 320 + 165] = 0x00FEDCBAu;
        world_view::NewFrame();
        present::SetPrimary(&frame, 320, 240);
        present::Present(frame.data(), 320, 240, 320 * 4);
        std::vector<uint32_t> out;
        int w = 0;
        int h = 0;
        REQUIRE(present::ReadbackPresented(&out, &w, &h));
        REQUIRE(w == 640);
        REQUIRE(h == 480);
        for (uint32_t& p : out)
            p &= 0xFFFFFF;
        return out;
    };
    const auto at = [](const std::vector<uint32_t>& picture, int x, int y) { return picture[static_cast<size_t>(y * 640 + x)]; };

    // Without a light every pixel is the world's own.
    const std::vector<uint32_t> plain = shown(nullptr);
    CHECK(at(plain, 20, 20) == 0x00806040u);
    CHECK(at(plain, 320, 200) == 0x00806040u);

    // The painting's own light alone changes nothing one can see, in what is
    // nearly black neither.
    const auto changed = [&] {
        const std::vector<uint32_t> before = shown(nullptr);
        const std::vector<uint32_t> after = shown(std::make_shared<lighting::Scene>());
        int most = 0;
        for (size_t i = 0; i < after.size(); i++) {
            for (const int shift : { 0, 8, 16 })
                most = std::max(most, std::abs(static_cast<int>(after[i] >> shift & 0xFF) - static_cast<int>(before[i] >> shift & 0xFF)));
        }
        return most;
    };
    CHECK(changed() <= 1);
    const std::vector<uint32_t> brown = world;
    for (size_t i = 0; i < world.size(); i++)
        world[i] = static_cast<uint32_t>(i % 320 / 2) * 0x010101u;
    CHECK(changed() <= 1);
    world = brown;

    lighting::Scene scene;
    scene.ambient = { 0.5f, 0.5f, 0.6f };
    scene.far = scene.ambient;
    scene.lights.push_back({ 160, 100, 90, { 1.2f, 0.7f, 0.3f }, 0.4f });
    const std::vector<uint32_t> lit = shown(std::make_shared<lighting::Scene>(scene));
    CHECK(Red(at(lit, 20, 20)) < 0x80);
    CHECK(Red(at(lit, 300, 200)) > 0x80);
    CHECK(at(lit, 330, 200) == 0x00FEDCBAu); // the pointer
    for (int y = 402; y < 480; y += 7)
        CHECK(at(lit, 320, y) == 0x00123456u); // the panel
}

// iwd2r-launcher                       the window
// iwd2r-launcher --folder DIR          the window, with this folder as iwd2r's
// iwd2r-launcher --unattended FILE     no window; launcher/README.md
// iwd2r-launcher --pictures DIR [N]    draws every page with made-up content
//                                      into DIR, at N times the size, without
//                                      a window; for looking at the design.
//                                      "least" after N: the smallest page
#include <SDL3/SDL.h>
#include <SDL3/SDL_main.h>

#include "backends/imgui_impl_sdl3.h"
#include "backends/imgui_impl_sdlrenderer3.h"
#include "imgui.h"

#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#endif

#include "launcher/app/app.h"
#include "launcher/app/theme.h"
#include "launcher/core/handover.h"
#include "launcher/core/launcher.h"
#include "launcher/core/unattended.h"
#include "launcher/core/weidu.h"

#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>

namespace {

using launcher::App;

// The smallest page everything fits on, at 100%.
constexpr float kLeastWidth = 860;
constexpr float kLeastHeight = 600;
// The version an update brought, for the launcher that starts after it.
constexpr const char* kCame = "IWD2R_UPDATED_TO";

int Fail(const char* what)
{
    const std::string text = std::string(what) + ": " + SDL_GetError();
    std::fprintf(stderr, "iwd2r-launcher: %s\n", text.c_str());
    SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_ERROR, "iwd2r", text.c_str(), nullptr);
    return 1;
}

launcher::ScreenSize DesktopSize()
{
    launcher::ScreenSize size;
    if (const SDL_DisplayMode* mode = SDL_GetDesktopDisplayMode(SDL_GetPrimaryDisplay())) {
        size.width = static_cast<int>(static_cast<float>(mode->w) * mode->pixel_density);
        size.height = static_cast<int>(static_cast<float>(mode->h) * mode->pixel_density);
    }
    return size;
}

void Frame(App& app, SDL_Renderer* renderer, float width, float height)
{
    ImGui::NewFrame();
    app.Draw(width, height);
    ImGui::Render();
    const ImGuiIO& io = ImGui::GetIO();
    SDL_SetRenderScale(renderer, io.DisplayFramebufferScale.x, io.DisplayFramebufferScale.y);
    SDL_SetRenderDrawColor(renderer, 20, 21, 18, 255);
    SDL_RenderClear(renderer);
    ImGui_ImplSDLRenderer3_RenderDrawData(ImGui::GetDrawData(), renderer);
}

int RunWindow(const std::string& folder)
{
    const std::filesystem::path root = folder.empty() ? launcher::ChosenRoot() : launcher::FromUtf8(folder);
    if (const std::optional<launcher::NewerLauncher> newer = launcher::FindNewerLauncher(root, launcher::OurReleases())) {
        if (launcher::HandOver(*newer, root))
            return 0;
    }
    SDL_SetAppMetadata("Icewind Dale II Resurrected", launcher::OwnVersion().Text().c_str(), "io.github.thierbig.iwd2r.launcher");
    if (!SDL_Init(SDL_INIT_VIDEO))
        return Fail("No window can be opened");
    float scale = SDL_GetDisplayContentScale(SDL_GetPrimaryDisplay());
    if (scale <= 0)
        scale = 1;
    int width = static_cast<int>(1040 * scale);
    int height = static_cast<int>(720 * scale);
    SDL_Rect room;
    if (SDL_GetDisplayUsableBounds(SDL_GetPrimaryDisplay(), &room)) {
        width = std::min(width, room.w * 19 / 20);
        height = std::min(height, room.h * 9 / 10);
    }
    SDL_Window* window = SDL_CreateWindow(launcher::OwnVersion() < *launcher::Version::Parse("0.1.0") ? "Icewind Dale II Resurrected (beta)" : "Icewind Dale II Resurrected", width, height, SDL_WINDOW_RESIZABLE | SDL_WINDOW_HIGH_PIXEL_DENSITY);
    if (window == nullptr)
        return Fail("No window can be opened");
    SDL_SetWindowMinimumSize(window, 640, 420);
    SDL_Renderer* renderer = SDL_CreateRenderer(window, nullptr);
    if (renderer == nullptr)
        renderer = SDL_CreateRenderer(window, SDL_SOFTWARE_RENDERER);
    if (renderer == nullptr)
        return Fail("Nothing can be drawn");
    SDL_SetRenderVSync(renderer, 1);

    ImGui::CreateContext();
    ImGui::GetIO().IniFilename = nullptr;
    ImGui::GetIO().ConfigFlags |= ImGuiConfigFlags_NavEnableKeyboard;
    ImGui_ImplSDL3_InitForSDLRenderer(window, renderer);
    ImGui_ImplSDLRenderer3_Init(renderer);
    launcher::theme::Load();
    launcher::art::Load(renderer);
#ifndef _WIN32
    // On Windows it is the program's own, which has a drawing for each size.
    launcher::art::SetIcon(window);
#endif

    std::string again;
    const std::unique_ptr<launcher::System> system = launcher::RealSystem();
    {
        App app(*system);
        // The launcher before this one updated iwd2r and started this one.
        if (const char* const came = SDL_getenv_unsafe(kCame))
            app.Greet("Version " + std::string(came) + " is in place.");
        SDL_unsetenv_unsafe(kCame);
        app.Start(root, DesktopSize(), window);
        bool works = false;
        bool open = true;
        bool hidden = false;
        // ImGui settles a frame or two after the last event.
        int frames = 3;
        while (open) {
            // Without work and events nothing is drawn; the wait ends now and
            // then to look at the system's folder dialog.
            SDL_Event event;
            bool got = SDL_WaitEventTimeout(&event, frames > 0 ? 1 : app.Showing() ? 25
                    : app.Moving()                                                 ? 40
                                                                                   : 200);
            while (got) {
                ImGui_ImplSDL3_ProcessEvent(&event);
                frames = 3;
                if (event.type == SDL_EVENT_DROP_FILE && event.drop.data != nullptr)
                    app.Drop(event.drop.data);
                // A link from the browser.
                if (event.type == SDL_EVENT_DROP_TEXT && event.drop.data != nullptr && launcher::ReadGitHub(event.drop.data))
                    app.Drop(event.drop.data);
                if (event.type == SDL_EVENT_QUIT || (event.type == SDL_EVENT_WINDOW_CLOSE_REQUESTED && event.window.windowID == SDL_GetWindowID(window))) {
                    if (app.Close())
                        open = false;
                    else
                        SDL_HideWindow(window);
                }
                got = SDL_PollEvent(&event);
            }
            app.Poll();
            if (app.WantsToQuit())
                open = false;
            if (app.Hidden() != hidden) {
                hidden = app.Hidden();
                if (hidden) {
                    SDL_MinimizeWindow(window);
                } else {
                    SDL_ShowWindow(window);
                    SDL_RestoreWindow(window);
                    SDL_RaiseWindow(window);
                }
                frames = 3;
            }
            if (!open || (SDL_GetWindowFlags(window) & (SDL_WINDOW_MINIMIZED | SDL_WINDOW_HIDDEN)) != 0) {
                frames = 0;
                continue;
            }
            int w = 0;
            int h = 0;
            SDL_GetWindowSize(window, &w, &h);
            const float density = std::max(0.1f, SDL_GetWindowPixelDensity(window));
            const float wanted = std::max(0.5f, SDL_GetWindowDisplayScale(window) / density);
            // A small window gets smaller text rather than cut-off buttons.
            const float unit = std::max(0.5f, std::min({ wanted, static_cast<float>(w) / kLeastWidth, static_cast<float>(h) / kLeastHeight }));
            if (unit != launcher::theme::Unit())
                launcher::theme::SetUnit(unit);
            ImGui_ImplSDLRenderer3_NewFrame();
            ImGui_ImplSDL3_NewFrame();
            Frame(app, renderer, static_cast<float>(w), static_cast<float>(h));
            SDL_RenderPresent(renderer);
            frames = std::max(0, frames - 1);
            if (!works) {
                works = true;
                launcher::LauncherWorks(root);
            }
        }
        again = app.StartsAgain();
        if (!again.empty())
            SDL_setenv_unsafe(kCame, app.Came().c_str(), 1);
    }
    ImGui_ImplSDLRenderer3_Shutdown();
    ImGui_ImplSDL3_Shutdown();
    ImGui::DestroyContext();
    launcher::art::Free();
    SDL_DestroyRenderer(renderer);
    SDL_DestroyWindow(window);
    SDL_Quit();
    // The new launcher takes over as at any other start; this one comes back
    // when it can't.
    return again.empty() ? 0 : RunWindow(again);
}

struct Picture {
    const char* name;
    void (*fill)(App&);
};

void SomeGames(App& app)
{
    App::Found clean;
    clean.folder = "C:\\GOG Games\\Icewind Dale 2";
    clean.report.code = launcher::Code::Ok;
    clean.report.summary = "Icewind Dale II 2.01, complete and clean.";
    App::Found modded;
    modded.folder = "D:\\Games\\Icewind Dale II with IWD2EE";
    modded.report.code = launcher::Code::HasIwd2ee;
    modded.report.modded = true;
    modded.report.iwd2ee = true;
    modded.report.summary = "The Enhanced Edition is installed in this game. It can be copied and played as it is.";
    app.m_games = { clean, modded };
    app.m_chosen = 0;
}

void NewVersion(App& app)
{
    app.m_updates = App::Updates::Ready;
    app.m_release.version = *launcher::Version::Parse("1.0.4");
    app.m_release.notes = { "Creatures no longer get stuck in the doors of Targos.", "The spell list remembers where you were.", "Saving is faster in long games." };
}

// The parts as they may be called one day, with made-up sizes.
void SomeParts(App& app, bool here)
{
    const auto part = [&](const char* id, const char* name, const char* about, uint64_t bytes) {
        App::PackRow row;
        row.part.id = id;
        row.part.name = name;
        row.part.about = about;
        row.part.bytes = row.part.download = bytes;
        row.bytes = here ? 0 : bytes;
        row.here = row.want = here;
        app.m_packRows.push_back(row);
    };
    part("maps", "Maps", "The ground of all areas, four times as sharp.", 4900000000);
    part("creatures", "Creatures and effects", "People, monsters, items on the ground, spells.", 5400000000);
    part("interface", "Interface", "Panels, buttons, icons, item and spell pictures.", 1300000000);
    part("portraits", "Portraits", "All 83, large and small.", 76000000);
    part("chapters", "Chapter screens", "The seven pictures between the chapters, in 16:9.", 12000000);
    part("movies", "Movies", "Intro, middle and end in 1080p.", 562000000);
    app.m_packs = App::Packs::Known;
    app.m_packFree = 312000000000;
}

void Downloading(App& app)
{
    SomeParts(app, false);
    for (App::PackRow& row : app.m_packRows)
        row.want = true;
    app.m_packBusy = true;
    app.m_packProgress = { "Downloading the HD pack", "Maps: AR3001.HDT", 4100000000, 12250000000 };
    app.m_packSpeed = 21000000;
}

// Mods that don't exist, on the Enhanced Edition.
launcher::Mod SomeMod(const char* id, const char* name, const char* author, const char* version, const char* about)
{
    launcher::Mod mod;
    mod.id = id;
    mod.name = name;
    mod.author = author;
    mod.version = version;
    mod.about = about;
    mod.readme = "readme.html";
    mod.page = "https://example.org/" + mod.id;
    return mod;
}

void SomeMods(App& app, size_t most = 99)
{
    using launcher::ModChoice;
    app.m_page = App::Page::Mods;
    app.m_ready[1] = app.m_ready[3] = true;
    app.m_modsEnhanced = true;
    app.m_modCount[1] = 3;
    app.m_modFacts.parts = { { "iwd2ee", 1000 }, { "iwd2ee", 39 } };
    app.m_modPlan.added = { "Ravens of the Northern Pass" };
    app.m_modPlan.changed = { "Small Repairs" };
    app.m_modPlan.removed = { "Louder Goblins" };
    app.m_modPlan.empty = { "The Lantern Collection: everything for the inn, the road and the long winter nights in between" };
    app.m_modPlan.mods = 5;
    app.m_modPlan.needed = true;
    app.m_modPlan.seconds = 190;
    std::vector<launcher::Mod> mods;
    mods.push_back(SomeMod("ravens", "Ravens of the Northern Pass", "Mira Holt", "v2.1", "A small quest for the third chapter: two brothers, an old debt and a pass that nobody has crossed since the snow came."));
    mods.back().choices = { ModChoice { 0, "Ravens of the Northern Pass", "", "", {} } };
    mods.push_back(SomeMod("repairs", "Small Repairs", "The Workshop", "1.14", "Puts right what the makers of the game didn't get to: words, items, doors and a few quests. Every repair can be left out."));
    mods.back().languages = { { "English", "english" }, { "Deutsch", "german" }, { "Polski", "polish" } };
    mods.back().changesProgram = true;
    mods.back().choices = {
        ModChoice { 10, "Doors that stay open", "Places", "", {} },
        ModChoice { 11, "The bridge in Targos can be crossed from both sides", "Places", "", {} },
        ModChoice { 20, "Armour turns aside a part of each blow", "Items", "", { "!mod_is_installed ~iwd2ee.tp2~ ~39~" } },
        ModChoice { 21, "Half the price", "Items", "What do potions cost?", {} },
        ModChoice { 22, "A third of the price", "Items", "What do potions cost?", {} },
        ModChoice { 23, "Nothing, but only one can be bought a day", "Items", "What do potions cost?", {} },
        ModChoice { 24, "Names of magic items say what the item does, also in the shops and in the bags of holding, where the original shows only the kind of item", "Items", "", {} },
        ModChoice { 30, "Goblins speak", "People", "", {} },
        ModChoice { 31, "Everyone in Kuldahar has something to say after the third chapter", "People", "", {} },
    };
    mods.push_back(SomeMod("lantern", "The Lantern Collection: everything for the inn, the road and the long winter nights in between", "", "20260914-beta-with-a-long-name", ""));
    mods.back().choices = { ModChoice { 0, "Songs", "", "", {} }, ModChoice { 1, "Lamps", "", "", {} } };
    mods.push_back(SomeMod("shields", "Shields and Shoulders", "Tomas", "4", "Shields for all."));
    mods.back().choices = { ModChoice { 0, "Shields with crests", "", "", {} }, ModChoice { 1, "Armour lowers damage", "", "", { "!mod_is_installed ~iwd2ee.tp2~ ~39~" } } };
    mods.push_back(SomeMod("bard", "The Bard's Second Book", "Anders Lund", "1.0.3", "New songs."));
    mods.back().choices = { ModChoice { 0, "New songs for bards", "", "", {} } };
    mods.push_back(SomeMod("winter", "Winter Clothes", "Ola", "0.9", "Coats."));
    mods.back().choices = { ModChoice { 0, "Coats", "", "", {} }, ModChoice { 1, "Hats", "", "", {} }, ModChoice { 2, "Gloves", "", "", {} } };
    mods.push_back(SomeMod("coast", "Tales of the Coast", "M. Ferro", "3.2", "For the first game."));
    launcher::ModList list = { { "ravens", true, { 0 }, {} }, { "repairs", true, { 11, 22, 24 }, { { 11, { { "Which side?", "the north" } } } } }, { "lantern", true, {}, {} }, { "shields", true, { 0, 1 }, {} }, { "bard", false, { 0 }, {} }, { "winter", true, { 0, 1, 2 }, {} }, { "coast", true, {}, {} } };
    if (list.size() > most)
        list.erase(list.begin() + static_cast<std::ptrdiff_t>(most), list.end());
    app.SetModRows(mods, list);
}

void SomeResults(App& app)
{
    using Kind = launcher::ChoiceResult::Kind;
    SomeMods(app);
    app.m_page = App::Page::ModResults;
    launcher::ModResult one;
    one.id = "ravens";
    one.name = "Ravens of the Northern Pass";
    one.version = "v2.1";
    one.choices = { { Kind::Installed, 0, "Ravens of the Northern Pass", "" } };
    launcher::ModResult two;
    two.id = "repairs";
    two.name = "Small Repairs";
    two.version = "1.14";
    two.changedProgram = true;
    two.libraries = { "repairs.dll" };
    two.choices = { { Kind::Installed, 11, "The bridge in Targos can be crossed from both sides", "" }, { Kind::Warned, 22, "A third of the price", "WARNING: the potion in Conlan's shop is not there." }, { Kind::LeftOut, 24, "Names of magic items", "This is not compatible with your selection of parts (check the readme)." } };
    app.m_modReport.mods = { one, two };
}

void SomeFacts(App& app, launcher::FactsAnswer answer)
{
    app.m_ready[1] = app.m_ready[3] = true;
    app.m_modCount[1] = 3;
    app.m_updates = App::Updates::Current;
    app.m_factsCan = true;
    app.m_factsAnswer = answer;
    launcher::FactsSource source;
    source.number = "a random one, made when you say yes";
    if (answer == launcher::FactsAnswer::Yes)
        source.number = app.m_factsNumber = "5e0c1f7a93b24d68a1c7e2f0946bd385";
    source.version = "0.1.0";
    source.games = { { "original", {} }, { "enhanced", {} }, { "enhanced-mods", {} } };
    source.enhancedVersion = "3.4.2";
    source.enhancedParts = launcher::RecommendedParts();
    source.pack = { { "maps", 3 }, { "creatures", 2 } };
    source.mods = { { "enhanced-mods", "repairs", "1.14", { 11, 22, 24 } } };
    source.otherMods = 1;
    app.m_factsText = launcher::FactsText(source);
    const std::string none = "\"newest_saves\": []";
    app.m_factsText.replace(app.m_factsText.find(none), none.size(), "\"newest_saves\": [\n    {\n      \"game\": \"enhanced-mods\",\n      \"chapter\": 2,\n      \"hours\": 412,\n      \"difficulty\": 3,\n      \"heroes\": [\n        { \"fighter\": 6 },\n        { \"cleric\": 5, \"rogue\": 1 },\n        { \"wizard\": 6 }\n      ]\n    }\n  ]");
}

void SomeAchievements(App& app)
{
    app.m_settings.extras.fill(true);
    app.m_achievements = platform::achievements::Read("earned prologue 2026-12-28\nearned ghost 2026-12-29\nearned battle-squares 2027-01-02\nearned chapter-1 2027-01-03\nearned dead-cat 2027-01-03\nearned eight-chambers 2027-01-15\nearned xvim 2027-01-21\n");
}

// Without a window nobody answers a message box.
int FailQuietly(const std::string& what)
{
    std::fprintf(stderr, "iwd2r-launcher: %s\n", what.c_str());
    return 1;
}

// A window program has no console on Windows, even when it was started from
// one: what it prints is lost unless it goes to a file. This takes the
// console of whoever started it.
void UseConsole()
{
#ifdef _WIN32
    const HANDLE out = GetStdHandle(STD_OUTPUT_HANDLE);
    if (out != nullptr && out != INVALID_HANDLE_VALUE && GetFileType(out) != FILE_TYPE_UNKNOWN)
        return;
    if (AttachConsole(ATTACH_PARENT_PROCESS)) {
        std::freopen("CONOUT$", "w", stdout);
        std::freopen("CONOUT$", "w", stderr);
    }
#endif
}

int DrawPictures(const std::string& where, float scale, const launcher::ScreenSize& page)
{
    const Picture pictures[] = {
        { "0-welcome", [](App& app) { app.m_page = App::Page::Welcome; } },
        { "0-welcome-classic", [](App& app) { app.m_page = App::Page::Welcome; app.m_classic = true; } },
        { "1-looking", [](App& app) { app.m_page = App::Page::Looking; app.m_progress.doing = "Looking for Icewind Dale II"; } },
        { "2-game", [](App& app) { app.m_page = App::Page::Game; SomeGames(app); } },
        { "2-game-none", [](App& app) { app.m_page = App::Page::Game; } },
        { "2-game-none-mac", [](App& app) { app.m_page = App::Page::Game; app.m_canUnpack = true; } },
        { "2-game-mods", [](App& app) {
             app.m_page = App::Page::Game;
             SomeGames(app);
             app.m_games.erase(app.m_games.begin() + 1);
             app.m_games[0].report.modded = true;
             app.m_games[0].report.summary = "Icewind Dale II, complete, with mods in it. iwd2r would copy it with its mods.";
             app.m_games[0].report.mods = { "WeiDU installed TWEAKS (2 parts)." };
         } },
        { "3-play", [](App& app) { app.m_page = App::Page::Play; SomeGames(app); } },
        { "3-play-has", [](App& app) { app.m_page = App::Page::Play; SomeGames(app); app.m_chosen = 1; app.m_want[0] = false; app.m_want[1] = true; } },
        { "3-play-one", [](App& app) { app.m_page = App::Page::Play; SomeGames(app); app.m_want[1] = false; } },
        { "3-play-add", [](App& app) { app.m_page = App::Page::Play; SomeGames(app); app.m_adding = true; app.m_want[0] = false; } },
        { "3-play-not", [](App& app) { app.m_page = App::Page::Play; app.m_canIwd2ee = false; } },
        { "3-parts", [](App& app) { app.m_page = App::Page::Parts; } },
        { "4-pack", [](App& app) { app.m_page = App::Page::Pack; } },
        { "4-pack-get", [](App& app) { app.m_page = App::Page::Pack; SomeParts(app, false); app.m_getPack = true; for (App::PackRow& row : app.m_packRows) row.want = true; } },
        { "13-hd", [](App& app) { app.m_page = App::Page::Hd; SomeParts(app, false); app.m_packRows[0].want = app.m_packRows[3].want = true; } },
        { "13-hd-update", [](App& app) {
             app.m_page = App::Page::Hd;
             SomeParts(app, true);
             app.m_packRows[0].bytes = 182000000;
             app.m_packRows[1].bytes = 160000000;
             app.m_packRows[5].want = false;
             app.m_packNotes = { "The maps of Kuldahar and the Severed Hand.", "Ten characters redrawn." };
         } },
        { "13-hd-busy", [](App& app) { app.m_page = App::Page::Hd; Downloading(app); } },
        { "13-hd-stopped", [](App& app) { app.m_page = App::Page::Hd; SomeParts(app, false); app.m_packRows[0].want = app.m_packRows[1].want = true; app.m_packLeft = 2100000000; app.m_message = "Can't download the HD pack from github.com/thierbig/iwd2r-hd-pack: the connection broke off. Try again later: the download goes on where it stopped."; } },
        { "13-hd-small", [](App& app) { app.m_page = App::Page::Hd; SomeParts(app, true); app.m_settings.width = 1920; app.m_settings.height = 1080; } },
        { "13-hd-offline", [](App& app) { app.m_page = App::Page::Hd; SomeParts(app, true); app.m_packs = App::Packs::Trouble; app.m_packWords = "Couldn't look for the HD pack (no connection)."; } },
        { "13-hd-changing", [](App& app) { app.m_page = App::Page::Changing; app.m_progress.doing = "Putting \"Maps\" in place"; } },
        { "7-home-hd", [](App& app) { app.m_page = App::Page::Home; app.m_ready[1] = true; SomeParts(app, false); app.m_updates = App::Updates::Current; app.m_modRelease = "3.4.2"; } },
        { "7-home-hd-here", [](App& app) { app.m_page = App::Page::Home; app.m_ready[1] = true; SomeParts(app, true); app.m_updates = App::Updates::Current; app.m_modRelease = "3.4.2"; } },
        { "7-home-mod-update", [](App& app) { app.m_page = App::Page::Home; app.m_ready[1] = true; SomeParts(app, false); app.m_updates = App::Updates::Current; app.m_modRelease = "3.5"; app.m_modOld = true; } },
        { "7-home-hd-busy", [](App& app) { app.m_page = App::Page::Home; app.m_ready[1] = true; Downloading(app); app.m_updates = App::Updates::Current; } },
        { "7-home-hd-update", [](App& app) { app.m_page = App::Page::Home; app.m_ready[1] = true; SomeParts(app, true); app.m_packRows[1].bytes = 160000000; NewVersion(app); app.m_otherVersion = "1.0.2"; app.m_otherOlder = true; } },
        { "8-settings-hd", [](App& app) { app.m_page = App::Page::Settings; app.m_settings.lighting = true; SomeParts(app, true); app.m_packOn = true; app.m_updates = App::Updates::Current; } },
        { "5-copying", [](App& app) {
             app.m_page = App::Page::Copying;
             SomeGames(app);
             app.m_progress = { "Copying the game", "CD2/Data/AR3001.bif", 612000000, 1390000000 };
         } },
        { "5-fetching", [](App& app) { app.m_page = App::Page::Copying; app.m_progress = { "Downloading the Enhanced Edition from github.com/RedChimera/IWD2EE", "", 41000000, 102845293 }; } },
        { "5-installing", [](App& app) { app.m_page = App::Page::Copying; app.m_progress = { "Installing the Enhanced Edition", "Part 7 of 43: Item Revisions", 4310, 10000, false, 152 }; } },
        { "6-stopped", [](App& app) { app.m_page = App::Page::Paused; app.m_message = "The disk is full. Make some room and start again: the copy goes on where it stopped."; } },
        { "7-home", [](App& app) { app.m_page = App::Page::Home; } },
        { "7-home-both", [](App& app) { app.m_page = App::Page::Home; app.m_ready[1] = true; } },
        { "7-home-switched", [](App& app) { app.m_page = App::Page::Home; app.m_ready[1] = true; app.m_playing = launcher::Game::Vanilla; app.m_updates = App::Updates::Current; app.m_notice = "Everything is in place. Have fun."; } },
        { "7-home-own-pack", [](App& app) { app.m_page = App::Page::Home; app.m_ready[1] = true; SomeParts(app, false); app.m_settings.hdPack = "D:\\iwd2r-hd-pack"; app.m_updates = App::Updates::Current; } },
        { "7-home-iwd2ee", [](App& app) { app.m_page = App::Page::Home; app.m_ready[0] = false; app.m_ready[1] = true; } },
        { "7-home-crash", [](App& app) { app.m_page = App::Page::Home; app.m_crashed = true; } },
        { "7-home-report", [](App& app) { app.m_page = App::Page::Home; app.m_report = "D:\\iwd2r\\iwd2r data\\reports\\iwd2r-report-20261226-153000.txt"; } },
        { "7-home-update", [](App& app) { app.m_page = App::Page::Home; app.m_ready[1] = true; NewVersion(app); } },
        { "7-home-update-crash", [](App& app) { app.m_page = App::Page::Home; app.m_ready[1] = true; app.m_crashed = true; NewVersion(app); app.m_otherVersion = "1.0.2"; app.m_otherOlder = true; } },
        { "7-home-current", [](App& app) { app.m_page = App::Page::Home; app.m_ready[1] = true; app.m_updates = App::Updates::Current; app.m_otherVersion = "1.0.2"; app.m_otherOlder = true; } },
        { "7-home-back", [](App& app) { app.m_page = App::Page::Home; app.m_updates = App::Updates::Current; app.m_otherVersion = "1.0.4"; } },
        { "7-home-offline", [](App& app) { app.m_page = App::Page::Home; app.m_updates = App::Updates::Trouble; app.m_updateWords = "Couldn't look for a newer version (no connection)."; } },
        { "12-updating", [](App& app) { app.m_page = App::Page::Updating; app.m_progress = { "Downloading version 1.0.4 from github.com/thierbig/iwd2r", "", 6100000, 14800000 }; } },
        { "14-care", [](App& app) { app.m_page = App::Page::Care; } },
        { "14-uninstall", [](App& app) { app.m_page = App::Page::Uninstall; } },
        { "14-uninstall-saves", [](App& app) { app.m_page = App::Page::Uninstall; app.m_keepSaves = false; app.m_message = "The game is running. Quit it first."; } },
        { "14-uninstalled", [](App& app) { app.m_page = App::Page::Uninstalled; app.m_uninstalled.saves = "D:\\iwd2r\\iwd2r data\\Saved games"; app.m_uninstalled.left = "D:\\iwd2r\\iwd2r data\\versions"; } },
        { "12-back", [](App& app) { app.m_page = App::Page::Switching; app.m_version = "1.0.4"; app.m_otherVersion = "1.0.3"; app.m_otherOlder = true; } },
        { "12-back-saves", [](App& app) { app.m_page = App::Page::Switching; app.m_version = "1.0.4"; app.m_otherVersion = "1.0.3"; app.m_otherOlder = true; app.m_savesMayNotLoad = true; } },
        { "8-changes", [](App& app) { app.m_page = App::Page::Changes; } },
        { "8-changes-iwd2ee", [](App& app) { app.m_page = App::Page::Changes; app.m_ready[1] = true; } },
        { "8-settings-updates", [](App& app) { app.m_page = App::Page::Settings; app.m_updates = App::Updates::Current; } },
        { "8-settings", [](App& app) { app.m_page = App::Page::Settings; app.m_settings.pause = { { true, true, false, true, true, false, false, false, false, true } }; } },
        { "20-facts-home", [](App& app) { app.m_page = App::Page::Home; SomeFacts(app, launcher::FactsAnswer::Open); app.m_notice = "Everything is in place. Have fun."; } },
        { "20-facts-home-update", [](App& app) { app.m_page = App::Page::Home; SomeFacts(app, launcher::FactsAnswer::Open); NewVersion(app); } },
        { "20-facts-view", [](App& app) { app.m_page = App::Page::Facts; SomeFacts(app, launcher::FactsAnswer::Open); } },
        { "20-facts-view-yes", [](App& app) { app.m_page = App::Page::Facts; SomeFacts(app, launcher::FactsAnswer::Yes); } },
        { "20-facts-settings", [](App& app) { app.m_page = App::Page::Settings; SomeFacts(app, launcher::FactsAnswer::Yes); app.m_factsOn = true; } },
        { "20-facts-settings-no", [](App& app) { app.m_page = App::Page::Settings; SomeFacts(app, launcher::FactsAnswer::No); } },
        { "21-achievements", [](App& app) { app.m_page = App::Page::Achievements; SomeAchievements(app); } },
        { "21-achievements-none", [](App& app) { app.m_page = App::Page::Achievements; } },
        { "21-achievements-home", [](App& app) { app.m_page = App::Page::Home; SomeAchievements(app); app.m_updates = App::Updates::Current; } },
        { "9-repairing", [](App& app) { app.m_page = App::Page::Repairing; app.m_progress = { "Checking every file", "Data/ANMchar.bif", 212000000, 1390000000 }; } },
        { "9-repaired", [](App& app) {
             app.m_page = App::Page::Repaired;
             app.m_repair.checked = 2843;
             app.m_repair.repaired = { "Data/ANMchar.bif", "Music/B1.mus" };
         } },
        { "9-broken", [](App& app) {
             app.m_page = App::Page::Repaired;
             app.m_brokenIwd2ee = true;
             app.m_repair.lost = { "Enhanced Edition: override/SPWI112.SPL" };
             app.m_repairResult = { launcher::Code::Damaged, "Damaged: override/SPWI112.SPL. Install the Enhanced Edition again to put it right; your saves stay." };
         } },
        { "15-mods-none", [](App& app) { app.m_page = App::Page::Mods; } },
        { "15-mods-none-both", [](App& app) { SomeMods(app, 0); app.m_modCount[1] = 0; app.m_modPlan = launcher::ModPlan(); app.m_modOthers = { { "ravens", "Ravens of the Northern Pass" } }; } },
        { "15-mods-first", [](App& app) { app.m_page = App::Page::Mods; app.m_modWaiting = { "ravens.zip" }; } },
        { "15-mods-one", [](App& app) { SomeMods(app, 1); app.m_ready[1] = false; app.m_notice = "Ravens of the Northern Pass is in the list."; app.m_modCount[1] = 0; app.m_modPlan.first = true; } },
        { "15-mods", [](App& app) { SomeMods(app); } },
        { "15-mods-two", [](App& app) { SomeMods(app, 2); app.m_modCount[1] = 2; } },
        { "15-mods-order", [](App& app) { SomeMods(app, 3); app.m_modTroubles = { { "Small Repairs", "Ravens of the Northern Pass" } }; app.m_modLeaving = 1; } },
        { "15-mods-github", [](App& app) { SomeMods(app, 2); app.m_modAsking = true; app.m_modAddress = "https://github.com/example/ravens"; } },
        { "15-mods-none-github", [](App& app) { app.m_page = App::Page::Mods; app.m_modAsking = true; } },
        { "15-mods-newer", [](App& app) {
             SomeMods(app, 3);
             app.m_modPlan.needed = false;
             app.m_modNewer = launcher::NewerReport { { { "repairs", "Small Repairs", "", "1.15" }, { "lantern", "The Lantern Collection: everything for the inn, the road and the long winter nights in between", "", "20261101" } }, 3, { "Ravens of the Northern Pass" }, { { "shields", "Shields and Shoulders", "", "" } } };
         } },
        { "15-mods-list", [](App& app) {
             SomeMods(app, 2);
             launcher::SharedList list;
             list.enhanced = true;
             for (const App::ModRow& row : app.m_modRows)
                 list.mods.push_back({ row.listed, row.mod.name, row.mod.version, row.mod.page, "", "" });
             app.m_modShared = list;
         } },
        { "15-mods-list-missing", [](App& app) {
             SomeMods(app, 2);
             app.m_notice = "The list is loaded.";
             app.m_modSharedReport.missing.push_back({ { "winter", true, {}, {} }, "Winter Clothes", "0.9", "https://example.org", "", "" });
             app.m_modSharedReport.others = { "Small Repairs 1.14 instead of 1.12" };
         } },
        { "15-mods-refused", [](App& app) { SomeMods(app, 3); app.m_message = "winter.rar can't be opened here. Unpack it and drop the folder here."; } },
        { "15-mods-reading", [](App& app) { SomeMods(app, 2); app.m_modReading = true; app.m_progress = { "Unpacking the mod", "", 41000000, 102845293 }; } },
        { "16-config", [](App& app) { SomeMods(app); app.m_page = App::Page::ModConfig; app.m_modShown = "repairs"; } },
        { "16-config-plain", [](App& app) { SomeMods(app); app.m_page = App::Page::ModConfig; app.m_modShown = "lantern"; } },
        { "16-config-other", [](App& app) { SomeMods(app); app.m_page = App::Page::ModConfig; app.m_modShown = "coast"; } },
        { "17-apply", [](App& app) { SomeMods(app); app.m_page = App::Page::ModApply; } },
        { "17-apply-first", [](App& app) { SomeMods(app); app.m_page = App::Page::ModApply; app.m_modPlan.first = true; app.m_modPlan.removed.clear(); app.m_modPlan.empty.clear(); app.m_modPlan.seconds = -1; } },
        { "17-apply-away", [](App& app) { SomeMods(app); app.m_page = App::Page::ModApply; app.m_modPlan = launcher::ModPlan(); app.m_modPlan.removed = { "Small Repairs" }; app.m_modPlan.needed = true; } },
        { "18-build", [](App& app) { SomeMods(app); app.m_page = App::Page::ModBuild; app.m_progress = { "Installing Small Repairs (2 of 5)", "The bridge in Targos can be crossed from both sides", 1, 3, false }; } },
        { "18-question", [](App& app) { SomeMods(app); app.m_page = App::Page::ModBuild; app.m_progress = { "Installing Small Repairs (2 of 5)", "A third of the price", 1, 3, false }; app.m_modQuestion = launcher::ModQuestion { "repairs", "Small Repairs", 22, "A third of the price", "How many potions may one shop have?\n\n[1] As many as in the original\n[2] Half of them\n[3] One of each kind\n\nPlease type 1, 2 or 3 and press Enter.", "2" }; app.m_modAnswer = "2"; } },
        { "18-question-silent", [](App& app) { SomeMods(app); app.m_page = App::Page::ModBuild; app.m_progress = { "Installing Small Repairs (2 of 5)", "A third of the price", 1, 3, false }; app.m_modQuestion = launcher::ModQuestion { "repairs", "Small Repairs", 22, "A third of the price", "", "" }; } },
        { "19-results", [](App& app) { SomeResults(app); } },
        { "19-results-failed", [](App& app) {
             SomeResults(app);
             app.m_modReport.failed = "repairs";
             app.m_modReport.mods.back() = launcher::ModResult();
             app.m_modReport.mods.back().id = "repairs";
             app.m_modReport.mods.back().name = "Small Repairs";
             app.m_modReport.mods.back().version = "1.14";
             app.m_modReport.mods.back().log = "C:\\iwd2r\\logs\\mods.log";
             app.m_modReport.words = "[repairs/items/potion01.itm] loaded, 114 bytes\nCopying and patching 1 file ...\nERROR: Not_found\nERROR locating resource for 'COPY'\nResource [potion17.itm] not found in KEY file:\n    [./chitin.key]\nStopping installation because of error.\n\nERROR Installing [A third of the price], rolling back to previous state\nWill uninstall 0 files for [SETUP-REPAIRS.TP2] component 22.\nUninstalled 0 files for [SETUP-REPAIRS.TP2] component 22.\nERROR: Not_found\nPLEASE email the file SETUP-REPAIRS.DEBUG to the makers\nUsing Language [English]\nInstall Component [A third of the price]?";
         } },
        { "7-home-mods", [](App& app) { app.m_page = App::Page::Home; app.m_ready[1] = app.m_ready[3] = true; app.m_modCount[1] = 3; app.m_updates = App::Updates::Current; } },
        { "7-home-mods-crash", [](App& app) { app.m_page = App::Page::Home; app.m_ready[1] = app.m_ready[3] = true; app.m_modCount[1] = 3; app.m_modsOld[1] = true; app.m_crashed = true; NewVersion(app); } },
        { "7-home-everything", [](App& app) { app.m_page = App::Page::Home; app.m_ready[1] = app.m_ready[3] = true; app.m_modCount[1] = 3; app.m_modsOld[1] = true; app.m_crashed = true; Downloading(app); NewVersion(app); app.m_otherVersion = "1.0.2"; app.m_otherOlder = true; } },
        { "7-home-mods-old", [](App& app) { app.m_page = App::Page::Home; app.m_ready[2] = true; app.m_modCount[0] = 1; app.m_modsOld[0] = true; app.m_updates = App::Updates::Current; } },
        { "10-running", [](App& app) { app.m_page = App::Page::Running; } },
        { "11-closed", [](App& app) { app.m_page = App::Page::Closed; app.m_message = "The launcher is already open."; } },
    };
    const int width = static_cast<int>(static_cast<float>(page.width) * scale);
    const int height = static_cast<int>(static_cast<float>(page.height) * scale);
    // A relative folder counts from the folder this program was started in,
    // which on Windows is often not the one the caller has in mind. So the
    // whole path is used and printed.
    std::error_code ec;
    const std::filesystem::path full = std::filesystem::absolute(launcher::FromUtf8(where), ec).lexically_normal();
    if (!ec)
        std::filesystem::create_directories(full, ec);
    if (ec || !std::filesystem::is_directory(full, ec))
        return FailQuietly("Can't make the folder " + launcher::ToUtf8(full.empty() ? launcher::FromUtf8(where) : full));
    SDL_Surface* surface = SDL_CreateSurface(width, height, SDL_PIXELFORMAT_RGBA32);
    SDL_Renderer* renderer = surface != nullptr ? SDL_CreateSoftwareRenderer(surface) : nullptr;
    if (renderer == nullptr)
        return FailQuietly(std::string("Nothing can be drawn: ") + SDL_GetError());
    const std::unique_ptr<launcher::System> system = launcher::RealSystem();
    launcher::art::Load(renderer);
    int result = 0;
    for (const Picture& picture : pictures) {
        ImGui::CreateContext();
        ImGuiIO& io = ImGui::GetIO();
        io.IniFilename = nullptr;
        io.DisplaySize = ImVec2(static_cast<float>(width), static_cast<float>(height));
        ImGui_ImplSDLRenderer3_Init(renderer);
        launcher::theme::Load();
        launcher::theme::SetUnit(scale);
        {
            App app(*system);
            app.m_pictures = true;
            app.m_canIwd2ee = true;
            app.m_ready[0] = true;
            app.m_root = "D:\\iwd2r\\iwd2r data";
            app.m_version = launcher::OwnVersion().Text();
            picture.fill(app);
            // The second frame knows how large everything is, the third is
            // the one to keep.
            for (int i = 0; i < 4; ++i) {
                io.DeltaTime = 0.3f;
                ImGui_ImplSDLRenderer3_NewFrame();
                Frame(app, renderer, io.DisplaySize.x, io.DisplaySize.y);
            }
            SDL_RenderPresent(renderer);
        }
        const std::string file = launcher::ToUtf8(full / (std::string(picture.name) + ".png"));
        if (!SDL_SavePNG(surface, file.c_str()) || !launcher::IsFile(launcher::FromUtf8(file)))
            result = FailQuietly(file + ": " + SDL_GetError());
        else
            std::printf("%s\n", file.c_str());
        ImGui_ImplSDLRenderer3_Shutdown();
        ImGui::DestroyContext();
    }
    launcher::art::Free();
    SDL_DestroyRenderer(renderer);
    SDL_DestroySurface(surface);
    return result;
}

}

int main(int argc, char** argv)
{
    // Called by a mod's installer (core/weidu.h).
    if (argc > 1 && std::strcmp(argv[1], "--oggdec") == 0)
        return launcher::RunOggdec(std::vector<std::string>(argv + 2, argv + argc));
    if (argc > 1 && std::strcmp(argv[1], "--folder") != 0)
        UseConsole();
    if (argc == 3 && std::strcmp(argv[1], "--unattended") == 0)
        return launcher::RunUnattended(argv[2], *launcher::RealSystem());
    if (argc >= 3 && argc <= 5 && std::strcmp(argv[1], "--pictures") == 0) {
        const launcher::ScreenSize usual = { 1040, 720 };
        const launcher::ScreenSize least = { static_cast<int>(kLeastWidth), static_cast<int>(kLeastHeight) };
        return DrawPictures(argv[2], argc >= 4 ? std::clamp(static_cast<float>(std::atof(argv[3])), 0.5f, 4.0f) : 1.0f, argc == 5 && std::strcmp(argv[4], "least") == 0 ? least : usual);
    }
    if (argc == 3 && std::strcmp(argv[1], "--folder") == 0)
        return RunWindow(argv[2]);
    if (argc > 1) {
        std::fprintf(stderr, "usage: iwd2r-launcher [--folder DIR | --unattended FILE | --pictures DIR [SCALE [least]]]\n");
        return 2;
    }
    return RunWindow({});
}

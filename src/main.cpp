#include "main.h"

#include "mfc.h"
#ifdef IWD2R_IWD2EE
#include "Iwd2eeSeam.h"
#endif

#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <string>

#include "CBaldurChitin.h"
#include "CScreenWorld.h"
#include "CUIPanel.h"
#include "OpeningMusic.h"
#include "ScreenLayout.h"
#include "music/music.h"
#include "platform/area_pack.h"
#include "platform/backdrop.h"
#include "platform/bug_report.h"
#include "platform/classic_look.h"
#include "platform/creature_pack.h"
#include "platform/data_dir.h"
#include "platform/creature_outline.h"
#include "platform/follow_camera.h"
#include "platform/grey_pause.h"
#include "platform/health_bars.h"
#include "platform/spell_area.h"
#include "platform/gamepad.h"
#include "platform/lighting.h"
#include "platform/limb_motion.h"
#include "platform/main_menu.h"
#include "platform/main_menu_option.h"
#include "platform/map_layer.h"
#include "platform/movie.h"
#include "platform/os_pointer.h"
#include "platform/portraits.h"
#include "platform/present.h"
#include "platform/quiet.h"
#include "platform/sprite_layer.h"
#include "platform/text_layer.h"
#include "platform/ui_pack.h"
#include "platform/voices.h"
#include "platform/highlight_key.h"
#include "platform/player_options.h"
#include "platform/quick_saves.h"
#include "platform/wasd.h"
#include "platform/window.h"
#include "render/smooth_motion.h"
#include "render/text_capture.h"
#include "render/world_zoom.h"

// 0x421820 was IsSupportedOS, removed with the OS version check.

int iwd2r_main(int argc, char** argv)
{
    // The presenter's GPU probe, run by the game itself in a child process
    // (platform/present.h, SetBackend): nothing else starts. _Exit skips
    // SDL_Quit and the static destructors, so a Vulkan stack that breaks
    // the process after a failed device creation (Windows Sandbox's)
    // cannot change the verdict already printed.
    for (int index = 1; index < argc; index++) {
        if (std::strcmp(argv[index], "--probe-gpu") == 0) {
            const int code = platform::present::RunGpuProbe();
            std::fflush(stdout);
            std::_Exit(code);
        }
    }

    platform::window::InstallFatalMessageBox();
    // First: everything below reads icewind2.ini and game folders relative to the working directory.
    if (!platform::ResolveDataDir()) {
        return 2;
    }
#ifdef IWD2R_IWD2EE
    ::iwd2ee::DetectInstall();
#endif

    // The same decision as CBaldurChitin's constructor (iwd2r::ReadScreenSize):
    // Resolution (a width or "desktop"), Height and Scale, at least 800x600
    // inside the engine. Any size runs; the layout is generalised by
    // iwd2r::ComputeScreenLayout.
    const iwd2r::ScreenSize screen = iwd2r::ReadScreenSize(".\\Icewind2.ini");
    if (!screen.ok) {
        platform::ReportFatal(screen.error.c_str(), "iwd2r");
        return 3;
    }
    for (const std::string& notice : screen.notices) {
        std::fprintf(stderr, "iwd2r: %s\n", notice.c_str());
    }

    // Program Options/Presenter (classic, the default, gpu or auto), Scale
    // Filter (nearest, sharp, smooth, fsr or nis) and Sharpness (0 to 1,
    // for fsr and nis): which presenter shows the frames and how the gpu
    // one scales them. Set before InitScreen makes the window. gpu and auto
    // are opt-in; both run the GPU probe in a child process first, because
    // loading a broken Vulkan stack (Windows Sandbox's) crashes the process
    // even when the device creation fails.
    char presenter[32];
    char filter[32];
    char sharpness[32];
    GetPrivateProfileStringA("Program Options", "Presenter", "classic", presenter, sizeof(presenter), ".\\Icewind2.ini");
    GetPrivateProfileStringA("Program Options", "Scale Filter", "", filter, sizeof(filter), ".\\Icewind2.ini");
    GetPrivateProfileStringA("Program Options", "Sharpness", "", sharpness, sizeof(sharpness), ".\\Icewind2.ini");
    // Whether the INI sets them (an empty value counts as unset).
    const bool filterSet = filter[0] != '\0';
    const bool sharpnessSet = sharpness[0] != '\0';
    const std::string filterText = filterSet ? filter : "nearest";
    const std::string sharpnessText = sharpnessSet ? sharpness : "0.5";
    platform::present::BackendKind backend = platform::present::BackendKind::Classic;
    if (!platform::present::ParseBackendKind(presenter, &backend)) {
        std::cerr << "iwd2r: Presenter=" << presenter << " is not classic, gpu or auto; using classic" << std::endl;
    }
    platform::present::Filter scaleFilter = platform::present::Filter::Nearest;
    if (!platform::present::ParseFilter(filterText.c_str(), &scaleFilter)) {
        std::cerr << "iwd2r: Scale Filter=" << filterText << " is not nearest, sharp, smooth, fsr or nis; using nearest" << std::endl;
    }
    float sharpen = 0.5f;
    if (!platform::present::ParseSharpness(sharpnessText.c_str(), &sharpen)) {
        std::cerr << "iwd2r: Sharpness=" << sharpnessText << " is not a number from 0 to 1; using 0.5" << std::endl;
    }
    if (backend == platform::present::BackendKind::Classic && (filterSet || sharpnessSet)) {
        std::string set;
        if (filterSet) {
            set = "Scale Filter=" + filterText;
        }
        if (sharpnessSet) {
            set += std::string(filterSet ? ", " : "") + "Sharpness=" + sharpnessText;
        }
        std::cerr << "iwd2r: " << set << " ignored: the classic presenter has no filters (until Ctrl+Shift+R switches to gpu)" << std::endl;
    }
    platform::present::SetBackend(backend);
    platform::present::SetFilter(scaleFilter);
    platform::present::SetSharpness(sharpen);

    // Program Options/V-Sync (on or off; kVSyncDefault): the gpu presenter
    // changes the picture only between two of the screen's own.
    char vsync[16];
    GetPrivateProfileStringA("Program Options", "V-Sync", platform::present::kVSyncDefault ? "on" : "off", vsync, sizeof(vsync), ".\\Icewind2.ini");
    platform::present::SetVSync(_stricmp(vsync, "on") == 0 || strcmp(vsync, "1") == 0);

    // Program Options/Fit Menus (1, the default, or 0): the 800x600 screens
    // fill the window's height (ScreenLayout.h). Needs the gpu presenter and
    // a Scale Filter other than nearest.
    iwd2r::SetFitMenus(GetPrivateProfileIntA("Program Options", "Fit Menus", 1, ".\\Icewind2.ini") != 0);

    // Program Options/Short Music Pauses (1, the default, or 0): an area's song
    // starts at once and comes back after 80 seconds (musicSetLongestPause);
    // with 0 the original's minutes of silence stay. A new game's first song
    // waits for the talk it begins with (OpeningMusic.h).
    const bool shortPauses = GetPrivateProfileIntA("Program Options", "Short Music Pauses", 1, ".\\Icewind2.ini") != 0;
    musicSetLongestPause(shortPauses ? 2 : -1);
    iwd2r::opening_music::SetOn(shortPauses);

    // Program Options/Mute In Background (0, the default, or 1): no sound while
    // another window is in front (platform/quiet.h).
    platform::quiet::SetOn(GetPrivateProfileIntA("Program Options", "Mute In Background", 0, ".\\Icewind2.ini") != 0);

    // Program Options/Text Renderer (classic, the default, or scalable) and
    // Text Font Scale (0.5 to 2, default 1): scalable draws the text with
    // TrueType faces at window resolution over the presented frame
    // (render/text_capture.h); classic installs nothing and every byte drawn
    // is the original's. Ctrl+Shift+T switches between them while playing.
    char textRenderer[32];
    char textFontScale[32];
    GetPrivateProfileStringA("Program Options", "Text Renderer", "classic", textRenderer, sizeof(textRenderer), ".\\Icewind2.ini");
    GetPrivateProfileStringA("Program Options", "Text Font Scale", "", textFontScale, sizeof(textFontScale), ".\\Icewind2.ini");
    bool scalableText = false;
    if (!platform::text::ParseRenderer(textRenderer, &scalableText)) {
        std::cerr << "iwd2r: Text Renderer=" << textRenderer << " is not classic or scalable; using classic" << std::endl;
    }
    float fontScale = 1.0f;
    if (textFontScale[0] != '\0' && !platform::text::ParseFontScale(textFontScale, &fontScale)) {
        std::cerr << "iwd2r: Text Font Scale=" << textFontScale << " is not a number from 0.5 to 2; using 1" << std::endl;
        fontScale = 1.0f;
    }
    platform::text::SetFontScale(fontScale);
    if (scalableText) {
        render::text_capture::Install();
    }
    platform::text::SetToggleHandler(render::text_capture::Toggle);
    // The capture belongs to this run (tests run the engine in-process).
    struct TextCaptureGuard {
        ~TextCaptureGuard()
        {
            platform::text::SetToggleHandler(nullptr);
            render::text_capture::Uninstall();
        }
    } textCaptureGuard;

    // Program Options/Smooth Creatures (0, the default, or 1): the world's
    // creatures are shown at the window's resolution with their edges
    // smoothed (platform/sprite_layer.h). Only the presented image changes.
    // Ctrl+Shift+C switches it while playing.
    // At World Scale 1 with an HD pack the finer art is there as well, for the
    // camera zoom (the world starts nearer then), and at zoom 1 its averages
    // are in the frame itself.
    char hdPack[MAX_PATH] = "";
    GetPrivateProfileStringA("Program Options", "HD Pack", "", hdPack, sizeof(hdPack), ".\\Icewind2.ini");
    const bool fineAtOne = render::world_zoom::FineAtOne(screen.scale, screen.width, hdPack[0] != '\0');
    const int factor = fineAtOne ? 2 : platform::sprites::FactorFor(screen.scale);
    render::world_zoom::SetDirectAtOne(fineAtOne);
    const bool smoothCreatures = GetPrivateProfileIntA("Program Options", "Smooth Creatures", 0, ".\\Icewind2.ini") != 0;
    platform::sprites::WorldLayer().SetFactor(factor);
    if (factor == 0 && smoothCreatures) {
        std::cerr << "iwd2r: Smooth Creatures=1 shows nothing at World Scale=1 (one game pixel is one screen pixel); set World Scale=2 or more" << std::endl;
    }
    platform::sprites::SetEnabled(smoothCreatures && factor != 0);

    // Program Options/Creature Pack=<folder>: with Smooth Creatures on, the
    // creatures come from the HD pack's 4x images (platform/creature_pack.h).
    char creaturePack[MAX_PATH] = "";
    GetPrivateProfileStringA("Program Options", "Creature Pack", "", creaturePack, sizeof(creaturePack), ".\\Icewind2.ini");
    if (!platform::creature_pack::SetFolder(creaturePack)) {
        std::cerr << "iwd2r: Creature Pack: no .I2C files in " << creaturePack << "; creatures are smoothed without it" << std::endl;
    } else if (creaturePack[0] != '\0') {
        std::cerr << "iwd2r: Creature Pack: " << creaturePack << (smoothCreatures ? "" : " (not used until Smooth Creatures=1)") << std::endl;
    }

    // Program Options/Limb Maps=<folder> (the HD pack's limbs folder, when it
    // has one, without the key) and Smooth Limbs (on, the default, or off):
    // with Smooth Motion and the pack, creatures glide from pose to pose
    // (platform/limb_motion.h). Ctrl+Shift+I switches it while playing.
    char limbMaps[MAX_PATH] = "";
    char smoothLimbsText[16];
    GetPrivateProfileStringA("Program Options", "Limb Maps", "", limbMaps, sizeof(limbMaps), ".\\Icewind2.ini");
    const std::string packLimbs = std::string(hdPack) + "/limbs";
    GetPrivateProfileStringA("Program Options", "Smooth Limbs", "on", smoothLimbsText, sizeof(smoothLimbsText), ".\\Icewind2.ini");
    if (limbMaps[0] == '\0' && hdPack[0] != '\0') {
        platform::limb_motion::SetFolder(packLimbs);
    } else if (!platform::limb_motion::SetFolder(limbMaps)) {
        std::cerr << "iwd2r: Limb Maps: no .I2M files in " << limbMaps << "; poses change as in the original" << std::endl;
    }
    bool smoothLimbs = true;
    if (!platform::limb_motion::ParseOption(smoothLimbsText, &smoothLimbs)) {
        std::cerr << "iwd2r: Smooth Limbs=" << smoothLimbsText << " is not on or off; using off" << std::endl;
    }
    platform::limb_motion::SetOn(smoothLimbs);

    // Program Options/Zoom (on, the default, or off): the mouse wheel over the
    // world moves the camera (render/world_zoom.h), between Zoom Min (0.5 to
    // 1) and Zoom Max (1 to 2), from Zoom Start on. At 800x600 or World Scale
    // 1 there is nothing to gain below 1.
    char zoomText[32];
    char zoomMin[32];
    char zoomMax[32];
    char zoomStart[32];
    GetPrivateProfileStringA("Program Options", "Zoom", "on", zoomText, sizeof(zoomText), ".\\Icewind2.ini");
    GetPrivateProfileStringA("Program Options", "Zoom Min", "0.5", zoomMin, sizeof(zoomMin), ".\\Icewind2.ini");
    GetPrivateProfileStringA("Program Options", "Zoom Max", fineAtOne ? "2" : "1.5", zoomMax, sizeof(zoomMax), ".\\Icewind2.ini");
    GetPrivateProfileStringA("Program Options", "Zoom Start", fineAtOne ? "1.5" : "1", zoomStart, sizeof(zoomStart), ".\\Icewind2.ini");
    const render::world_zoom::Option zoom = render::world_zoom::ParseOption(zoomText, zoomMin, zoomMax, zoomStart);
    if (!zoom.error.empty()) {
        std::cerr << "iwd2r: " << zoom.error << std::endl;
    }
    render::world_zoom::SetRange(zoom.on, screen.scale >= 2 && screen.width > 800 ? zoom.least : 1, zoom.most, zoom.start);

    // Program Options/Lighting (classic, the default, or hd): torches, fires
    // and spells light the world around them (platform/lighting.h). Needs the
    // gpu presenter. Ctrl+Shift+L switches it while playing.
    char lightingText[32];
    GetPrivateProfileStringA("Program Options", "Lighting", "classic", lightingText, sizeof(lightingText), ".\\Icewind2.ini");
    bool lighting = false;
    if (!platform::lighting::ParseOption(lightingText, &lighting)) {
        std::cerr << "iwd2r: Lighting=" << lightingText << " is not classic or hd; using classic" << std::endl;
    }
    platform::lighting::SetOn(lighting);
    // Program Options/Lighting Strength, 0 to 100.
    platform::lighting::SetStrength(GetPrivateProfileIntA("Program Options", "Lighting Strength", platform::lighting::kUsualStrength, ".\\Icewind2.ini"));

    // Program Options/Smooth Motion (off, the default, or on): the world is
    // drawn as often as the screen shows a picture (render/smooth_motion.h).
    char smoothMotionText[32];
    GetPrivateProfileStringA("Program Options", "Smooth Motion", "off", smoothMotionText, sizeof(smoothMotionText), ".\\Icewind2.ini");
    bool smoothMotion = false;
    if (!render::smooth_motion::ParseOption(smoothMotionText, &smoothMotion)) {
        std::cerr << "iwd2r: Smooth Motion=" << smoothMotionText << " is not on or off; using off" << std::endl;
    }
    render::smooth_motion::SetOn(smoothMotion);

    // Program Options/Smooth Pointer (on, the default, or off): the mouse
    // pointer is the system's with the game's picture and follows the hand at
    // once (render/mouse_pointer.h). Off, it is drawn into the game's frames.
    char smoothPointer[16];
    GetPrivateProfileStringA("Program Options", "Smooth Pointer", "on", smoothPointer, sizeof(smoothPointer), ".\\Icewind2.ini");
    platform::os_pointer::SetOn(std::string(smoothPointer) != "off" && std::string(smoothPointer) != "0");

    // Program Options/Controller (off, the default, or on): the optional
    // local SDL3 gamepad (platform/gamepad.h, issue #384 P1). Off, the
    // engine sees no controller input; no build option is needed.
    char controllerText[32];
    GetPrivateProfileStringA("Program Options", "Controller", "off", controllerText, sizeof(controllerText), ".\\Icewind2.ini");
    bool controller = false;
    if (!platform::gamepad::ParseEnabled(controllerText, &controller)) {
        std::cerr << "iwd2r: Controller=" << controllerText << " is not on or off; using off" << std::endl;
    }
    platform::gamepad::SetEnabled(controller);

    // Program Options/WASD Panning (off, the default, or on): W, A, S and D
    // move the view of the world (platform/wasd.h). Ctrl+Shift+W switches it.
    char wasdText[16];
    GetPrivateProfileStringA("Program Options", "WASD Panning", "off", wasdText, sizeof(wasdText), ".\\Icewind2.ini");
    bool wasdPanning = false;
    if (!platform::wasd::ParseOption(wasdText, &wasdPanning)) {
        std::cerr << "iwd2r: WASD Panning=" << wasdText << " is not on or off; using off" << std::endl;
    }
    platform::wasd::SetOn(wasdPanning);
    // Program Options/Follow Camera (off, the default, or on): the view stays
    // over the group while it walks (platform/follow_camera.h). Ctrl+Shift+G
    // switches it.
    char followText[16];
    GetPrivateProfileStringA("Program Options", "Follow Camera", "off", followText, sizeof(followText), ".\\Icewind2.ini");
    bool followCamera = false;
    if (!platform::follow_camera::ParseOption(followText, &followCamera)) {
        std::cerr << "iwd2r: Follow Camera=" << followText << " is not on or off; using off" << std::endl;
    }
    platform::follow_camera::SetOn(followCamera);
    // Program Options/Health Bars (off, the default, or on): in a fight a bar
    // over each creature (platform/health_bars.h). Ctrl+Shift+J switches it.
    char barsText[16];
    GetPrivateProfileStringA("Program Options", "Health Bars", "off", barsText, sizeof(barsText), ".\\Icewind2.ini");
    bool healthBars = false;
    if (!platform::health_bars::ParseOption(barsText, &healthBars)) {
        std::cerr << "iwd2r: Health Bars=" << barsText << " is not on or off; using off" << std::endl;
    }
    platform::health_bars::SetOn(healthBars);
    // Program Options/Creature Outline (off, the default, pointed or all): a
    // line around the creature under the pointer, and around the others
    // (platform/creature_outline.h). Ctrl+Shift+U goes on to the next.
    char outlineText[16];
    GetPrivateProfileStringA("Program Options", "Creature Outline", "off", outlineText, sizeof(outlineText), ".\\Icewind2.ini");
    platform::creature_outline::Mode outline = platform::creature_outline::Mode::Off;
    if (!platform::creature_outline::ParseOption(outlineText, &outline)) {
        std::cerr << "iwd2r: Creature Outline=" << outlineText << " is not off, pointed or all; using off" << std::endl;
    }
    platform::creature_outline::Set(outline);
    // Program Options/Grey Pause (off is the default): the world loses its
    // colour while the game is paused (platform/grey_pause.h). Ctrl+Shift+Y
    // switches it.
    char greyText[16];
    GetPrivateProfileStringA("Program Options", "Grey Pause", "off", greyText, sizeof(greyText), ".\\Icewind2.ini");
    bool greyPause = false;
    if (!platform::grey_pause::ParseOption(greyText, &greyPause)) {
        std::cerr << "iwd2r: Grey Pause=" << greyText << " is not on or off; using off" << std::endl;
    }
    platform::grey_pause::SetOn(greyPause);
    // Program Options/Spell Area (off, the default, or on): what an aimed spell
    // will reach (platform/spell_area.h). Ctrl+Shift+K switches it.
    char areaText[16];
    GetPrivateProfileStringA("Program Options", "Spell Area", "off", areaText, sizeof(areaText), ".\\Icewind2.ini");
    bool spellArea = false;
    if (!platform::spell_area::ParseOption(areaText, &spellArea)) {
        std::cerr << "iwd2r: Spell Area=" << areaText << " is not on or off; using off" << std::endl;
    }
    platform::spell_area::SetOn(spellArea);
    // Program Options/Highlight Key (Alt, the default, or another key's name):
    // shows doors and containers while it is held (platform/highlight_key.h).
    char highlightText[32];
    GetPrivateProfileStringA("Program Options", "Highlight Key", "Alt", highlightText, sizeof(highlightText), ".\\Icewind2.ini");
    int highlightKey = VK_MENU;
    if (!platform::highlight_key::ParseOption(highlightText, &highlightKey)) {
        std::cerr << "iwd2r: Highlight Key=" << highlightText << " is no key for it; using Alt" << std::endl;
    }
    platform::highlight_key::Set(highlightKey);
    // The player's switches that are on or off (platform/player_options.h).
    platform::player_options::Load(
        [](const char* key) {
            char text[16];
            GetPrivateProfileStringA("Program Options", key, "off", text, sizeof(text), ".\\Icewind2.ini");
            return std::string(text);
        },
        [](const std::string& line) { std::cerr << "iwd2r: " << line << std::endl; });
    // Program Options/Quick Saves (off, the default, on, or 1 to 10): how many
    // quick saves are kept (platform/quick_saves.h).
    char quickSavesText[16];
    GetPrivateProfileStringA("Program Options", "Quick Saves", "off", quickSavesText, sizeof(quickSavesText), ".\\Icewind2.ini");
    int quickSaves = 0;
    if (!platform::quick_saves::ParseOption(quickSavesText, &quickSaves)) {
        std::cerr << "iwd2r: Quick Saves=" << quickSavesText << " is not off or a number from 1 to 10; using off" << std::endl;
    }
    platform::quick_saves::SetKeep(quickSaves);

    // Program Options/Bug Report Key (Ctrl+Shift+B, or off): opens the panel
    // that saves a report of a bug (platform/bug_report.h).
    char bugReportKey[64];
    GetPrivateProfileStringA("Program Options", "Bug Report Key", "Ctrl+Shift+B", bugReportKey, sizeof(bugReportKey), ".\\Icewind2.ini");
    if (!platform::bug_report::SetKey(bugReportKey)) {
        std::cerr << "iwd2r: Bug Report Key=" << bugReportKey << " is no key like Ctrl+Shift+B, F9 or off; using Ctrl+Shift+B" << std::endl;
    }

    // Program Options/Close Question (off, the default, or on): whether closing
    // the window asks first, as the original does.
    char closeQuestion[16];
    GetPrivateProfileStringA("Program Options", "Close Question", "off", closeQuestion, sizeof(closeQuestion), ".\\Icewind2.ini");
    platform::window::g_closeQuestion = std::string(closeQuestion) == "on" || std::string(closeQuestion) == "1";

    // Program Options/Classic Look Key (Insert, or off): the original's picture
    // and back while playing (platform/classic_look.h).
    char classicLookKey[64];
    GetPrivateProfileStringA("Program Options", "Classic Look Key", platform::classic_look::kDefaultKey, classicLookKey, sizeof(classicLookKey), ".\\Icewind2.ini");
    if (!platform::classic_look::SetKey(classicLookKey)) {
        std::cerr << "iwd2r: Classic Look Key=" << classicLookKey << " is no key like Insert, Ctrl+Shift+H or off; using " << platform::classic_look::kDefaultKey << std::endl;
        platform::classic_look::SetKey(platform::classic_look::kDefaultKey);
    }
    platform::classic_look::Reset();
    platform::classic_look::SetRedraw([] {
        if (g_pChitin != NULL) {
            g_pChitin->RedrawScreen();
        }
    });
    // The hint about it: the world is on the screen, and the talk that opens
    // the story is over.
    platform::classic_look::SetHintWhen([talked = false]() mutable {
        if (g_pBaldurChitin == NULL || g_pBaldurChitin->m_pEngineWorld == NULL
            || g_pBaldurChitin->pActiveEngine != g_pBaldurChitin->m_pEngineWorld) {
            talked = false;
            return false;
        }
        CUIPanel* pDialog = g_pBaldurChitin->m_pEngineWorld->GetManager()->GetPanel(7);
        const bool talking = pDialog != NULL && pDialog->m_bActive;
        talked = talked || talking;
        return talked && !talking;
    });
    struct ClassicLookGuard {
        ~ClassicLookGuard()
        {
            platform::classic_look::SetRedraw(nullptr);
            platform::classic_look::SetHintWhen(nullptr);
            platform::classic_look::Reset();
        }
    } classicLookGuard;

    platform::bug_report::About about;
#ifdef IWD2R_IWD2EE
    if (::iwd2ee::g_iwd2eeActive) {
        about.edition = "Icewind Dale II: Enhanced Edition";
    }
#endif
    about.hdPack = hdPack;
    about.creaturePack = creaturePack;
    platform::bug_report::SetAbout(about);

    // Program Options/HD Pack=<folder>: the pack's movies, chapter screens,
    // portraits, maps and interface (platform/movie.h, backdrop.h, portraits.h,
    // area_pack.h, ui_pack.h).
    bool packMovies = false;
    if (hdPack[0] != '\0') {
        packMovies = platform::movie::SetFolder(hdPack);
        // Program Options/HD Chapters (1, the default, or 0): 0 keeps the
        // original's chapter pictures beside the rest of the pack.
        const bool chapters = GetPrivateProfileIntA("Program Options", "HD Chapters", 1, ".\\Icewind2.ini") != 0 && platform::backdrop::SetFolder(hdPack);
        const bool portraits = platform::portraits::SetFolder(hdPack);
        const bool maps = platform::area_pack::SetFolder(hdPack);
        const bool ui = platform::ui_pack::SetFolder(hdPack);
        const bool voices = platform::voices::SetFolder(hdPack);
        platform::map_layer::World().SetFactor(factor);
        platform::sprites::WorldLayer().SetMap(&platform::map_layer::World());
        platform::map_layer::SetEnabled(maps && factor != 0);
        std::cerr << "iwd2r: HD Pack: " << hdPack << (maps ? factor != 0 ? ", maps" : ", maps (not shown at World Scale=1)" : ", no maps") << (packMovies ? ", movies" : ", no movies") << (chapters ? ", chapter screens" : ", no chapter screens") << (portraits ? ", portraits" : ", no portraits") << (ui ? ", interface" : ", no interface") << (voices ? ", voices" : ", no voices") << std::endl;
    }

    // Program Options/Main Menu (auto, new or original): our own start screen
    // (platform/main_menu.h), with its pictures beside the program.
    char mainMenu[32];
    GetPrivateProfileStringA("Program Options", "Main Menu", "", mainMenu, sizeof(mainMenu), ".\\Icewind2.ini");
    const auto menuChoice = platform::main_menu::ParseChoice(mainMenu);
    if (!menuChoice && mainMenu[0] != '\0') {
        std::cerr << "iwd2r: Main Menu=" << mainMenu << " is not auto, new or original; using " << platform::main_menu::Name(platform::main_menu::kDefault) << std::endl;
    }
    platform::main_menu::SetOn(platform::main_menu::Shows(menuChoice.value_or(platform::main_menu::kDefault), platform::ui_pack::Available()));
    const char* const programFolder = SDL_GetBasePath();
    platform::main_menu::SetFolder(std::string(programFolder != nullptr ? programFolder : "") + "menu");

    // Program Options/Original Movies (0, 1, the default, or 2): without the HD
    // pack's movies the game's own play, with 2 the logos of the start as well
    // (platform/movie.h). With the pack's, those are all there is.
    const int originalMovies = GetPrivateProfileIntA("Program Options", "Original Movies", 1, ".\\Icewind2.ini");
    platform::movie::SetOriginals(packMovies ? 0 : std::clamp(originalMovies, 0, 2));

    // Ruling R27: the window's client area is the engine's screen, so
    // GetSystemMetrics(SM_CXSCREEN) must report the game resolution before
    // CBaldurChitin's constructor reads it. The window is that screen times
    // the scale (World Scale, which defaults to Scale); the UI panels are
    // shown at the Scale that fits (screen.worldUiScale, fullUiScale).
    if (!platform::window::InitScreen(screen.width, screen.height, screen.scale, screen.worldUiScale)) {
        platform::ReportFatal("SDL video could not start.", "iwd2r");
        return 4;
    }

    std::cout << std::endl;
    std::cout << "BEGIN LOGGING SESSION";
    std::cout << std::endl;

    // NULL module: GetModuleFileNameA reports the running executable.
    CChitin::GetGameVersionInfo(NULL);

    CChitin::FixReadonlyPermissions();

    std::string cmdLine;
    for (int index = 1; index < argc; index++) {
        if (index > 1) {
            cmdLine += ' ';
        }
        cmdLine += argv[index];
    }

    CBaldurChitin baldurChitin;
    if (baldurChitin.field_1932 != 0) {
        return 0;
    }

    // The constructor applied the layout; the presenter's regions follow
    // the screen the engine shows from here (only while World Scale differs
    // from Scale), until baldurChitin goes out of scope.
    platform::window::SetRegionSource(iwd2r::CurrentRegions);
    struct RegionSourceGuard {
        ~RegionSourceGuard() { platform::window::SetRegionSource(nullptr); }
    } regionSourceGuard;

    // A movie the player quit from while another window had the focus.
    struct MovieGuard {
        ~MovieGuard()
        {
            platform::movie::SetFolder("");
            platform::movie::SetOriginals(0);
        }
    } movieGuard;

    baldurChitin.Init(NULL);
    // The HD pack's voices are resources like the files in override.
    if (platform::voices::Available()) {
        baldurChitin.cDimm.AddToDirectoryList(CString(platform::voices::SoundFolder().c_str()), TRUE);
    }

    int rc = baldurChitin.WinMain(NULL, NULL, cmdLine.data(), SW_SHOW);

    // DestroyServices has told the engine's threads to end, but nothing waits
    // for them: one still in its loop would read baldurChitin after it is
    // gone. The message thread sleeps a second between looks at its flag.
    for (HANDLE hThread : { baldurChitin.m_hMusicThread, baldurChitin.m_hMessageThread, baldurChitin.m_hRSThread, baldurChitin.m_hMainAIThread }) {
        // A thread that saw the flag too late may only now have suspended
        // itself: resume it at every look. At most 3 seconds.
        DWORD dwResult = WAIT_OBJECT_0;
        for (int nTry = 0; hThread != NULL && nTry < 60; nTry++) {
            ResumeThread(hThread);
            dwResult = WaitForSingleObject(hThread, 50);
            if (dwResult != WAIT_TIMEOUT) {
                break;
            }
        }
        if (dwResult == WAIT_TIMEOUT) {
            std::cerr << "iwd2r: an engine thread did not end in time" << std::endl;
        }
    }
    return rc;
}

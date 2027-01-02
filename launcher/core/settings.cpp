#include "launcher/core/settings.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>

namespace launcher {

namespace {

    const char kProgram[] = "Program Options";
    const char kGame[] = "Game Options";
    const char* const kVolumeKeys[] = { "Volume Music", "Volume Voices", "Volume Ambients", "Volume SFX", "Volume Movie" };
    const char* const kVolumeIds[] = { "music", "voices", "ambients", "effects", "movies" };

    // The heights the original gives these widths (docs/running.md, Height).
    int UsualHeight(int width)
    {
        switch (width) {
        case 800:
            return 600;
        case 1024:
            return 768;
        case 1600:
            return 1200;
        case 2048:
            return 1536;
        default:
            return width * 9 / 16;
        }
    }

    std::string Outline(const std::string& text)
    {
        return text == "pointed" || text == "all" ? text : "off";
    }

    int InRange(int64_t value, int low, int high)
    {
        return static_cast<int>(std::max<int64_t>(low, std::min<int64_t>(high, value)));
    }

    // A size as the game reads it: two decimals at most.
    double UiSizeInRange(double value)
    {
        return std::round(std::max(1.0, std::min(4.0, value)) * 100) / 100;
    }

    std::string SizeText(double size)
    {
        char text[32];
        std::snprintf(text, sizeof(text), "%g", size);
        return text;
    }

    double UiSizeFrom(const Json& value, double fallback)
    {
        if (value.kind() == Json::Kind::Number)
            return value.AsNumber() <= 0 ? 0 : UiSizeInRange(value.AsNumber());
        return value.AsText() == "auto" ? 0 : fallback;
    }

    // "auto" or a missing value is 0.
    int SizeFrom(const Json& value, int fallback)
    {
        if (value.kind() == Json::Kind::Number)
            return InRange(value.AsInt(), 0, 4);
        return value.AsText() == "auto" ? 0 : fallback;
    }

    Json SizeTo(int size)
    {
        return size == 0 ? Json("auto") : Json(size);
    }

    void SetFlag(IniFile& ini, const char* section, const char* key, bool on)
    {
        ini.Set(section, key, on ? "1" : "0");
    }

    void SetFolder(IniFile& ini, const char* key, const std::string& folder)
    {
        const std::optional<std::string> text = folder.empty() ? std::nullopt : ToGamePath(FromUtf8(folder));
        if (text)
            ini.Set(kProgram, key, *text);
        else
            ini.Remove(kProgram, key);
    }

}

const std::array<PauseReason, 10> kPauseReasons { {
    { "enemy-sighted", "An enemy is sighted", 0x200 },
    { "attacked", "A character is attacked", 0x2 },
    { "hit", "A character is hit", 0x4 },
    { "injured", "A character is badly hurt", 0x8 },
    { "dead", "A character dies", 0x10 },
    { "weapon-unusable", "A weapon can't be used", 0x1 },
    { "target-gone", "A target is gone", 0x20 },
    { "spell-cast", "A spell is cast", 0x400 },
    { "round-end", "A round ends", 0x40 },
    { "trap-found", "A trap is found", 0 },
} };

bool Settings::Has(std::string_view extra) const
{
    for (size_t i = 0; i < std::size(kExtras); ++i) {
        if (kExtras[i].id == extra)
            return extras[i];
    }
    return false;
}

void Settings::FromJson(const Json& json)
{
    const Json& resolution = json["resolution"];
    if (resolution.AsText() == "desktop") {
        width = 0;
        height = 0;
    } else {
        const std::string text = resolution.AsText();
        const size_t cross = text.find('x');
        if (cross != std::string::npos) {
            const int w = std::atoi(text.c_str());
            const int h = std::atoi(text.c_str() + cross + 1);
            // The engine starts at 800x600 or more.
            if (w >= 800 && h >= 600 && w <= 16384 && h <= 16384) {
                width = w;
                height = h;
            }
        }
    }
    fullScreen = json["full_screen"].AsBool(fullScreen);
    uiSize = UiSizeFrom(json["ui_size"], uiSize);
    worldSize = SizeFrom(json["world_size"], worldSize);
    usePack = json["use_pack"].AsBool(usePack);
    hdPack = json["hd_pack"].AsText(hdPack);
    creaturePack = json["creature_pack"].AsText(creaturePack);
    shortPauses = json["short_music_pauses"].AsBool(shortPauses);
    muteBehind = json["mute_in_background"].AsBool(muteBehind);
    if (!json["highlight_key"].AsText().empty())
        highlightKey = json["highlight_key"].AsText();
    mainMenu = platform::main_menu::ParseChoice(json["main_menu"].AsText()).value_or(mainMenu);
    newChapters = json["new_chapters"].AsBool(newChapters);
    smoothCreatures = json["smooth_creatures"].AsBool(smoothCreatures);
    smoothMotion = json["smooth_motion"].AsBool(smoothMotion);
    vsync = json["v_sync"].AsBool(vsync);
    followCamera = json["follow_camera"].AsBool(followCamera);
    healthBars = json["health_bars"].AsBool(healthBars);
    spellArea = json["spell_area"].AsBool(spellArea);
    greyPause = json["grey_pause"].AsBool(greyPause);
    outline = Outline(json["creature_outline"].AsText());
    for (size_t i = 0; i < std::size(kExtras); ++i)
        extras[i] = json[kExtras[i].id].AsBool(extras[i]);
    quickSaves = InRange(json["quick_saves"].AsInt(quickSaves), 0, 10);
    lighting = json["lighting"].AsBool(lighting);
    lightStrength = InRange(json["lighting_strength"].AsInt(lightStrength), 0, 100);
    zoom = json["zoom"].AsBool(zoom);
    if (json.Find("quest_xp"))
        questXp = json["quest_xp"].AsBool(false);
    heartOfFury = json["heart_of_fury"].AsBool(heartOfFury);
    cheats = json["cheats"].AsBool(cheats);
    gameSpeed = InRange(json["game_speed"].AsInt(gameSpeed), 10, 60);
    sound = json["sound"].AsBool(sound);
    lookForUpdates = json["look_for_updates"].AsBool(lookForUpdates);
    for (size_t i = 0; i < volumes.size(); ++i)
        volumes[i] = InRange(json["volumes"][kVolumeIds[i]].AsInt(volumes[i]), 0, 100);
    if (const Json* list = json.Find("auto_pause")) {
        pause.fill(false);
        for (const Json& item : list->Items()) {
            for (size_t i = 0; i < kPauseReasons.size(); ++i)
                pause[i] = pause[i] || item.AsText() == kPauseReasons[i].id;
        }
    }
}

void Settings::ToJson(Json& json) const
{
    json.Set("resolution", width == 0 ? "desktop" : std::to_string(width) + "x" + std::to_string(height));
    json.Set("full_screen", fullScreen);
    json.Set("ui_size", uiSize == 0 ? Json("auto") : Json(uiSize));
    json.Set("world_size", SizeTo(worldSize));
    json.Set("use_pack", usePack);
    json.Set("hd_pack", hdPack);
    json.Set("creature_pack", creaturePack);
    json.Set("short_music_pauses", shortPauses);
    json.Set("mute_in_background", muteBehind);
    json.Set("highlight_key", highlightKey);
    json.Set("main_menu", platform::main_menu::Name(mainMenu));
    json.Set("new_chapters", newChapters);
    json.Set("smooth_creatures", smoothCreatures);
    json.Set("smooth_motion", smoothMotion);
    json.Set("follow_camera", followCamera);
    json.Set("health_bars", healthBars);
    json.Set("spell_area", spellArea);
    json.Set("grey_pause", greyPause);
    json.Set("creature_outline", outline);
    for (size_t i = 0; i < std::size(kExtras); ++i)
        json.Set(kExtras[i].id, extras[i]);
    json.Set("quick_saves", quickSaves);
    json.Set("lighting", lighting);
    json.Set("lighting_strength", lightStrength);
    json.Set("v_sync", vsync);
    json.Set("zoom", zoom);
    if (questXp)
        json.Set("quest_xp", *questXp);
    json.Set("heart_of_fury", heartOfFury);
    json.Set("cheats", cheats);
    json.Set("game_speed", gameSpeed);
    json.Set("sound", sound);
    json.Set("look_for_updates", lookForUpdates);
    Json loud = Json::Object();
    for (size_t i = 0; i < volumes.size(); ++i)
        loud.Set(kVolumeIds[i], volumes[i]);
    json.Set("volumes", loud);
    Json reasons = Json::List();
    for (size_t i = 0; i < kPauseReasons.size(); ++i) {
        if (pause[i])
            reasons.Append(kPauseReasons[i].id);
    }
    json.Set("auto_pause", reasons);
}

void Settings::FromIni(const IniFile& ini)
{
    if (const std::optional<std::string> resolution = ini.Get(kProgram, "Resolution")) {
        if (EqualsNoCase(*resolution, "desktop")) {
            width = 0;
            height = 0;
        } else if (const int w = ini.GetInt(kProgram, "Resolution", 0); w >= 800) {
            width = w;
            height = ini.GetInt(kProgram, "Height", UsualHeight(w));
        }
    }
    fullScreen = ini.GetInt(kProgram, "Full Screen", fullScreen ? 1 : 0) != 0;
    if (const std::optional<std::string> scale = ini.Get(kProgram, "Scale"))
        uiSize = EqualsNoCase(*scale, "auto") ? 0 : UiSizeInRange(std::strtod(scale->c_str(), nullptr));
    smoothCreatures = ini.GetInt(kProgram, "Smooth Creatures", smoothCreatures ? 1 : 0) != 0;
    if (const std::optional<std::string> motion = ini.Get(kProgram, "Smooth Motion"))
        smoothMotion = EqualsNoCase(*motion, "on") || *motion == "1";
    if (const std::optional<std::string> sync = ini.Get(kProgram, "V-Sync"))
        vsync = EqualsNoCase(*sync, "on") || *sync == "1";
    if (const std::optional<std::string> follow = ini.Get(kProgram, "Follow Camera"))
        followCamera = EqualsNoCase(*follow, "on") || *follow == "1";
    if (const std::optional<std::string> bars = ini.Get(kProgram, "Health Bars"))
        healthBars = EqualsNoCase(*bars, "on") || *bars == "1";
    if (const std::optional<std::string> spell = ini.Get(kProgram, "Spell Area"))
        spellArea = EqualsNoCase(*spell, "on") || *spell == "1";
    if (const std::optional<std::string> grey = ini.Get(kProgram, "Grey Pause"))
        greyPause = EqualsNoCase(*grey, "on") || *grey == "1";
    outline = Outline(ini.Get(kProgram, "Creature Outline").value_or(outline));
    for (size_t i = 0; i < std::size(kExtras); ++i) {
        if (const std::optional<std::string> extra = ini.Get(kProgram, kExtras[i].key))
            extras[i] = EqualsNoCase(*extra, "on") || *extra == "1";
    }
    if (const std::optional<std::string> saves = ini.Get(kProgram, "Quick Saves"))
        quickSaves = EqualsNoCase(*saves, "on") ? 4 : InRange(ini.GetInt(kProgram, "Quick Saves", 0), 0, 10);
    if (const std::optional<std::string> light = ini.Get(kProgram, "Lighting"))
        lighting = EqualsNoCase(*light, "hd");
    lightStrength = InRange(ini.GetInt(kProgram, "Lighting Strength", lightStrength), 0, 100);
    if (const std::optional<std::string> wheel = ini.Get(kProgram, "Zoom"))
        zoom = !EqualsNoCase(*wheel, "off") && *wheel != "0";
    hdPack = ToUtf8(FromGamePath(ini.Get(kProgram, "HD Pack").value_or(std::string())));
    creaturePack = ToUtf8(FromGamePath(ini.Get(kProgram, "Creature Pack").value_or(std::string())));
    shortPauses = ini.GetInt(kProgram, "Short Music Pauses", shortPauses ? 1 : 0) != 0;
    muteBehind = ini.GetInt(kProgram, "Mute In Background", muteBehind ? 1 : 0) != 0;
    if (const auto key = ini.Get(kProgram, "Highlight Key"); key && !key->empty())
        highlightKey = *key;
    if (const std::optional<std::string> menu = ini.Get(kProgram, "Main Menu"))
        mainMenu = platform::main_menu::ParseChoice(*menu).value_or(mainMenu);
    newChapters = ini.GetInt(kProgram, "HD Chapters", newChapters ? 1 : 0) != 0;

    std::array<int, 5> loud = volumes;
    for (size_t i = 0; i < loud.size(); ++i)
        loud[i] = InRange(ini.GetInt(kProgram, kVolumeKeys[i], loud[i]), 0, 100);
    sound = std::any_of(loud.begin(), loud.end(), [](int volume) { return volume > 0; });
    if (sound)
        volumes = loud;

    if (ini.Get(kGame, "Show Quest XP"))
        questXp = ini.GetInt(kGame, "Show Quest XP", 0) != 0;
    heartOfFury = ini.GetInt(kGame, "Nightmare Mode", heartOfFury ? 1 : 0) == 1;
    cheats = ini.GetInt(kGame, "Cheats", cheats ? 1 : 0) != 0;
    // The engine takes 30 for a value it refuses.
    const int speed = ini.GetInt(kProgram, "Maximum Frame Rate", gameSpeed);
    gameSpeed = speed >= 10 && speed <= 60 ? speed : 30;

    // A reason the player never chose stays at our default.
    const std::optional<std::string> state = ini.Get(kGame, "Auto Pause State");
    for (size_t i = 0; i < kPauseReasons.size(); ++i) {
        if (kPauseReasons[i].bit == 0)
            pause[i] = ini.GetInt(kGame, "Pause On Trap", pause[i] ? 1 : 0) != 0;
        else if (state)
            pause[i] = (static_cast<unsigned>(ini.GetInt(kGame, "Auto Pause State", 0)) & kPauseReasons[i].bit) != 0;
    }
}

bool Settings::ShowsHd(const ScreenSize& desktop) const
{
    const int w = width != 0 ? width : desktop.width;
    const int h = height != 0 ? height : desktop.height;
    // The world is never larger than the interface.
    if (worldSize == 1 || (uiSize != 0 && uiSize < 2))
        return false;
    // Scale=auto keeps the engine's height at 720 or more (ScreenLayout.cpp).
    return w == 0 || h == 0 || (w >= 1600 && h >= (uiSize == 0 ? 1440 : 1200));
}

void Settings::TurnOnHd(const ScreenSize& desktop)
{
    usePack = true;
    hdPack.clear();
    creaturePack.clear();
    smoothCreatures = true;
    zoom = true;
    // The engine shows the world no larger than the interface.
    worldSize = worldSize == 1 ? 0 : worldSize;
    const double before = uiSize == 1 ? 0 : uiSize;
    uiSize = uiSize < 2 ? 0 : uiSize;
    if (!ShowsHd(desktop)) {
        uiSize = 2; // fits where "auto" is more careful
        uiSize = ShowsHd(desktop) ? 2 : before;
    }
}

std::string Settings::WorldScale(const ScreenSize& desktop) const
{
    const int wanted = worldSize == 0 ? 2 : worldSize;
    // With Scale=auto a larger value is taken as Scale, which always fits.
    if (uiSize == 0)
        return std::to_string(wanted);
    const int w = width != 0 ? width : desktop.width;
    const int h = height != 0 ? height : desktop.height;
    if (w == 0 || h == 0)
        return "auto";
    return std::to_string(std::max(1, std::min({ wanted, static_cast<int>(uiSize), w / 800, h / 600 })));
}

std::vector<double> Settings::UiSizes(const ScreenSize& desktop) const
{
    const int w = width != 0 ? width : desktop.width;
    const int h = height != 0 ? height : desktop.height;
    Settings largest = *this;
    largest.uiSize = 0;
    const bool near2 = w != 0 && h != 0 && (ShowsHd(desktop) || largest.ShowsHd(desktop));
    std::vector<double> sizes { 0 };
    for (const double size : { 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0, 3.5, 4.0 }) {
        // The panels of the world's screen are 800 wide, and the tallest, a
        // conversation's, 284 high (EffectiveUiScales in ScreenLayout.cpp).
        const bool fits = w == 0 || h == 0 || size == 1 || (w >= 800 * size && h >= 284 * size);
        if (size == uiSize || (fits && !(near2 && size > 1 && size < 2)))
            sizes.push_back(size);
    }
    if (std::find(sizes.begin(), sizes.end(), uiSize) == sizes.end())
        sizes.insert(std::upper_bound(sizes.begin(), sizes.end(), uiSize), uiSize); // set by hand
    return sizes;
}

void Settings::ToIni(IniFile& ini, const ScreenSize& desktop) const
{
    if (width == 0) {
        ini.Set(kProgram, "Resolution", "desktop");
        ini.Remove(kProgram, "Height");
    } else {
        ini.Set(kProgram, "Resolution", std::to_string(width));
        ini.Set(kProgram, "Height", std::to_string(height));
    }
    SetFlag(ini, kProgram, "Full Screen", fullScreen);
    ini.Set(kProgram, "Scale", uiSize == 0 ? "auto" : SizeText(uiSize));
    ini.Set(kProgram, "World Scale", WorldScale(desktop));
    ini.Set(kProgram, "Presenter", "gpu");
    ini.Set(kProgram, "Text Renderer", "scalable");
    // A filter the player picked by hand stays.
    if (!ini.Get(kProgram, "Scale Filter"))
        ini.Set(kProgram, "Scale Filter", "sharp");
    SetFlag(ini, kProgram, "Smooth Creatures", smoothCreatures);
    ini.Set(kProgram, "Smooth Motion", smoothMotion ? "on" : "off");
    ini.Set(kProgram, "Follow Camera", followCamera ? "on" : "off");
    ini.Set(kProgram, "Health Bars", healthBars ? "on" : "off");
    ini.Set(kProgram, "Spell Area", spellArea ? "on" : "off");
    ini.Set(kProgram, "Grey Pause", greyPause ? "on" : "off");
    ini.Set(kProgram, "Creature Outline", outline);
    for (size_t i = 0; i < std::size(kExtras); ++i)
        ini.Set(kProgram, kExtras[i].key, extras[i] ? "on" : "off");
    ini.Set(kProgram, "Quick Saves", quickSaves > 0 ? std::to_string(quickSaves) : "off");
    ini.Set(kProgram, "Lighting", lighting ? "hd" : "classic");
    ini.Set(kProgram, "Lighting Strength", std::to_string(lightStrength));
    ini.Set(kProgram, "V-Sync", vsync ? "on" : "off");
    ini.Set(kProgram, "Zoom", zoom ? "on" : "off");
    SetFolder(ini, "HD Pack", hdPack);
    SetFolder(ini, "Creature Pack", creaturePack);
    SetFlag(ini, kProgram, "Short Music Pauses", shortPauses);
    SetFlag(ini, kProgram, "Mute In Background", muteBehind);
    ini.Set(kProgram, "Highlight Key", highlightKey);
    ini.Set(kProgram, "Main Menu", platform::main_menu::Name(mainMenu));
    SetFlag(ini, kProgram, "HD Chapters", newChapters);
    // The game lets a film be skipped once it has been seen; this one counts as
    // seen, so that nobody has to sit through three minutes to get in.
    ini.Set("Movies", "INTRO", "1");

    for (size_t i = 0; i < volumes.size(); ++i)
        ini.Set(kProgram, kVolumeKeys[i], std::to_string(sound ? volumes[i] : 0));

    if (questXp)
        SetFlag(ini, kGame, "Show Quest XP", *questXp);
    SetFlag(ini, kGame, "Nightmare Mode", heartOfFury);
    SetFlag(ini, kGame, "Cheats", cheats);
    ini.Set(kProgram, "Maximum Frame Rate", std::to_string(gameSpeed));

    // Bits the launcher has no name for stay as they are.
    unsigned state = static_cast<unsigned>(ini.GetInt(kGame, "Auto Pause State", 0));
    for (size_t i = 0; i < kPauseReasons.size(); ++i) {
        if (kPauseReasons[i].bit != 0)
            state = pause[i] ? state | kPauseReasons[i].bit : state & ~kPauseReasons[i].bit;
        else
            SetFlag(ini, kGame, "Pause On Trap", pause[i]);
    }
    ini.Set(kGame, "Auto Pause State", std::to_string(state));
}

void PointAtCopy(IniFile& ini, const std::string& folder)
{
    // "..\\vanilla\\" and not ".\\": the engine, like the original, builds a
    // wrong path from an alias that starts with one dot (CAliasList, 0x781AC0).
    const std::string home = "..\\" + folder + "\\";
    ini.Set("Alias", "HD0:", home);
    ini.Set("Alias", "CD1:", home + "Data\\");
    ini.Set("Alias", "CD2:", home + "CD2\\");
    for (int cd = 3; cd <= 9; ++cd)
        ini.Remove("Alias", "CD" + std::to_string(cd) + ":");
}

bool PointsAtCopy(const IniFile& ini, const std::string& folder)
{
    return ini.Get("Alias", "HD0:") == "..\\" + folder + "\\";
}

std::string CheckHdPack(const stdfs::path& folder)
{
    if (!IsFolder(folder))
        return "There is no such folder.";
    for (const char* part : { "areas", "movies", "chapters", "portraits" }) {
        if (FindChild(folder, part))
            return {};
    }
    return "This isn't the HD pack: it has none of the folders areas, movies, chapters and portraits.";
}

std::string CheckCreaturePack(const stdfs::path& folder)
{
    if (!IsFolder(folder))
        return "There is no such folder.";
    for (const std::string& name : ListNames(folder)) {
        if (EndsWithNoCase(name, ".i2c"))
            return {};
    }
    return "This isn't a creature pack: it has no .I2C files.";
}

}

#include "launcher/app/app.h"

#include "launcher/app/theme.h"

#include <SDL3/SDL.h>

#include <algorithm>
#include <cstdio>

namespace launcher {

using namespace theme;

namespace {

    const char kIwd2ee[] = "https://github.com/RedChimera/IWD2EE";

    void OpenLink(const std::string& address)
    {
        SDL_OpenURL(address.c_str());
    }

    // Opens a folder in the system's file manager.
    void OpenFolder(const std::string& folder)
    {
        std::string address = "file://";
#ifdef _WIN32
        address += "/";
#endif
        for (const char c : ToUtf8Generic(FromUtf8(folder))) {
            const bool plain = (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '/' || c == '-' || c == '_' || c == '.' || c == ':';
            if (plain) {
                address += c;
            } else {
                char code[4];
                std::snprintf(code, sizeof(code), "%%%02X", static_cast<unsigned>(static_cast<unsigned char>(c)));
                address += code;
            }
        }
        OpenLink(address);
    }

    int GrowText(ImGuiInputTextCallbackData* data)
    {
        if (data->EventFlag == ImGuiInputTextFlags_CallbackResize) {
            std::string* text = static_cast<std::string*>(data->UserData);
            text->resize(static_cast<size_t>(data->BufTextLen));
            data->Buf = text->data();
        }
        return 0;
    }

    bool TextField(const char* id, std::string& text, const char* hint)
    {
        return ImGui::InputTextWithHint(id, hint, text.data(), text.capacity() + 1, ImGuiInputTextFlags_CallbackResize | ImGuiInputTextFlags_EnterReturnsTrue, GrowText, &text);
    }

    bool Combo(const char* id, const std::vector<std::string>& labels, int& chosen)
    {
        bool changed = false;
        const char* shown = chosen >= 0 && chosen < static_cast<int>(labels.size()) ? labels[static_cast<size_t>(chosen)].c_str() : "";
        if (ImGui::BeginCombo(id, shown)) {
            for (int i = 0; i < static_cast<int>(labels.size()); ++i) {
                if (ImGui::Selectable(labels[static_cast<size_t>(i)].c_str(), i == chosen)) {
                    chosen = i;
                    changed = true;
                }
                if (i == chosen)
                    ImGui::SetItemDefaultFocus();
            }
            ImGui::EndCombo();
        }
        return changed;
    }

    // A label at the left, the widget at a fixed place at its right.
    void Row(const char* label, float at)
    {
        ImGui::AlignTextToFramePadding();
        ImGui::TextUnformatted(label);
        ImGui::SameLine(at);
        ImGui::SetNextItemWidth(-1);
    }

    bool Usable(const GameReport& report)
    {
        return report.code == Code::Ok;
    }

}

void App::Start(const stdfs::path& root, const ScreenSize& desktop, SDL_Window* window)
{
    m_desktop = desktop;
    m_window = window;
    OpenRoot(root);
}

void App::OpenRoot(const stdfs::path& root)
{
    m_root = ToUtf8(root);
    m_launcher = std::make_unique<Launcher>(root, m_system);
    m_page = Page::Looking;
    m_worker.Start([this](Job&) { return m_launcher->Open(); },
        [this](const Result& result) {
            if (result.Good()) {
                AfterOpen();
                return;
            }
            m_message = result.message;
            m_page = Page::Closed;
        });
}

void App::AfterOpen()
{
    m_launcher->SetBundledProgram(BundledProgram());
    m_launcher->SetDesktop(m_desktop);
    m_settings = m_launcher->CurrentSettings();
    m_withSaves = m_launcher->WithSaves();
    const LastRun& last = m_launcher->Last();
    m_crashed = last.crashed && !last.seen;
    switch (m_launcher->State()) {
    case CopyState::Ready:
        GoHome();
        break;
    case CopyState::Unfinished:
        m_message = "The copy of your game isn't finished yet.";
        m_page = Page::Paused;
        break;
    case CopyState::None:
        Look();
        break;
    }
}

void App::Look()
{
    m_page = Page::Looking;
    m_games.clear();
    m_chosen = -1;
    auto games = std::make_shared<std::vector<Found>>();
    m_worker.Start(
        [this, games](Job& job) {
            job.Begin("Looking for Icewind Dale II", 0);
            for (const stdfs::path& path : FindGames(m_system)) {
                if (job.Stopping())
                    break;
                Found found;
                found.report = CheckGame(path, false, &job);
                if (job.Stopping())
                    break;
                found.folder = found.report.folder;
                games->push_back(std::move(found));
            }
            // The best first: clean, then with mods, then unusable ones.
            const auto rank = [](const Found& found) { return !Usable(found.report) ? 2 : found.report.modded ? 1
                                                                                                              : 0; };
            std::stable_sort(games->begin(), games->end(), [&](const Found& a, const Found& b) { return rank(a) < rank(b); });
            return Result();
        },
        [this, games](const Result&) {
            m_games = *games;
            m_chosen = !m_games.empty() && Usable(m_games[0].report) ? 0 : -1;
            m_page = Page::Game;
        });
}

void App::AddGame(const std::string& folder)
{
    if (folder.empty() || m_worker.Running())
        return;
    auto found = std::make_shared<Found>();
    m_worker.Start(
        [folder, found](Job& job) {
            job.Begin("Checking the folder", 0);
            found->report = CheckGame(FromUtf8(folder), false, &job);
            found->folder = found->report.folder;
            return Result();
        },
        [this, found](const Result&) {
            auto it = std::find_if(m_games.begin(), m_games.end(), [&](const Found& other) { return other.folder == found->folder; });
            if (it == m_games.end())
                it = m_games.insert(m_games.begin(), *found);
            else
                *it = *found;
            m_chosen = Usable(it->report) ? static_cast<int>(it - m_games.begin()) : -1;
            m_other.clear();
        });
}

void App::Install()
{
    InstallRequest request;
    const GameReport* report = m_chosen >= 0 ? &m_games[static_cast<size_t>(m_chosen)].report : nullptr;
    if (report != nullptr) {
        request.source = report->folder;
        request.allowMods = m_allowMods;
    } else {
        // Going on with the copy of an earlier start; the mods were agreed to
        // then.
        request.source = m_launcher->Source();
        request.allowMods = m_launcher->Modded();
    }
    request.withSaves = m_withSaves;
    request.settings = m_settings;
    m_message.clear();
    m_page = Page::Copying;
    m_worker.Start([this, request](Job& job) { return m_launcher->Install(request, job); },
        [this](const Result& result) {
            if (!result.Good()) {
                m_message = result.message;
                m_page = Page::Paused;
                return;
            }
            m_notice = "Everything is in place. Have fun.";
            GoHome();
        });
}

void App::GoHome()
{
    m_settings = m_launcher->CurrentSettings();
    const std::optional<InstalledVersion> version = m_launcher->PlayedVersion();
    m_version = version ? version->version.Text() : std::string();
    m_page = Page::Home;
}

void App::PlayGame()
{
    m_message.clear();
    m_notice.clear();
    m_report.clear();
    m_page = Page::Running;
    m_worker.Start([this](Job& job) { return m_launcher->Play(job); },
        [this](const Result& result) {
            GoHome();
            m_crashed = m_launcher->Last().crashed && !m_launcher->Last().seen;
            if (!result.Good() && !m_crashed)
                m_message = result.message;
            // A window that comes back only to say "crashed" is worth it.
            m_quit = m_quitAfter && result.Good();
            m_quitAfter = false;
        });
}

void App::Repair()
{
    m_message.clear();
    m_notice.clear();
    m_page = Page::Repairing;
    m_worker.Start([this](Job& job) { return m_launcher->Repair(job, m_repair); },
        [this](const Result& result) {
            m_repairResult = result;
            if (result.code == Code::Stopped)
                GoHome();
            else
                m_page = Page::Repaired;
        });
}

void App::ChangeRoot(const std::string& folder)
{
    m_changingRoot = false;
    if (folder.empty() || folder == m_root)
        return;
    const stdfs::path root = FromUtf8(folder);
    if (const Result result = RememberRoot(root); !result.Good()) {
        m_message = result.message;
        return;
    }
    m_launcher.reset();
    OpenRoot(root);
}

void App::Poll()
{
    m_worker.Poll();
    std::vector<std::pair<std::string, bool>> answers;
    {
        const std::lock_guard<std::mutex> guard(m_inbox->mutex);
        answers.swap(m_inbox->answers);
    }
    for (const auto& answer : answers) {
        if (answer.second && m_picked)
            m_picked(answer.first);
        else if (!answer.second)
            m_message = "This system has no folder dialog. Type the folder's path instead.";
    }
}

bool App::Close()
{
    if (!m_worker.Running())
        return true;
    // The game keeps going, and its end is still worth writing down.
    if (m_page == Page::Running) {
        m_quitAfter = true;
        return false;
    }
    m_worker.Finish();
    return true;
}

void App::Browse(std::function<void(const std::string&)> then)
{
    m_picked = std::move(then);
    // The dialog owns one share of the inbox until it has answered.
    auto* share = new std::shared_ptr<Inbox>(m_inbox);
    SDL_ShowOpenFolderDialog(
        [](void* data, const char* const* files, int) {
            const std::unique_ptr<std::shared_ptr<Inbox>> inbox(static_cast<std::shared_ptr<Inbox>*>(data));
            const std::lock_guard<std::mutex> guard((*inbox)->mutex);
            if (files == nullptr)
                (*inbox)->answers.emplace_back(std::string(), false);
            else if (files[0] != nullptr)
                (*inbox)->answers.emplace_back(files[0], true);
        },
        share, m_window, nullptr, false);
}

bool App::FolderField(const char* id, std::string& folder)
{
    ImGui::PushID(id);
    const float browse = ButtonWidth("Browse...");
    ImGui::SetNextItemWidth(-browse - U(10));
    bool changed = TextField("##folder", folder, "Folder");
    changed = changed || ImGui::IsItemDeactivatedAfterEdit();
    ImGui::SameLine();
    if (Button("Browse...", ImVec2(browse, ImGui::GetFrameHeight())))
        Browse([&folder](const std::string& picked) { folder = picked; });
    ImGui::PopID();
    return changed;
}

// The keyboard starts at the next widget when a page opens. Every page calls
// this once: the widget that had the focus is gone with the old page, and
// ImGui doesn't choose another by itself.
void App::FocusIfNew() const
{
    if (!m_newPage)
        return;
    ImGui::SetKeyboardFocusHere();
    // Without its ring ImGui takes the first key press as "show the ring".
    ImGui::SetNavCursorVisible(true);
}

void App::Draw(float width, float height)
{
    DrawBackground(ImVec2(width, height));
    ImGui::SetNextWindowPos(ImVec2(0, 0));
    ImGui::SetNextWindowSize(ImVec2(width, height));
    ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(U(46), U(34)));
    ImGui::Begin("launcher", nullptr, ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoBringToFrontOnFocus | ImGuiWindowFlags_NoScrollWithMouse);
    ImGui::PopStyleVar();
    // Long lines are hard to read, so the page is never wider than this.
    const float most = U(980);
    const float room = ImGui::GetContentRegionAvail().x;
    if (room > most)
        ImGui::SetCursorPosX(ImGui::GetCursorPosX() + (room - most) / 2);
    ImGui::BeginChild("page", ImVec2(std::min(room, most), 0), ImGuiChildFlags_NavFlattened, ImGuiWindowFlags_NoScrollbar | ImGuiWindowFlags_NoScrollWithMouse);
    const Page page = m_page;
    m_newPage = page != m_shown;
    m_shown = page;
    ImGui::PushID(static_cast<int>(page));
    switch (page) {
    case Page::Looking:
        DrawLooking();
        break;
    case Page::Game:
        DrawGame();
        break;
    case Page::Play:
        DrawPlay();
        break;
    case Page::Pack:
        DrawPack();
        break;
    case Page::Copying:
        DrawCopying();
        break;
    case Page::Paused:
        DrawPaused();
        break;
    case Page::Home:
        DrawHome();
        break;
    case Page::Settings:
        DrawSettings();
        break;
    case Page::Repairing:
        DrawRepairing();
        break;
    case Page::Repaired:
        DrawRepaired();
        break;
    case Page::Running:
        DrawRunning();
        break;
    case Page::Closed:
        DrawClosed();
        break;
    }
    ImGui::PopID();
    ImGui::EndChild();
    ImGui::End();
}

namespace {

    // The page's title with a small line at the right, then the part that
    // scrolls when it is too long; footer is kept free below it.
    void BeginPage(const char* title, const char* corner, float footer)
    {
        const float top = ImGui::GetCursorPosY();
        if (corner != nullptr) {
            ImGui::PushFont(nullptr, 18.0f);
            const float width = ImGui::CalcTextSize(corner).x;
            ImGui::SetCursorPos(ImVec2(ImGui::GetContentRegionAvail().x - width, top + U(14)));
            ImGui::PushStyleColor(ImGuiCol_Text, kDim);
            ImGui::TextUnformatted(corner);
            ImGui::PopStyleColor();
            ImGui::PopFont();
            ImGui::SetCursorPosY(top);
        }
        Title(title);
        const ImVec2 at = ImGui::GetCursorScreenPos();
        const float end = at.x + ImGui::GetContentRegionAvail().x;
        ImGui::GetWindowDrawList()->AddLine(ImVec2(at.x, at.y), ImVec2(end, at.y), IM_COL32(104, 98, 76, 255), U(1));
        ImGui::Dummy(ImVec2(0, U(6)));
        ImGui::BeginChild("content", ImVec2(0, footer > 0 ? -footer : 0), ImGuiChildFlags_NavFlattened);
    }

    // The buttons' row at the bottom; what follows is at its right end.
    void StartFooter(float buttonsWidth)
    {
        ImGui::EndChild();
        ImGui::Dummy(ImVec2(0, U(4)));
        AlignRight(buttonsWidth);
    }

    const float kFooter = 68;

    // A stand for one button of the width of Next, the same on every page.
    ImVec2 WideButton()
    {
        return ImVec2(U(170), U(44));
    }

    void Gap(float size)
    {
        ImGui::Dummy(ImVec2(0, U(size)));
    }

}

void App::DrawLooking()
{
    BeginPage("Icewind Dale II", nullptr, 0);
    Gap(120);
    const std::string doing = NowDoing().doing;
    Say(doing.empty() ? "One moment..." : doing + "...");
    Bar(-1, U(22));
    ImGui::EndChild();
}

void App::DrawGame()
{
    BeginPage("Your game", "Question 1 of 3", U(kFooter));
    Say(m_games.empty() ? "No Icewind Dale II was found on this computer. Where is it?" : "Which Icewind Dale II should be used?");
    Small("iwd2r needs the game you own, version 2.01 (GOG sells it). It is only read: you play on a copy of it, and your install stays as it is.");
    Gap(4);
    const bool busy = m_worker.Running();
    ImGui::BeginDisabled(busy);
    for (int i = 0; i < static_cast<int>(m_games.size()); ++i) {
        const Found& game = m_games[static_cast<size_t>(i)];
        const bool usable = Usable(game.report);
        std::string line = game.report.summary;
        if (!usable && !game.report.problems.empty())
            line += " " + game.report.problems.front();
        else if (game.report.modded && !game.report.iwd2ee && !game.report.mods.empty())
            line += " " + game.report.mods.front();
        ImGui::PushID(i);
        if (Choice("game", game.folder, line, usable ? game.report.modded ? "With mods" : "Ready" : "Can't be used", usable ? game.report.modded ? kGold : kGood : kBad, i == m_chosen, usable)) {
            m_chosen = i;
            m_allowMods = false;
        }
        ImGui::PopID();
    }
    Gap(2);
    Small(m_games.empty() ? "The game's folder:" : "Another folder:");
    const float add = ButtonWidth("Check");
    const float browse = ButtonWidth("Browse...");
    ImGui::SetNextItemWidth(-add - browse - U(20));
    const bool ready = m_chosen >= 0 && (m_allowMods || !m_games[static_cast<size_t>(m_chosen)].report.modded);
    if (!ready)
        FocusIfNew();
    const bool entered = TextField("##other", m_other, "The folder with CHITIN.KEY in it");
    ImGui::SameLine();
    if (Button("Browse...", ImVec2(browse, ImGui::GetFrameHeight())))
        Browse([this](const std::string& picked) { AddGame(picked); });
    ImGui::SameLine();
    ImGui::BeginDisabled(m_other.empty());
    if (Button("Check", ImVec2(add, ImGui::GetFrameHeight())) || entered)
        AddGame(m_other);
    ImGui::EndDisabled();
    Gap(6);

    const GameReport* report = m_chosen >= 0 ? &m_games[static_cast<size_t>(m_chosen)].report : nullptr;
    if (report != nullptr) {
        if (report->modded)
            ImGui::Checkbox("Use it with its mods. iwd2r can't promise that they all work.", &m_allowMods);
        ImGui::Checkbox("Bring my saved games along", &m_withSaves);
    }
    if (!m_message.empty())
        Say(m_message, kBad);
    ImGui::EndDisabled();
    StartFooter(U(170));
    ImGui::BeginDisabled(busy || report == nullptr || (report->modded && !m_allowMods));
    if (ready)
        FocusIfNew();
    if (Button("Next", WideButton(), Kind::Green)) {
        m_message.clear();
        m_page = Page::Play;
    }
    ImGui::EndDisabled();
}

void App::DrawPlay()
{
    BeginPage("What to play", "Question 2 of 3", U(kFooter));
    Gap(4);
    Choice("vanilla", "Icewind Dale II", "The game as it was made, on iwd2r's new engine: any screen size, sharp text, the original's rules.", "", kGood, true, true);
    Choice("iwd2ee", "IWD2EE", "The large overhaul of the game by Bubb13 and the IWD2EE team. iwd2r can't run it yet. When it can, the launcher will fetch it from its own page and install it beside the original.", "Coming", kGold, false, false);
    ImGui::Dummy(ImVec2(U(40), 0));
    ImGui::SameLine();
    if (Link("IWD2EE's page"))
        OpenLink(kIwd2ee);
    StartFooter(U(350));
    if (Button("Back", WideButton()))
        m_page = Page::Game;
    ImGui::SameLine();
    FocusIfNew();
    if (Button("Next", WideButton(), Kind::Green))
        m_page = Page::Pack;
}

void App::DrawPack()
{
    BeginPage("HD pack", "Question 3 of 3", U(kFooter));
    Say("New pictures for the old game: creatures, maps, portraits and movies in high resolution, made by fans.");
    Gap(4);
    if (Choice("without", "Play without it", "The download is coming. You can add the pack later under Settings.", "", kGood, !m_havePack, true))
        m_havePack = false;
    if (Choice("have", "I have the pack already", "Pick its folder, the one with areas, movies, chapters and portraits in it.", "", kGood, m_havePack, true))
        m_havePack = true;
    if (m_havePack) {
        Gap(2);
        FolderField("pack", m_settings.hdPack);
        if (m_settings.hdPack != m_checkedPack) {
            // Once for each folder rather than in every frame.
            m_checkedPack = m_settings.hdPack;
            m_packTrouble = m_checkedPack.empty() || m_pictures ? std::string() : CheckHdPack(FromUtf8(m_checkedPack));
        }
        if (!m_packTrouble.empty())
            Small(m_packTrouble, kBad);
    }
    Gap(14);
    BeginPanel("where");
    Small("The copy of your game goes here. It takes about 1.4 GB.");
    if (m_changingRoot) {
        FolderField("root", m_newRoot);
        if (Button("Use this folder"))
            ChangeRoot(m_newRoot);
        ImGui::SameLine();
        if (Button("Cancel"))
            m_changingRoot = false;
    } else {
        Say(m_root);
        if (Link("Choose another folder")) {
            m_changingRoot = true;
            m_newRoot = m_root;
        }
    }
    EndPanel();
    StartFooter(U(350));
    if (Button("Back", WideButton()))
        m_page = Page::Play;
    ImGui::SameLine();
    const bool good = !m_havePack || (!m_settings.hdPack.empty() && m_settings.hdPack == m_checkedPack && m_packTrouble.empty());
    ImGui::BeginDisabled(!good || m_changingRoot || m_worker.Running());
    FocusIfNew();
    if (Button("Install", WideButton(), Kind::Green)) {
        if (!m_havePack)
            m_settings.hdPack.clear();
        Install();
    }
    ImGui::EndDisabled();
}

void App::DrawCopying()
{
    BeginPage("Installing", nullptr, U(kFooter));
    const Progress now = NowDoing();
    Gap(40);
    Say(now.doing + "...");
    Bar(now.total == 0 ? -1.0f : static_cast<float>(static_cast<double>(now.done) / static_cast<double>(now.total)), U(26));
    if (now.total > 0)
        Small(SizeText(now.done) + " of " + SizeText(now.total) + (now.file.empty() ? std::string() : "      " + now.file));
    else
        Small(" ");
    Gap(20);
    const std::string from = m_chosen >= 0 ? m_games[static_cast<size_t>(m_chosen)].folder : m_pictures ? ""
                                                                                                        : m_launcher->Source();
    BeginPanel("paths");
    if (!from.empty()) {
        Small("From your game, which is only read:");
        Say(from);
        Gap(4);
    }
    Small("To iwd2r's folder:");
    Say(m_root);
    EndPanel();
    Gap(6);
    Small("Each file is checked after it is copied. You can stop at any time: it goes on later where it was.");
    StartFooter(U(170));
    ImGui::BeginDisabled(m_worker.Stopping());
    FocusIfNew();
    if (Button(m_worker.Stopping() ? "Stopping..." : "Stop", WideButton()))
        m_worker.Stop();
    ImGui::EndDisabled();
}

void App::DrawPaused()
{
    BeginPage("Not finished yet", nullptr, U(kFooter));
    Gap(30);
    Say(m_message);
    Gap(4);
    Small("What is copied already is kept.");
    StartFooter(U(530));
    if (Button("Quit", WideButton()))
        m_quit = true;
    ImGui::SameLine();
    if (Button("Another game", WideButton())) {
        m_message.clear();
        Look();
    }
    ImGui::SameLine();
    FocusIfNew();
    if (Button("Go on", WideButton(), Kind::Green))
        Install();
}

void App::DrawHome()
{
    BeginPage("Icewind Dale II", m_version.empty() ? nullptr : ("iwd2r " + m_version).c_str(), U(kFooter));
    if (m_crashed) {
        BeginPanel("crash");
        Say("The game stopped with an error.", kBad);
        Small("A report helps to find out why. It is a text file with what the game printed and its settings. Nothing is sent by itself: you decide whether to attach it to an issue.");
        if (Button("Save a report")) {
            std::string path;
            const Result result = m_launcher->SaveReport(path);
            m_crashed = !result.Good();
            m_report = path;
            m_message = result.message;
        }
        ImGui::SameLine();
        if (Button("No, thanks")) {
            m_crashed = false;
            m_launcher->CrashSeen();
        }
        EndPanel();
    }
    if (!m_report.empty()) {
        BeginPanel("report");
        Say("The report is saved:", kGood);
        Small(m_report, kText);
        if (Link("Open its folder"))
            OpenFolder(ToUtf8(FromUtf8(m_report).parent_path()));
        EndPanel();
    }
    if (!m_message.empty()) {
        BeginPanel("trouble");
        Say(m_message, kBad);
        EndPanel();
    }
    if (!m_notice.empty())
        Say(m_notice, kGood);

    const bool crowded = m_crashed || !m_report.empty() || !m_message.empty();
    Gap(crowded ? 10.0f : 56.0f);
    const ImVec2 play(U(360), U(92));
    ImGui::SetCursorPosX((ImGui::GetContentRegionAvail().x - play.x) / 2);
    FocusIfNew();
    if (Button("Play", play, Kind::Green, 44.0f))
        PlayGame();
    Gap(crowded ? 8.0f : 40.0f);

    BeginPanel("updates");
    Say("Updates come with the first release.");
    EndPanel();
    BeginPanel("coming");
    ImGui::TextUnformatted("Coming:");
    ImGui::SameLine();
    if (Link("IWD2EE"))
        OpenLink(kIwd2ee);
    ImGui::SameLine();
    ImGui::TextUnformatted("beside the original game, and the HD pack as a download.");
    EndPanel();
    StartFooter(U(530));
    if (Button("Settings", WideButton())) {
        m_message.clear();
        m_notice.clear();
        m_settings = m_pictures ? m_settings : m_launcher->CurrentSettings();
        m_page = Page::Settings;
    }
    ImGui::SameLine();
    if (Button("Repair", WideButton()))
        Repair();
    ImGui::SameLine();
    if (Button("Quit", WideButton()))
        m_quit = true;
}

void App::DrawSettings()
{
    BeginPage("Settings", nullptr, U(kFooter));
    const float gap = U(18);
    const float column = (ImGui::GetContentRegionAvail().x - gap) / 2;
    const float at = U(150);

    ImGui::BeginGroup();
    BeginPanel("screen", column);
    Heading("Screen");
    std::vector<std::string> sizes { "Desktop" + (m_desktop.width > 0 ? " (" + std::to_string(m_desktop.width) + " x " + std::to_string(m_desktop.height) + ")" : std::string()) };
    std::vector<ScreenSize> values { ScreenSize() };
    const ScreenSize usual[] = { { 800, 600 }, { 1024, 768 }, { 1280, 720 }, { 1366, 768 }, { 1600, 900 }, { 1920, 1080 }, { 2560, 1440 }, { 3440, 1440 }, { 3840, 2160 } };
    int chosen = 0;
    const auto add = [&](const ScreenSize& size) {
        sizes.push_back(std::to_string(size.width) + " x " + std::to_string(size.height));
        values.push_back(size);
    };
    for (const ScreenSize& size : usual) {
        if (m_desktop.width == 0 || (size.width <= m_desktop.width && size.height <= m_desktop.height))
            add(size);
    }
    for (size_t i = 1; i < values.size(); ++i) {
        if (values[i].width == m_settings.width && values[i].height == m_settings.height)
            chosen = static_cast<int>(i);
    }
    if (chosen == 0 && m_settings.width != 0) {
        add({ m_settings.width, m_settings.height }); // set by hand
        chosen = static_cast<int>(values.size()) - 1;
    }
    Row("Resolution", at);
    if (Combo("##resolution", sizes, chosen)) {
        m_settings.width = values[static_cast<size_t>(chosen)].width;
        m_settings.height = values[static_cast<size_t>(chosen)].height;
        if (m_settings.width == 0)
            m_settings.fullScreen = true;
    }
    Row("Full screen", at);
    if (ImGui::Checkbox("##full", &m_settings.fullScreen) && !m_settings.fullScreen && m_settings.width == 0) {
        // A window as large as the desktop is full screen all the same.
        const ScreenSize& smaller = values[values.size() > 2 ? values.size() - 2 : values.size() - 1];
        m_settings.width = smaller.width;
        m_settings.height = smaller.height;
    }
    Row("Interface", at);
    Combo("##ui", { "As large as fits", "Original size", "2 times", "3 times", "4 times" }, m_settings.uiSize);
    Row("World", at);
    int world = m_settings.worldSize == 1 ? 1 : 0;
    if (Combo("##world", { "Near (large, detailed)", "Far (see more at once)" }, world))
        m_settings.worldSize = world == 1 ? 1 : 0;
    EndPanel();

    BeginPanel("pictures", column);
    Heading("Pictures");
    ImGui::Checkbox("Smooth creatures", &m_settings.smoothCreatures);
    Small("HD pack's folder (empty for none)");
    FolderField("hd", m_settings.hdPack);
    Small("Creature pack's folder (empty for none)");
    FolderField("creatures", m_settings.creaturePack);
    Small("Smooth creatures, HD creatures and HD maps show when the world is near, on a screen of 1600 x 1200 or larger.");
    EndPanel();
    ImGui::EndGroup();

    ImGui::SameLine(0, gap);
    ImGui::BeginGroup();
    BeginPanel("sound", column);
    Heading("Sound");
    ImGui::Checkbox("Sound on", &m_settings.sound);
    ImGui::BeginDisabled(!m_settings.sound);
    const char* const names[] = { "Music", "Voices", "Surroundings", "Effects", "Movies" };
    for (size_t i = 0; i < m_settings.volumes.size(); ++i) {
        Row(names[i], at);
        ImGui::PushID(names[i]);
        ImGui::SliderInt("##volume", &m_settings.volumes[i], 0, 100, "%d", ImGuiSliderFlags_AlwaysClamp);
        ImGui::PopID();
    }
    ImGui::EndDisabled();
    EndPanel();
    BeginPanel("pause", column);
    Heading("Pause by itself when");
    for (size_t i = 0; i < kPauseReasons.size(); ++i)
        ImGui::Checkbox(kPauseReasons[i].label, &m_settings.pause[i]);
    EndPanel();
    ImGui::EndGroup();
    StartFooter(U(350));
    if (!m_message.empty()) {
        // Left of the buttons.
        const ImVec2 back = ImGui::GetCursorPos();
        ImGui::SetCursorPosX(0);
        ImGui::PushTextWrapPos(back.x - U(10));
        ImGui::PushFont(nullptr, 17.0f);
        ImGui::TextColored(kBad, "%s", m_message.c_str());
        ImGui::PopFont();
        ImGui::PopTextWrapPos();
        ImGui::SetCursorPos(back);
    }
    if (Button("Cancel", WideButton())) {
        m_message.clear();
        GoHome();
    }
    ImGui::SameLine();
    FocusIfNew();
    if (Button("Save", WideButton(), Kind::Green)) {
        const Result result = m_launcher->SaveSettings(m_settings);
        m_message = result.message;
        if (result.Good()) {
            m_notice = "Saved.";
            GoHome();
        }
    }
}

void App::DrawRepairing()
{
    BeginPage("Repair", nullptr, U(kFooter));
    const Progress now = NowDoing();
    Gap(40);
    Say(now.doing.empty() ? "One moment..." : now.doing + "...");
    Bar(now.total == 0 ? -1.0f : static_cast<float>(static_cast<double>(now.done) / static_cast<double>(now.total)), U(26));
    Small(now.file.empty() ? " " : now.file);
    Gap(10);
    Small("Damaged and missing files are copied again from your own game. Saved games, characters and settings stay as they are.");
    StartFooter(U(170));
    ImGui::BeginDisabled(m_worker.Stopping());
    FocusIfNew();
    if (Button("Stop", WideButton()))
        m_worker.Stop();
    ImGui::EndDisabled();
}

void App::DrawRepaired()
{
    BeginPage("Repair", nullptr, U(kFooter));
    Gap(20);
    if (!m_repairResult.Good()) {
        Say(m_repairResult.message, kBad);
        if (!m_repair.lost.empty())
            Small("Put your original game back in order (install it again, or repair it in GOG Galaxy), then repair here once more.");
    } else if (m_repair.repaired.empty()) {
        Say("All " + std::to_string(m_repair.checked) + " files are as they should be.", kGood);
    } else {
        Say(std::to_string(m_repair.checked) + " files checked. These were damaged or missing and are whole again:", kGood);
    }
    for (const std::string& name : m_repair.repaired)
        Small(name, kText);
    for (const std::string& name : m_repair.lost)
        Small(name + ": still damaged", kBad);
    StartFooter(U(170));
    FocusIfNew();
    if (Button("Done", WideButton(), Kind::Green))
        GoHome();
}

void App::DrawRunning()
{
    BeginPage("Icewind Dale II", nullptr, 0);
    Gap(100);
    Say("The game is running.");
    Small("The launcher comes back when you quit the game.");
    ImGui::EndChild();
}

void App::DrawClosed()
{
    BeginPage("Icewind Dale II", nullptr, U(kFooter));
    Gap(40);
    Say(m_message, kBad);
    StartFooter(U(170));
    FocusIfNew();
    if (Button("Quit", WideButton()))
        m_quit = true;
}

}

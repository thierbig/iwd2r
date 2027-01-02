#include "launcher/app/app.h"

#include "launcher/app/changes.h"
#include "launcher/app/page.h"
#include "launcher/app/theme.h"
#include "launcher/core/handover.h"

#include <SDL3/SDL.h>

#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdio>

namespace launcher {

using namespace theme;
namespace achievements = platform::achievements;

namespace {

    size_t At(Game game) { return static_cast<size_t>(game); }

    // Where testers say what is wrong.
    constexpr const char* kDiscord = "https://discord.gg/Mx89wss4ZY";
    // Where the game is sold, in the version iwd2r needs.
    constexpr const char* kShop = "https://www.gog.com/en/game/icewind_dale_2";

    // 2027-01-05 as 5 Jan 2027.
    std::string Day(const std::string& day)
    {
        static const char* const months[] = { "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec" };
        int year = 0;
        int month = 0;
        int date = 0;
        if (std::sscanf(day.c_str(), "%d-%d-%d", &year, &month, &date) != 3 || month < 1 || month > 12)
            return day;
        return std::to_string(date) + " " + months[month - 1] + " " + std::to_string(year);
    }
}

void OpenLink(const std::string& address)
{
    SDL_OpenURL(address.c_str());
}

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

namespace {

    int GrowText(ImGuiInputTextCallbackData* data)
    {
        if (data->EventFlag == ImGuiInputTextFlags_CallbackResize) {
            std::string* text = static_cast<std::string*>(data->UserData);
            text->resize(static_cast<size_t>(data->BufTextLen));
            data->Buf = text->data();
        }
        return 0;
    }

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
            ImGui::PushID(i); // two may have the same name
            if (ImGui::Selectable(labels[static_cast<size_t>(i)].c_str(), i == chosen)) {
                chosen = i;
                changed = true;
            }
            ImGui::PopID();
            if (i == chosen)
                ImGui::SetItemDefaultFocus();
        }
        ImGui::EndCombo();
    }
    return changed;
}

namespace {

    // A label at the left, the widget at a fixed place at its right.
    void Row(const char* label, float at)
    {
        ImGui::AlignTextToFramePadding();
        ImGui::TextUnformatted(label);
        ImGui::SameLine(at);
        ImGui::SetNextItemWidth(-1);
    }

    // A game to pick; one with IWD2EE only where IWD2EE can be played.
    bool Usable(const GameReport& report, bool canIwd2ee)
    {
        return report.code == Code::Ok || (report.code == Code::HasIwd2ee && canIwd2ee);
    }

}

std::string TimeText(double seconds)
{
    const auto many = [](int count, const char* what) { return "about " + std::to_string(count) + " " + what + (count == 1 ? "" : "s"); };
    if (seconds < 50)
        return "less than a minute";
    if (seconds < 90 * 60)
        return many(std::max(1, static_cast<int>(seconds / 60 + 0.5)), "minute");
    return many(static_cast<int>(seconds / 3600 + 0.5), "hour");
}

namespace {

    // Other mods than IWD2EE: the player has to say yes.
    bool NeedsYes(const GameReport& report)
    {
        return report.code == Code::Ok && report.modded;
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
    NoteState();
    const LastRun& last = m_launcher->Last();
    m_crashed = last.crashed && !last.seen;
    // On Home an unfinished IWD2EE is no reason to keep the player from the
    // original game.
    if (m_ready[0] || (m_ready[1] && m_launcher->State() == CopyState::None)) {
        GoHome();
    } else if (m_launcher->State() == CopyState::Unfinished || m_unfinished) {
        m_want[0] = m_launcher->State() == CopyState::Unfinished;
        m_want[1] = !m_want[0];
        m_message = m_want[0] ? "The copy of your game isn't finished yet." : "The Enhanced Edition isn't installed yet: it was stopped halfway.";
        m_page = Page::Paused;
    } else {
        m_page = Page::Welcome;
    }
    LookForUpdate();
    LookForPack();
    m_placeWanted = m_launcher->PackWaits();
    NoteFacts();
    ShareFacts();
    if (m_page == Page::Home && m_notice.empty())
        m_notice.swap(m_greeting);
    m_greeting.clear();
}

void App::ShareFacts()
{
    if (m_launcher->BeginFacts()) {
        m_factsSender.Start([this, source = m_launcher->CollectFacts(), url = m_launcher->FactsGoTo()](Job& job) {
            SendFacts(FactsText(source), url, m_system.Web(), job);
            return Result();
        },
            nullptr);
    }
}

void App::NoteFacts()
{
    m_factsCan = m_launcher->HasFacts();
    m_factsAnswer = m_launcher->SharesFacts();
    m_factsNumber = m_launcher->FactsNumber();
}

void App::OpenFacts()
{
    m_afterFacts = m_page;
    m_page = Page::Facts;
    if (m_pictures)
        return;
    m_factsText.clear();
    FactsSource source = m_launcher->CollectFacts();
    if (source.number.empty())
        source.number = "a random one, made when you say yes";
    auto text = std::make_shared<std::string>();
    m_factsReader.Start([source, text](Job&) {
        *text = FactsText(source);
        return Result(); },
        [this, text](const Result& result) { m_factsText = result.Good() ? *text : result.message; });
}

void App::AnswerFacts(bool yes)
{
    if (!yes)
        m_factsSender.Stop();
    const Result result = m_launcher->AnswerFacts(yes);
    if (!result.Good())
        m_message = result.message;
    NoteFacts();
    if (yes)
        ShareFacts();
}

void App::LookForPack()
{
    m_packLooker.Finish();
    m_packWords.clear();
    m_packNotes.clear();
    if (!m_launcher->HasPack() || !m_settings.lookForUpdates) {
        m_packs = m_launcher->HasPack() ? Packs::Off : Packs::None;
        NotePack();
        return;
    }
    m_packs = Packs::Looking;
    NotePack();
    auto offer = std::make_shared<PackOffer>();
    m_packLooker.Start([this, offer](Job& job) { return m_launcher->LookForPack(job, *offer); },
        [this, offer](const Result& result) {
            m_packs = result.Good() ? Packs::Known : Packs::Trouble;
            m_packWords = result.message;
            m_offer = result.Good() ? *offer : PackOffer();
            m_packNotes = m_offer.index.notes;
            NotePack();
            KeepPackCurrent();
        });
}

// The rows of the pack's page. What the player marked there stays.
void App::NotePack()
{
    const std::vector<PackRow> before = m_packRows;
    const std::vector<InstalledPart> installed = m_launcher->Pack().Installed();
    m_packRows.clear();
    for (const PackPart& part : m_offer.index.parts) {
        const auto bytes = m_offer.bytes.find(part.id);
        m_packRows.push_back({ part, false, false, bytes == m_offer.bytes.end() ? 0 : bytes->second });
    }
    for (const InstalledPart& there : installed) {
        auto row = std::find_if(m_packRows.begin(), m_packRows.end(), [&](const PackRow& one) { return one.part.id == there.part.id; });
        if (row == m_packRows.end())
            row = m_packRows.insert(m_packRows.end(), { there.part, false, false, 0 });
        row->here = true;
    }
    // At first: what is here or on its way, or everything but what is optional.
    const std::vector<std::string> coming = m_launcher->Pack().Unfinished();
    for (PackRow& row : m_packRows) {
        row.want = row.here || (installed.empty() && coming.empty() && !row.part.optional) || std::find(coming.begin(), coming.end(), row.part.id) != coming.end();
        for (const PackRow& old : before) {
            if (old.part.id == row.part.id)
                row.want = old.want;
        }
    }
    m_packLeft = m_launcher->Pack().UnfinishedBytes();
    m_packFree = m_system.FreeSpace(FromUtf8(m_root));
}

// What is here is replaced when the server has it newer or it is damaged, and
// a download that was cut off goes on. Nobody has to ask for either.
void App::KeepPackCurrent()
{
    if (!m_ready[0] && !m_ready[1])
        return;
    const std::vector<std::string> coming = m_launcher->Pack().Unfinished();
    std::vector<std::string> parts;
    for (const PackRow& row : m_packRows) {
        if (row.bytes > 0 && (row.here || std::find(coming.begin(), coming.end(), row.part.id) != coming.end()))
            parts.push_back(row.part.id);
    }
    const std::string before = m_message;
    FetchPack(parts);
    m_message = before;
}

bool App::PackWanted() const
{
    return std::any_of(m_packRows.begin(), m_packRows.end(), [](const PackRow& row) { return row.want != row.here || (row.want && row.bytes > 0); });
}

void App::OpenHd(bool choosing)
{
    m_choosingPack = choosing;
    m_message.clear();
    m_notice.clear();
    m_page = Page::Hd;
}

void App::ApplyPack()
{
    std::vector<std::string> remove;
    for (const PackRow& row : m_packRows) {
        if (row.here && !row.want)
            remove.push_back(row.part.id);
    }
    if (!remove.empty()) {
        ChangePack(remove);
        return;
    }
    std::vector<std::string> fetch;
    for (const PackRow& row : m_packRows) {
        if (row.want && row.bytes > 0)
            fetch.push_back(row.part.id);
    }
    FetchPack(fetch);
}

void App::FetchPack(const std::vector<std::string>& parts)
{
    if (parts.empty() || m_packer.Running() || m_offer.index.parts.empty())
        return;
    m_message.clear();
    m_packer.Start([this, parts, index = m_offer.index](Job& job) { return m_launcher->FetchPack(index, parts, job); },
        [this](const Result& result) {
            m_placeWanted = m_launcher->PackWaits();
            if (!result.Good() && result.code != Code::Stopped)
                m_message = result.message;
            NotePack();
        });
}

// Takes parts out, or puts in what was fetched.
void App::ChangePack(const std::vector<std::string>& remove)
{
    m_afterChange = m_page;
    m_page = Page::Changing;
    m_placeWanted = false;
    m_worker.Start([this, remove](Job& job) { return remove.empty() ? m_launcher->PlacePack(job) : m_launcher->RemovePack(remove, job); },
        [this, remove](const Result& result) {
            const std::string before = m_message;
            if (m_afterChange == Page::Home)
                GoHome();
            else
                m_page = m_afterChange;
            m_settings = m_launcher->CurrentSettings();
            NotePack();
            if (!result.Good()) {
                m_message = result.message;
            } else if (remove.empty()) {
                m_message = before; // of a part that didn't come
                m_notice = before.empty() ? "The HD pack is in place." : std::string();
            }
            // What was removed is gone; the rest of the choice comes now.
            if (result.Good() && !remove.empty() && PackWanted())
                ApplyPack();
            else
                LookForPack();
        });
}

void App::LookAgain()
{
    constexpr uint64_t kHour = 60 * 60 * 1000;
    if (m_page != Page::Home || !m_settings.lookForUpdates || SDL_GetTicks() - m_lookedAt < kHour || m_worker.Running() || m_looker.Running()
        || m_packLooker.Running() || m_packer.Running())
        return;
    m_lookedAt = SDL_GetTicks();
    if (m_updates != Updates::Ready)
        LookForUpdate();
    LookForPack();
}

void App::LookForUpdate()
{
    m_lookedAt = SDL_GetTicks();
    m_looker.Finish();
    m_updateWords.clear();
    if (!m_launcher->HasReleases() || !m_settings.lookForUpdates) {
        m_updates = m_launcher->HasReleases() ? Updates::Off : Updates::None;
        return;
    }
    m_updates = Updates::Looking;
    auto release = std::make_shared<Release>();
    m_looker.Start([this, release](Job& job) { return m_launcher->LookForUpdate(job, *release); },
        [this, release](const Result& result) {
            m_updates = result.Good() ? Updates::Ready : result.code == Code::NoUpdate ? Updates::Current
                                                                                       : Updates::Trouble;
            m_updateWords = result.message;
            m_release = *release;
        });
}

void App::Update()
{
    m_looker.Finish();
    m_message.clear();
    m_notice.clear();
    m_page = Page::Updating;
    m_worker.Start([this](Job& job) { return m_launcher->Update(m_release, job); },
        [this](const Result& result) {
            if (result.Good()) {
                m_notice = "Version " + m_release.version.Text() + " is in place.";
                m_restart = FindNewerLauncher(FromUtf8(m_root), OurReleases()).has_value();
                if (m_restart && m_packer.Running())
                    m_notice += " The launcher starts again by itself when the HD pack is there.";
                m_updates = Updates::Current;
                m_updateWords.clear();
            } else if (result.code != Code::Stopped) {
                m_message = result.message;
            }
            GoHome();
        });
}

void App::SwitchVersion()
{
    m_message.clear();
    m_notice.clear();
    m_worker.Start([this](Job& job) { return m_launcher->SwitchVersion(job); },
        [this](const Result& result) {
            GoHome();
            if (result.Good())
                m_notice = "Version " + m_version + " is played from now on.";
            else
                m_message = result.message;
        });
}

void App::NoteState()
{
    for (const Game game : kGames)
        m_ready[At(game)] = m_launcher->Ready(game);
    for (const Game game : { Game::Vanilla, Game::Iwd2ee }) {
        const ModPlan plan = m_launcher->PlanMods(game);
        m_modCount[At(game)] = m_launcher->ModResults(game).size();
        m_modsOld[At(game)] = plan.baseIsNew || plan.damaged;
    }
    // Also a new one beside a finished one.
    m_unfinished = m_launcher->Unfinished();
    m_canIwd2ee = m_launcher->CanPlayIwd2ee();
    m_canUnpack = m_launcher->CanUnpackInstaller();
    m_modOld = m_canIwd2ee && m_launcher->Iwd2eeIsOld();
    m_modRelease = m_ready[1] && m_canIwd2ee && !m_launcher->Parts().empty() ? m_launcher->Sources().release : std::string();
    if (m_unfinished && !m_launcher->Parts().empty())
        m_parts = m_launcher->Parts();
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
            const auto rank = [can = m_canIwd2ee](const Found& found) { return !Usable(found.report, can) ? 2 : found.report.modded ? 1
                                                                                                                                    : 0; };
            std::stable_sort(games->begin(), games->end(), [&](const Found& a, const Found& b) { return rank(a) < rank(b); });
            return Result();
        },
        [this, games](const Result&) {
            m_games = *games;
            m_chosen = !m_games.empty() && Usable(m_games[0].report, m_canIwd2ee) ? 0 : -1;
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
            m_chosen = Usable(it->report, m_canIwd2ee) ? static_cast<int>(it - m_games.begin()) : -1;
            m_other.clear();
        });
}

void App::BrowseInstaller()
{
    m_picked = [this](const std::string& picked) { UnpackInstaller(picked); };
    static constexpr SDL_DialogFileFilter kFilters[] = { { "GOG's installer", "exe" } };
    auto* share = new std::shared_ptr<Inbox>(m_inbox);
    SDL_ShowOpenFileDialog(
        [](void* data, const char* const* files, int) {
            const std::unique_ptr<std::shared_ptr<Inbox>> inbox(static_cast<std::shared_ptr<Inbox>*>(data));
            const std::lock_guard<std::mutex> guard((*inbox)->mutex);
            if (files == nullptr)
                (*inbox)->answers.emplace_back(std::string(), false);
            else if (files[0] != nullptr)
                (*inbox)->answers.emplace_back(files[0], true);
        },
        share, m_window, kFilters, static_cast<int>(std::size(kFilters)), nullptr, false);
}

void App::UnpackInstaller(const std::string& installer)
{
    if (m_worker.Running())
        return;
    m_message.clear();
    m_page = Page::Looking;
    m_worker.Start([this, installer](Job& job) { return m_launcher->UnpackGogInstaller(FromUtf8(installer), job); },
        [this](const Result& result) {
            m_page = Page::Game;
            if (result.Good())
                AddGame(ToUtf8(m_launcher->UnpackedGame()));
            else
                m_message = result.message;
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
        // Going on with the copy of an earlier start, or adding a game to
        // it; the mods were agreed to then.
        request.source = m_launcher->Source(m_want[0] || !m_unfinished ? Game::Vanilla : Game::Iwd2ee);
        for (const Game game : kGames) {
            if (request.source.empty())
                request.source = m_launcher->Source(game);
        }
        request.allowMods = true;
    }
    request.withSaves = m_withSaves;
    request.settings = m_settings;
    request.parts = m_parts;
    std::vector<Game> games;
    for (const Game game : { Game::Vanilla, Game::Iwd2ee }) {
        if (m_want[At(game)])
            games.push_back(game);
    }
    m_message.clear();
    m_notice.clear();
    m_page = Page::Copying;
    m_showSince = -1;
    m_worker.Start(
        [this, request, games, again = m_again](Job& job) mutable {
            for (const Game game : games) {
                request.game = game;
                request.again = game == Game::Iwd2ee && again;
                if (m_launcher->Ready(game) && !request.again)
                    continue; // done before the other one was stopped
                if (const Result result = m_launcher->Install(request, job); !result.Good())
                    return result;
                // The first copy brings the player's own auto-pause.
                request.settings = m_launcher->CurrentSettings();
            }
            return Result();
        },
        [this](const Result& result) {
            NoteState();
            CallPlayer();
            if (!result.Good()) {
                m_message = result.message;
                m_page = Page::Paused;
                return;
            }
            // Another copy of the launcher finds this folder then.
            if (!m_root.empty() && FromUtf8(m_root).parent_path() == OwnProgram().parent_path())
                RememberRoot(FromUtf8(m_root));
            m_again = false;
            m_adding = false;
            m_notice = "Everything is in place. Have fun.";
            GoHome();
            if (m_getPack)
                ApplyPack();
            m_getPack = false;
        });
}

// Another game beside the finished one, or IWD2EE once more.
void App::AddGameCopy(Game game, bool again)
{
    m_message.clear();
    m_notice.clear();
    m_adding = true;
    m_again = again;
    m_want[0] = game == Game::Vanilla;
    m_want[1] = game == Game::Iwd2ee;
    m_chosen = -1;
    if (again)
        m_parts = m_launcher->Parts().empty() ? RecommendedParts() : m_launcher->Parts();
    // The same install serves both, unless it has IWD2EE in it.
    const bool copied = m_ready[1] && m_launcher->Parts().empty();
    if (game == Game::Iwd2ee ? m_ready[0] || (m_ready[1] && !copied) : !copied)
        m_page = Page::Play;
    else
        Look();
}

void App::GoHome()
{
    NoteState();
    m_adding = false;
    m_again = false;
    m_settings = m_launcher->CurrentSettings();
    const std::optional<InstalledVersion> version = m_launcher->PlayedVersion();
    m_version = version ? version->version.Text() : std::string();
    const std::optional<InstalledVersion> other = m_launcher->OtherVersion();
    m_otherVersion = other ? other->version.Text() : std::string();
    m_otherOlder = version && other && other->version < version->version;
    m_savesMayNotLoad = m_launcher->SavesMayNotLoad();
    m_achievements = m_launcher->Achievements();
    m_page = Page::Home;
}

void App::PlayGame(Game game)
{
    m_running = game;
    m_message.clear();
    m_notice.clear();
    m_report.clear();
    m_page = Page::Running;
    m_worker.Start([this, game](Job& job) { return m_launcher->Play(job, game); },
        [this](const Result& result) {
            GoHome();
            m_crashed = m_launcher->Last().crashed && !m_launcher->Last().seen;
            if (!result.Good() && !m_crashed)
                m_message = result.message;
            // A damaged version can be had again.
            if (result.code == Code::Damaged)
                LookForUpdate();
            // A window that comes back only to say "crashed" is worth it.
            m_quit = m_quitAfter && result.Good();
            m_quitAfter = false;
        });
}

void App::Repair()
{
    m_message.clear();
    m_notice.clear();
    m_brokenIwd2ee = false;
    m_brokenProgram = false;
    m_brokenPack = false;
    m_brokenMods.reset();
    m_page = Page::Repairing;
    m_worker.Start(
        [this](Job& job) {
            m_repair = RepairReport();
            Result all;
            for (const Game game : kGames) {
                if (!m_launcher->Ready(game))
                    continue;
                RepairReport report;
                const Result result = m_launcher->Repair(job, report, game);
                if (result.code == Code::Stopped)
                    return result;
                if (all.Good())
                    all = result;
                m_repair.checked += report.checked;
                const std::string from = game == Game::Iwd2ee ? "Enhanced Edition: " : game == Game::Iwd2eeMods ? "Enhanced Edition with mods: "
                    : game == Game::VanillaMods                                                                 ? "With mods: "
                                                                                                                : "";
                for (const std::string& name : report.repaired)
                    m_repair.repaired.push_back(from + name);
                for (const std::string& name : report.lost)
                    m_repair.lost.push_back(from + name);
                if (HasMods(game) && result.code == Code::Damaged)
                    m_brokenMods = game;
                m_brokenIwd2ee = m_brokenIwd2ee || (game == Game::Iwd2ee && result.code == Code::Damaged);
            }
            // Not while its files come and go.
            if (!m_packer.Running() && !m_launcher->Pack().Installed().empty()) {
                const Result pack = m_launcher->CheckPack(job, m_repair);
                if (pack.code == Code::Stopped)
                    return pack;
                m_brokenPack = pack.code == Code::Damaged;
                if (all.Good())
                    all = pack;
            }
            const Result program = m_launcher->CheckProgram(job);
            m_brokenProgram = program.code == Code::Damaged;
            if (m_brokenProgram)
                m_repair.lost.push_back("iwd2r " + m_version);
            if (all.Good() && m_brokenProgram)
                all = { Code::Damaged, program.message + " Get the newest version on the first page" + (m_otherVersion.empty() ? "." : ", or go back to " + m_otherVersion + ".") };
            return program.code == Code::Stopped ? program : all;
        },
        [this](const Result& result) {
            m_repairResult = result;
            if (m_brokenProgram)
                LookForUpdate();
            if (m_brokenPack)
                LookForPack();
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
    m_looker.Finish();
    m_packLooker.Finish();
    m_packer.Finish();
    m_factsSender.Finish();
    m_factsReader.Finish();
    m_offer = PackOffer();
    m_packRows.clear();
    m_launcher.reset();
    OpenRoot(root);
}

// The taskbar says so when the window lies behind others.
void App::CallPlayer()
{
    if (m_window != nullptr && (SDL_GetWindowFlags(m_window) & SDL_WINDOW_INPUT_FOCUS) == 0)
        SDL_FlashWindow(m_window, SDL_FLASH_UNTIL_FOCUSED);
}

void App::ShowInTaskbar()
{
    if (m_window == nullptr)
        return;
    int percent = -1;
    if (m_page == Page::Copying && m_worker.Running()) {
        const Progress now = m_worker.Now();
        percent = now.total == 0 ? 0 : static_cast<int>(std::min<uint64_t>(100, now.done * 100 / now.total));
    }
    if (percent == m_taskbar)
        return;
    m_taskbar = percent;
    SDL_SetWindowProgressState(m_window, percent < 0 ? SDL_PROGRESS_STATE_NONE : SDL_PROGRESS_STATE_NORMAL);
    if (percent >= 0)
        SDL_SetWindowProgressValue(m_window, static_cast<float>(percent) / 100);
}

void App::Poll()
{
    ShowInTaskbar();
    m_worker.Poll();
    NoteQuestion();
    m_looker.Poll();
    m_packLooker.Poll();
    m_packer.Poll();
    m_factsSender.Poll();
    m_factsReader.Poll();
    LookAgain();
    m_packBusy = m_packer.Running();
    // Not over a page the player is on.
    if (m_restart && m_page == Page::Home && !m_packBusy && !m_placeWanted && !m_worker.Running())
        m_quit = true;
    if (m_packBusy) {
        m_packProgress = m_packer.Now();
        m_pace.Note(m_packProgress, static_cast<double>(SDL_GetTicks()) / 1000);
        m_packSpeed = m_pace.Speed();
    }
    if (m_placeWanted && !m_packBusy && !m_worker.Running() && (m_page == Page::Home || m_page == Page::Hd))
        ChangePack({});
    std::vector<std::pair<std::string, bool>> answers;
    {
        const std::lock_guard<std::mutex> guard(m_inbox->mutex);
        answers.swap(m_inbox->answers);
    }
    if (!m_dropped.empty() && !m_worker.Running()) {
        std::vector<std::string> dropped;
        dropped.swap(m_dropped);
        // Elsewhere there is no game to put them into, or it is busy.
        if (m_page == Page::Home || m_page == Page::Mods || m_page == Page::ModConfig) {
            if (m_page == Page::Home)
                OpenMods(IsIwd2ee(m_playing.value_or(m_launcher->Played())));
            AddMods(dropped);
        }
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
    // A download goes on where it was the next time.
    if (!m_worker.Running()) {
        m_packer.Finish();
        return true;
    }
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
    case Page::Welcome:
        DrawWelcome();
        break;
    case Page::Looking:
        DrawLooking();
        break;
    case Page::Game:
        DrawGame();
        break;
    case Page::Play:
        DrawPlay();
        break;
    case Page::Parts:
        DrawParts();
        break;
    case Page::Pack:
        DrawPack();
        break;
    case Page::Hd:
        DrawHd();
        break;
    case Page::Changing:
        DrawChanging();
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
    case Page::Changes:
        DrawChanges();
        break;
    case Page::Facts:
        DrawFacts();
        break;
    case Page::Achievements:
        DrawAchievements();
        break;
    case Page::Repairing:
        DrawRepairing();
        break;
    case Page::Repaired:
        DrawRepaired();
        break;
    case Page::Updating:
        DrawUpdating();
        break;
    case Page::Switching:
        DrawSwitching();
        break;
    case Page::Care:
        DrawCare();
        break;
    case Page::Uninstall:
        DrawUninstall();
        break;
    case Page::Uninstalled:
        DrawUninstalled();
        break;
    case Page::Mods:
        DrawMods();
        break;
    case Page::ModConfig:
        DrawModConfig();
        break;
    case Page::ModApply:
        DrawModApply();
        break;
    case Page::ModBuild:
        DrawModBuild();
        break;
    case Page::ModResults:
        DrawModResults();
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

    constexpr const char* kName = "Icewind Dale II Resurrected";

    // The versions before 1.0 are for testers.
    bool IsBeta()
    {
        static const bool beta = OwnVersion() < *Version::Parse("1.0.0");
        return beta;
    }

}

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
    // The beta is iwd2r's, not the game's or the mod's a page is about.
    if (IsBeta() && std::string_view(title) == kName) {
        const ImVec2 a = ImGui::GetItemRectMin();
        const ImVec2 b = ImGui::GetItemRectMax();
        Badge("Beta", ImVec2(b.x + U(16), (a.y + b.y) / 2));
    }
    const ImVec2 at = ImGui::GetCursorScreenPos();
    const float end = at.x + ImGui::GetContentRegionAvail().x;
    ImGui::GetWindowDrawList()->AddLine(ImVec2(at.x, at.y), ImVec2(end, at.y), IM_COL32(104, 98, 76, 255), U(1));
    ImGui::Dummy(ImVec2(0, U(6)));
    ImGui::BeginChild("content", ImVec2(0, footer > 0 ? -footer : 0), ImGuiChildFlags_NavFlattened);
}

void StartFooter(float buttonsWidth)
{
    ImGui::EndChild();
    ImGui::Dummy(ImVec2(0, U(4)));
    AlignRight(buttonsWidth);
}

ImVec2 WideButton()
{
    return ImVec2(U(170), U(44));
}

void Gap(float size)
{
    ImGui::Dummy(ImVec2(0, U(size)));
}

namespace {

    // The name on the painting; what follows stands below it.
    void DrawName(bool classic)
    {
        Painting(classic ? "welcome-old" : "welcome");
        ImGui::SetCursorPosY(std::floor(ImGui::GetWindowHeight() * 0.50f));
        Carved("Icewind Dale II", 68.0f, kText);
        ImGui::SetCursorPosY(ImGui::GetCursorPosY() - U(10));
        Carved("Resurrected", 40.0f, kGold);
        if (IsBeta()) {
            // The word is in the middle; the item it leaves is at the left.
            const ImVec2 a = ImGui::GetItemRectMin();
            const ImVec2 b = ImGui::GetItemRectMax();
            Badge("Beta", ImVec2(ImGui::GetWindowPos().x + (ImGui::GetWindowWidth() + b.x - a.x) / 2 + U(16), (a.y + b.y) / 2));
        }
        Gap(4);
    }

}

void App::DrawWelcome()
{
    if (ImGui::IsKeyPressed(ImGuiKey_Insert, false))
        m_classic = !m_classic;
    DrawName(m_classic);
    Middle("The classic in high resolution, on today's computers, with the fan-made Enhanced Edition.", kText);
    Gap(12);
    const float width = U(260);
    ImGui::SetCursorPosX(std::floor((ImGui::GetWindowWidth() - width) / 2));
    FocusIfNew();
    if (Button("Begin", ImVec2(width, U(66)), Kind::Green, 34.0f))
        Look();
    Gap(14);
    MiddleKey("Insert", ImGui::IsKeyDown(ImGuiKey_Insert), m_classic ? "This is 2002. Press the Insert key again for HD." : "The Insert key switches the whole game between HD and 2002. Try it here.", kText);
}

void App::DrawLooking()
{
    DrawName(m_classic);
    const std::string doing = NowDoing().doing;
    Middle((doing.empty() ? "One moment..." : doing + "...").c_str(), kText);
    Gap(12);
    const float width = U(420);
    ImGui::SetCursorPosX(std::floor((ImGui::GetWindowWidth() - width) / 2));
    ImGui::BeginChild("bar", ImVec2(width, U(24)));
    Bar(-1, U(22));
    ImGui::EndChild();
}

void App::DrawGame()
{
    BeginPage("Your game", m_adding ? nullptr : "Question 1 of 3", U(kFooter));
    Say(m_games.empty() ? "No Icewind Dale II was found on this computer. Where is it?" : "Which Icewind Dale II should be used?");
    Small("iwd2r needs the game you own, version 2.01 in English. It is only read: you play on a copy of it, and your install stays as it is.");
    Gap(4);
    const bool busy = m_worker.Running();
    bool again = false;
    ImGui::BeginDisabled(busy);
    for (int i = 0; i < static_cast<int>(m_games.size()); ++i) {
        const Found& game = m_games[static_cast<size_t>(i)];
        const bool usable = Usable(game.report, m_canIwd2ee);
        std::string line = game.report.summary;
        if (!usable && !game.report.problems.empty())
            line += " " + game.report.problems.front();
        else if (game.report.modded && !game.report.iwd2ee && !game.report.mods.empty())
            line += " " + game.report.mods.front();
        ImGui::PushID(i);
        if (Choice("game", game.folder, line, !usable ? "Can't be used" : game.report.iwd2ee ? "Enhanced Edition"
                    : game.report.modded                                                     ? "With mods"
                                                                                             : "Ready",
                !usable ? kBad : game.report.modded ? kGold
                                                    : kGood,
                i == m_chosen, usable)) {
            m_chosen = i;
            m_allowMods = false;
        }
        ImGui::PopID();
    }
    const bool any = std::any_of(m_games.begin(), m_games.end(), [&](const Found& game) { return Usable(game.report, m_canIwd2ee); });
    if (!any) {
        BeginPanel("shop");
        if (m_canUnpack) {
            Say("You have it on GOG?");
            Small("Download its offline backup installer for Windows there, both files (.exe and .bin), and open the .exe here.");
            Gap(4);
            if (Button("Open GOG's installer...", ImVec2(U(270), 0), Kind::Green))
                BrowseInstaller();
            Gap(4);
        }
        Say("You don't have it yet?");
        Small(m_canUnpack ? "GOG sells Icewind Dale II Complete, the version iwd2r needs."
                          : "GOG sells Icewind Dale II Complete, the version iwd2r needs. Install it, come back here and look again.");
        Gap(4);
        if (Button("Get it on GOG", ImVec2(U(200), 0), m_canUnpack ? Kind::Stone : Kind::Green))
            OpenLink(kShop);
        ImGui::SameLine();
        if (Button("Look again", ImVec2(U(170), 0)))
            again = true;
        EndPanel();
    }
    Gap(2);
    Small(m_games.empty() ? "The game's folder:" : "Another folder:");
    const float add = ButtonWidth("Check");
    const float browse = ButtonWidth("Browse...");
    ImGui::SetNextItemWidth(-add - browse - U(20));
    const bool ready = m_chosen >= 0 && (m_allowMods || !NeedsYes(m_games[static_cast<size_t>(m_chosen)].report));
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
        if (NeedsYes(*report))
            ImGui::Checkbox("Use it with its mods. iwd2r can't promise that they all work.", &m_allowMods);
        ImGui::Checkbox("Bring my saved games along", &m_withSaves);
    }
    if (any) {
        Gap(6);
        if (Link("Get Icewind Dale II on GOG"))
            OpenLink(kShop);
        ImGui::SameLine(0, U(24));
        if (Link("Look again"))
            again = true;
    }
    if (!m_message.empty())
        Say(m_message, kBad);
    ImGui::EndDisabled();
    StartFooter(U(m_adding ? 350.0f : 170.0f));
    if (m_adding) {
        if (Button("Back", WideButton()))
            GoHome();
        ImGui::SameLine();
    }
    ImGui::BeginDisabled(busy || report == nullptr || (NeedsYes(*report) && !m_allowMods));
    if (ready)
        FocusIfNew();
    if (Button("Next", WideButton(), Kind::Green)) {
        m_message.clear();
        const bool has = report->code == Code::HasIwd2ee;
        const bool wrong = has && m_adding && m_want[0];
        if (wrong) {
            m_message = "This install has the Enhanced Edition in it. The original game needs one without it.";
        } else if (has) {
            // It has IWD2EE already: that is what it can be used for.
            m_want[0] = false;
            m_want[1] = true;
        } else if (!m_adding) {
            m_want[0] = true;
            m_want[1] = m_want[1] && m_canIwd2ee;
        }
        if (!wrong)
            m_page = Page::Play;
    }
    ImGui::EndDisabled();
    // Last, because it empties the list that is drawn above.
    if (again) {
        m_message.clear();
        Look();
    }
}

// Where IWD2EE comes from and who made it: wherever it is offered or fetched.
void App::DrawCredit(bool sizes)
{
    const Iwd2eeSources sources = m_pictures ? PinnedSources() : m_launcher->Sources();
    BeginPanel("credit");
    Small("Icewind Dale II: Enhanced Edition (IWD2EE) is the work of Chris Dix (semiticgoddess), OlvynChuru, Bubb and the IWD2EE team. The launcher gets it from their own page, and its installer, WeiDU, from WeiDU's:", kText);
    for (const Download* download : { &sources.mod, &sources.weidu }) {
        ImGui::PushID(download);
        if (Link(download->page.c_str()))
            OpenLink("https://" + download->page);
        ImGui::PopID();
        ImGui::SameLine();
        ImGui::PushStyleColor(ImGuiCol_Text, kDim);
        ImGui::TextUnformatted(((download == &sources.mod ? "Enhanced Edition" : download->name) + (sizes ? ", " + SizeText(download->size) : std::string())).c_str());
        ImGui::PopStyleColor();
    }
    EndPanel();
}

void App::DrawPlay()
{
    const GameReport* report = m_chosen >= 0 ? &m_games[static_cast<size_t>(m_chosen)].report : nullptr;
    const bool has = report != nullptr && report->code == Code::HasIwd2ee;
    BeginPage(m_again ? "The Enhanced Edition again" : m_adding ? "Another game"
                                                                : "What to play",
        m_adding ? nullptr : "Question 2 of 3", U(kFooter));
    Gap(4);
    Card original;
    original.id = "vanilla";
    original.art = "original";
    original.badge = has ? "Not from this install" : m_adding ? ""
                                                              : "Always included";
    original.title = "Icewind Dale II";
    original.line = has ? "Your install has the Enhanced Edition in it, so the original game can't come from there." : "The game from 2002, with its own rules.";
    original.points = { "Sharp text on any screen size", "A camera that zooms in and out" };
    original.chosen = m_want[0] && !has;
    original.enabled = false;
    original.there = !has;
    Card enhanced;
    enhanced.id = "iwd2ee";
    enhanced.art = "enhanced";
    enhanced.badge = !m_canIwd2ee ? "Not in this build" : has ? "In your install"
        : m_again                                             ? ""
                                                              : "Recommended";
    enhanced.title = "Icewind Dale II: Enhanced Edition";
    enhanced.line = !m_canIwd2ee ? "The big overhaul by fans. This iwd2r was built without it."
        : has                    ? "The big overhaul by fans. It is copied from your install as it is; nothing is downloaded."
        : m_again                ? "It is made anew from your game, which takes 5 to 20 minutes. Your saves, characters and settings stay. A game you began with other parts may miss things."
                                 : "The big overhaul by fans, with a lot more to play with.";
    enhanced.points = { "Ten companions, from a cleric to a troll and a fiend", "Over 90 new spells, over 30 feats and almost 200 items", "More interesting classes and fights, less backtracking" };
    if (!has && !m_again)
        enhanced.points.push_back("Adds 5 to 20 minutes to the installation");
    enhanced.chosen = m_want[1] && m_canIwd2ee;
    enhanced.enabled = m_canIwd2ee && !has && !m_adding;
    enhanced.there = m_canIwd2ee;
    const float gap = U(14);
    const float whole = ImGui::GetContentRegionAvail().x;
    const bool both = !m_adding && whole >= U(560);
    const float width = both ? std::floor((whole - gap) / 2) : std::min(whole, U(470));
    const float height = both ? std::max(CardHeight(original, width), CardHeight(enhanced, width)) : 0;
    if (!m_adding || m_want[0]) {
        DrawCard(original, ImVec2(width, both ? height : CardHeight(original, width)));
        if (both)
            ImGui::SameLine(0, gap);
    }
    if (!m_adding || m_want[1]) {
        if (DrawCard(enhanced, ImVec2(width, both ? height : CardHeight(enhanced, width))))
            m_want[1] = !m_want[1];
    }
    if (!m_adding && !m_want[1] && m_canIwd2ee)
        Small("You can add the Enhanced Edition later.");
    if (m_want[1] && m_canIwd2ee && !has) {
        Gap(2);
        ImGui::AlignTextToFramePadding();
        const bool usual = m_parts == RecommendedParts();
        const std::string many = std::to_string(m_parts.size());
        const std::string what = m_adding ? "" : "You get both, each with its own saves. ";
        ImGui::TextUnformatted((what + (m_adding ? "Its " : "The Enhanced Edition has its ") + (usual ? many + " recommended parts." : many + " parts you chose.")).c_str());
        ImGui::SameLine();
        if (Button("Choose the parts"))
            m_page = Page::Parts;
        if (m_withSaves && !m_adding)
            Small("Your saved games go with the original game: they were made without the Enhanced Edition.");
        Gap(2);
        DrawCredit(true);
    }
    StartFooter(U(350));
    if (Button("Back", WideButton())) {
        if (m_adding)
            GoHome();
        else
            m_page = Page::Game;
    }
    ImGui::SameLine();
    ImGui::BeginDisabled(!m_want[0] && !(m_want[1] && m_canIwd2ee));
    FocusIfNew();
    if (Button(m_adding ? "Install" : "Next", WideButton(), Kind::Green)) {
        if (m_adding)
            Install();
        else
            m_page = Page::Pack;
    }
    ImGui::EndDisabled();
}

void App::DrawParts()
{
    BeginPage("The Enhanced Edition's parts", nullptr, U(kFooter));
    Small("The recommended set is marked; change what you like. Nothing is downloaded before you press Install.");
    Gap(2);
    const auto has = [this](int number) { return std::find(m_parts.begin(), m_parts.end(), number) != m_parts.end(); };
    // PutInOrder sorts them; what a change makes impossible goes first.
    const auto set = [&](int number, bool on) {
        if (on)
            m_parts.push_back(number);
        else
            m_parts.erase(std::remove(m_parts.begin(), m_parts.end(), number), m_parts.end());
    };
    int changed = -1;
    bool to = false;
    int group = 0;
    for (const Iwd2eePart& part : kIwd2eeParts) {
        ImGui::PushID(part.number);
        if (part.group == 0) {
            bool on = has(part.number);
            ImGui::BeginDisabled(part.number == kIwd2eeCore || (part.needs != 0 && !has(part.needs)));
            if (ImGui::Checkbox("##on", &on)) {
                changed = part.number;
                to = on;
            }
            ImGui::EndDisabled();
            ImGui::SameLine();
            Small(part.name, kText);
            if (ImGui::IsItemClicked() && part.number != kIwd2eeCore && (part.needs == 0 || has(part.needs))) {
                changed = part.number;
                to = !on;
            }
        } else if (part.group != group) {
            // The first of a group draws all of it: one of them, or none.
            group = part.group;
            Gap(2);
            Small(std::string(part.question) + ":", kGold);
            bool none = true;
            for (const Iwd2eePart& one : kIwd2eeParts) {
                if (one.group != group)
                    continue;
                ImGui::PushID(one.number);
                ImGui::Indent(U(24));
                ImGui::BeginDisabled(one.needs != 0 && !has(one.needs));
                none = none && !has(one.number);
                if (ImGui::RadioButton("##one", has(one.number))) {
                    changed = one.number;
                    to = true;
                }
                ImGui::EndDisabled();
                ImGui::SameLine();
                Small(one.name, kText);
                if (ImGui::IsItemClicked() && (one.needs == 0 || has(one.needs))) {
                    changed = one.number;
                    to = true;
                }
                ImGui::Unindent(U(24));
                ImGui::PopID();
            }
            ImGui::Indent(U(24));
            if (ImGui::RadioButton("##none", none))
                changed = -2 - group;
            ImGui::SameLine();
            Small("None of these");
            ImGui::Unindent(U(24));
            Gap(2);
        }
        ImGui::PopID();
    }
    if (changed != -1) {
        const int gone = changed <= -2 ? -2 - changed : 0;
        for (const Iwd2eePart& part : kIwd2eeParts) {
            const bool sameGroup = part.group != 0 && changed >= 0 && part.number != changed && std::any_of(kIwd2eeParts.begin(), kIwd2eeParts.end(), [&](const Iwd2eePart& other) { return other.number == changed && other.group == part.group; });
            if (sameGroup || (gone != 0 && part.group == gone) || (changed >= 0 && !to && part.needs == changed && changed != 0))
                set(part.number, false);
        }
        if (changed >= 0)
            set(changed, to);
        PutInOrder(m_parts);
    }
    StartFooter(U(350));
    ImGui::BeginDisabled(m_parts == RecommendedParts());
    if (Button("Recommended", WideButton()))
        m_parts = RecommendedParts();
    ImGui::EndDisabled();
    ImGui::SameLine();
    FocusIfNew();
    if (Button("Done", WideButton(), Kind::Green))
        m_page = Page::Play;
}

void App::DrawPack()
{
    BeginPage("HD pack 2D", "Question 3 of 3", U(kFooter));
    Gap(2);
    // The one that is planned stands beside it.
    const Tile later = Hd3dTile();
    const float laterWidth = std::floor(ImGui::GetContentRegionAvail().x * 0.27f);
    const ImVec2 top = ImGui::GetCursorPos();
    ImGui::BeginChild("now", ImVec2(ImGui::GetContentRegionAvail().x - laterWidth - U(14), 0), ImGuiChildFlags_AutoResizeY);
    Banner("hd", U(110));
    Small("Every map, creature, portrait and film in high resolution, made by fans: the original's art on the left, the pack's on the right.");
    ImGui::EndChild();
    const float nowHeight = ImGui::GetItemRectSize().y;
    ImGui::SetCursorPos(ImVec2(top.x + ImGui::GetContentRegionAvail().x - laterWidth, top.y));
    DrawTile(later, ImVec2(laterWidth, std::max(nowHeight, TileHeight(later, laterWidth))), 9);
    Gap(4);
    const bool known = m_packs == Packs::Known;
    if (known) {
        uint64_t all = 0;
        uint64_t chosen = 0;
        for (const PackRow& row : m_packRows) {
            all += row.part.optional ? 0 : row.part.download;
            chosen += row.want ? row.part.download : 0;
        }
        // The pack belongs to the game unless the player says otherwise.
        const bool first = !m_packAnswered;
        m_packAnswered = true;
        if (Choice("get", "Download it", "It comes while you play the game already, and goes in when you quit.", "Recommended, " + SizeText(m_getPack && chosen != 0 ? chosen : all), kGold, m_getPack || first, true) || first) {
            m_getPack = true;
            if (chosen == 0) {
                for (PackRow& row : m_packRows)
                    row.want = !row.part.optional;
            }
        }
        if (m_getPack) {
            ImGui::Indent(U(50));
            if (Link("Choose the parts"))
                OpenHd(true);
            ImGui::Unindent(U(50));
        }
    }
    if (Choice("without", "Play without it", known ? "You can add it at any time." : m_packs == Packs::None ? "The download is coming. You can add the pack later."
                                                                                                            : "Its page doesn't answer right now. You can add the pack later.",
            "", kGood, !m_getPack, true)) {
        m_getPack = false;
        m_packAnswered = true;
    }
    Gap(4);
    BeginPanel("where");
    const bool two = m_want[0] && m_want[1];
    Small((two ? "The copies of your game and the HD pack go here. The copies take about " : "The copy of your game and the HD pack go here. The copy takes about ") + SizeText((m_want[0] ? kVanillaSize : 0) + (m_want[1] ? kIwd2eeSize : 0)) + ".");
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
    ImGui::BeginDisabled(m_changingRoot || m_worker.Running());
    FocusIfNew();
    if (Button("Install", WideButton(), Kind::Green))
        Install();
    ImGui::EndDisabled();
}

// Something to look at while it works: the same places before and after.
void App::DrawShow()
{
    struct Slide {
        const char* place;
        int part; // of the Enhanced Edition, that has to be chosen; or -1
        const char* text;
        bool key = false; // the picture switches as the game does
    };
    static constexpr Slide kSlides[] = {
        { "dragon", -1, "Press the Insert key while you play: the whole game switches between HD and 2002, even in the middle of a fight.", true },
        { "jungle", -1, "The HD pack has the maps, creatures, portraits and films in high resolution." },
        { "camp", -1, "The mouse wheel zooms: step back to plan a fight, or move in to watch it." },
        { "kuldahar", -1, "The space bar stops the game. Give your orders in peace, then let it go on." },
        { "dragon", -1, "Something wrong in the game? Ctrl+Shift+B puts a bug report in one file." },
        { "dragon", 36, "In the Enhanced Edition, companions can join your party." },
        { "camp", 88, "In the Enhanced Edition, everyone can make attacks of opportunity." },
        { "kuldahar", 81, "The Enhanced Edition raises the highest level from 30 to 40." },
    };
    std::vector<const Slide*> slides;
    for (const Slide& slide : kSlides) {
        if (slide.part < 0 || (m_want[1] && std::find(m_parts.begin(), m_parts.end(), slide.part) != m_parts.end()))
            slides.push_back(&slide);
    }
    constexpr double kEach = 9; // seconds
    if (m_showSince < 0)
        m_showSince = ImGui::GetTime();
    const double time = m_pictures ? 3 : ImGui::GetTime() - m_showSince;
    const Slide& slide = *slides[static_cast<size_t>(time / kEach) % slides.size()];
    const double here = std::fmod(time, kEach);
    // The key goes down every two seconds, or when it is pressed.
    if (ImGui::IsKeyPressed(ImGuiKey_Insert, false))
        m_classic = !m_classic;
    const bool old = m_classic != (std::fmod(here, 4) >= 2);
    const bool down = ImGui::IsKeyDown(ImGuiKey_Insert) || (here >= 2 && std::fmod(here, 2) < 0.25);
    // The line goes once to the right and back; the ends fade.
    const float line = slide.key ? (old ? 1.0f : 0.0f) : 0.5f - 0.36f * static_cast<float>(std::cos(here / kEach * 6.2832));
    const float strength = static_cast<float>(std::clamp(std::min(here, kEach - here) / 0.5, 0.0, 1.0));
    const std::string place = slide.place;
    BeforeAfter((place + "-old").c_str(), (place + "-hd").c_str(), "Original", "HD pack", line, strength, U(210));
    if (slide.key) {
        const ImVec2 corner = ImGui::GetItemRectMin();
        Key(ImGui::GetWindowDrawList(), ImVec2(corner.x + U(14), corner.y + U(12)), "Insert", down, strength);
    }
    Small(slide.text, kText);
}

void App::DrawCopying()
{
    BeginPage("Installing", nullptr, U(kFooter));
    const Progress now = NowDoing();
    Say(now.doing + "...");
    Bar(now.total == 0 || (!now.bytes && now.done == 0) ? -1.0f : static_cast<float>(static_cast<double>(now.done) / static_cast<double>(now.total)), U(26));
    std::string line = " ";
    if (now.total > 0)
        line = !now.bytes ? now.file : SizeText(now.done) + " of " + SizeText(now.total) + (now.file.empty() ? std::string() : "      " + now.file);
    if (now.left >= 0) {
        const std::string left = TimeText(now.left) + " left";
        line = static_cast<char>(std::toupper(static_cast<unsigned char>(left[0]))) + left.substr(1) + (line.empty() ? std::string() : ".   " + line);
    }
    Small(line);
    Gap(8);
    DrawShow();
    Gap(8);
    const bool mod = now.doing.find("Enhanced Edition") != std::string::npos || now.doing.find("WeiDU") != std::string::npos;
    if (mod) {
        DrawCredit(false);
    } else {
        const std::string from = m_chosen >= 0 ? m_games[static_cast<size_t>(m_chosen)].folder : m_pictures ? ""
                                                                                                            : m_launcher->Source(m_want[0] ? Game::Vanilla : Game::Iwd2ee);
        BeginPanel("paths");
        if (!from.empty())
            Small("From your game, which is only read: " + from);
        Small("To iwd2r's folder: " + m_root);
        EndPanel();
    }
    Small("You can do something else meanwhile. The taskbar shows how far it is, and blinks at the end.");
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
    Small(m_want[1] && !m_want[0] ? "Nothing is downloaded a second time." : "What is copied already is kept.");
    StartFooter(U(530));
    if (Button("Quit", WideButton()))
        m_quit = true;
    ImGui::SameLine();
    if (m_ready[0] || m_ready[1]) {
        // One game is there, so nothing has to be finished first.
        if (Button("Not now", WideButton())) {
            m_message.clear();
            GoHome();
        }
    } else if (Button("Another game", WideButton())) {
        m_message.clear();
        Look();
    }
    ImGui::SameLine();
    FocusIfNew();
    if (Button("Go on", WideButton(), Kind::Green))
        Install();
}

// The first download is on its way. An update of art that is there, a stopped
// download or none at all keep nobody from playing.
bool App::WaitsForPack() const
{
    return m_packBusy && std::any_of(m_packRows.begin(), m_packRows.end(), [](const PackRow& row) { return row.want && !row.here; });
}

void App::DrawHome()
{
    // What the player switched to, or the game played last.
    const Game usual = m_pictures ? (m_ready[1] ? Game::Iwd2ee : Game::Vanilla) : WithoutMods(m_launcher->Played());
    const Game playing = m_playing && m_ready[At(*m_playing)] ? *m_playing : usual;
    const bool mods = m_ready[At(WithMods(playing))];
    if (m_settings.Has("achievements")) {
        const ImVec2 at = ImGui::GetCursorPos();
        const std::string words = "Achievements: " + EarnedOfAll();
        ImGui::SetCursorPos(ImVec2(at.x + ImGui::GetContentRegionAvail().x - ImGui::CalcTextSize(words.c_str()).x - U(130), at.y + U(13)));
        if (Link(words.c_str()))
            m_page = Page::Achievements;
        ImGui::SetCursorPos(at);
    }
    BeginPage(kName, m_version.empty() ? nullptr : ("iwd2r " + m_version).c_str(), U(kFooter));
    if (m_crashed) {
        switch (DrawQuestion("crash", "The game stopped with an error.", kBad, "A report helps to find out why: a text file with what the game printed and its settings. It stays here until you send it to us.", "Save a report", "No, thanks", nullptr)) {
        case 1: {
            std::string path;
            const Result result = m_launcher->SaveReport(path);
            m_crashed = !result.Good();
            m_report = path;
            m_message = result.message;
            break;
        }
        case 2:
            m_crashed = false;
            m_launcher->CrashSeen();
            break;
        default:
            break;
        }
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
    // Trouble comes first; the question can wait.
    const bool asks = m_factsCan && m_factsAnswer == FactsAnswer::Open && !m_crashed && m_report.empty() && m_message.empty();
    if (asks)
        DrawFactsQuestion();

    Gap(6);
    const bool both = m_ready[0] && m_ready[1];
    const bool enhanced = playing == Game::Iwd2ee;
    const bool old = mods && m_modsOld[At(playing)];
    // Without its art the game looks like 2002, so Play waits for it.
    const bool waiting = WaitsForPack();

    // The page is made to fit: first the picture gets lower, then the lines
    // below Play stand together, and last the news of an update go.
    HdOffer offer = HdOffer::Show;
    const Tiles tiles = { GameTile(), Iwd2eeTile(), HdTile(offer), Hd3dTile() };
    const float gap = std::floor(U(10));
    const float width = std::floor((ImGui::GetContentRegionAvail().x - gap * static_cast<float>(tiles.size() - 1)) / static_cast<float>(tiles.size()));
    float tileHeight = 0;
    for (const Tile& tile : tiles)
        tileHeight = std::max(tileHeight, TileHeight(tile, width));
    const float space = ImGui::GetStyle().ItemSpacing.y;
    const float room = ImGui::GetContentRegionAvail().y - tileHeight - U(4) - 3 * space;
    // Few lines: the rest is on the page of the releases.
    constexpr size_t kMostNotes = 3;
    std::vector<std::string> notes;
    float notesHeight = 0;
    if (m_updates == Updates::Ready && !m_release.notes.empty()) {
        const ImVec2 pad = ImGui::GetStyle().WindowPadding;
        notesHeight = space + 2 * pad.y + ImGui::GetTextLineHeight();
        for (size_t i = 0; i < std::min(kMostNotes, m_release.notes.size()); ++i) {
            notes.push_back("- " + m_release.notes[i]);
            notesHeight += SmallHeight(notes.back(), ImGui::GetContentRegionAvail().x - 2 * pad.x) + space;
        }
    }
    const bool where = enhanced || both || !m_ready[0];
    const float wide = U(84) + (both || !m_ready[0] ? U(34) : 0) + (waiting ? U(28) : 0) + (enhanced ? U(28) : 0) + (mods ? U(old ? 68.0f : 34.0f) : 0);
    const bool tight = wide + U(26) + notesHeight > room;
    const float lines = (where ? U(34) : 0) + (waiting ? U(28) : 0) + (mods ? U(34) : 0);
    if (tight && U(64 + 18) + lines + notesHeight > room) {
        notes.clear();
        notesHeight = 0;
    }
    // With trouble in a small window even that is too much: beside Play then.
    const bool beside = tight && U(48 + 18) + lines > room;
    const int rows = (where ? 1 : 0) + (waiting ? 1 : 0) + (mods ? 1 : 0);
    const float step = U(!beside ? 34.0f : rows > 2 ? 23.0f
                                                    : 27.0f);
    const float high = beside ? std::clamp(room - U(18), U(48), U(64)) : tight ? std::clamp(room - notesHeight - lines - U(18), U(48), U(64))
                                                                               : U(84);
    const float whole = beside ? std::max(high, step * static_cast<float>(rows)) : tight ? high + lines
                                                                                         : wide;
    const float tall = std::floor(std::clamp(room - notesHeight, whole + U(beside ? 12.0f : tight ? 18.0f
                                                                                                  : 26.0f),
        std::max(whole + U(26), U(246)))); // whole, or a seam shows
    tileHeight += std::clamp(room - notesHeight - tall, 0.0f, std::max(0.0f, U(158) - tileHeight));

    const ImVec2 stage = Stage(enhanced ? "home-enhanced" : "home-original", tall, beside ? 0.62f : tight ? 0.45f
                                                                                                          : 0.26f);
    float left = stage.x + U(26);
    float y = stage.y + (tall - whole) / 2;
    const auto next = [&](float down) {
        y += down;
        ImGui::SetCursorScreenPos(ImVec2(left, y));
    };
    next(beside ? (whole - high) / 2 : 0);
    if (!waiting)
        FocusIfNew();
    ImGui::BeginDisabled(waiting);
    if (Button("Play", ImVec2(U(beside ? 215.0f : 280.0f), high), Kind::Green, tight ? 34.0f : 42.0f))
        PlayGame(mods ? WithMods(playing) : playing);
    ImGui::EndDisabled();
    if (beside) {
        left += U(215 + 20);
        y = stage.y + (tall - step * static_cast<float>(rows)) / 2;
        next(U(2));
    } else {
        next(high + U(12));
    }
    if (mods) {
        const size_t count = m_modCount[At(playing)];
        ImGui::TextUnformatted(("With " + std::to_string(count) + (count == 1 ? " mod" : " mods") + (old ? ", out of date." : ".")).c_str());
        ImGui::SameLine(0, U(12));
        if (old) {
            if (Link("Build it again"))
                OpenMods(enhanced);
            if (tight)
                ImGui::SameLine(0, U(18));
            else
                next(U(34));
        }
        if (Link("Play without mods"))
            PlayGame(playing);
        next(step);
    }
    if (waiting) {
        const Progress& now = m_packProgress;
        ImGui::TextUnformatted(now.total == 0 ? "Waiting for HD." : ("Waiting for HD, " + std::to_string(now.done * 100 / now.total) + "%.").c_str());
        ImGui::SameLine(0, U(12));
        FocusIfNew();
        if (Link("Play without it"))
            PlayGame(mods ? WithMods(playing) : playing);
        next(std::min(step, U(28)));
    }
    if (enhanced) {
        ImGui::TextUnformatted(beside ? "The Enhanced Edition." : "The Enhanced Edition, recommended.");
        if (tight)
            ImGui::SameLine(0, U(12));
        else
            next(U(28));
    }
    if (both) {
        if (Link(enhanced ? "Switch to the original game" : "Switch to the Enhanced Edition (recommended)"))
            m_playing = enhanced ? Game::Vanilla : Game::Iwd2ee;
    } else if (!m_ready[0]) {
        if (Link("Add the original game"))
            AddGameCopy(Game::Vanilla, false);
    }
    ImGui::SetCursorScreenPos(ImVec2(stage.x, stage.y + tall));
    ImGui::Dummy(ImVec2(0, 0));
    Gap(4);

    DrawTiles(tiles, offer, ImVec2(width, tileHeight), gap);
    if (!notes.empty()) {
        BeginPanel("notes");
        for (const std::string& note : notes)
            Small(note, kText);
        if (Link("Everything that changed"))
            OpenLink("https://" + (m_pictures ? OurReleases() : m_launcher->Releases()).page + "/releases");
        EndPanel();
    }
    // Narrower where a small window has no room for them and the links.
    const float widest = U(770);
    const float squeeze = std::min(1.0f, (ImGui::GetContentRegionAvail().x - U(165)) / widest);
    StartFooter(widest * squeeze);
    const ImVec2 usualSize(std::floor(U(170) * squeeze), U(44));
    const ImVec2 back = ImGui::GetCursorPos();
    const float line = ImGui::GetTextLineHeight();
    const float first = back.y + (U(44) - line) / 2 - (IsBeta() ? U(14) : 0);
    ImGui::SetCursorPos(ImVec2(0, first));
    if (Link("What we changed"))
        m_page = Page::Changes;
    if (IsBeta()) {
        ImGui::SetCursorPos(ImVec2(0, first + U(28)));
        if (Link("Tell us what breaks"))
            OpenLink(kDiscord);
    }
    ImGui::SetCursorPos(back);
    if (Button("Mods", usualSize))
        OpenMods(playing == Game::Iwd2ee);
    ImGui::SameLine(0, U(10) * squeeze);
    if (Button("Settings", usualSize)) {
        m_message.clear();
        m_notice.clear();
        m_settings = m_pictures ? m_settings : m_launcher->CurrentSettings();
        m_packOn = m_settings.usePack;
        m_factsOn = m_factsAnswer == FactsAnswer::Yes;
        m_page = Page::Settings;
    }
    ImGui::SameLine(0, U(10) * squeeze);
    if (Button("Uninstall or Repair", ImVec2(std::floor(U(230) * squeeze), U(44)))) {
        m_message.clear();
        m_page = Page::Care;
    }
    ImGui::SameLine(0, U(10) * squeeze);
    if (Button("Quit", usualSize))
        m_quit = true;
}

int App::DrawQuestion(const char* id, const std::string& title, const ImVec4& color, const std::string& text, const char* first, const char* second, const char* link)
{
    int pressed = 0;
    BeginPanel(id);
    const float buttons = ButtonWidth(first) + ButtonWidth(second) + U(10);
    const float words = ImGui::GetContentRegionAvail().x - buttons - U(24);
    const ImVec2 top = ImGui::GetCursorPos();
    ImGui::BeginChild("words", ImVec2(words, 0), ImGuiChildFlags_AutoResizeY | ImGuiChildFlags_NavFlattened);
    Say(title, color);
    Small(text);
    ImGui::EndChild();
    const float bottom = ImGui::GetCursorPosY();
    // The same buttons for both: it is a question.
    ImGui::SetCursorPos(ImVec2(top.x + words + U(24), top.y));
    if (Button(first))
        pressed = 1;
    ImGui::SameLine(0, U(10));
    if (Button(second))
        pressed = 2;
    if (link != nullptr) {
        ImGui::SetCursorPosX(top.x + words + U(24));
        if (Link(link))
            pressed = 3;
    }
    if (ImGui::GetCursorPosY() < bottom) {
        ImGui::SetCursorPosY(bottom - ImGui::GetStyle().ItemSpacing.y);
        ImGui::Dummy(ImVec2(0, 0));
    }
    EndPanel();
    return pressed;
}

void App::DrawFactsQuestion()
{
    switch (DrawQuestion("facts", "May iwd2r tell us what you play with?", kText, "It shows us what to fix and test first. Once a day at most: versions, parts, mods and how far your newest save is. Never your name, your files or where they are.", "Yes, share it", "No, thanks", "See what is sent")) {
    case 1:
        AnswerFacts(true);
        if (m_factsAnswer == FactsAnswer::Yes)
            m_notice = "Thank you. Settings can switch it off at any time.";
        break;
    case 2:
        AnswerFacts(false);
        break;
    case 3:
        OpenFacts();
        break;
    default:
        break;
    }
}

Tile App::GameTile() const
{
    Tile tile;
    tile.id = "iwd2r";
    tile.title = "The game";
    tile.more = m_version.empty() ? "" : "Version " + m_version + ".";
    switch (m_updates) {
    case Updates::None:
        tile.line = "Installed";
        tile.mark = Mark::Done;
        tile.more += " Updates come with the first release.";
        break;
    case Updates::Off:
        tile.line = "Not looking for updates";
        tile.more += " Settings can switch it on.";
        break;
    case Updates::Looking:
        tile.line = "Looking for updates...";
        tile.mark = Mark::Busy;
        break;
    case Updates::Current:
        tile.line = "Up to date";
        tile.mark = Mark::Done;
        break;
    case Updates::Ready:
        tile.line = "Version " + m_release.version.Text() + " is ready";
        tile.mark = Mark::New;
        tile.more = "You have " + m_version + ". Your saves stay.";
        tile.button = "Update";
        tile.green = true;
        break;
    case Updates::Trouble:
        tile.line = "Not checked";
        tile.mark = Mark::Trouble;
        tile.more = m_updateWords;
        break;
    }
    if (!m_otherVersion.empty())
        tile.link = m_otherOlder ? "Go back to " + m_otherVersion : "Use " + m_otherVersion;
    return tile;
}

Tile App::Iwd2eeTile() const
{
    Tile tile;
    tile.id = "iwd2ee";
    tile.title = "Enhanced Edition";
    const bool has = m_ready[1];
    if (!m_canIwd2ee) {
        tile.line = has ? "Can't be played now" : "Not in this iwd2r";
        tile.mark = has ? Mark::Trouble : Mark::Off;
        tile.more = "It needs an iwd2r that was built with it.";
    } else if (m_unfinished) {
        tile.line = "Isn't finished yet";
        tile.mark = Mark::Trouble;
        tile.more = has ? "The one you have works until then." : "It goes on where it stopped.";
        tile.button = "Go on";
        tile.green = true;
    } else if (!has) {
        tile.line = "Not installed";
        tile.mark = Mark::Missing;
        tile.more = "The large overhaul by fans. The original stays beside it.";
        tile.button = "Add it";
    } else if (m_modOld) {
        // It came with this version of iwd2r, so there is nothing to look for.
        tile.line = "Version " + m_modRelease + " is ready";
        tile.mark = Mark::New;
        tile.more = "Your saves stay.";
        tile.button = "Update";
        tile.green = true;
    } else {
        const bool known = !m_modRelease.empty() && m_updates == Updates::Current;
        tile.line = known ? "Up to date" : "Installed";
        tile.mark = Mark::Done;
        tile.more = known ? "Version " + m_modRelease + "." : "";
        if (m_ready[0])
            tile.more += (tile.more.empty() ? "" : " ") + std::string("It has its own saves.");
        tile.button = "Config";
    }
    return tile;
}

void App::DrawTiles(const Tiles& tiles, HdOffer offer, const ImVec2& size, float gap)
{
    // The marks draw themselves when the page opens, not in a picture of it.
    if (m_newPage || m_homeSince < 0)
        m_homeSince = ImGui::GetTime();
    const float since = m_pictures ? 9.0f : static_cast<float>(ImGui::GetTime() - m_homeSince);
    m_lively = since < 1.5f || std::any_of(tiles.begin(), tiles.end(), [](const Tile& tile) { return tile.mark == Mark::Busy || tile.mark == Mark::New; });
    const ImVec2 start = ImGui::GetCursorPos();
    std::array<Pressed, 4> pressed {};
    for (size_t i = 0; i < tiles.size(); ++i) {
        const float at = static_cast<float>(i);
        ImGui::SetCursorPos(ImVec2(start.x + at * (size.x + gap), start.y));
        pressed[i] = DrawTile(tiles[i], size, since - 0.12f * at);
    }
    if (pressed[0] == Pressed::Button)
        Update();
    else if (pressed[0] == Pressed::Link)
        m_page = Page::Switching;
    if (pressed[1] == Pressed::Button)
        AddGameCopy(Game::Iwd2ee, m_ready[1]);
    if (pressed[2] == Pressed::Link || (pressed[2] == Pressed::Button && offer == HdOffer::Show)) {
        OpenHd(false);
    } else if (pressed[2] == Pressed::Button && offer == HdOffer::GoOn) {
        FetchPack(m_launcher->Pack().Unfinished());
    } else if (pressed[2] == Pressed::Button) {
        std::vector<std::string> parts;
        for (const PackRow& row : m_packRows) {
            if (row.here && row.bytes > 0)
                parts.push_back(row.part.id);
        }
        FetchPack(parts);
    }
}

void App::DrawUpdating()
{
    BeginPage("Updating", nullptr, U(kFooter));
    const Progress now = NowDoing();
    Gap(40);
    Say(now.doing + "...");
    Bar(now.total == 0 ? -1.0f : static_cast<float>(static_cast<double>(now.done) / static_cast<double>(now.total)), U(26));
    Small(now.total > 0 ? SizeText(now.done) + " of " + SizeText(now.total) : " ");
    Gap(20);
    Small("Your version stays until every file of the new one is checked. Your saves and settings aren't touched. Stopped now, the download goes on later where it was.");
    StartFooter(U(170));
    ImGui::BeginDisabled(m_worker.Stopping());
    FocusIfNew();
    if (Button(m_worker.Stopping() ? "Stopping..." : "Stop", WideButton()))
        m_worker.Stop();
    ImGui::EndDisabled();
}

void App::DrawSwitching()
{
    BeginPage((m_otherOlder ? "Back to " + m_otherVersion : "Version " + m_otherVersion).c_str(), nullptr, U(kFooter));
    Gap(30);
    if (m_savesMayNotLoad) {
        BeginPanel("saves");
        Say("Saves made with " + m_version + " may not load in " + m_otherVersion + ".", kBad);
        Small("The way saves are written changed between the two. Older saves are fine, and none is changed or removed: all of them load again in " + m_version + ".");
        EndPanel();
        Gap(6);
    }
    Say("Play then starts " + m_otherVersion + ". Version " + m_version + " stays here too, so you can change again at any time.");
    Gap(4);
    Small("Your saves and settings stay as they are.");
    StartFooter(U(350));
    ImGui::BeginDisabled(m_worker.Running());
    FocusIfNew();
    if (Button("Cancel", WideButton()))
        GoHome();
    ImGui::SameLine();
    if (Button(m_otherOlder ? "Go back" : "Use it", WideButton(), Kind::Green))
        SwitchVersion();
    ImGui::EndDisabled();
}

void App::DrawCare()
{
    BeginPage("Uninstall or Repair", nullptr, U(kFooter));
    Gap(20);
    const float gap = std::floor(U(16));
    const float wide = std::floor((ImGui::GetContentRegionAvail().x - gap) / 2);
    const float high = U(250);
    const auto card = [&](const char* id, const char* title, const char* words, const char* more, const char* button, Kind kind) {
        BeginPanel(id, wide, high);
        Heading(title);
        Gap(4);
        Say(words);
        Gap(4);
        Small(more);
        ImGui::SetCursorPosY(high - U(44) - U(18));
        const bool pressed = Button(button, WideButton(), kind);
        EndPanel();
        return pressed;
    };
    if (card("repair", "Repair", "Checks every file, and copies the damaged and missing ones again.", "Your saved games, characters and settings stay as they are. It can take some minutes with the HD pack.", "Repair", Kind::Green))
        Repair();
    ImGui::SameLine(0, gap);
    if (card("uninstall", "Uninstall", "Removes iwd2r, its copies of the game, your mods and the HD pack.", "It asks first, and you can keep your saved games. The game you installed yourself stays as it is.", "Uninstall...", Kind::Stone))
        m_page = Page::Uninstall;
    StartFooter(U(170));
    FocusIfNew();
    if (Button("Back", WideButton()))
        GoHome();
}

void App::DrawUninstall()
{
    BeginPage("Uninstall", nullptr, U(kFooter));
    Gap(20);
    if (m_worker.Running()) {
        Say("Removing iwd2r...");
        Bar(-1.0f, U(26));
        Small(NowDoing().file.empty() ? " " : NowDoing().file);
        return;
    }
    if (!m_message.empty()) {
        BeginPanel("trouble");
        Say(m_message, kBad);
        EndPanel();
        Gap(6);
    }
    Say("This removes iwd2r's copies of the game, the Enhanced Edition, your mods, the downloaded HD pack and all settings:");
    Small(m_root, kText);
    Gap(4);
    Small("The game you installed yourself stays as it is.");
    Gap(14);
    ImGui::Checkbox("Keep my saved games and characters", &m_keepSaves);
    if (m_keepSaves)
        Small("They are put into the folder \"Saved games\" there.");
    else
        Say("They will be gone for good.", kBad);
    StartFooter(U(350));
    FocusIfNew();
    if (Button("Cancel", WideButton())) {
        m_message.clear();
        GoHome();
    }
    ImGui::SameLine();
    if (Button("Uninstall", WideButton())) {
        m_message.clear();
        m_looker.Finish();
        m_packLooker.Finish();
        m_packer.Finish();
        m_worker.Start([this](Job& job) { return m_launcher->Uninstall(m_keepSaves, job, m_uninstalled); },
            [this](const Result& result) {
                m_message = result.message;
                if (result.Good())
                    m_page = Page::Uninstalled;
            });
    }
}

void App::DrawUninstalled()
{
    BeginPage("Uninstall", nullptr, U(kFooter));
    Gap(20);
    Say("iwd2r is uninstalled.", kGood);
    const auto place = [](const char* words, const std::string& folder) {
        Gap(8);
        ImGui::PushID(words);
        BeginPanel("place");
        Say(words);
        Small(folder, kText);
        if (Link("Open this folder"))
            OpenFolder(folder);
        EndPanel();
        ImGui::PopID();
    };
    if (!m_uninstalled.saves.empty())
        place("Your saved games and characters are here:", ToUtf8(m_uninstalled.saves));
    if (!m_uninstalled.left.empty())
        place("This launcher runs from here. Delete the folder once this window is closed:", ToUtf8(m_uninstalled.left));
    Gap(8);
    Small("Also delete the folder you unpacked iwd2r into, once this window is closed.", kText);
    StartFooter(U(170));
    FocusIfNew();
    if (Button("Quit", WideButton(), Kind::Green))
        m_quit = true;
}

// "1.2 GB of 4.6 GB, 12 MB a second, about 5 minutes left"
std::string App::PackPace() const
{
    const Progress& now = m_packProgress;
    if (now.total == 0)
        return " ";
    std::string text = SizeText(now.done) + " of " + SizeText(now.total);
    if (m_packSpeed >= 1 && now.done < now.total)
        text += ", " + SizeText(static_cast<uint64_t>(m_packSpeed)) + " a second, " + TimeText(static_cast<double>(now.total - now.done) / m_packSpeed) + " left";
    return text;
}

// One line on the first page.
Tile App::HdTile(HdOffer& offer) const
{
    Tile tile;
    tile.id = "hd";
    tile.title = "HD pack 2D";
    uint64_t update = 0;
    size_t here = 0;
    std::string names;
    std::string without; // the optional ones
    bool whole = true;
    for (const PackRow& row : m_packRows) {
        if (!row.here) {
            whole = whole && row.part.optional;
            without += (without.empty() ? "" : ", ") + row.part.name;
            continue;
        }
        ++here;
        update += row.bytes;
        names += (names.empty() ? "" : ", ") + row.part.name;
    }
    offer = HdOffer::Show;
    if (m_packBusy) {
        const Progress& now = m_packProgress;
        const double part = now.total == 0 ? 0 : static_cast<double>(now.done) / static_cast<double>(now.total);
        tile.mark = Mark::Busy;
        tile.part = now.total == 0 ? -1.0f : static_cast<float>(part);
        tile.line = now.total == 0 ? "Getting ready..." : "Downloading, " + std::to_string(static_cast<int>(part * 100)) + "%";
        tile.more = m_packSpeed >= 1 && now.done < now.total ? TimeText(static_cast<double>(now.total - now.done) / m_packSpeed) + " left" : "";
        if (!tile.more.empty())
            tile.more[0] = static_cast<char>(std::toupper(static_cast<unsigned char>(tile.more[0])));
    } else if (!m_settings.hdPack.empty()) {
        // What was downloaded isn't used then.
        tile.mark = Mark::Done;
        tile.line = "In use";
        tile.more = "From your own folder.";
    } else if (m_packs == Packs::None) {
        tile.line = "Not out yet";
        tile.more = "It comes with the first release.";
    } else if (m_packs == Packs::Off) {
        tile.line = "Not looking for updates";
        tile.more = "Settings can switch it on.";
    } else if (m_packs == Packs::Looking) {
        tile.mark = Mark::Busy;
        tile.line = "Looking for new art...";
    } else if (m_packs == Packs::Trouble) {
        tile.mark = Mark::Trouble;
        tile.line = "Not checked";
        tile.more = m_packWords;
    } else if (m_packLeft > 0 && !m_offer.index.parts.empty()) {
        offer = HdOffer::GoOn;
        tile.mark = Mark::Trouble;
        tile.line = "The download was stopped";
        tile.more = "It goes on where it was.";
        tile.button = "Go on";
        tile.green = true;
    } else if (update > 0) {
        offer = HdOffer::Fetch;
        tile.mark = Mark::New;
        tile.line = "New art is out";
        tile.more = SizeText(update) + " to download.";
        tile.button = "Download";
        tile.green = true;
    } else if (here == 0) {
        tile.mark = Mark::Missing;
        tile.line = "Not installed";
        tile.more = "Without it the game looks as it did in 2002.";
        tile.button = "Get it";
        tile.green = true;
    } else {
        // Which parts: a pack without its maps looks like none.
        tile.mark = Mark::Done;
        tile.line = "Up to date";
        tile.more = here == m_packRows.size() ? "All " + std::to_string(here) + " parts."
            : whole                           ? "All parts but " + without + "."
                                              : names + ".";
    }
    // The pack's own page, always: its parts, and switching it off. As a button
    // when there is nothing more pressing to press.
    if (m_packs != Packs::None)
        (tile.button.empty() && !m_packBusy ? tile.button : tile.link) = "Config";
    return tile;
}

// Only a promise: there is nothing to press yet.
Tile App::Hd3dTile() const
{
    Tile tile;
    tile.id = "hd3d";
    tile.title = "HD pack 3D";
    tile.line = "Planned";
    tile.more = "Characters and monsters as 3D models. When it's ready, you choose between 2D and 3D.";
    tile.there = false;
    return tile;
}

void App::DrawHd()
{
    BeginPage("HD pack 2D", m_choosingPack ? "Question 3 of 3" : nullptr, U(kFooter));
    Small("New pictures for the old game, made by fans. What you leave out stays as it was in the original.");
    if (m_packs == Packs::Looking && m_packRows.empty()) {
        Gap(20);
        Say("Looking for the HD pack...");
        Bar(-1, U(22));
    } else if (m_packs != Packs::Known) {
        BeginPanel("trouble");
        Say(m_packs == Packs::Off ? "The look for updates is switched off in Settings, so nothing new can be fetched." : m_packWords.empty() ? "One moment..."
                                                                                                                                             : m_packWords,
            m_packs == Packs::Trouble ? kBad : kText);
        if (m_packs == Packs::Trouble && Button("Try again"))
            LookForPack();
        EndPanel();
    }
    const float gap = U(12);
    const float column = (ImGui::GetContentRegionAvail().x - gap) / 2;
    ImGui::BeginDisabled(m_packBusy);
    for (size_t i = 0; i < m_packRows.size(); ++i) {
        PackRow& row = m_packRows[i];
        if (i % 2 == 1)
            ImGui::SameLine(0, gap);
        const bool update = row.here && row.bytes > 0;
        const std::string word = row.here && !row.want ? "Will be removed" : update ? "Update, " + SizeText(row.bytes)
            : row.here                                                              ? "Installed"
                                                                                    : SizeText(row.part.bytes);
        if (i == 0)
            FocusIfNew();
        if (Choice(row.part.id.c_str(), row.part.name, row.part.about, word, row.here && !row.want ? kBad : update ? kGold
                    : row.here                                                                                     ? kGood
                                                                                                                   : kDim,
                row.want, true, column)
            && !m_packBusy)
            row.want = !row.want;
    }
    ImGui::EndDisabled();
    Gap(2);
    DrawHdState();
    StartFooter(U(m_choosingPack ? 170.0f : 350.0f));
    if (m_choosingPack) {
        const bool none = std::none_of(m_packRows.begin(), m_packRows.end(), [](const PackRow& row) { return row.want; });
        if (Button("Done", WideButton(), Kind::Green)) {
            m_getPack = !none;
            m_page = Page::Pack;
        }
        return;
    }
    if (Button("Back", WideButton())) {
        // Marks that weren't used are forgotten.
        m_packRows.clear();
        NotePack();
        GoHome();
    }
    ImGui::SameLine();
    if (m_packBusy) {
        ImGui::BeginDisabled(m_packer.Stopping());
        if (Button(m_packer.Stopping() ? "Stopping..." : "Stop", WideButton()))
            m_packer.Stop();
        ImGui::EndDisabled();
        return;
    }
    const bool remove = std::any_of(m_packRows.begin(), m_packRows.end(), [](const PackRow& row) { return row.here && !row.want; });
    const bool fetch = std::any_of(m_packRows.begin(), m_packRows.end(), [](const PackRow& row) { return row.want && row.bytes > 0; });
    ImGui::BeginDisabled(!PackWanted() || m_worker.Running());
    if (Button(fetch && remove ? "Change" : remove ? "Remove"
                                                   : "Download",
            WideButton(), Kind::Green))
        ApplyPack();
    ImGui::EndDisabled();
}

// Below the parts: what comes, or what the marks would do.
void App::DrawHdState()
{
    BeginPanel("state");
    if (m_packBusy) {
        const Progress& now = m_packProgress;
        Say(now.doing + "...");
        Bar(now.total == 0 ? -1.0f : static_cast<float>(static_cast<double>(now.done) / static_cast<double>(now.total)), U(26));
        Small(PackPace(), kText);
        Small("You can play meanwhile: new parts go in when you quit the game. Stopped, the download goes on later where it was.");
        EndPanel();
        return;
    }
    uint64_t fetch = 0;
    uint64_t remove = 0;
    for (const PackRow& row : m_packRows) {
        fetch += row.want ? row.bytes : 0;
        remove += row.here && !row.want ? row.part.bytes : 0;
    }
    if (!m_message.empty())
        Say(m_message, kBad);
    else if (!m_notice.empty())
        Say(m_notice, kGood);
    std::string text = fetch > 0 ? "To download: " + SizeText(fetch) + ". " : "";
    text += remove > 0 ? "To remove: " + SizeText(remove) + ". " : "";
    if (text.empty())
        text = m_packs != Packs::Known ? "" : std::all_of(m_packRows.begin(), m_packRows.end(), [](const PackRow& row) { return row.here; }) ? "Everything is here. "
                                                                                                                                             : "Mark the parts you want. ";
    Say(text + SizeText(m_packFree) + " are free on this disk.");
    if (m_packLeft > 0) {
        ImGui::AlignTextToFramePadding();
        ImGui::TextUnformatted((SizeText(m_packLeft) + " of a stopped download are here and count for it.").c_str());
        ImGui::SameLine();
        if (Button("Throw them away")) {
            m_launcher->DropPackDownload();
            NotePack();
        }
    }
    if (!m_packNotes.empty() && fetch > 0) {
        for (size_t i = 0; i < std::min<size_t>(3, m_packNotes.size()); ++i)
            Small("- " + m_packNotes[i], kText);
    }
    Settings settings = m_settings;
    settings.TurnOnHd(m_desktop);
    if (!settings.ShowsHd(m_desktop))
        Small("Your game runs at " + std::to_string(settings.width != 0 ? settings.width : m_desktop.width) + " x " + std::to_string(settings.height != 0 ? settings.height : m_desktop.height) + ". HD maps and creatures have no room there: they need 1600 x 1200 or more. The HD interface shows with Settings, Interface at more than the original size. Movies and chapter screens always do.", kGold);
    EndPanel();
}

void App::DrawChanging()
{
    BeginPage("HD pack 2D", nullptr, 0);
    Gap(100);
    const std::string doing = NowDoing().doing;
    Say(doing.empty() ? "One moment..." : doing + "...");
    Bar(-1, U(22));
    ImGui::EndChild();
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
    const std::vector<double> uiSizes = m_settings.UiSizes(m_desktop);
    std::vector<std::string> uiNames;
    for (const double size : uiSizes) {
        char times[32];
        std::snprintf(times, sizeof(times), "%g times", size);
        uiNames.push_back(size == 0 ? "As large as fits" : size == 1 ? "Original size"
                                                                     : times);
    }
    int ui = static_cast<int>(std::find(uiSizes.begin(), uiSizes.end(), m_settings.uiSize) - uiSizes.begin());
    if (Combo("##ui", uiNames, ui))
        m_settings.uiSize = uiSizes[static_cast<size_t>(ui)];
    Settings larger = m_settings;
    larger.uiSize = 0;
    if (!m_settings.ShowsHd(m_desktop) && larger.ShowsHd(m_desktop))
        Small("With the interface this small the world is shown far away, without HD maps and creatures. Choose 2 times or more to have them.");
    Row("World", at);
    int world = m_settings.worldSize == 1 ? 1 : 0;
    if (Combo("##world", { "Near (large, detailed)", "Far (see more at once)" }, world))
        m_settings.worldSize = world == 1 ? 1 : 0;
    EndPanel();

    BeginPanel("pictures", column);
    Heading("Pictures");
    ImGui::Checkbox("Smooth creatures", &m_settings.smoothCreatures);
    // Below it where a narrow window has no room for both.
    if (ImGui::GetItemRectSize().x + ImGui::GetStyle().WindowPadding.x < column * 0.5f)
        ImGui::SameLine(column * 0.5f);
    ImGui::Checkbox("Smooth motion", &m_settings.smoothMotion);
    ImGui::Checkbox("V-Sync", &m_settings.vsync);
    Small("Keeps the picture in one piece when the view moves. Turn it off if the mouse feels slow.");
    ImGui::Checkbox("Light from torches, fires and spells", &m_settings.lighting);
    if (m_settings.lighting) {
        Row("Strength", at);
        ImGui::SliderInt("##light", &m_settings.lightStrength, 0, 100, "%d", ImGuiSliderFlags_AlwaysClamp);
    }
    ImGui::Checkbox("Zoom with the mouse wheel", &m_settings.zoom);
    Row("New main menu", at);
    int menu = static_cast<int>(m_settings.mainMenu);
    if (Combo("##menu", { "With the HD pack", "Always", "Never" }, menu))
        m_settings.mainMenu = static_cast<platform::main_menu::Choice>(menu);
    Small("A painting of a snowy pass behind the original's stone menu.");
    const bool fetched = std::any_of(m_packRows.begin(), m_packRows.end(), [](const PackRow& row) { return row.here; });
    std::vector<std::string> packs { "Off", "On" };
    if (!fetched)
        packs[1] = "On, once it is downloaded";
    Row("HD pack 2D", at);
    int pack = m_packOn ? 1 : 0;
    if (Combo("##pack", packs, pack))
        m_packOn = pack == 1;
    if (m_packOn)
        ImGui::Checkbox("New chapter films (off: the original pictures)", &m_settings.newChapters);
    if (!m_settings.ShowsHd(m_desktop))
        Small("With this screen and these sizes the game shows no smooth or HD creatures and no HD maps. They need 1600 x 1200 or more, and the world near.");
    EndPanel();
    if (m_updates != Updates::None || m_packs != Packs::None) {
        BeginPanel("look", column);
        Heading("Updates");
        ImGui::Checkbox("Look for newer versions", &m_settings.lookForUpdates);
        Small("At the start and once an hour. It asks our page on GitHub and sends nothing about you." + std::string(m_packs == Packs::None ? "" : " New HD pictures are downloaded by themselves.") + " A new version of iwd2r waits until you press Update.");
        EndPanel();
    }
    if (m_factsCan) {
        BeginPanel("facts", column);
        Heading("Sharing");
        ImGui::Checkbox("Tell us once a day what you play with", &m_factsOn);
        if (Link("See what is sent"))
            OpenFacts();
        if (!m_factsNumber.empty()) {
            Small("What came from here is kept under the number " + m_factsNumber + ". It is gone when you switch this off, so note it first if you want us to delete what we have.");
            if (Link("Copy the number"))
                ImGui::SetClipboardText(m_factsNumber.c_str());
        }
        EndPanel();
        if (m_pictures)
            ImGui::SetScrollHereY(1);
    }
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
    ImGui::Checkbox("Shorter pauses in the music", &m_settings.shortPauses);
    ImGui::Checkbox("Mute while another window is in front", &m_settings.muteBehind);
    ImGui::EndDisabled();
    EndPanel();
    BeginPanel("game", column);
    Heading("Game");
    std::vector<std::string> speeds { "Normal", "Faster (a third more)", "Fast (half more)", "Double" };
    std::vector<int> steps { 30, 40, 45, 60 };
    if (std::find(steps.begin(), steps.end(), m_settings.gameSpeed) == steps.end()) {
        speeds.push_back("Your own (" + std::to_string(m_settings.gameSpeed) + " steps a second)"); // set by hand
        steps.push_back(m_settings.gameSpeed);
    }
    int speed = static_cast<int>(std::find(steps.begin(), steps.end(), m_settings.gameSpeed) - steps.begin());
    Row("Game speed", at);
    if (Combo("##speed", speeds, speed))
        m_settings.gameSpeed = steps[static_cast<size_t>(speed)];
    Small("A higher speed is for everything in the game, fights too.");
    std::vector<std::string> keys { "Alt", "Tab" };
    if (std::find(keys.begin(), keys.end(), m_settings.highlightKey) == keys.end())
        keys.push_back(m_settings.highlightKey); // set by hand
    int key = static_cast<int>(std::find(keys.begin(), keys.end(), m_settings.highlightKey) - keys.begin());
    Row("Show chests", at);
    if (Combo("##highlight", keys, key))
        m_settings.highlightKey = keys[static_cast<size_t>(key)];
    Small("Hold this key to see doors, chests and loot. For any other key, change Highlight Key in icewind2.ini.");
    ImGui::Checkbox("The view follows the group", &m_settings.followCamera);
    Small("While they walk: over the selected characters, or all of them when nobody is selected. Move the view yourself and it waits for their next walk.");
    bool questXp = m_settings.questXp.value_or(false);
    if (ImGui::Checkbox("Show the experience for quests", &questXp))
        m_settings.questXp = questXp;
    Small("The text box in the game then says how much your party gained. The same for gold.");
    ImGui::Checkbox("Cheat console", &m_settings.cheats);
    Small("Ctrl+Tab opens it in the game.");
    ImGui::Checkbox("Heart of Fury for new games", &m_settings.heartOfFury);
    Small("Much stronger enemies, meant for a party that has finished the game. A saved game keeps the mode it was started in.");
    EndPanel();
    BeginPanel("extras", column);
    Heading("Extras");
    Small("Not in the original, and off until you switch them on. In the game: Ctrl+Shift+O.");
    ImGui::Checkbox("Health bars in a fight", &m_settings.healthBars);
    Small("Over everyone you can see. Of your enemies they show what the words at the pointer do: uninjured, injured, near death.");
    ImGui::Checkbox("Show the area of a spell while you aim", &m_settings.spellArea);
    Small("Who stands in it has a ring at the feet. Orange: a friend it will hurt.");
    Row("Outline around", at);
    int outline = m_settings.outline == "all" ? 2 : m_settings.outline == "pointed" ? 1
                                                                                    : 0;
    if (Combo("##outline", { "Nobody", "The creature you point at", "Everyone" }, outline))
        m_settings.outline = outline == 2 ? "all" : outline == 1 ? "pointed"
                                                                 : "off";
    ImGui::Checkbox("Grey world when paused", &m_settings.greyPause);
    for (size_t i = 0; i < std::size(kExtras); ++i) {
        ImGui::Checkbox(kExtras[i].label, &m_settings.extras[i]);
        Small(kExtras[i].hint);
    }
    bool more = m_settings.quickSaves > 0;
    if (ImGui::Checkbox("Keep older quick saves", &more))
        m_settings.quickSaves = more ? 4 : 0;
    if (more) {
        Row("How many", at);
        ImGui::SliderInt("##quicksaves", &m_settings.quickSaves, 1, 10, "%d", ImGuiSliderFlags_AlwaysClamp);
    }
    Small("The last ones stay in the list of saves. Quick Load takes the newest.");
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
        const bool look = m_settings.lookForUpdates;
        // A folder written into the INI by hand stays while the pack is on.
        if (!m_packOn) {
            m_settings.hdPack.clear();
            m_settings.creaturePack.clear();
        }
        m_settings.usePack = m_packOn;
        const Result result = m_launcher->SaveSettings(m_settings);
        m_message = result.message;
        if (result.Good()) {
            // Left alone, it isn't an answer.
            if (m_factsCan && m_factsOn != (m_factsAnswer == FactsAnswer::Yes))
                AnswerFacts(m_factsOn);
            if (look != (m_updates != Updates::Off))
                LookForUpdate();
            if (look != (m_packs != Packs::Off))
                LookForPack();
            m_notice = "Saved.";
            GoHome();
        }
    }
}

void App::DrawChanges()
{
    BeginPage("What's different from 2002", nullptr, U(kFooter));
    Say("The story, the rules and your saves are the original's. This is what we changed on purpose.");
    Gap(4);
    const float gap = U(18);
    const float column = (ImGui::GetContentRegionAvail().x - gap) / 2;
    const auto panel = [&](const ChangeGroup& group) {
        BeginPanel(group.title, column);
        Heading(group.title);
        for (const char* change : group.changes) {
            Small(change, kText);
            Gap(3);
        }
        EndPanel();
    };
    ImGui::BeginGroup();
    panel(kLooks);
    ImGui::EndGroup();
    ImGui::SameLine(0, gap);
    ImGui::BeginGroup();
    panel(kPlays);
    ImGui::EndGroup();
    BeginPanel(kRepairs.title);
    Heading(kRepairs.title);
    for (const char* change : kRepairs.changes) {
        Small(change, kText);
        Gap(3);
    }
    EndPanel();
    if (m_ready[1])
        Small("The Enhanced Edition changes the rules and much more; that is its authors' work.");
    StartFooter(U(170));
    const ImVec2 back = ImGui::GetCursorPos();
    ImGui::SetCursorPos(ImVec2(0, back.y + (U(44) - ImGui::GetTextLineHeight()) / 2));
    if (Link("The full list, for the curious"))
        OpenLink("https://github.com/thierbig/iwd2r/blob/main/docs/deviations.md");
    ImGui::SetCursorPos(back);
    FocusIfNew();
    if (Button("Back", WideButton(), Kind::Green))
        GoHome();
}

std::string App::EarnedOfAll() const
{
    int earned = 0;
    for (int i = 0; i < achievements::kCount; ++i)
        earned += m_achievements.Has(static_cast<achievements::Id>(i)) ? 1 : 0;
    return std::to_string(earned) + " of " + std::to_string(achievements::kCount);
}

void App::DrawAchievements()
{
    BeginPage("Achievements", EarnedOfAll().c_str(), U(kFooter));
    Small("For all your games together. They stay on this computer. After a cheat nothing is earned until the game is closed.");
    Gap(4);
    const float gap = U(12);
    const float width = std::floor((ImGui::GetContentRegionAvail().x - gap) / 2);
    const float pad = U(12);
    const float radius = U(17);
    const float left = pad + 2 * radius + U(14);
    const float title = ImGui::GetTextLineHeight();
    // All rows are as high as the longest text needs.
    float high = 0;
    for (int i = 0; i < achievements::kCount; ++i)
        high = std::max(high, SmallHeight(achievements::Of(static_cast<achievements::Id>(i)).how, width - left - pad));
    high += title + 2 * pad;
    const ImVec2 first = ImGui::GetCursorPos();
    for (int i = 0; i < achievements::kCount; ++i) {
        const achievements::About& about = achievements::Of(static_cast<achievements::Id>(i));
        const achievements::Earned* const earned = m_achievements.Find(about.id);
        const bool hidden = about.hidden && earned == nullptr;
        ImGui::SetCursorPos(ImVec2(first.x + static_cast<float>(i % 2) * (width + gap), first.y + static_cast<float>(i / 2) * (high + U(8))));
        const ImVec2 a = ImGui::GetCursorScreenPos();
        Plate(a, ImVec2(a.x + width, a.y + high), false);
        DrawMedalAt(ImVec2(a.x + pad + radius, a.y + high / 2), radius, earned != nullptr ? Medal::Earned : hidden ? Medal::Hidden
                                                                                                                   : Medal::Open);
        ImGui::BeginChild(about.id, ImVec2(width, high), 0, ImGuiWindowFlags_NoInputs | ImGuiWindowFlags_NoBackground);
        const std::string how = hidden ? "You will know it when you have earned it." : about.how;
        const float top = (high - title - SmallHeight(how, width - left - pad)) / 2;
        ImGui::SetCursorPos(ImVec2(left, top - U(2)));
        ImGui::PushStyleColor(ImGuiCol_Text, earned != nullptr ? kGold : kText);
        ImGui::TextUnformatted(hidden ? "Hidden" : about.name);
        ImGui::PopStyleColor();
        if (earned != nullptr && !earned->day.empty()) {
            const std::string day = Day(earned->day);
            ImGui::SameLine();
            ImGui::SetCursorPosX(width - pad - ImGui::CalcTextSize(day.c_str()).x);
            ImGui::PushStyleColor(ImGuiCol_Text, kGood);
            ImGui::TextUnformatted(day.c_str());
            ImGui::PopStyleColor();
        }
        ImGui::SetCursorPos(ImVec2(left, top + title));
        ImGui::PushTextWrapPos(width - pad);
        Small(how);
        ImGui::PopTextWrapPos();
        ImGui::EndChild();
    }
    if (m_pictures && m_achievements.earned.empty())
        ImGui::SetScrollHereY(1);
    StartFooter(U(170));
    FocusIfNew();
    if (Button("Back", WideButton(), Kind::Green))
        GoHome();
}

void App::DrawFacts()
{
    BeginPage("What is sent", nullptr, U(kFooter));
    Say(m_factsAnswer == FactsAnswer::Yes ? "Once a day at most, right after your yes and then when you start iwd2r, this text goes to our server. This is how it looks now, word for word:" : "Nothing is sent as long as you don't say yes. With a yes this text is sent right away, and then once a day at most when you start iwd2r, word for word:");
    Small("\"hours\" is time in the game, as the load screen shows it. Mods that didn't come from a public page on GitHub are only counted.");
    Gap(4);
    BeginPanel("text");
    Small(m_factsText.empty() ? "One moment..." : m_factsText, kText);
    EndPanel();
    if (m_pictures && m_factsAnswer == FactsAnswer::Yes)
        ImGui::SetScrollHereY(1);
    StartFooter(U(170));
    const ImVec2 back = ImGui::GetCursorPos();
    ImGui::SetCursorPos(ImVec2(0, back.y + (U(44) - ImGui::GetTextLineHeight()) / 2));
    if (Link("More about it"))
        OpenLink("https://github.com/thierbig/iwd2r/blob/main/docs/telemetry.md");
    ImGui::SetCursorPos(back);
    FocusIfNew();
    if (Button("Back", WideButton(), Kind::Green)) {
        m_factsReader.Finish();
        m_page = m_afterFacts;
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
        if (m_repair.lost.size() > (m_brokenProgram ? 1u : 0u) && !m_brokenIwd2ee && !m_brokenPack && !m_brokenMods)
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
    StartFooter(U((m_brokenIwd2ee ? 550.0f : 170.0f) + (m_brokenPack ? 180.0f : 0.0f) + (m_brokenMods ? 180.0f : 0.0f)));
    if (m_brokenMods) {
        if (Button("Mods", WideButton()))
            OpenMods(IsIwd2ee(*m_brokenMods));
        ImGui::SameLine();
    }
    if (m_brokenPack) {
        if (Button("HD pack 2D", WideButton()))
            OpenHd(false);
        ImGui::SameLine();
    }
    if (m_brokenIwd2ee) {
        if (Button("Install the Enhanced Edition again", ImVec2(U(370), U(44))))
            AddGameCopy(Game::Iwd2ee, true);
        ImGui::SameLine();
    }
    FocusIfNew();
    if (Button("Done", WideButton(), Kind::Green))
        GoHome();
}

void App::DrawRunning()
{
    BeginPage(kName, nullptr, 0);
    Gap(100);
    Say(std::string(IsIwd2ee(m_running) ? "The Enhanced Edition is running" : "The game is running") + (HasMods(m_running) ? ", with your mods." : "."));
    Small("The launcher comes back when you quit the game.");
    ImGui::EndChild();
}

void App::DrawClosed()
{
    BeginPage(kName, nullptr, U(kFooter));
    Gap(40);
    Say(m_message, kBad);
    StartFooter(U(170));
    FocusIfNew();
    if (Button("Quit", WideButton()))
        m_quit = true;
}

}

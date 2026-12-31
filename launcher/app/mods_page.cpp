// The pages with the player's mods: the list of a game, one mod's choices,
// what Apply will do, and how it went. A mod's text is only ever shown as
// text; ImGui's labels are never made from it.
#include "launcher/app/app.h"
#include "launcher/app/page.h"
#include "launcher/app/theme.h"
#include "launcher/core/files.h"

#include <SDL3/SDL.h>

#include <algorithm>
#include <cmath>

namespace launcher {

using namespace theme;

namespace {

    Game GameOf(bool enhanced) { return enhanced ? Game::Iwd2ee : Game::Vanilla; }

    std::string Count(size_t count, const char* what)
    {
        return std::to_string(count) + " " + what + (count == 1 ? "" : "s");
    }

    std::string Quoted(const std::string& text) { return "\"" + text + "\""; }

    // "A, B and C"
    std::string Together(const std::vector<std::string>& names)
    {
        std::string text;
        for (size_t i = 0; i < names.size(); ++i)
            text += (i == 0 ? "" : i + 1 == names.size() ? " and "
                                                         : ", ")
                + names[i];
        return text;
    }

    bool IsAddress(const std::string& text)
    {
        return text.compare(0, 7, "http://") == 0 || text.compare(0, 8, "https://") == 0;
    }

    // A file of the mod is opened only when it can't be a program.
    bool IsReading(const std::string& name)
    {
        const std::string end = LowerAscii(name.substr(name.find_last_of('.') == std::string::npos ? name.size() : name.find_last_of('.')));
        return end == ".html" || end == ".htm" || end == ".txt" || end == ".md" || end == ".pdf" || end == ".rtf";
    }

    bool Contains(const std::string& text, const std::string& part)
    {
        return part.empty() || LowerAscii(text).find(part) != std::string::npos;
    }

    // What the player can do about a choice that doesn't fit, or can't.
    std::string Why(const Fit& fit, const std::vector<App::ModRow>& rows)
    {
        std::string name;
        std::string from;
        if (fit.part.mod == "iwd2ee") {
            from = "the Enhanced Edition";
            for (const Iwd2eePart& part : kIwd2eeParts) {
                if (part.number == fit.part.number)
                    name = part.name;
            }
        }
        for (const App::ModRow& row : rows) {
            if (row.mod.id != fit.part.mod)
                continue;
            from = row.mod.name;
            if (const ModChoice* const choice = row.mod.Find(fit.part.number))
                name = choice->FullName();
        }
        if (from.empty())
            from = fit.part.mod;
        const std::string part = name.empty() ? from : Quoted(name) + " of " + from;
        switch (fit.kind) {
        case Fit::Kind::NotWith:
            return "Can't be used together with " + part + ".";
        case Fit::Kind::Needs:
            return "Needs " + part + " before it.";
        case Fit::Kind::Missing:
            return "Needs files that this game doesn't have.";
        case Fit::Kind::OtherGame:
            return "Made for another game.";
        case Fit::Kind::Yes:
            break;
        }
        return {};
    }

    void Dashed(const ImVec2& a, const ImVec2& b, ImU32 color)
    {
        ImDrawList* const draw = ImGui::GetWindowDrawList();
        const float dash = U(9);
        const float thick = std::max(1.0f, std::floor(U(1.6f)));
        for (float x = a.x; x < b.x; x += dash * 2) {
            draw->AddLine(ImVec2(x, a.y), ImVec2(std::min(x + dash, b.x), a.y), color, thick);
            draw->AddLine(ImVec2(x, b.y), ImVec2(std::min(x + dash, b.x), b.y), color, thick);
        }
        for (float y = a.y; y < b.y; y += dash * 2) {
            draw->AddLine(ImVec2(a.x, y), ImVec2(a.x, std::min(y + dash, b.y)), color, thick);
            draw->AddLine(ImVec2(b.x, y), ImVec2(b.x, std::min(y + dash, b.y)), color, thick);
        }
    }

    // The keyboard goes to the next widget. The one that had it lets go first:
    // drawn later, in another part of the page, it would take it back.
    void FocusField()
    {
        ImGui::SetWindowFocus(nullptr);
        ImGui::SetKeyboardFocusHere();
    }

    // One line of text at a place, cut where the room ends.
    void Line(const ImVec2& at, const std::string& text, const ImVec4& color, float room, bool small_ = false)
    {
        if (small_)
            ImGui::PushFont(nullptr, 17.0f);
        ImGui::GetWindowDrawList()->AddText(at, ImGui::GetColorU32(color), Cut(text, room).c_str());
        if (small_)
            ImGui::PopFont();
    }

    float SmallWidth(const std::string& text)
    {
        ImGui::PushFont(nullptr, 17.0f);
        const float width = ImGui::CalcTextSize(text.c_str(), text.c_str() + text.size()).x;
        ImGui::PopFont();
        return width;
    }

    // A mark, a name and a word at the right, then what is to be said.
    void Point(Mark mark, const std::string& title, const std::string& word, const ImVec4& wordColor)
    {
        const ImVec2 at = ImGui::GetCursorScreenPos();
        const float line = ImGui::GetTextLineHeight();
        const float wide = SmallWidth(word);
        const float room = ImGui::GetContentRegionAvail().x;
        DrawMarkAt(ImVec2(at.x + U(11), at.y + line / 2 + U(1)), U(9), mark);
        Line(ImVec2(at.x + U(32), at.y), title, kText, room - wide - U(50));
        Line(ImVec2(at.x + room - wide, at.y + U(2)), word, wordColor, wide + U(4), true);
        ImGui::Dummy(ImVec2(room, line + U(3)));
    }

    // Small text below a point's title.
    void Below(const std::string& text, const ImVec4& color)
    {
        ImGui::Indent(U(32));
        Small(text, color);
        ImGui::Unindent(U(32));
    }

}

void App::SetModRows(const std::vector<Mod>& mods, const ModList& list)
{
    m_modRows.clear();
    const size_t before = m_modFacts.parts.size();
    for (const ListedMod& listed : list) {
        const auto mod = std::find_if(mods.begin(), mods.end(), [&](const Mod& one) { return one.id == listed.id; });
        if (mod == mods.end())
            continue;
        ModRow row;
        row.listed = listed;
        row.mod = *mod;
        // What it finds when its turn comes: the game, and what is chosen
        // before it and in it.
        const size_t without = m_modFacts.parts.size();
        for (const int choice : listed.choices)
            m_modFacts.parts.push_back({ listed.id, choice });
        for (const ModChoice& choice : row.mod.choices) {
            row.fits.push_back(CheckFit(choice, m_modFacts));
            // The mods before it may bring what the game doesn't have.
            if (row.fits.back().kind == Fit::Kind::Missing && !m_modRows.empty())
                row.fits.back() = Fit();
            row.offered += row.fits.back().kind != Fit::Kind::OtherGame ? 1 : 0;
        }
        if (!listed.on)
            m_modFacts.parts.resize(without);
        const auto named = [&](const std::vector<std::string>& names) { return std::find(names.begin(), names.end(), row.mod.name) != names.end(); };
        row.word = !listed.on ? "" : named(m_modPlan.added) ? "New"
            : named(m_modPlan.changed)                      ? "Changed"
                                                            : "";
        m_modRows.push_back(std::move(row));
    }
    m_modFacts.parts.resize(before);
}

void App::NoteMods()
{
    const ModShelf& shelf = m_launcher->Mods();
    const ModList& list = shelf.List(m_modsEnhanced);
    m_modPlan = m_launcher->PlanMods(GameOf(m_modsEnhanced));
    SetModRows(shelf.All(), list);
    m_modOthers.clear();
    for (const Mod& mod : shelf.All()) {
        if (std::none_of(list.begin(), list.end(), [&](const ListedMod& listed) { return listed.id == mod.id; }))
            m_modOthers.emplace_back(mod.id, mod.name);
    }
    // While a row is pulled nothing may come between the others.
    if (!m_modHeld)
        m_modTroubles.clear();
    for (const OrderTrouble& trouble : shelf.Troubles(list)) {
        const Mod* const first = shelf.Find(trouble.first);
        const Mod* const then = shelf.Find(trouble.then);
        if (first != nullptr && then != nullptr && !m_modHeld)
            m_modTroubles.emplace_back(first->name, then->name);
    }
    m_modLeaving = -1;
    NoteState();
}

void App::OpenMods(bool enhanced)
{
    m_message.clear();
    m_notice.clear();
    m_modsEnhanced = m_ready[enhanced ? 1 : 0] ? enhanced : !enhanced;
    m_page = Page::Mods;
    if (m_worker.Running())
        return;
    m_modFacts = m_launcher->Facts(GameOf(m_modsEnhanced));
    NoteMods();
}

void App::ChangeMods(const ModList& list)
{
    m_message.clear();
    m_notice.clear();
    if (const Result result = m_launcher->Mods().SetList(m_modsEnhanced, list); !result.Good())
        m_message = result.message;
    NoteMods();
}

void App::AddMods(const std::vector<std::string>& paths)
{
    // A list of mods instead of a mod.
    for (const std::string& path : paths) {
        std::string text;
        std::error_code ec;
        SharedList list;
        if (!(EndsWithNoCase(path, ".txt") || EndsWithNoCase(path, ".json")) || stdfs::file_size(FromUtf8(path), ec) > 1000000 || ec || !ReadWholeFile(FromUtf8(path), text) || !ReadShared(text, list))
            continue;
        m_page = Page::Mods;
        m_message.clear();
        m_notice.clear();
        if (list.mods.empty())
            m_message = "There is no mod in this list.";
        else if (!m_ready[list.enhanced ? 1 : 0])
            m_message = std::string("This list is for ") + (list.enhanced ? "the Enhanced Edition" : "the original game") + ". Add that game on the first page, then load the list again.";
        else
            m_modShared = list;
        return;
    }
    m_modWaiting = paths;
    m_modAsking = false;
    if (m_page != Page::Mods)
        m_page = Page::Mods;
    m_message.clear();
    m_notice.clear();
    // Before the first one the player reads what mods are.
    if (!m_launcher->Mods().All().empty())
        ReadMods();
}

void App::ReadMods()
{
    if (m_worker.Running() || m_modWaiting.empty())
        return;
    std::vector<std::string> paths;
    paths.swap(m_modWaiting);
    auto added = std::make_shared<std::vector<std::string>>();
    m_modReading = true;
    m_worker.Start(
        [this, paths, added, enhanced = m_modsEnhanced, facts = m_modFacts](Job& job) {
            Result all;
            ModShelf& shelf = m_launcher->Mods();
            for (const std::string& path : paths) {
                std::vector<std::string> ids;
                Result result = ReadGitHub(path) ? m_launcher->AddModFrom(path, job, ids) : shelf.Add(FromUtf8(path), {}, {}, m_launcher->ModLister(), job, ids);
                for (const std::string& id : ids) {
                    added->push_back(id);
                    if (result.Good())
                        result = shelf.Enlist(id, enhanced, facts);
                }
                if (result.code == Code::Stopped)
                    return result;
                // The others may be fine.
                if (!result.Good())
                    all = { result.code, all.Good() ? result.message : all.message + "\n" + result.message };
            }
            return all;
        },
        [this, added](const Result& result) {
            m_modReading = false;
            NoteMods();
            if (!result.Good() && result.code != Code::Stopped)
                m_message = result.message;
            if (!result.Good() || added->empty())
                return;
            std::vector<std::string> names;
            for (const std::string& id : *added) {
                if (const Mod* const mod = m_launcher->Mods().Find(id))
                    names.push_back(mod->name);
            }
            // One with something to choose shows its choices at once.
            for (const ModRow& row : m_modRows) {
                if (added->size() == 1 && row.mod.id == added->front() && row.offered > 1 && row.listed.choices.empty()) {
                    m_modShown = row.mod.id;
                    m_modFilter.clear();
                    m_page = Page::ModConfig;
                    return;
                }
            }
            m_notice = Together(names) + (names.size() == 1 ? " is in the list." : " are in the list.");
            // What was new is here now.
            if (m_modNewer) {
                std::vector<NewerMod>& newer = m_modNewer->newer;
                newer.erase(std::remove_if(newer.begin(), newer.end(), [&](const NewerMod& one) { return std::find(added->begin(), added->end(), one.id) != added->end(); }), newer.end());
                if (newer.empty())
                    m_modNewer.reset();
            }
        });
}

void App::BrowseMods(bool folder)
{
    const auto then = [this](const std::string& picked) { m_dropped.push_back(picked); };
    if (folder) {
        Browse(then);
        return;
    }
    m_picked = then;
    static constexpr SDL_DialogFileFilter kFilters[] = { { "Mods and lists", "zip;iemod;tp2;txt" }, { "All files", "*" } };
    auto* share = new std::shared_ptr<Inbox>(m_inbox);
    SDL_ShowOpenFileDialog(
        [](void* data, const char* const* files, int) {
            const std::unique_ptr<std::shared_ptr<Inbox>> inbox(static_cast<std::shared_ptr<Inbox>*>(data));
            const std::lock_guard<std::mutex> guard((*inbox)->mutex);
            if (files == nullptr)
                (*inbox)->answers.emplace_back(std::string(), false);
            for (; files != nullptr && *files != nullptr; ++files)
                (*inbox)->answers.emplace_back(*files, true);
        },
        share, m_window, kFilters, static_cast<int>(std::size(kFilters)), nullptr, true);
}

void App::SaveModList()
{
    m_picked = [this](const std::string& picked) {
        std::string file = picked;
        if (!EndsWithNoCase(file, ".txt") && !EndsWithNoCase(file, ".json"))
            file += ".txt";
        m_message.clear();
        m_notice.clear();
        if (WriteFileSafely(FromUtf8(file), WriteShared(m_launcher->Mods(), m_modsEnhanced)))
            m_notice = "The list is in " + file + ". It names the mods, your choices and your answers to their installers.";
        else
            m_message = "Can't write " + file + ".";
    };
    static constexpr SDL_DialogFileFilter kFilters[] = { { "Text", "txt" } };
    auto* share = new std::shared_ptr<Inbox>(m_inbox);
    SDL_ShowSaveFileDialog(
        [](void* data, const char* const* files, int) {
            const std::unique_ptr<std::shared_ptr<Inbox>> inbox(static_cast<std::shared_ptr<Inbox>*>(data));
            const std::lock_guard<std::mutex> guard((*inbox)->mutex);
            if (files == nullptr)
                (*inbox)->answers.emplace_back(std::string(), false);
            else if (files[0] != nullptr)
                (*inbox)->answers.emplace_back(files[0], true);
        },
        share, m_window, kFilters, static_cast<int>(std::size(kFilters)), "Icewind Dale II mods.txt");
}

void App::UseModList()
{
    if (m_worker.Running() || !m_modShared)
        return;
    const SharedList list = *m_modShared;
    m_modShared.reset();
    m_modSharedReport = SharedReport();
    OpenMods(list.enhanced);
    m_modReading = true;
    auto report = std::make_shared<SharedReport>();
    m_worker.Start([this, list, report](Job& job) { return m_launcher->LoadModList(list, job, *report); },
        [this, report](const Result& result) {
            m_modReading = false;
            NoteMods();
            m_modSharedReport = *report;
            if (result.code == Code::Stopped)
                m_notice = "Stopped. Your list is as it was.";
            else if (!result.Good())
                m_message = result.message;
            else
                m_notice = "The list is loaded.";
        });
}

void App::LookForNewerMods()
{
    m_message.clear();
    m_notice.clear();
    m_modNewer.reset();
    m_modReading = true;
    auto report = std::make_shared<NewerReport>();
    m_worker.Start([this, report](Job& job) { return m_launcher->LookForNewerMods(job, *report); },
        [this, report](const Result& result) {
            m_modReading = false;
            if (result.Good())
                m_modNewer = *report;
            else if (result.code != Code::Stopped)
                m_message = result.message;
        });
}

void App::ApplyMods()
{
    const Game game = GameOf(m_modsEnhanced);
    m_message.clear();
    m_notice.clear();
    m_modReport = ApplyReport();
    m_modResult = Result();
    m_modPast = false;
    m_page = Page::ModBuild;
    m_showSince = -1;
    if (m_modPlan.mods == 0) {
        auto saves = std::make_shared<stdfs::path>();
        m_worker.Start([this, game, saves](Job& job) { return m_launcher->RemoveModded(game, job, *saves); },
            [this, saves](const Result& result) {
                m_page = Page::Mods;
                NoteMods();
                if (!result.Good())
                    m_message = result.message;
                else
                    m_notice = "The game with mods is removed." + (saves->empty() ? std::string() : " Its saved games are in " + ToUtf8(*saves) + ".");
            });
        return;
    }
    auto report = std::make_shared<ApplyReport>();
    m_asking = std::make_shared<Asking>();
    m_worker.Start(
        [this, game, report, saves = m_bringSaves && m_modPlan.first, asking = m_asking](Job& job) {
            ApplyRequest request;
            request.game = game;
            request.bringSaves = saves;
            request.ask = [asking](const ModQuestion* question) {
                const std::lock_guard<std::mutex> guard(asking->mutex);
                std::optional<std::string> answer;
                if (question != nullptr)
                    answer.swap(asking->answer);
                if (question == nullptr || answer)
                    asking->question.reset();
                else
                    asking->question = *question;
                return answer;
            };
            return m_launcher->ApplyMods(request, job, *report);
        },
        [this, report](const Result& result) {
            NoteMods();
            CallPlayer();
            m_modReport = *report;
            m_modResult = result;
            m_page = result.Good() || !report->failed.empty() ? Page::ModResults : Page::Mods;
            if (m_page == Page::Mods)
                (result.code == Code::Stopped ? m_notice : m_message) = result.code == Code::Stopped ? "Stopped. Your game is as it was." : result.message;
        });
}

void App::NoteQuestion()
{
    if (!m_asking)
        return;
    if (!m_worker.Running()) {
        m_asking.reset();
        m_modQuestion.reset();
        return;
    }
    const std::lock_guard<std::mutex> guard(m_asking->mutex);
    // It takes a moment until an answer is fetched.
    const bool open = m_asking->question.has_value() && !m_asking->answer;
    if (open && !m_modQuestion) {
        m_modAnswer = m_asking->question->before;
        m_modQuestionNew = 4;
        CallPlayer();
    }
    if (open)
        m_modQuestion = m_asking->question; // more of its text may have come
    else
        m_modQuestion.reset();
}

void App::DrawModQuestion()
{
    const ModQuestion& question = *m_modQuestion;
    BeginPanel("question");
    Heading("The installer asks you something");
    Small("Installing " + question.mod + (question.choiceName.empty() || question.choiceName == question.mod ? "" : ": " + question.choiceName) + ". It waits until you answer.");
    Gap(6);
    if (question.text.empty()) {
        Say("It doesn't say what it wants to know. The mod's readme may tell. An empty answer is often the usual one.");
    } else {
        // As much as fits; a longer one starts at its end, where the question is.
        const float room = ImGui::CalcTextSize(question.text.c_str(), nullptr, false, ImGui::GetContentRegionAvail().x - U(40)).y + U(30);
        const float most = U(210);
        BeginPanel("text", 0, std::min(room, most));
        Say(question.text);
        if (m_modQuestionNew > 0 && room > most)
            ImGui::SetScrollHereY(1);
        EndPanel();
    }
    Gap(6);
    const float wide = U(150);
    ImGui::SetNextItemWidth(-wide - U(10));
    if (m_modQuestionNew > 0) {
        FocusField();
        --m_modQuestionNew;
    }
    const bool entered = TextField("##answer", m_modAnswer, "Your answer");
    ImGui::SameLine(0, U(10));
    const bool pressed = Button("Answer", ImVec2(wide, ImGui::GetFrameHeight()), Kind::Green);
    if (!question.before.empty())
        Small("What you answered the last time is filled in.");
    EndPanel();
    if ((entered || pressed) && m_asking) {
        const std::lock_guard<std::mutex> guard(m_asking->mutex);
        m_asking->answer = m_modAnswer;
        m_modQuestion.reset();
    }
}

void App::DrawMods()
{
    BeginPage("Mods", nullptr, U(kFooter));
    const bool busy = m_modReading || (!m_pictures && m_worker.Running());
    if (m_ready[0] && m_ready[1]) {
        const float gap = U(12);
        const float wide = std::floor((ImGui::GetContentRegionAvail().x - gap) / 2);
        const auto words = [&](size_t game) { return m_modCount[game] == 0 ? "No mods" : Count(m_modCount[game], "mod"); };
        ImGui::BeginDisabled(busy);
        for (const bool enhanced : { false, true }) {
            if (enhanced)
                ImGui::SameLine(0, gap);
            if (Choice(enhanced ? "enhanced" : "original", enhanced ? "Enhanced Edition" : "The original game", "", words(enhanced ? 1 : 0), kDim, enhanced == m_modsEnhanced, true, wide) && enhanced != m_modsEnhanced) {
                OpenMods(enhanced);
                break;
            }
        }
        ImGui::EndDisabled();
        Gap(4);
    }
    // News stands at the top, and the links that bring it at the bottom.
    const std::string news = m_message + "\n" + m_notice + "\n" + (m_modShared ? "s" : "") + (m_modNewer ? "n" : "") + (m_modSharedReport.missing.empty() ? "" : "m") + (m_modWaiting.empty() ? "" : "w");
    if (news.size() > m_modNews.size())
        ImGui::SetScrollY(0);
    m_modNews = news;
    if (!m_message.empty()) {
        BeginPanel("trouble");
        Say(m_message, kBad);
        EndPanel();
    } else if (!m_notice.empty()) {
        Say(m_notice, kGood);
    }

    if (m_modRows.empty() && !m_modReading)
        Banner(m_modsEnhanced ? "enhanced" : "original", U(130));
    if (!m_modWaiting.empty() && !busy) {
        BeginPanel("first");
        Heading("Before your first mod");
        Gap(2);
        Say("Mods are programs made by other people. They can do anything on this computer. Only add mods you trust.");
        Gap(6);
        FocusIfNew();
        if (Button("Add it", WideButton(), Kind::Green))
            ReadMods();
        ImGui::SameLine();
        if (Button("Cancel", WideButton()))
            m_modWaiting.clear();
        EndPanel();
    }

    if (!busy) {
        DrawModShared();
        DrawModNewer();
    }

    if (!m_modTroubles.empty()) {
        BeginPanel("order");
        const float wide = U(170);
        ImGui::BeginGroup();
        if (m_modTroubles.size() == 1)
            Gap(1);
        ImGui::PushTextWrapPos(ImGui::GetContentRegionAvail().x - wide - U(16));
        for (size_t i = 0; i < std::min<size_t>(3, m_modTroubles.size()); ++i) {
            ImGui::PushStyleColor(ImGuiCol_Text, kGold);
            ImGui::TextUnformatted((m_modTroubles[i].first + " should come before " + m_modTroubles[i].second + ".").c_str());
            ImGui::PopStyleColor();
        }
        ImGui::PopTextWrapPos();
        ImGui::EndGroup();
        ImGui::SameLine();
        AlignRight(wide);
        ImGui::BeginDisabled(busy);
        if (Button("Put in order", ImVec2(wide, U(36)))) {
            ModList list = m_launcher->Mods().List(m_modsEnhanced);
            const std::vector<std::string> circle = m_launcher->Mods().Sort(list);
            ChangeMods(list);
            if (!circle.empty()) {
                std::vector<std::string> names;
                for (const std::string& id : circle)
                    names.push_back(m_launcher->Mods().Find(id)->name);
                m_message = Together(names) + " each want to come before the other. Put them in the order that you like.";
            }
        }
        ImGui::EndDisabled();
        EndPanel();
    }

    DrawModAdd();
    ImGui::BeginDisabled(busy);
    if (m_modRows.size() > 1)
        Small("They are installed from top to bottom. Where two mods change the same thing, the lower one wins.");
    ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing, ImVec2(ImGui::GetStyle().ItemSpacing.x, U(6)));
    // A row may go or move while it is drawn, so the next frame has the rest.
    const size_t rows = m_modRows.size();
    const bool held = m_modHeld;
    m_modHeld = false;
    for (size_t i = 0; i < rows && i < m_modRows.size(); ++i)
        DrawModRow(i);
    if (held && !m_modHeld)
        NoteMods();
    ImGui::PopStyleVar();
    ImGui::EndDisabled();
    DrawModOthers();

    StartFooter(U(350));
    const ImVec2 back = ImGui::GetCursorPos();
    const float room = back.x - U(16);
    std::string status;
    if (m_modPlan.damaged)
        status = "Files of the game with mods are damaged. Apply builds it again.";
    else if (m_modPlan.baseIsNew)
        status = "The game is newer than the one your mods are in. Apply builds it again.";
    else if (m_modPlan.needed)
        status = m_modPlan.first ? "Apply builds the game with these mods." : "The list has changed. Apply brings it into the game.";
    else if (m_modPlan.mods > 0)
        status = "Play starts the game with these mods.";
    else if (!m_modRows.empty())
        status = "Press Config and choose what a mod should do.";
    const bool past = m_modCount[m_modsEnhanced ? 1 : 0] > 0;
    ImGui::PushFont(nullptr, 17.0f);
    const float line = ImGui::GetTextLineHeight();
    ImGui::SetCursorPos(ImVec2(0, back.y + (U(44) - line) / 2 - (past ? U(12) : 0)));
    ImGui::TextUnformatted(Cut(status, room).c_str());
    if (past) {
        ImGui::SetCursorPos(ImVec2(0, back.y + (U(44) - line) / 2 + U(12)));
        if (Link("How the last Apply went")) {
            m_modReport = ApplyReport();
            m_modReport.mods = m_launcher->ModResults(GameOf(m_modsEnhanced));
            m_modResult = Result();
            m_modPast = true;
            m_page = Page::ModResults;
        }
    }
    ImGui::PopFont();
    ImGui::SetCursorPos(back);
    if (m_modWaiting.empty())
        FocusIfNew();
    if (Button("Back", WideButton())) {
        m_modWaiting.clear();
        if (busy)
            m_worker.Finish();
        m_modReading = false;
        m_notice.clear();
        m_message.clear();
        GoHome();
    }
    ImGui::SameLine();
    ImGui::BeginDisabled(busy || !m_modPlan.needed);
    if (Button("Apply", WideButton(), Kind::Green)) {
        m_message.clear();
        m_notice.clear();
        m_page = Page::ModApply;
    }
    ImGui::EndDisabled();
}

void App::DrawModRow(size_t index)
{
    // A copy: what is pressed changes the list.
    const ModRow row = m_modRows[index];
    const auto list = [this] { return m_launcher->Mods().List(m_modsEnhanced); };
    const float width = ImGui::GetContentRegionAvail().x;
    const float high = U(66);
    const ImVec2 a = ImGui::GetCursorScreenPos();
    const ImVec2 b(a.x + width, a.y + high);
    ImGui::PushID(row.mod.id.c_str());

    if (m_modLeaving == static_cast<int>(index)) {
        Plate(a, b, false);
        const float buttons = U(120) * 2 + U(10) + U(16);
        Line(ImVec2(a.x + U(18), a.y + U(10)), "Remove " + row.mod.name + "?", kText, width - buttons - U(36));
        Line(ImVec2(a.x + U(18), a.y + U(36)), "What you chose for it is forgotten. The game changes with the next Apply.", kDim, width - buttons - U(36), true);
        ImGui::SetCursorScreenPos(ImVec2(b.x - buttons, a.y + (high - U(38)) / 2));
        if (Button("Remove", ImVec2(U(120), U(38)))) {
            const Result result = m_launcher->Mods().Remove(row.mod.id, m_modsEnhanced);
            m_notice.clear();
            m_message = result.message;
            NoteMods();
        }
        ImGui::SameLine(0, U(10));
        if (Button("Keep", ImVec2(U(120), U(38))))
            m_modLeaving = -1;
        ImGui::PopID();
        ImGui::SetCursorScreenPos(a);
        ImGui::Dummy(ImVec2(width, high));
        return;
    }

    // The handle, to pull it up or down.
    size_t to = index;
    ImGui::SetCursorScreenPos(a);
    const bool alone = m_modRows.size() < 2;
    const bool enabled = (ImGui::GetItemFlags() & ImGuiItemFlags_Disabled) == 0;
    ImGui::InvisibleButton("handle", ImVec2(U(34), high));
    const bool held = ImGui::IsItemActive() && !alone;
    const bool over = ImGui::IsItemHovered() && !alone;
    if (held || over)
        ImGui::SetMouseCursor(ImGuiMouseCursor_ResizeNS);
    m_modHeld = m_modHeld || held;
    if (held) {
        const float mouse = ImGui::GetMousePos().y;
        if (mouse < a.y && index > 0)
            to = index - 1;
        else if (mouse > b.y && index + 1 < m_modRows.size())
            to = index + 1;
        // The list follows when the mouse is at its edge.
        const float top = ImGui::GetWindowPos().y;
        const float bottom = top + ImGui::GetWindowHeight();
        const float speed = U(420) * ImGui::GetIO().DeltaTime;
        if (mouse < top + U(24))
            ImGui::SetScrollY(std::max(0.0f, ImGui::GetScrollY() - speed));
        else if (mouse > bottom - U(24))
            ImGui::SetScrollY(std::min(ImGui::GetScrollMaxY(), ImGui::GetScrollY() + speed));
    }
    Plate(a, b, held);
    ImDrawList* const draw = ImGui::GetWindowDrawList();
    if (!alone) {
        const ImU32 dots = held || over ? ImGui::GetColorU32(kGold) : IM_COL32(120, 114, 90, 255);
        for (int y = 0; y < 3; ++y) {
            for (int x = 0; x < 2; ++x)
                draw->AddCircleFilled(ImVec2(a.x + U(14) + U(7) * static_cast<float>(x), a.y + high / 2 + U(7) * static_cast<float>(y - 1)), U(1.8f), dots, 10);
        }
    }

    const float box = ImGui::GetFrameHeight();
    ImGui::SetCursorScreenPos(ImVec2(a.x + U(34), a.y + (high - box) / 2));
    bool on = row.listed.on;
    if (ImGui::Checkbox("##on", &on)) {
        ModList changed = list();
        changed[index].on = on;
        ChangeMods(changed);
    }

    const float icon = U(34);
    const float config = U(104);
    const float buttons = icon * 3 + config + U(6) + U(10) * 3;
    const float left = a.x + U(34) + box + U(14);
    const float room = b.x - left - buttons - U(12);
    const bool lit = row.listed.on && enabled;
    float x = left;
    const float version = row.mod.version.empty() ? 0 : std::min(SmallWidth(row.mod.version), room * 0.3f);
    const float word = row.word.empty() ? 0 : SmallWidth(row.word) + U(22);
    const std::string name = Cut(row.mod.name, room - version - word - U(12));
    Line(ImVec2(x, a.y + U(9)), name, lit ? kText : kDim, room);
    x += ImGui::CalcTextSize(name.c_str(), name.c_str() + name.size()).x + U(10);
    if (version > 0) {
        Line(ImVec2(x, a.y + U(12)), row.mod.version, kDim, version + 1, true);
        x += version + U(12);
    }
    if (word > 0) {
        const ImVec2 from(x, a.y + U(10));
        const ImVec2 end(x + word - U(6), from.y + U(21));
        draw->AddRect(from, end, ImGui::GetColorU32(kGold), 0, std::max(1.0f, std::floor(U(1))));
        Line(ImVec2(x + U(8), from.y + U(1)), row.word, kGold, word, true);
    }

    std::string line;
    ImVec4 color = kDim;
    std::vector<std::string> names;
    const Fit* clash = nullptr;
    size_t clashes = 0;
    std::string clashing;
    for (size_t i = 0; i < row.mod.choices.size(); ++i) {
        if (!row.listed.Has(row.mod.choices[i].number))
            continue;
        names.push_back(row.mod.choices[i].name);
        if (row.fits[i].kind == Fit::Kind::Yes)
            continue;
        ++clashes;
        if (clash == nullptr) {
            clash = &row.fits[i];
            clashing = names.back();
        }
    }
    if (!row.listed.on) {
        line = "Switched off";
    } else if (row.offered == 0) {
        line = "It has nothing for this game. It is made for another one.";
        color = kBad;
    } else if (names.empty()) {
        line = "Nothing is chosen yet. Press Config.";
        color = kGold;
    } else if (clash != nullptr) {
        line = Quoted(clashing) + ": " + Why(*clash, m_modRows) + (clashes > 1 ? " And " + std::to_string(clashes - 1) + " more, see Config." : std::string());
        color = kGold;
    } else if (row.offered == 1) {
        line = ShownLine(!row.mod.about.empty() ? row.mod.about : !row.mod.author.empty() ? "By " + row.mod.author
                                                                                          : names.front());
    } else {
        line = std::to_string(names.size()) + " of " + std::to_string(row.offered) + ": ";
        for (size_t i = 0; i < names.size(); ++i)
            line += (i == 0 ? "" : ", ") + names[i];
    }
    Line(ImVec2(left, a.y + U(36)), line, color, room, true);

    ImGui::SetCursorScreenPos(ImVec2(b.x - buttons, a.y + (high - icon) / 2));
    ImGui::BeginDisabled(index == 0);
    if (IconButton("up", Icon::Up, icon))
        to = index - 1;
    ImGui::EndDisabled();
    ImGui::SameLine(0, U(6));
    ImGui::BeginDisabled(index + 1 >= m_modRows.size());
    if (IconButton("down", Icon::Down, icon))
        to = index + 1;
    ImGui::EndDisabled();
    ImGui::SameLine(0, U(10));
    if (Button("Config", ImVec2(config, icon))) {
        m_modShown = row.mod.id;
        m_modFilter.clear();
        m_message.clear();
        m_notice.clear();
        m_page = Page::ModConfig;
    }
    ImGui::SameLine(0, U(10));
    if (IconButton("remove", Icon::Cross, icon))
        m_modLeaving = static_cast<int>(index);
    ImGui::PopID();
    ImGui::SetCursorScreenPos(a);
    ImGui::Dummy(ImVec2(width, high));
    if (to != index) {
        ModList changed = list();
        std::swap(changed[index], changed[to]);
        ChangeMods(changed);
    }
}

// The place to drop a mod on.
void App::DrawModAdd()
{
    if (m_modReading) {
        BeginPanel("reading");
        const Progress now = NowDoing();
        Say((now.doing.empty() ? "One moment" : now.doing) + "...");
        Bar(now.total == 0 ? -1.0f : static_cast<float>(static_cast<double>(now.done) / static_cast<double>(now.total)), U(20));
        Gap(2);
        if (Button("Stop"))
            m_worker.Stop();
        EndPanel();
        return;
    }
    if (!m_modWaiting.empty())
        return;
    const bool empty = m_modRows.empty();
    if (empty) {
        Say("Mods made for Icewind Dale II change its rules, add people and places, or repair what the makers left.");
        Small("The game without mods stays as it is, so you can always go back to it.");
        Gap(6);
    }
    const float width = ImGui::GetContentRegionAvail().x;
    const float high = U((empty ? 170.0f : 66.0f) + (m_modAsking ? 50.0f : 0.0f));
    const ImVec2 a = ImGui::GetCursorScreenPos();
    const ImVec2 b(a.x + width, a.y + high);
    ImGui::GetWindowDrawList()->AddRectFilled(a, b, IM_COL32(12, 13, 11, 110));
    Dashed(a, b, IM_COL32(128, 120, 92, 255));
    const float file = U(118);
    const float buttons = file * 3 + U(20);
    const char* const title = empty ? "Drop a mod here" : "Drop another mod here";
    const char* const line = "A .zip, an .iemod or its unpacked folder";
    ImVec2 at;
    if (empty) {
        Line(ImVec2(a.x + (width - ImGui::CalcTextSize(title).x) / 2, a.y + U(28)), title, kGold, width);
        Line(ImVec2(a.x + (width - SmallWidth(line)) / 2, a.y + U(56)), line, kDim, width, true);
        at = ImVec2(a.x + (width - buttons) / 2, a.y + U(102));
    } else {
        Line(ImVec2(a.x + U(20), a.y + U(10)), title, kGold, width - buttons - U(50));
        Line(ImVec2(a.x + U(20), a.y + U(36)), line, kDim, width - buttons - U(50), true);
        at = ImVec2(b.x - buttons - U(18), a.y + U(14));
    }
    ImGui::SetCursorScreenPos(at);
    if (Button("File...", ImVec2(file, U(38))))
        BrowseMods(false);
    ImGui::SameLine(0, U(10));
    if (Button("Folder...", ImVec2(file, U(38))))
        BrowseMods(true);
    ImGui::SameLine(0, U(10));
    if (Button("GitHub...", ImVec2(file, U(38)))) {
        m_modAsking = !m_modAsking;
        m_modAddress.clear();
        // Most have it copied already.
        if (char* const copied = m_modAsking ? SDL_GetClipboardText() : nullptr) {
            if (ReadGitHub(copied))
                m_modAddress = copied;
            SDL_free(copied);
        }
        m_modAskNew = m_modAsking;
    }
    if (m_modAsking) {
        const float get = U(118);
        ImGui::SetCursorScreenPos(ImVec2(a.x + U(20), b.y - U(50)));
        ImGui::SetNextItemWidth(width - get - U(48));
        if (m_modAskNew)
            FocusField();
        m_modAskNew = false;
        const bool entered = TextField("##address", m_modAddress, "The address of the mod's page: github.com/...");
        ImGui::SameLine(0, U(10));
        ImGui::BeginDisabled(m_modAddress.empty());
        if (Button("Get it", ImVec2(get, ImGui::GetFrameHeight()), Kind::Green) || (entered && !m_modAddress.empty())) {
            if (ReadGitHub(m_modAddress)) {
                m_modAsking = false;
                AddMods({ m_modAddress });
            } else {
                m_notice.clear();
                m_message = "This isn't the address of a page on GitHub. Download the mod in your browser and drop it here.";
            }
        }
        ImGui::EndDisabled();
    }
    ImGui::SetCursorScreenPos(a);
    ImGui::Dummy(ImVec2(width, high));
}

void App::DrawModShared()
{
    if (m_modShared) {
        BeginPanel("shared");
        Heading("A list of mods");
        std::vector<std::string> names;
        for (const SharedMod& mod : m_modShared->mods)
            names.push_back(mod.name);
        Say(std::string("For ") + (m_modShared->enhanced ? "the Enhanced Edition" : "the original game") + ": " + Together(names) + ".");
        const size_t had = m_pictures || m_modShared->enhanced == m_modsEnhanced ? m_modRows.size() : m_launcher->Mods().List(m_modShared->enhanced).size();
        Small((had > 0 ? "It takes the place of your own list there. " : "") + std::string("Mods that aren't here yet are fetched from their pages on GitHub. The game changes only when you press Apply."));
        Small("Mods are programs made by other people. They can do anything on this computer. Only add mods you trust.", kGold);
        Gap(4);
        if (Button("Use this list", WideButton(), Kind::Green))
            UseModList();
        ImGui::SameLine();
        if (Button("Cancel", WideButton()))
            m_modShared.reset();
        EndPanel();
    }
    const SharedReport& report = m_modSharedReport;
    if (report.missing.empty() && report.others.empty())
        return;
    BeginPanel("missing");
    if (!report.missing.empty()) {
        Say(report.missing.size() == 1 ? "One mod of the list couldn't be fetched." : std::to_string(report.missing.size()) + " mods of the list couldn't be fetched.", kGold);
        Small(report.missing.size() == 1 ? "Find it yourself and add it here. Then load the list again: it brings the choices for it." : "Find them yourself and add them here. Then load the list again: it brings the choices for them.");
        for (size_t i = 0; i < report.missing.size(); ++i) {
            const SharedMod& mod = report.missing[i];
            ImGui::PushID(static_cast<int>(i));
            Small(mod.name + (mod.version.empty() ? "" : "  " + mod.version), kText);
            if (!mod.address.empty()) {
                ImGui::SameLine(0, U(14));
                if (Link("Open its page"))
                    OpenLink(mod.address);
            }
            ImGui::PopID();
        }
    }
    for (const std::string& other : report.others)
        Small(other, kText);
    if (Link("Close"))
        m_modSharedReport = SharedReport();
    EndPanel();
}

void App::DrawModNewer()
{
    if (!m_modNewer)
        return;
    // Copies: pressing a button changes them.
    const std::vector<NewerMod> newer = m_modNewer->newer;
    const std::vector<std::string> unknown = m_modNewer->unknown;
    BeginPanel("newer");
    const std::vector<NewerMod> unsure = m_modNewer->unsure;
    if (m_modNewer->asked == 0)
        Say("None of your mods names a page on GitHub.");
    else if (newer.empty() && unsure.size() < m_modNewer->asked)
        Say(unsure.empty() && unknown.empty() ? "Your mods are the newest there are." : "Nothing new.", kGood);
    for (size_t i = 0; i < newer.size(); ++i) {
        ImGui::PushID(static_cast<int>(i));
        const float wide = U(110);
        const ImVec2 at = ImGui::GetCursorScreenPos();
        const float room = ImGui::GetContentRegionAvail().x;
        const float high = U(34);
        DrawMarkAt(ImVec2(at.x + U(11), at.y + high / 2), U(9), Mark::New);
        Line(ImVec2(at.x + U(32), at.y + (high - ImGui::GetTextLineHeight()) / 2), newer[i].name + ": " + newer[i].release + " is ready", kText, room - wide - U(50));
        ImGui::SetCursorScreenPos(ImVec2(at.x + room - wide, at.y));
        if (Button("Get it", ImVec2(wide, high), Kind::Green))
            AddMods({ newer[i].address });
        ImGui::PopID();
    }
    if (!newer.empty())
        Small("Your choices stay. The game changes with the next Apply.");
    if (!unsure.empty()) {
        Small("Can't tell for these. Look at their pages:");
        for (size_t i = 0; i < unsure.size(); ++i) {
            ImGui::PushID(static_cast<int>(1000 + i));
            if (Link(unsure[i].name.c_str()))
                OpenLink(unsure[i].address);
            ImGui::PopID();
        }
    }
    if (!unknown.empty() && m_modNewer && m_modNewer->asked > 0)
        Small("Not looked up, because they name no page on GitHub: " + Together(unknown) + ".");
    if (Link("Close"))
        m_modNewer.reset();
    EndPanel();
}

void App::DrawModOthers()
{
    if (!m_modOthers.empty() && !m_modReading) {
        Small("Here already, but not in this list:");
        for (const auto& [id, name] : m_modOthers) {
            ImGui::PushID(id.c_str());
            Small(name, kText);
            ImGui::SameLine(0, U(12));
            if (Link("Add it")) {
                const Result result = m_launcher->Mods().Enlist(id, m_modsEnhanced, m_modFacts);
                m_notice.clear();
                m_message = result.message;
                ImGui::PopID();
                NoteMods();
                break;
            }
            ImGui::PopID();
        }
    }
    if (m_modReading || !m_modWaiting.empty())
        return;
    Gap(2);
    if (!m_modRows.empty()) {
        if (Link("Look for new versions"))
            LookForNewerMods();
        ImGui::SameLine(0, U(24));
        if (Link("Save this list..."))
            SaveModList();
        ImGui::SameLine(0, U(24));
    }
    if (Link("Load a list..."))
        BrowseMods(false);
}

void App::DrawModConfig()
{
    const auto found = std::find_if(m_modRows.begin(), m_modRows.end(), [this](const ModRow& row) { return row.mod.id == m_modShown; });
    if (found == m_modRows.end()) {
        m_page = Page::Mods;
        return;
    }
    ModRow& row = *found;
    const Mod& mod = row.mod;
    const std::string corner = Cut(mod.version, U(180));
    BeginPage(CutTitle(mod.name, ImGui::GetContentRegionAvail().x - SmallWidth(corner) - U(130)).c_str(), corner.empty() ? nullptr : corner.c_str(), U(kFooter));
    const bool busy = m_modReading || (!m_pictures && m_worker.Running());
    if (!m_message.empty())
        Say(m_message, kBad);
    if (!mod.author.empty())
        Small("By " + mod.author);
    if (!mod.about.empty())
        Small(mod.about.size() > 700 ? mod.about.substr(0, mod.about.rfind(' ', 700)) + "..." : mod.about, kText);
    bool any = false;
    const auto link = [&](const char* label, const std::string& to) {
        if (to.empty())
            return;
        if (any)
            ImGui::SameLine(0, U(20));
        any = true;
        if (Link(label))
            OpenLink(to);
    };
    if (IsAddress(mod.readme)) {
        link("Readme", mod.readme);
    } else if (IsReading(mod.readme)) {
        any = true;
        if (Link("Readme"))
            OpenFolder(ToUtf8(m_launcher->Mods().Files(mod.id) / FromUtf8(mod.readme)));
    }
    if (IsAddress(mod.page))
        link("Its page", mod.page);
    if (IsAddress(mod.forum))
        link("Forum", mod.forum);
    if (mod.changesProgram)
        Small("It also changes iwd2.exe, the old program. iwd2r doesn't use that file, so this part has no effect here. The rest works.", kGold);
    Gap(2);

    // Languages, and a field to find something in a long list.
    const bool long_ = row.offered > 20;
    if (mod.languages.size() > 1 || long_) {
        ImGui::BeginDisabled(busy);
        if (mod.languages.size() > 1) {
            std::vector<std::string> names;
            for (const ModLanguage& language : mod.languages)
                names.push_back(language.name);
            int chosen = mod.language;
            ImGui::AlignTextToFramePadding();
            ImGui::TextUnformatted("Language");
            ImGui::SameLine();
            ImGui::SetNextItemWidth(U(240));
            if (Combo("##language", names, chosen) && chosen != mod.language) {
                m_modReading = true;
                m_worker.Start([this, id = mod.id, chosen](Job& job) { return m_launcher->Mods().SetLanguage(id, chosen, m_launcher->ModLister(), job); },
                    [this](const Result& result) {
                        m_modReading = false;
                        NoteMods();
                        m_message = result.message;
                    });
            }
            if (long_)
                ImGui::SameLine(0, U(24));
        }
        if (long_) {
            ImGui::SetNextItemWidth(-1);
            TextField("##find", m_modFilter, "Find in the list");
        }
        ImGui::EndDisabled();
    }
    Gap(2);
    if (m_modReading) {
        Say("Reading its choices...");
        Bar(-1, U(20));
    } else if (row.offered == 0) {
        BeginPanel("nothing");
        Say(mod.choices.empty() ? "It offers nothing to install." : "Everything in it is made for other games. It can't be used here.", kBad);
        EndPanel();
    } else {
        DrawModChoices(row);
    }
    const size_t hidden = mod.choices.size() - row.offered;
    if (hidden > 0 && row.offered > 0) {
        Gap(4);
        Small("Not shown: " + Count(hidden, "choice") + " for other games.");
    }

    StartFooter(U(170));
    const ImVec2 back = ImGui::GetCursorPos();
    ImGui::SetCursorPos(ImVec2(0, back.y + (U(44) - ImGui::GetTextLineHeight()) / 2));
    ImGui::TextUnformatted(row.listed.choices.empty() ? "Nothing is chosen." : (std::to_string(row.listed.choices.size()) + " chosen.").c_str());
    ImGui::SetCursorPos(back);
    ImGui::BeginDisabled(busy);
    FocusIfNew();
    if (Button("Done", WideButton(), Kind::Green)) {
        m_message.clear();
        m_page = Page::Mods;
    }
    ImGui::EndDisabled();
}

// The choices as WeiDU lists them: under their headings, those that exclude
// each other as one question.
void App::DrawModChoices(ModRow& row)
{
    const std::vector<ModChoice>& choices = row.mod.choices;
    const auto shown = [&](size_t i) { return row.fits[i].kind != Fit::Kind::OtherGame; };
    int changed = -1;
    bool to = false;
    int forget = -1; // the answers to its installer
    const auto draw = [&](size_t i, bool one) {
        const ModChoice& choice = choices[i];
        const bool on = row.listed.Has(choice.number);
        // What can't be installed can still be put away.
        const bool usable = on || row.fits[i].kind == Fit::Kind::Yes;
        ImGui::PushID(choice.number);
        ImGui::BeginDisabled(!usable);
        bool now = on;
        if (one ? ImGui::RadioButton("##one", on) : ImGui::Checkbox("##on", &now)) {
            changed = choice.number;
            to = one || now;
        }
        ImGui::EndDisabled();
        ImGui::SameLine();
        ImGui::BeginGroup();
        Small(choice.name, usable ? kText : kDim);
        if (ImGui::IsItemClicked() && usable) {
            changed = choice.number;
            to = one || !on;
        }
        if (row.fits[i].kind != Fit::Kind::Yes)
            Small(Why(row.fits[i], m_modRows), on ? kGold : kDim);
        if (const auto given = row.listed.answers.find(choice.number); on && given != row.listed.answers.end() && !given->second.empty()) {
            std::vector<std::string> answers;
            for (const ModAnswer& answer : given->second)
                answers.push_back(answer.answer.empty() ? "nothing" : Quoted(answer.answer));
            ImGui::PushFont(nullptr, 17.0f);
            ImGui::TextDisabled("%s", Cut("It asked, and you answered " + Together(answers) + ".", ImGui::GetContentRegionAvail().x - U(130)).c_str());
            ImGui::SameLine(0, U(12));
            if (Link("Ask me again"))
                forget = choice.number;
            ImGui::PopFont();
        }
        ImGui::EndGroup();
        ImGui::PopID();
    };

    // The headings, as they come first.
    std::vector<std::string> headings;
    for (size_t i = 0; i < choices.size(); ++i) {
        if (shown(i) && std::find(headings.begin(), headings.end(), choices[i].heading) == headings.end())
            headings.push_back(choices[i].heading);
    }
    const std::string filter = LowerAscii(m_modFilter);
    bool any = false;
    for (size_t h = 0; h < headings.size(); ++h) {
        const std::string& heading = headings[h];
        size_t count = 0;
        size_t chosen = 0;
        size_t matching = 0;
        for (size_t i = 0; i < choices.size(); ++i) {
            if (!shown(i) || choices[i].heading != heading)
                continue;
            ++count;
            chosen += row.listed.Has(choices[i].number) ? 1 : 0;
            matching += Contains(choices[i].FullName(), filter) || Contains(heading, filter) ? 1 : 0;
        }
        if (matching == 0)
            continue;
        any = true;
        ImGui::PushID(static_cast<int>(h));
        bool open = true;
        const bool folds = headings.size() > 1 && !heading.empty();
        if (folds) {
            bool* const kept = ImGui::GetStateStorage()->GetBoolRef(ImGui::GetID("open"), row.offered <= 12 || chosen > 0);
            open = *kept || !filter.empty();
            if (Fold("fold", heading, chosen > 0 ? std::to_string(chosen) + " of " + std::to_string(count) : std::to_string(count), open) && filter.empty())
                *kept = !*kept;
        } else if (!heading.empty()) {
            Small(heading, kGold);
        }
        if (open) {
            if (folds)
                ImGui::Indent(U(14));
            std::vector<std::string> asked;
            for (size_t i = 0; i < choices.size(); ++i) {
                const ModChoice& choice = choices[i];
                if (!shown(i) || choice.heading != heading || !(Contains(choice.FullName(), filter) || Contains(heading, filter)))
                    continue;
                if (choice.question.empty()) {
                    draw(i, false);
                    continue;
                }
                if (std::find(asked.begin(), asked.end(), choice.question) != asked.end())
                    continue;
                asked.push_back(choice.question);
                ImGui::PushID(static_cast<int>(i));
                Gap(2);
                Small(choice.question, kGold);
                ImGui::Indent(U(24));
                bool none = true;
                int had = -1;
                for (size_t k = i; k < choices.size(); ++k) {
                    if (choices[k].question != choice.question || choices[k].heading != heading || !shown(k))
                        continue;
                    if (row.listed.Has(choices[k].number)) {
                        none = false;
                        had = choices[k].number;
                    }
                    draw(k, true);
                }
                if (ImGui::RadioButton("##none", none) && had >= 0)
                    changed = had;
                ImGui::SameLine();
                Small("None of these", kDim);
                if (ImGui::IsItemClicked() && had >= 0)
                    changed = had;
                ImGui::Unindent(U(24));
                Gap(2);
                ImGui::PopID();
            }
            if (folds)
                ImGui::Unindent(U(14));
        }
        ImGui::PopID();
    }
    if (!any)
        Small("Nothing here is called that.");
    if (forget >= 0) {
        ModList list = m_launcher->Mods().List(m_modsEnhanced);
        for (ListedMod& listed : list) {
            if (listed.id == row.mod.id)
                listed.answers.erase(forget);
        }
        ChangeMods(list);
        return;
    }
    if (changed < 0)
        return;
    std::vector<int> now;
    const ModChoice* const pressed = row.mod.Find(changed);
    for (const ModChoice& choice : choices) {
        const bool other = pressed != nullptr && !pressed->question.empty() && choice.question == pressed->question && choice.heading == pressed->heading;
        if (choice.number == changed ? to : row.listed.Has(choice.number) && !(to && other))
            now.push_back(choice.number);
    }
    ModList list = m_launcher->Mods().List(m_modsEnhanced);
    for (ListedMod& listed : list) {
        if (listed.id == row.mod.id)
            listed.choices = now;
    }
    ChangeMods(list); // row is gone after this
}

void App::DrawModApply()
{
    const ModPlan& plan = m_modPlan;
    const bool away = plan.mods == 0;
    const std::string which = m_modsEnhanced ? "the Enhanced Edition" : "the original game";
    BeginPage("Apply", nullptr, U(kFooter));
    if (away)
        Say("No mod is switched on any more. The game with mods is removed, and Play starts " + which + " without them.");
    else
        Say(plan.first ? "This makes a second copy of " + which + " and puts " + Count(plan.mods, "mod") + " into it." : "This builds the game again, with " + Count(plan.mods, "mod") + ".");
    BeginPanel("what");
    for (const std::string& name : plan.added)
        Point(Mark::Missing, name, "New", kGold);
    for (const std::string& name : plan.changed)
        Point(Mark::New, name, "Changed", kGood);
    for (const std::string& name : plan.removed)
        Point(Mark::Off, name, "Removed", kDim);
    const size_t same = plan.mods - std::min(plan.mods, plan.added.size() + plan.changed.size());
    if (same > 0)
        Point(Mark::Done, plan.added.size() + plan.changed.size() + plan.removed.size() == 0 ? Count(same, "mod") : same == 1 ? "The other one"
                                                                                                                              : "The other " + std::to_string(same),
            plan.moved ? "In a new order" : "As before", kDim);
    EndPanel();
    if (!plan.empty.empty())
        Small("Nothing is chosen yet for " + Together(plan.empty) + ", so it is left out.", kGold);
    Gap(4);
    if (plan.first && !away) {
        ImGui::Checkbox("Bring my saved games and characters along", &m_bringSaves);
        Small("The game with mods has its own saves from then on. Those of the game without mods stay there too.");
        Gap(4);
    }
    if (!plan.removed.empty()) {
        BeginPanel("saves");
        Say(plan.removed.size() == 1 ? "A save made with " + plan.removed.front() + " may not load without it." : "Saves made with the mods that are removed may not load without them.", kGold);
        if (away)
            Small("Your saved games are kept: they are put into the folder \"Saved games\" in iwd2r's folder.");
        EndPanel();
        Gap(4);
    }
    if (!away) {
        std::string time = plan.seconds > 0 ? TimeText(plan.seconds) : std::string("some minutes");
        if (plan.first)
            Small("It takes " + time + " and " + SizeText(m_modsEnhanced ? kIwd2eeSize : kVanillaSize) + " on the disk.");
        else
            Small("It takes " + time + ". The game you have now stays until the new one is ready, and your saves stay.");
    }
    StartFooter(U(350));
    if (Button("Cancel", WideButton()))
        m_page = Page::Mods;
    ImGui::SameLine();
    FocusIfNew();
    if (Button(away ? "Remove" : "Apply", WideButton(), Kind::Green))
        ApplyMods();
}

void App::DrawModBuild()
{
    BeginPage("Applying your mods", nullptr, U(kFooter));
    const Progress now = NowDoing();
    Say((now.doing.empty() ? "One moment" : now.doing) + "...");
    Bar(now.total == 0 || (!now.bytes && now.done == 0) ? -1.0f : static_cast<float>(static_cast<double>(now.done) / static_cast<double>(now.total)), U(26));
    // The longest of all steps, and nobody can say how far it is.
    const bool fitting = now.doing.find("fit the Enhanced Edition") != std::string::npos;
    Small(fitting ? "This can take some minutes." : now.total == 0 || !now.bytes ? now.file.empty() ? " " : now.file
                                                                                 : SizeText(now.done) + " of " + SizeText(now.total));
    Gap(8);
    if (m_modQuestion)
        DrawModQuestion();
    else
        DrawShow();
    Gap(8);
    Small("Your game stays as it is until everything is in the new one. You can do something else meanwhile: the taskbar blinks at the end.");
    StartFooter(U(170));
    ImGui::BeginDisabled(m_worker.Stopping());
    // Not the button for the Enter key: half of an answer typed too late would
    // stop everything.
    if (Button(m_worker.Stopping() ? "Stopping..." : "Stop", WideButton()))
        m_worker.Stop();
    ImGui::EndDisabled();
}

void App::DrawModResults()
{
    const std::string& failed = m_modReport.failed;
    BeginPage(m_modPast ? "How the last Apply went" : "Your mods", nullptr, U(kFooter));
    std::string name;
    for (const ModResult& mod : m_modReport.mods)
        name = mod.id == failed ? mod.name : name;
    if (!failed.empty()) {
        Say((name.empty() ? "A mod" : name) + " could not be installed.", kBad);
        Say("Your game is as it was.");
        if (!m_modReport.words.empty()) {
            Small("What its installer said last:");
            BeginPanel("words", 0, U(210));
            ImGui::PushFont(nullptr, 16.0f);
            ImGui::PushTextWrapPos(0);
            ImGui::TextUnformatted(m_modReport.words.c_str(), m_modReport.words.c_str() + m_modReport.words.size());
            ImGui::PopTextWrapPos();
            ImGui::PopFont();
            if (m_newPage)
                ImGui::SetScrollHereY(1);
            EndPanel();
        }
    } else if (!m_modPast) {
        Say(m_modReport.mods.size() == 1 ? "Your mod is in the game. Have fun." : "Your " + std::to_string(m_modReport.mods.size()) + " mods are in the game. Have fun.", kGood);
    }
    for (size_t i = 0; i < m_modReport.mods.size(); ++i) {
        const ModResult& mod = m_modReport.mods[i];
        const size_t in = mod.Count(ChoiceResult::Kind::Installed) + mod.Count(ChoiceResult::Kind::Warned);
        const size_t out = mod.Count(ChoiceResult::Kind::LeftOut);
        const bool bad = mod.id == failed;
        ImGui::PushID(static_cast<int>(i));
        BeginPanel("mod");
        std::string word = bad ? "Not installed" : Count(in, "part") + " installed";
        if (out > 0 && !bad)
            word += ", " + std::to_string(out) + " left out";
        Point(bad ? Mark::Trouble : in == 0 ? Mark::Off
                                            : Mark::Done,
            mod.name + (mod.version.empty() ? "" : "  " + mod.version), word, bad ? kBad : out > 0 ? kGold
                                                                                                   : kGood);
        for (const ChoiceResult& choice : mod.choices) {
            const std::string why = choice.why.empty() ? "" : " " + (choice.why.compare(0, 9, "WARNING: ") == 0 ? choice.why.substr(9) : choice.why);
            if (choice.kind == ChoiceResult::Kind::LeftOut)
                Below(choice.name + ": left out by the mod." + why, kText);
            else if (choice.kind == ChoiceResult::Kind::Warned)
                Below(choice.name + ": installed, with a warning." + why, kDim);
            else if (choice.kind == ChoiceResult::Kind::Failed && !bad)
                Below(choice.name + ": not installed." + why, kBad);
        }
        if (mod.changedProgram)
            Below("It also changed iwd2.exe, the old program. iwd2r doesn't use that file, so this part has no effect.", kDim);
        if (!mod.libraries.empty())
            Below("It brought " + Together(mod.libraries) + " for iwd2.exe, which has no effect here.", kDim);
        if (bad && !mod.log.empty() && Link("Open the folder with the whole text"))
            OpenFolder(ToUtf8(FromUtf8(mod.log).parent_path()));
        EndPanel();
        ImGui::PopID();
    }
    StartFooter(U(failed.empty() ? 350.0f : 400.0f));
    if (Button("Back", WideButton()))
        m_page = Page::Mods;
    ImGui::SameLine();
    FocusIfNew();
    if (failed.empty()) {
        // The first page says what Play waits for.
        if (WaitsForPack()) {
            if (Button("Done", WideButton(), Kind::Green))
                GoHome();
        } else if (Button("Play", WideButton(), Kind::Green)) {
            PlayGame(WithMods(GameOf(m_modsEnhanced)));
        }
        return;
    }
    if (Button("Go on without it", ImVec2(U(220), U(44)), Kind::Green)) {
        ModList list = m_launcher->Mods().List(m_modsEnhanced);
        for (ListedMod& listed : list)
            listed.on = listed.on && listed.id != failed;
        ChangeMods(list);
        if (m_modPlan.mods > 0) {
            ApplyMods();
        } else {
            m_page = Page::Mods;
            m_notice = "No other mod is switched on.";
        }
    }
}

}

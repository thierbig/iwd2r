#include "launcher/core/unattended.h"

#include "launcher/core/launcher.h"

#include <algorithm>
#include <cstdio>

namespace launcher {

namespace {

    void Say(const std::string& line)
    {
        std::printf("%s\n", line.c_str());
        std::fflush(stdout);
    }

    int Finish(const Result& result)
    {
        Say(std::string("result: ") + CodeName(result.code) + (result.message.empty() ? std::string() : " " + result.message));
        return result.Good() ? 0 : result.code == Code::BadAnswers ? 2
                                                                   : 1;
    }

    void SayReport(const GameReport& report)
    {
        Say("game: " + report.folder);
        Say(std::string("check: ") + CodeName(report.code) + (report.modded ? " modded " : " clean ") + (report.version.empty() ? "unknown" : report.version));
        Say("summary: " + report.summary);
        for (const std::string& line : report.problems)
            Say("problem: " + line);
        for (const std::string& line : report.mods)
            Say("mod: " + line);
        for (const std::string& line : report.notes)
            Say("note: " + line);
    }

    // The real computer with a made-up amount of free room.
    class SmallDisk : public System {
    public:
        SmallDisk(System& system, uint64_t room)
            : m_system(system)
            , m_room(room)
        {
        }
        std::vector<stdfs::path> NamedGames() override { return m_system.NamedGames(); }
        std::vector<stdfs::path> GameShelves() override { return m_system.GameShelves(); }
        uint64_t FreeSpace(const stdfs::path&) override { return m_room; }
        Http& Web() override { return m_system.Web(); }

    private:
        System& m_system;
        uint64_t m_room;
    };

    ScreenSize ScreenFrom(const std::string& text)
    {
        ScreenSize screen;
        const size_t cross = text.find('x');
        if (cross != std::string::npos) {
            screen.width = std::atoi(text.c_str());
            screen.height = std::atoi(text.c_str() + cross + 1);
        }
        return screen;
    }

    // Another place for a download, and the hash of what lies there.
    void Redirect(const Json& json, Download& download)
    {
        download.url = json["url"].AsText(download.url);
        download.file = json["file"].AsText(download.file);
        download.size = static_cast<uint64_t>(json["size"].AsInt(static_cast<int64_t>(download.size)));
        download.sha256 = json["sha256"].AsText(download.sha256);
    }

    class Run {
    public:
        Run(const Json& answers, System& system)
            : m_answers(answers)
            , m_system(system)
            , m_launcher(answers["folder"].AsText().empty() ? ChosenRoot() : FromUtf8(answers["folder"].AsText()), system)
        {
            m_job.onChange = [this](const Progress& progress) { Tell(progress); };
            m_stopAfter = m_answers["test"]["stop_after_bytes"].AsInt(-1);
        }

        Result All()
        {
            std::vector<std::string> steps;
            for (const Json& step : m_answers["do"].Items())
                steps.push_back(step.AsText());
            if (steps.empty())
                return { Code::BadAnswers, "The answers file has no \"do\" list." };
            Result result;
            for (const std::string& step : steps) {
                Say("step: " + step);
                result = One(step);
                if (!result.Good())
                    break;
            }
            return result;
        }

    private:
        Result Opened()
        {
            if (m_open)
                return {};
            const Result result = m_launcher.Open();
            m_open = result.Good();
            const std::string program = m_answers["program"].AsText();
            m_launcher.SetBundledProgram(program.empty() ? BundledProgram() : FromUtf8(program));
            m_launcher.SetDesktop(ScreenFrom(m_answers["screen"].AsText()));
            const Json& test = m_answers["test"];
            Iwd2eeSources sources = m_launcher.Sources();
            Redirect(test["iwd2ee"], sources.mod);
            Redirect(test["weidu"], sources.weidu);
            sources.modContent = test["iwd2ee"]["content"].AsText(test.Find("iwd2ee") != nullptr ? "" : sources.modContent);
            sources.weiduProgram = test["weidu"]["program"].AsText(sources.weiduProgram);
            m_launcher.SetSources(sources);
            const Json& from = test["releases"];
            ReleaseSource releases = m_launcher.Releases();
            releases.url = from["url"].AsText(releases.url);
            releases.key = from["key"].AsText(releases.key);
            m_launcher.SetReleases(releases);
            const Json& packs = test["pack"];
            PackSource pack = m_launcher.PacksFrom();
            pack.url = packs["url"].AsText(pack.url);
            pack.key = packs["key"].AsText(pack.key);
            m_launcher.SetPackSource(pack);
            return result;
        }

        std::string Source()
        {
            const std::string game = m_answers["game"].AsText("auto");
            if (game != "auto")
                return game;
            for (const Game copy : kGames) {
                if (!m_launcher.Source(copy).empty())
                    return m_launcher.Source(copy);
            }
            const std::vector<stdfs::path> games = FindGames(m_system);
            // A clean one first.
            for (const bool clean : { true, false }) {
                for (const stdfs::path& path : games) {
                    const GameReport report = CheckGame(path);
                    if (report.code == Code::Ok && report.modded != clean)
                        return ToUtf8(path);
                }
            }
            return {};
        }

        // The games "play" names: what to install, repair or start.
        Result Games(std::vector<Game>& games) const
        {
            const std::string play = m_answers["play"].AsText("vanilla");
            if (play == "vanilla" || play == "both")
                games.push_back(Game::Vanilla);
            if (play == "iwd2ee" || play == "both")
                games.push_back(Game::Iwd2ee);
            if (play == "vanilla-mods")
                games.push_back(Game::VanillaMods);
            if (play == "iwd2ee-mods")
                games.push_back(Game::Iwd2eeMods);
            if (games.empty())
                return { Code::BadAnswers, "\"play\" is \"vanilla\", \"iwd2ee\", \"both\", \"vanilla-mods\" or \"iwd2ee-mods\", not \"" + play + "\"." };
            return {};
        }

        Result One(const std::string& step)
        {
            if (step == "find") {
                for (const stdfs::path& path : FindGames(m_system))
                    SayReport(CheckGame(path));
                return {};
            }
            if (step == "check") {
                const GameReport report = CheckGame(FromUtf8(Source()), true);
                SayReport(report);
                return { report.code, report.summary };
            }
            if (const Result result = Opened(); !result.Good())
                return result;
            if (step == "install" || step == "repair" || step == "play") {
                std::vector<Game> games;
                if (const Result result = Games(games); !result.Good())
                    return result;
                for (const Game game : games) {
                    const Result result = step == "install" ? Install(game) : step == "repair" ? Repair(game)
                                                                                               : Play(game);
                    if (!result.Good())
                        return result;
                }
                return step == "repair" ? m_launcher.CheckProgram(m_job) : Result();
            }
            if (step == "parts") {
                for (const Iwd2eePart& part : kIwd2eeParts)
                    Say("part: " + std::to_string(part.number) + " " + part.name + (part.group == 0 ? std::string() : std::string(" (") + part.question + ")"));
                return {};
            }
            if (step == "settings") {
                Settings settings = m_launcher.CurrentSettings();
                settings.FromJson(m_answers["settings"]);
                return m_launcher.SaveSettings(settings);
            }
            if (step == "look" || step == "update")
                return Update(step == "update");
            if (step == "switch") {
                const bool warn = m_launcher.SavesMayNotLoad();
                const Result result = m_launcher.SwitchVersion(m_job);
                if (warn && result.Good())
                    Say("note: saves made with the newer version may not load in this one");
                SayVersion();
                return result;
            }
            if (step == "pack-look" || step == "pack")
                return Pack(step == "pack");
            if (step == "pack-remove") {
                const Result result = m_launcher.RemovePack(PackParts(), m_job);
                SayPack();
                return result;
            }
            if (step == "pack-check") {
                RepairReport report;
                const Result result = m_launcher.CheckPack(m_job, report);
                Say("checked: " + std::to_string(report.checked) + " files");
                for (const std::string& name : report.lost)
                    Say("lost: " + name);
                return result;
            }
            if (step.compare(0, 5, "mods-") == 0) {
                std::vector<Game> games;
                if (const Result result = Games(games); !result.Good())
                    return result;
                for (const Game game : games) {
                    const Result result = Mods(step, WithoutMods(game));
                    if (!result.Good())
                        return result;
                }
                return {};
            }
            if (step == "report") {
                std::string path;
                const Result result = m_launcher.SaveReport(path);
                if (result.Good())
                    Say("report: " + path);
                return result;
            }
            return { Code::BadAnswers, "Unknown step \"" + step + "\"." };
        }

        Result Mods(const std::string& step, Game game)
        {
            ModShelf& shelf = m_launcher.Mods();
            const bool enhanced = IsIwd2ee(game);
            if (step == "mods-add") {
                for (const Json& path : m_answers["mods_add"].Items()) {
                    std::vector<std::string> added;
                    const std::string from = path.AsText();
                    const Result result = from.compare(0, 8, "https://") == 0 ? m_launcher.AddModFrom(from, m_job, added) : shelf.Add(FromUtf8(from), {}, {}, m_launcher.ModLister(), m_job, added);
                    if (!result.Good())
                        return result;
                    for (const std::string& id : added) {
                        SayMod(*shelf.Find(id), m_launcher.Facts(game));
                        if (const Result listed = shelf.Enlist(id, enhanced, m_launcher.Facts(game)); !listed.Good())
                            return listed;
                    }
                }
                return {};
            }
            if (step == "mods-set") {
                const Result result = shelf.SetList(enhanced, ListFromJson(m_answers["mods"]));
                SayPlan(game);
                return result;
            }
            if (step == "mods-sort") {
                ModList list = shelf.List(enhanced);
                for (const std::string& id : shelf.Sort(list))
                    Say("circle: " + id);
                return shelf.SetList(enhanced, list);
            }
            if (step == "mods-remove") {
                for (const Json& id : m_answers["mods_remove"].Items()) {
                    if (const Result result = shelf.Remove(id.AsText(), enhanced); !result.Good())
                        return result;
                }
                return {};
            }
            if (step == "mods-list") {
                SayPlan(game);
                return {};
            }
            if (step == "mods-apply") {
                ApplyRequest request;
                request.game = game;
                request.bringSaves = m_answers["bring_saves"].AsBool();
                request.afresh = m_answers["again"].AsBool();
                size_t typed = 0;
                std::string open;
                request.ask = [&](const ModQuestion* question) -> std::optional<std::string> {
                    if (question == nullptr)
                        return std::nullopt;
                    Say("question: " + question->mod + ", " + question->choiceName);
                    Say(question->text);
                    if (typed < m_answers["answers"].Items().size())
                        return m_answers["answers"].Items()[typed++].AsText();
                    open = question->mod + " asks something, and there is no answer to it in \"answers\".";
                    m_job.Stop();
                    return std::nullopt;
                };
                ApplyReport report;
                const Result result = m_launcher.ApplyMods(request, m_job, report);
                for (const ModResult& mod : report.mods)
                    SayResult(mod);
                if (!report.words.empty())
                    Say("weidu:\n" + report.words);
                if (result.Good())
                    Say("built: " + ToUtf8(m_launcher.GameFolder(WithMods(game))));
                return open.empty() ? result : Result { Code::BadAnswers, open };
            }
            if (step == "mods-take-away") {
                stdfs::path saves;
                const Result result = m_launcher.RemoveModded(game, m_job, saves);
                if (!saves.empty())
                    Say("saves: " + ToUtf8(saves));
                return result;
            }
            return { Code::BadAnswers, "Unknown step \"" + step + "\"." };
        }

        void SayMod(const Mod& mod, const GameFacts& facts) const
        {
            Say("mod: " + mod.id + " " + mod.version + ", " + mod.name + (mod.author.empty() ? std::string() : " by " + mod.author));
            for (const ModChoice& choice : mod.choices) {
                static const char* const kFits[] = { "", ", for other games", ", not with ", ", needs ", ", misses files" };
                const Fit fit = CheckFit(choice, facts);
                Say("choice: " + std::to_string(choice.number) + " " + choice.FullName() + kFits[static_cast<size_t>(fit.kind)] + (fit.part.mod.empty() ? std::string() : fit.part.mod + " " + std::to_string(fit.part.number)));
            }
        }

        void SayPlan(Game game) const
        {
            const ModShelf& shelf = m_launcher.Mods();
            for (const ListedMod& listed : shelf.List(IsIwd2ee(game))) {
                std::string line = "listed: " + listed.id + (listed.on ? " on" : " off");
                for (const int choice : listed.choices)
                    line += " " + std::to_string(choice);
                Say(line);
            }
            for (const OrderTrouble& trouble : shelf.Troubles(shelf.List(IsIwd2ee(game))))
                Say("order: " + trouble.first + " wants to come before " + trouble.then);
            const ModPlan plan = m_launcher.PlanMods(game);
            Say(std::string("apply: ") + (plan.needed ? "needed" : "nothing to do"));
        }

        void SayResult(const ModResult& mod) const
        {
            for (const ChoiceResult& choice : mod.choices) {
                const char* const how = choice.kind == ChoiceResult::Kind::Installed ? "installed" : choice.kind == ChoiceResult::Kind::Warned ? "installed with a warning"
                    : choice.kind == ChoiceResult::Kind::LeftOut                                                                               ? "left out"
                                                                                                                                               : "failed";
                Say("result: " + mod.id + " " + std::to_string(choice.number) + " " + how + (choice.why.empty() ? std::string() : ": " + choice.why));
            }
            if (mod.changedProgram)
                Say("note: " + mod.name + " changed iwd2.exe, which iwd2r doesn't use");
            for (const std::string& name : mod.libraries)
                Say("note: " + mod.name + " brought " + name + ", which iwd2r doesn't use");
        }

        void SayVersion() const
        {
            const std::optional<InstalledVersion> played = m_launcher.PlayedVersion();
            const std::optional<InstalledVersion> other = m_launcher.OtherVersion();
            Say("version: " + (played ? played->version.Text() : std::string("none")) + (other ? ", also there: " + other->version.Text() : std::string()));
        }

        // The parts named, or those that are there.
        std::vector<std::string> PackParts() const
        {
            std::vector<std::string> parts;
            for (const Json& part : m_answers["pack"].Items())
                parts.push_back(part.AsText());
            for (const InstalledPart& part : m_launcher.Pack().Installed()) {
                if (m_answers.Find("pack") == nullptr)
                    parts.push_back(part.part.id);
            }
            return parts;
        }

        void SayPack() const
        {
            const std::vector<InstalledPart> parts = m_launcher.Pack().Installed();
            for (const InstalledPart& part : parts)
                Say("part: " + part.part.id + " version " + std::to_string(part.part.version) + ", " + std::to_string(part.files.size()) + " files, " + SizeText(part.part.bytes));
            if (parts.empty())
                Say("part: none");
        }

        Result Pack(bool fetch)
        {
            PackOffer offer;
            if (const Result result = m_launcher.LookForPack(m_job, offer); !result.Good())
                return result;
            Say("pack: " + std::to_string(offer.index.number));
            for (const std::string& note : offer.index.notes)
                Say("note: " + note);
            for (const PackPart& part : offer.index.parts) {
                const uint64_t bytes = offer.bytes[part.id];
                Say("offer: " + part.id + " version " + std::to_string(part.version) + ", " + std::to_string(part.files) + " files, " + SizeText(part.bytes) + ", to fetch: " + std::to_string(bytes) + " bytes");
            }
            if (!fetch)
                return {};
            const Result fetched = m_launcher.FetchPack(offer.index, PackParts(), m_job);
            // What is complete goes in place even when another part isn't.
            Job job;
            const Result placed = m_launcher.PackWaits() ? m_launcher.PlacePack(job) : Result();
            SayPack();
            return fetched.Good() ? placed : fetched;
        }

        // Nothing newer is a good answer.
        Result Update(bool install)
        {
            Release release;
            Result result = m_launcher.LookForUpdate(m_job, release);
            if (result.Good()) {
                Say("update: " + release.version.Text());
                for (const std::string& note : release.notes)
                    Say("note: " + note);
                if (install)
                    result = m_launcher.Update(release, m_job);
            } else if (result.code == Code::NoUpdate) {
                Say("update: none. " + result.message);
                result = {};
            }
            SayVersion();
            return result;
        }

        Result Install(Game game)
        {
            InstallRequest request;
            request.game = game;
            request.source = Source();
            if (request.source.empty())
                return { Code::NotAGame, "No Icewind Dale II was found on this computer. Name its folder in \"game\"." };
            if (IsGogInstaller(FromUtf8(request.source))) {
                if (const Result result = m_launcher.UnpackGogInstaller(FromUtf8(request.source), m_job); !result.Good())
                    return result;
                request.source = ToUtf8(m_launcher.UnpackedGame());
            }
            request.withSaves = m_answers["bring_saves"].AsBool();
            request.allowMods = m_answers["allow_mods"].AsBool();
            request.again = m_answers["again"].AsBool();
            for (const Json& part : m_answers["parts"].Items())
                request.parts.push_back(static_cast<int>(part.AsInt(-1)));
            request.settings = m_launcher.CurrentSettings();
            request.settings.FromJson(m_answers["settings"]);
            request.keepPause = m_answers["settings"].Find("auto_pause") == nullptr;
            const Result result = m_launcher.Install(request, m_job);
            if (result.Good())
                Say("installed: " + ToUtf8(m_launcher.GameFolder(game)));
            return result;
        }

        Result Repair(Game game)
        {
            RepairReport report;
            const Result result = m_launcher.Repair(m_job, report, game);
            Say("checked: " + std::to_string(report.checked) + " files");
            for (const std::string& name : report.repaired)
                Say("repaired: " + name);
            for (const std::string& name : report.lost)
                Say("lost: " + name);
            return result;
        }

        Result Play(Game game)
        {
            const std::string before = m_launcher.Last().started;
            const Result result = m_launcher.Play(m_job, game);
            const LastRun& run = m_launcher.Last();
            if (run.started == before)
                return result; // it didn't start
            Say("exit: " + std::to_string(run.exitCode) + (run.crashed ? " crashed " + run.how : std::string()));
            Say("log: " + run.log);
            // A crash is an answer here, not a reason to leave the report out.
            if (run.crashed && m_answers["save_report"].AsBool()) {
                std::string path;
                if (const Result saved = m_launcher.SaveReport(path); !saved.Good())
                    return saved;
                Say("report: " + path);
            }
            return result;
        }

        // One line per kind of work and per tenth of it.
        void Tell(const Progress& progress)
        {
            const int tenth = progress.total == 0 ? 0 : static_cast<int>(progress.done * 10 / progress.total);
            if (progress.doing != m_doing || tenth != m_tenth || (!progress.bytes && progress.file != m_file)) {
                m_doing = progress.doing;
                m_tenth = tenth;
                m_file = progress.file;
                Say("progress: " + progress.doing + (progress.total == 0 ? std::string() : " " + std::to_string(tenth * 10) + "%" + (progress.bytes ? " of " + SizeText(progress.total) : std::string())) + (progress.bytes || progress.file.empty() ? std::string() : ", " + progress.file));
            }
            if (m_stopAfter >= 0 && progress.bytes && progress.total > 0 && progress.done >= static_cast<uint64_t>(m_stopAfter))
                m_job.Stop();
        }

        const Json& m_answers;
        System& m_system;
        Launcher m_launcher;
        Job m_job;
        bool m_open = false;
        int64_t m_stopAfter = -1;
        std::string m_doing;
        std::string m_file;
        int m_tenth = -1;
    };

}

int RunUnattended(const std::string& answersFile, System& system)
{
    std::string text;
    if (!ReadWholeFile(FromUtf8(answersFile), text))
        return Finish({ Code::BadAnswers, "Can't read " + answersFile + "." });
    std::string why;
    const std::optional<Json> answers = Json::Parse(text, &why);
    if (!answers || !answers->IsObject())
        return Finish({ Code::BadAnswers, answersFile + " isn't a JSON object" + (why.empty() ? std::string() : ": " + why) + "." });
    const Json& room = (*answers)["test"]["free_space"];
    if (room.kind() == Json::Kind::Number) {
        SmallDisk small(system, static_cast<uint64_t>(std::max<int64_t>(0, room.AsInt())));
        return Finish(Run(*answers, small).All());
    }
    return Finish(Run(*answers, system).All());
}

}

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
            return result;
        }

        std::string Source()
        {
            const std::string game = m_answers["game"].AsText("auto");
            if (game != "auto")
                return game;
            if (!m_launcher.Source().empty())
                return m_launcher.Source();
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
            if (step == "install")
                return Install();
            if (step == "settings") {
                Settings settings = m_launcher.CurrentSettings();
                settings.FromJson(m_answers["settings"]);
                return m_launcher.SaveSettings(settings);
            }
            if (step == "repair") {
                RepairReport report;
                const Result result = m_launcher.Repair(m_job, report);
                Say("checked: " + std::to_string(report.checked) + " files");
                for (const std::string& name : report.repaired)
                    Say("repaired: " + name);
                for (const std::string& name : report.lost)
                    Say("lost: " + name);
                return result;
            }
            if (step == "play") {
                const Result result = m_launcher.Play(m_job);
                const LastRun& run = m_launcher.Last();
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
            if (step == "report") {
                std::string path;
                const Result result = m_launcher.SaveReport(path);
                if (result.Good())
                    Say("report: " + path);
                return result;
            }
            return { Code::BadAnswers, "Unknown step \"" + step + "\"." };
        }

        Result Install()
        {
            const std::string play = m_answers["play"].AsText("vanilla");
            if (play != "vanilla")
                return { Code::BadAnswers, "Only \"vanilla\" can be installed yet, not \"" + play + "\"." };
            InstallRequest request;
            request.source = Source();
            if (request.source.empty())
                return { Code::NotAGame, "No Icewind Dale II was found on this computer. Name its folder in \"game\"." };
            request.withSaves = m_answers["bring_saves"].AsBool();
            request.allowMods = m_answers["allow_mods"].AsBool();
            request.settings = m_launcher.CurrentSettings();
            request.settings.FromJson(m_answers["settings"]);
            request.keepPause = m_answers["settings"].Find("auto_pause") == nullptr;
            const Result result = m_launcher.Install(request, m_job);
            if (result.Good())
                Say("installed: " + ToUtf8(m_launcher.GameFolder()));
            return result;
        }

        // One line per kind of work and per tenth of it.
        void Tell(const Progress& progress)
        {
            const int tenth = progress.total == 0 ? 0 : static_cast<int>(progress.done * 10 / progress.total);
            if (progress.doing != m_doing || tenth != m_tenth) {
                m_doing = progress.doing;
                m_tenth = tenth;
                Say("progress: " + progress.doing + (progress.total == 0 ? std::string() : " " + std::to_string(tenth * 10) + "% of " + SizeText(progress.total)));
            }
            if (m_stopAfter >= 0 && progress.total > 0 && progress.done >= static_cast<uint64_t>(m_stopAfter))
                m_job.Stop();
        }

        const Json& m_answers;
        System& m_system;
        Launcher m_launcher;
        Job m_job;
        bool m_open = false;
        int64_t m_stopAfter = -1;
        std::string m_doing;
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

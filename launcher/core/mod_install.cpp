#include "launcher/core/mod_install.h"

#include "launcher/core/copy.h"
#include "launcher/core/process.h"
#include "launcher/core/weidu.h"

#include <algorithm>
#include <cstdlib>
#include <set>

namespace launcher {

namespace {

    // A pause this long, with nothing running and nothing read or written, is
    // a question. Shorter for one that was asked before: its answer is known.
    constexpr double kSurePause = 1.0;
    constexpr double kKnownPause = 0.3;

    std::vector<std::string> Lines(const std::string& text)
    {
        std::vector<std::string> lines;
        for (size_t pos = 0; pos < text.size();) {
            const size_t end = std::min(text.find('\n', pos), text.size());
            lines.push_back(text.substr(pos, end - pos));
            pos = end + 1;
        }
        return lines;
    }

    // "Installing [name] [v1]" or "SKIPPING: [name]": the name, which may have
    // brackets of its own. Only names WeiDU was asked for are looked for, so
    // the whole rest of the line is good enough.
    std::string InBrackets(const std::string& line)
    {
        const size_t open = line.find('[');
        return open == std::string::npos ? std::string() : line.substr(open + 1);
    }

    std::string Reason(const std::vector<std::string>& lines, size_t at)
    {
        std::string why;
        for (size_t i = at; i < lines.size() && i < at + 6; ++i) {
            const std::string line = ShownLine(lines[i]);
            if (line.empty() || StartsWithNoCase(line, "SKIPPING:") || StartsWithNoCase(line, "Installing [") || StartsWithNoCase(line, "Using Language"))
                break;
            why += (why.empty() ? "" : " ") + line;
        }
        return why.substr(0, 400);
    }

    // WeiDU's own lines, which are no part of a question.
    bool IsWork(const std::string& line)
    {
        for (const char* start : { "Copying ", "Extending ", "Compiling ", "Appending ", "Processing ", "Using Language", "Creating ", "Patching ", "Adding ", "Installing [", "[", "Including " }) {
            if (StartsWithNoCase(line, start))
                return true;
        }
        return false;
    }

    // Follows what WeiDU prints while it is written, and talks for the player.
    class Talk {
    public:
        Talk(ModInstall& install, Job& job)
            : m_install(install)
            , m_job(job)
        {
        }

        void Look()
        {
            if (const FilePtr file = OpenFile(m_install.log, "rb"); file && std::fseek(file.get(), m_read, SEEK_SET) == 0) {
                char block[4096];
                for (size_t got = 0; (got = std::fread(block, 1, sizeof(block), file.get())) > 0;) {
                    m_read += static_cast<long>(got);
                    m_text.append(block, got);
                }
            }
            for (size_t end = 0; (end = m_text.find('\n', m_line)) != std::string::npos; m_line = end + 1) {
                const std::string line = m_text.substr(m_line, end - m_line);
                if (!StartsWithNoCase(line, "Installing [") && !StartsWithNoCase(line, "SKIPPING:"))
                    continue;
                if (const ModChoice* const choice = Named(InBrackets(line)); choice != nullptr) {
                    m_choice = choice;
                    m_answered = 0;
                    ++m_begun;
                    m_said = end + 1;
                    m_job.At(choice->name);
                    m_job.Reach(m_begun - 1);
                }
            }
        }

        std::string Type(double idle)
        {
            if (idle < kKnownPause || m_choice == nullptr) {
                if (m_waits)
                    m_install.ask(nullptr);
                m_waits = false;
                return {};
            }
            Look();
            ModQuestion question;
            question.text = Question();
            // The same question as the last time gets the same answer.
            std::vector<ModAnswer>& answers = m_install.answers[m_choice->number];
            if (m_answered < answers.size()) {
                if (answers[m_answered].question == question.text)
                    return Say(answers[m_answered].answer);
                question.before = answers[m_answered].answer;
            }
            if (idle < kSurePause)
                return {};
            question.id = m_install.mod->id;
            question.mod = m_install.mod->name;
            question.choice = m_choice->number;
            question.choiceName = m_choice->FullName();
            m_waits = true;
            const std::optional<std::string> typed = m_install.ask(&question);
            if (!typed)
                return {};
            // What was answered later the last time may not fit any more.
            answers.resize(std::min(answers.size(), m_answered));
            answers.push_back({ question.text, *typed });
            m_waits = false;
            return Say(*typed);
        }

        const std::string& Text() const { return m_text; }

    private:
        const ModChoice* Named(const std::string& rest) const
        {
            const std::string line = ShownLine(rest);
            const ModChoice* best = nullptr;
            for (const int number : m_install.choices) {
                const ModChoice* const choice = m_install.mod->Find(number);
                if (choice != nullptr && line.compare(0, choice->FullName().size() + 1, choice->FullName() + "]") == 0)
                    best = choice;
            }
            return best;
        }

        // What it printed since the last answer.
        std::string Question() const
        {
            std::vector<std::string> kept;
            for (const std::string& line : Lines(Shown(m_text.substr(m_said)))) {
                if (IsWork(line))
                    kept.clear();
                else if (!Trim(line).empty() || !kept.empty())
                    kept.push_back(line);
            }
            while (!kept.empty() && Trim(kept.back()).empty())
                kept.pop_back();
            constexpr size_t kMost = 30;
            std::string text;
            for (size_t i = kept.size() > kMost ? kept.size() - kMost : 0; i < kept.size(); ++i)
                text += (text.empty() ? "" : "\n") + kept[i];
            return text;
        }

        std::string Say(const std::string& answer)
        {
            ++m_answered;
            m_said = m_text.size();
            return ShownLine(answer) + "\n";
        }

        ModInstall& m_install;
        Job& m_job;
        long m_read = 0;
        std::string m_text;
        size_t m_line = 0; // where the unread lines begin
        const ModChoice* m_choice = nullptr;
        uint64_t m_begun = 0;
        size_t m_said = 0; // where the text after the last answer begins
        size_t m_answered = 0; // of this choice's questions
        bool m_waits = false;
    };

    Result BringFiles(const ModInstall& install, Job& job)
    {
        std::error_code ec;
        const std::string changed = "The files of " + install.mod->name + " aren't as they were when you added it. Add it again.";
        std::string hash;
        uint64_t bytes = 0;
        job.Begin("Bringing " + install.mod->name, install.mod->bytes);
        if (const Result result = HashFolder(install.files, job, hash, bytes); !result.Good())
            return result.code == Code::Stopped ? result : Result { Code::Damaged, changed };
        if (hash != install.mod->hash)
            return { Code::Damaged, changed };
        stdfs::copy(install.files, install.game, stdfs::copy_options::recursive | stdfs::copy_options::overwrite_existing, ec);
        if (ec)
            return { Code::WriteFailed, "Can't copy " + install.mod->name + " into the game (" + ec.message() + ")." };
        return {};
    }

    std::set<std::string> Libraries(const stdfs::path& game)
    {
        std::set<std::string> names;
        for (const std::string& name : ListNames(game)) {
            if (EndsWithNoCase(name, ".dll") || EndsWithNoCase(name, ".asi"))
                names.insert(name);
        }
        return names;
    }

    std::string ProgramHash(const stdfs::path& game)
    {
        std::string hash;
        if (const std::optional<stdfs::path> program = FindChild(game, "iwd2.exe"))
            HashFile(*program, hash);
        return hash;
    }

    std::vector<GameFacts::Part> Installed(const stdfs::path& game)
    {
        std::string log;
        if (const std::optional<stdfs::path> path = FindChild(game, "WeiDU.log"))
            ReadWholeFile(*path, log);
        return PartsInLog(log);
    }

    const char* KindName(ChoiceResult::Kind kind)
    {
        return kind == ChoiceResult::Kind::Installed ? "installed" : kind == ChoiceResult::Kind::Warned ? "warned"
            : kind == ChoiceResult::Kind::LeftOut                                                       ? "left-out"
                                                                                                        : "failed";
    }

}

bool ModResult::Failed() const { return Count(ChoiceResult::Kind::Failed) > 0; }

size_t ModResult::Count(ChoiceResult::Kind kind) const
{
    return static_cast<size_t>(std::count_if(choices.begin(), choices.end(), [&](const ChoiceResult& choice) { return choice.kind == kind; }));
}

Json ResultToJson(const ModResult& result)
{
    Json choices = Json::List();
    for (const ChoiceResult& choice : result.choices)
        choices.Append(Json::Object().Set("number", choice.number).Set("name", choice.name).Set("how", KindName(choice.kind)).Set("why", choice.why));
    Json libraries = Json::List();
    for (const std::string& name : result.libraries)
        libraries.Append(name);
    return Json::Object().Set("id", result.id).Set("name", result.name).Set("version", result.version).Set("choices", choices).Set("changed_program", result.changedProgram).Set("libraries", libraries).Set("log", result.log);
}

ModResult ResultFromJson(const Json& json)
{
    ModResult result;
    result.id = json["id"].AsText();
    result.name = json["name"].AsText();
    result.version = json["version"].AsText();
    for (const Json& one : json["choices"].Items()) {
        ChoiceResult choice;
        choice.number = static_cast<int>(one["number"].AsInt());
        choice.name = one["name"].AsText();
        choice.why = one["why"].AsText();
        for (const ChoiceResult::Kind kind : { ChoiceResult::Kind::Warned, ChoiceResult::Kind::LeftOut, ChoiceResult::Kind::Failed }) {
            if (one["how"].AsText() == KindName(kind))
                choice.kind = kind;
        }
        result.choices.push_back(std::move(choice));
    }
    result.changedProgram = json["changed_program"].AsBool();
    for (const Json& name : json["libraries"].Items())
        result.libraries.push_back(name.AsText());
    result.log = json["log"].AsText();
    return result;
}

std::vector<WeiduWord> ReadWeiduWords(const std::string& output)
{
    std::vector<WeiduWord> words;
    const std::vector<std::string> lines = Lines(output);
    std::string error; // of the choice that is being installed
    std::string running;
    std::vector<std::pair<std::string, std::string>> warnings;
    for (size_t i = 0; i < lines.size(); ++i) {
        const std::string line = ShownLine(lines[i]);
        if (StartsWithNoCase(line, "Installing [")) {
            error.clear();
            running = InBrackets(line);
        } else if (StartsWithNoCase(line, "WARNING")) {
            warnings.emplace_back(running, line);
        } else if (StartsWithNoCase(line, "SKIPPING:")) {
            std::string name = InBrackets(line);
            if (!name.empty() && name.back() == ']')
                name.pop_back();
            words.push_back({ name, ChoiceResult::Kind::LeftOut, Reason(lines, i + 1) });
        } else if (StartsWithNoCase(line, "FAILURE:")) {
            error = Reason(lines, i + 1);
        } else if (error.empty() && StartsWithNoCase(line, "ERROR") && !StartsWithNoCase(line, "ERROR Installing [")) {
            error = line;
        } else if (StartsWithNoCase(line, "ERROR Installing [")) {
            std::string name = InBrackets(line);
            name = name.substr(0, name.rfind("], rolling back"));
            words.push_back({ name, ChoiceResult::Kind::Failed, error });
        } else {
            static const std::pair<const char*, ChoiceResult::Kind> kEnds[] = { { "SUCCESSFULLY INSTALLED ", ChoiceResult::Kind::Installed }, { "INSTALLED WITH WARNINGS ", ChoiceResult::Kind::Warned }, { "NOT INSTALLED DUE TO ERRORS ", ChoiceResult::Kind::Failed } };
            for (const auto& end : kEnds) {
                if (!StartsWithNoCase(line, end.first))
                    continue;
                const std::string name = Trim(line.substr(std::char_traits<char>::length(end.first)));
                std::string why;
                for (const auto& warning : warnings) {
                    if (why.empty() && end.second == ChoiceResult::Kind::Warned && warning.first.compare(0, name.size() + 1, name + "]") == 0)
                        why = warning.second;
                }
                words.push_back({ name, end.second, why });
            }
        }
    }
    return words;
}

Result InstallMod(ModInstall& install, Job& job, ModResult& result, std::string& words)
{
    const Mod& mod = *install.mod;
    result = ModResult();
    result.id = mod.id;
    result.name = mod.name;
    result.version = mod.version;
    result.log = ToUtf8(install.log);
    words.clear();
    if (!install.files.empty()) {
        if (const Result brought = BringFiles(install, job); !brought.Good())
            return brought;
    }
    const std::vector<GameFacts::Part> before = Installed(install.game);
    const std::set<std::string> libraries = Libraries(install.game);
    const std::string program = mod.changesProgram ? ProgramHash(install.game) : std::string();

    ProcessRequest request;
    request.program = install.weidu;
    request.arguments = { "--force-install-list" };
    for (const int choice : install.choices)
        request.arguments.push_back(std::to_string(choice));
    stdfs::path details = install.log;
    details.replace_extension(".debug");
    for (const std::string& word : WeiduWords(install.game, details, mod.language, mod.script))
        request.arguments.push_back(word);
    request.folder = install.game;
    request.log = install.log;
    request.lock = install.lock;
    request.job = &job;
    if (!install.tools.empty()) {
        const char* const path = std::getenv("PATH");
        request.variables = { { "PATH", ToUtf8(install.tools) + (path == nullptr ? std::string() : ":" + std::string(path)) } };
    }
    Talk talk(install, job);
    job.Begin(install.doing, install.choices.size(), false);
    request.watch = [&talk] { talk.Look(); };
    if (mod.asks && install.ask)
        request.type = [&talk](double idle) { return talk.Type(idle); };
    const ProcessEnd end = RunProcess(request);
    if (mod.asks && install.ask)
        install.ask(nullptr);
    talk.Look();
    if (end.stopped)
        return { Code::Stopped, "Stopped. Your game is as it was." };
    if (!end.started)
        return { Code::InstallFailed, "WeiDU didn't start: " + end.error };
    job.Reach(install.choices.size());

    const std::vector<std::string> lines = Lines(Shown(talk.Text()));
    constexpr size_t kLast = 40;
    for (size_t i = lines.size() > kLast ? lines.size() - kLast : 0; i < lines.size(); ++i)
        words += lines[i] + "\n";
    const std::vector<GameFacts::Part> after = Installed(install.game);
    const auto has = [](const std::vector<GameFacts::Part>& parts, const GameFacts::Part& part) {
        return std::any_of(parts.begin(), parts.end(), [&](const GameFacts::Part& one) { return one.mod == part.mod && one.number == part.number; });
    };
    const std::vector<WeiduWord> said = ReadWeiduWords(talk.Text());
    for (const int number : install.choices) {
        const ModChoice* const choice = mod.Find(number);
        ChoiceResult one;
        one.number = number;
        one.name = choice == nullptr ? std::to_string(number) : choice->FullName();
        // WeiDU's log says what is in the game. Some choices ask not to be in
        // it; for them, and for the reasons, what was printed counts.
        const bool there = has(after, { mod.id, number });
        one.kind = there ? ChoiceResult::Kind::Installed : ChoiceResult::Kind::Failed;
        for (const WeiduWord& word : said) {
            if (word.name != one.name)
                continue;
            if (!there || word.kind == ChoiceResult::Kind::Warned)
                one.kind = word.kind;
            if (!word.why.empty() && one.kind != ChoiceResult::Kind::Installed)
                one.why = word.why;
        }
        if (one.kind == ChoiceResult::Kind::Failed && one.why.empty())
            one.why = "WeiDU stopped before it was done.";
        if (one.kind == ChoiceResult::Kind::LeftOut && one.why.empty())
            one.why = "It doesn't go with this game, or with what is installed before it.";
        result.choices.push_back(std::move(one));
    }
    for (const std::string& name : Libraries(install.game)) {
        if (libraries.count(name) == 0)
            result.libraries.push_back(name);
    }
    result.changedProgram = mod.changesProgram && ProgramHash(install.game) != program;

    const auto failed = std::find_if(result.choices.begin(), result.choices.end(), [](const ChoiceResult& choice) { return choice.kind == ChoiceResult::Kind::Failed; });
    if (failed != result.choices.end())
        return { Code::InstallFailed, mod.name + " couldn't be installed" + (result.choices.size() > 1 ? ": \"" + failed->name + "\"" : std::string()) + (failed->why.empty() ? "." : ". It said: " + failed->why) };
    // A mod may take another one out again; the list would then be wrong.
    for (const GameFacts::Part& part : before) {
        if (!has(after, part))
            return { Code::InstallFailed, mod.name + " removed a part of another mod (" + part.mod + ", number " + std::to_string(part.number) + "). Move it to another place in the list, or leave one of them out." };
    }
    return {};
}

}

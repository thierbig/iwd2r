// Stands in for WeiDU: checks that the launcher calls it the way the real one
// needs, changes the game a little, and ends the way FAKE_WEIDU asks.
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <iterator>
#include <string>
#include <thread>
#include <vector>

namespace fs = std::filesystem;

namespace {

std::string Read(const fs::path& path)
{
    std::ifstream file(path, std::ios::binary);
    return std::string(std::istreambuf_iterator<char>(file), {});
}

void Append(const fs::path& path, const std::string& text)
{
    std::ofstream(path, std::ios::binary | std::ios::app) << text;
}

int Wrong(const char* what)
{
    std::printf("FATAL ERROR: %s\n", what);
    return 9;
}

// One choice of a test's own mod. Its script has a line for each:
//   BEGIN ~Name~ DESIGNATED 3 SUBCOMPONENT ~Question~ GROUP ~Heading~ // skip Why not
// What stands behind the slashes says what becomes of it: "skip", "fail",
// "warn", "ask", "ask twice", "unlogged", "program", "library", "remove",
// "slow", "hang", "vanish"; nothing for a choice that is simply installed.
struct Choice {
    int number = 0;
    std::string name;
    std::string question;
    std::string heading;
    std::string how;
    std::string words;
    std::string Full() const { return question.empty() ? name : question + " -> " + name; }
};

std::string After(const std::string& line, const std::string& word)
{
    const size_t at = line.find(word + " ~");
    if (at == std::string::npos)
        return {};
    const size_t start = at + word.size() + 2;
    return line.substr(start, line.find('~', start) - start);
}

std::vector<Choice> Choices(const std::string& script)
{
    std::vector<Choice> choices;
    for (size_t pos = 0; pos < script.size();) {
        const size_t end = script.find('\n', pos) == std::string::npos ? script.size() : script.find('\n', pos);
        std::string line = script.substr(pos, end - pos);
        pos = end + 1;
        if (!line.empty() && line.back() == '\r')
            line.pop_back();
        if (line.compare(0, 6, "BEGIN ") != 0)
            continue;
        Choice choice;
        choice.name = After(line, "BEGIN");
        choice.question = After(line, "SUBCOMPONENT");
        choice.heading = After(line, "GROUP");
        choice.number = std::atoi(line.c_str() + line.find("DESIGNATED ") + 11);
        if (const size_t slashes = line.find("// "); slashes != std::string::npos) {
            const std::string rest = line.substr(slashes + 3);
            choice.how = rest.substr(0, rest.find(' '));
            choice.words = rest.find(' ') == std::string::npos ? std::string() : rest.substr(rest.find(' ') + 1);
        }
        choices.push_back(choice);
    }
    return choices;
}

int ListChoices(const std::string& path)
{
    std::printf("[%s] has 3 translation strings\n", path.c_str());
    if (Read(path).find("broken") != std::string::npos) {
        std::printf("FATAL ERROR: parse error at line 1\n");
        return 3;
    }
    std::string json;
    for (const Choice& choice : Choices(Read(path))) {
        json += std::string(json.empty() ? "" : ",") + "{\"index\":0,\"number\":" + std::to_string(choice.number) + ",\"forced\":false,\"name\":\"" + choice.name + "\",";
        json += (choice.question.empty() ? std::string() : "\"subgroup\":\"" + choice.question + "\",") + "\"group\":[" + (choice.heading.empty() ? std::string() : "\"" + choice.heading + "\"") + "]}";
    }
    std::printf("[%s]\n", json.c_str());
    return 0;
}

int InstallMod(const std::vector<std::string>& words)
{
    const std::string path = words.back();
    const std::string script = Read(path);
    if (script.empty())
        return Wrong("no script");
#ifndef _WIN32
    if (script.find('\r') != std::string::npos)
        return Wrong("Windows line ends");
#endif
    if (Read("icewind2.ini").find("HD0:=..\\" + fs::current_path().filename().string() + "\\") == std::string::npos)
        return Wrong("the INI leads elsewhere");
    int code = 0;
    std::string said;
    for (size_t i = 1; i < words.size() && words[i][0] != '-'; ++i) {
        for (const Choice& choice : Choices(script)) {
            if (choice.number != std::atoi(words[i].c_str()))
                continue;
            const std::string full = choice.Full();
            if (choice.how == "skip") {
                std::printf("SKIPPING: [%s]\n\t%s\n\n", full.c_str(), choice.words.c_str());
                continue;
            }
            std::printf("\nInstalling [%s] [v1]\nCopying 1 file ...\n", full.c_str());
            std::fflush(stdout);
            if (choice.how == "vanish")
                return 0;
            if (choice.how == "slow")
                std::this_thread::sleep_for(std::chrono::milliseconds(700));
            if (choice.how == "hang")
                std::this_thread::sleep_for(std::chrono::seconds(60));
            if (choice.how == "fail") {
                std::printf("ERROR: %s\nStopping installation because of error.\n\nERROR Installing [%s], rolling back to previous state\n", choice.words.c_str(), full.c_str());
                said += "\nNOT INSTALLED DUE TO ERRORS " + full + "\n";
                code = 2;
                continue;
            }
            std::string typed;
            for (int asked = 0; choice.how == "ask" && asked < (choice.words == "twice" ? 2 : 1); ++asked) {
                std::printf("\nHow much gold?%s\n", asked == 0 ? "" : " Once more:");
                std::fflush(stdout);
                std::string line;
                if (!std::getline(std::cin, line)) {
                    std::printf("ERROR: End_of_file\n");
                    return 2;
                }
                typed += line + ";";
            }
            const std::string id = path.substr(0, path.find('/'));
            // The last one wins, as with real mods.
            Append("override/order.2da", id + " " + words[i] + " " + typed + "\n");
            std::ofstream("override/shared.2da", std::ios::binary) << id;
            Append("override/" + id + "-" + words[i] + ".2da", Read(id + "/data.txt"));
            fs::create_directories("weidu_external/" + id);
            Append("weidu_external/" + id + "/backup", "old");
            if (choice.how == "program")
                Append("iwd2.exe", "patched");
            if (choice.how == "library")
                Append("hook.dll", "library");
            if (choice.how == "remove")
                std::ofstream("WeiDU.log", std::ios::binary) << "// emptied\n";
            if (choice.how == "portrait") {
                fs::create_directories("portraits");
                Append("portraits/" + id + ".bmp", "face");
            }
            std::string upper = path;
            for (char& c : upper)
                c = c >= 'a' && c <= 'z' ? static_cast<char>(c - 32) : c;
#ifdef _WIN32
            for (char& c : upper)
                c = c == '/' ? '\\' : c;
#endif
            if (choice.how != "unlogged")
                Append("WeiDU.log", "~" + upper + "~ #0 #" + words[i] + " // " + full + ": v1\n");
            said += (choice.how == "warn" ? "\nINSTALLED WITH WARNINGS     " : "\nSUCCESSFULLY INSTALLED      ") + full + "\n";
            if (choice.how == "warn")
                std::printf("WARNING: %s\n", choice.words.c_str());
        }
    }
    std::printf("%s", said.c_str());
    return code;
}

}

int main(int argc, char** argv)
{
    const char* const asked = std::getenv("FAKE_WEIDU");
    const std::string how = asked != nullptr ? asked : "";
    if (how == "arguments") {
        for (int i = 1; i < argc; ++i)
            std::printf("<%s>", argv[i]);
        return 0;
    }
    std::printf("[%s] WeiDU version 25100\n", argv[0]);
    std::fflush(stdout);
    if (argc == 5 && std::string(argv[1]) == "--nogame" && std::string(argv[2]) == "--list-components-json")
        return ListChoices(argv[3]);
    if (argc > 3 && std::string(argv[argc - 1]) != "iwd2ee/iwd2ee.tp2")
        return InstallMod(std::vector<std::string>(argv + 1, argv + argc));
    // The real one waits for a key at times. Without a keyboard there is an
    // end of file at once.
    if (std::getchar() != EOF)
        return Wrong("there is a keyboard");
    const std::string installer = Read("iwd2ee/iwd2ee.tp2");
    if (installer.empty())
        return Wrong("no iwd2ee.tp2");
#ifndef _WIN32
    if (installer.find('\r') != std::string::npos)
        return Wrong("Windows line ends");
#endif

    std::vector<std::string> words(argv + 1, argv + argc);
    const auto has = [&](const std::string& word) {
        for (const std::string& other : words) {
            if (other == word)
                return true;
        }
        return false;
    };
    if (words.empty() || words[0] != "--force-install-list" || has("--yes") || !has("--no-exit-pause") || !has("--skip-at-view") || !has("--noautoupdate") || words.back() != "iwd2ee/iwd2ee.tp2")
        return Wrong("other arguments than expected");
    std::string language;
    for (size_t i = 0; i + 1 < words.size(); ++i) {
        if (words[i] == "--language")
            language = words[i + 1];
    }
    if (language.empty())
        return Wrong("missing --language");
    bool lower = false;
    for (const fs::directory_entry& entry : fs::directory_iterator("."))
        lower = lower || entry.path().filename() == "override";
#ifndef _WIN32
    if (!lower)
        return Wrong("no folder override");
#endif
    if (Read("icewind2.ini").find("HD0:=..\\iwd2ee.new\\") == std::string::npos)
        return Wrong("the INI leads elsewhere");
    if (!fs::exists("iwd2.exe"))
        return Wrong("no iwd2.exe");

    std::vector<std::string> parts;
    for (size_t i = 1; i < words.size() && words[i][0] != '-'; ++i)
        parts.push_back(words[i]);
    size_t done = 0;
    for (const std::string& part : parts) {
        if (language == "3")
            std::printf("\nInstallation en cours [Partie num\xE9ro %s]\n", part.c_str());
        else
            std::printf("\nInstalling [Part %s]\n", part.c_str());
        std::fflush(stdout);
        if (done == 2 && how == "hang") {
            // A program WeiDU started must end with it.
            std::fflush(stdout);
#ifndef _WIN32
            (void)!std::system("sleep 60 & echo $! > child.txt; wait");
#endif
            std::this_thread::sleep_for(std::chrono::seconds(60));
        }
        if (done == 2 && how == "slow")
            std::this_thread::sleep_for(std::chrono::milliseconds(700));
        if (done + 1 == parts.size() && how == "fail") {
            std::printf("SKIPPING: [A later part]\nERROR: something\nNOT INSTALLED DUE TO ERRORS Part %s\n", part.c_str());
            return 2;
        }
        if (done + 1 == parts.size() && how == "short") {
            std::printf("SUCCESSFULLY INSTALLED\n");
            return 0;
        }
        Append("override/part" + part + ".2da", "part " + part);
#ifdef _WIN32
        const std::string mod = "~IWD2EE\\IWD2EE.TP2~";
#else
        const std::string mod = "~IWD2EE/IWD2EE.TP2~";
#endif
        Append("WeiDU.log", mod + " #" + language + " #" + part + " // Part " + part + "\n");
        std::printf("SUCCESSFULLY INSTALLED      Part %s\n", part.c_str());
        ++done;
    }
    Append("iwd2.exe", "patched");
    Append("dialog.tlk", "more words");
    Append("override/M__IEex.lua", "-- the mod's own");
    return how == "code" ? 5 : 0;
}

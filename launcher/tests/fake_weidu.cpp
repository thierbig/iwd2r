// Stands in for WeiDU: checks that the launcher calls it the way the real one
// needs, changes the game a little, and ends the way FAKE_WEIDU asks.
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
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
    if (has("--list-components-json")) {
        if (!has("--nogame"))
            return Wrong("not a game");
        std::printf("some words first\n%s\n", installer.c_str());
        return how == "nolist" ? 1 : 0;
    }
    if (words.empty() || words[0] != "--force-install-list" || has("--yes") || !has("--no-exit-pause") || !has("--skip-at-view") || !has("--noautoupdate") || words.back() != "iwd2ee/iwd2ee.tp2")
        return Wrong("other arguments than expected");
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
            std::printf("ERROR: something\nNOT INSTALLED DUE TO ERRORS Part %s\n", part.c_str());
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
        Append("WeiDU.log", mod + " #0 #" + part + " // Part " + part + "\n");
        std::printf("SUCCESSFULLY INSTALLED      Part %s\n", part.c_str());
        ++done;
    }
    Append("iwd2.exe", "patched");
    Append("dialog.tlk", "more words");
    Append("override/M__IEex.lua", "-- the mod's own");
    return how == "code" ? 5 : 0;
}

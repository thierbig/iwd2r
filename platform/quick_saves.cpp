#include "platform/quick_saves.h"

#include "platform/player_options.h"

#include <atomic>

namespace platform::quick_saves {

namespace {
    std::atomic<int> g_keep { 0 };
    std::atomic<int> g_chosen { kUsual };
}

bool ParseOption(const std::string& text, int* keep)
{
    *keep = 0;
    if (text.size() <= 2 && text.find_first_not_of("0123456789") == std::string::npos && !text.empty()) {
        const int number = std::stoi(text);
        if (number > kMost)
            return false;
        *keep = number;
        return true;
    }
    bool on = false;
    if (!player_options::ParseSwitch(text, &on))
        return false;
    *keep = on ? kUsual : 0;
    return true;
}

void SetKeep(int keep)
{
    g_keep = keep;
    if (keep > 0)
        g_chosen = keep;
}

int Keep() { return g_keep; }

int Toggle()
{
    g_keep = g_keep > 0 ? 0 : g_chosen.load();
    return g_keep;
}

std::string Folder(int place)
{
    // The list is in the folders' order. Numbers under 4 are the game's own:
    // none of them counts for the next save's number (CScreenSave).
    if (place <= 1)
        return "000000002-Quick-Save";
    return (place < 10 ? "000000002-Quick-Save-" : "000000003-Quick-Save-") + std::to_string(place);
}

std::vector<Step> MakeRoom(const std::set<std::string>& there, int keep, bool backupIsNewer)
{
    std::set<std::string> now = there;
    std::vector<Step> steps;
    // from goes to place 2, and each one from there up to the first empty
    // place goes one on.
    const auto push = [&](const std::string& from) {
        int end = 2;
        while (end <= keep && now.count(Folder(end)) != 0)
            end++;
        if (end > keep) {
            end = keep;
            const std::string last = keep > 1 ? Folder(keep) : from;
            steps.push_back({ last, "" });
            now.erase(last);
        }
        for (int place = end; place > 2; place--) {
            steps.push_back({ Folder(place - 1), Folder(place) });
            now.insert(Folder(place));
        }
        if (keep > 1) {
            steps.push_back({ from, Folder(2) });
            now.insert(Folder(2));
            now.erase(from);
        }
    };
    int empty = 0;
    for (int place = 2; place <= keep; place++)
        empty += now.count(Folder(place)) == 0 ? 1 : 0;
    const bool newest = now.count(Folder(1)) != 0;
    if (now.count(kBackup) != 0 && empty > (newest ? 1 : 0) && (backupIsNewer || now.count(Folder(2)) == 0))
        push(kBackup);
    if (newest)
        push(Folder(1));
    return steps;
}

}

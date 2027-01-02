#include "platform/player_options.h"

#include <algorithm>
#include <array>
#include <atomic>
#include <cctype>

namespace platform::player_options {

namespace {
    constexpr size_t kOptions = static_cast<size_t>(Option::kCount);
    constexpr std::array<Info, kOptions> kInfo { {
        { "Space Continues", "Space in conversations" },
        { "Quest Journal", "Quests in the journal" },
        { "Journal Popup", "New journal entries" },
        { "Portrait Status", "Effects at portraits" },
        { "Number Details", "Number details (hold Tab)" },
        { "Compare Items", "Compare items" },
        { "Achievements", "Achievements" },
    } };
    std::array<std::atomic<bool>, kOptions> g_on {};
}

const Info& About(Option option) { return kInfo[static_cast<size_t>(option)]; }

bool On(Option option) { return g_on[static_cast<size_t>(option)]; }

void Set(Option option, bool on) { g_on[static_cast<size_t>(option)] = on; }

bool Toggle(Option option)
{
    Set(option, !On(option));
    return On(option);
}

bool ParseSwitch(const std::string& text, bool* on)
{
    std::string word(text);
    std::transform(word.begin(), word.end(), word.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
    *on = word == "on" || word == "1";
    return *on || word == "off" || word == "0";
}

void Load(const std::function<std::string(const char* key)>& read, const std::function<void(const std::string&)>& warn)
{
    for (size_t i = 0; i < kOptions; i++) {
        const std::string text = read(kInfo[i].key);
        bool on = false;
        if (!text.empty() && !ParseSwitch(text, &on))
            warn(std::string(kInfo[i].key) + "=" + text + " is not on or off; using off");
        g_on[i] = on;
    }
}

}

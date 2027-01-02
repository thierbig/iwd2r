// Program Options/Main Menu (an iwd2r key): which start screen shows. For the
// program and the launcher.
#pragma once

#include <array>
#include <cctype>
#include <cstddef>
#include <optional>
#include <string>

namespace platform::main_menu {

enum class Choice {
    Auto, // ours with the HD pack's interface, the original without it
    New, // ours
    Original,
};

// The one place for the default.
constexpr Choice kDefault = Choice::Auto;

constexpr std::array<const char*, 3> kChoiceNames = { "auto", "new", "original" };

constexpr const char* Name(Choice choice) { return kChoiceNames[static_cast<size_t>(choice)]; }

// In any case of letters; nothing for another text.
inline std::optional<Choice> ParseChoice(std::string text)
{
    for (char& c : text)
        c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
    for (size_t i = 0; i < kChoiceNames.size(); i++) {
        if (text == kChoiceNames[i])
            return static_cast<Choice>(i);
    }
    return std::nullopt;
}

constexpr bool Shows(Choice choice, bool hdPack) { return choice == Choice::New || (choice == Choice::Auto && hdPack); }

}

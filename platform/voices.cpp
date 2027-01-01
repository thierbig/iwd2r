#include "platform/voices.h"

#include <algorithm>
#include <cctype>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <map>
#include <sstream>
#include <utility>

namespace platform::voices {

namespace {

    struct State {
        std::string folder;
        std::map<std::pair<std::string, uint64_t>, std::string> sounds;
    };

    // Set once at the start, before the engine's threads run.
    State& S()
    {
        static State state;
        return state;
    }

    std::string Upper(std::string s)
    {
        for (char& c : s)
            c = static_cast<char>(std::toupper(static_cast<unsigned char>(c)));
        return s;
    }

    uint32_t Number(const char* at)
    {
        uint32_t value = 0;
        for (int i = 3; i >= 0; i--)
            value = value << 8 | static_cast<unsigned char>(at[i]);
        return value;
    }

}

bool SetFolder(const std::string& folder)
{
    State& s = S();
    s = State();
    if (folder.empty())
        return false;
    const std::filesystem::path voices = std::filesystem::path(folder) / "voices";
    std::ifstream file(voices / "voices.txt");
    for (std::string line; std::getline(file, line);) {
        std::istringstream words(line);
        std::string dialog;
        uint64_t text = 0;
        std::string sound;
        if (!(words >> dialog) || dialog[0] == '#' || !(words >> std::hex >> text >> sound) || sound.size() > 8)
            continue;
        s.sounds.emplace(std::make_pair(Upper(dialog), text), sound);
    }
    if (s.sounds.empty())
        return false;
    s.folder = (voices / "").string();
    return true;
}

bool Available() { return !S().sounds.empty(); }

std::string SoundFolder() { return S().folder; }

uint64_t Hash(const void* text, size_t size)
{
    uint64_t hash = 0xCBF29CE484222325u;
    for (size_t i = 0; i < size; i++)
        hash = (hash ^ static_cast<const unsigned char*>(text)[i]) * 0x100000001B3u;
    return hash;
}

std::string SoundOf(const std::string& dialog, const std::string& text)
{
    if (text.empty())
        return {};
    const auto it = S().sounds.find({ Upper(dialog), Hash(text.data(), text.size()) });
    return it == S().sounds.end() ? std::string() : it->second;
}

std::string TextIn(const std::string& tlk, uint32_t line)
{
    constexpr uint32_t kHeader = 18;
    constexpr uint32_t kEntry = 26;
    constexpr uint32_t kLongest = 1u << 16;
    std::ifstream file(tlk, std::ios::binary);
    char header[kHeader];
    if (!file.read(header, sizeof(header)) || std::memcmp(header, "TLK V1  ", 8) != 0 || line >= Number(header + 10))
        return {};
    char entry[kEntry];
    file.seekg(static_cast<std::streamoff>(kHeader) + static_cast<std::streamoff>(line) * kEntry);
    if (!file.read(entry, sizeof(entry)) || (entry[0] & 1) == 0)
        return {};
    const uint32_t size = Number(entry + 22);
    if (size > kLongest)
        return {};
    std::string text(size, '\0');
    file.seekg(static_cast<std::streamoff>(Number(header + 14)) + Number(entry + 18));
    return file.read(text.data(), size) ? text : std::string();
}

}

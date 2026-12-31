#include "launcher/core/version.h"

#include "launcher/core/copy.h"

#include <algorithm>
#include <cstdio>

namespace launcher {

#ifdef _WIN32
const char* const kProgramName = "iwd2r.exe";
const char* const kLauncherName = "Icewind Dale II Resurrected.exe";
#else
const char* const kProgramName = "iwd2r";
const char* const kLauncherName = "Icewind Dale II Resurrected";
#endif
const char* const kProgramFolder = "program";

std::string NameInVersion(const std::string& name)
{
    const std::string folder = std::string(kProgramFolder) + "/";
    return name.compare(0, folder.size(), folder) == 0 ? name.substr(folder.size()) : name;
}

std::optional<Version> Version::Parse(const std::string& text)
{
    Version version;
    size_t pos = 0;
    for (size_t i = 0; i < version.numbers.size(); ++i) {
        if (i > 0) {
            if (pos >= text.size() || text[pos] != '.')
                return std::nullopt;
            ++pos;
        }
        const size_t start = pos;
        for (; pos < text.size() && text[pos] >= '0' && text[pos] <= '9' && pos - start < 6; ++pos)
            version.numbers[i] = version.numbers[i] * 10 + (text[pos] - '0');
        if (pos == start)
            return std::nullopt;
    }
    if (pos != text.size())
        return std::nullopt;
    return version;
}

std::string Version::Text() const
{
    return std::to_string(numbers[0]) + "." + std::to_string(numbers[1]) + "." + std::to_string(numbers[2]);
}

std::vector<InstalledVersion> ListVersions(const stdfs::path& versions)
{
    std::vector<InstalledVersion> list;
    for (const std::string& name : ListNames(versions)) {
        const std::optional<Version> version = Version::Parse(name);
        if (!version)
            continue;
        InstalledVersion installed;
        installed.version = *version;
        installed.folder = versions / name;
        installed.program = installed.folder / kProgramName;
        if (IsFile(installed.program))
            list.push_back(std::move(installed));
    }
    std::sort(list.begin(), list.end(), [](const InstalledVersion& a, const InstalledVersion& b) { return a.version < b.version; });
    return list;
}

namespace {

    constexpr char kLuaFolder[] = "iwd2ee";

    Result BringFile(const stdfs::path& from, const stdfs::path& to)
    {
        std::string wanted;
        if (!HashFile(from, wanted))
            return { Code::NoProgram, "The file " + ToUtf8(from) + ", a part of the game program, can't be read." };
        std::string present;
        if (HashFile(to, present) && present == wanted)
            return {};
        std::error_code ec;
        stdfs::create_directories(to.parent_path(), ec);
        CopiedFile copied;
        return CopyOneFile(from, to, nullptr, copied);
    }

    // The folder of iwd2r's own Lua files, two levels deep.
    Result BringFolder(const stdfs::path& from, const stdfs::path& to, int depth)
    {
        for (const std::string& name : ListNames(from)) {
            const stdfs::path path = from / FromUtf8(name);
            Result result;
            if (IsFile(path))
                result = BringFile(path, to / FromUtf8(name));
            else if (IsFolder(path) && depth > 0)
                result = BringFolder(path, to / FromUtf8(name), depth - 1);
            if (!result.Good())
                return result;
        }
        return {};
    }

    // Whether the file holds these bytes somewhere.
    bool Holds(const stdfs::path& path, const std::string& text)
    {
        const FilePtr file = OpenFile(path, "rb");
        if (!file)
            return false;
        // Each block starts with the end of the last one.
        std::string block(1u << 20, '\0');
        size_t kept = 0;
        while (true) {
            const size_t got = std::fread(block.data() + kept, 1, block.size() - kept, file.get());
            if (got == 0)
                return false;
            const size_t size = kept + got;
            if (block.find(text) < size - std::min(size, text.size() - 1))
                return true;
            kept = std::min(size, text.size() - 1);
            block.replace(0, kept, block, size - kept, kept);
        }
    }

}

Result AddVersion(const stdfs::path& versions, const Version& version, const stdfs::path& program)
{
    const stdfs::path folder = versions / version.Text();
    const stdfs::path target = folder / kProgramName;
    // The Lua first: a version counts once its program is there.
    if (const Result result = BringFolder(program.parent_path() / kLuaFolder, folder / kLuaFolder, 1); !result.Good())
        return result;
    if (const Result result = BringFile(program, target); !result.Good())
        return result;
#ifndef _WIN32
    std::error_code ec;
    stdfs::permissions(target, stdfs::perms::owner_all | stdfs::perms::group_read | stdfs::perms::group_exec | stdfs::perms::others_read | stdfs::perms::others_exec, ec);
#endif
    return {};
}

bool PlaysIwd2ee(const stdfs::path& program)
{
    // The second line is a message only that build has (ieex/engine_host.cpp).
    return IsFile(program.parent_path() / kLuaFolder / "iwd2r" / "iwd2r_Boot.lua")
        && Holds(program, "iwd2r's IWD2EE Lua is not in");
}

}

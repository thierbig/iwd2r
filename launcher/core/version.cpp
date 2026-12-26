#include "launcher/core/version.h"

#include "launcher/core/copy.h"

#include <algorithm>

namespace launcher {

#ifdef _WIN32
const char* const kProgramName = "iwd2r.exe";
#else
const char* const kProgramName = "iwd2r";
#endif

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

Result AddVersion(const stdfs::path& versions, const Version& version, const stdfs::path& program)
{
    const stdfs::path folder = versions / version.Text();
    const stdfs::path target = folder / kProgramName;
    std::string wanted;
    if (!HashFile(program, wanted))
        return { Code::NoProgram, "The game program " + ToUtf8(program) + " can't be read." };
    std::string present;
    if (HashFile(target, present) && present == wanted)
        return {};
    std::error_code ec;
    stdfs::create_directories(folder, ec);
    CopiedFile copied;
    Result result = CopyOneFile(program, target, nullptr, copied);
    if (!result.Good())
        return result;
#ifndef _WIN32
    stdfs::permissions(target, stdfs::perms::owner_all | stdfs::perms::group_read | stdfs::perms::group_exec | stdfs::perms::others_read | stdfs::perms::others_exec, ec);
#endif
    return {};
}

}

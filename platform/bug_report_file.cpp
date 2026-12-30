#include "platform/bug_report_file.h"

#include "platform/text_fonts.h"
#include "platform/zip_file.h"

#include <algorithm>
#include <cctype>
#include <cerrno>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iterator>
#include <system_error>

namespace platform::bug_report {

namespace stdfs = std::filesystem;

namespace {

    bool Slash(char c) { return c == '/' || c == '\\'; }

    char Lower(char c) { return c >= 'A' && c <= 'Z' ? static_cast<char>(c + 32) : c; }

    // A letter or digit of any language, for where a name ends.
    bool Word(char c)
    {
        const unsigned char u = static_cast<unsigned char>(c);
        return u >= 0x80 || std::isalnum(u) != 0 || c == '_';
    }

    std::string LowerAll(std::string text)
    {
        for (char& c : text)
            c = Lower(c);
        return text;
    }

    // The end of `path` at text[at], with any slashes for its own, one or
    // more (an INI and a log write C:\\Users\\x); npos when it is not there.
    size_t Match(const std::string& text, size_t at, const std::string& path)
    {
        for (size_t i = 0; i < path.size(); i++) {
            if (Slash(path[i])) {
                if (at >= text.size() || !Slash(text[at]))
                    return std::string::npos;
                while (at < text.size() && Slash(text[at]))
                    at++;
                while (i + 1 < path.size() && Slash(path[i + 1]))
                    i++;
            } else if (at >= text.size() || Lower(text[at]) != Lower(path[i])) {
                return std::string::npos;
            } else {
                at++;
            }
        }
        return at;
    }

    // Names that are no one's: hiding them would only garble the report.
    bool Common(const std::string& account)
    {
        for (const char* name : { "root", "user", "admin", "administrator", "owner", "guest", "player", "game", "games", "deck", "iwd2r", "home", "users" }) {
            if (LowerAll(account) == name)
                return true;
        }
        return account.size() < 3;
    }

    bool ReadFile(const stdfs::path& path, std::string* out)
    {
        std::ifstream file(path, std::ios::binary);
        if (!file)
            return false;
        out->assign(std::istreambuf_iterator<char>(file), std::istreambuf_iterator<char>());
        return !file.bad();
    }

    // How a file's time reads, on the player's clock.
    std::string TimeOf(stdfs::file_time_type at)
    {
        const auto when = std::chrono::system_clock::now() + std::chrono::duration_cast<std::chrono::system_clock::duration>(at - stdfs::file_time_type::clock::now());
        const std::time_t t = std::chrono::system_clock::to_time_t(when);
        char text[64] = "";
        if (const std::tm* const local = std::localtime(&t))
            std::strftime(text, sizeof(text), "%Y-%m-%d %H:%M", local);
        return text;
    }

    // An entry of the folder by its name in any case.
    stdfs::path Child(const stdfs::path& folder, const char* name)
    {
        std::error_code ec;
        for (stdfs::directory_iterator at(folder, ec), end; !ec && at != end; at.increment(ec)) {
            if (LowerAll(Shown(at->path().filename())) == LowerAll(name))
                return at->path();
        }
        return {};
    }

    std::string Reason(int error, const stdfs::path& folder)
    {
        if (error == ENOSPC)
            return "The disk is full. Make some room and try again.";
#ifdef EDQUOT
        if (error == EDQUOT)
            return "Your space on this disk is used up. Make some room and try again.";
#endif
        if (error == EACCES || error == EPERM || error == EROFS)
            return "The game may not write in " + Shown(folder) + ".";
        return "The file can't be written in " + Shown(folder) + " (" + std::generic_category().message(error) + ").";
    }

    // The number behind "key": in JSON text the launcher wrote.
    std::string Value(const std::string& json, const char* key)
    {
        size_t at = json.find("\"" + std::string(key) + "\"");
        if (at == std::string::npos)
            return {};
        at = json.find(':', at);
        if (at == std::string::npos)
            return {};
        at = json.find_first_not_of(" \t\r\n\"", at + 1);
        const size_t end = json.find_first_of(",}\"\r\n", at);
        return at == std::string::npos || end == std::string::npos ? std::string() : json.substr(at, end - at);
    }

}

std::string Hide(const std::string& text, const Private& names)
{
    std::vector<std::string> homes;
    for (std::string home : names.homes) {
        while (!home.empty() && Slash(home.back()))
            home.pop_back();
        // "/" or "C:" is no one's.
        if (home.size() > 3)
            homes.push_back(std::move(home));
    }
    std::sort(homes.begin(), homes.end(), [](const std::string& a, const std::string& b) { return a.size() > b.size(); });
    std::vector<std::string> accounts;
    for (const std::string& account : names.accounts) {
        if (!Common(account))
            accounts.push_back(account);
    }

    std::string out;
    out.reserve(text.size());
    size_t at = 0;
    while (at < text.size()) {
        size_t next = std::string::npos;
        for (const std::string& home : homes) {
            const size_t end = Match(text, at, home);
            if (end != std::string::npos && (end == text.size() || !Word(text[end]))) {
                next = end;
                break;
            }
        }
        if (next != std::string::npos) {
            out += '~';
            at = next;
            continue;
        }
        // Another account's folder, or this one's by its short name.
        if (Slash(text[at])) {
            for (const char* parent : { "/users/", "/home/" }) {
                const size_t start = Match(text, at, parent);
                if (start == std::string::npos)
                    continue;
                size_t end = start;
                while (end < text.size() && !Slash(text[end]) && static_cast<unsigned char>(text[end]) >= ' ' && std::strchr("\"'<>|:;,*?)", text[end]) == nullptr)
                    end++;
                // Without a slash behind it the name ends with the word.
                if (end == text.size() || !Slash(text[end])) {
                    end = start;
                    while (end < text.size() && (Word(text[end]) || std::strchr(".-~", text[end]) != nullptr))
                        end++;
                }
                if (end > start) {
                    out.append(text, at, start - at);
                    out += "<name>";
                    next = end;
                }
                break;
            }
            if (next != std::string::npos) {
                at = next;
                continue;
            }
        }
        if (at == 0 || !Word(text[at - 1])) {
            for (const std::string& account : accounts) {
                const size_t end = at + account.size();
                if (end <= text.size() && LowerAll(text.substr(at, account.size())) == LowerAll(account) && (end == text.size() || !Word(text[end]))) {
                    next = end;
                    break;
                }
            }
            if (next != std::string::npos) {
                out += "<name>";
                at = next;
                continue;
            }
        }
        out += text[at++];
    }
    return out;
}

std::string Settings(const std::string& ini)
{
    std::string out;
    bool wanted = false;
    size_t at = 0;
    while (at < ini.size()) {
        size_t end = ini.find('\n', at);
        if (end == std::string::npos)
            end = ini.size();
        std::string line = ini.substr(at, end - at);
        at = end + 1;
        while (!line.empty() && (line.back() == '\r' || line.back() == ' ' || line.back() == '\t'))
            line.pop_back();
        const size_t start = line.find_first_not_of(" \t");
        if (start != std::string::npos && line[start] == '[') {
            const size_t close = line.find(']', start);
            const std::string name = LowerAll(line.substr(start + 1, close == std::string::npos ? close : close - start - 1));
            wanted = name == "program options" || name == "game options";
            if (wanted && !out.empty() && out.compare(out.size() - std::min<size_t>(out.size(), 2), 2, "\n\n") != 0)
                out += '\n';
        }
        if (wanted)
            out += line + "\n";
    }
    return out;
}

std::string ToUtf8(const std::string& text)
{
    std::string out;
    out.reserve(text.size());
    for (size_t i = 0; i < text.size();) {
        const unsigned char c = static_cast<unsigned char>(text[i]);
        if (c == 0) {
            i++;
            continue;
        }
        if (c < 0x80) {
            out += text[i++];
            continue;
        }
        const size_t more = c >= 0xC2 && c < 0xE0 ? 1 : c >= 0xE0 && c < 0xF0 ? 2
            : c >= 0xF0 && c < 0xF5                                           ? 3
                                                                              : 0;
        bool good = more > 0 && i + more < text.size();
        for (size_t k = 1; good && k <= more; k++)
            good = (static_cast<unsigned char>(text[i + k]) & 0xC0) == 0x80;
        if (good) {
            out.append(text, i, more + 1);
            i += more + 1;
            continue;
        }
        const uint16_t code = text::DecodeCp1252(c);
        if (code < 0x800) {
            out += static_cast<char>(0xC0 | (code >> 6));
        } else {
            out += static_cast<char>(0xE0 | (code >> 12));
            out += static_cast<char>(0x80 | ((code >> 6) & 0x3F));
        }
        out += static_cast<char>(0x80 | (code & 0x3F));
        i++;
    }
    return out;
}

std::string FileName(const std::tm& when)
{
    char text[64];
    std::snprintf(text, sizeof(text), "iwd2r-report-%04d-%02d-%02d-%02d%02d%02d",
        when.tm_year + 1900, when.tm_mon + 1, when.tm_mday, when.tm_hour, when.tm_min, when.tm_sec);
    return text;
}

std::string Shown(const stdfs::path& path)
{
#ifdef _WIN32
    const auto text = path.u8string();
    return std::string(text.begin(), text.end());
#else
    return ToUtf8(path.string());
#endif
}

std::optional<Save> NewestSave(const stdfs::path& saves)
{
    std::optional<Save> newest;
    stdfs::file_time_type best = {};
    std::error_code ec;
    for (stdfs::directory_iterator at(saves, ec), end; !ec && at != end; at.increment(ec)) {
        std::error_code one;
        // The game's own workplace, never a save.
        if (!at->is_directory(one) || LowerAll(Shown(at->path().filename())) == "default")
            continue;
        const stdfs::path file = Child(at->path(), "ICEWIND2.GAM");
        if (file.empty())
            continue;
        const stdfs::file_time_type time = stdfs::last_write_time(file, one);
        if (one || (newest && time <= best))
            continue;
        best = time;
        newest = Save { at->path(), Shown(at->path().filename()), TimeOf(time) };
    }
    return newest;
}

std::string Text(const Report& report)
{
    std::string out = "iwd2r bug report\n\n==== What happened ====\n";
    out += report.text.empty() ? std::string("(nothing was written)") : report.text;
    out += "\n\n==== The game ====\n";
    for (size_t i = 0; i < report.facts.size(); i++) {
        if (i > 0)
            out += "\n";
        for (const std::string& line : report.facts[i])
            out += line + "\n";
    }
    out += "Save: " + report.saveNote + "\n";
    out += "\n==== What the game printed ====\n" + report.printed;
    if (out.back() != '\n')
        out += '\n';
    return out;
}

std::string Zip(const Report& report, const Private& names)
{
    ZipFile files;
    Report told = report;
    if (report.save) {
        std::error_code ec;
        size_t count = 0;
        // Hide's brackets are no part of a Windows file name.
        std::string name = Hide(report.save->name, names);
        std::replace_if(name.begin(), name.end(), [](char c) { return Slash(c) || std::strchr("<>:\"|?*", c) != nullptr; }, '_');
        // A save is some megabytes; more is not one.
        uintmax_t room = 64u << 20;
        for (stdfs::directory_iterator at(report.save->folder, ec), end; !ec && at != end; at.increment(ec)) {
            std::error_code one;
            const uintmax_t size = at->is_regular_file(one) ? at->file_size(one) : 0;
            std::string data;
            if (one || size == 0)
                continue;
            if (size > room || !ReadFile(at->path(), &data)) {
                told.saveNote += "; " + Shown(at->path().filename()) + " could not be read";
                continue;
            }
            room -= size;
            files.Add("mpsave/" + name + "/" + Shown(at->path().filename()), data);
            count++;
        }
        if (count == 0)
            told.saveNote += "; its files could not be read";
    }
    if (!report.picture.empty())
        files.Add("picture.png", std::string(report.picture.begin(), report.picture.end()), true);
    if (!report.settings.empty())
        files.Add("settings.ini", Hide(ToUtf8(report.settings), names));
    files.Add("report.txt", Hide(ToUtf8(Text(told)), names));
    return files.Finish();
}

Written Write(const stdfs::path& folder, const std::string& name, const std::string& bytes, const stdfs::path& replace)
{
    std::error_code ec;
    stdfs::create_directories(folder, ec);
    if (ec)
        return { {}, Reason(ec.default_error_condition().value(), folder) };
    const stdfs::path part = folder / (name + ".part");
    errno = 0;
#ifdef _WIN32
    std::FILE* file = nullptr;
    _wfopen_s(&file, part.c_str(), L"wb");
#else
    std::FILE* const file = std::fopen(part.c_str(), "wb");
#endif
    if (!file)
        return { {}, Reason(errno, folder) };
    const bool wrote = std::fwrite(bytes.data(), 1, bytes.size(), file) == bytes.size() && std::fflush(file) == 0;
    int error = errno;
    if (std::fclose(file) != 0 || !wrote) {
        if (wrote)
            error = errno;
        stdfs::remove(part, ec);
        return { {}, Reason(error, folder) };
    }
    stdfs::path target = replace;
    for (int i = 1; target.empty(); i++) {
        const stdfs::path next = folder / (name + (i > 1 ? "-" + std::to_string(i) : std::string()) + ".zip");
        if (!stdfs::exists(next, ec))
            target = next;
    }
    ec.clear();
    stdfs::rename(part, target, ec);
    if (ec) {
        error = ec.default_error_condition().value();
        stdfs::remove(part, ec);
        return { {}, Reason(error, folder) };
    }
    return { target, {} };
}

std::string PackVersions(const stdfs::path& folder)
{
    // The folder the game was given is packs/hd or packs/creatures, a part's
    // is packs/hd/areas; what is installed is said in packs/<part>.json.
    std::vector<std::string> parts;
    const std::string own = Shown(folder.filename());
    std::error_code ec;
    for (stdfs::directory_iterator at(folder.parent_path(), ec), end; !ec && !own.empty() && at != end; at.increment(ec)) {
        std::string json;
        if (at->path().extension() != ".json" || !ReadFile(at->path(), &json))
            continue;
        const std::string where = Value(json, "folder");
        if (where != own && where.compare(0, own.size() + 1, own + "/") != 0)
            continue;
        const std::string id = Value(json, "id");
        const std::string version = Value(json, "version");
        if (!id.empty() && !version.empty())
            parts.push_back(id + " " + version);
    }
    std::sort(parts.begin(), parts.end());
    std::string out;
    for (const std::string& part : parts)
        out += (out.empty() ? "" : ", ") + part;
    return out;
}

}

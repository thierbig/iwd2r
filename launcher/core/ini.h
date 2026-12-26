// One INI file, edited in place: comments, order, unknown keys and line ends
// stay as they are. Values are the bytes the engine reads (files.h,
// ToGamePath), not UTF-8.
#pragma once

#include "launcher/core/files.h"

#include <optional>
#include <string>
#include <vector>

namespace launcher {

class IniFile {
public:
    // False when the file cannot be read; the object is then empty.
    bool Load(const stdfs::path& path);
    void Parse(const std::string& data);
    std::string Text() const;
    bool Save(const stdfs::path& path) const;

    // The first pair with this name counts, as it does for the engine.
    std::optional<std::string> Get(const std::string& section, const std::string& key) const;
    int GetInt(const std::string& section, const std::string& key, int fallback) const;
    void Set(const std::string& section, const std::string& key, const std::string& value);
    void Remove(const std::string& section, const std::string& key);

private:
    // The line of the pair, or the number of lines; end is where a new pair of
    // the section belongs (0 when there is no such section).
    size_t FindLine(const std::string& section, const std::string& key, size_t& end) const;

    std::vector<std::string> m_lines;
    std::string m_lineEnd = "\r\n";
};

}

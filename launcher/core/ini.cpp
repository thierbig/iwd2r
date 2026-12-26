#include "launcher/core/ini.h"

#include <cstdlib>

namespace launcher {

namespace {

    bool Comment(const std::string& line)
    {
        return line.empty() || line[0] == ';' || line[0] == '#';
    }

    // The section's name when the line is a "[name]" header.
    std::optional<std::string> Header(const std::string& raw)
    {
        const std::string line = Trim(raw);
        const size_t close = line.find(']');
        if (line.empty() || line[0] != '[' || close == std::string::npos)
            return std::nullopt;
        return Trim(line.substr(1, close - 1));
    }

}

void IniFile::Parse(const std::string& data)
{
    m_lines.clear();
    const size_t first = data.find('\n');
    m_lineEnd = (first != std::string::npos && (first == 0 || data[first - 1] != '\r')) ? "\n" : "\r\n";
    size_t pos = 0;
    while (pos < data.size()) {
        size_t next = data.find('\n', pos);
        size_t end = next == std::string::npos ? data.size() : next;
        next = next == std::string::npos ? data.size() : next + 1;
        if (end > pos && data[end - 1] == '\r')
            --end;
        m_lines.push_back(data.substr(pos, end - pos));
        pos = next;
    }
}

bool IniFile::Load(const stdfs::path& path)
{
    std::string data;
    const bool good = ReadWholeFile(path, data, 4u * 1024u * 1024u);
    Parse(good ? data : std::string());
    return good;
}

std::string IniFile::Text() const
{
    std::string data;
    for (const std::string& line : m_lines)
        data += line + m_lineEnd;
    return data;
}

bool IniFile::Save(const stdfs::path& path) const
{
    return WriteFileSafely(path, Text());
}

size_t IniFile::FindLine(const std::string& section, const std::string& key, size_t& end) const
{
    end = 0;
    bool inside = false;
    for (size_t i = 0; i < m_lines.size(); ++i) {
        if (const std::optional<std::string> name = Header(m_lines[i])) {
            inside = EqualsNoCase(*name, section);
            if (inside && end == 0)
                end = i + 1;
            continue;
        }
        const std::string line = Trim(m_lines[i]);
        if (!inside || Comment(line))
            continue;
        end = i + 1;
        const size_t equals = line.find('=');
        if (equals != std::string::npos && EqualsNoCase(Trim(line.substr(0, equals)), key))
            return i;
    }
    return m_lines.size();
}

std::optional<std::string> IniFile::Get(const std::string& section, const std::string& key) const
{
    size_t end = 0;
    const size_t line = FindLine(section, key, end);
    if (line == m_lines.size())
        return std::nullopt;
    return Trim(m_lines[line].substr(m_lines[line].find('=') + 1));
}

int IniFile::GetInt(const std::string& section, const std::string& key, int fallback) const
{
    const std::optional<std::string> text = Get(section, key);
    if (!text || text->empty())
        return fallback;
    char* end = nullptr;
    const long value = std::strtol(text->c_str(), &end, 10);
    return end == text->c_str() ? fallback : static_cast<int>(value);
}

void IniFile::Set(const std::string& section, const std::string& key, const std::string& value)
{
    size_t end = 0;
    const size_t line = FindLine(section, key, end);
    if (line != m_lines.size()) {
        // The key keeps its own spelling.
        m_lines[line] = m_lines[line].substr(0, m_lines[line].find('=') + 1) + value;
        return;
    }
    if (end == 0) {
        if (!m_lines.empty() && !Trim(m_lines.back()).empty())
            m_lines.emplace_back();
        m_lines.push_back("[" + section + "]");
        end = m_lines.size();
    }
    m_lines.insert(m_lines.begin() + static_cast<std::ptrdiff_t>(end), key + "=" + value);
}

void IniFile::Remove(const std::string& section, const std::string& key)
{
    size_t end = 0;
    for (size_t line = FindLine(section, key, end); line != m_lines.size(); line = FindLine(section, key, end))
        m_lines.erase(m_lines.begin() + static_cast<std::ptrdiff_t>(line));
}

}

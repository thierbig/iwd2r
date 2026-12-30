// Internal: writes a zip file in memory (deflate, UTF-8 names), for the bug
// report (platform/bug_report.h).
#pragma once

#include <cstdint>
#include <string>

namespace platform {

class ZipFile {
public:
    // name with forward slashes. packed: the data is compressed already (a
    // PNG) and is stored as it is.
    void Add(const std::string& name, const std::string& data, bool packed = false);
    // The whole file.
    std::string Finish() const;

private:
    std::string m_files;
    std::string m_list;
    uint32_t m_count = 0;
};

}

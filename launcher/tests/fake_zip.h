// Writes small ZIP files for the tests, wrong ones too.
#pragma once

#include <cstdint>
#include <string>
#include <vector>

namespace launcher_tests {

struct ZipFile {
    std::string name; // a folder when it ends in a slash
    std::string data;
    bool pack = true;
    uint32_t mode = 0; // Unix's, with the kind of file: 0120777 is a link
    int flags = 0;
    int64_t sayCrc = -1; // instead of the right one
    int64_t saySize = -1;
};

std::string MakeZip(const std::vector<ZipFile>& files, const std::string& comment = {});

}

#include "platform/game_archive.h"

#include "platform/fs.h"

#include <cctype>
#include <fstream>
#include <zlib.h>

namespace platform::game_archive {

namespace {

    using Bytes = std::vector<unsigned char>;

    // No file of the game is nearly as large.
    constexpr uint64_t kLargest = 64u << 20;

    uint32_t Number(const Bytes& from, size_t at, int bytes)
    {
        uint32_t value = 0;
        for (int i = 0; i < bytes; i++)
            value |= static_cast<uint32_t>(from[at + static_cast<size_t>(i)]) << (8 * i);
        return value;
    }

    // size bytes from at on; empty when there are fewer.
    Bytes Part(std::ifstream& file, uint64_t at, uint64_t size)
    {
        if (!file || size == 0 || size > kLargest)
            return {};
        Bytes out(static_cast<size_t>(size));
        file.seekg(static_cast<std::streamoff>(at));
        file.read(reinterpret_cast<char*>(out.data()), static_cast<std::streamsize>(size));
        return file ? out : Bytes();
    }

    bool Starts(const Bytes& with, const char* text)
    {
        const std::string wanted(text);
        return with.size() >= wanted.size() && std::string(with.begin(), with.begin() + static_cast<std::ptrdiff_t>(wanted.size())) == wanted;
    }

    // A mosaic or an animation packed with zlib behind a header of 12 bytes,
    // the last four its size.
    Bytes Unpacked(Bytes file)
    {
        if (!(Starts(file, "MOSCV1  ") || Starts(file, "BAMCV1  ")) || file.size() <= 12)
            return file;
        uLongf size = Number(file, 8, 4);
        if (size == 0 || size > kLargest)
            return {};
        Bytes out(size);
        if (uncompress(out.data(), &size, file.data() + 12, static_cast<uLong>(file.size() - 12)) != Z_OK || size != out.size())
            return {};
        return out;
    }

    std::string Name(const Bytes& from, size_t at, size_t length)
    {
        std::string out;
        for (size_t i = at; i < at + length && from[i] != 0; i++)
            out += static_cast<char>(std::toupper(from[i]));
        return out;
    }

    std::ifstream Open(const std::string& path) { return std::ifstream(fs::Resolve(path.c_str()), std::ios::binary); }

}

Bytes Read(const std::string& name, uint16_t type)
{
    std::ifstream keyFile = Open("chitin.key");
    keyFile.seekg(0, std::ios::end);
    const std::streamoff length = keyFile ? static_cast<std::streamoff>(keyFile.tellg()) : 0;
    const Bytes key = length > 0 ? Part(keyFile, 0, static_cast<uint64_t>(length)) : Bytes();
    if (key.size() < 24 || !Starts(key, "KEY V1  "))
        return {};
    const uint64_t archives = Number(key, 8, 4);
    const uint64_t files = Number(key, 12, 4);
    const uint64_t archivesAt = Number(key, 16, 4);
    const uint64_t filesAt = Number(key, 20, 4);
    if (archivesAt + archives * 12 > key.size() || filesAt + files * 14 > key.size())
        return {};

    for (uint64_t i = 0; i < files; i++) {
        const size_t at = static_cast<size_t>(filesAt + i * 14);
        if (Number(key, at + 8, 2) != type || Name(key, at, 8) != name)
            continue;
        const uint32_t where = Number(key, at + 10, 4);
        if (where >> 20 >= archives)
            return {};
        const size_t archive = static_cast<size_t>(archivesAt) + (where >> 20) * 12;
        const size_t nameAt = Number(key, archive + 4, 4);
        const size_t nameLength = Number(key, archive + 8, 2);
        if (nameAt + nameLength > key.size())
            return {};
        const std::string path = Name(key, nameAt, nameLength);
        for (const char* folder : { "", "CD1\\", "CD2\\" }) {
            std::ifstream file = Open(folder + path);
            const Bytes head = Part(file, 0, 20);
            if (!Starts(head, "BIFFV1  "))
                continue;
            const uint64_t count = Number(head, 8, 4);
            const Bytes table = Part(file, Number(head, 16, 4), count * 16);
            for (size_t entry = 0; entry + 16 <= table.size(); entry += 16) {
                if ((Number(table, entry, 4) & 0x3FFF) == (where & 0x3FFF))
                    return Unpacked(Part(file, Number(table, entry + 4, 4), Number(table, entry + 8, 4)));
            }
        }
        return {};
    }
    return {};
}

}

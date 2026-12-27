// Test helpers: creature pack files (platform/creature_pack.h) made in memory
// and a folder for them. Header-only.
#pragma once

#include <catch2/catch_test_macros.hpp>

#include "platform/creature_pack.h"

#include <chrono>
#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <string>
#include <system_error>
#include <vector>

#include <zlib.h>

namespace creature_pack_files {

struct Frame {
    int width1;
    int height1;
    int centerX1;
    int centerY1;
    int width;
    int height;
    int centerX;
    int centerY;
    std::vector<uint8_t> image; // width * height, three planes for "I2C2"; empty: none
};

inline void Put(std::vector<uint8_t>* out, uint32_t value, int bytes)
{
    for (int i = 0; i < bytes; i++)
        out->push_back(static_cast<uint8_t>(value >> 8 * i & 0xFF));
}

// The bytes of an .I2C file, as pipeline/pack_creatures.py ("I2C1") and
// pipeline/i2c2.py ("I2C2") write them.
inline std::vector<uint8_t> File(uint8_t transparent, const std::vector<Frame>& frames, char kind = '1', uint32_t scale = 4)
{
    std::vector<uint8_t> out = { 'I', '2', 'C', static_cast<uint8_t>(kind) };
    Put(&out, static_cast<uint32_t>(frames.size()), 2);
    Put(&out, scale, 2);
    Put(&out, transparent, 4);
    std::vector<uint8_t> data;
    for (const Frame& f : frames) {
        std::vector<uint8_t> z(f.image.empty() ? 0 : compressBound(static_cast<uLong>(f.image.size())));
        uLongf n = static_cast<uLongf>(z.size());
        if (!z.empty())
            REQUIRE(compress(z.data(), &n, f.image.data(), static_cast<uLong>(f.image.size())) == Z_OK);
        for (const int v : { f.width1, f.height1, f.centerX1, f.centerY1, f.width, f.height, f.centerX, f.centerY })
            Put(&out, static_cast<uint32_t>(v), 2);
        Put(&out, static_cast<uint32_t>(12 + 28 * frames.size() + data.size()), 4);
        Put(&out, static_cast<uint32_t>(n), 4);
        Put(&out, 0, 4);
        data.insert(data.end(), z.begin(), z.begin() + static_cast<ptrdiff_t>(n));
    }
    out.insert(out.end(), data.begin(), data.end());
    return out;
}

// A pack folder of its own; at the end the pack is unset and it is removed.
class Folder {
public:
    Folder()
        : m_path(std::filesystem::temp_directory_path()
              / ("iwd2r-creature-pack-" + std::to_string(std::chrono::steady_clock::now().time_since_epoch().count())))
    {
        std::filesystem::create_directory(m_path);
    }
    ~Folder()
    {
        platform::creature_pack::SetFolder("");
        std::error_code ignored;
        std::filesystem::remove_all(m_path, ignored);
    }
    Folder(const Folder&) = delete;
    Folder& operator=(const Folder&) = delete;

    void Write(const std::string& name, const std::vector<uint8_t>& bytes) const
    {
        std::ofstream out(m_path / name, std::ios::binary);
        out.write(reinterpret_cast<const char*>(bytes.data()), static_cast<std::streamsize>(bytes.size()));
        REQUIRE(out.good());
    }
    // With forward slashes, as a drive letter path may be written in the INI.
    std::string Name() const { return m_path.generic_string(); }

private:
    std::filesystem::path m_path;
};

} // namespace creature_pack_files

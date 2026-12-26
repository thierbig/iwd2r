// SHA-256 (FIPS 180-4), to prove that a copied file is the file it came from.
#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <string>

namespace launcher {

class Sha256 {
public:
    Sha256();
    void Add(const void* data, size_t size);
    // Lower-case hexadecimal, 64 characters. The object is spent afterwards.
    std::string Finish();

private:
    void Block(const unsigned char* data);

    std::array<uint32_t, 8> m_state;
    std::array<unsigned char, 64> m_buffer;
    size_t m_used = 0;
    uint64_t m_total = 0;
};

std::string Sha256Of(const std::string& data);

}

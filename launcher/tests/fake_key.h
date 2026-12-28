// A key pair of the tests' own, made anew each time from a number.
#pragma once

#include "monocypher-ed25519.h"

#include <cstdint>
#include <cstring>
#include <string>

namespace launcher_tests {

inline std::string Hex(const uint8_t* bytes, size_t size)
{
    std::string text;
    for (size_t i = 0; i < size; ++i) {
        text += "0123456789abcdef"[bytes[i] >> 4];
        text += "0123456789abcdef"[bytes[i] & 15];
    }
    return text;
}

struct Key {
    uint8_t secret[64];
    uint8_t shown[32];

    explicit Key(uint8_t start)
    {
        uint8_t seed[32];
        std::memset(seed, start, sizeof(seed));
        crypto_ed25519_key_pair(secret, shown, seed);
    }
    std::string Public() const { return Hex(shown, sizeof(shown)); }
    std::string Sign(const std::string& list) const
    {
        uint8_t signature[64];
        crypto_ed25519_sign(signature, secret, reinterpret_cast<const uint8_t*>(list.data()), list.size());
        return "iwd2r-signature-1 " + Hex(signature, sizeof(signature)) + "\n" + list;
    }
};

}

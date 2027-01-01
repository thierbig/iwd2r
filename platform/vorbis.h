// Ogg Vorbis sounds: what mods made for the Enhanced Editions ship under the
// name of a WAV file (src/CResWave.cpp). The decoder is stb_vorbis, which comes
// with miniaudio.
#pragma once

#include <cstddef>
#include <cstdint>

namespace platform::vorbis {

// Longer sounds are refused: nobody speaks that long, and the whole sound is
// decoded at once.
inline constexpr uint32_t kLargest = 64u << 20;

struct Info {
    int channels = 0; // 1 or 2; more are mixed down to 2
    int rate = 0;
    uint32_t bytes = 0; // decoded, 16-bit samples
};

// Only the first four bytes, which every Ogg file has.
bool IsOgg(const void* data);
// Reads the headers and the length. False for what can't be decoded.
bool Look(const void* data, size_t size, Info* info);
// Writes exactly info.bytes; where the file is damaged or ends early, silence.
void Decode(const void* data, size_t size, const Info& info, void* to);

}

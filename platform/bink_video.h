// The picture of the original game's movies: Bink Video, revision "i".
//
// Written from the descriptions of the format at
// https://wiki.multimedia.cx/index.php/Bink_Video and in the articles at
// https://codecs.multimedia.cx/category/bink/. A plane (brightness, then two
// of colour at half the size) is made of 8x8 blocks of ten kinds. What the
// blocks need comes in nine streams of values (Streams in the .cpp), refilled
// before a row of blocks when they are used up, with the coefficients of the
// blocks' transforms and residues in between.
#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace platform::bink {

struct Plane {
    int width = 0;
    int height = 0;
    size_t stride = 0;
    std::vector<uint8_t> pixels;
};

class VideoDecoder {
public:
    VideoDecoder(int width, int height, bool grey, bool alpha);
    // One frame, on top of the one before. False at damaged data: Current
    // stays the last whole picture then.
    bool Decode(const uint8_t* packet, size_t bytes);
    // Brightness and the two colour planes (Y, U, V) of the last picture.
    const std::array<Plane, 3>& Current() const { return m_planes[m_current]; }

private:
    int m_width;
    int m_height;
    bool m_grey;
    bool m_alpha;
    size_t m_current = 0;
    std::array<std::array<Plane, 3>, 2> m_planes;
};

// The picture as XRGB8888, width x height without gaps: BT.601 with
// brightness from 16 to 235.
void ToRgb(const std::array<Plane, 3>& planes, uint32_t* out);

}

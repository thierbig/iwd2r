// The sound of the original game's movies (Bink Audio with the cosine
// transform). Format: https://wiki.multimedia.cx/index.php/Bink_Audio
#pragma once

#include <array>
#include <complex>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace platform::bink {

class AudioDecoder {
public:
    // channels: 1 or 2.
    AudioDecoder(int rate, int channels);
    // Adds one packet's samples to out, interleaved, 1.0 being full scale.
    // False at damaged data; what came before it is added.
    bool Decode(const uint8_t* packet, size_t bytes, std::vector<float>* out);

private:
    void Transform(float* samples);

    size_t m_channels;
    size_t m_length; // samples of a block for each channel
    size_t m_overlap; // of them shared with the next block
    bool m_first = true;
    float m_scale;
    std::array<float, 96> m_steps {};
    std::vector<size_t> m_bands; // the coefficient after each band's last
    std::vector<float> m_tail; // the end of the last block, interleaved
    std::vector<float> m_block;
    std::vector<std::complex<float>> m_turns; // e^(i pi k / 2N)
    std::vector<std::complex<float>> m_wave;
};

}

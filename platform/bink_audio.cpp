#include "platform/bink_audio.h"

#include "platform/bink_bits.h"

#include <algorithm>
#include <cmath>
#include <utility>

namespace platform::bink {

namespace {

    // The upper ends of the ear's critical bands, in Hz.
    const int kCritical[] = { 100, 200, 300, 400, 510, 630, 770, 920, 1080, 1270, 1480, 1720, 2000, 2320, 2700, 3150, 3700, 4400, 5300, 6400, 7700, 9500, 12000, 15500, 24500 };
    // Groups of eight coefficients that share a width.
    const uint8_t kRuns[] = { 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14, 15, 16, 32, 64 };
    const double kPi = 3.14159265358979323846;

    // The first two coefficients: 5 bits of exponent, 23 of value, a sign.
    float ReadFloat(BitReader& bits)
    {
        const int power = static_cast<int>(bits.Get(5));
        const float value = std::ldexp(static_cast<float>(bits.Get(23)), power - 23);
        return bits.Bit() ? -value : value;
    }

}

AudioDecoder::AudioDecoder(int rate, int channels)
    : m_channels(channels == 1 ? 1 : 2)
    , m_length(rate < 22050 ? 512 : rate < 44100 ? 1024
                                                 : 2048)
    , m_overlap(m_length / 16)
    , m_scale(static_cast<float>(2.0 / (std::sqrt(static_cast<double>(m_length)) * 32768.0)))
{
    for (size_t i = 0; i < m_steps.size(); i++)
        m_steps[i] = static_cast<float>(std::pow(10.0, static_cast<double>(i) * 0.0664)) * m_scale;
    const size_t half = (static_cast<size_t>(rate) + 1) / 2;
    m_bands.push_back(2);
    for (const int hz : kCritical) {
        if (static_cast<size_t>(hz) >= half)
            break;
        m_bands.push_back(static_cast<size_t>(hz) * m_length / half & ~static_cast<size_t>(1));
    }
    m_bands.push_back(m_length);
    m_tail.resize(m_overlap * m_channels);
    m_block.resize(m_length);
    m_wave.resize(m_length);
    for (size_t k = 0; k < m_length * 2; k++) {
        const double at = kPi * static_cast<double>(k) / static_cast<double>(m_length * 2);
        m_turns.emplace_back(static_cast<float>(std::cos(at)), static_cast<float>(std::sin(at)));
    }
}

// The inverse cosine transform, y[n] = x[0] + sum of x[k] cos(pi k (2n+1) / 2N),
// through a complex Fourier transform of the same length: the even samples
// come out in order from the front, the odd ones from the back.
void AudioDecoder::Transform(float* x)
{
    const size_t n = m_length;
    m_wave[0] = x[0];
    for (size_t k = 1; k < n; k++)
        m_wave[k] = 0.5f * m_turns[k] * std::complex<float>(x[k], -x[n - k]);
    for (size_t i = 1, j = 0; i < n; i++) {
        size_t bit = n >> 1;
        for (; (j & bit) != 0; bit >>= 1)
            j ^= bit;
        j |= bit;
        if (i < j)
            std::swap(m_wave[i], m_wave[j]);
    }
    for (size_t half = 1; half < n; half *= 2) {
        // A turn of pi k / half is entry 2N / half * k of the table.
        const size_t step = 2 * n / half;
        for (size_t k = 0; k < half; k++) {
            const float c = m_turns[k * step].real();
            const float s = m_turns[k * step].imag();
            for (size_t at = k; at < n; at += half * 2) {
                const std::complex<float> a = m_wave[at];
                const std::complex<float> b = m_wave[at + half];
                const std::complex<float> t(b.real() * c - b.imag() * s, b.real() * s + b.imag() * c);
                m_wave[at] = a + t;
                m_wave[at + half] = a - t;
            }
        }
    }
    for (size_t i = 0; i < n / 2; i++) {
        x[i * 2] = m_wave[i].real();
        x[i * 2 + 1] = m_wave[n - 1 - i].real();
    }
}

bool AudioDecoder::Decode(const uint8_t* packet, size_t bytes, std::vector<float>* out)
{
    BitReader bits(packet, bytes);
    // How much the packet decodes to; the blocks say it as well.
    bits.Skip(32);
    // The rest of the packet's last 32 bits is padding.
    while (bits.Left() >= 32) {
        const size_t base = out->size();
        out->resize(base + m_length * m_channels);
        bits.Skip(2);
        for (size_t channel = 0; channel < m_channels; channel++) {
            std::vector<float>& x = m_block;
            x[0] = ReadFloat(bits) * m_scale;
            x[1] = ReadFloat(bits) * m_scale;
            std::array<float, 26> steps {};
            for (size_t band = 0; band + 1 < m_bands.size(); band++)
                steps[band] = m_steps[std::min<size_t>(bits.Get(8), m_steps.size() - 1)];
            size_t band = 0;
            for (size_t i = 2; i < m_length;) {
                const size_t groups = bits.Bit() ? kRuns[bits.Get(4)] : 1;
                const size_t end = std::min(i + groups * 8, m_length);
                const unsigned width = bits.Get(4);
                for (; i < end; i++) {
                    while (band + 2 < m_bands.size() && i >= m_bands[band + 1])
                        band++;
                    float value = width != 0 ? static_cast<float>(bits.Get(width)) : 0.0f;
                    if (value != 0.0f && bits.Bit())
                        value = -value;
                    x[i] = value * steps[band];
                }
            }
            if (bits.Failed()) {
                out->resize(base);
                return false;
            }
            Transform(x.data());
            float* const to = out->data() + base + channel;
            for (size_t i = 0; i < m_length; i++)
                to[i * m_channels] = x[i];
        }
        float* const block = out->data() + base;
        const size_t shared = m_overlap * m_channels;
        if (!m_first) {
            for (size_t i = 0; i < shared; i++) {
                const float in = static_cast<float>(i) / static_cast<float>(shared);
                block[i] = m_tail[i] * (1.0f - in) + block[i] * in;
            }
        }
        m_first = false;
        const size_t whole = m_length * m_channels - shared;
        std::copy_n(block + whole, shared, m_tail.begin());
        out->resize(base + whole);
        bits.Align();
    }
    return !bits.Failed();
}

}

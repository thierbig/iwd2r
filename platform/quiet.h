// Mute In Background (Program Options, an iwd2r key, off by default): no sound
// while another window is in front. The sounds go on unheard, so nothing in the
// game waits for them.
#pragma once

#include <atomic>
#include <cstddef>

namespace platform::quiet {

inline std::atomic<bool> g_option { false };
inline std::atomic<bool> g_behind { false };

inline void SetOn(bool on) { g_option = on; }
// The window lost or got the focus.
inline void SetBehind(bool behind) { g_behind = behind; }
inline bool Now() { return g_option && g_behind; }

// The mixed sound on its way to the device. The volume goes down and up over
// one call, so that it doesn't click.
class Fader {
public:
    void Process(float* samples, size_t frames, size_t channels, bool quiet)
    {
        const float to = quiet ? 0.0f : 1.0f;
        if (m_volume == 1.0f && to == 1.0f)
            return;
        const float from = m_volume;
        for (size_t f = 0; f < frames; f++) {
            const float volume = from + (to - from) * static_cast<float>(f + 1) / static_cast<float>(frames);
            for (size_t c = 0; c < channels; c++)
                samples[f * channels + c] *= volume;
        }
        if (frames != 0)
            m_volume = to;
    }

private:
    float m_volume = 1.0f;
};

}

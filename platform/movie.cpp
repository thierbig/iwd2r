#define NOMINMAX
#include "platform/movie.h"
#include "platform/affinity.h"

#include "platform/bink_audio.h"
#include "platform/bink_file.h"
#include "platform/bink_video.h"
#include "platform/dsound_shim.h"
#include "platform/fs.h"
#include "platform/present.h"
#include "platform/present_backend.h"

#include "third_party/pl_mpeg/pl_mpeg.h"

#include <algorithm>
#include <cctype>
#include <chrono>
#include <climits>
#include <cmath>
#include <condition_variable>
#include <cstdio>
#include <cstring>
#include <deque>
#include <filesystem>
#include <memory>
#include <mutex>
#include <optional>
#include <thread>
#include <utility>

namespace platform::movie {

namespace {

    using Clock = std::chrono::steady_clock;

    // What the engine reads of a BINK (CBaldurProjector.h).
    struct Bink {
        unsigned int width = 0;
        unsigned int height = 0;
        unsigned int frames = 0;
        unsigned int frame_num = 0;
    };

    // Pictures decoded ahead: 8 MB each at 1080p.
    const size_t kAhead = 6;
    const DWORD kChannels = 2;
    const DWORD kFrameBytes = kChannels * 2;
    const double kSoundAhead = 0.8; // seconds of sound written ahead of the play cursor
    const uint32_t kRgb = 0xFFFFFFu;

    std::string g_folder;
    int g_originals = 0; // SetOriginals
    IDirectSound* g_directSound = nullptr;

    std::string Upper(std::string s)
    {
        for (char& c : s)
            c = static_cast<char>(std::toupper(static_cast<unsigned char>(c)));
        return s;
    }

    // The file for the engine's path (".../CD2/Data/Intro.mve"): the pack's, or
    // without a pack the game's own; "" for a movie that is skipped.
    std::string FileFor(const char* path)
    {
        std::string name = path ? path : "";
        const size_t slash = name.find_last_of("\\/:");
        if (slash != std::string::npos)
            name = name.substr(slash + 1);
        name = Upper(name.substr(0, name.find('.')));
        if (g_folder.empty()) {
            const bool logo = name == "BISLOGO" || name == "WOTC" || name == "NVIDIA";
            return name.empty() || g_originals < (logo ? 2 : 1) ? "" : fs::Resolve(path);
        }
        name += ".MPG";
        std::error_code failed;
        const std::filesystem::path folder = std::filesystem::path(g_folder) / "movies";
        for (std::filesystem::directory_iterator at(folder, failed), end; !failed && at != end; at.increment(failed)) {
            if (Upper(at->path().filename().string()) == name)
                return at->path().string();
        }
        return "";
    }

    // A movie's file, read by the player's worker.
    class Film {
    public:
        virtual ~Film() = default;
        virtual bool Open(const std::string& file) = 0;
        virtual int Width() const = 0;
        virtual int Height() const = 0;
        virtual double Rate() const = 0; // pictures a second
        virtual int SoundRate() const = 0; // 0: silent
        // The next picture and its time in seconds; null after the last.
        virtual std::shared_ptr<Picture> NextPicture(double* time) = 0;
        // The next samples, left and right in turn: how many of each, at most
        // kSoundPiece; 0 after the last.
        virtual unsigned int NextSound(const float** samples) = 0;
    };

    const unsigned int kSoundPiece = PLM_AUDIO_SAMPLES_PER_FRAME;

    std::shared_ptr<Picture> EmptyPicture(int width, int height)
    {
        auto picture = std::make_shared<Picture>();
        picture->width = width;
        picture->height = height;
        picture->pixels.resize(static_cast<size_t>(width) * static_cast<size_t>(height));
        return picture;
    }

    // The HD pack's: MPEG-1 with MP2 sound.
    class PackFilm : public Film {
    public:
        ~PackFilm() override
        {
            if (m_plm)
                plm_destroy(m_plm);
        }

        bool Open(const std::string& file) override
        {
            m_plm = plm_create_with_filename(file.c_str());
            if (!m_plm || !plm_has_headers(m_plm))
                return false;
            plm_set_loop(m_plm, FALSE);
            return true;
        }

        int Width() const override { return plm_get_width(m_plm); }
        int Height() const override { return plm_get_height(m_plm); }
        double Rate() const override { return plm_get_framerate(m_plm); }
        int SoundRate() const override { return plm_get_num_audio_streams(m_plm) > 0 ? plm_get_samplerate(m_plm) : 0; }

        std::shared_ptr<Picture> NextPicture(double* time) override
        {
            plm_frame_t* const frame = plm_decode_video(m_plm);
            if (!frame)
                return nullptr;
            auto picture = EmptyPicture(Width(), Height());
            plm_frame_to_bgra(frame, reinterpret_cast<uint8_t*>(picture->pixels.data()), picture->width * 4);
            *time = frame->time;
            return picture;
        }

        unsigned int NextSound(const float** samples) override
        {
            const plm_samples_t* const in = plm_decode_audio(m_plm);
            if (!in)
                return 0;
            *samples = in->interleaved;
            return in->count;
        }

    private:
        plm_t* m_plm = nullptr;
    };

    // The original game's: Bink. A damaged file ends at the damage.
    class OriginalFilm : public Film {
    public:
        bool Open(const std::string& file) override
        {
            if (!m_file.Open(std::filesystem::path(file)))
                return false;
            m_name = file;
            const bink::Header& head = m_file.Head();
            m_video = std::make_unique<bink::VideoDecoder>(head.width, head.height, head.grey, head.alpha);
            if (head.soundRate > 0)
                m_audio = std::make_unique<bink::AudioDecoder>(head.soundRate, head.soundChannels);
            return true;
        }

        int Width() const override { return m_file.Head().width; }
        int Height() const override { return m_file.Head().height; }
        double Rate() const override { return static_cast<double>(m_file.Head().rate) / m_file.Head().per; }
        int SoundRate() const override { return m_file.Head().soundRate; }

        std::shared_ptr<Picture> NextPicture(double* time) override
        {
            if (m_picture >= m_file.Frames())
                return nullptr;
            if (!m_file.ReadPicture(m_picture, &m_packet) || !m_video->Decode(m_packet.data(), m_packet.size())) {
                std::fprintf(stderr, "iwd2r: %s is damaged at picture %d; the movie ends there\n", m_name.c_str(), m_picture);
                m_picture = m_file.Frames();
                return nullptr;
            }
            auto picture = EmptyPicture(Width(), Height());
            bink::ToRgb(m_video->Current(), picture->pixels.data());
            *time = m_picture++ / Rate();
            return picture;
        }

        // The sound comes in the frames' packets, ahead of their pictures.
        unsigned int NextSound(const float** samples) override
        {
            const size_t channels = static_cast<size_t>(m_file.Head().soundChannels);
            if (!m_audio)
                return 0;
            while (m_decodedAt == m_decoded.size()) {
                m_decoded.clear();
                m_decodedAt = 0;
                if (m_soundFrame >= m_file.Frames())
                    return 0;
                if (!m_file.ReadSound(m_soundFrame, &m_packet) || (!m_packet.empty() && !m_audio->Decode(m_packet.data(), m_packet.size(), &m_decoded)))
                    m_soundFrame = m_file.Frames();
                else
                    m_soundFrame++;
            }
            const size_t count = std::min<size_t>((m_decoded.size() - m_decodedAt) / channels, kSoundPiece);
            m_piece.resize(count * kChannels);
            for (size_t i = 0; i < count * kChannels; i++)
                m_piece[i] = m_decoded[m_decodedAt + i * channels / kChannels];
            m_decodedAt += count * channels;
            *samples = m_piece.data();
            return static_cast<unsigned int>(count);
        }

    private:
        std::string m_name;
        bink::File m_file;
        std::unique_ptr<bink::VideoDecoder> m_video;
        std::unique_ptr<bink::AudioDecoder> m_audio;
        std::vector<uint8_t> m_packet;
        int m_picture = 0;
        int m_soundFrame = 0;
        std::vector<float> m_decoded;
        size_t m_decodedAt = 0;
        std::vector<float> m_piece;
    };

    class Player {
    public:
        ~Player()
        {
            {
                std::lock_guard<std::mutex> lock(m_mutex);
                m_stop = true;
            }
            m_wake.notify_all();
            if (m_worker.joinable())
                m_worker.join();
            if (m_sound) {
                m_sound->Stop();
                m_sound->Release();
            }
        }

        bool Open(std::unique_ptr<Film> film, const std::string& file)
        {
            m_film = std::move(film);
            if (!m_film->Open(file) || m_film->Width() <= 0 || m_film->Height() <= 0)
                return false;
            const int width = m_film->Width();
            const int height = m_film->Height();
            m_rate = m_film->Rate();
            if (!(m_rate > 0.0))
                return false;
            // The engine draws a movie no larger than its screen.
            const SIZE screen = present::ScreenSize();
            const double fit = std::min(static_cast<double>(screen.cx) / width, static_cast<double>(screen.cy) / height);
            bink.width = static_cast<unsigned int>(std::clamp<long>(std::lround(width * fit), 1, std::max<long>(screen.cx, 1)));
            bink.height = static_cast<unsigned int>(std::clamp<long>(std::lround(height * fit), 1, std::max<long>(screen.cy, 1)));
            // Never reached by counting: the player sets frame_num to it at
            // the end, which is what the engine waits for.
            bink.frames = INT_MAX;
            bink.frame_num = 0;
            OpenSound();
            m_worker = std::thread([this] {
                RunAnywhere();
                Work();
            });
            return true;
        }

        // A movie that is skipped, or that the pack has no file for: over at
        // once, so the engine goes on to the next in its list (the studio
        // logos, then the intro).
        void OpenEmpty()
        {
            const SIZE screen = present::ScreenSize();
            bink.width = static_cast<unsigned int>(std::max<long>(screen.cx, 1));
            bink.height = static_cast<unsigned int>(std::max<long>(screen.cy, 1));
            bink.frames = 1;
            bink.frame_num = 1;
            m_ended = true;
        }

        void SetVolume(int volume)
        {
            std::lock_guard<std::mutex> lock(m_mutex);
            m_gain = static_cast<float>(std::clamp(volume, 0, 32767)) / 32767.0f;
        }

        // The picture due now.
        std::shared_ptr<const Picture> Shown()
        {
            std::lock_guard<std::mutex> lock(m_mutex);
            Advance();
            return m_shown;
        }

        bool TakeDue()
        {
            std::lock_guard<std::mutex> lock(m_mutex);
            Advance();
            const bool due = m_index != m_presented;
            m_presented = m_index;
            return due;
        }

        int Index()
        {
            std::lock_guard<std::mutex> lock(m_mutex);
            return m_index;
        }

        // Stops the clock and the sound where they are, and lets them go on.
        void Pause()
        {
            std::lock_guard<std::mutex> lock(m_mutex);
            Advance();
            if (m_paused || m_ended)
                return;
            m_paused = true;
            m_pausedAt = Clock::now();
            if (m_started && m_sound)
                m_sound->Stop();
        }

        void Resume()
        {
            std::lock_guard<std::mutex> lock(m_mutex);
            if (!m_paused)
                return;
            m_paused = false;
            m_start += Clock::now() - m_pausedAt;
            if (m_started && m_sound)
                m_sound->Play(0, 0, DSBPLAY_LOOPING);
        }

        bool Paused()
        {
            std::lock_guard<std::mutex> lock(m_mutex);
            return m_paused;
        }

        // BinkWait: nonzero while the next picture is not due. At the end
        // it is 0 for good, as EngineDeactivated spins on it.
        int Wait()
        {
            std::lock_guard<std::mutex> lock(m_mutex);
            Advance();
            if (m_ended)
                bink.frame_num = bink.frames;
            return m_ended || m_index != m_taken ? 0 : 1;
        }

        std::shared_ptr<const Picture> Take()
        {
            std::lock_guard<std::mutex> lock(m_mutex);
            m_taken = m_index;
            return m_shown;
        }

        Bink bink;
        std::string source; // "" for one that is over at once

    private:
        struct Queued {
            double time = 0.0;
            std::shared_ptr<const Picture> picture;
        };

        // Under m_mutex: shows what is due. The clock starts with the first
        // pictures decoded, together with the sound.
        void Advance()
        {
            if (m_ended || m_paused)
                return;
            const Clock::time_point now = Clock::now();
            if (!m_started) {
                if (m_queue.size() < kAhead && !m_decoded)
                    return;
                m_started = true;
                m_start = now;
                if (m_sound)
                    m_sound->Play(0, 0, DSBPLAY_LOOPING);
            }
            const double at = std::chrono::duration<double>(now - m_start).count();
            bool taken = false;
            while (!m_queue.empty() && m_queue.front().time <= at) {
                m_shown = std::move(m_queue.front().picture);
                m_shownTime = m_queue.front().time;
                m_queue.pop_front();
                m_index++;
                taken = true;
            }
            if (taken)
                m_wake.notify_all();
            if (m_decoded && m_queue.empty() && at >= m_shownTime + 1.0 / m_rate)
                m_ended = true;
        }

        void OpenSound()
        {
            if (!g_directSound || m_film->SoundRate() <= 0)
                return;
            m_soundRate = static_cast<DWORD>(m_film->SoundRate());
            WAVEFORMATEX format = {};
            format.wFormatTag = WAVE_FORMAT_PCM;
            format.nChannels = static_cast<WORD>(kChannels);
            format.nSamplesPerSec = m_soundRate;
            format.wBitsPerSample = 16;
            format.nBlockAlign = static_cast<WORD>(kFrameBytes);
            format.nAvgBytesPerSec = m_soundRate * kFrameBytes;
            DSBUFFERDESC desc = {};
            desc.dwSize = sizeof(desc);
            desc.dwFlags = DSBCAPS_CTRLVOLUME | DSBCAPS_GETCURRENTPOSITION2;
            desc.dwBufferBytes = format.nAvgBytesPerSec * 2;
            desc.lpwfxFormat = &format;
            if (g_directSound->CreateSoundBuffer(&desc, &m_sound, nullptr) != DS_OK)
                m_sound = nullptr;
            m_soundBytes = desc.dwBufferBytes;
            WriteSound(nullptr, m_soundBytes);
            m_soundAt = 0;
            m_soundHeld = 0;
        }

        // bytes of samples (null: silence) at the write position.
        void WriteSound(const short* samples, DWORD bytes)
        {
            if (!m_sound || bytes == 0)
                return;
            LPVOID part1 = nullptr;
            LPVOID part2 = nullptr;
            DWORD size1 = 0;
            DWORD size2 = 0;
            if (m_sound->Lock(m_soundAt, bytes, &part1, &size1, &part2, &size2, 0) != DS_OK)
                return;
            const unsigned char* from = reinterpret_cast<const unsigned char*>(samples);
            if (part1) {
                if (from)
                    std::memcpy(part1, from, size1);
                else
                    std::memset(part1, 0, size1);
            }
            if (part2) {
                if (from)
                    std::memcpy(part2, from + size1, size2);
                else
                    std::memset(part2, 0, size2);
            }
            m_sound->Unlock(part1, size1, part2, size2);
            m_soundAt = (m_soundAt + bytes) % m_soundBytes;
            m_soundHeld += bytes;
        }

        // Worker: keeps kSoundAhead of sound in the ring, then silence.
        void FeedSound()
        {
            if (!m_sound)
                return;
            DWORD play = 0;
            if (m_sound->GetCurrentPosition(&play, nullptr) != DS_OK)
                return;
            const DWORD played = (play + m_soundBytes - m_soundPlay) % m_soundBytes;
            m_soundPlay = play;
            m_soundHeld -= std::min(m_soundHeld, played);
            if (m_soundHeld == 0)
                m_soundAt = play - play % kFrameBytes;
            float gain = 1.0f;
            {
                std::lock_guard<std::mutex> lock(m_mutex);
                gain = m_gain;
            }
            const DWORD want = static_cast<DWORD>(kSoundAhead * m_soundRate) * kFrameBytes;
            short out[kSoundPiece * 2];
            while (m_soundHeld < want) {
                const float* in = nullptr;
                const unsigned int count = m_film->NextSound(&in);
                if (count == 0) {
                    WriteSound(nullptr, want - m_soundHeld);
                    return;
                }
                for (unsigned int i = 0; i < count * kChannels; i++)
                    out[i] = static_cast<short>(std::lround(std::clamp(in[i] * gain, -1.0f, 1.0f) * 32767.0f));
                WriteSound(out, count * kFrameBytes);
            }
        }

        void Work()
        {
            for (;;) {
                FeedSound();
                {
                    std::unique_lock<std::mutex> lock(m_mutex);
                    if (m_stop)
                        return;
                    if (m_decoded || m_queue.size() >= kAhead) {
                        m_wake.wait_for(lock, std::chrono::milliseconds(10));
                        continue;
                    }
                }
                double time = 0.0;
                std::shared_ptr<Picture> picture = m_film->NextPicture(&time);
                std::lock_guard<std::mutex> lock(m_mutex);
                if (picture)
                    m_queue.push_back({ time, std::move(picture) });
                else
                    m_decoded = true;
            }
        }

        std::unique_ptr<Film> m_film; // the worker's, once it runs
        double m_rate = 0.0;

        std::mutex m_mutex;
        std::condition_variable m_wake;
        std::deque<Queued> m_queue;
        std::shared_ptr<const Picture> m_shown;
        double m_shownTime = 0.0;
        int m_index = 0; // pictures shown so far, the one on screen included
        int m_presented = 0;
        int m_taken = 0;
        bool m_started = false;
        bool m_decoded = false;
        bool m_ended = false;
        bool m_paused = false;
        bool m_stop = false;
        float m_gain = 1.0f;
        Clock::time_point m_start;
        Clock::time_point m_pausedAt;

        IDirectSoundBuffer* m_sound = nullptr;
        DWORD m_soundRate = 0;
        DWORD m_soundBytes = 0;
        DWORD m_soundAt = 0; // the write position
        DWORD m_soundPlay = 0; // the play cursor at the last look
        DWORD m_soundHeld = 0; // written and not played yet

        std::thread m_worker;
    };

    // The band's text, in the engine's screen pixels; 0 is no text.
    struct Band {
        RECT rect = {};
        std::vector<uint32_t> pixels;
        bool any = false;
        uint64_t version = 0;
    };

    // The open movie. The engine opens and closes it on its timer's thread
    // and the presenter reads it on the main one.
    std::mutex g_mutex;
    std::shared_ptr<Player> g_player;
    std::shared_ptr<Player> g_held; // paused by Hold, then closed
    std::optional<Clock::time_point> g_focusBack;
    // How long a held picture stays when the engine doesn't open its movie again.
    constexpr std::chrono::seconds kOpensWithin(2);
    Band g_band;

    std::shared_ptr<Player> Open()
    {
        std::lock_guard<std::mutex> lock(g_mutex);
        return g_player;
    }

    std::shared_ptr<Player> Of(const Bink* bink)
    {
        std::shared_ptr<Player> player = Open();
        return player && bink == &player->bink ? player : nullptr;
    }

    void Clear(Band& band)
    {
        band.rect = {};
        band.pixels.clear();
        band.any = false;
        band.version++;
    }

    Bink* __stdcall BinkOpen(const char* name, unsigned int)
    {
        const std::string file = FileFor(name);
        std::shared_ptr<Player> held;
        {
            std::lock_guard<std::mutex> lock(g_mutex);
            held.swap(g_held);
        }
        if (held && !file.empty() && held->source == file) {
            std::shared_ptr<Player> last;
            {
                std::lock_guard<std::mutex> lock(g_mutex);
                last.swap(g_player);
                g_player = held;
                Clear(g_band);
            }
            held->Resume();
            return &held->bink;
        }
        held.reset();
        auto player = std::make_shared<Player>();
        const bool pack = !g_folder.empty();
        std::unique_ptr<Film> film;
        if (pack)
            film = std::make_unique<PackFilm>();
        else
            film = std::make_unique<OriginalFilm>();
        if (file.empty()) {
            player->OpenEmpty();
        } else if (!player->Open(std::move(film), file)) {
            std::fprintf(stderr, "iwd2r: %s%s is not a movie iwd2r can play\n", pack ? "HD Pack: " : "", file.c_str());
            player = std::make_shared<Player>();
            player->OpenEmpty();
        } else {
            player->source = file;
        }
        std::shared_ptr<Player> last;
        std::lock_guard<std::mutex> lock(g_mutex);
        last.swap(g_player);
        g_player = player;
        Clear(g_band);
        return &player->bink;
    }

    void __stdcall BinkClose(Bink* bink)
    {
        std::shared_ptr<Player> last;
        std::lock_guard<std::mutex> lock(g_mutex);
        if (g_player && bink == &g_player->bink) {
            if (g_player->Paused())
                g_held.swap(g_player);
            last.swap(g_player);
            Clear(g_band);
        }
    }

    int __stdcall BinkWait(Bink* bink)
    {
        const auto player = Of(bink);
        return player ? player->Wait() : 0;
    }

    int __stdcall BinkDoFrame(Bink*) { return 0; }

    void __stdcall BinkNextFrame(Bink* bink)
    {
        const auto player = Of(bink);
        if (player && bink->frame_num != bink->frames)
            bink->frame_num = static_cast<unsigned int>(player->Index());
    }

    // The picture at the size the engine was told, on its back buffer: what a
    // screenshot of the frame shows.
    int __stdcall BinkCopyToBuffer(Bink* bink, void* dest, int pitch, unsigned int height, unsigned int x, unsigned int y, unsigned int)
    {
        const auto player = Of(bink);
        const std::shared_ptr<const Picture> picture = player ? player->Take() : nullptr;
        if (!picture || !dest)
            return 1;
        const SIZE screen = present::ScreenSize();
        auto row = [&](LONG at) { return reinterpret_cast<uint32_t*>(static_cast<unsigned char*>(dest) + static_cast<ptrdiff_t>(at) * pitch); };
        std::lock_guard<std::mutex> lock(g_mutex);
        Band& band = g_band;
        const int bandWidth = band.rect.right - band.rect.left;
        const int bandHeight = band.rect.bottom - band.rect.top;
        if (bandWidth > 0 && bandHeight > 0) {
            std::vector<uint32_t> pixels(static_cast<size_t>(bandWidth) * static_cast<size_t>(bandHeight));
            bool any = false;
            for (LONG by = std::max<LONG>(band.rect.top, 0); by < std::min(band.rect.bottom, screen.cy); by++) {
                for (LONG bx = std::max<LONG>(band.rect.left, 0); bx < std::min(band.rect.right, screen.cx); bx++) {
                    const uint32_t p = row(by)[bx];
                    pixels[static_cast<size_t>(by - band.rect.top) * static_cast<size_t>(bandWidth) + static_cast<size_t>(bx - band.rect.left)] = p;
                    any = any || (p & kRgb) != 0 || text::IsTag(text::TagOf(p));
                }
            }
            if (pixels != band.pixels) {
                band.pixels = std::move(pixels);
                band.any = any;
                band.version++;
            }
        }
        for (unsigned int dy = 0; dy < height; dy++) {
            uint32_t* out = row(static_cast<LONG>(y + dy)) + x;
            const uint32_t* in = picture->pixels.data() + static_cast<size_t>(dy) * static_cast<size_t>(picture->height) / height * static_cast<size_t>(picture->width);
            for (unsigned int dx = 0; dx < bink->width; dx++)
                out[dx] = in[static_cast<size_t>(dx) * static_cast<size_t>(picture->width) / bink->width] & kRgb;
        }
        if (band.any) {
            for (int by = 0; by < bandHeight; by++) {
                for (int bx = 0; bx < bandWidth; bx++) {
                    const uint32_t p = band.pixels[static_cast<size_t>(by) * static_cast<size_t>(bandWidth) + static_cast<size_t>(bx)];
                    if ((p & kRgb) != 0)
                        row(band.rect.top + by)[band.rect.left + bx] = p & kRgb;
                }
            }
        }
        return 0;
    }

    int __stdcall BinkDDSurfaceType(void*) { return 0; }
    void __stdcall BinkGetSummary(Bink*, void*) { }
    int __stdcall BinkSetSoundOnOff(Bink*, int) { return 1; }

    void __stdcall BinkSetVolume(Bink* bink, unsigned int, int volume)
    {
        const auto player = Of(bink);
        if (player)
            player->SetVolume(volume);
    }

    char* __stdcall BinkGetError()
    {
        static char none[] = "";
        return none;
    }

    void* __stdcall BinkOpenDirectSound(unsigned int) { return nullptr; }

    int __stdcall BinkSetSoundSystem(void*, UINT_PTR directSound)
    {
        g_directSound = reinterpret_cast<IDirectSound*>(directSound);
        return 1;
    }

    template <typename F>
    void (*Plain(F* f))()
    {
        return reinterpret_cast<void (*)()>(f);
    }

}

bool SetFolder(const std::string& folder)
{
    g_folder.clear();
    std::shared_ptr<Player> held;
    {
        std::lock_guard<std::mutex> lock(g_mutex);
        held.swap(g_held);
    }
    held.reset();
    if (folder.empty())
        return true;
    std::error_code failed;
    for (std::filesystem::directory_iterator at(std::filesystem::path(folder) / "movies", failed), end; !failed && at != end; at.increment(failed)) {
        if (Upper(at->path().extension().string()) == ".MPG") {
            g_folder = folder;
            return true;
        }
    }
    return false;
}

void SetOriginals(int which) { g_originals = which; }

bool Available() { return !g_folder.empty() || g_originals > 0; }

void (*Entry(const char* name))()
{
    const struct {
        const char* name;
        void (*entry)();
    } entries[] = {
        { "_BinkOpen@8", Plain(&BinkOpen) },
        { "_BinkDDSurfaceType@4", Plain(&BinkDDSurfaceType) },
        { "_BinkDoFrame@4", Plain(&BinkDoFrame) },
        { "_BinkCopyToBuffer@28", Plain(&BinkCopyToBuffer) },
        { "_BinkNextFrame@4", Plain(&BinkNextFrame) },
        { "_BinkClose@4", Plain(&BinkClose) },
        { "_BinkGetSummary@8", Plain(&BinkGetSummary) },
        { "_BinkSetSoundOnOff@8", Plain(&BinkSetSoundOnOff) },
        { "_BinkWait@4", Plain(&BinkWait) },
        { "_BinkGetError@0", Plain(&BinkGetError) },
        { "_BinkSetVolume@12", Plain(&BinkSetVolume) },
        { "_BinkOpenDirectSound@4", Plain(&BinkOpenDirectSound) },
        { "_BinkSetSoundSystem@8", Plain(&BinkSetSoundSystem) },
    };
    for (const auto& e : entries) {
        if (name && std::strcmp(name, e.name) == 0)
            return e.entry;
    }
    return nullptr;
}

std::shared_ptr<const Picture> Current()
{
    std::shared_ptr<Player> player;
    {
        std::lock_guard<std::mutex> lock(g_mutex);
        player = g_player;
        if (!player && g_held && (!g_focusBack || Clock::now() - *g_focusBack < kOpensWithin))
            player = g_held;
    }
    return player ? player->Shown() : nullptr;
}

bool TakeDue()
{
    const auto player = Open();
    return player && player->TakeDue();
}

void Hold()
{
    {
        std::lock_guard<std::mutex> lock(g_mutex);
        g_focusBack.reset();
    }
    const auto player = Open();
    if (player)
        player->Pause();
}

void FocusBack()
{
    std::lock_guard<std::mutex> lock(g_mutex);
    g_focusBack = Clock::now();
}

void GoOn()
{
    const auto player = Open();
    if (player)
        player->Resume();
}

void SetBand(int x, int y, int width, int height)
{
    std::lock_guard<std::mutex> lock(g_mutex);
    if (g_player)
        g_band.rect = { x, y, x + width, y + height };
}

int SubtitleFrame(int counted)
{
    const auto player = Open();
    return player ? player->Index() : counted;
}

const text::Overlay* Subtitles(int outW, int outH, bool letterbox)
{
    static text::Overlay overlay;
    static uint64_t composed = 0;
    Band band;
    {
        std::lock_guard<std::mutex> lock(g_mutex);
        if (!g_band.any)
            return nullptr;
        band = g_band;
    }
    if (outW <= 0 || outH <= 0)
        return nullptr;
    if (overlay.width == outW && overlay.height == outH && composed == band.version)
        return &overlay;
    composed = band.version;
    overlay.width = outW;
    overlay.height = outH;
    overlay.pixels.assign(static_cast<size_t>(outW) * static_cast<size_t>(outH), 0u);
    // Far from the other overlays' versions, as in sprite_layer.cpp.
    overlay.version = (1ull << 42) + band.version;
    overlay.dirty = { 0, 0, outW, outH };
    overlay.empty = false;
    const SIZE screen = present::ScreenSize();
    const SDL_FRect at = present::WholeFrameRect(screen.cx, screen.cy, outW, outH, letterbox);
    if (at.w <= 0.0f || at.h <= 0.0f)
        return nullptr;
    const float sx = at.w / static_cast<float>(screen.cx);
    const float sy = at.h / static_cast<float>(screen.cy);
    const int bw = band.rect.right - band.rect.left;
    const int bh = band.rect.bottom - band.rect.top;
    auto pixel = [&](int x, int y) {
        return x >= 0 && y >= 0 && x < bw && y < bh ? band.pixels[static_cast<size_t>(y) * static_cast<size_t>(bw) + static_cast<size_t>(x)] & kRgb : 0u;
    };
    const int top = std::max(0, static_cast<int>(at.y + static_cast<float>(band.rect.top - 1) * sy));
    const int bottom = std::min(outH, static_cast<int>(at.y + static_cast<float>(band.rect.bottom + 1) * sy) + 1);
    for (int oy = top; oy < bottom; oy++) {
        const int by = static_cast<int>(std::floor((static_cast<float>(oy) + 0.5f - at.y) / sy)) - band.rect.top;
        for (int ox = 0; ox < outW; ox++) {
            const int bx = static_cast<int>(std::floor((static_cast<float>(ox) + 0.5f - at.x) / sx)) - band.rect.left;
            const uint32_t p = pixel(bx, by);
            uint32_t& out = overlay.pixels[static_cast<size_t>(oy) * static_cast<size_t>(outW) + static_cast<size_t>(ox)];
            if (p != 0) {
                out = 0xFF000000u | p;
                continue;
            }
            // A black edge one screen pixel wide, so white text reads on snow.
            bool edge = false;
            for (int dy = -1; dy <= 1 && !edge; dy++)
                for (int dx = -1; dx <= 1 && !edge; dx++)
                    edge = pixel(bx + dx, by + dy) != 0;
            if (edge)
                out = 0xFF000000u;
        }
    }
    // With the scalable text the band holds its glyphs' tags instead
    // (platform/text_layer.h): the same composer as the frame's text draws
    // them, on the band as a frame of its own.
    if (text::Enabled()) {
        static text::Composer composer;
        text::Placement place;
        place.frame = { 0, 0, bw, bh };
        place.x = at.x + static_cast<float>(band.rect.left) * sx;
        place.y = at.y + static_cast<float>(band.rect.top) * sy;
        place.sx = sx;
        place.sy = sy;
        place.clip = { 0, 0, outW, outH };
        place.ui = true;
        composer.Compose(text::BackLayer(), band.pixels.data(), bw, bh, bw, { place }, outW, outH, text::FontScale());
        const text::Overlay& glyphs = composer.Result();
        if (!glyphs.empty && glyphs.pixels.size() == overlay.pixels.size()) {
            for (size_t i = 0; i < overlay.pixels.size(); i++) {
                if (glyphs.pixels[i] != 0)
                    overlay.pixels[i] = text::Over(glyphs.pixels[i], overlay.pixels[i]);
            }
        }
    }
    return &overlay;
}

}

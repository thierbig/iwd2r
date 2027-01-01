// Turns Ogg Vorbis files into WAV files for mods' installers (weidu.h), with
// the decoder that comes with miniaudio (Sean Barrett's stb_vorbis).
#include "launcher/core/weidu.h"

#include "platform/vorbis_comments.h"

#include <climits>
#include <cstdint>
#include <cstdio>
#include <cstdlib>

#if defined(__GNUC__)
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wall"
#pragma GCC diagnostic ignored "-Wextra"
#endif
#define STB_VORBIS_HEADER_ONLY
#define STB_VORBIS_NO_STDIO
#include "extras/stb_vorbis.c"
#if defined(__GNUC__)
#pragma GCC diagnostic pop
#endif

namespace launcher {

namespace {

    void Number(std::string& to, uint32_t value, int bytes)
    {
        for (int i = 0; i < bytes; ++i)
            to += static_cast<char>((value >> (8 * i)) & 255u);
    }

    bool Decode(const stdfs::path& from, const stdfs::path& to)
    {
        std::string ogg;
        if (!ReadWholeFile(from, ogg) || ogg.empty() || ogg.size() > static_cast<size_t>(INT_MAX) || !platform::vorbis::CommentsFit(ogg.data(), ogg.size()))
            return false;
        int channels = 0;
        int rate = 0;
        short* samples = nullptr;
        const int count = stb_vorbis_decode_memory(reinterpret_cast<const unsigned char*>(ogg.data()), static_cast<int>(ogg.size()), &channels, &rate, &samples);
        if (count < 0 || channels < 1 || samples == nullptr) {
            std::free(samples);
            return false;
        }
        const size_t values = static_cast<size_t>(count) * static_cast<size_t>(channels);
        const uint32_t bytes = static_cast<uint32_t>(values * 2);
        const uint32_t frame = static_cast<uint32_t>(channels) * 2;
        std::string wav = "RIFF";
        Number(wav, 36 + bytes, 4);
        wav += "WAVEfmt ";
        Number(wav, 16, 4);
        Number(wav, 1, 2); // plain samples
        Number(wav, static_cast<uint32_t>(channels), 2);
        Number(wav, static_cast<uint32_t>(rate), 4);
        Number(wav, static_cast<uint32_t>(rate) * frame, 4);
        Number(wav, frame, 2);
        Number(wav, 16, 2);
        wav += "data";
        Number(wav, bytes, 4);
        wav.reserve(wav.size() + bytes);
        for (size_t i = 0; i < values; ++i)
            Number(wav, static_cast<uint32_t>(static_cast<uint16_t>(samples[i])), 2);
        std::free(samples);
        const FilePtr file = OpenFile(to, "wb");
        return file != nullptr && std::fwrite(wav.data(), 1, wav.size(), file.get()) == wav.size() && std::fflush(file.get()) == 0;
    }

}

stdfs::path MakeOggdec(const stdfs::path& downloads, const stdfs::path& program)
{
#ifdef _WIN32
    (void)downloads;
    (void)program;
    return {};
#else
    const stdfs::path folder = downloads / "tools";
    std::error_code ec;
    stdfs::create_directories(folder, ec);
    std::string quoted;
    for (const char c : ToUtf8(program))
        quoted += c == '\'' ? std::string("'\\''") : std::string(1, c);
    if (program.empty() || !WriteFileSafely(folder / "oggdec", "#!/bin/sh\nexec '" + quoted + "' --oggdec \"$@\"\n"))
        return {};
    stdfs::permissions(folder / "oggdec", stdfs::perms::owner_all, ec);
    return ec ? stdfs::path() : folder;
#endif
}

int RunOggdec(const std::vector<std::string>& words)
{
    int failed = 0;
    std::string to;
    for (size_t i = 0; i < words.size(); ++i) {
        const std::string& word = words[i];
        if (word == "-o" && i + 1 < words.size()) {
            to = words[++i];
        } else if (word.empty() || word[0] != '-') {
            stdfs::path target = FromUtf8(to.empty() ? word : to);
            if (to.empty())
                target.replace_extension(".wav");
            if (!Decode(FromUtf8(word), target)) {
                std::printf("Can't decode %s\n", word.c_str());
                failed = 1;
            }
            to.clear();
        }
    }
    return failed;
}

}

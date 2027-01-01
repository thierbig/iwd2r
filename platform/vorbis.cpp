#include "platform/vorbis.h"

#include "platform/vorbis_comments.h"

#include <algorithm>
#include <climits>
#include <cstring>
#include <memory>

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

namespace platform::vorbis {

namespace {

    struct Closer {
        void operator()(stb_vorbis* file) const { stb_vorbis_close(file); }
    };
    using File = std::unique_ptr<stb_vorbis, Closer>;

    File Open(const void* data, size_t size)
    {
        if (data == nullptr || size < 4 || size > static_cast<size_t>(INT_MAX) || !IsOgg(data) || !CommentsFit(data, size))
            return nullptr;
        int error = 0;
        return File(stb_vorbis_open_memory(static_cast<const unsigned char*>(data), static_cast<int>(size), &error, nullptr));
    }

}

bool IsOgg(const void* data)
{
    return std::memcmp(data, "OggS", 4) == 0;
}

bool Look(const void* data, size_t size, Info* info)
{
    const File file = Open(data, size);
    if (file == nullptr)
        return false;
    const stb_vorbis_info about = stb_vorbis_get_info(file.get());
    const unsigned int frames = stb_vorbis_stream_length_in_samples(file.get());
    const int channels = std::min(about.channels, 2);
    if (channels < 1 || about.sample_rate == 0 || about.sample_rate > 192000 || frames == 0 || frames > kLargest / (2u * static_cast<unsigned int>(channels)))
        return false;
    info->channels = channels;
    info->rate = static_cast<int>(about.sample_rate);
    info->bytes = frames * 2u * static_cast<uint32_t>(channels);
    return true;
}

void Decode(const void* data, size_t size, const Info& info, void* to)
{
    std::memset(to, 0, info.bytes);
    const File file = Open(data, size);
    if (file == nullptr || info.channels < 1)
        return;
    short* at = static_cast<short*>(to);
    int left = static_cast<int>(info.bytes / 2);
    while (left >= info.channels) {
        const int got = stb_vorbis_get_samples_short_interleaved(file.get(), info.channels, at, left) * info.channels;
        if (got <= 0)
            break;
        at += got;
        left -= got;
    }
}

}

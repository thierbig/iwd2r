#include "platform/bink_file.h"

#include <cstring>
#include <system_error>

namespace platform::bink {

namespace {

    const uint32_t kMostTracks = 256;
    const uint32_t kMostFrames = 1000000;
    // Far above the original's; a damaged file must not ask for all memory.
    const uint32_t kMostWidth = 2048;
    const uint32_t kMostHeight = 2048;
    const uint32_t kMostSound = 1u << 18; // bytes of a packet
    const uint32_t kMostPicture = 1u << 24;
    const uint32_t kAlpha = 1u << 20;
    const uint32_t kGrey = 1u << 17;
    const uint32_t kSoundStereo = 1u << 13;
    const uint32_t kSoundDct = 1u << 12;

    uint32_t Le16(const uint8_t* p) { return static_cast<uint32_t>(p[0] | p[1] << 8); }
    uint32_t Le32(const uint8_t* p) { return Le16(p) | Le16(p + 2) << 16; }

}

bool File::Read(uint64_t at, uint64_t bytes, std::vector<uint8_t>* out)
{
    out->clear();
    if (at > m_size || bytes > m_size - at)
        return false;
    out->resize(static_cast<size_t>(bytes));
    if (bytes == 0)
        return true;
    m_file.clear();
    m_file.seekg(static_cast<std::streamoff>(at));
    m_file.read(reinterpret_cast<char*>(out->data()), static_cast<std::streamsize>(bytes));
    return m_file.good();
}

bool File::Open(const std::filesystem::path& path)
{
    *this = File();
    std::error_code failed;
    m_size = std::filesystem::file_size(path, failed);
    if (failed)
        return false;
    m_file.open(path, std::ios::binary);
    std::vector<uint8_t> head;
    if (!m_file || !Read(0, 44, &head) || std::memcmp(head.data(), "BIKi", 4) != 0)
        return false;
    const uint32_t frames = Le32(&head[8]);
    const uint32_t width = Le32(&head[20]);
    const uint32_t height = Le32(&head[24]);
    const uint32_t flags = Le32(&head[36]);
    m_header.rate = Le32(&head[28]);
    m_header.per = Le32(&head[32]);
    m_tracks = Le32(&head[40]);
    if (frames == 0 || frames > kMostFrames || width == 0 || width > kMostWidth || height == 0 || height > kMostHeight || m_tracks > kMostTracks)
        return false;
    // From one picture in ten seconds to a thousand a second.
    if (m_header.per == 0 || m_header.rate / m_header.per > 1000 || static_cast<uint64_t>(m_header.rate) * 10 < m_header.per)
        return false;
    m_header.width = static_cast<int>(width);
    m_header.height = static_cast<int>(height);
    m_header.grey = (flags & kGrey) != 0;
    m_header.alpha = (flags & kAlpha) != 0;

    // For each track: its largest packet, its rate and kind, its number.
    std::vector<uint8_t> tracks;
    std::vector<uint8_t> index;
    if (!Read(44, uint64_t { m_tracks } * 12, &tracks) || !Read(44 + uint64_t { m_tracks } * 12, (uint64_t { frames } + 1) * 4, &index))
        return false;
    if (m_tracks > 0) {
        const uint8_t* const kind = &tracks[size_t { m_tracks } * 4];
        const uint32_t rate = Le16(kind);
        const uint32_t bits = Le16(kind + 2);
        if (rate >= 4000 && (bits & kSoundDct) != 0) {
            m_header.soundRate = static_cast<int>(rate);
            m_header.soundChannels = (bits & kSoundStereo) != 0 ? 2 : 1;
        }
    }
    uint64_t last = 44 + tracks.size() + index.size();
    for (size_t i = 0; i <= frames; i++) {
        const uint32_t at = Le32(&index[i * 4]) & ~1u; // the lowest bit marks a key frame
        if (at < last || at > m_size)
            break; // cut off, or damaged from here on
        m_offsets.push_back(at);
        last = at;
    }
    return m_offsets.size() > 1;
}

// A frame is every track's packet, each after its length, then the picture.
bool File::Tracks(int frame, uint64_t* picture, uint64_t* sound, uint32_t* soundBytes)
{
    *soundBytes = 0;
    *sound = 0;
    if (frame < 0 || frame >= Frames())
        return false;
    uint64_t at = m_offsets[static_cast<size_t>(frame)];
    const uint64_t end = m_offsets[static_cast<size_t>(frame) + 1];
    std::vector<uint8_t> length;
    for (uint32_t track = 0; track < m_tracks; track++) {
        if (end - at < 4 || !Read(at, 4, &length))
            return false;
        const uint32_t bytes = Le32(length.data());
        at += 4;
        if (bytes > end - at)
            return false;
        if (track == 0) {
            *sound = at;
            *soundBytes = bytes;
        }
        at += bytes;
    }
    *picture = at;
    return true;
}

bool File::ReadPicture(int frame, std::vector<uint8_t>* packet)
{
    uint64_t picture = 0;
    uint64_t sound = 0;
    uint32_t soundBytes = 0;
    if (!Tracks(frame, &picture, &sound, &soundBytes))
        return false;
    const uint64_t bytes = m_offsets[static_cast<size_t>(frame) + 1] - picture;
    return bytes <= kMostPicture && Read(picture, bytes, packet);
}

bool File::ReadSound(int frame, std::vector<uint8_t>* packet)
{
    uint64_t picture = 0;
    uint64_t sound = 0;
    uint32_t soundBytes = 0;
    return Tracks(frame, &picture, &sound, &soundBytes) && soundBytes <= kMostSound && Read(sound, soundBytes, packet);
}

}

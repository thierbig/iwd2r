#include "platform/vorbis_comments.h"

#include <cstdint>
#include <cstring>
#include <vector>

namespace platform::vorbis {

namespace {

    using Bytes = std::vector<unsigned char>;

    constexpr size_t kPageHead = 27; // the last byte counts the lacing values
    constexpr size_t kPacketHead = 7; // the packet's type and "vorbis"

    // The second packet, put together from its pages. Empty when the file ends
    // before it does. Like the decoder, this expects one stream and no gaps.
    Bytes SecondPacket(const unsigned char* data, size_t size)
    {
        Bytes packet;
        size_t at = 0;
        bool second = false;
        while (size - at >= kPageHead && std::memcmp(data + at, "OggS", 4) == 0) {
            const size_t segments = data[at + kPageHead - 1];
            const unsigned char* const lacing = data + at + kPageHead;
            at += kPageHead;
            if (size - at < segments)
                break;
            at += segments;
            for (size_t i = 0; i < segments; ++i) {
                const size_t length = lacing[i];
                if (size - at < length)
                    return {};
                if (second)
                    packet.insert(packet.end(), data + at, data + at + length);
                at += length;
                if (length == 255)
                    continue; // the packet goes on
                if (second)
                    return packet;
                second = true;
            }
        }
        return {};
    }

    // Takes a 32-bit number off the front.
    bool Number(const Bytes& packet, size_t& at, uint32_t& value)
    {
        if (packet.size() - at < 4)
            return false;
        value = 0;
        for (size_t i = 0; i < 4; ++i)
            value |= static_cast<uint32_t>(packet[at + i]) << (8 * i);
        at += 4;
        return true;
    }

    // Takes a length and that many bytes off the front.
    bool Text(const Bytes& packet, size_t& at)
    {
        uint32_t length = 0;
        if (!Number(packet, at, length) || packet.size() - at < length)
            return false;
        at += length;
        return true;
    }

}

bool CommentsFit(const void* data, size_t size)
{
    const Bytes packet = SecondPacket(static_cast<const unsigned char*>(data), size);
    if (packet.size() < kPacketHead)
        return false;
    size_t at = kPacketHead;
    uint32_t count = 0;
    if (!Text(packet, at) || !Number(packet, at, count)) // the encoder's name
        return false;
    for (uint32_t i = 0; i < count; ++i)
        if (!Text(packet, at))
            return false;
    return true;
}

}

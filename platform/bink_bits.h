// The bit order of Bink's packets: little-endian, the lowest bit first.
#pragma once

#include <cstddef>
#include <cstdint>

namespace platform::bink {

// Never reads outside the packet: past its end the bits are 0 and Failed()
// is true from then on.
class BitReader {
public:
    BitReader(const uint8_t* data, size_t bytes)
        : m_data(data)
        , m_bits(bytes * 8)
    {
    }

    // The next count bits (0 to 32) without taking them; 0 past the end.
    uint32_t Peek(unsigned count) const
    {
        const size_t byte = m_at >> 3;
        const size_t left = (m_bits >> 3) - byte;
        uint64_t value = 0;
        for (size_t i = 0; i < 5 && i < left; i++)
            value |= static_cast<uint64_t>(m_data[byte + i]) << (8 * i);
        return static_cast<uint32_t>(value >> (m_at & 7) & ((uint64_t { 1 } << count) - 1));
    }

    void Skip(size_t count)
    {
        if (count > m_bits - m_at) {
            m_at = m_bits;
            m_failed = true;
            return;
        }
        m_at += count;
    }

    uint32_t Get(unsigned count)
    {
        const uint32_t value = Peek(count);
        Skip(count);
        return m_failed ? 0 : value;
    }

    bool Bit() { return Get(1) != 0; }

    // On to the next multiple of 32 bits; the end of the packet will do.
    void Align()
    {
        const size_t next = (m_at + 31) & ~static_cast<size_t>(31);
        m_at = next < m_bits ? next : m_bits;
    }

    size_t Left() const { return m_bits - m_at; }
    bool Failed() const { return m_failed; }

private:
    const uint8_t* m_data;
    size_t m_bits;
    size_t m_at = 0;
    bool m_failed = false;
};

}

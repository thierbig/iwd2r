#include "launcher/core/signed.h"

#include "monocypher-ed25519.h"

#include <array>

namespace launcher {

namespace {

    constexpr char kSignature[] = "iwd2r-signature-1 ";

    int Digit(char c)
    {
        return c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10
                                                                     : -1;
    }

    template <size_t N>
    bool FromHex(const std::string& text, std::array<uint8_t, N>& bytes)
    {
        if (text.size() != N * 2)
            return false;
        for (size_t i = 0; i < N; ++i) {
            const int high = Digit(text[i * 2]);
            const int low = Digit(text[i * 2 + 1]);
            if (high < 0 || low < 0)
                return false;
            bytes[i] = static_cast<uint8_t>(high * 16 + low);
        }
        return true;
    }

}

std::optional<std::string> SignedText(const std::string& text, const std::string& key)
{
    const std::string start = kSignature;
    std::array<uint8_t, 32> publicKey {};
    std::array<uint8_t, 64> signature {};
    const size_t line = start.size() + signature.size() * 2;
    if (text.size() <= line || text.compare(0, start.size(), start) != 0 || text[line] != '\n')
        return std::nullopt;
    if (!FromHex(key, publicKey) || !FromHex(text.substr(start.size(), signature.size() * 2), signature))
        return std::nullopt;
    std::string signedPart = text.substr(line + 1);
    if (crypto_ed25519_check(signature.data(), publicKey.data(), reinterpret_cast<const uint8_t*>(signedPart.data()), signedPart.size()) != 0)
        return std::nullopt;
    return signedPart;
}

bool IsSha256(const std::string& text)
{
    std::array<uint8_t, 32> hash {};
    return FromHex(text, hash);
}

bool TextSink::Begin(int status, uint64_t start)
{
    m_status = status;
    m_text.clear();
    return status == 200 && start == 0;
}

bool TextSink::Write(const char* data, size_t size)
{
    m_tooLong = m_text.size() + size > m_most;
    if (!m_tooLong)
        m_text.append(data, size);
    return !m_tooLong;
}

std::string TextSink::Trouble(const HttpEnd& end) const
{
    if (m_status != 0 && m_status != 200)
        return "the server answered " + std::to_string(m_status);
    return end.error.empty() ? "the connection broke off" : end.error;
}

}

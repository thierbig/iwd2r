// A text that is signed with a key (Ed25519) whose public half is in the
// launcher: the lists of our releases and of the HD pack.
//
//   iwd2r-signature-1 <128 hexadecimal digits>\n
//   the text; the signature is over every byte of it
#pragma once

#include "launcher/core/http.h"

#include <cstdint>
#include <optional>
#include <string>

namespace launcher {

// The text without its first line, or nothing when the signature isn't of
// this key: 64 hexadecimal digits.
std::optional<std::string> SignedText(const std::string& text, const std::string& key);

// 64 hexadecimal digits in lower case.
bool IsSha256(const std::string& text);

// Takes an answer of at most this many bytes into memory; a server can't
// fill it.
class TextSink : public HttpSink {
public:
    explicit TextSink(uint64_t most)
        : m_most(most)
    {
    }
    bool Begin(int status, uint64_t start) override;
    bool Write(const char* data, size_t size) override;

    const std::string& Text() const { return m_text; }
    int Status() const { return m_status; }
    bool TooLong() const { return m_tooLong; }
    // Whether all of it came.
    bool Whole(const HttpEnd& end) const { return m_status == 200 && end.whole; }
    // What went wrong otherwise.
    std::string Trouble(const HttpEnd& end) const;

private:
    uint64_t m_most;
    std::string m_text;
    int m_status = 0;
    bool m_tooLong = false;
};

}

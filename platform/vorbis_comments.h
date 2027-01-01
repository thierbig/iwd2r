// A check that every caller of stb_vorbis makes before it opens a file.
#pragma once

#include <cstddef>

namespace platform::vorbis {

// Whether the comments of an Ogg Vorbis file lie within their packet. The
// decoder trusts the numbers it finds there: a count that overflows its
// multiplication leaves it writing behind a small array (CVE-2023-45681), and
// after a length it can't allocate it frees pointers it never set
// (CVE-2023-45679). miniaudio 0.11.25 still ships it that way.
bool CommentsFit(const void* data, size_t size);

}

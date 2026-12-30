// Internal: a minimal PNG writer for screenshots (8-bit RGB, one IDAT) and
// reader for the HD pack's pictures.
#pragma once

#include <cstdint>
#include <vector>

namespace platform {

// Writes width x height XRGB8888 pixels (0x00RRGGBB, rows pitchBytes apart)
// to path as an 8-bit RGB PNG. False on bad arguments or an I/O error.
bool WritePng(const char* path, const uint32_t* xrgb, int width, int height, int pitchBytes);
// The same file in memory; empty on bad arguments. small takes about ten times
// as long and gives a file about half the size.
std::vector<unsigned char> EncodePng(const uint32_t* xrgb, int width, int height, int pitchBytes, bool small = false);

// Reads an 8-bit RGB or RGBA PNG without interlacing (the HD pack's pictures)
// as XRGB8888; alpha is ignored. False on anything else or a damaged file.
bool ReadPng(const char* path, std::vector<uint32_t>* xrgb, int* width, int* height);
// The same from the file's bytes.
bool ReadPng(std::vector<unsigned char> file, std::vector<uint32_t>* xrgb, int* width, int* height);

}

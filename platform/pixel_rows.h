// The loops over a row of pixels that the HD world view spends its time in,
// with SSE2 where the compiler has it. Every one gives exactly what its plain
// version gives (tests/test_pixel_rows.cpp).
#pragma once

#include <cstddef>
#include <cstdint>

#if defined(__SSE2__) || defined(_M_X64) || (defined(_M_IX86_FP) && _M_IX86_FP >= 2)
#define IWD2R_SSE2 1
#include <emmintrin.h>
#endif

namespace platform::creature_pack {
struct Paint;
}

namespace platform::pixel_rows {

using creature_pack::Paint;

// Where have holds the colour of want (X ignored) it takes that of from.
void Take(uint32_t* have, const uint32_t* want, const uint32_t* from, size_t count);
// to is from, RGB only, darker by each pixel's amount (map_layer::Darker), and
// with the bits of top.
void Darken(uint32_t* to, const uint32_t* from, const uint8_t* amounts, size_t count, uint32_t top = 0);

// What became of the pixels under a row of a creature: 1 where after is what
// paints make of before, give or take 3 levels, else 0 where nothing changed,
// else 2. Where paints do nothing 0xFF, or 2 when the pixel changed.
struct Found {
    size_t drawn = 0; // where paints do something
    size_t shown = 0; // of them 1
    size_t other = 0; // all with 2
};
void Compare(const Paint* paints, const uint32_t* before, const uint32_t* after, size_t count, uint8_t* out, Found* found);
// The same where no paint does anything.
void Changed(const uint32_t* before, const uint32_t* after, size_t count, uint8_t* out, Found* found);

// after becomes what paints make of before where visible is 1, half of it
// where it is 3 (sprites::Layer::AveragePainted).
void PaintOver(const Paint* paints, const uint32_t* before, const uint8_t* visible, size_t count, uint32_t* after);

// The n x n finer pixels (2 or 4) of a pixel, row by row, become what paints,
// stride a row, make of them, or with half set half of it.
void PaintBlock(uint32_t* pixels, const Paint* paints, size_t stride, int n, bool half);
// Whether none of the n x n paints (2 or 4) does anything, and whether all of them hide
// what is under them.
bool AllNothing(const Paint* paints, size_t stride, int n);
bool AllHide(const Paint* paints, size_t stride, int n);

// Averages n x n squares (2 or 4) of n rows, stride apart, into count paints.
void Average(Paint* out, const Paint* rows, size_t stride, int n, size_t count);

// Each of count pixels of from that is not 0 lies over that of to, both
// ARGB8888 with the colours multiplied (text::Over).
void LayOver(uint32_t* to, const uint32_t* from, size_t count);

// A bit for each of up to 32 pixels: whether have's colour (X ignored) is want.
uint32_t Alike(const uint32_t* have, const uint32_t* want, size_t count);

// How many of the count bytes from p on are below 16 before the first that is
// not.
size_t Below16(const uint8_t* p, size_t count);

namespace plain {
    void Take(uint32_t* have, const uint32_t* want, const uint32_t* from, size_t count);
    void Darken(uint32_t* to, const uint32_t* from, const uint8_t* amounts, size_t count, uint32_t top);
    void Compare(const Paint* paints, const uint32_t* before, const uint32_t* after, size_t count, uint8_t* out, Found* found);
    void PaintOver(const Paint* paints, const uint32_t* before, const uint8_t* visible, size_t count, uint32_t* after);
    void PaintBlock(uint32_t* pixels, const Paint* paints, size_t stride, int n, bool half);
    void Average(Paint* out, const Paint* rows, size_t stride, int n, size_t count);
    void LayOver(uint32_t* to, const uint32_t* from, size_t count);
    uint32_t Alike(const uint32_t* have, const uint32_t* want, size_t count);
    size_t Below16(const uint8_t* p, size_t count);
}

}

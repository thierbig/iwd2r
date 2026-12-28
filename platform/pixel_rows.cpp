#define NOMINMAX
#include "platform/pixel_rows.h"

#include "platform/creature_pack.h"
#include "platform/map_layer.h"
#include "platform/text_overlay.h"

#include <algorithm>
#include <cstdlib>

namespace platform::pixel_rows {

namespace {

    const uint32_t kRgb = 0x00FFFFFF;

    bool Near(uint32_t a, uint32_t b)
    {
        for (int shift = 0; shift < 24; shift += 8) {
            if (std::abs(static_cast<int>(a >> shift & 0xFF) - static_cast<int>(b >> shift & 0xFF)) > 3)
                return false;
        }
        return true;
    }

    uint32_t HalfWay(uint32_t ground, uint32_t whole)
    {
        const uint32_t rb = ((ground & 0x00FF00FF) * 127 + (whole & 0x00FF00FF) * 129) >> 8;
        const uint32_t g = ((ground & 0x0000FF00) * 127 + (whole & 0x0000FF00) * 129) >> 8;
        return (rb & 0x00FF00FF) | (g & 0x0000FF00);
    }

}

namespace plain {

    void Take(uint32_t* have, const uint32_t* want, const uint32_t* from, size_t count)
    {
        for (size_t i = 0; i < count; i++)
            have[i] = (have[i] & kRgb) == want[i] ? from[i] & kRgb : have[i];
    }

    void Darken(uint32_t* to, const uint32_t* from, const uint8_t* amounts, size_t count, uint32_t top)
    {
        for (size_t i = 0; i < count; i++)
            to[i] = map_layer::Darker(from[i] & kRgb, amounts[i]) | top;
    }

    void Compare(const Paint* paints, const uint32_t* before, const uint32_t* after, size_t count, uint8_t* out, Found* found)
    {
        for (size_t i = 0; i < count; i++) {
            const uint32_t was = before[i] & kRgb;
            const uint32_t is = after[i] & kRgb;
            if (paints[i].Nothing()) {
                out[i] = was != is ? 2 : 0xFF;
            } else {
                found->drawn++;
                out[i] = Near(paints[i].Over(was), is) ? 1 : was == is ? 0
                                                                       : 2;
            }
            found->shown += out[i] == 1 ? 1 : 0;
            found->other += out[i] == 2 ? 1 : 0;
        }
    }

    void PaintOver(const Paint* paints, const uint32_t* before, const uint8_t* visible, size_t count, uint32_t* after)
    {
        for (size_t i = 0; i < count; i++) {
            if (visible[i] != 1 && visible[i] != 3)
                continue;
            const uint32_t ground = before[i] & kRgb;
            const uint32_t whole = paints[i].Over(ground);
            after[i] = visible[i] == 3 ? HalfWay(ground, whole) : whole;
        }
    }

    void PaintBlock(uint32_t* pixels, const Paint* paints, size_t stride, int n, bool half)
    {
        for (int y = 0; y < n; y++) {
            for (int x = 0; x < n; x++) {
                const uint32_t ground = *pixels & kRgb;
                const uint32_t whole = paints[static_cast<size_t>(y) * stride + static_cast<size_t>(x)].Over(ground);
                *pixels++ = half ? HalfWay(ground, whole) : whole;
            }
        }
    }

    void Average(Paint* out, const Paint* rows, size_t stride, int n, size_t count)
    {
        const size_t side = static_cast<size_t>(n);
        const uint32_t all = static_cast<uint32_t>(n * n);
        for (size_t x = 0; x < count; x++) {
            uint32_t keep = 0;
            uint32_t r = 0;
            uint32_t g = 0;
            uint32_t b = 0;
            for (size_t i = 0; i < side * side; i++) {
                const Paint& p = rows[i / side * stride + x * side + i % side];
                keep += p.keep;
                r += p.r;
                g += p.g;
                b += p.b;
            }
            const auto mean = [all](uint32_t sum) { return static_cast<uint16_t>((sum + all / 2) / all); };
            // keep is rounded down so that "nothing" means none of them.
            out[x] = { static_cast<uint16_t>(keep / all), mean(r), mean(g), mean(b) };
        }
    }

    void LayOver(uint32_t* to, const uint32_t* from, size_t count)
    {
        for (size_t i = 0; i < count; i++) {
            if (from[i] != 0)
                to[i] = text::Over(from[i], to[i]);
        }
    }

    uint32_t Alike(const uint32_t* have, const uint32_t* want, size_t count)
    {
        uint32_t bits = 0;
        for (size_t i = 0; i < count; i++)
            bits |= static_cast<uint32_t>((have[i] & kRgb) == want[i]) << i;
        return bits;
    }

    size_t Below16(const uint8_t* p, size_t count)
    {
        size_t i = 0;
        while (i < count && p[i] < 16)
            i++;
        return i;
    }

}

#ifdef IWD2R_SSE2

namespace {

    static_assert(sizeof(Paint) == 8, "a paint is four 16-bit lanes: keep, r, g, b");

    __m128i Load(const void* p) { return _mm_loadu_si128(static_cast<const __m128i*>(p)); }
    void Store(void* p, __m128i v) { _mm_storeu_si128(static_cast<__m128i*>(p), v); }
    // yes where mask is set, else no.
    __m128i Pick(__m128i mask, __m128i yes, __m128i no) { return _mm_or_si128(_mm_and_si128(mask, yes), _mm_andnot_si128(mask, no)); }

    // Two pixels as 16-bit lanes b, g, r, x under two paints: Paint::Over's
    // channels, still in 16 bits; the fourth lane is of no use.
    __m128i Over(__m128i ground, __m128i paints)
    {
        const __m128i keep = _mm_shufflehi_epi16(_mm_shufflelo_epi16(paints, _MM_SHUFFLE(0, 0, 0, 0)), _MM_SHUFFLE(0, 0, 0, 0));
        const __m128i add = _mm_shufflehi_epi16(_mm_shufflelo_epi16(paints, _MM_SHUFFLE(0, 1, 2, 3)), _MM_SHUFFLE(0, 1, 2, 3));
        // More than 16 bits is more than 255 << 8 too.
        return _mm_srli_epi16(_mm_adds_epu16(_mm_mullo_epi16(ground, keep), add), 8);
    }

    // A bit for each set byte.
    size_t Bits(int mask)
    {
        unsigned m = static_cast<unsigned>(mask);
        m = m - (m >> 1 & 0x5555u);
        m = (m & 0x3333u) + (m >> 2 & 0x3333u);
        m = (m + (m >> 4)) & 0x0F0Fu;
        return (m + (m >> 8)) & 0x1Fu;
    }

    // Four 32-bit values below 65536 each in the low half.
    __m128i Low16(__m128i v)
    {
        v = _mm_shufflehi_epi16(_mm_shufflelo_epi16(v, _MM_SHUFFLE(3, 3, 2, 0)), _MM_SHUFFLE(3, 3, 2, 0));
        return _mm_shuffle_epi32(v, _MM_SHUFFLE(3, 3, 2, 0));
    }

}

void Take(uint32_t* have, const uint32_t* want, const uint32_t* from, size_t count)
{
    const __m128i rgb = _mm_set1_epi32(static_cast<int>(kRgb));
    size_t i = 0;
    for (; i + 4 <= count; i += 4) {
        const __m128i is = Load(have + i);
        const __m128i same = _mm_cmpeq_epi32(_mm_and_si128(is, rgb), Load(want + i));
        Store(have + i, Pick(same, _mm_and_si128(Load(from + i), rgb), is));
    }
    plain::Take(have + i, want + i, from + i, count - i);
}

void Darken(uint32_t* to, const uint32_t* from, const uint8_t* amounts, size_t count, uint32_t top)
{
    const __m128i zero = _mm_setzero_si128();
    const __m128i rgb = _mm_set1_epi32(static_cast<int>(kRgb));
    const __m128i whole = _mm_set1_epi16(256);
    const __m128i above = _mm_set1_epi32(static_cast<int>(top));
    size_t i = 0;
    for (; i + 16 <= count; i += 16) {
        const __m128i amount = Load(amounts + i);
        const __m128i two[2] = { _mm_unpacklo_epi8(amount, amount), _mm_unpackhi_epi8(amount, amount) };
        for (size_t j = 0; j < 4; j++) {
            const __m128i four = (j & 1) == 0 ? _mm_unpacklo_epi8(two[j / 2], two[j / 2]) : _mm_unpackhi_epi8(two[j / 2], two[j / 2]);
            const __m128i c = _mm_and_si128(Load(from + i + 4 * j), rgb);
            const __m128i low = _mm_mullo_epi16(_mm_unpacklo_epi8(c, zero), _mm_sub_epi16(whole, _mm_unpacklo_epi8(four, zero)));
            const __m128i high = _mm_mullo_epi16(_mm_unpackhi_epi8(c, zero), _mm_sub_epi16(whole, _mm_unpackhi_epi8(four, zero)));
            Store(to + i + 4 * j, _mm_or_si128(_mm_packus_epi16(_mm_srli_epi16(low, 8), _mm_srli_epi16(high, 8)), above));
        }
    }
    plain::Darken(to + i, from + i, amounts + i, count - i, top);
}

void Compare(const Paint* paints, const uint32_t* before, const uint32_t* after, size_t count, uint8_t* out, Found* found)
{
    const __m128i zero = _mm_setzero_si128();
    const __m128i ones = _mm_set1_epi32(-1);
    const __m128i rgb = _mm_set1_epi32(static_cast<int>(kRgb));
    const __m128i three = _mm_set1_epi8(3);
    const __m128i whole = _mm_set1_epi32(256);
    size_t i = 0;
    for (; i + 16 <= count; i += 16) {
        __m128i nothing[4];
        __m128i same[4];
        __m128i near[4];
        for (size_t j = 0; j < 4; j++) {
            const __m128i p0 = Load(paints + i + 4 * j);
            const __m128i p1 = Load(paints + i + 4 * j + 2);
            const __m128i was = _mm_and_si128(Load(before + i + 4 * j), rgb);
            const __m128i is = _mm_and_si128(Load(after + i + 4 * j), rgb);
            // The four keeps, each in the low half of a paint's first 32 bits.
            const __m128i keeps = _mm_srli_epi32(_mm_slli_epi32(_mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(p0), _mm_castsi128_ps(p1), _MM_SHUFFLE(2, 0, 2, 0))), 16), 16);
            nothing[j] = _mm_cmpeq_epi32(keeps, whole);
            same[j] = _mm_cmpeq_epi32(was, is);
            const __m128i made = _mm_and_si128(_mm_packus_epi16(Over(_mm_unpacklo_epi8(was, zero), p0), Over(_mm_unpackhi_epi8(was, zero), p1)), rgb);
            const __m128i off = _mm_or_si128(_mm_subs_epu8(made, is), _mm_subs_epu8(is, made));
            near[j] = _mm_cmpeq_epi32(_mm_subs_epu8(off, three), zero);
        }
        const auto bytes = [](const __m128i* four) { return _mm_packs_epi16(_mm_packs_epi32(four[0], four[1]), _mm_packs_epi32(four[2], four[3])); };
        const __m128i none = bytes(nothing);
        const __m128i alike = bytes(same);
        const __m128i shown = _mm_andnot_si128(none, bytes(near));
        const __m128i other = _mm_andnot_si128(_mm_or_si128(alike, shown), ones);
        found->drawn += 16 - Bits(_mm_movemask_epi8(none));
        found->shown += Bits(_mm_movemask_epi8(shown));
        found->other += Bits(_mm_movemask_epi8(other));
        Store(out + i, _mm_or_si128(_mm_or_si128(_mm_and_si128(shown, _mm_set1_epi8(1)), _mm_and_si128(other, _mm_set1_epi8(2))), _mm_and_si128(none, alike)));
    }
    plain::Compare(paints + i, before + i, after + i, count - i, out + i, found);
}

void PaintOver(const Paint* paints, const uint32_t* before, const uint8_t* visible, size_t count, uint32_t* after)
{
    const __m128i zero = _mm_setzero_si128();
    const __m128i rgb = _mm_set1_epi32(static_cast<int>(kRgb));
    const __m128i of127 = _mm_set1_epi16(127);
    const __m128i of129 = _mm_set1_epi16(129);
    size_t i = 0;
    for (; i + 4 <= count; i += 4) {
        int32_t four = 0;
        std::copy_n(visible + i, 4, reinterpret_cast<uint8_t*>(&four));
        const __m128i bytes = _mm_cvtsi32_si128(four);
        const __m128i v = _mm_unpacklo_epi16(_mm_unpacklo_epi8(bytes, zero), zero);
        const __m128i one = _mm_cmpeq_epi32(v, _mm_set1_epi32(1));
        const __m128i half = _mm_cmpeq_epi32(v, _mm_set1_epi32(3));
        const __m128i any = _mm_or_si128(one, half);
        if (_mm_movemask_epi8(any) == 0)
            continue;
        const __m128i ground = _mm_and_si128(Load(before + i), rgb);
        const __m128i g0 = _mm_unpacklo_epi8(ground, zero);
        const __m128i g1 = _mm_unpackhi_epi8(ground, zero);
        const __m128i eight = _mm_set1_epi16(0xFF);
        const __m128i w0 = _mm_min_epi16(Over(g0, Load(paints + i)), eight);
        const __m128i w1 = _mm_min_epi16(Over(g1, Load(paints + i + 2)), eight);
        __m128i made = _mm_packus_epi16(w0, w1);
        if (_mm_movemask_epi8(half) != 0) {
            const __m128i h0 = _mm_srli_epi16(_mm_add_epi16(_mm_mullo_epi16(g0, of127), _mm_mullo_epi16(w0, of129)), 8);
            const __m128i h1 = _mm_srli_epi16(_mm_add_epi16(_mm_mullo_epi16(g1, of127), _mm_mullo_epi16(w1, of129)), 8);
            made = Pick(half, _mm_packus_epi16(h0, h1), made);
        }
        Store(after + i, Pick(any, _mm_and_si128(made, rgb), Load(after + i)));
    }
    plain::PaintOver(paints + i, before + i, visible + i, count - i, after + i);
}

void PaintBlock(uint32_t* pixels, const Paint* paints, size_t stride, int n, bool half)
{
    const __m128i zero = _mm_setzero_si128();
    const __m128i rgb = _mm_set1_epi32(static_cast<int>(kRgb));
    for (int y = 0; y < n; y++) {
        for (int x = 0; x < n; x += 2) {
            uint32_t* const two = pixels + y * n + x;
            const __m128i ground = _mm_unpacklo_epi8(_mm_and_si128(_mm_loadl_epi64(reinterpret_cast<const __m128i*>(two)), rgb), zero);
            __m128i made = _mm_min_epi16(Over(ground, Load(paints + static_cast<size_t>(y) * stride + x)), _mm_set1_epi16(0xFF));
            if (half)
                made = _mm_srli_epi16(_mm_add_epi16(_mm_mullo_epi16(ground, _mm_set1_epi16(127)), _mm_mullo_epi16(made, _mm_set1_epi16(129))), 8);
            _mm_storel_epi64(reinterpret_cast<__m128i*>(two), _mm_and_si128(_mm_packus_epi16(made, zero), rgb));
        }
    }
}

void Average(Paint* out, const Paint* rows, size_t stride, int n, size_t count)
{
    if (n != 2 && n != 4) {
        plain::Average(out, rows, stride, n, count);
        return;
    }
    const __m128i zero = _mm_setzero_si128();
    const int all = n * n;
    // Lanes keep, r, g, b: keep is rounded down.
    const __m128i round = _mm_set_epi32(all / 2, all / 2, all / 2, 0);
    const __m128i shift = _mm_cvtsi32_si128(n == 2 ? 2 : 4);
    for (size_t x = 0; x < count; x++) {
        __m128i sum = round;
        for (int row = 0; row < n; row++) {
            const Paint* const p = rows + static_cast<size_t>(row) * stride + x * static_cast<size_t>(n);
            for (int i = 0; i < n; i += 2) {
                const __m128i two = Load(p + i);
                sum = _mm_add_epi32(sum, _mm_add_epi32(_mm_unpacklo_epi16(two, zero), _mm_unpackhi_epi16(two, zero)));
            }
        }
        _mm_storel_epi64(reinterpret_cast<__m128i*>(out + x), Low16(_mm_srl_epi32(sum, shift)));
    }
}

bool AllNothing(const Paint* paints, size_t stride, int n)
{
    __m128i off = _mm_setzero_si128();
    for (int y = 0; y < n; y++) {
        for (int x = 0; x < n; x += 2)
            off = _mm_or_si128(off, _mm_xor_si128(Load(paints + static_cast<size_t>(y) * stride + x), _mm_set1_epi16(256)));
    }
    // The first lane of each paint is what it keeps.
    return (_mm_movemask_epi8(_mm_cmpeq_epi16(off, _mm_setzero_si128())) & 0x0303) == 0x0303;
}

bool AllHide(const Paint* paints, size_t stride, int n)
{
    __m128i keep = _mm_setzero_si128();
    for (int y = 0; y < n; y++) {
        for (int x = 0; x < n; x += 2)
            keep = _mm_or_si128(keep, Load(paints + static_cast<size_t>(y) * stride + x));
    }
    return (_mm_movemask_epi8(_mm_cmpeq_epi16(keep, _mm_setzero_si128())) & 0x0303) == 0x0303;
}

void LayOver(uint32_t* to, const uint32_t* from, size_t count)
{
    const __m128i zero = _mm_setzero_si128();
    size_t i = 0;
    for (; i + 4 <= count; i += 4) {
        const __m128i four = Load(from + i);
        if (_mm_movemask_epi8(_mm_cmpeq_epi32(four, zero)) == 0xFFFF)
            continue;
        // text::Over: of nothing at all it is what is there, of a full pixel
        // that one. The quotient by 255 is exact for all of 16 bits but 65535.
        const auto half = [](__m128i s, __m128i d) {
            const __m128i a = _mm_shufflehi_epi16(_mm_shufflelo_epi16(s, _MM_SHUFFLE(3, 3, 3, 3)), _MM_SHUFFLE(3, 3, 3, 3));
            const __m128i v = _mm_add_epi16(_mm_mullo_epi16(d, _mm_sub_epi16(_mm_set1_epi16(255), a)), _mm_set1_epi16(127));
            return _mm_add_epi16(s, _mm_srli_epi16(_mm_add_epi16(_mm_add_epi16(v, _mm_set1_epi16(1)), _mm_srli_epi16(v, 8)), 8));
        };
        const __m128i under = Load(to + i);
        Store(to + i, _mm_packus_epi16(half(_mm_unpacklo_epi8(four, zero), _mm_unpacklo_epi8(under, zero)), half(_mm_unpackhi_epi8(four, zero), _mm_unpackhi_epi8(under, zero))));
    }
    plain::LayOver(to + i, from + i, count - i);
}

uint32_t Alike(const uint32_t* have, const uint32_t* want, size_t count)
{
    const __m128i rgb = _mm_set1_epi32(static_cast<int>(kRgb));
    uint32_t bits = 0;
    size_t i = 0;
    for (; i + 4 <= count; i += 4)
        bits |= static_cast<uint32_t>(_mm_movemask_ps(_mm_castsi128_ps(_mm_cmpeq_epi32(_mm_and_si128(Load(have + i), rgb), Load(want + i))))) << i;
    return i < count ? bits | plain::Alike(have + i, want + i, count - i) << i : bits;
}

size_t Below16(const uint8_t* p, size_t count)
{
    const __m128i high = _mm_set1_epi8(static_cast<char>(0xF0));
    size_t i = 0;
    while (i + 16 <= count && _mm_movemask_epi8(_mm_cmpeq_epi8(_mm_and_si128(Load(p + i), high), _mm_setzero_si128())) == 0xFFFF)
        i += 16;
    return i + plain::Below16(p + i, count - i);
}

#else

bool AllNothing(const Paint* paints, size_t stride, int n)
{
    for (int y = 0; y < n; y++) {
        for (int x = 0; x < n; x++) {
            if (!paints[static_cast<size_t>(y) * stride + static_cast<size_t>(x)].Nothing())
                return false;
        }
    }
    return true;
}

bool AllHide(const Paint* paints, size_t stride, int n)
{
    uint32_t keep = 0;
    for (int y = 0; y < n; y++) {
        for (int x = 0; x < n; x++)
            keep |= paints[static_cast<size_t>(y) * stride + static_cast<size_t>(x)].keep;
    }
    return keep == 0;
}

void PaintBlock(uint32_t* pixels, const Paint* paints, size_t stride, int n, bool half) { plain::PaintBlock(pixels, paints, stride, n, half); }
void Take(uint32_t* have, const uint32_t* want, const uint32_t* from, size_t count) { plain::Take(have, want, from, count); }
void Darken(uint32_t* to, const uint32_t* from, const uint8_t* amounts, size_t count, uint32_t top) { plain::Darken(to, from, amounts, count, top); }
void Compare(const Paint* paints, const uint32_t* before, const uint32_t* after, size_t count, uint8_t* out, Found* found) { plain::Compare(paints, before, after, count, out, found); }
void PaintOver(const Paint* paints, const uint32_t* before, const uint8_t* visible, size_t count, uint32_t* after) { plain::PaintOver(paints, before, visible, count, after); }
void Average(Paint* out, const Paint* rows, size_t stride, int n, size_t count) { plain::Average(out, rows, stride, n, count); }
void LayOver(uint32_t* to, const uint32_t* from, size_t count) { plain::LayOver(to, from, count); }
uint32_t Alike(const uint32_t* have, const uint32_t* want, size_t count) { return plain::Alike(have, want, count); }
size_t Below16(const uint8_t* p, size_t count) { return plain::Below16(p, count); }

#endif

void Changed(const uint32_t* before, const uint32_t* after, size_t count, uint8_t* out, Found* found)
{
    size_t other = 0;
    for (size_t i = 0; i < count; i++) {
        const bool same = ((before[i] ^ after[i]) & kRgb) == 0;
        out[i] = same ? 0xFF : 2;
        other += same ? 0 : 1;
    }
    found->other += other;
}

}

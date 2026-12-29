#define NOMINMAX
#include "platform/pixel_rows.h"

#include "platform/creature_pack.h"
#include "platform/map_layer.h"
#include "platform/text_overlay.h"

#include <algorithm>
#include <cmath>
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

    size_t Differ(const uint32_t* before, const uint32_t* after, size_t count, uint8_t* out)
    {
        size_t found = 0;
        for (size_t i = 0; i < count; i++) {
            out[i] = ((before[i] ^ after[i]) & kRgb) != 0 ? 1 : 0;
            found += out[i];
        }
        return found;
    }

    void CurveDown(float* to, const float* from, size_t stride, const float* weights, size_t count)
    {
        // Finish each row before adding the next, as in glow's Curve.
        // With all four taps in one loop iteration, GCC can fuse the first
        // product into the second and move a half across the rounding tie.
        std::fill_n(to, count * 4, 0.0f);
        for (size_t row = 0; row < 4; row++) {
            const float weight = weights[row];
            const size_t offset = row * stride;
            for (size_t i = 0; i < count * 4; i++)
                to[i] += weight * from[offset + i];
        }
    }

    void CurveAcross(int16_t* to, size_t step, const float* from, const float* weights, size_t count)
    {
        for (size_t i = 0; i < count; i++) {
            for (size_t c = 0; c < 4; c++) {
                const float* const s = from + i * 4 + c;
                to[i * step * 4 + c] = static_cast<int16_t>(std::lround(weights[0] * s[0] + weights[1] * s[4] + weights[2] * s[8] + weights[3] * s[12]));
            }
        }
    }

    void Add(uint32_t* to, const int16_t* add, size_t count)
    {
        for (size_t i = 0; i < count; i++) {
            uint32_t v = 0;
            for (size_t c = 0; c < 3; c++)
                v |= static_cast<uint32_t>(std::clamp(static_cast<int>(to[i] >> (8 * c) & 0xFF) + add[i * 4 + c], 0, 255)) << (8 * c);
            to[i] = v;
        }
    }

    uint32_t Over(uint32_t ground, uint32_t pixel, const Rule& rule)
    {
        const uint32_t r = pixel >> 16 & 0xFF;
        const uint32_t g = pixel >> 8 & 0xFF;
        const uint32_t b = pixel & 0xFF;
        const uint32_t gr = ground >> 16 & 0xFF;
        const uint32_t gg = ground >> 8 & 0xFF;
        const uint32_t gb = ground & 0xFF;
        switch (rule.blend) {
        case creature_pack::Blend::Glow: {
            // CVidCell::sub_7D1190: dark colours are not drawn, bright ones are
            // drawn as they are, the rest by their brightness and only over ground
            // that is no brighter.
            const uint32_t sum = r + g + b;
            if (sum <= 0x81)
                return ground & kRgb;
            if (sum >= 0x28C)
                return pixel & kRgb;
            const uint32_t alpha = sum * 0x2A >> 7;
            if (alpha < (gr >> 3) + (gg >> 3) + (gb >> 3))
                return ground & kRgb;
            const uint32_t rest = alpha ^ 0xFF;
            return (r * alpha + gr * rest) >> 8 << 16 | (g * alpha + gg * rest) >> 8 << 8 | (b * alpha + gb * rest) >> 8;
        }
        case creature_pack::Blend::Brightest: // CVidCell::Blt8To32Brightest
            if (rule.skipDark && (pixel & 0xF0F0F0) == 0)
                return ground & kRgb;
            return std::max(r, gr) << 16 | std::max(g, gg) << 8 | std::max(b, gb);
        default: {
            const uint32_t cover = pixel >> 24;
            if (cover == 0)
                return ground & kRgb;
            const uint32_t mine = rule.blend == creature_pack::Blend::Translucent ? static_cast<uint32_t>(256 - rule.trans) : 256u;
            const uint32_t keep = 256 - ((cover + (cover >> 7)) * mine >> 8);
            const auto one = [&](uint32_t c, uint32_t under) { return std::min<uint32_t>(255u, (c * mine + under * keep) >> 8); };
            return one(r, gr) << 16 | one(g, gg) << 8 | one(b, gb);
        }
        }
    }

    bool PutOver(uint32_t* to, const uint32_t* pixels, size_t count, const Rule& rule, bool half)
    {
        bool any = false;
        for (size_t i = 0; i < count; i++) {
            if (pixels[i] == 0)
                continue;
            const uint32_t whole = Over(to[i], pixels[i], rule);
            if (whole != (to[i] & kRgb)) {
                to[i] = half ? HalfWay(to[i], whole) : whole;
                any = true;
            }
        }
        return any;
    }

    void Blocks(uint32_t* to, const uint32_t* rows, size_t across, int n, size_t count)
    {
        const size_t f = static_cast<size_t>(n);
        for (size_t i = 0; i < count; i++) {
            for (size_t s = 0; s < f * f; s++)
                *to++ = rows[s / f * across + i * f + s % f];
        }
    }

    void Showing(const uint32_t* pixels, size_t count, size_t size, const Rule& rule, uint8_t* out)
    {
        const auto drawn = [&rule](uint32_t v) {
            if (rule.blend == creature_pack::Blend::Glow)
                return (v >> 16 & 0xFF) + (v >> 8 & 0xFF) + (v & 0xFF) > 0x81;
            if (rule.blend == creature_pack::Blend::Brightest)
                return !rule.skipDark || (v & 0xF0F0F0) != 0;
            return v >> 24 != 0;
        };
        for (size_t i = 0; i < count; i++) {
            out[i] = 0;
            for (size_t s = 0; s < size; s++) {
                const uint32_t v = pixels[i * size + s];
                if (v != 0)
                    out[i] = std::max<uint8_t>(out[i], drawn(v) ? 2 : 1);
            }
        }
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

size_t Differ(const uint32_t* before, const uint32_t* after, size_t count, uint8_t* out)
{
    const __m128i rgb = _mm_set1_epi32(static_cast<int>(kRgb));
    size_t found = 0;
    size_t i = 0;
    for (; i + 16 <= count; i += 16) {
        const auto same = [&](size_t at) { return _mm_cmpeq_epi32(_mm_and_si128(_mm_xor_si128(Load(before + i + at), Load(after + i + at)), rgb), _mm_setzero_si128()); };
        const __m128i all = _mm_packs_epi16(_mm_packs_epi32(same(0), same(4)), _mm_packs_epi32(same(8), same(12)));
        found += 16 - Bits(_mm_movemask_epi8(all));
        Store(out + i, _mm_andnot_si128(all, _mm_set1_epi8(1)));
    }
    return found + plain::Differ(before + i, after + i, count - i, out + i);
}

void CurveDown(float* to, const float* from, size_t stride, const float* weights, size_t count)
{
    const __m128 w[4] = { _mm_set1_ps(weights[0]), _mm_set1_ps(weights[1]), _mm_set1_ps(weights[2]), _mm_set1_ps(weights[3]) };
    for (size_t i = 0; i < count * 4; i += 4) {
        const auto row = [&](size_t n) { return _mm_mul_ps(w[n], _mm_loadu_ps(from + n * stride + i)); };
        // Added in the order of the plain way.
        _mm_storeu_ps(to + i, _mm_add_ps(_mm_add_ps(_mm_add_ps(row(0), row(1)), row(2)), row(3)));
    }
}

void CurveAcross(int16_t* to, size_t step, const float* from, const float* weights, size_t count)
{
    const __m128 w[4] = { _mm_set1_ps(weights[0]), _mm_set1_ps(weights[1]), _mm_set1_ps(weights[2]), _mm_set1_ps(weights[3]) };
    const __m128 sign = _mm_castsi128_ps(_mm_set1_epi32(static_cast<int>(0x80000000u)));
    const __m128 half = _mm_set1_ps(0.5f);
    for (size_t i = 0; i < count; i++) {
        const auto one = [&](size_t n) { return _mm_mul_ps(w[n], _mm_loadu_ps(from + (i + n) * 4)); };
        const __m128 sum = _mm_add_ps(_mm_add_ps(_mm_add_ps(one(0), one(1)), one(2)), one(3));
        // std::lround: halves away from zero. What is cut off is exact, a half
        // added before the cut would not be.
        const __m128i cut = _mm_cvttps_epi32(sum);
        const __m128 rest = _mm_sub_ps(sum, _mm_cvtepi32_ps(cut));
        const __m128i up = _mm_castps_si128(_mm_cmpge_ps(_mm_andnot_ps(sign, rest), half));
        const __m128i way = _mm_or_si128(_mm_srai_epi32(_mm_castps_si128(rest), 31), _mm_set1_epi32(1));
        const __m128i whole = _mm_add_epi32(cut, _mm_and_si128(up, way));
        _mm_storel_epi64(reinterpret_cast<__m128i*>(to + i * step * 4), _mm_packs_epi32(whole, whole));
    }
}

void Add(uint32_t* to, const int16_t* add, size_t count)
{
    const __m128i zero = _mm_setzero_si128();
    const __m128i rgb = _mm_set1_epi32(static_cast<int>(kRgb));
    size_t i = 0;
    for (; i + 4 <= count; i += 4) {
        const __m128i ground = Load(to + i);
        const __m128i low = _mm_adds_epi16(_mm_unpacklo_epi8(ground, zero), Load(add + i * 4));
        const __m128i high = _mm_adds_epi16(_mm_unpackhi_epi8(ground, zero), Load(add + i * 4 + 8));
        Store(to + i, _mm_and_si128(_mm_packus_epi16(low, high), rgb));
    }
    plain::Add(to + i, add + i * 4, count - i);
}

bool PutOver(uint32_t* to, const uint32_t* pixels, size_t count, const Rule& rule, bool half)
{
    const __m128i zero = _mm_setzero_si128();
    const __m128i rgb = _mm_set1_epi32(static_cast<int>(kRgb));
    const __m128i of8 = _mm_set1_epi32(0xFF);
    // The same number in all lanes of a pixel, of two pixels.
    const auto low = [](__m128i four) { const __m128i v = _mm_unpacklo_epi32(four, four); return _mm_or_si128(v, _mm_slli_epi32(v, 16)); };
    const auto high = [](__m128i four) { const __m128i v = _mm_unpackhi_epi32(four, four); return _mm_or_si128(v, _mm_slli_epi32(v, 16)); };
    bool any = false;
    size_t i = 0;
    for (; i + 4 <= count; i += 4) {
        const __m128i pixel = Load(pixels + i);
        const __m128i none = _mm_cmpeq_epi32(pixel, zero);
        if (_mm_movemask_epi8(none) == 0xFFFF)
            continue;
        const __m128i was = Load(to + i);
        const __m128i ground = _mm_and_si128(was, rgb);
        const __m128i colour = _mm_and_si128(pixel, rgb);
        __m128i left = none; // the ground stays
        __m128i whole;
        if (rule.blend == creature_pack::Blend::Glow) {
            const auto channels = [&](__m128i v) { return _mm_add_epi32(_mm_add_epi32(_mm_and_si128(v, of8), _mm_and_si128(_mm_srli_epi32(v, 8), of8)), _mm_srli_epi32(v, 16)); };
            const __m128i sum = channels(colour);
            const __m128i alpha = _mm_srli_epi32(_mm_mullo_epi16(sum, _mm_set1_epi32(0x2A)), 7);
            const __m128i light = channels(_mm_and_si128(_mm_srli_epi32(ground, 3), _mm_set1_epi32(0x1F1F1F)));
            const __m128i bright = _mm_cmpgt_epi32(sum, _mm_set1_epi32(0x28B));
            left = _mm_or_si128(left, _mm_or_si128(_mm_cmplt_epi32(sum, _mm_set1_epi32(0x82)), _mm_andnot_si128(bright, _mm_cmplt_epi32(alpha, light))));
            if (_mm_movemask_epi8(left) == 0xFFFF)
                continue;
            const __m128i rest = _mm_xor_si128(alpha, of8);
            const __m128i a = _mm_srli_epi16(_mm_add_epi16(_mm_mullo_epi16(_mm_unpacklo_epi8(colour, zero), low(alpha)), _mm_mullo_epi16(_mm_unpacklo_epi8(ground, zero), low(rest))), 8);
            const __m128i b = _mm_srli_epi16(_mm_add_epi16(_mm_mullo_epi16(_mm_unpackhi_epi8(colour, zero), high(alpha)), _mm_mullo_epi16(_mm_unpackhi_epi8(ground, zero), high(rest))), 8);
            whole = Pick(bright, colour, _mm_packus_epi16(a, b));
        } else if (rule.blend == creature_pack::Blend::Brightest) {
            if (rule.skipDark)
                left = _mm_or_si128(left, _mm_cmpeq_epi32(_mm_and_si128(pixel, _mm_set1_epi32(0xF0F0F0)), zero));
            whole = _mm_max_epu8(colour, ground);
        } else {
            const __m128i cover = _mm_srli_epi32(pixel, 24);
            left = _mm_or_si128(left, _mm_cmpeq_epi32(cover, zero));
            const int of = rule.blend == creature_pack::Blend::Translucent ? 256 - rule.trans : 256;
            const __m128i mine = _mm_set1_epi16(static_cast<int16_t>(of));
            // At most 256 by 256, which is one too many for 16 bits.
            const __m128i share = of == 256 ? _mm_add_epi32(cover, _mm_srli_epi32(cover, 7)) : _mm_srli_epi32(_mm_mullo_epi16(_mm_add_epi32(cover, _mm_srli_epi32(cover, 7)), mine), 8);
            const __m128i keep = _mm_sub_epi32(_mm_set1_epi32(256), share);
            // More than 16 bits is more than 255 << 8 too.
            const __m128i a = _mm_srli_epi16(_mm_adds_epu16(_mm_mullo_epi16(_mm_unpacklo_epi8(colour, zero), mine), _mm_mullo_epi16(_mm_unpacklo_epi8(ground, zero), low(keep))), 8);
            const __m128i b = _mm_srli_epi16(_mm_adds_epu16(_mm_mullo_epi16(_mm_unpackhi_epi8(colour, zero), mine), _mm_mullo_epi16(_mm_unpackhi_epi8(ground, zero), high(keep))), 8);
            whole = _mm_packus_epi16(a, b);
        }
        left = _mm_or_si128(left, _mm_cmpeq_epi32(whole, ground));
        if (_mm_movemask_epi8(left) == 0xFFFF)
            continue;
        if (half) {
            const __m128i of127 = _mm_set1_epi16(127);
            const __m128i of129 = _mm_set1_epi16(129);
            const __m128i a = _mm_srli_epi16(_mm_add_epi16(_mm_mullo_epi16(_mm_unpacklo_epi8(ground, zero), of127), _mm_mullo_epi16(_mm_unpacklo_epi8(whole, zero), of129)), 8);
            const __m128i b = _mm_srli_epi16(_mm_add_epi16(_mm_mullo_epi16(_mm_unpackhi_epi8(ground, zero), of127), _mm_mullo_epi16(_mm_unpackhi_epi8(whole, zero), of129)), 8);
            whole = _mm_packus_epi16(a, b);
        }
        Store(to + i, Pick(left, was, whole));
        any = true;
    }
    return plain::PutOver(to + i, pixels + i, count - i, rule, half) || any;
}

void Blocks(uint32_t* to, const uint32_t* rows, size_t across, int n, size_t count)
{
    size_t i = 0;
    if (n == 2) {
        for (; i + 2 <= count; i += 2) {
            const __m128i a = Load(rows + i * 2);
            const __m128i b = Load(rows + across + i * 2);
            Store(to + i * 4, _mm_unpacklo_epi64(a, b));
            Store(to + i * 4 + 4, _mm_unpackhi_epi64(a, b));
        }
    } else if (n == 4) {
        for (; i < count; i++) {
            for (size_t s = 0; s < 4; s++)
                Store(to + i * 16 + s * 4, Load(rows + s * across + i * 4));
        }
    }
    const size_t f = static_cast<size_t>(n);
    plain::Blocks(to + i * f * f, rows + i * f, across, n, count - i);
}

void Showing(const uint32_t* pixels, size_t count, size_t size, const Rule& rule, uint8_t* out)
{
    if (size < 4) {
        plain::Showing(pixels, count, size, rule, out);
        return;
    }
    const __m128i zero = _mm_setzero_si128();
    const __m128i of8 = _mm_set1_epi32(0xFF);
    for (size_t i = 0; i < count; i++) {
        __m128i all = zero;
        __m128i dark = _mm_set1_epi32(-1);
        for (size_t s = 0; s < size; s += 4) {
            const __m128i v = Load(pixels + i * size + s);
            all = _mm_or_si128(all, v);
            __m128i one = _mm_cmpeq_epi32(v, zero);
            if (rule.blend == creature_pack::Blend::Glow) {
                const __m128i sum = _mm_add_epi32(_mm_add_epi32(_mm_and_si128(v, of8), _mm_and_si128(_mm_srli_epi32(v, 8), of8)), _mm_and_si128(_mm_srli_epi32(v, 16), of8));
                one = _mm_cmplt_epi32(sum, _mm_set1_epi32(0x82));
            } else if (rule.blend != creature_pack::Blend::Brightest) {
                one = _mm_cmpeq_epi32(_mm_srli_epi32(v, 24), zero);
            } else if (rule.skipDark) {
                one = _mm_cmpeq_epi32(_mm_and_si128(v, _mm_set1_epi32(0xF0F0F0)), zero);
            }
            dark = _mm_and_si128(dark, one);
        }
        const bool nothing = _mm_movemask_epi8(_mm_cmpeq_epi32(all, zero)) == 0xFFFF;
        out[i] = nothing ? 0 : _mm_movemask_epi8(dark) == 0xFFFF ? 1
                                                                 : 2;
    }
}

#else

void Blocks(uint32_t* to, const uint32_t* rows, size_t across, int n, size_t count) { plain::Blocks(to, rows, across, n, count); }
void Showing(const uint32_t* pixels, size_t count, size_t size, const Rule& rule, uint8_t* out) { plain::Showing(pixels, count, size, rule, out); }
size_t Differ(const uint32_t* before, const uint32_t* after, size_t count, uint8_t* out) { return plain::Differ(before, after, count, out); }
void CurveDown(float* to, const float* from, size_t stride, const float* weights, size_t count) { plain::CurveDown(to, from, stride, weights, count); }
void CurveAcross(int16_t* to, size_t step, const float* from, const float* weights, size_t count) { plain::CurveAcross(to, step, from, weights, count); }
void Add(uint32_t* to, const int16_t* add, size_t count) { plain::Add(to, add, count); }
bool PutOver(uint32_t* to, const uint32_t* pixels, size_t count, const Rule& rule, bool half) { return plain::PutOver(to, pixels, count, rule, half); }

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

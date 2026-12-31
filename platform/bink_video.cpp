#include "platform/bink_video.h"

#include "platform/bink_bits.h"
#include "platform/bink_tables.h"

#include <algorithm>
#include <cmath>
#include <cstring>

namespace platform::bink {

namespace {

    constexpr size_t kSide = 8;
    constexpr size_t kPixels = kSide * kSide;
    using Block = std::array<int32_t, kPixels>;

    // A code's leaf for every seven bits that can follow, and its length.
    struct Leaf {
        uint8_t index = 0;
        uint8_t length = 0;
    };
    constexpr unsigned kLongest = 7;
    using Trees = std::array<std::array<Leaf, 1u << kLongest>, 16>;

    const Trees& TreeTable()
    {
        static const Trees trees = [] {
            Trees t;
            for (size_t tree = 0; tree < t.size(); tree++) {
                for (uint8_t leaf = 0; leaf < 16; leaf++) {
                    const uint8_t length = kCodeLengths[tree][leaf];
                    for (size_t bits = kCodes[tree][leaf]; bits < t[tree].size(); bits += size_t { 1 } << length)
                        t[tree][bits] = { leaf, length };
                }
            }
            return t;
        }();
        return trees;
    }

    // A tree and what its leaves stand for.
    class Code {
    public:
        void Read(BitReader& bits)
        {
            m_tree = bits.Get(4);
            for (uint8_t i = 0; i < 16; i++)
                m_values[i] = i;
            if (m_tree == 0)
                return;
            if (bits.Bit()) {
                // The first few are named, the others follow in order.
                const size_t named = bits.Get(3) + 1;
                std::array<bool, 16> used {};
                for (size_t i = 0; i < named; i++) {
                    m_values[i] = static_cast<uint8_t>(bits.Get(4));
                    used[m_values[i]] = true;
                }
                size_t to = named;
                for (uint8_t value = 0; value < 16 && to < 16; value++) {
                    if (!used[value])
                        m_values[to++] = value;
                }
                return;
            }
            // Shuffled: neighbouring runs of 1, 2, 4, 8 values are merged, a
            // bit saying from which of the two the next one comes.
            const unsigned depth = bits.Get(2);
            for (size_t run = 1; run <= size_t { 1 } << depth; run *= 2) {
                std::array<uint8_t, 16> merged {};
                for (size_t at = 0; at < 16; at += run * 2) {
                    size_t left = at;
                    size_t right = at + run;
                    for (size_t to = at; to < at + run * 2; to++) {
                        const bool second = left == at + run || (right < at + run * 2 && bits.Bit());
                        merged[to] = m_values[second ? right++ : left++];
                    }
                }
                m_values = merged;
            }
        }

        unsigned Next(BitReader& bits) const
        {
            const Leaf leaf = TreeTable()[m_tree][bits.Peek(kLongest)];
            bits.Skip(leaf.length);
            return m_values[leaf.index];
        }

    private:
        unsigned m_tree = 0;
        std::array<uint8_t, 16> m_values {};
    };

    // One kind of value the blocks take in turn, read ahead in batches.
    class Stream {
    public:
        // most: how many values a row of blocks may need.
        void Start(size_t most)
        {
            m_countBits = 0;
            for (size_t rest = most + 511; rest != 0; rest >>= 1)
                m_countBits++;
            m_ended = false;
            m_values.clear();
            m_next = 0;
        }

        // How many values follow; 0 while the last batch lasts, and for good
        // after an empty one.
        size_t Batch(BitReader& bits)
        {
            if (m_ended || m_next < m_values.size())
                return 0;
            m_values.clear();
            m_next = 0;
            const size_t count = bits.Get(m_countBits);
            m_ended = count == 0;
            return count;
        }

        void Add(int value) { m_values.push_back(static_cast<int16_t>(value)); }
        void Fill(size_t count, int value) { m_values.insert(m_values.end(), count, static_cast<int16_t>(value)); }
        size_t Size() const { return m_values.size(); }
        int Last() const { return m_values.empty() ? 0 : m_values.back(); }

        size_t Left() const { return m_values.size() - m_next; }
        int Next() { return m_values[m_next++]; }

    private:
        unsigned m_countBits = 0;
        bool m_ended = false;
        std::vector<int16_t> m_values;
        size_t m_next = 0;
    };

    enum Kind : int {
        kSkip,
        kDouble, // a 16x16 block: one of the kinds from kRuns on, twice the size
        kMotion,
        kRuns,
        kResidue,
        kAlone,
        kFill,
        kAdded,
        kPattern,
        kRaw,
    };

    // The transforms' weights as 16.16 fixed point, in the order of kScan. The
    // transform below leaves a scale out of each row and column; it is in here.
    using Weights = std::array<std::array<int32_t, kPixels>, 16>;

    Weights MakeWeights(const uint8_t (&weights)[kPixels])
    {
        // sqrt(2) cos(pi k / 16). The original's table was made with a root
        // of this precision: nearly every entry agrees to the last bit.
        const double root = 1.4142136;
        std::array<double, kSide> scale { 1.0 };
        for (size_t k = 1; k < kSide; k++)
            scale[k] = root * std::cos(static_cast<double>(k) * 3.14159265358979323846 / 16.0);
        Weights out;
        for (size_t step = 0; step < out.size(); step++) {
            const double by = 65536.0 / 16.0 * kSteps[step][0] / kSteps[step][1];
            for (size_t i = 0; i < kPixels; i++) {
                const size_t at = kScan[i];
                out[step][i] = static_cast<int32_t>(std::floor(weights[at] * scale[at / kSide] * scale[at % kSide] * by + 0.5));
            }
        }
        return out;
    }

    // The coefficients are coded from their highest bits down, as a tree over
    // the scan order: a node of twenty is four and a node of sixteen, that is
    // four nodes of four. At each bit the nodes and coefficients still open are
    // asked in the order of the list whether they start here.
    class Tree {
    public:
        // residue: 0 to 3 are a node; else the first is known, and the three
        // after it are open by themselves.
        explicit Tree(bool residue)
        {
            Append(4, kTwenty);
            Append(24, kTwenty);
            Append(44, kTwenty);
            if (residue) {
                Append(0, kFour);
            } else {
                Append(1, kOne);
                Append(2, kOne);
                Append(3, kOne);
            }
        }

        // One bit's pass: found(i) for every coefficient that starts at it,
        // false to end it there.
        template <typename Found>
        bool Pass(BitReader& bits, Found found)
        {
            for (size_t at = m_first; at < m_end;) {
                const Node node = m_nodes[at];
                if (node.kind == kGone || !bits.Bit()) {
                    at++;
                    continue;
                }
                switch (node.kind) {
                case kTwenty:
                    m_nodes[at] = { static_cast<uint8_t>(node.from + 4), kSixteen };
                    break;
                case kSixteen:
                    m_nodes[at].kind = kFour;
                    for (int i = 4; i < 16; i += 4)
                        Append(node.from + i, kFour);
                    continue; // the node is asked again as what it is now
                default:
                    m_nodes[at++].kind = kGone;
                    break;
                }
                if (node.kind == kOne) {
                    if (!found(node.from))
                        return false;
                    continue;
                }
                for (int i = node.from; i < node.from + 4; i++) {
                    if (bits.Bit())
                        m_nodes[--m_first] = { static_cast<uint8_t>(i), kOne }; // not yet
                    else if (!found(i))
                        return false;
                }
            }
            return true;
        }

    private:
        enum NodeKind : uint8_t {
            kGone,
            kTwenty,
            kSixteen,
            kFour,
            kOne,
        };
        struct Node {
            uint8_t from = 0;
            NodeKind kind = kGone;
        };

        void Append(int from, NodeKind kind) { m_nodes[m_end++] = { static_cast<uint8_t>(from), kind }; }

        // In front: every coefficient at most once. Behind: the six it starts
        // with and three for each node of sixteen.
        std::array<Node, kPixels + 16> m_nodes;
        size_t m_first = kPixels;
        size_t m_end = kPixels;
    };

    // Wraps around, as the films expect: the encoder counted on it, and with a
    // limit at 0 and 255 the logo's film gets white spots that spread.
    uint8_t Pixel(int32_t value) { return static_cast<uint8_t>(value & 255); }

    // 11 bits of fraction.
    int32_t Times(int32_t value, int32_t by) { return static_cast<int32_t>(static_cast<int64_t>(value) * by >> 11); }

    // The inverse cosine transform of eight values, step apart, in the form of
    // Arai, Agui and Nakajima: five multiplications, the rest of the scale
    // being in the weights.
    template <size_t step, typename Out>
    void Transform(const int32_t* in, Out out)
    {
        const int32_t sum04 = in[0] + in[4 * step];
        const int32_t diff04 = in[0] - in[4 * step];
        const int32_t sum26 = in[2 * step] + in[6 * step];
        const int32_t turned26 = Times(in[2 * step] - in[6 * step], 2896) - sum26; // sqrt(2)
        const int32_t even0 = sum04 + sum26;
        const int32_t even3 = sum04 - sum26;
        const int32_t even1 = diff04 + turned26;
        const int32_t even2 = diff04 - turned26;

        const int32_t sum53 = in[5 * step] + in[3 * step];
        const int32_t diff53 = in[5 * step] - in[3 * step];
        const int32_t sum17 = in[step] + in[7 * step];
        const int32_t diff17 = in[step] - in[7 * step];
        const int32_t odd0 = sum17 + sum53;
        const int32_t both = Times(diff53 + diff17, 3784); // 2 cos(pi / 8)
        const int32_t odd1 = both + Times(diff53, -5352) - odd0; // and its sum with
        const int32_t odd2 = Times(sum17 - sum53, 2896) - odd1;
        const int32_t odd3 = Times(diff17, 2217) - both + odd2; // and difference to 2 sin(pi / 8)
        out(0, even0 + odd0);
        out(1, even1 + odd1);
        out(2, even2 + odd2);
        out(3, even3 - odd3);
        out(4, even3 + odd3);
        out(5, even2 - odd2);
        out(6, even1 - odd1);
        out(7, even0 - odd0);
    }

    // Columns, then rows, rounded to whole pixel values.
    void Inverse(Block* block)
    {
        Block half;
        for (size_t x = 0; x < kSide; x++)
            Transform<kSide>(&(*block)[x], [&](size_t y, int32_t v) { half[y * kSide + x] = v; });
        for (size_t y = 0; y < kSide; y++)
            Transform<1>(&half[y * kSide], [&](size_t x, int32_t v) { (*block)[y * kSide + x] = (v + 127) >> 8; });
    }

    // The sixty-three coefficients after the known first, then the step.
    void ReadCoefficients(BitReader& bits, const Weights& weights, int first, Block* block)
    {
        std::array<int32_t, kPixels> values {};
        values[0] = first;
        std::array<uint8_t, kPixels> found {};
        size_t count = 0;
        Tree tree(false);
        for (unsigned level = bits.Get(4); level > 0; level--) {
            tree.Pass(bits, [&](int i) {
                const int32_t value = static_cast<int32_t>(1u << (level - 1) | bits.Get(level - 1));
                values[static_cast<size_t>(i)] = bits.Bit() ? -value : value;
                found[count++] = static_cast<uint8_t>(i);
                return true;
            });
        }
        const std::array<int32_t, kPixels>& by = weights[bits.Get(4)];
        block->fill(0);
        // The limit is far above what a picture needs and keeps the transform
        // within 32 bits whatever the file says.
        const auto put = [&](size_t i) {
            const int64_t value = static_cast<int64_t>(values[i]) * by[i] >> 11;
            (*block)[kScan[i]] = static_cast<int32_t>(std::clamp<int64_t>(value, -(1 << 20), 1 << 20));
        };
        put(0);
        for (size_t i = 0; i < count; i++)
            put(found[i]);
    }

    // What is added to a moved block, bit by bit, until the block's number of
    // bits set has been read.
    void ReadResidue(BitReader& bits, Block* block)
    {
        block->fill(0);
        int left = static_cast<int>(bits.Get(7));
        std::array<uint8_t, kPixels> found {};
        size_t count = 0;
        Tree tree(true);
        for (int bit = 1 << bits.Get(3); bit > 0; bit >>= 1) {
            const size_t before = count;
            for (size_t i = 0; i < before; i++) {
                if (!bits.Bit())
                    continue;
                int32_t& value = (*block)[found[i]];
                value += value < 0 ? -bit : bit;
                if (left-- == 0)
                    return;
            }
            const bool more = tree.Pass(bits, [&](int i) {
                const uint8_t at = kScan[i];
                (*block)[at] = bits.Bit() ? -bit : bit;
                found[count++] = at;
                return left-- != 0;
            });
            if (!more)
                return;
        }
    }

    class PlaneDecoder {
    public:
        PlaneDecoder(BitReader& bits, const Plane& last, Plane& plane)
            : m_bits(bits)
            , m_last(last)
            , m_plane(plane)
        {
        }

        bool Run()
        {
            const size_t across = (static_cast<size_t>(m_plane.width) + 7) / kSide;
            const size_t down = (static_cast<size_t>(m_plane.height) + 7) / kSide;
            m_kinds.Start(across);
            m_doubled.Start((static_cast<size_t>(m_plane.width) + 7) / (kSide * 2));
            m_colours.Start(across * 64);
            m_patterns.Start(across * 8);
            m_moveX.Start(across);
            m_moveY.Start(across);
            m_firstAlone.Start(across);
            m_firstAdded.Start(across);
            m_lengths.Start(across * 48);
            m_kindCode.Read(m_bits);
            m_doubledCode.Read(m_bits);
            for (Code& code : m_highColour)
                code.Read(m_bits);
            m_lowColour.Read(m_bits);
            m_patternCode.Read(m_bits);
            m_moveXCode.Read(m_bits);
            m_moveYCode.Read(m_bits);
            m_lengthCode.Read(m_bits);
            for (size_t y = 0; y < down; y++) {
                ReadKinds(m_kinds, m_kindCode);
                ReadKinds(m_doubled, m_doubledCode);
                ReadColours();
                ReadPatterns();
                ReadMoves(m_moveX, m_moveXCode);
                ReadMoves(m_moveY, m_moveYCode);
                ReadFirsts(m_firstAlone, false);
                ReadFirsts(m_firstAdded, true);
                ReadLengths();
                for (size_t x = 0; x < across; x++) {
                    if (m_bits.Failed() || m_damaged || m_kinds.Left() == 0)
                        return false;
                    const int kind = m_kinds.Next();
                    if (kind == kDouble) {
                        // Named again in the row below, where it is done.
                        if (y % 2 == 0 && !DrawDouble(x, y))
                            return false;
                        x++;
                    } else if (!Draw(kind, x, y)) {
                        return false;
                    }
                }
            }
            m_bits.Align();
            return !m_bits.Failed() && !m_damaged;
        }

    private:
        void ReadKinds(Stream& to, const Code& code)
        {
            const size_t count = to.Batch(m_bits);
            if (count == 0)
                return;
            if (m_bits.Bit()) {
                to.Fill(count, static_cast<int>(m_bits.Get(4)));
                return;
            }
            while (to.Size() < count && !m_bits.Failed()) {
                const unsigned value = code.Next(m_bits);
                if (value < 12) {
                    to.Add(static_cast<int>(value));
                } else {
                    static const size_t kRepeats[] = { 4, 8, 12, 32 };
                    to.Fill(kRepeats[value - 12], to.Last());
                }
            }
        }

        int NextColour()
        {
            m_lastHigh = m_highColour[m_lastHigh].Next(m_bits);
            return static_cast<int>(m_lastHigh << 4 | m_lowColour.Next(m_bits));
        }

        void ReadColours()
        {
            const size_t count = m_colours.Batch(m_bits);
            if (count == 0)
                return;
            if (m_bits.Bit()) {
                m_colours.Fill(count, NextColour());
                return;
            }
            while (m_colours.Size() < count && !m_bits.Failed())
                m_colours.Add(NextColour());
        }

        void ReadPatterns()
        {
            const size_t count = m_patterns.Batch(m_bits);
            while (m_patterns.Size() < count && !m_bits.Failed()) {
                const unsigned low = m_patternCode.Next(m_bits);
                m_patterns.Add(static_cast<int>(low | m_patternCode.Next(m_bits) << 4));
            }
        }

        int Signed(unsigned value) { return value != 0 && m_bits.Bit() ? -static_cast<int>(value) : static_cast<int>(value); }

        void ReadMoves(Stream& to, const Code& code)
        {
            const size_t count = to.Batch(m_bits);
            if (count == 0)
                return;
            if (m_bits.Bit()) {
                to.Fill(count, Signed(m_bits.Get(4)));
                return;
            }
            while (to.Size() < count && !m_bits.Failed())
                to.Add(Signed(code.Next(m_bits)));
        }

        // Differences to the value before, eight sharing a width.
        void ReadFirsts(Stream& to, bool sign)
        {
            const size_t count = to.Batch(m_bits);
            if (count == 0)
                return;
            int value = sign ? Signed(m_bits.Get(10)) : static_cast<int>(m_bits.Get(11));
            to.Add(value);
            while (to.Size() < count && !m_bits.Failed()) {
                const unsigned width = m_bits.Get(4);
                for (size_t end = std::min(to.Size() + 8, count); to.Size() < end;) {
                    if (width != 0)
                        value += Signed(m_bits.Get(width));
                    if (value < INT16_MIN || value > INT16_MAX) {
                        m_damaged = true;
                        return;
                    }
                    to.Add(value);
                }
            }
        }

        void ReadLengths()
        {
            const size_t count = m_lengths.Batch(m_bits);
            if (count == 0)
                return;
            if (m_bits.Bit()) {
                m_lengths.Fill(count, static_cast<int>(m_bits.Get(4)));
                return;
            }
            while (m_lengths.Size() < count && !m_bits.Failed())
                m_lengths.Add(static_cast<int>(m_lengthCode.Next(m_bits)));
        }

        // The kinds that need nothing of the last picture, as 64 pixels.
        bool DrawAlone(int kind, uint8_t* out)
        {
            switch (kind) {
            case kRuns: {
                const uint8_t* const walk = kWalks[m_bits.Get(4)];
                size_t at = 0;
                while (at < kPixels - 1) {
                    if (m_lengths.Left() == 0)
                        return false;
                    const size_t run = static_cast<size_t>(m_lengths.Next()) + 1;
                    const bool same = m_bits.Bit();
                    if (run > kPixels - at || m_colours.Left() < (same ? 1 : run))
                        return false;
                    if (same) {
                        const uint8_t colour = static_cast<uint8_t>(m_colours.Next());
                        for (size_t i = 0; i < run; i++)
                            out[walk[at++]] = colour;
                    } else {
                        for (size_t i = 0; i < run; i++)
                            out[walk[at++]] = static_cast<uint8_t>(m_colours.Next());
                    }
                }
                if (at < kPixels) {
                    if (m_colours.Left() == 0)
                        return false;
                    out[walk[at]] = static_cast<uint8_t>(m_colours.Next());
                }
                return true;
            }
            case kAlone: {
                static const Weights weights = MakeWeights(kAloneWeights);
                if (m_firstAlone.Left() == 0)
                    return false;
                Block block;
                ReadCoefficients(m_bits, weights, m_firstAlone.Next(), &block);
                Inverse(&block);
                for (size_t i = 0; i < kPixels; i++)
                    out[i] = Pixel(block[i]);
                return true;
            }
            case kFill:
                if (m_colours.Left() == 0)
                    return false;
                std::memset(out, m_colours.Next(), kPixels);
                return true;
            case kPattern: {
                if (m_colours.Left() < 2 || m_patterns.Left() < kSide)
                    return false;
                const int first = m_colours.Next();
                const int second = m_colours.Next();
                for (size_t y = 0; y < kSide; y++) {
                    const int row = m_patterns.Next();
                    for (size_t x = 0; x < kSide; x++)
                        out[y * kSide + x] = static_cast<uint8_t>((row >> x & 1) != 0 ? second : first);
                }
                return true;
            }
            case kRaw:
                if (m_colours.Left() < kPixels)
                    return false;
                for (size_t i = 0; i < kPixels; i++)
                    out[i] = static_cast<uint8_t>(m_colours.Next());
                return true;
            default:
                return false;
            }
        }

        uint8_t* At(size_t x, size_t y) { return &m_plane.pixels[y * kSide * m_plane.stride + x * kSide]; }

        bool DrawDouble(size_t x, size_t y)
        {
            std::array<uint8_t, kPixels> pixels;
            // In a last column on its own only a damaged file has one.
            if ((x + 2) * kSide > m_plane.stride)
                return false;
            if (m_doubled.Left() == 0 || !DrawAlone(m_doubled.Next(), pixels.data()))
                return false;
            uint8_t* const to = At(x, y);
            for (size_t py = 0; py < kSide * 2; py++) {
                for (size_t px = 0; px < kSide * 2; px++)
                    to[py * m_plane.stride + px] = pixels[py / 2 * kSide + px / 2];
            }
            return true;
        }

        bool Draw(int kind, size_t x, size_t y)
        {
            uint8_t* const to = At(x, y);
            const size_t stride = m_plane.stride;
            if (kind != kSkip && kind != kMotion && kind != kResidue && kind != kAdded) {
                std::array<uint8_t, kPixels> pixels;
                if (!DrawAlone(kind, pixels.data()))
                    return false;
                for (size_t py = 0; py < kSide; py++)
                    std::memcpy(to + py * stride, &pixels[py * kSide], kSide);
                return true;
            }
            int fromX = static_cast<int>(x * kSide);
            int fromY = static_cast<int>(y * kSide);
            if (kind != kSkip) {
                if (m_moveX.Left() == 0 || m_moveY.Left() == 0)
                    return false;
                fromX += m_moveX.Next();
                fromY += m_moveY.Next();
            }
            const int side = static_cast<int>(kSide);
            const int wide = (m_plane.width + 7) / side * side;
            const int high = (m_plane.height + 7) / side * side;
            if (fromX < 0 || fromY < 0 || fromX > wide - side || fromY > high - side)
                return false;
            const uint8_t* const from = &m_last.pixels[static_cast<size_t>(fromY) * stride + static_cast<size_t>(fromX)];
            for (size_t py = 0; py < kSide; py++)
                std::memcpy(to + py * stride, from + py * stride, kSide);
            if (kind == kSkip || kind == kMotion)
                return true;
            Block block;
            if (kind == kResidue) {
                ReadResidue(m_bits, &block);
            } else {
                static const Weights weights = MakeWeights(kAddedWeights);
                if (m_firstAdded.Left() == 0)
                    return false;
                ReadCoefficients(m_bits, weights, m_firstAdded.Next(), &block);
                Inverse(&block);
            }
            for (size_t py = 0; py < kSide; py++) {
                for (size_t px = 0; px < kSide; px++)
                    to[py * stride + px] = Pixel(to[py * stride + px] + block[py * kSide + px]);
            }
            return true;
        }

        BitReader& m_bits;
        const Plane& m_last;
        Plane& m_plane;
        bool m_damaged = false;

        Stream m_kinds;
        Stream m_doubled;
        Stream m_colours;
        Stream m_patterns;
        Stream m_moveX;
        Stream m_moveY;
        Stream m_firstAlone; // the transforms' first coefficients
        Stream m_firstAdded;
        Stream m_lengths;
        Code m_kindCode;
        Code m_doubledCode;
        // A colour's high half has a code for each high half before it.
        std::array<Code, 16> m_highColour;
        Code m_lowColour;
        Code m_patternCode;
        Code m_moveXCode;
        Code m_moveYCode;
        Code m_lengthCode;
        unsigned m_lastHigh = 0;
    };

}

VideoDecoder::VideoDecoder(int width, int height, bool grey, bool alpha)
    : m_width(width)
    , m_height(height)
    , m_grey(grey)
    , m_alpha(alpha)
{
    for (std::array<Plane, 3>& planes : m_planes) {
        for (size_t i = 0; i < planes.size(); i++) {
            Plane& plane = planes[i];
            plane.width = i == 0 ? m_width : (m_width + 1) / 2;
            plane.height = i == 0 ? m_height : (m_height + 1) / 2;
            // Whole blocks of 16, so that a doubled one fits at every edge.
            plane.stride = (static_cast<size_t>(plane.width) + 15) / 16 * 16;
            plane.pixels.assign(plane.stride * ((static_cast<size_t>(plane.height) + 15) / 16 * 16), i == 0 ? 16 : 128);
        }
    }
}

bool VideoDecoder::Decode(const uint8_t* packet, size_t bytes)
{
    BitReader bits(packet, bytes);
    const std::array<Plane, 3>& last = m_planes[m_current];
    std::array<Plane, 3>& next = m_planes[1 - m_current];
    if (m_alpha) {
        // How opaque it is matters to nobody here; its length comes first.
        const size_t size = bits.Get(32);
        if (size < 4 || (size - 4) * 8 > bits.Left())
            return false;
        bits.Skip((size - 4) * 8);
    }
    bits.Skip(32); // the length of the brightness
    // Since revision "h" the red difference comes before the blue one.
    for (const size_t i : std::array<size_t, 3> { 0, 2, 1 }) {
        if (i > 0 && (m_grey || bits.Left() == 0))
            next[i].pixels = last[i].pixels;
        else if (!PlaneDecoder(bits, last[i], next[i]).Run())
            return false;
    }
    m_current = 1 - m_current;
    return true;
}

void ToRgb(const std::array<Plane, 3>& planes, uint32_t* out)
{
    const auto limit = [](int v) { return static_cast<uint32_t>(std::clamp(v >> 16, 0, 255)); };
    const int width = planes[0].width;
    for (int y = 0; y < planes[0].height; y++) {
        const uint8_t* const luma = &planes[0].pixels[static_cast<size_t>(y) * planes[0].stride];
        const uint8_t* const blue = &planes[1].pixels[static_cast<size_t>(y / 2) * planes[1].stride];
        const uint8_t* const red = &planes[2].pixels[static_cast<size_t>(y / 2) * planes[2].stride];
        for (int x = 0; x < width; x++) {
            const int l = (luma[x] - 16) * 76309 + 32768;
            const int b = blue[x / 2] - 128;
            const int r = red[x / 2] - 128;
            *out++ = limit(l + 104597 * r) << 16 | limit(l - 25675 * b - 53279 * r) << 8 | limit(l + 132201 * b);
        }
    }
}

}

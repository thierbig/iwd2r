// A pointer-to-member-function field with the exe's width.
//
// The exe (MSVC, single inheritance) stores a member-function pointer as one
// 4-byte code address: CVidBlitter's ctor 0x7B6780 writes DxBlt/DxBltFast
// into six dword slots +0xE8..+0xFC (sizeof 0x100), and CVidPoly's ctor
// 0x7C0DB0 writes DrawHLine16 into the dword at +0x14 (sizeof 0x18). The
// Itanium C++ ABI that GCC and Clang use on i686 Linux makes every
// member-function pointer two words {ptr, adj} = 8 bytes, which moves every
// later member and breaks the 32-bit layout pins (CVidBlitter 0x118, CVideo
// 0x180, CChitin from cNetwork on).
//
// ExePmf<R (C::*)(A...)>::type is the member-function pointer type itself on
// every build whose pointer-to-member already has the exe's width or whose
// layout is not pinned (MSVC x86 and x64, every 64-bit build): those builds
// compile exactly what they compiled before. Only on a 32-bit Itanium build
// (GCC/Clang -m32) is it ExeMemFn, one word holding the `ptr` half of the
// Itanium representation: for a non-virtual member that is the function's
// plain code address, the value the exe stores; `adj` is always 0 for a
// pointer to a member of the class itself without bases, and ExeMemFn
// refuses any other value (it aborts rather than drop an adjustment). The
// engine's code is unchanged on every build: `m_pfn = &C::F;` and
// `(this->*m_pfn)(args)` work on both representations (operator->* below).
// A null member-function pointer is {0, 0}, so a null field round-trips as
// 0 and comparing against nullptr keeps working.
#pragma once

#include <cstddef>
#include <cstdlib>
#include <cstring>
#include <utility>

#if !defined(_MSC_VER) && (defined(__i386__) || (defined(__SIZEOF_POINTER__) && __SIZEOF_POINTER__ == 4))
#define IWD2R_EXE_PMF_ONE_WORD 1
#else
#define IWD2R_EXE_PMF_ONE_WORD 0
#endif

#if IWD2R_EXE_PMF_ONE_WORD

template <class Pmf>
class ExeMemFn;

template <class C, class R, class... A>
class ExeMemFn<R (C::*)(A...)> {
public:
    typedef R (C::*Pmf)(A...);

    // Trivial, as the raw field was: the owners' constructors assign it.
    ExeMemFn() = default;
    ExeMemFn(std::nullptr_t)
        : m_ptr(0)
    {
    }
    ExeMemFn(Pmf pmf)
        : m_ptr(Encode(pmf))
    {
    }
    ExeMemFn& operator=(Pmf pmf)
    {
        m_ptr = Encode(pmf);
        return *this;
    }
    ExeMemFn& operator=(std::nullptr_t)
    {
        m_ptr = 0;
        return *this;
    }

    Pmf Get() const
    {
        Rep rep = { m_ptr, 0 };
        Pmf pmf;
        std::memcpy(&pmf, &rep, sizeof(pmf));
        return pmf;
    }
    explicit operator bool() const { return m_ptr != 0; }
    friend bool operator==(const ExeMemFn& a, const ExeMemFn& b) { return a.m_ptr == b.m_ptr; }
    friend bool operator!=(const ExeMemFn& a, const ExeMemFn& b) { return a.m_ptr != b.m_ptr; }
    friend bool operator==(const ExeMemFn& a, std::nullptr_t) { return a.m_ptr == 0; }
    friend bool operator!=(const ExeMemFn& a, std::nullptr_t) { return a.m_ptr != 0; }

    // `(obj->*field)(args)`: binds the object, then the call goes through
    // the rebuilt member-function pointer (no cast of a function type).
    class Bound {
    public:
        Bound(C* self, Pmf pmf)
            : m_self(self)
            , m_pmf(pmf)
        {
        }
        R operator()(A... args) const { return (m_self->*m_pmf)(std::forward<A>(args)...); }

    private:
        C* m_self;
        Pmf m_pmf;
    };
    friend Bound operator->*(C* self, const ExeMemFn& f) { return Bound(self, f.Get()); }

private:
    // The Itanium C++ ABI's member-function pointer: {ptr, adj}.
    struct Rep {
        std::ptrdiff_t ptr;
        std::ptrdiff_t adj;
    };
    static_assert(sizeof(Pmf) == sizeof(Rep), "Itanium member-function pointer is two words");

    static std::ptrdiff_t Encode(Pmf pmf)
    {
        Rep rep;
        std::memcpy(&rep, &pmf, sizeof(rep));
        if (rep.adj != 0)
            std::abort(); // a this-adjustment would be lost in one word
        return rep.ptr;
    }

    std::ptrdiff_t m_ptr;
};

template <class Pmf>
struct ExePmf {
    typedef ExeMemFn<Pmf> type;
    static_assert(sizeof(type) == 4, "exe member-function pointer is one dword");
};

#else

template <class Pmf>
struct ExePmf {
    typedef Pmf type;
};

#endif

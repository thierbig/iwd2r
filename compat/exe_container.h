// std::set / std::map / std::list members with the width the 32-bit layout
// pins assume.
//
// The engine keeps STL containers where the exe has its VC++ STL ones, and
// pins the 32-bit layout around MSVC's STL: {_Myhead, _Mysize} = 8 bytes for
// set, map and list on x86, with explicit pads up to the exe's own slot
// where the VC++ 7 container was wider (CProjectileArea field_4CC/field_656,
// CMessageGroup m_anAllocator). libstdc++ on i686 makes set/map 24 bytes and
// list 12, which moves every later member (CProjectileArea m_bTravels at
// 0x4F0 instead of 0x4E0, sizeof 0x67E instead of 0x65E).
//
// ExeSet<K>, ExeMap<K, V> and ExeList<T> are exactly std::set<K>,
// std::map<K, V> and std::list<T> on every build whose container already has
// that width or whose layout is not pinned (MSVC x86 and x64, every 64-bit
// build): those builds compile what they compiled before. On a 32-bit
// non-MSVC build they are ExeBoxed<std::...>: two words, {pointer to the
// owned standard container, its element count} -- MSVC's shape, a head
// pointer then the size -- forwarding the container interface the engine
// uses, so engine code reads the same on both. The count is refreshed after
// every call that can change it; the container is only reachable mutably
// through the wrapper's own members (the implicit conversion is to a const
// reference), so the count cannot go stale. Neither representation matches
// the exe's VC++ 7 node internals: a raw-offset reader of the container's
// contents needs translation on every build.
#pragma once

#include <cstddef>
#include <list>
#include <map>
#include <set>
#include <utility>

#if !defined(_MSC_VER) && (defined(__i386__) || (defined(__SIZEOF_POINTER__) && __SIZEOF_POINTER__ == 4))
#define IWD2R_EXE_CONTAINER_BOXED 1
#else
#define IWD2R_EXE_CONTAINER_BOXED 0
#endif

#if IWD2R_EXE_CONTAINER_BOXED

template <class C>
class ExeBoxed {
public:
    typedef C container_type;
    typedef typename C::value_type value_type;
    typedef typename C::size_type size_type;
    typedef typename C::reference reference;
    typedef typename C::const_reference const_reference;
    typedef typename C::iterator iterator;
    typedef typename C::const_iterator const_iterator;

    ExeBoxed()
        : m_p(new C)
        , m_size(0)
    {
    }
    ExeBoxed(const C& c)
        : m_p(new C(c))
        , m_size(m_p->size())
    {
    }
    ExeBoxed(const ExeBoxed& other)
        : m_p(new C(*other.m_p))
        , m_size(m_p->size())
    {
    }
    ExeBoxed& operator=(const ExeBoxed& other)
    {
        if (this != &other) {
            *m_p = *other.m_p;
            m_size = m_p->size();
        }
        return *this;
    }
    ExeBoxed& operator=(const C& c)
    {
        if (m_p != &c) {
            *m_p = c;
            m_size = m_p->size();
        }
        return *this;
    }
    ~ExeBoxed() { delete m_p; }

    operator const C&() const { return *m_p; }
    friend bool operator==(const ExeBoxed& a, const ExeBoxed& b) { return *a.m_p == *b.m_p; }
    friend bool operator==(const ExeBoxed& a, const C& b) { return *a.m_p == b; }
    friend bool operator==(const C& a, const ExeBoxed& b) { return a == *b.m_p; }
    friend bool operator!=(const ExeBoxed& a, const ExeBoxed& b) { return !(a == b); }
    friend bool operator!=(const ExeBoxed& a, const C& b) { return !(a == b); }
    friend bool operator!=(const C& a, const ExeBoxed& b) { return !(a == b); }

    iterator begin() { return m_p->begin(); }
    iterator end() { return m_p->end(); }
    const_iterator begin() const { return m_p->begin(); }
    const_iterator end() const { return m_p->end(); }
    const_iterator cbegin() const { return m_p->cbegin(); }
    const_iterator cend() const { return m_p->cend(); }
    size_type size() const { return m_p->size(); }
    bool empty() const { return m_p->empty(); }

    template <class... X>
    decltype(auto) find(X&&... x) { return m_p->find(std::forward<X>(x)...); }
    template <class... X>
    decltype(auto) find(X&&... x) const { return static_cast<const C&>(*m_p).find(std::forward<X>(x)...); }
    template <class... X>
    decltype(auto) count(X&&... x) const { return m_p->count(std::forward<X>(x)...); }
    decltype(auto) front() { return m_p->front(); }
    decltype(auto) back() { return m_p->back(); }
    decltype(auto) front() const { return static_cast<const C&>(*m_p).front(); }
    decltype(auto) back() const { return static_cast<const C&>(*m_p).back(); }

    // The calls that can change the count: each refreshes m_size on return.
    template <class X>
    decltype(auto) operator[](X&& key)
    {
        Resync r(*this);
        return (*m_p)[std::forward<X>(key)];
    }
    template <class... X>
    decltype(auto) insert(X&&... x)
    {
        Resync r(*this);
        return m_p->insert(std::forward<X>(x)...);
    }
    template <class... X>
    decltype(auto) emplace(X&&... x)
    {
        Resync r(*this);
        return m_p->emplace(std::forward<X>(x)...);
    }
    template <class... X>
    decltype(auto) erase(X&&... x)
    {
        Resync r(*this);
        return m_p->erase(std::forward<X>(x)...);
    }
    template <class... X>
    decltype(auto) push_back(X&&... x)
    {
        Resync r(*this);
        return m_p->push_back(std::forward<X>(x)...);
    }
    template <class... X>
    decltype(auto) push_front(X&&... x)
    {
        Resync r(*this);
        return m_p->push_front(std::forward<X>(x)...);
    }
    template <class... X>
    decltype(auto) remove(X&&... x)
    {
        Resync r(*this);
        return m_p->remove(std::forward<X>(x)...);
    }
    void pop_front()
    {
        m_p->pop_front();
        m_size = m_p->size();
    }
    void pop_back()
    {
        m_p->pop_back();
        m_size = m_p->size();
    }
    void clear()
    {
        m_p->clear();
        m_size = 0;
    }

private:
    struct Resync {
        explicit Resync(ExeBoxed& box)
            : m_box(box)
        {
        }
        ~Resync() { m_box.m_size = m_box.m_p->size(); }
        ExeBoxed& m_box;
    };

    C* m_p; // MSVC's _Myhead slot
    std::size_t m_size; // MSVC's _Mysize slot
};

template <class C>
struct ExeContainer {
    typedef ExeBoxed<C> type;
    static_assert(sizeof(type) == 8, "32-bit set/map/list is {head, size} = 8 bytes as MSVC's");
};

#else

template <class C>
struct ExeContainer {
    typedef C type;
};

#endif

template <class K, class Cmp = std::less<K>>
using ExeSet = typename ExeContainer<std::set<K, Cmp>>::type;
template <class K, class V, class Cmp = std::less<K>>
using ExeMap = typename ExeContainer<std::map<K, V, Cmp>>::type;
template <class T>
using ExeList = typename ExeContainer<std::list<T>>::type;

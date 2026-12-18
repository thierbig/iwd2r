#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "compat/mfc_array.h"
#include "compat/mfc_map.h"

#include <set>
#include <type_traits>
#include <utility>

namespace {

struct Rect {
    int l;
};

}

TEST_CASE("array SetAtGrow Add and upper bound", "[array]")
{
    CArray<int, int> a;
    REQUIRE(a.GetSize() == 0);
    REQUIRE(a.GetUpperBound() == -1);
    REQUIRE(a.GetData() == nullptr);
    a.SetAtGrow(5, 7);
    REQUIRE(a.GetSize() == 6);
    REQUIRE(a.GetCount() == 6);
    REQUIRE(a[5] == 7);
    REQUIRE(a[0] == 0);
    REQUIRE(a.GetUpperBound() == a.GetSize() - 1);

    CArray<int, int> b;
    REQUIRE(b.Add(10) == 0);
    REQUIRE(b.Add(20) == 1);
    REQUIRE(b.GetAt(1) == 20);
    b.SetAt(0, 11);
    b.ElementAt(1) = 21;
    REQUIRE(b[0] == 11);
    REQUIRE(b[1] == 21);
    REQUIRE(b.GetData()[1] == 21);
    const CArray<int, int>& cb = b;
    REQUIRE(cb[1] == 21);
}

TEST_CASE("array SetSize InsertAt RemoveAt", "[array]")
{
    CArray<int, int> a;
    a.SetSize(3, 10);
    REQUIRE(a.GetSize() == 3);
    REQUIRE(a[2] == 0);
    a[0] = 1;
    a[1] = 2;
    a[2] = 3;
    a.InsertAt(0, 9);
    REQUIRE(a.GetSize() == 4);
    REQUIRE(a[0] == 9);
    REQUIRE(a[1] == 1);
    REQUIRE(a[3] == 3);
    a.InsertAt(1, 5, 2);
    REQUIRE(a.GetSize() == 6);
    REQUIRE(a[1] == 5);
    REQUIRE(a[2] == 5);
    REQUIRE(a[3] == 1);
    a.RemoveAt(0, 2);
    REQUIRE(a.GetSize() == 4);
    REQUIRE(a[0] == 5);
    a.RemoveAt(0);
    REQUIRE(a.GetSize() == 3);
    a.InsertAt(5, 8);
    REQUIRE(a.GetSize() == 6);
    REQUIRE(a[3] == 0);
    REQUIRE(a[5] == 8);
    a.SetSize(2);
    REQUIRE(a.GetSize() == 2);
    a.FreeExtra();
    a.RemoveAll();
    REQUIRE(a.GetSize() == 0);
}

TEST_CASE("array Append and Copy", "[array]")
{
    CArray<int, int> a, b;
    a.Add(1);
    a.Add(2);
    b.Add(3);
    REQUIRE(b.Append(a) == 1);
    REQUIRE(b.GetSize() == 3);
    REQUIRE(b[2] == 2);
    b.Copy(a);
    REQUIRE(b.GetSize() == 2);
    REQUIRE(b[0] == 1);
}

TEST_CASE("array engine instantiations", "[array]")
{
    int x = 1, y = 2;
    CTypedPtrArray<CPtrArray, int*> p;
    REQUIRE(p.Add(&x) == 0);
    p.Add(&y);
    static_assert(std::is_same<decltype(p.GetAt(0)), int*>::value, "GetAt returns int*");
    static_assert(std::is_same<decltype(p[0]), int*&>::value, "operator[] returns int*&");
    static_assert(std::is_same<decltype(p.GetData()), int**>::value, "GetData returns int**");
    REQUIRE(p.GetAt(1) == &y);
    REQUIRE(p[0] == &x);
    p.SetAt(0, &y);
    REQUIRE(*p.ElementAt(0) == 2);
    p.InsertAt(0, &x);
    REQUIRE(p.GetSize() == 3);
    REQUIRE(p[0] == &x);
    p.SetAtGrow(4, &x);
    REQUIRE(p.GetSize() == 5);
    REQUIRE(p[3] == nullptr);
    REQUIRE(p.GetData()[4] == &x);

    Rect r { 4 };
    CArray<Rect*> rs;
    rs.Add(&r);
    REQUIRE(rs[0]->l == 4);

    CDWordArray d;
    d.Add(0xFFFFFFFFu);
    REQUIRE(d[0] == 0xFFFFFFFFu);
}

TEST_CASE("map WordToPtr lookup and removal", "[map]")
{
    CMapWordToPtr m;
    int v = 0;
    void* q = nullptr;
    REQUIRE(m.GetStartPosition() == NULL);
    m.SetAt(3, &v);
    REQUIRE(m.Lookup(3, q) == TRUE);
    REQUIRE(q == &v);
    q = nullptr;
    REQUIRE(m.Lookup(4, q) == FALSE);
    REQUIRE(q == nullptr);
    REQUIRE(m.GetCount() == 1);
    m.SetAt(3, nullptr);
    REQUIRE(m.GetCount() == 1);
    REQUIRE(m[9] == nullptr);
    REQUIRE(m.GetCount() == 2);
    m[9] = &v;
    REQUIRE(m.Lookup(9, q));
    REQUIRE(q == &v);
    REQUIRE(m.RemoveKey(3) == TRUE);
    REQUIRE(m.RemoveKey(3) == FALSE);
    REQUIRE(m.Lookup(3, q) == FALSE);
    m.RemoveAll();
    REQUIRE(m.GetCount() == 0);
    REQUIRE(m.GetStartPosition() == NULL);
}

TEST_CASE("map iteration visits every pair once in insertion order", "[map]")
{
    CMapWordToPtr m;
    int vals[4];
    const WORD keys[4] = { 40, 7, 1000, 2 };
    for (int i = 0; i < 4; ++i)
        m.SetAt(keys[i], &vals[i]);
    int n = 0;
    for (POSITION pos = m.GetStartPosition(); pos != NULL;) {
        WORD k = 0;
        void* v = nullptr;
        m.GetNextAssoc(pos, k, v);
        REQUIRE(k == keys[n]);
        REQUIRE(v == &vals[n]);
        ++n;
    }
    REQUIRE(n == 4);

    CMapStringToString s;
    s.SetAt("a", "1");
    s.SetAt("b", "2");
    s.SetAt("c", "3");
    s.RemoveKey("b");
    std::set<std::string> seen;
    POSITION pos = s.GetStartPosition();
    while (pos != NULL) {
        CString k, v;
        s.GetNextAssoc(pos, k, v);
        seen.insert(std::string(k) + "=" + std::string(v));
    }
    REQUIRE(seen == std::set<std::string> { "a=1", "c=3" });
}

TEST_CASE("map StringToString is case sensitive", "[map]")
{
    CMapStringToString m;
    m.SetAt("A", "upper");
    m.SetAt("a", "lower");
    REQUIRE(m.GetCount() == 2);
    CString out;
    REQUIRE(m.Lookup("A", out));
    REQUIRE(out == "upper");
    REQUIRE(m.Lookup("a", out));
    REQUIRE(out == "lower");
    REQUIRE_FALSE(m.Lookup("b", out));
    m["c"] = "x";
    REQUIRE(m.GetCount() == 3);
    REQUIRE(m["c"] == "x");
    REQUIRE(m.RemoveKey("A"));
    REQUIRE_FALSE(m.Lookup("A", out));
    REQUIRE(m.GetCount() == 2);
}

TEST_CASE("map removing the returned key during iteration", "[map]")
{
    for (int count = 1; count <= 3; ++count) {
        CMapWordToPtr m;
        for (int i = 1; i <= count; ++i)
            m.SetAt(static_cast<WORD>(i), nullptr);
        int visited = 0;
        for (POSITION pos = m.GetStartPosition(); pos != NULL;) {
            WORD k = 0;
            void* v = nullptr;
            m.GetNextAssoc(pos, k, v);
            ++visited;
            REQUIRE(k == visited);
            REQUIRE(m.RemoveKey(k));
        }
        REQUIRE(visited == count);
        REQUIRE(m.GetCount() == 0);
    }
}

TEST_CASE("map removing the last element then continuing iteration", "[map]")
{
    CMapWordToPtr m;
    m.SetAt(1, nullptr);
    m.SetAt(2, nullptr);
    m.SetAt(3, nullptr);
    POSITION pos = m.GetStartPosition();
    WORD k = 0;
    void* v = nullptr;
    m.GetNextAssoc(pos, k, v);
    REQUIRE(k == 1);
    m.GetNextAssoc(pos, k, v);
    REQUIRE(k == 2);
    REQUIRE(pos != NULL);
    m.RemoveKey(3);
    m.RemoveKey(2);
    m.SetAt(4, nullptr);
    m.GetNextAssoc(pos, k, v);
    REQUIRE(k == 4);
    REQUIRE(pos == NULL);
}

TEST_CASE("array classes have virtual destructors like MFC", "[array]")
{
    STATIC_REQUIRE(std::has_virtual_destructor<CPtrArray>::value);
    STATIC_REQUIRE(std::is_base_of<CObject, CPtrArray>::value);
}

TEST_CASE("map CTypedPtrMap stores typed pointers", "[map]")
{
    int a = 1, b = 2;
    CTypedPtrMap<CMapWordToPtr, USHORT, int*> map;
    map[7] = &a;
    map.SetAt(3, &b);
    CHECK(map.GetCount() == 2);
    int* out = nullptr;
    REQUIRE(map.Lookup(7, out));
    CHECK(out == &a);
    CHECK_FALSE(map.Lookup(9, out));
    CHECK(out == &a);

    std::set<std::pair<USHORT, int*>> seen;
    POSITION pos = map.GetStartPosition();
    while (pos != NULL) {
        USHORT key;
        int* value;
        map.GetNextAssoc(pos, key, value);
        seen.insert({ key, value });
    }
    CHECK(seen == std::set<std::pair<USHORT, int*>> { { 7, &a }, { 3, &b } });
    CHECK(map.RemoveKey(7));
    CHECK_FALSE(map.Lookup(7, out));
}

TEST_CASE("cstringarray adds and indexes strings", "[array]")
{
    CStringArray a;
    CHECK(a.Add("one") == 0);
    CHECK(a.Add(CString("two")) == 1);
    CHECK(a.GetCount() == 2);
    CHECK(a[0] == "one");
    CHECK(a.GetAt(1) == "two");
    a.RemoveAll();
    CHECK(a.GetSize() == 0);
}

namespace {

// Element that counts its constructions and destructions, and checks that
// every slot it is destroyed in or assigned to was constructed.
struct Counted {
    static int constructs;
    static int destructs;
    static constexpr unsigned kAlive = 0xA11CEu;
    unsigned magic;
    int value;

    Counted()
        : magic(kAlive)
        , value(0)
    {
        ++constructs;
    }
    Counted(int v)
        : magic(kAlive)
        , value(v)
    {
        ++constructs;
    }
    Counted(const Counted& o)
        : magic(kAlive)
        , value(o.value)
    {
        REQUIRE(o.magic == kAlive);
        ++constructs;
    }
    Counted& operator=(const Counted& o)
    {
        REQUIRE(magic == kAlive);
        REQUIRE(o.magic == kAlive);
        value = o.value;
        return *this;
    }
    ~Counted()
    {
        REQUIRE(magic == kAlive);
        magic = 0;
        ++destructs;
    }
};
int Counted::constructs = 0;
int Counted::destructs = 0;

int Live() { return Counted::constructs - Counted::destructs; }

// Exposes the MFC members for the grow-sequence checks.
template <class T, class A = const T&>
struct Probe : CArray<T, A> {
    int MaxSize() const { return this->m_nMaxSize; }
    int GrowBy() const { return this->m_nGrowBy; }
};

}

TEST_CASE("array element lifetime: each live slot built and ended once", "[array]")
{
    Counted::constructs = Counted::destructs = 0;
    {
        Probe<Counted> a;
        for (int i = 0; i < 50; ++i) {
            a.Add(Counted(i));
            REQUIRE(Live() == a.GetSize());
        }
        a.SetSize(10);
        REQUIRE(Live() == 10);
        a.SetSize(40);
        REQUIRE(Live() == 40);
        REQUIRE(a[9].value == 9);
        REQUIRE(a[39].value == 0);
        a.InsertAt(3, Counted(-1), 5);
        REQUIRE(Live() == 45);
        REQUIRE(a[2].value == 2);
        REQUIRE(a[7].value == -1);
        REQUIRE(a[8].value == 3);
        a.InsertAt(60, Counted(7));
        REQUIRE(Live() == 61);
        REQUIRE(a[60].value == 7);
        a.RemoveAt(0, 8);
        REQUIRE(Live() == 53);
        REQUIRE(a[0].value == 3);
        a.SetAtGrow(70, Counted(70));
        REQUIRE(Live() == 71);
        a.FreeExtra();
        REQUIRE(a.MaxSize() == 71);
        REQUIRE(Live() == 71);

        // Self-referencing arguments across a reallocation / shift.
        a.FreeExtra();
        a.Add(a[0]);
        REQUIRE(a[71].value == 3);
        a.InsertAt(0, a[1]);
        REQUIRE(a[0].value == 4);
        REQUIRE(a[1].value == 3);
        a.FreeExtra();
        a.SetAtGrow(a.GetSize(), a[0]);
        REQUIRE(a[a.GetUpperBound()].value == 4);
        REQUIRE(Live() == a.GetSize());

        const int n = a.GetSize();
        a.Append(a);
        REQUIRE(a.GetSize() == 2 * n);
        REQUIRE(a[n].value == a[0].value);
        REQUIRE(a[2 * n - 1].value == a[n - 1].value);
        REQUIRE(Live() == 2 * n);

        Probe<Counted> b;
        b.Add(Counted(1));
        b.Copy(a);
        REQUIRE(Live() == 4 * n);
        b.Copy(b);
        b.Append(b);
        REQUIRE(Live() == 6 * n);
        b.SetSize(0);
        REQUIRE(Live() == 2 * n);
        b.FreeExtra();
        b.Add(Counted(5));
        b.RemoveAt(0);
        b.FreeExtra();
        REQUIRE(b.MaxSize() == 0);
        REQUIRE(b.GetData() == nullptr);
        a.RemoveAll();
        REQUIRE(Live() == 0);
        a.Add(Counted(1));
    }
    REQUIRE(Live() == 0);
    REQUIRE(Counted::constructs > 0);
}

TEST_CASE("array CStringArray lifetime under grow and shift", "[array]")
{
    CStringArray a;
    for (int i = 0; i < 20; ++i)
        a.Add(CString("s"));
    a.InsertAt(0, a[5], 3);
    a.Add(a[0]);
    a.RemoveAt(1, 10);
    a.Append(a);
    a.FreeExtra();
    a.SetSize(3);
    CHECK(a.GetSize() == 3);
    CHECK(a[0] == "s");
    a.RemoveAll();
}

TEST_CASE("array grow sequence matches MFC arrcore SetSize", "[array]")
{
    // First allocation exact; then grow = clamp(m_nSize / 8, 4, 1024) when
    // m_nGrowBy == 0, newMax = max(newSize, m_nMaxSize + grow)
    // (exe CArray<CRect>::SetSize 0x6a0af3 exact first block, 0x6a0b43..
    // 0x6a0b78 heuristic).
    Probe<int, int> a;
    const int expected[] = { 1, 5, 9, 13, 17, 21, 25, 29, 33, 37, 41, 46, 51,
        57, 64, 72, 81 };
    std::size_t next = 0;
    int last = 0;
    for (int i = 0; i < 81; ++i) {
        a.Add(i);
        if (a.MaxSize() != last) {
            REQUIRE(next < sizeof(expected) / sizeof(expected[0]));
            CHECK(a.MaxSize() == expected[next]);
            ++next;
            last = a.MaxSize();
        }
    }
    CHECK(next == sizeof(expected) / sizeof(expected[0]));

    // Growth past the granularity takes newSize ("no slush").
    a.SetSize(500);
    CHECK(a.MaxSize() == 500);
    // Heuristic caps at 1024.
    a.SetSize(9000);
    a.SetSize(9001);
    CHECK(a.MaxSize() == 9000 + 1024);
    // Shrinking keeps the block; FreeExtra trims it.
    a.SetSize(3);
    CHECK(a.MaxSize() == 10024);
    a.FreeExtra();
    CHECK(a.MaxSize() == 3);

    // Explicit growBy overrides the heuristic; -1 keeps it.
    Probe<int, int> b;
    b.SetSize(3, 10);
    CHECK(b.MaxSize() == 3);
    CHECK(b.GrowBy() == 10);
    b.SetSize(4);
    CHECK(b.MaxSize() == 13);
    b.SetSize(14, -1);
    CHECK(b.MaxSize() == 23);
    CHECK(b.GrowBy() == 10);
    b.SetSize(0);
    CHECK(b.MaxSize() == 0);
    CHECK(b.GetData() == nullptr);
}

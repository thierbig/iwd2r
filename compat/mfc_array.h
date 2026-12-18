// MFC CArray, CPtrArray, CDWordArray, CObArray, CStringArray and CTypedPtrArray.
//
// Memory layout matches the exe's MFC CArray exactly: {vptr, m_pData,
// m_nSize, m_nMaxSize, m_nGrowBy} = 0x14 bytes (CObArray ctor 0x7fbef7 vptr
// 0x860554, CDWordArray ctor 0x7fbbff vptr 0x85fd1c; CSM ctor anchors
// m_aChannels +0x54 -> +0x68 and m_aMusicSlots +0x100 -> +0x114). The
// CGameTrigger ctor 0x4CCAB0 stores its field_630 CArray<CRect*> members
// inline at +0x630..+0x643 and reads m_nSize/m_nMaxSize back as ints.
//
// Storage is a raw ::operator new block of exactly count*sizeof(TYPE) bytes
// (the exe CArray<CRect*> buffer allocation at 0x4cccda is element-count
// sized; VC6 array-new cookie overhead is avoided deliberately). Slots are
// constructed and destructed the way MFC's ConstructElements/
// DestructElements do, so growth semantics follow MFC arrcore.cpp: the first
// allocation is exact (m_nMaxSize = m_nSize = nNewSize), later growth uses
// the size/8 clamp 4..1024 heuristic unless SetSize was given an explicit
// growBy.
#pragma once

#include "compat/mfc_list.h"
#include "compat/mfc_string.h"
#include "compat/win_types.h"

#include <cassert>
#include <cstddef>
#include <cstdint>
#include <new>

// Derives from CObject, as in MFC, so the destructor is virtual and engine
// arrays may declare theirs override.
template <class TYPE, class ARG_TYPE = const TYPE&>
class CArray : public CObject {
public:
    CArray()
    {
        static_assert(sizeof(void*) != 4 || sizeof(CArray) == 0x14,
            "32-bit CArray must match the exe MFC layout "
            "{vptr, m_pData, m_nSize, m_nMaxSize, m_nGrowBy}");
    }
    ~CArray() { RemoveAll(); }

    // MFC's CObject makes its copy constructor and assignment private, so
    // an MFC CArray is never copied; ours owns a raw block, and a shallow
    // copy would free it twice.
    CArray(const CArray&) = delete;
    CArray& operator=(const CArray&) = delete;

    int GetSize() const { return m_nSize; }
    int GetCount() const { return m_nSize; }
    int GetUpperBound() const { return m_nSize - 1; }

    void SetSize(int newSize, int growBy = -1)
    {
        assert(newSize >= 0);
        if (growBy >= 0)
            m_nGrowBy = growBy;
        if (newSize == 0) {
            RemoveAll();
            return;
        }
        if (m_pData == nullptr) {
            // MFC: first allocation is exact, no growth heuristic.
            m_pData = AllocN(newSize);
            ConstructN(m_pData, 0, newSize);
            m_nSize = m_nMaxSize = newSize;
            return;
        }
        if (newSize <= m_nMaxSize) {
            if (newSize > m_nSize)
                ConstructN(m_pData, m_nSize, newSize - m_nSize);
            else if (newSize < m_nSize)
                DestroyN(m_pData, newSize, m_nSize - newSize);
            m_nSize = newSize;
            return;
        }
        int grow = m_nGrowBy;
        if (grow <= 0) {
            grow = m_nSize / 8;
            grow = grow < 4 ? 4 : (grow > 1024 ? 1024 : grow);
        }
        int newMax = newSize < m_nMaxSize + grow ? m_nMaxSize + grow : newSize;
        Relocate(newMax);
        ConstructN(m_pData, m_nSize, newSize - m_nSize);
        m_nSize = newSize;
    }
    void FreeExtra()
    {
        if (m_nSize == m_nMaxSize)
            return;
        if (m_nSize == 0) {
            RemoveAll();
            return;
        }
        Relocate(m_nSize);
    }
    void RemoveAll()
    {
        if (m_pData != nullptr) {
            DestroyN(m_pData, 0, m_nSize);
            ::operator delete(m_pData);
            m_pData = nullptr;
        }
        m_nSize = m_nMaxSize = 0;
    }

    TYPE GetAt(int index) const
    {
        assert(index >= 0 && index < m_nSize);
        return m_pData[index];
    }
    void SetAt(int index, ARG_TYPE value)
    {
        assert(index >= 0 && index < m_nSize);
        m_pData[index] = value;
    }
    TYPE& ElementAt(int index)
    {
        assert(index >= 0 && index < m_nSize);
        return m_pData[index];
    }
    const TYPE& ElementAt(int index) const
    {
        assert(index >= 0 && index < m_nSize);
        return m_pData[index];
    }

    TYPE* GetData() { return m_pData; }
    const TYPE* GetData() const { return m_pData; }

    void SetAtGrow(int index, ARG_TYPE value)
    {
        assert(index >= 0);
        if (index >= m_nSize) {
            if (index >= m_nMaxSize && InStorage(&value)) {
                // value is one of our own slots and SetSize is about to
                // free the block it lives in: keep a copy across the move
                // (MFC reads the freed slot here; ours must not).
                TYPE keep(value);
                SetSize(index + 1, -1);
                m_pData[index] = keep;
                return;
            }
            SetSize(index + 1, -1);
        }
        m_pData[index] = value;
    }
    int Add(ARG_TYPE value)
    {
        int index = m_nSize;
        SetAtGrow(index, value);
        return index;
    }
    int Append(const CArray& src)
    {
        // Captured before SetSize: when src is *this, SetSize changes
        // src.m_nSize too.
        const int index = m_nSize;
        const int count = src.m_nSize;
        if (count == 0)
            return index;
        if (this == &src) {
            // Copy the source range first so that appending an array to
            // itself is safe across the reallocation.
            TYPE* copy = AllocN(count);
            for (int i = 0; i < count; ++i)
                new (static_cast<void*>(copy + i)) TYPE(m_pData[i]);
            SetSize(index + count, -1);
            for (int i = 0; i < count; ++i)
                m_pData[index + i] = copy[i];
            DestroyN(copy, 0, count);
            ::operator delete(copy);
        } else {
            SetSize(index + count, -1);
            for (int i = 0; i < count; ++i)
                m_pData[index + i] = src.m_pData[i];
        }
        return index;
    }
    void Copy(const CArray& src)
    {
        if (this == &src)
            return;
        SetSize(src.m_nSize, -1);
        for (int i = 0; i < src.m_nSize; ++i)
            m_pData[i] = src.m_pData[i];
    }

    TYPE& operator[](int index) { return ElementAt(index); }
    const TYPE& operator[](int index) const { return ElementAt(index); }

    void InsertAt(int index, ARG_TYPE value, int count = 1)
    {
        assert(index >= 0 && count > 0);
        if (InStorage(&value)) {
            // value is one of our own slots: the shift below (and any
            // reallocation) would change or free it before it is stored.
            TYPE keep(value);
            InsertValue(index, keep, count);
            return;
        }
        InsertValue(index, value, count);
    }
    void RemoveAt(int index, int count = 1)
    {
        assert(index >= 0 && count >= 0 && index + count <= m_nSize);
        for (int i = index; i < m_nSize - count; ++i)
            m_pData[i] = m_pData[i + count];
        DestroyN(m_pData, m_nSize - count, count);
        m_nSize -= count;
    }

protected:
    TYPE* m_pData = nullptr;
    int m_nSize = 0;
    int m_nMaxSize = 0;
    int m_nGrowBy = 0;

    // True when p points into the current block (a slot of this array).
    bool InStorage(const void* p) const
    {
        if (m_pData == nullptr)
            return false;
        const std::uintptr_t a = reinterpret_cast<std::uintptr_t>(p);
        const std::uintptr_t lo = reinterpret_cast<std::uintptr_t>(m_pData);
        const std::uintptr_t hi = reinterpret_cast<std::uintptr_t>(m_pData + m_nMaxSize);
        return a >= lo && a < hi;
    }
    template <class V>
    void InsertValue(int index, const V& value, int count)
    {
        if (index >= m_nSize) {
            // MFC release semantics: grow so that index is valid, leaving
            // the gap default-constructed.
            SetSize(index + count, -1);
        } else {
            SetSize(m_nSize + count, -1);
            for (int i = m_nSize - 1; i >= index + count; --i)
                m_pData[i] = m_pData[i - count];
        }
        for (int i = 0; i < count; ++i)
            m_pData[index + i] = value;
    }

    // Raw, unconstructed block of count slots. Only [0, m_nSize) of
    // m_pData is ever constructed: the spare capacity up to m_nMaxSize
    // stays raw (as in MFC), so SetSize constructs a slot exactly once
    // when it becomes live and DestroyN ends it when it leaves.
    static TYPE* AllocN(int count)
    {
        return static_cast<TYPE*>(::operator new(
            sizeof(TYPE) * static_cast<size_t>(count)));
    }
    static void ConstructN(TYPE* p, int first, int count)
    {
        for (int i = 0; i < count; ++i)
            new (static_cast<void*>(p + first + i)) TYPE();
    }
    static void DestroyN(TYPE* p, int first, int count)
    {
        for (int i = 0; i < count; ++i)
            p[first + i].~TYPE();
    }
    // Frees the current block, moving the live range into a new one of
    // exactly newMax slots (arrcore.cpp's realloc path).
    void Relocate(int newMax)
    {
        TYPE* pNew = AllocN(newMax);
        for (int i = 0; i < m_nSize; ++i)
            new (static_cast<void*>(pNew + i)) TYPE(m_pData[i]);
        DestroyN(m_pData, 0, m_nSize);
        ::operator delete(m_pData);
        m_pData = pNew;
        m_nMaxSize = newMax;
    }
};

class CPtrArray : public CArray<void*, void*> { };

class CDWordArray : public CArray<DWORD, DWORD> {
public:
    // Out of line (mfc_array.cpp), as MFC's array_d.cpp keeps it: the exe
    // calls CDWordArray::SetAtGrow at 0x7FB967 (SetSize(nIndex + 1, -1)
    // via 0x7FBC5F when nIndex >= m_nSize, then m_pData[nIndex] = value);
    // Add is the inline SetAtGrow(m_nSize, value).
    void SetAtGrow(int index, DWORD value);
    int Add(DWORD value)
    {
        int index = m_nSize;
        SetAtGrow(index, value);
        return index;
    }
};

class CObArray : public CArray<CObject*, CObject*> { };

class CStringArray : public CArray<CString, const CString&> {
public:
    // Out of line (mfc_array.cpp): the vanilla binary calls MFC's real
    // CStringArray::SetAtGrow (exe 0x7FBB6A: SetSize(nIndex + 1, -1) via
    // 0x7FBA21 when nIndex >= m_nSize, then CString::operator= 0x7FCD07
    // on the slot) instead of inlining the grow/assign into every caller;
    // Add is afxcoll.inl's inline SetAtGrow(m_nSize, newElement).
    // Declaring these hides the base's inline forms.
    void SetAtGrow(int index, const CString& value);
    int Add(const CString& value)
    {
        int index = m_nSize;
        SetAtGrow(index, value);
        return index;
    }
};

template <class BASE_CLASS, class TYPE>
class CTypedPtrArray : public BASE_CLASS {
    static_assert(sizeof(TYPE) == sizeof(void*), "CTypedPtrArray requires pointer-sized TYPE");

public:
    TYPE GetAt(int index) const { return reinterpret_cast<TYPE>(BASE_CLASS::GetAt(index)); }
    TYPE& ElementAt(int index) { return reinterpret_cast<TYPE&>(BASE_CLASS::ElementAt(index)); }
    const TYPE& ElementAt(int index) const { return reinterpret_cast<const TYPE&>(BASE_CLASS::ElementAt(index)); }
    void SetAt(int index, TYPE value) { BASE_CLASS::SetAt(index, reinterpret_cast<void*>(value)); }
    void SetAtGrow(int index, TYPE value) { BASE_CLASS::SetAtGrow(index, reinterpret_cast<void*>(value)); }
    int Add(TYPE value) { return BASE_CLASS::Add(reinterpret_cast<void*>(value)); }
    void InsertAt(int index, TYPE value, int count = 1) { BASE_CLASS::InsertAt(index, reinterpret_cast<void*>(value), count); }
    TYPE* GetData() { return reinterpret_cast<TYPE*>(BASE_CLASS::GetData()); }
    const TYPE* GetData() const { return reinterpret_cast<const TYPE*>(BASE_CLASS::GetData()); }
    TYPE& operator[](int index) { return ElementAt(index); }
    const TYPE& operator[](int index) const { return ElementAt(index); }
};

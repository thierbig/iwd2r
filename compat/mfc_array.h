// MFC CArray, CPtrArray, CDWordArray, CObArray, CStringArray and CTypedPtrArray over std::vector.
#pragma once

#include "compat/mfc_list.h"
#include "compat/mfc_string.h"
#include "compat/win_types.h"

#include <cassert>
#include <cstddef>
#include <vector>

// Derives from CObject, as in MFC, so the destructor is virtual and engine
// arrays may declare theirs override.
template <class TYPE, class ARG_TYPE = const TYPE&>
class CArray : public CObject {
public:
    CArray()
    {
        static_assert(sizeof(void*) != 4 || kLayoutPad == 4,
            "32-bit std::vector must be 0xc bytes to match the exe MFC CArray");
    }

    int GetSize() const { return static_cast<int>(m_data.size()); }
    int GetCount() const { return GetSize(); }
    int GetUpperBound() const { return GetSize() - 1; }

    void SetSize(int newSize, int growBy = -1)
    {
        assert(newSize >= 0);
        if (growBy > 0 && static_cast<size_t>(newSize) > m_data.capacity())
            m_data.reserve(static_cast<size_t>(newSize) + static_cast<size_t>(growBy));
        m_data.resize(static_cast<size_t>(newSize));
    }
    void FreeExtra() { m_data.shrink_to_fit(); }
    void RemoveAll() { m_data.clear(); }

    TYPE GetAt(int index) const
    {
        assert(index >= 0 && index < GetSize());
        return m_data[static_cast<size_t>(index)];
    }
    void SetAt(int index, ARG_TYPE value)
    {
        assert(index >= 0 && index < GetSize());
        m_data[static_cast<size_t>(index)] = value;
    }
    TYPE& ElementAt(int index)
    {
        assert(index >= 0 && index < GetSize());
        return m_data[static_cast<size_t>(index)];
    }
    const TYPE& ElementAt(int index) const
    {
        assert(index >= 0 && index < GetSize());
        return m_data[static_cast<size_t>(index)];
    }

    TYPE* GetData() { return m_data.empty() ? nullptr : m_data.data(); }
    const TYPE* GetData() const { return m_data.empty() ? nullptr : m_data.data(); }

    void SetAtGrow(int index, ARG_TYPE value)
    {
        assert(index >= 0);
        if (index >= GetSize())
            m_data.resize(static_cast<size_t>(index) + 1);
        m_data[static_cast<size_t>(index)] = value;
    }
    int Add(ARG_TYPE value)
    {
        int index = GetSize();
        m_data.push_back(value);
        return index;
    }
    int Append(const CArray& src)
    {
        int index = GetSize();
        // Copy first so that appending an array to itself is safe.
        std::vector<TYPE> copy(src.m_data);
        m_data.insert(m_data.end(), copy.begin(), copy.end());
        return index;
    }
    void Copy(const CArray& src)
    {
        if (this != &src)
            m_data = src.m_data;
    }

    TYPE& operator[](int index) { return ElementAt(index); }
    const TYPE& operator[](int index) const { return ElementAt(index); }

    void InsertAt(int index, ARG_TYPE value, int count = 1)
    {
        assert(index >= 0 && count > 0);
        if (index >= GetSize())
            m_data.resize(static_cast<size_t>(index));
        TYPE copy = value;
        m_data.insert(m_data.begin() + index, static_cast<size_t>(count), copy);
    }
    void RemoveAt(int index, int count = 1)
    {
        assert(index >= 0 && count >= 0 && index + count <= GetSize());
        m_data.erase(m_data.begin() + index, m_data.begin() + index + count);
    }

protected:
    std::vector<TYPE> m_data;
    // Exe MFC CArray is vptr + m_pData/m_nSize/m_nMaxSize/m_nGrowBy = 0x14
    // bytes (CObArray ctor 0x7fbef7 vptr 0x860554, CDWordArray ctor 0x7fbbff
    // vptr 0x85fd1c; CSM ctor anchors m_aChannels +0x54 -> +0x68 and
    // m_aMusicSlots +0x100 -> +0x114). Pad to the same size on 32-bit builds.
    static constexpr int kVecBody = static_cast<int>(sizeof(std::vector<TYPE>));
    static constexpr int kLayoutPad = 0x10 - kVecBody;
    unsigned char m_layoutPad[kLayoutPad > 0 ? kLayoutPad : 1];
};

class CPtrArray : public CArray<void*, void*> { };

class CDWordArray : public CArray<DWORD, DWORD> { };

class CObArray : public CArray<CObject*, CObject*> { };

class CStringArray : public CArray<CString, const CString&> { };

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

// MFC CList, CPtrList, CObList, CStringList and CTypedPtrList. A POSITION is
// the address of a list node, as in MFC, so positions stay valid across
// removals of other elements.
#pragma once

#include "compat/mfc_string.h"
#include "compat/win_types.h"

#include <cassert>

struct __POSITION;
typedef __POSITION* POSITION;

class CRuntimeClass;
class CArchive;

// MFC's release CObject carries three vtable slots before any derived class's
// first own virtual: the exe's CScreenMap vftable (0x85638C) has
// +0x00 the GetRuntimeClass thunk (0x7FC8A4, `mov eax, 0x85F948; ret` --
// CObject's runtime class), +0x04 the scalar deleting dtor (0x6405F0) and
// +0x08 the empty Serialize (0x799E60, `ret 4`), and
// CBaldurEngine::InvalidateCursorRect is the first own virtual at +0x0C.
// The CRes table has the same shape (CRes.h: GetRuntimeClass@0, dtor@4,
// Serialize@8, OnResourceFreed@0xC). With only the dtor here, every
// CObject-derived vtable ran two slots early -- the compiled
// CBaldurEngine::GetManager sat at +0xC4 where the exe calls it through
// +0xCC (0x47BCD1, 0x47BD25). The two added slots are layout-only: nothing
// in the tree calls GetRuntimeClass or Serialize (no IsKindOf, no CArchive),
// and the runtime class the exe returns is CObject's own because no engine
// class carries a DECLARE_DYNAMIC.
class CObject {
public:
    /* 0000 */ virtual CRuntimeClass* GetRuntimeClass() const { return nullptr; }
    /* 0004 */ virtual ~CObject() { }
    /* 0008 */ virtual void Serialize(CArchive& ar) { (void)ar; }
};

// Derives from CObject, as in MFC, so the destructor is virtual and engine
// lists may declare theirs override.
template <class TYPE, class ARG_TYPE = const TYPE&>
class CList : public CObject {
protected:
    struct CNode {
        CNode* pNext;
        CNode* pPrev;
        TYPE data;
        explicit CNode(ARG_TYPE value)
            : pNext(nullptr)
            , pPrev(nullptr)
            , data(value)
        {
        }
    };

    static CNode* Node(POSITION position) { return reinterpret_cast<CNode*>(position); }
    static POSITION Pos(CNode* node) { return reinterpret_cast<POSITION>(node); }

public:
    // The exe ctor stores the block size in m_nBlockSize but never uses it
    // for allocation (0x7fbdcd: mov ecx,[esp+4]; mov [eax+0x18],ecx; ret 4);
    // we store it for layout parity and keep our own allocation scheme.
    CList(int blockSize = 10)
    {
        m_nBlockSize = blockSize;
    }
    CList(const CList&) = delete;
    CList& operator=(const CList&) = delete;
    ~CList() override { RemoveAll(); }

    int GetCount() const { return m_nCount; }
    int GetSize() const { return m_nCount; }
    BOOL IsEmpty() const { return m_nCount == 0; }

    TYPE& GetHead()
    {
        assert(m_pNodeHead != nullptr);
        return m_pNodeHead->data;
    }
    const TYPE& GetHead() const
    {
        assert(m_pNodeHead != nullptr);
        return m_pNodeHead->data;
    }
    TYPE& GetTail()
    {
        assert(m_pNodeTail != nullptr);
        return m_pNodeTail->data;
    }
    const TYPE& GetTail() const
    {
        assert(m_pNodeTail != nullptr);
        return m_pNodeTail->data;
    }

    TYPE RemoveHead()
    {
        assert(m_pNodeHead != nullptr);
        CNode* old = m_pNodeHead;
        TYPE value = old->data;
        m_pNodeHead = old->pNext;
        if (m_pNodeHead != nullptr)
            m_pNodeHead->pPrev = nullptr;
        else
            m_pNodeTail = nullptr;
        delete old;
        --m_nCount;
        return value;
    }
    TYPE RemoveTail()
    {
        assert(m_pNodeTail != nullptr);
        CNode* old = m_pNodeTail;
        TYPE value = old->data;
        m_pNodeTail = old->pPrev;
        if (m_pNodeTail != nullptr)
            m_pNodeTail->pNext = nullptr;
        else
            m_pNodeHead = nullptr;
        delete old;
        --m_nCount;
        return value;
    }

    POSITION AddHead(ARG_TYPE newElement)
    {
        CNode* node = new CNode(newElement);
        node->pNext = m_pNodeHead;
        if (m_pNodeHead != nullptr)
            m_pNodeHead->pPrev = node;
        else
            m_pNodeTail = node;
        m_pNodeHead = node;
        ++m_nCount;
        return Pos(node);
    }
    POSITION AddTail(ARG_TYPE newElement)
    {
        CNode* node = new CNode(newElement);
        node->pPrev = m_pNodeTail;
        if (m_pNodeTail != nullptr)
            m_pNodeTail->pNext = node;
        else
            m_pNodeHead = node;
        m_pNodeTail = node;
        ++m_nCount;
        return Pos(node);
    }
    void AddHead(CList* pNewList)
    {
        assert(pNewList != nullptr);
        POSITION position = pNewList->GetTailPosition();
        while (position != nullptr)
            AddHead(pNewList->GetPrev(position));
    }
    void AddTail(CList* pNewList)
    {
        assert(pNewList != nullptr);
        POSITION position = pNewList->GetHeadPosition();
        while (position != nullptr)
            AddTail(pNewList->GetNext(position));
    }

    void RemoveAll()
    {
        CNode* node = m_pNodeHead;
        while (node != nullptr) {
            CNode* next = node->pNext;
            delete node;
            node = next;
        }
        m_pNodeHead = nullptr;
        m_pNodeTail = nullptr;
        m_nCount = 0;
    }

    POSITION GetHeadPosition() const { return Pos(m_pNodeHead); }
    POSITION GetTailPosition() const { return Pos(m_pNodeTail); }

    TYPE& GetNext(POSITION& rPosition)
    {
        CNode* node = Node(rPosition);
        assert(node != nullptr);
        rPosition = Pos(node->pNext);
        return node->data;
    }
    const TYPE& GetNext(POSITION& rPosition) const
    {
        CNode* node = Node(rPosition);
        assert(node != nullptr);
        rPosition = Pos(node->pNext);
        return node->data;
    }
    TYPE& GetPrev(POSITION& rPosition)
    {
        CNode* node = Node(rPosition);
        assert(node != nullptr);
        rPosition = Pos(node->pPrev);
        return node->data;
    }
    const TYPE& GetPrev(POSITION& rPosition) const
    {
        CNode* node = Node(rPosition);
        assert(node != nullptr);
        rPosition = Pos(node->pPrev);
        return node->data;
    }

    TYPE& GetAt(POSITION position)
    {
        assert(position != nullptr);
        return Node(position)->data;
    }
    const TYPE& GetAt(POSITION position) const
    {
        assert(position != nullptr);
        return Node(position)->data;
    }
    void SetAt(POSITION position, ARG_TYPE newElement)
    {
        assert(position != nullptr);
        Node(position)->data = newElement;
    }

    void RemoveAt(POSITION position)
    {
        CNode* node = Node(position);
        assert(node != nullptr);
        if (node == m_pNodeHead)
            m_pNodeHead = node->pNext;
        else
            node->pPrev->pNext = node->pNext;
        if (node == m_pNodeTail)
            m_pNodeTail = node->pPrev;
        else
            node->pNext->pPrev = node->pPrev;
        delete node;
        --m_nCount;
    }

    POSITION InsertBefore(POSITION position, ARG_TYPE newElement)
    {
        if (position == nullptr)
            return AddHead(newElement);
        CNode* old = Node(position);
        CNode* node = new CNode(newElement);
        node->pPrev = old->pPrev;
        node->pNext = old;
        if (old->pPrev != nullptr)
            old->pPrev->pNext = node;
        else
            m_pNodeHead = node;
        old->pPrev = node;
        ++m_nCount;
        return Pos(node);
    }
    POSITION InsertAfter(POSITION position, ARG_TYPE newElement)
    {
        if (position == nullptr)
            return AddTail(newElement);
        CNode* old = Node(position);
        CNode* node = new CNode(newElement);
        node->pPrev = old;
        node->pNext = old->pNext;
        if (old->pNext != nullptr)
            old->pNext->pPrev = node;
        else
            m_pNodeTail = node;
        old->pNext = node;
        ++m_nCount;
        return Pos(node);
    }

    POSITION Find(ARG_TYPE searchValue, POSITION startAfter = nullptr) const
    {
        CNode* node = Node(startAfter);
        node = (node == nullptr) ? m_pNodeHead : node->pNext;
        for (; node != nullptr; node = node->pNext) {
            if (node->data == searchValue)
                return Pos(node);
        }
        return nullptr;
    }
    POSITION FindIndex(int nIndex) const
    {
        if (nIndex < 0 || nIndex >= m_nCount)
            return nullptr;
        CNode* node = m_pNodeHead;
        while (nIndex-- > 0)
            node = node->pNext;
        return Pos(node);
    }

protected:
    // MFC layout (exe CObList ctor 0x7fbdcd, CPtrList ctor 0x7fb239, CDimm
    // ctor 0x781e60 CObLists at +0xa with 0x1c stride): vptr, head, tail,
    // count, free-node list, block list, block size = 0x1c bytes (MFC afxcoll.h order; m_nCount +0xC, m_nBlockSize +0x18). The two
    // node-allocator members are part of the layout but unused here.
    CNode* m_pNodeHead = nullptr;
    CNode* m_pNodeTail = nullptr;
    int m_nCount = 0;
    CNode* m_pNodeFree = nullptr;
    CNode* m_pBlocks = nullptr;
    int m_nBlockSize = 0;
};

class CPtrList : public CList<void*, void*> {
    friend class ObjectIds; // Read-only test walks of lists in packed engine objects.

public:
    CPtrList(int blockSize = 10)
        : CList<void*, void*>(blockSize)
    {
    }

    // Out of line (mfc_list.cpp): the vanilla binary calls a real
    // CPtrList::AddTail (exe 0x7FBE4E) instead of inlining the node
    // link into every caller.  Declaring these hides the base's inline
    // overloads, so CTypedPtrList's BASE_CLASS::AddTail forwarding
    // resolves here too; the list-merge overload keeps it from being
    // silently converted to the void* element form.
    POSITION AddTail(void* newElement);
    void AddTail(CPtrList* pNewList);
};

class CObList : public CList<CObject*, CObject*> {
public:
    CObList(int blockSize = 10)
        : CList<CObject*, CObject*>(blockSize)
    {
    }
};

// A string literal converts to CString, so AddTail("x") and Find("x") work.
class CStringList : public CList<CString, const CString&> {
public:
    CStringList(int blockSize = 10)
        : CList<CString, const CString&>(blockSize)
    {
    }
};

template <class BASE_CLASS, class TYPE>
class CTypedPtrList : public BASE_CLASS {
public:
    CTypedPtrList(int blockSize = 10)
        : BASE_CLASS(blockSize)
    {
    }

    TYPE& GetHead() { return reinterpret_cast<TYPE&>(BASE_CLASS::GetHead()); }
    TYPE GetHead() const { return static_cast<TYPE>(BASE_CLASS::GetHead()); }
    TYPE& GetTail() { return reinterpret_cast<TYPE&>(BASE_CLASS::GetTail()); }
    TYPE GetTail() const { return static_cast<TYPE>(BASE_CLASS::GetTail()); }
    TYPE RemoveHead() { return static_cast<TYPE>(BASE_CLASS::RemoveHead()); }
    TYPE RemoveTail() { return static_cast<TYPE>(BASE_CLASS::RemoveTail()); }

    TYPE& GetNext(POSITION& rPosition) { return reinterpret_cast<TYPE&>(BASE_CLASS::GetNext(rPosition)); }
    TYPE GetNext(POSITION& rPosition) const { return static_cast<TYPE>(BASE_CLASS::GetNext(rPosition)); }
    TYPE& GetPrev(POSITION& rPosition) { return reinterpret_cast<TYPE&>(BASE_CLASS::GetPrev(rPosition)); }
    TYPE GetPrev(POSITION& rPosition) const { return static_cast<TYPE>(BASE_CLASS::GetPrev(rPosition)); }

    TYPE& GetAt(POSITION position) { return reinterpret_cast<TYPE&>(BASE_CLASS::GetAt(position)); }
    TYPE GetAt(POSITION position) const { return static_cast<TYPE>(BASE_CLASS::GetAt(position)); }
    void SetAt(POSITION position, TYPE newElement) { BASE_CLASS::SetAt(position, newElement); }

    POSITION AddHead(TYPE newElement) { return BASE_CLASS::AddHead(newElement); }
    POSITION AddTail(TYPE newElement) { return BASE_CLASS::AddTail(newElement); }
    void AddHead(CTypedPtrList<BASE_CLASS, TYPE>* pNewList) { BASE_CLASS::AddHead(pNewList); }
    void AddTail(CTypedPtrList<BASE_CLASS, TYPE>* pNewList) { BASE_CLASS::AddTail(pNewList); }

    POSITION InsertBefore(POSITION position, TYPE newElement) { return BASE_CLASS::InsertBefore(position, newElement); }
    POSITION InsertAfter(POSITION position, TYPE newElement) { return BASE_CLASS::InsertAfter(position, newElement); }
    POSITION Find(TYPE searchValue, POSITION startAfter = nullptr) const { return BASE_CLASS::Find(searchValue, startAfter); }
    POSITION FindIndex(int nIndex) const { return BASE_CLASS::FindIndex(nIndex); }

    void RemoveAt(POSITION position) { BASE_CLASS::RemoveAt(position); }
    void RemoveAll() { BASE_CLASS::RemoveAll(); }
    int GetCount() const { return BASE_CLASS::GetCount(); }
    int GetSize() const { return BASE_CLASS::GetSize(); }
    BOOL IsEmpty() const { return BASE_CLASS::IsEmpty(); }
    POSITION GetHeadPosition() const { return BASE_CLASS::GetHeadPosition(); }
    POSITION GetTailPosition() const { return BASE_CLASS::GetTailPosition(); }
};

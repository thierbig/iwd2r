#pragma once

#include "CGameArea.h"
#include "CInfGame.h"

#include <array>

// CGameArea and CInfGame use two-byte packing. Read each head and count
// by value, without forming a CPtrList pointer or reference to the member.
// The nodes themselves are separately allocated. As with POSITION, finish
// a walk before removing any of its remaining nodes.
class ObjectIds {
public:
    bool HasNext() const { return m_node != nullptr; }
    int Count() const { return m_count; }

    LONG NextId()
    {
        void* value = m_node->data;
        m_node = m_node->pNext;
        return static_cast<LONG>(reinterpret_cast<INT_PTR>(value));
    }

    bool Contains(LONG id) const
    {
        for (const auto* node = m_node; node != nullptr; node = node->pNext) {
            if (reinterpret_cast<INT_PTR>(node->data) == id)
                return true;
        }
        return false;
    }

    static ObjectIds Allies(const CInfGame* game)
    {
        return { game->m_allies.m_pNodeHead, game->m_allies.m_nCount };
    }

    static ObjectIds Familiars(const CInfGame* game)
    {
        return { game->m_familiars.m_pNodeHead, game->m_familiars.m_nCount };
    }

    static ObjectIds Front(const CGameArea* area)
    {
        return { area->m_lVertSort.m_pNodeHead, area->m_lVertSort.m_nCount };
    }

    static ObjectIds Back(const CGameArea* area)
    {
        return { area->m_lVertSortBack.m_pNodeHead, area->m_lVertSortBack.m_nCount };
    }

    static ObjectIds FrontAdd(const CGameArea* area)
    {
        return { area->m_lVertSortAdd.m_pNodeHead, area->m_lVertSortAdd.m_nCount };
    }

    static std::array<ObjectIds, 2> Ground(const CGameArea* area)
    {
        return { Front(area), Back(area) };
    }

    static std::array<ObjectIds, 3> Sorted(const CGameArea* area)
    {
        return { Front(area), Back(area), ObjectIds { area->m_lVertSortFlight.m_pNodeHead, area->m_lVertSortFlight.m_nCount } };
    }

    static std::array<ObjectIds, 3> Added(const CGameArea* area)
    {
        return { FrontAdd(area),
            ObjectIds { area->m_lVertSortBackAdd.m_pNodeHead, area->m_lVertSortBackAdd.m_nCount },
            ObjectIds { area->m_lVertSortFlightAdd.m_pNodeHead, area->m_lVertSortFlightAdd.m_nCount } };
    }

    static std::array<ObjectIds, 6> All(const CGameArea* area)
    {
        const auto sorted = Sorted(area);
        const auto added = Added(area);
        return { sorted[0], sorted[1], sorted[2], added[0], added[1], added[2] };
    }

private:
    ObjectIds(const CPtrList::CNode* node, int count)
        : m_node(node)
        , m_count(count)
    {
    }

    const CPtrList::CNode* m_node;
    int m_count;
};

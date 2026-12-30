#include "CBounceList.h"

#include "CBaldurChitin.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CProjectile.h"

// 0x43FE00
void CBounceList::Process(CGameSprite* pSprite)
{
    while (!IsEmpty()) {
        CBounceEntry* node = RemoveHead();

        CGameSprite* pTarget;

        // 0x43FE3A-0x43FE40: the exe loads m_targetId through the projectile
        // once per node into ebx and saves it to [esp+0x18]; GetShare retries
        // (0x43FE72/0x43FE7A) and the ReleaseShare call (0x43FFC0) reuse that
        // saved value even though Fire() nulls node->m_pProjectile at
        // 0x43FF94 -- re-reading through the node here would deref NULL on
        // the fire path.
        LONG targetId = node->m_pProjectile->m_targetId;

        BYTE rc;
        do {
            rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(targetId,
                CGameObjectArray::THREAD_ASYNCH,
                reinterpret_cast<CGameObject**>(&pTarget),
                INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

        if (rc == CGameObjectArray::SUCCESS) {
            if (node->m_levelDecrement > 0) {
                pSprite->GetEquipedEffectList()->ModifyAllOfType(static_cast<WORD>(node->m_effectId),
                    -node->m_levelDecrement,
                    TRUE);
                pSprite->GetTimedEffectList()->ModifyAllOfType(static_cast<WORD>(node->m_effectId),
                    -node->m_levelDecrement,
                    TRUE);
                pSprite->field_562C = 1;
            }

            if (!node->m_decrementOnly) {
                // 0x43FF12-0x43FF20: the message's projectileTarget is
                // pTarget's position -- the exe reloads pTarget from the
                // GetShare out-slot ([esp+0x3C]) and calls the virtual GetPos
                // ([eax+0x1C]); 0x43FF74/0x43FF77 deref the same point again
                // for the Fire call below, so both take the target's pos.
                CMessage* message = new CMessageFireProjectile(node->m_pProjectile->m_projectileType,
                    pTarget->GetId(),
                    pTarget->GetPos(),
                    node->m_pProjectile->DetermineHeight(pSprite),
                    pSprite->GetId(),
                    pSprite->GetId(),
                    0);
                g_pBaldurChitin->GetMessageHandler()->AddMessage(message, FALSE);

                node->m_pProjectile->Fire(pSprite->GetArea(),
                    pSprite->GetId(),
                    pTarget->GetId(),
                    pTarget->GetPos(),
                    node->m_pProjectile->DetermineHeight(pSprite),
                    0);

                node->m_pProjectile = NULL;
            }

            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(targetId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
        }

        delete node;
    }
    RemoveAll();
}

#include "CAIScript.h"

#include <atomic>

#include "CAIAction.h"
#include "CAIConditionResponse.h"
#include "CAITrigger.h"
#include "CAIUtil.h"
#include "CBaldurChitin.h"
#include "CGameAIBase.h"
#include "CInfGame.h"

// NOTE: Inlined.
CAIPlayerScript::CAIPlayerScript()
{
}

// NOTE: Inlined.
CAIPlayerScript::~CAIPlayerScript()
{
}

// -----------------------------------------------------------------------------

// NOTE: Inlined.
CAINonPlayerScript::CAINonPlayerScript()
{
}

// NOTE: Inlined.
CAINonPlayerScript::~CAINonPlayerScript()
{
}

// -----------------------------------------------------------------------------

// NOTE: Inlined in `CAIScriptFile::CAIScriptFile`.
CAIScript::CAIScript()
{
    field_8 = 0;
}

// 0x45FE00
CAIScript::CAIScript(CResRef cNewResRef)
{
    m_cResRef = cNewResRef;
    Read(cNewResRef, FALSE);
}

// 0x40EFC0
CAIScript::~CAIScript()
{
    POSITION pos = m_caList.GetHeadPosition();
    while (pos != NULL) {
        CAIConditionResponse* pConditionResponse = m_caList.GetNext(pos);
        if (pConditionResponse != NULL) {
            delete pConditionResponse;
        }
    }

    m_caList.RemoveAll();
}

// 0x514220
void CAIScript::SetResRef(CResRef cNewResRef)
{
    m_cResRef = cNewResRef;
}

// DEVIATION: Find runs a block's instant actions while it walks the script, and
// they can give the creature another one: Enemy() ends its script effects, and
// an item put on or taken off can carry one. The original deletes the script it
// is reading and reads on from freed memory; ours waits until Find is done.
namespace {

struct Reading {
    explicit Reading(CAIScript* pScript)
        : m_pScript(pScript)
        , m_pOuter(s_pInnermost)
    {
        s_pInnermost = this;
    }

    ~Reading()
    {
        s_pInnermost = m_pOuter;
        if (m_bDiscarded) {
            CAIScript::Discard(m_pScript);
        }
    }

    CAIScript* m_pScript;
    Reading* m_pOuter;
    bool m_bDiscarded = false;

    static thread_local Reading* s_pInnermost;
};

thread_local Reading* Reading::s_pInnermost = NULL;

// How many scripts are being read, on any thread: none, and Discard need not
// look at the thread's own list.
std::atomic<int> g_nReading { 0 };

}

CAIResponse* CAIScript::FindKeeping(CTypedPtrList<CPtrList, CAITrigger*>& triggerList, CGameAIBase* caller)
{
    g_nReading++;
    CAIResponse* pResponse;
    {
        Reading reading(this);
        pResponse = Find(triggerList, caller);
    }
    g_nReading--;
    return pResponse;
}

void CAIScript::Discard(CAIScript* pScript)
{
    if (g_nReading.load(std::memory_order_relaxed) != 0) {
        for (Reading* pReading = Reading::s_pInnermost; pReading != NULL; pReading = pReading->m_pOuter) {
            if (pReading->m_pScript == pScript) {
                pReading->m_bDiscarded = true;
                return;
            }
        }
    }

    delete pScript;
}

// 0x40EBA0
CAIResponse* CAIScript::Find(CTypedPtrList<CPtrList, CAITrigger*>& triggerList, CGameAIBase* caller)
{
    SHORT responseSetNum = 0;
    CAIResponse* response = new CAIResponse();

    POSITION pos = m_caList.GetHeadPosition();
    while (pos != NULL) {
        responseSetNum++;
        CAIConditionResponse* pConditionResponse = m_caList.GetNext(pos);
        if (pConditionResponse->m_condition.Hold(triggerList, caller)) {
            // NOTE: Unused.
            CAIResponseSet resSet;

            CAIResponse* chooseResponse = pConditionResponse->m_responseSet.Choose();
            response->Add(*chooseResponse);
            response->m_responseNum = chooseResponse->m_responseNum;
            response->m_responseSetNum = responseSetNum;

            if (!response->InListEnd(CAIAction::CONTINUE)) {
                return response;
            }

            // NOTE: Probably inlining.
            if (response != NULL) {
                POSITION pos = response->m_actionList.GetHeadPosition();
                while (pos != NULL) {
                    CAIAction oldAction;
                    oldAction = caller->m_curAction;

                    POSITION currPos = pos;
                    CAIAction* action = response->m_actionList.GetNext(pos);

                    if (g_pBaldurChitin->GetObjectGame()->GetRuleTables().m_lSCRINST.Find(action->m_actionID) != NULL) {
                        caller->SetCurrAction(*action);
                        caller->ExecuteAction();

                        response->m_actionList.RemoveAt(currPos);
                        delete action;
                    }

                    caller->SetCurrAction(oldAction);
                }
            }
        }
    }

    return response;
}

// 0x40F050
void CAIScript::Add(const CAICondition& condition, const CAIResponseSet& responseSet)
{
    m_caList.AddTail(new CAIConditionResponse(condition, responseSet));
}

// FIXME: `cNewResRef` should be reference.
//
// 0x40F160
void CAIScript::Read(CResRef cNewResRef, BOOL playerScript)
{
    // 0x8C8004
    static DWORD counter;

    POSITION pos = m_caList.GetHeadPosition();
    while (pos != NULL) {
        CAIConditionResponse* node = m_caList.GetNext(pos);
        if (node != NULL) {
            delete node;
        }
    }
    m_caList.RemoveAll();

    // NOTE: Unused.
    CFile file;

    m_cResRef = cNewResRef;

    CString sText;

    // DEVIATION: the exe requests the resource a second time when it fetches
    // it from the helper (0x40F33C, 0x40F47D, 0x40F637) but cancels only one
    // request, so every script read stays requested and is never freed. Ours
    // requests it once.
    if (playerScript) {
        // NOTE: Lots of inlined stuff from this point.
        CAIPlayerScript cPScript;
        cPScript.SetResRef(cNewResRef, TRUE, TRUE);

        if (cPScript.GetRes() == NULL) {
            return;
        }

        cPScript.GetRes()->Demand();
        sText = cPScript.GetRes()->GetText();
        cPScript.GetRes()->Release();
    } else {
        // NOTE: Lots of inlined stuff from this point.
        CAINonPlayerScript cNPScript;
        cNPScript.SetResRef(cNewResRef, TRUE, TRUE);

        if (cNPScript.GetRes() != NULL) {
            cNPScript.GetRes()->Demand();
            sText = cNPScript.GetRes()->GetText();
            cNPScript.GetRes()->Release();
        } else {
            CAIPlayerScript cPScript;
            cPScript.SetResRef(cNewResRef, TRUE, TRUE);

            if (cPScript.GetRes() == NULL) {
                return;
            }

            cPScript.GetRes()->Demand();
            sText = cPScript.GetRes()->GetText();
            cPScript.GetRes()->Release();
        }
    }

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    BOOL bInLoad = pGame->m_bInLoadGame == TRUE || pGame->m_bInLoadArea == TRUE;

    CString v1 = CAIUtil::ReadBetween(sText, CString("SC\n"));
    INT nLength = v1.GetLength();
    CString v2 = CAIUtil::ReadBetween(v1, CString("CR\n"));

    while (v2.GetLength() > 0) {
        if (bInLoad == TRUE) {
            if ((counter & 31) == 31) {
                SleepEx(25, FALSE);
            }
            counter++;
        }

        CAIConditionResponse* pConditionResponse = new CAIConditionResponse();
        pConditionResponse->Read(v2);

        // NOTE: Uninline.
        Add(pConditionResponse->m_condition, pConditionResponse->m_responseSet);

        delete pConditionResponse;

        // DEVIATION: ReadBetween leaves the text alone when the last block has no
        // closing mark, so the exe reads that block again without end. Ours
        // reads it once.
        if (v1.GetLength() == nLength) {
            break;
        }
        nLength = v1.GetLength();

        v2 = CAIUtil::ReadBetween(v1, CString("CR\n"));
    }
}

// NOTE: Inlined.
BOOL CAIScript::IsEmpty()
{
    return m_caList.IsEmpty();
}

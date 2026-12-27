// The two things IWD2EE adds to scripts and dialogs: action 326 runs a line
// of Lua, trigger 0x40F9 asks one. And how it reads the text of a dialog.
//
// IEex puts both into the exe with x86 code (IEex_Action_Patch.lua,
// IEex_Trigger_Patch.lua, by Bubb and the IWD2EE team; docs/THIRD_PARTY.md);
// no code is copied. As there, the line runs in the Lua state of the calling
// thread, finds the number of the object whose script it is in
// IEex_Lua_ActorID, and a line that fails is over: the action counts as done,
// the trigger as false.
#include <sstream>
#include <string>

#include "Iwd2eeSeam.h"

#include "CAIAction.h"
#include "CAICondition.h"
#include "CAIScriptFile.h"
#include "CAITrigger.h"
#include "CBaldurChitin.h"
#include "CGameAIBase.h"
#include "CGameObjectArray.h"
#include "CInfGame.h"
#include "CMessage.h"
#include "ieex/engine_host.h"
#include "ieex/script_text.h"

namespace iwd2ee {

namespace {

    constexpr SHORT kLuaAction = 326;
    constexpr SHORT kLuaTrigger = 0x40F9;

    bool Run(const CString& sLine, LONG nActor, bool* pResult)
    {
        using iwd2r::ieex::Runtime;
        const int which = Runtime::thread() == 2 ? 1 : 0;
        if (EngineRuntime() == nullptr || !RulesOn() || (which == 1 && !AsyncReady())) {
            return false;
        }
        return EngineRuntime()->run_script(which, static_cast<LPCSTR>(sLine), nActor, pResult);
    }

} // namespace

bool RunsLuaAction(CGameAIBase* pAIBase)
{
    if (pAIBase->m_curAction.m_actionID != kLuaAction) {
        return false;
    }
    // The line may give the object another action.
    const CString sLine = pAIBase->m_curAction.m_string1;
    Run(sLine, pAIBase->m_id, nullptr);
    return true;
}

bool AsksLuaTrigger(CGameAIBase* pAIBase, const CAITrigger& trigger, BOOL* pResult)
{
    if (trigger.m_triggerID != kLuaTrigger) {
        return false;
    }
    bool bHolds = false;
    *pResult = Run(trigger.m_string1, pAIBase->m_id, &bHolds) && bHolds ? TRUE : FALSE;
    return true;
}

void FindClosingParen(const CString& sText, INT* pIndex)
{
    // With an odd quote IEex finds none, and the engine gives up on the
    // dialog; the original's answer still reads it.
    const int nIndex = script::ClosingParen(static_cast<LPCSTR>(sText));
    if (nIndex >= 0) {
        *pIndex = nIndex;
    }
}

bool StripScriptLine(CString* pLine)
{
    *pLine = script::Strip(static_cast<LPCSTR>(*pLine), [](char c) { return IsCharAlphaNumericA(c) != 0; }).c_str();
    return true;
}

namespace {

    // The statements of a dialog's script, one to a line.
    CString Lines(std::string text)
    {
        std::string lines;
        for (int end; (end = script::ClosingParen(text)) >= 0; text.erase(0, static_cast<std::size_t>(end) + 1)) {
            lines += text.substr(0, static_cast<std::size_t>(end) + 1) + "\n";
        }
        return CString(lines.c_str());
    }

    // The parser counts the commas in quotes too; the engine goes on after
    // its warnings.
    bool Understood(const CAIScriptFile& file, std::string* answer)
    {
        std::istringstream errors(static_cast<LPCSTR>(file.m_errors));
        for (std::string line; std::getline(errors, line);) {
            if (line.rfind("Warning:", 0) != 0) {
                *answer = line;
                return false;
            }
        }
        return true;
    }

} // namespace

bool ConditionHolds(LONG nObject, const std::string& condition, std::string* answer)
{
    CAIScriptFile file;
    file.ParseConditionalString(Lines(condition));
    if (!Understood(file, answer)) {
        return false;
    }
    CGameObjectArray* pObjects = g_pBaldurChitin->GetObjectGame()->GetObjectArray();
    CGameObject* pObject = nullptr;
    BYTE rc;
    do {
        rc = pObjects->GetShare(nObject, CGameObjectArray::THREAD_ASYNCH, &pObject, INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);
    if (rc != CGameObjectArray::SUCCESS) {
        *answer = "no such object";
        return false;
    }
    auto* pAIBase = dynamic_cast<CGameAIBase*>(pObject);
    if (pAIBase == nullptr) {
        *answer = "the object has no script";
    } else {
        CTypedPtrList<CPtrList, CAITrigger*> triggers;
        *answer = file.m_curCondition->Hold(triggers, pAIBase) ? "true" : "false";
    }
    pObjects->ReleaseShare(nObject, CGameObjectArray::THREAD_ASYNCH, INFINITE);
    return pAIBase != nullptr;
}

bool GiveActions(LONG nObject, const std::string& actions, std::string* answer)
{
    CAIScriptFile file;
    file.ParseResponseString(Lines(actions));
    if (!Understood(file, answer)) {
        return false;
    }
    g_pBaldurChitin->GetMessageHandler()->AddMessage(new CMessageInsertResponse(*file.m_curResponse, FALSE, TRUE, TRUE, nObject, nObject), FALSE);
    *answer = "given";
    return true;
}

} // namespace iwd2ee

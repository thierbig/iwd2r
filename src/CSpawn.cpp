#include "CSpawn.h"

#include "CAIScript.h"
#include "CBaldurChitin.h"
#include "CCreatureFile.h"
#include "CGameAIBase.h"
#include "CGameArea.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CInfinity.h"
#include "CMemINI.h"
#include "CTimerWorld.h"
#include "CUtil.h"
#include "CVariableHash.h"
#include "msvc_atol.h"

template <class Thing>
static void _SpawnReleasePointer(Thing*& rPointer);

// 0x8FA838
static const CString ScopeStr("::");

// 0x8FA800
static const CString INIDefault("BlackIsle");

// 0x8FA7F0
const CString CSpawnFile::EventListKey("events");

// 0x8FA81C
const CString CSpawnFile::MainSectionKey("spawn_main");

// 0x8FA7FC
const CString CSpawnFile::ExitEventKey("exit");

// 0x8FA334
const CString CSpawnFile::EnterEventKey("enter");

// 0x8FA844
const CString CSpawnList::IntervalKey("interval");

// 0x8FA344
const CString CSpawnList::AliasListKey("critters");

// 0x8FA85C
const CString CSpawnList::ControlKey("control_var");

// 0x8FA7DC
const CString CSpawnList::SpawnTimesKey("spawn_time_of_day");

// 0x8FA7AC
const CString CSpawn::SpecVarKey("spec_var");

// 0x8FA7B0
const CString CSpawn::SpecKey("spec");

// 0x8FA7B4
const CString CSpawn::SpecRegionKey("spec_area");

// 0x8FA860
const CString CSpawn::SpecQtyKey("spec_qty");

// 0x8FA354
const CString CSpawn::SpecVarIncKey("spec_var_inc");

// 0x8FA820
const CString CSpawn::SpecVarValueKey("spec_var_value");

// 0x8FA34C
const CString CSpawn::SpecVarOperationKey("spec_var_operation");

// 0x8FA848
const CString CSpawn::GreaterThanKey("greater_than");

// 0x8FA7E8
const CString CSpawn::LessThanKey("less_than");

// 0x8FA840
const CString CSpawn::EqualToKey("equal_to");

// 0x8FA804
const CString CSpawn::NotEqualToKey("not_equal_to");

// 0x8FA768
const CString CSpawn::AreaDiff1Key("area_diff_1");

// 0x8FA868
const CString CSpawn::AreaDiff2Key("area_diff_2");

// 0x8FA794
const CString CSpawn::AreaDiff3Key("area_diff_3");

// 0x8FA828
const CString CSpawn::CreFileKey("cre_file");

// 0x8FA764
const CString CSpawn::CreateQtyKey("create_qty");

// 0x8FA7C4
const CString CSpawn::ScriptNameKey("script_name");

// 0x8FA7D4
const CString CSpawn::EAKey("ai_ea");

// 0x8FA7D8
const CString CSpawn::GeneralKey("ai_general");

// 0x8FA7EC
const CString CSpawn::RaceKey("ai_race");

// 0x8FA818
const CString CSpawn::ClassKey("ai_class");

// 0x8FA858
const CString CSpawn::GenderKey("ai_gender");

// 0x8FA350
const CString CSpawn::SpecificsKey("ai_specifics");

// 0x8FA7C8
const CString CSpawn::AlignmentKey("ai_alignment");

// 0x8FA76C
const CString CSpawn::FactionKey("ai_faction");

// 0x8FA7B8
const CString CSpawn::TeamKey("ai_team");

// 0x8FA814
const CString CSpawn::OverrideScriptKey("script_override");

// 0x8FA7C0
const CString CSpawn::ScriptSpecial1Key("script_special_1");

// 0x8FA830
const CString CSpawn::ScriptTeamKey("script_team");

// 0x8FA784
const CString CSpawn::ScriptSpecial2Key("script_special_2");

// 0x8FA7E4
const CString CSpawn::ScriptCombatKey("script_combat");

// 0x8FA808
const CString CSpawn::ScriptSpecial3Key("script_special_3");

// 0x8FA7CC
const CString CSpawn::ScriptMovementKey("script_movement");

// 0x8FA7E0
const CString CSpawn::DialogFileKey("dialog");

// 0x8FA84C
const CString CSpawn::DeathGoodKey("good_mod");

// 0x8FA798
const CString CSpawn::DeathLawKey("law_mod");

// 0x8FA778
const CString CSpawn::DeathLadyKey("lady_mod");

// 0x8FA80C
const CString CSpawn::DeathMurderKey("murder_mod");

// 0x8FA7F4
const CString CSpawn::ObitScripnameKey("death_scriptname");

// 0x8FA850
const CString CSpawn::ObitFactionKey("death_faction");

// 0x8FA834
const CString CSpawn::ObitTeamKey("death_team");

// 0x8FA340
const CString CSpawn::SpawnPointsKey("spawn_point");

// 0x8FA758
const CString CSpawn::PointSelectKey("point_select");

// 0x8FA854
const CString CSpawn::PointVarKey("point_select_var");

// 0x8FA330
const CString CSpawn::FacingKey("facing");

// 0x8FA348
const CString CSpawn::CanSeeKey("ignore_can_see");

// 0x8FA7A8
const CString CSpawn::CrowdCheckKey("check_crowd");

// 0x8FA864
const CString CSpawn::SafeSpotKey("find_safest_point");

// 0x8FA7A0
const CString CSpawn::SavePointVarKey("Save_selected_point");

// 0x8FA770
const CString CSpawn::SaveFacingVarKey("save_selected_facing");

// 0x8FA7D0
const CString CSpawn::SpawnFromPointVarKey("spawn_point_global");

// 0x8FA760
const CString CSpawn::FacePointVarKey("spawn_facing_global");

// 0x8FA7BC
const CString CSpawn::IncrementPointIndexKey("inc_spawn_point_index");

// 0x8FA810
const CString CSpawn::HoldSelectedPointKey("hold_selected_point_key");

// 0x8FA780
const CString CSpawn::ViewPortKey("check_by_view_port");

// 0x8FA83C
const CString CSpawn::DontSpawnKey("do_not_spawn");

// 0x8FA75C
const CString CSpawn::CreatureTimesKey("time_of_day");

// 0x7683E0
CSpawnFile::CSpawnFile(CMemINI* pMemINI)
{
    RemoveAll();

    mpExitList = NULL;
    mpEnterList = NULL;

    UTIL_ASSERT_MSG(pMemINI != NULL, "Empty INI");

    CMemINISection* pSection = pMemINI->GetSection(MainSectionKey);
    if (pSection != NULL && pSection->GetCount() > 0) {
        CString sEventList;

        // NOTE: Uninline.
        if (GetINIKey(pSection, EventListKey, sEventList)) {
            CStringArray Sections;
            ParseData(sEventList, Sections);

            for (int index = Sections.GetCount(); index > 0; index--) {
                if (pMemINI->GetSection(Sections[index - 1])) {
                    CSpawnList* pList = new CSpawnList(pMemINI, Sections[index - 1]);
                    if (pList->GetCount() > 0) {
                        AddTail(pList);
                    } else {
                        delete pList;
                    }
                }
            }
        }

        mpExitList = NULL;
        mpEnterList = NULL;

        CString sExitEvent;
        CString sEnterEvent;

        // NOTE: Uninline.
        if (GetINIKey(pSection, ExitEventKey, sExitEvent)) {
            sExitEvent.TrimLeft();
            sExitEvent.TrimRight();

            CMemINISection* pSpawnSection = pMemINI->GetSection(sExitEvent);
            if (pSpawnSection != NULL && pSpawnSection->GetCount() > 0) {
                mpExitList = new CSpawnList(pMemINI, sExitEvent);
            }
        }

        // NOTE: Uninline.
        if (GetINIKey(pSection, EnterEventKey, sEnterEvent)) {
            sEnterEvent.TrimRight();
            sEnterEvent.TrimLeft();

            CMemINISection* pSpawnSection = pMemINI->GetSection(sEnterEvent);
            if (pSpawnSection != NULL && pSpawnSection->GetCount() > 0) {
                mpEnterList = new CSpawnList(pMemINI, sEnterEvent);
            }
        }
    }

    m_bInSpawn = FALSE;
}

// 0x7686A0
CSpawnFile::~CSpawnFile()
{
    POSITION pos = GetHeadPosition();
    while (pos != NULL) {
        CSpawnList* pList = reinterpret_cast<CSpawnList*>(GetNext(pos));
        delete pList;
    }
    RemoveAll();

    if (mpExitList != NULL) {
        delete mpExitList;
    }

    if (mpEnterList != NULL) {
        delete mpEnterList;
    }
}

// 0x768730
int CSpawnFile::Execute(CGameArea* pArea)
{
    int rc = 0;

    if (g_pChitin->cNetwork.GetServiceProvider() == CNetwork::SERV_PROV_NULL
        || g_pChitin->cNetwork.GetSessionHosting()) {
        m_bInSpawn = TRUE;

        POSITION pos = GetHeadPosition();
        while (pos != NULL) {
            CSpawnList* pList = reinterpret_cast<CSpawnList*>(GetNext(pos));
            if (pList != NULL) {
                rc += pList->Execute(pArea, FALSE);
            }
        }

        m_bInSpawn = FALSE;
    }

    return rc;
}

// 0x7687A0
int CSpawnFile::ExitSpawn(CGameArea* pArea)
{
    int rc = 0;

    if (g_pChitin->cNetwork.GetServiceProvider() == CNetwork::SERV_PROV_NULL
        || g_pChitin->cNetwork.GetSessionHosting()) {
        m_bInSpawn = TRUE;
        if (mpExitList != NULL) {
            rc = mpExitList->Execute(pArea, TRUE);
        }
        m_bInSpawn = FALSE;
    }

    return rc;
}

// 0x7687F0
int CSpawnFile::EnterSpawn(CGameArea* pArea)
{
    int rc = 0;

    if (g_pChitin->cNetwork.GetServiceProvider() == CNetwork::SERV_PROV_NULL
        || g_pChitin->cNetwork.GetSessionHosting()) {
        m_bInSpawn = TRUE;
        if (mpEnterList != NULL) {
            rc = mpEnterList->Execute(pArea, TRUE);
        }
        m_bInSpawn = FALSE;
    }

    return rc;
}

// 0x768840
int CSpawnFile::ParseData(const CString& sData, CStringArray& Sections)
{
    CString sMutableData(sData);
    sMutableData.TrimLeft();
    sMutableData.TrimRight();

    int count = 0;
    while (sMutableData.GetLength() > 0) {
        int pos = sMutableData.FindOneOf(",.");
        if (pos >= 0) {
            CString sSection = sMutableData.Left(pos);
            sMutableData = sMutableData.Mid(pos + 1);

            if (sSection.GetLength() > 0) {
                count++;
                Sections.Add(sSection);
            }
        } else {
            count++;
            Sections.Add(sMutableData);
            sMutableData.Empty();
        }
    }
    return count;
}

// NOTE: Inlined.
BOOL CSpawnFile::GetINIKey(CMemINISection* pSection, const CString& sKey, CString& sValue)
{
    if (pSection != NULL) {
        CMemINIValue* pValue = pSection->Get(sKey);
        if (pValue != NULL) {
            sValue = pValue->GetValue();
            return TRUE;
        }
    }
    return FALSE;
}

// -----------------------------------------------------------------------------

// 0x768970
CSpawnList::CSpawnList(CMemINI* pMemINI, const CString& sSection)
{
    mInterval = INT_MAX;
    field_20 = 0;
    field_24 = 0;
    field_28 = 0;
    CheckSpawnTimes = 0;
    SpawnTimeOfDay = 0;
    pControlVar = NULL;

    RemoveAll();

    // __FILE__: C:\Projects\Icewind2\src\Baldur\Spawn.cpp
    // __LINE__: 419
    UTIL_ASSERT_MSG(pMemINI != NULL, "Empty INI");

    CMemINISection* pSection = pMemINI->GetSection(sSection);
    if (pSection && pSection->GetCount() > 0) {
        mSectionAlias = pSection->GetSectionName();

        CStringArray Sections;
        CString sValue;

        // NOTE: Uninline.
        if (GetINIKey(pSection, AliasListKey, sValue)) {
            int Qty = ParseData(sValue, Sections);

            // __FILE__: C:\Projects\Icewind2\src\Baldur\Spawn.cpp
            // __LINE__: 430
            UTIL_ASSERT_MSG(Qty == (Sections.GetUpperBound() + 1), "error parsing section list");

            for (int index = 0; index < Qty; index++) {
                CMemINISection* pSpawnSection = pMemINI->GetSection(Sections[index]);
                if (pSpawnSection != NULL && pSpawnSection->GetCount() > 0) {
                    CSpawn* pSpawn = new CSpawn(pSpawnSection);
                    if (pSpawn->DataIsValid) {
                        AddTail(pSpawn);
                    } else {
                        delete pSpawn;
                    }
                }
            }
        }

        // NOTE: Uninline.
        if (GetINIKey(pSection, IntervalKey, sValue)) {
            mInterval = iwd2r_atol(sValue);
        }

        if (mInterval < 15) {
            mInterval = 15;
        }

        pControlVar = NULL;

        // NOTE: Uninline.
        if (GetINIKey(pSection, ControlKey, sValue)) {
            int pos = sValue.Find(ScopeStr);
            if (pos > 0 && pos + ScopeStr.GetLength() < sValue.GetLength() - 1) {
                pControlVar = new CSpawnVar(sValue.Left(pos),
                    sValue.Mid(pos + ScopeStr.GetLength()));
            }
        }

        // NOTE: Uninline.
        // 0x768c7e: CheckSpawnTimes is reset BEFORE the ControlKey Get.
        CheckSpawnTimes = FALSE;
        if (GetINIKey(pSection, ControlKey, sValue)) {
            sValue.TrimRight();
            sValue.TrimLeft();
            sValue.MakeLower();
            // 0x768cb2..0x768ceb: parse the value into the spawn-times
            // hour mask.  The exe walks a char index and accumulates
            // bits for characters other than '0' (0x768cd4 `cmp al,0x30`
            // / 0x768cd6 `je`) and 'o' (0x768cd8 `cmp al,0x6f` / je),
            // then stores the mask at 0x768ce8 `mov [esi+0x30],edi` and
            // arms the gate at 0x768ceb `mov dword [esi+0x2c],1`.  As
            // emitted the loop is `41 42 79 e8` = `inc ecx; inc edx;
            // jns` -- it climbs FORWARD through the bytes and only
            // exits on sign, so with any non-empty value it runs past
            // the NUL (UB); empty values terminate at 0x768cce
            // `jl 0x768ce8`.  We repair the evident intent (read the
            // value from the END backwards, bit 0 = last char) and do
            // not copy the unbounded walk.
            SpawnTimeOfDay = 0;
            int nText = sValue.GetLength() - 1;   // 0x768cb6/0x768cbd
            if (nText > 31) {                     // 0x768cbe `cmp eax,0x1f`/jle
                nText = 31;                       // 0x768cc3
            }
            for (int nBit = 0; nText >= 0; --nText, ++nBit) {
                const char ch = sValue.GetAt(nText);
                if (ch != '0' && ch != 'o') {
                    SpawnTimeOfDay |= (1u << nBit);
                }
            }
            CheckSpawnTimes = TRUE;               // 0x768ceb
        }
    }
}

// 0x768E90
CSpawnList::~CSpawnList()
{
    POSITION pos = GetHeadPosition();
    while (pos != NULL) {
        CSpawn* pSpawn = GetNext(pos);
        delete pSpawn;
    }
    RemoveAll();

    if (pControlVar != NULL) {
        delete pControlVar;
    }

    pControlVar = NULL;
    field_20 = 0;
    field_24 = 0;
    field_28 = 0;
}

// 0x768D50
int CSpawnList::ParseData(const CString& sData, CStringArray& Sections)
{
    CString sMutableData(sData);
    sMutableData.TrimLeft();
    sMutableData.TrimRight();

    int count = 0;
    while (sMutableData.GetLength() > 0) {
        int pos = sMutableData.FindOneOf(",.");
        if (pos >= 0) {
            CString sSection = sMutableData.Left(pos);
            sMutableData = sMutableData.Mid(pos + 1);

            sSection.TrimRight();
            sMutableData.TrimLeft();

            if (sSection.GetLength() > 0) {
                count++;
                Sections.Add(sSection);
            }
        } else {
            count++;
            Sections.Add(sMutableData);
            sMutableData.Empty();
        }
    }

    return count;
}

// 0x768FA0
int CSpawnList::Execute(CGameArea* pArea, BOOL bForce)
{
    if (GetCount() < 1) {
        return 0;
    }

    if (pControlVar != NULL) {
        CVariable* pControl = CGameAIBase::GetGlobalVariable(pControlVar->mScope, pControlVar->mLabel, 0);
        if (pControl == NULL || pControl->m_intValue == 0) {
            return 0;
        }
    }

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    if (CheckSpawnTimes) {
        DWORD nHour = pGame->GetWorldTimer()->m_gameTime % CTimerWorld::TIMESCALE_MSEC_PER_DAY
            / CTimerWorld::TIMESCALE_MSEC_PER_SEC
            / CTimerWorld::TIMESCALE_SEC_PER_MIN
            / CTimerWorld::TIMESCALE_MIN_PER_HOUR;
        if (((SpawnTimeOfDay >> nHour) & 1) == 0) {
            return 0;
        }
    }

    CVariable var;
    CString sTimerName = pArea->m_resRef.GetResRefStr() + mSectionAlias + "_TIMER";
    CString sDayName = pArea->m_resRef.GetResRefStr() + mSectionAlias + "_DAY";

    CVariable* pTimer = g_pBaldurChitin->GetObjectGame()->GetVariables()->FindKey(sTimerName);
    CVariable* pDay = g_pBaldurChitin->GetObjectGame()->GetVariables()->FindKey(sDayName);

    DWORD nGameTime = pGame->GetWorldTimer()->m_gameTime;
    DWORD nToday = (nGameTime / CTimerWorld::TIMESCALE_MSEC_PER_DAY + 1) & 0xFFFF;

    BOOL bSpawn;
    if (!field_20) {
        if (pTimer != NULL) {
            if (pDay == NULL) {
                var.SetName(sDayName);
                var.m_intValue = nToday;
                pGame->m_variables.AddKey(var);

                pDay = g_pBaldurChitin->GetObjectGame()->GetVariables()->FindKey(sDayName);
            }

            bSpawn = TRUE;
            if ((nToday - pDay->m_intValue) * CTimerWorld::TIMESCALE_MSEC_PER_DAY - pTimer->m_intValue + nGameTime < mInterval) {
                bSpawn = bForce;
            }

            field_24 = nGameTime;
            pTimer->m_intValue = nGameTime;
            field_28 = nToday;
            pDay->m_intValue = nToday;
        } else {
            bSpawn = TRUE;

            field_24 = nGameTime;
            var.SetName(sTimerName);
            var.m_intValue = field_24;
            pGame->m_variables.AddKey(var);

            field_28 = nToday;
            var.SetName(sDayName);
            var.m_intValue = field_28;
            pGame->m_variables.AddKey(var);
        }

        field_20 = TRUE;

        if (!bSpawn) {
            return 0;
        }
    } else {
        bSpawn = bForce;
    }

    int nSpawned = 0;

    // NOTE: The original multiplies the days here by 1296000 (twelve times
    // TIMESCALE_MSEC_PER_DAY, a constant the compiler folded), where the
    // first run above uses TIMESCALE_MSEC_PER_DAY. Unsigned, as there.
    if (!bSpawn && nToday * 1296000 - static_cast<DWORD>(field_28) * 1296000 - field_24 + nGameTime < mInterval) {
        return 0;
    }

    field_24 = nGameTime;
    field_28 = nToday;

    if (pTimer != NULL) {
        pTimer->m_intValue = nGameTime;
    }

    if (pDay != NULL) {
        pDay->m_intValue = field_28;
    }

    POSITION pos = GetHeadPosition();
    while (pos != NULL) {
        CSpawn* pSpawn = GetNext(pos);
        if (pSpawn != NULL) {
            nSpawned += pSpawn->ExecuteSpawn(pArea);
        }
    }

    return nSpawned;
}

// NOTE: Inlined.
BOOL CSpawnList::GetINIKey(CMemINISection* pSection, const CString& sKey, CString& sValue)
{
    if (pSection != NULL) {
        CMemINIValue* pValue = pSection->Get(sKey);
        if (pValue != NULL) {
            sValue = pValue->GetValue();
            return TRUE;
        }
    }
    return FALSE;
}

// -----------------------------------------------------------------------------

// 0x769460
CSpawn::CSpawn(CMemINISection* pSection)
{
    mSearchQty = 0;
    mCreateQty = 0;
    mEA = 0;
    mGeneral = 0;
    mRace = 0;
    mClass = 0;
    mGender = 0;
    mSpecifics = 0;
    mFaction = 0;
    mTeam = 0;
    mAlignment = 0;
    mDeathGoodModifier = 0;
    mDeathLawModifier = 0;
    mDeathLadyModifier = 0;
    mDeathMurderModifier = 0;
    Facing = 0;
    field_136 = 0;
    field_13A = 0;
    field_13E = 0;
    field_13F = 0;
    field_140 = 0;
    field_141 = 0;
    mInterval = -1;
    SpawnFlags = 0;
    DataIsValid = FALSE;
    pSpawnFacingStorageLabel = 0;
    pSpawnFacingStorageScope = 0;
    pExplicitSpawnFacingLabel = 0;
    pExplicitSpawnFacingScope = 0;
    mpSearchQtyVar = 0;
    mpSearchKeyVar = 0;
    mpSpawnPointStorage = NULL;
    mpExplicitSpawnPoint = NULL;
    pPointIndexLabel = 0;
    pPointIndexScope = 0;
    mpTeamScript = 0;
    mpSpecial1Script = 0;
    mpMovementScript = 0;
    mpSpecial3Script = 0;
    mpCombatScript = 0;
    mpSpecial2Script = 0;
    mpOverrideScript = 0;
    mpScriptName = 0;
    mpCreateQtyLabel = 0;
    mpCreateQtyScope = 0;
    mSequentialStartValue = 0;
    mTimeOfDay = 0;
    Read(pSection);
}

// 0x769750
CSpawn::~CSpawn()
{
    Zark();
}

// 0x769840
void CSpawn::Zark()
{
    DataIsValid = FALSE;
    mAlignment = 0;
    mTeam = 0;
    mFaction = 0;
    mSpecifics = 0;
    mGender = 0;
    mClass = 0;
    mRace = 0;
    mGeneral = 0;
    mEA = 0;
    mDeathMurderModifier = 0;
    mDeathLadyModifier = 0;
    mDeathLawModifier = 0;
    mDeathGoodModifier = 0;

    // NOTE: Uninline.
    mSpawnPointArray.Zark();

    mDialogFiles.RemoveAll();
    mCREFiles.RemoveAll();

    // NOTE: The following calls are inlined.
    _SpawnReleasePointer(mpSearchKeyVar);
    _SpawnReleasePointer(mpSearchQtyVar);
    _SpawnReleasePointer(mpCreateQtyScope);
    _SpawnReleasePointer(mpCreateQtyLabel);
    _SpawnReleasePointer(mpScriptName);
    _SpawnReleasePointer(mpOverrideScript);
    _SpawnReleasePointer(mpSpecial2Script);
    _SpawnReleasePointer(mpCombatScript);
    _SpawnReleasePointer(mpSpecial3Script);
    _SpawnReleasePointer(mpMovementScript);
    _SpawnReleasePointer(mpSpecial1Script);
    _SpawnReleasePointer(mpTeamScript);
    _SpawnReleasePointer(pPointIndexScope);
    _SpawnReleasePointer(pPointIndexLabel);
    _SpawnReleasePointer(mpExplicitSpawnPoint);

    // NOTE: The following calls are not inlined.
    _SpawnReleasePointer(pExplicitSpawnFacingScope);
    _SpawnReleasePointer(pExplicitSpawnFacingLabel);
    _SpawnReleasePointer(mpSpawnPointStorage);
    _SpawnReleasePointer(pSpawnFacingStorageScope);
    _SpawnReleasePointer(pSpawnFacingStorageLabel);
}

// 0x769AA0
int CSpawn::ReadValues(const CString& sData, CStringArray& Values)
{
    CString sMutableData(sData);

    Values.RemoveAll();
    sMutableData.TrimLeft();
    sMutableData.TrimRight();

    while (sMutableData.GetLength() > 0) {
        int pos = sMutableData.FindOneOf(",.");
        if (pos >= 0) {
            CString sValue = sMutableData.Left(pos);
            sMutableData = sMutableData.Mid(pos + 1);

            sValue.TrimRight();
            sMutableData.TrimLeft();

            if (sValue.GetLength() > 0) {
                Values.Add(sValue);
            }
        } else {
            Values.Add(sMutableData);
            sMutableData.Empty();
        }
    }

    return Values.GetCount();
}

// 0x769BF0
void CSpawn::Read(CMemINISection* pSection)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\Spawn.cpp
    // __LINE__: 900
    UTIL_ASSERT_MSG(pSection != NULL, "Reading spawn data from empty INI file");

    SectionAlias = pSection->GetSectionName();

    Zark();

    CString sValue;
    CMemINIValue* pValue;

    // NOTE: Uninline.
    if (GetINIKey(pSection, SpecKey, sValue)) {
        int pos = sValue.Find('[');
        if (pos >= 0) {
            CStringArray Values;
            int aValues[8] = { 0 };

            sValue = sValue.Mid(pos + 1);

            pos = sValue.Find(']');
            if (pos <= 0) {
                // NOTE: An unclosed object type ends the read here: the
                // spawn stays invalid (Zark cleared DataIsValid).
                return;
            }

            sValue = sValue.Left(pos);

            int nValues = ReadValues(sValue, Values);
            for (int index = 0; index < nValues && index < 8; index++) {
                aValues[index] = iwd2r_atol(Values[index]);
            }

            mSearchType.Set(CAIObjectType(static_cast<BYTE>(aValues[0]),
                static_cast<BYTE>(aValues[1]),
                static_cast<BYTE>(aValues[2]),
                static_cast<BYTE>(aValues[3]),
                static_cast<BYTE>(aValues[4]),
                static_cast<BYTE>(aValues[5]),
                static_cast<BYTE>(aValues[6]),
                static_cast<BYTE>(aValues[7]),
                -1,
                0,
                0));
            field_13E = TRUE;
        } else {
            CAIObjectType type(0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0);
            sValue.TrimRight();
            sValue.TrimLeft();
            mSearchType.Set(type);
            mSearchType.m_sName = sValue;
            field_13E = TRUE;
        }
    } else {
        field_13E = FALSE;
    }

    pValue = pSection->Get(SpecVarKey);
    if (pValue != NULL) {
        mpSearchKeyVar = new CSpawnVar(pValue);
        SpawnFlags |= SPAWN_KEY_CONTROLLED;

        // NOTE: Uninline.
        if (GetINIKey(pSection, SpecVarValueKey, sValue)) {
            field_136 = iwd2r_atol(sValue);
        } else {
            field_136 = 0;
        }

        // NOTE: Uninline.
        if (GetINIKey(pSection, SpecVarOperationKey, sValue)) {
            if (_strnicmp(GreaterThanKey, sValue, GreaterThanKey.GetLength()) == 0) {
                field_132 = 0;
            } else if (_strnicmp(LessThanKey, sValue, LessThanKey.GetLength()) == 0) {
                field_132 = 1;
            } else if (_strnicmp(EqualToKey, sValue, EqualToKey.GetLength()) == 0) {
                field_132 = 2;
            } else {
                field_132 = 3;
            }
        } else {
            field_132 = 3;
        }
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, SpecVarIncKey, sValue)) {
        field_13A = iwd2r_atol(sValue);
    } else {
        field_13A = 0;
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, AreaDiff1Key, sValue)) {
        field_13F = iwd2r_atol(sValue) > 0;
    } else {
        field_13F = TRUE;
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, AreaDiff2Key, sValue)) {
        field_140 = iwd2r_atol(sValue) > 0;
    } else {
        field_140 = TRUE;
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, AreaDiff3Key, sValue)) {
        field_141 = iwd2r_atol(sValue) > 0;
    } else {
        field_141 = TRUE;
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, SpecQtyKey, sValue)) {
        if (sValue.Find(ScopeStr) > 0) {
            mpSearchQtyVar = new CSpawnVar(pSection->Get(SpecQtyKey));
            SpawnFlags |= SPAWN_SEARCH_QTY_GLOBAL;
        } else {
            mSearchQty = iwd2r_atol(sValue);
        }
    } else {
        mSearchQty = 1;
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, SpecRegionKey, sValue)) {
        CStringArray Regions;

        mSearchRegion[0] = 0;
        mSearchRegion[1] = 0;
        mSearchRegion[2] = 0;
        mSearchRegion[3] = 0;

        int count = ReadValues(sValue, Regions);

        for (int index = 0; index < Regions.GetCount() && index < 4; index++) {
            mSearchRegion[index] = iwd2r_atol(Regions[index]);
        }

        // exe 0x76a14e-0x76a16e: if/else tree, not a 3-case switch —
        // 0x76a151 jne 0x76a15a falls into an else arm that only checks
        // 0x76a15a cmp ebp,0x2 / 0x76a15d jl, so any count >= 2 that is not
        // exactly 4 also gets SPAWN_SEARCH_RADIUS (count >= 5 included).
        if (count == 4) {
            SpawnFlags |= SPAWN_SEARCH_REGION;
        } else if (count >= 2) {
            if (count == 2) {
                mSearchRegion[3] = 1;
            }
            SpawnFlags |= SPAWN_SEARCH_RADIUS;
        }
    }

    // NOTE: Uninline.
    if (!GetINIKey(pSection, CreFileKey, sValue)) {
        Zark();
        return;
    }

    if (ReadValues(sValue, mCREFiles) < 1) {
        Zark();
        return;
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, CreateQtyKey, sValue)) {
        int pos = sValue.Find(ScopeStr);
        if (pos > 0) {
            mpCreateQtyScope = new CString(sValue.Left(pos));
            mpCreateQtyLabel = new CString(sValue.Mid(pos + ScopeStr.GetLength()));
            SpawnFlags |= SPAWN_QTY_GLOBAL;
        } else {
            mCreateQty = iwd2r_atol(sValue);
        }
    } else {
        SpawnFlags |= SPAWN_CREATE_SEARCH_QTY;
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, ScriptNameKey, sValue)) {
        mpScriptName = new CString(sValue);
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, EAKey, sValue)) {
        mEA = static_cast<BYTE>(iwd2r_atol(sValue));
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, GeneralKey, sValue)) {
        mGeneral = static_cast<BYTE>(iwd2r_atol(sValue));
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, RaceKey, sValue)) {
        mRace = static_cast<BYTE>(iwd2r_atol(sValue));
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, ClassKey, sValue)) {
        mClass = static_cast<BYTE>(iwd2r_atol(sValue));
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, GenderKey, sValue)) {
        mGender = static_cast<BYTE>(iwd2r_atol(sValue));
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, SpecificsKey, sValue)) {
        mSpecifics = static_cast<BYTE>(iwd2r_atol(sValue));
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, AlignmentKey, sValue)) {
        mAlignment = static_cast<BYTE>(iwd2r_atol(sValue));
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, OverrideScriptKey, sValue)) {
        mpOverrideScript = new CString(sValue);
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, ScriptSpecial2Key, sValue)) {
        mpSpecial2Script = new CString(sValue);
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, ScriptCombatKey, sValue)) {
        mpCombatScript = new CString(sValue);
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, ScriptSpecial3Key, sValue)) {
        mpSpecial3Script = new CString(sValue);
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, ScriptMovementKey, sValue)) {
        mpMovementScript = new CString(sValue);
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, ScriptSpecial1Key, sValue)) {
        mpSpecial1Script = new CString(sValue);
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, ScriptTeamKey, sValue)) {
        mpTeamScript = new CString(sValue);
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, DialogFileKey, sValue)) {
        ReadValues(sValue, mDialogFiles);
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, DeathGoodKey, sValue)) {
        mDeathGoodModifier = iwd2r_atol(sValue);
        SpawnFlags |= SPAWN_MODIFIES_GOOD;
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, DeathLawKey, sValue)) {
        mDeathLawModifier = iwd2r_atol(sValue);
        SpawnFlags |= SPAWN_MODIFIES_LAW;
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, DeathLadyKey, sValue)) {
        mDeathLadyModifier = iwd2r_atol(sValue);
        SpawnFlags |= SPAWN_MODIFIES_LADY;
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, DeathMurderKey, sValue)) {
        mDeathMurderModifier = iwd2r_atol(sValue);
        SpawnFlags |= SPAWN_MODIFIES_MURDER;
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, ObitScripnameKey, sValue)) {
        SpawnFlags |= SPAWN_DEATH_SCRIPTNAME;
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, ObitFactionKey, sValue)) {
        SpawnFlags |= SPAWN_DEATH_FACTION;
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, ObitTeamKey, sValue)) {
        SpawnFlags |= SPAWN_DEATH_TEAM;
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, CreatureTimesKey, sValue)) {
        sValue.TrimRight();
        sValue.TrimLeft();
        sValue.MakeLower();

        int timeOfDay = 0;
        int bit = 0;
        for (int pos = min(sValue.GetLength() - 1, 31); pos >= 0; pos--) {
            if (sValue[pos] != '0' && sValue[pos] != 'o') {
                timeOfDay |= 1 << bit;
            }
            // exe 0x76a842 inc ecx runs every iteration — both the '0'/'o'
            // skip (0x76a833/0x76a837 je 0x76a842) and the set-bit path
            // converge there, so bit advances even when no bit is set.
            // The exe's own index cursor ascends instead (0x76a843 inc edx,
            // 0x76a844 jns — walks past the string end until the 2^31 sign
            // wrap, undefined behavior in the shipping binary); we keep the
            // intended descending cursor and copy only the unconditional
            // bit advance. mTimeOfDay has no reader in either binary.
            bit++;
        }

        mTimeOfDay = timeOfDay;
        SpawnFlags |= SPAWN_TIME_OF_DAY_CHECK;
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, FacingKey, sValue)) {
        Facing = iwd2r_atol(sValue);
        SpawnFlags |= SPAWN_SET_FACING;
    } else {
        Facing = 0;
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, PointSelectKey, sValue)) {
        sValue.MakeLower();

        switch (sValue[0]) {
        case 's':
            mPointSelectMode = POINT_SELECT_SEQUENTIAL;
            break;
        case 'i':
            mPointSelectMode = POINT_SELECT_INDEXED_SEQUENTIAL;
            break;
        case 'e':
            mPointSelectMode = POINT_SELECT_EXPLICIT;
            break;
        case 'r':
        default:
            mPointSelectMode = POINT_SELECT_RANDOM_SEQUENTIAL;
            break;
        }
    } else {
        mPointSelectMode = POINT_SELECT_RANDOM_SEQUENTIAL;
    }

    if (mPointSelectMode == POINT_SELECT_EXPLICIT) {
        if (!GetINIKey(pSection, SpawnFromPointVarKey, sValue)) {
            Zark();
            return;
        }

        mpExplicitSpawnPoint = new CSpawnPointVar(pSection->Get(SpawnFromPointVarKey));
        if (mpExplicitSpawnPoint == NULL) {
            Zark();
            return;
        }
    } else {
        if (!GetINIKey(pSection, SpawnPointsKey, sValue)) {
            Zark();
            return;
        }

        if (mSpawnPointArray.Parse(sValue) < 1) {
            Zark();
            return;
        }
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, FacePointVarKey, sValue)) {
        int pos = sValue.Find(ScopeStr);
        if (pos > 0) {
            pExplicitSpawnFacingScope = new CString(sValue.Left(pos));
            pExplicitSpawnFacingLabel = new CString(sValue.Mid(pos + ScopeStr.GetLength()));
        }
    }

    pValue = pSection->Get(SavePointVarKey);
    if (pValue != NULL) {
        mpSpawnPointStorage = new CSpawnPointVar(pValue);
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, SaveFacingVarKey, sValue)) {
        int pos = sValue.Find(ScopeStr);
        if (pos > 0) {
            pSpawnFacingStorageScope = new CString(sValue.Left(pos));
            pSpawnFacingStorageLabel = new CString(sValue.Mid(pos + ScopeStr.GetLength()));
        }
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, IncrementPointIndexKey, sValue)) {
        SpawnFlags |= SPAWN_INC_POINT_INDEX;
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, HoldSelectedPointKey, sValue)) {
        SpawnFlags |= SPAWN_HOLD_SELECTED_POINT;
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, PointVarKey, sValue)) {
        int pos = sValue.Find(ScopeStr);
        pPointIndexScope = new CString(sValue.Left(pos));
        pPointIndexLabel = new CString(sValue.Mid(pos + ScopeStr.GetLength()));
    } else {
        if (mPointSelectMode == POINT_SELECT_INDEXED_SEQUENTIAL) {
            Zark();
            return;
        }
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, CanSeeKey, sValue)) {
        SpawnFlags |= SPAWN_IGNORE_CAN_SEE;
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, ViewPortKey, sValue)) {
        SpawnFlags |= SPAWN_CHECK_VIEW_PORT;
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, CrowdCheckKey, sValue)) {
        SpawnFlags |= SPAWN_CROWD_CHECK;
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, SafeSpotKey, sValue)) {
        SpawnFlags |= SPAWN_FINDSAFESTPOINT;
    }

    // NOTE: Uninline.
    if (GetINIKey(pSection, DontSpawnKey, sValue)) {
        SpawnFlags |= SPAWN_DO_NOTHING;
    }

    DataIsValid = TRUE;
}

// 0x76AD20
int CSpawn::GetSpawnPointIndex()
{
    int value;

    switch (mPointSelectMode) {
    case POINT_SELECT_RANDOM_SEQUENTIAL:
        if (mSpawnPointArray.GetCount() != 0) {
            value = rand() % mSpawnPointArray.GetCount();
        } else {
            value = 0;
        }
        break;
    case POINT_SELECT_INDEXED_SEQUENTIAL:
        if (1) {
            CVariable* pVar = CGameAIBase::GetGlobalVariable(*pPointIndexScope, *pPointIndexLabel, 0);
            int index = pVar->m_intValue;
            if ((SpawnFlags & SPAWN_INC_POINT_INDEX) != 0) {
                pVar->m_intValue = index + 1;
            }
            value = index % mSpawnPointArray.GetCount();
        }
        break;
    default:
        value = mSequentialStartValue++;
        if (mSequentialStartValue > mSpawnPointArray.GetCount() - 1) {
            mSequentialStartValue = 0;
        }
        break;
    }

    return value;
}

// 0x76ADB0
BOOL CSpawn::SelectSpawnPoint(CGameArea* pArea, const CRect& rect, int a3)
{
    if (mPointSelectMode == POINT_SELECT_EXPLICIT) {
        // __FILE__: C:\Projects\Icewind2\src\Baldur\Spawn.cpp
        // __LINE__: 1467
        UTIL_ASSERT_MSG(mpExplicitSpawnPoint != NULL, "Cant't reference spawn point var");

        CPoint pt;
        mpExplicitSpawnPoint->GetValue(pArea, pt);
        mSpelectedPoint.SetLocation(pt);

        if (pExplicitSpawnFacingScope != NULL
            && pExplicitSpawnFacingLabel != NULL) {
            CVariable* pFacingVar = CGameAIBase::GetGlobalVariable(*pExplicitSpawnFacingScope,
                *pExplicitSpawnFacingLabel,
                0);
            mSpelectedPoint.SetFacing(pFacingVar->m_intValue & 15);
        } else {
            mSpelectedPoint.SetFacing(0);
        }
        return TRUE;
    }

    int PointCount = mSpawnPointArray.GetCount();

    // __FILE__: C:\Projects\Icewind2\src\Baldur\Spawn.cpp
    // __LINE__: 1484
    UTIL_ASSERT_MSG(PointCount > 0, "No points to spawn to");

    int PointIndex = GetSpawnPointIndex();

    if ((SpawnFlags & SPAWN_FINDSAFESTPOINT) != 0) {
        for (int index = 0; index < PointCount; index++) {
            CSpawnPoint* pPoint = mSpawnPointArray[PointIndex];
            if (pPoint->IsSafeLocation(pArea)) {
                mSpelectedPoint.SetLocation(pPoint->GetLocation());
                mSpelectedPoint.SetFacing(pPoint->GetFacing());
                return TRUE;
            }

            if (++PointIndex >= PointCount) {
                PointIndex = 0;
            }
        }
    }

    for (int index = 0; index < PointCount; index++) {
        CSpawnPoint* pPoint = mSpawnPointArray[PointIndex];
        if (pPoint->IsSafeLocation(pArea)) {
            mSpelectedPoint.SetLocation(pPoint->GetLocation());
            mSpelectedPoint.SetFacing(pPoint->GetFacing());
            return TRUE;
        }

        if (!pPoint->IsVisible(pArea)
            || !pPoint->IsInViewport(pArea)
            || (SpawnFlags & SPAWN_IGNORE_CAN_SEE) != 0) {
            mSpelectedPoint.SetLocation(pPoint->GetLocation());
            mSpelectedPoint.SetFacing(pPoint->GetFacing());
            return TRUE;
        }

        if (++PointIndex >= PointCount) {
            // NOTE: Skipping point at index 0 (fallback value, see below).
            PointIndex = 1;
        }
    }

    if ((SpawnFlags & SPAWN_IGNORE_CAN_SEE) != 0) {
        CSpawnPoint* pPoint = mSpawnPointArray[0];
        mSpelectedPoint.SetLocation(pPoint->GetLocation());
        mSpelectedPoint.SetFacing(pPoint->GetFacing());
    }

    return FALSE;
}

// 0x76B160
int CSpawn::ExecuteSpawn(CGameArea* pArea)
{
    int nSpawned = 0;
    CVariable var;

    // The area's difficulty band: the party level (0x4E) against the
    // area's two bounds; a spawn not enabled for the band does nothing.
    if (pArea->m_header.field_4E < pArea->m_header.field_4C) {
        if (field_13F != TRUE) {
            return 0;
        }
    } else if (pArea->m_header.field_4E < pArea->m_header.field_4D) {
        if (field_140 != TRUE) {
            return 0;
        }
    } else {
        if (field_141 != TRUE) {
            return 0;
        }
    }

    CVariable* pVar;
    int nValue;

    if ((SpawnFlags & SPAWN_KEY_CONTROLLED) != 0 && mpSearchKeyVar != NULL) {
        if (field_132 == 0) {
            pVar = CGameAIBase::GetGlobalVariable(mpSearchKeyVar->mScope, mpSearchKeyVar->mLabel, 0);
            nValue = pVar != NULL ? pVar->m_intValue : 0;
            if (nValue <= field_136) {
                return 0;
            }
        } else if (field_132 == 1) {
            pVar = CGameAIBase::GetGlobalVariable(mpSearchKeyVar->mScope, mpSearchKeyVar->mLabel, 0);
            nValue = pVar != NULL ? pVar->m_intValue : 0;
            if (nValue >= field_136) {
                return 0;
            }
        } else if (field_132 == 2) {
            pVar = CGameAIBase::GetGlobalVariable(mpSearchKeyVar->mScope, mpSearchKeyVar->mLabel, 0);
            nValue = pVar != NULL ? pVar->m_intValue : 0;
            if (nValue != field_136) {
                return 0;
            }
        } else {
            pVar = CGameAIBase::GetGlobalVariable(mpSearchKeyVar->mScope, mpSearchKeyVar->mLabel, 0);
            nValue = pVar != NULL ? pVar->m_intValue : 0;
            if (nValue == field_136) {
                return 0;
            }
        }
    }

    int nSearchQty = mSearchQty;
    if ((SpawnFlags & SPAWN_SEARCH_QTY_GLOBAL) != 0) {
        if (mpSearchQtyVar == NULL) {
            return 0;
        }

        pVar = CGameAIBase::GetGlobalVariable(mpSearchQtyVar->mScope, mpSearchQtyVar->mLabel, 0);
        if (pVar == NULL || pVar->m_intValue < 1) {
            return 0;
        }
    }

    int nFound = 0;
    if (field_13E == TRUE) {
        if ((SpawnFlags & SPAWN_SEARCH_RADIUS) != 0) {
            CPoint ptCenter(mSearchRegion[0], mSearchRegion[1]);
            nFound = pArea->GetCountInRange(ptCenter, static_cast<SHORT>(mSearchRegion[2]), mSearchType);
        } else if ((SpawnFlags & SPAWN_SEARCH_REGION) != 0) {
            CRect rRegion(mSearchRegion[0], mSearchRegion[1], mSearchRegion[2], mSearchRegion[3]);
            nFound = pArea->GetCountInPoly(rRegion, mSearchType);
        } else {
            CRect rArea(0,
                0,
                static_cast<SHORT>(pArea->GetInfinity()->nAreaX),
                static_cast<SHORT>(pArea->GetInfinity()->nAreaY));
            nFound = pArea->GetCountInPoly(rArea, mSearchType);
        }
    }

    if (nFound >= nSearchQty) {
        return 0;
    }

    int nCreateQty = mCreateQty;
    if ((SpawnFlags & SPAWN_CREATE_SEARCH_QTY) != 0) {
        nCreateQty = nSearchQty - nFound;
    } else if ((SpawnFlags & SPAWN_QTY_GLOBAL) != 0) {
        // NOTE: The original reads the variable without checking it exists:
        // a missing one is a null read in both.
        nCreateQty = CGameAIBase::GetGlobalVariable(*mpCreateQtyScope, *mpCreateQtyLabel, 0)->m_intValue;
        if (nCreateQty < 1) {
            return 0;
        }
    }

    CInfinity* pInfinity = pArea->GetInfinity();
    CRect rViewPort(pInfinity->nCurrentX,
        pInfinity->nCurrentY,
        pInfinity->rViewPort.right - pInfinity->rViewPort.left + pInfinity->nCurrentX,
        pInfinity->rViewPort.bottom - pInfinity->rViewPort.top + pInfinity->nCurrentY);
    // DEVIATION: Without the camera zoom.
    pInfinity->Unzoom(rViewPort, true);

    if (SelectSpawnPoint(pArea, rViewPort, 0) <= 0) {
        return -1;
    }

    if (mpSpawnPointStorage != NULL) {
        pVar = CGameAIBase::GetGlobalVariable(mpSpawnPointStorage->mScope, mpSpawnPointStorage->mLabel, 0);
        if (pVar != NULL) {
            pVar->m_intValue = (mSpelectedPoint.GetLocation().y & 0xFFFF) | (mSpelectedPoint.GetLocation().x << 16);
        }
    }

    if ((SpawnFlags & SPAWN_DO_NOTHING) != 0) {
        return 0;
    }

    mSequentialStartValue = 0;

    for (int nCreated = 0; nCreated < nCreateQty; nCreated++) {
        CPoint ptSpawn = mSpelectedPoint.GetLocation();
        int nFacing = mSpelectedPoint.GetFacing();

        CCreatureFile creatureData;

        int nCreFiles = mCREFiles.GetSize();
        if (nCreFiles - 1 > 0) {
            int nIndex = nCreFiles != 0 ? rand() % nCreFiles : 0;

            // NOTE: Uninline.
            creatureData.SetResRef(CResRef(mCREFiles[nIndex]), TRUE, TRUE);
        } else {
            // NOTE: Uninline.
            creatureData.SetResRef(CResRef(mCREFiles[0]), TRUE, TRUE);
        }

        CGameSprite* pSprite = new CGameSprite(creatureData.GetData(),
            creatureData.GetDataSize(),
            0,
            0,
            -1,
            0,
            0,
            0x7FFFFFFF,
            ptSpawn,
            nFacing);

        pSprite->SetResRef(CResRef(creatureData.GetResRef().GetResRefStr()));

        creatureData.ReleaseData();

        if (pSprite == NULL) {
            return nSpawned;
        }

        CAIObjectType typeAI;
        typeAI.Set(pSprite->GetAIType());

        if (mEA != 0) {
            typeAI.m_nEnemyAlly = mEA;
        }

        if (mGeneral != 0) {
            typeAI.m_nGeneral = mGeneral;
        }

        if (mRace != 0) {
            typeAI.m_nRace = mRace;
        }

        if (mClass != 0) {
            typeAI.m_nClass = mClass;
        }

        if (mGender != 0) {
            typeAI.m_nGender = mGender;
        }

        if (mSpecifics != 0) {
            typeAI.m_nSpecific = mSpecifics;
        }

        if (mAlignment != 0) {
            typeAI.m_nAlignment = mAlignment;
        }

        if (mpScriptName != NULL) {
            typeAI.m_sName = *mpScriptName;
            strncpy(pSprite->m_scriptName, *mpScriptName, SCRIPTNAME_SIZE);
            pSprite->m_scriptName[SCRIPTNAME_SIZE - 1] = '\0';
        }

        pSprite->SetAIType(typeAI, TRUE, FALSE);
        pSprite->m_liveTypeAI.Set(typeAI);
        pSprite->m_startTypeAI.Set(typeAI);

        if (mpOverrideScript != NULL) {
            pSprite->SetScript(0, new CAIScript(CResRef(*mpOverrideScript)));
        }

        if (mpSpecial2Script != NULL) {
            pSprite->SetScript(3, new CAIScript(CResRef(*mpSpecial2Script)));
        }

        if (mpCombatScript != NULL) {
            pSprite->SetScript(4, new CAIScript(CResRef(*mpCombatScript)));
        }

        if (mpSpecial3Script != NULL) {
            pSprite->SetScript(5, new CAIScript(CResRef(*mpSpecial3Script)));
        }

        if (mpMovementScript != NULL) {
            pSprite->SetScript(6, new CAIScript(CResRef(*mpMovementScript)));
        }

        if (mpSpecial1Script != NULL) {
            pSprite->SetScript(1, new CAIScript(CResRef(*mpSpecial1Script)));
        }

        if (mpTeamScript != NULL) {
            pSprite->SetScript(2, new CAIScript(CResRef(*mpTeamScript)));
        }

        int nDialogFiles = mDialogFiles.GetSize();
        if (nDialogFiles - 1 >= 0) {
            if (nDialogFiles - 1 > 0) {
                int nIndex = nDialogFiles != 0 ? rand() % nDialogFiles : 0;
                pSprite->m_dialog = CResRef(mDialogFiles[nIndex]);
            } else {
                pSprite->m_dialog = CResRef(mDialogFiles[0]);
            }
        }

        pSprite->AddToArea(pArea, ptSpawn, 0, pSprite->m_animation.GetListType());

        var.SetName(CString(pSprite->GetScriptName()));
        var.m_intValue = pSprite->GetId();
        pArea->m_namedCreatures.AddKey(var);

        pSprite->JumpToPoint(ptSpawn, TRUE);

        if (mpSearchKeyVar != NULL) {
            pVar = CGameAIBase::GetGlobalVariable(mpSearchKeyVar->mScope, mpSearchKeyVar->mLabel, 0);
            nValue = field_13A + (pVar != NULL ? pVar->m_intValue : 0);

            pVar = CGameAIBase::GetGlobalVariable(mpSearchKeyVar->mScope, mpSearchKeyVar->mLabel, 0);
            if (pVar != NULL) {
                pVar->m_intValue = nValue;
            }
        }

        nSpawned++;

        if ((SpawnFlags & SPAWN_HOLD_SELECTED_POINT) == 0) {
            SelectSpawnPoint(pArea, rViewPort, 0);
        }
    }

    return nSpawned;
}

// NOTE: Inlined.
BOOL CSpawn::GetINIKey(CMemINISection* pSection, const CString& sKey, CString& sValue)
{
    if (pSection != NULL) {
        CMemINIValue* pValue = pSection->Get(sKey);
        if (pValue != NULL) {
            sValue = pValue->GetValue();
            return TRUE;
        }
    }
    return FALSE;
}

// -----------------------------------------------------------------------------

// NOTE: Inlined.
CSpawnPoint::CSpawnPoint()
{
    mLocation.x = 0;
    mLocation.y = 0;
    mFacing = 0;
}

// NOTE: Inlined.
CSpawnPoint::CSpawnPoint(const CPoint& pt, int facing)
{
    mLocation = pt;
    mFacing = facing;
}

// 0x769650
CSpawnPoint::~CSpawnPoint()
{
}

// 0x76BCD0
BOOL CSpawnPoint::IsVisible(CGameArea* pArea)
{
    // NOTE: Uninline.
    LONG nIndex = pArea->m_visibility.PointToTile(mLocation);

    return pArea->m_visibility.IsTileVisible(nIndex);
}

// 0x76BD20
BOOL CSpawnPoint::IsInViewport(CGameArea* pArea)
{
    CRect r;
    r.left = pArea->GetInfinity()->nCurrentX;
    r.top = pArea->GetInfinity()->nCurrentY;
    r.right = r.left + pArea->GetInfinity()->rViewPort.Width();
    r.bottom = r.top + pArea->GetInfinity()->rViewPort.Height();
    // DEVIATION: Without the camera zoom.
    pArea->GetInfinity()->Unzoom(r, true);

    return r.PtInRect(mLocation);
}

// NOTE: Inlined.
BOOL CSpawnPoint::IsSafeLocation(CGameArea* pArea)
{
    return !IsVisible(pArea) && !IsInViewport(pArea);
}

// -----------------------------------------------------------------------------

// 0x7696A0
CSpawnPointArray::~CSpawnPointArray()
{
    Zark();
}

// 0x76BD90
int CSpawnPointArray::Parse(const CString& sData)
{
    // NOTE: Uninline.
    Zark();

    CString sMutableString(sData);
    int count = 0;
    CPoint pt;
    int facing;

    sMutableString.TrimLeft();
    sMutableString.TrimRight();

    while (sMutableString.GetLength() > 0) {
        int openPos = sMutableString.Find('[');
        int closePos = sMutableString.Find(']');
        if (openPos >= 0 && closePos >= 0) {
            CString sPoint = sMutableString.Mid(openPos + 1, closePos - openPos - 1);

            int semicolonPos = sPoint.ReverseFind(':');
            if (semicolonPos >= 0) {
                if (semicolonPos != sPoint.GetLength() - 1) {
                    facing = iwd2r_atol(sPoint.Mid(semicolonPos + 1));
                } else {
                    facing = 0;
                }
                sPoint = sPoint.Left(semicolonPos);
            } else {
                facing = mDefaultFacing;
            }

            int separatorPos = sPoint.FindOneOf(",.");
            if (separatorPos > 0 && separatorPos < sPoint.GetLength() - 1) {
                pt.x = iwd2r_atol(sPoint.Left(separatorPos));
                pt.y = iwd2r_atol(sPoint.Mid(separatorPos + 1));
                Add(new CSpawnPoint(pt, facing));
                count++;
            }

            sMutableString = sMutableString.Mid(closePos + 1);
        } else {
            sMutableString.Empty();
        }
    }

    return count;
}

// NOTE: Inlined.
void CSpawnPointArray::Zark()
{
    for (int index = 0; index < GetCount(); index++) {
        CSpawnPoint* pPoint = GetAt(index);
        if (pPoint != NULL) {
            delete pPoint;
        }
    }
    RemoveAll();

    // FIXME: One time is enough.
    RemoveAll();
}

// -----------------------------------------------------------------------------

// 0x76C010
CSpawnVar::CSpawnVar(CMemINIValue* pValue)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\Spawn.cpp
    // __LINE__: 1954
    UTIL_ASSERT_MSG(pValue != NULL, "CSpawnVar - Bad value pointer");

    // FIXME: Odd naming.
    CString Buffer = pValue->GetValue();
    int ScopeSeq = Buffer.Find(ScopeStr);

    if (ScopeSeq > 0) {
        // __FILE__: C:\Projects\Icewind2\src\Baldur\Spawn.cpp
        // __LINE__: 1961
        UTIL_ASSERT_MSG((ScopeSeq + ScopeStr.GetLength()) < (Buffer.GetLength() - 1), "Bad var specified in spawn data");

        mScope = Buffer.Left(ScopeSeq);
        mLabel = Buffer.Mid(ScopeSeq + ScopeStr.GetLength());
    } else {
        mScope = "GLOBAL";
        mLabel = Buffer;
    }

    // NOTE: Unused.
    CGameAIBase::GetGlobalVariable(mScope, mLabel, 0);
}

// NOTE: Inlined.
CSpawnVar::CSpawnVar(const CString& sScope, const CString& sLabel)
{
    mScope = sScope;
    mLabel = sLabel;
}

// 0x768F50
CSpawnVar::~CSpawnVar()
{
}

// -----------------------------------------------------------------------------

// NOTE: Inlined.
CSpawnPointVar::CSpawnPointVar(CMemINIValue* pValue)
    : CSpawnVar(pValue)
{
}

// 0x76C220
CSpawnPointVar::~CSpawnPointVar()
{
}

// NOTE: Inlined.
int CSpawnPointVar::GetValue(CGameArea* pArea, CPoint& pt) const
{
    CVariable* pVar = CGameAIBase::GetGlobalVariable(mScope, mLabel, 0);
    if (pVar != NULL) {
        int value = pVar->m_intValue;
        pt.x = (value >> 16) & 0xFFFF;
        pt.y = value & 0xFFFF;
        return value;
    } else {
        pt.x = 0;
        pt.y = 0;
        return 0;
    }
}

// -----------------------------------------------------------------------------

// 0x76C180 (CString)
// 0x76C1B0 (CSpawnPointVar)
template <class Thing>
void _SpawnReleasePointer(Thing*& rPointer)
{
    if (rPointer != NULL) {
        delete rPointer;
        rPointer = NULL;
    }
}

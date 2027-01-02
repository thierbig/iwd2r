// The rules' seam handlers of src/Iwd2eeSeam.h: what IEex_Opcode_Patch.lua and
// IEex_Creature_Patch.lua (IWD2EE, by Bubb and the IWD2EE team;
// docs/THIRD_PARTY.md) make the exe do at the seams' addresses. Where the
// patch calls Lua, the same function is called here with the same arguments;
// where the patch is x86 code of its own, the handler does what that code
// does.
#include <algorithm>
#include <cctype>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <mutex>
#include <sstream>
#include <string>
#include <unordered_map>
#include <vector>

#include "Iwd2eeSeam.h"
#include "Iwd2eeUi.h"

#include "CBaldurChitin.h"
#include "CBaldurEngine.h"
#include "CDerivedStats.h"
#include "CGameEffect.h"
#include "CGameEffectList.h"
#include "CGameSprite.h"
#include "CInfButtonArray.h"
#include "CInfGame.h"
#include "CItem.h"
#include "CProjectile.h"
#include "CScreenCharacter.h"
#include "CUIControlTextDisplay.h"
#include "ieex/engine_host.h"

namespace iwd2ee {

using iwd2r::ieex::Addr;
using iwd2r::ieex::RegionKind;
using iwd2r::ieex::Runtime;

namespace {

    using ArgFn = std::function<void(Runtime&, std::vector<Addr>&)>;

    // The two Lua states: IEex's GenLuaCall hooks run in the calling
    // thread's, the older ones always in the game thread's (_g_lua_async).
    enum State {
        kThisThread,
        kAsync,
    };

    // Calls the Lua function with arguments made inside the entry. False when
    // the rules do not run or the Lua raised an error (then logged).
    bool Call(State where, const char* name, const ArgFn& args, Addr* result = nullptr)
    {
        Runtime* rt = EngineRuntime();
        if (rt == nullptr || !RulesOn()) {
            return false;
        }
        int which = where == kAsync || Runtime::thread() == 2 ? 1 : 0;
        if (which == 1 && !AsyncReady()) {
            return false;
        }
        std::vector<Addr> results(result == nullptr ? 0 : 1);
        const bool ok = rt->call_with(
            which, name, [&](std::vector<Addr>& a) { args(*rt, a); }, result == nullptr ? nullptr : &results);
        if (ok && result != nullptr) {
            *result = results[0];
        }
        return ok;
    }

    Addr ViewOf(Runtime& r, CGameSprite* pSprite)
    {
        return pSprite == nullptr ? 0 : r.vas().view_of(static_cast<CGameObject*>(pSprite));
    }

    std::string FunctionName(CGameEffect* pEffect)
    {
        BYTE res[RESREF_SIZE + 1] = {};
        pEffect->m_res.GetResRef(res);
        return reinterpret_cast<const char*>(res);
    }

    // -- derived stats
    //
    // The Lua keeps its own stats beside a CDerivedStats, under the object's
    // address, and finds a creature's at creature + 0x920 and + 0x1778. A
    // creature's own three get those addresses here once the creature is
    // known (its first Reload, inside its constructor); the constructor's
    // hook runs then. Any other CDerivedStats (the character screens' copies)
    // gets a key of its own at its first use.

    struct StatsMember {
        CDerivedStats CGameSprite::*member;
        Addr offset;
    };
    const StatsMember kStats[] = {
        { &CGameSprite::m_derivedStats, 0x920 },
        { &CGameSprite::m_tempStats, 0x1778 },
        { &CGameSprite::m_bonusStats, 0x25D0 },
    };

    // Never destroyed: creatures may still go when the process ends.
    std::recursive_mutex& g_statsMutex = *new std::recursive_mutex;
    auto& g_statsKeys = *new std::unordered_map<const CDerivedStats*, Addr>;
    auto& g_freeKeys = *new std::vector<Addr>;
    // Below the exe's image: no address the Lua could read.
    const Addr kFirstKey = 0x10000;
    Addr g_nextKey = kFirstKey;

    bool IsOwnKey(Addr key) { return key >= kFirstKey && key < 0x400000; }

    void Construct(const CDerivedStats* pStats, Addr key)
    {
        {
            std::lock_guard<std::recursive_mutex> lock(g_statsMutex);
            auto it = g_statsKeys.find(pStats);
            if (it != g_statsKeys.end() && it->second == key) {
                return;
            }
            g_statsKeys[pStats] = key;
        }
        Call(kThisThread, "IEex_Extern_OnConstructDerivedStats",
            [key](Runtime&, std::vector<Addr>& a) { a.push_back(key); });
    }

    void ConstructFor(CGameSprite* pSprite)
    {
        Addr base = 0;
        EngineRuntime()->enter(Runtime::thread() == 2 ? 1 : 0, [&] {
            base = ViewOf(*EngineRuntime(), pSprite);
            EngineRuntime()->vas().keep(base);
        });
        for (const StatsMember& s : kStats) {
            Construct(&(pSprite->*s.member), base + s.offset);
        }
    }

    Addr KeyOf(const CDerivedStats* pStats)
    {
        Addr key = 0;
        {
            std::lock_guard<std::recursive_mutex> lock(g_statsMutex);
            auto it = g_statsKeys.find(pStats);
            if (it != g_statsKeys.end()) {
                return it->second;
            }
            if (!g_freeKeys.empty()) {
                key = g_freeKeys.back();
                g_freeKeys.pop_back();
            } else {
                key = g_nextKey;
                g_nextKey += 4;
            }
        }
        Construct(pStats, key);
        return key;
    }

    bool StatsReady() { return EngineRuntime() != nullptr && RulesOn() && (Runtime::thread() != 2 || AsyncReady()); }

} // namespace

bool IsDruidSummon(const CButtonData& button)
{
    return g_installOptions.bDruidSummons && button.m_abilityId.m_nClass == CAIOBJECTTYPE_C_DRUID;
}

void GetOtherRace(BYTE nRace, STRREF* pName, INT* pClass)
{
    if (nRace <= CAIOBJECTTYPE_R_HALF_ORC) {
        return;
    }
    C2DArray table;
    table.Load(CResRef("B3RACE"));
    const CString sRow = std::to_string(static_cast<int>(nRace)).c_str();
    const CString sName = table.GetAt(CString("STRREF"), sRow);
    const CString sClass = table.GetAt(CString("FAVORED_CLASS"), sRow);
    if (pName != NULL) {
        *pName = sName != table.GetDefault() ? static_cast<STRREF>(atoi(sName)) : g_installOptions.strOtherRace;
    }
    if (pClass != NULL) {
        *pClass = sClass != table.GetDefault() ? atoi(sClass) : CAIOBJECTTYPE_C_BARBARIAN;
    }
}

INT GetRacePoints(CGameSprite* pSprite, bool bFeats)
{
    Addr nPoints = 0;
    Call(
        kAsync, "iwd2r_RacePoints",
        [&](Runtime&, std::vector<Addr>& a) {
            a.push_back(static_cast<Addr>(pSprite->m_startTypeAI.m_nRace * 0x10000 + pSprite->m_startTypeAI.m_nSubRace));
            a.push_back(bFeats ? 1 : 0);
        },
        &nPoints);
    return static_cast<INT>(nPoints);
}

INT RollDie(INT nSides)
{
    Addr nRoll = 0;
    Call(
        kAsync, "iwd2r_RollDie", [&](Runtime&, std::vector<Addr>& a) { a.push_back(static_cast<Addr>(nSides)); }, &nRoll);
    return nRoll != 0 ? static_cast<INT>(nRoll) : rand() % (std::max)(nSides, 1) + 1;
}

USHORT GetNewAnimation(USHORT nAnimation)
{
    Addr nResult = nAnimation;
    Call(
        kAsync, "iwd2r_NewAnimation", [&](Runtime&, std::vector<Addr>& a) { a.push_back(nAnimation); }, &nResult);
    return nResult != 0 ? static_cast<USHORT>(nResult) : nAnimation;
}

void OnCharacterMade(CGameSprite* pSprite)
{
    Call(kAsync, "iwd2r_OnCharacterMade",
        [&](Runtime& r, std::vector<Addr>& a) { a.push_back(ViewOf(r, pSprite)); });
}

bool IsUsedItemGone(CGameSprite* pSprite)
{
    Addr bGone = 0;
    return pSprite->m_curAction.m_actionID == 34
        && Call(
            kThisThread, "iwd2r_IsUsedItemGone",
            [&](Runtime& r, std::vector<Addr>& a) { a.push_back(ViewOf(r, pSprite)); }, &bGone)
        && bGone != 0;
}

void EndEquippedEffect(CGameSprite* pSprite, CGameEffect* pEffect)
{
    // The one CGameEffectList::sub_4C0830 takes out next.
    CGameEffectList& effects = *pSprite->GetEquipedEffectList();
    for (POSITION pos = effects.GetHeadPosition(); pos != NULL;) {
        CGameEffect* pNode = effects.GetNext(pos);
        if (pEffect->sub_4A4FC0(pNode, FALSE)) {
            pNode->OnRemove(pSprite);
            return;
        }
    }
}

void SetConditionTexts()
{
    Call(kAsync, "IEex_DeathwatchListener", [](Runtime&, std::vector<Addr>&) {});
}

void ListActiveSpells()
{
    Call(kAsync, "IEex_ArcaneSightListener", [](Runtime&, std::vector<Addr>& a) { a.push_back(VK_TAB); });
}

void PrepareJoin(CGameSprite* pSprite)
{
    for (int& nButton : pSprite->field_3D14) {
        nButton = 0;
    }
    pSprite->ResetQuickSlots();
    pSprite->m_bGlobal = TRUE;
}

// -- effects

// The value's bytes as IEex's code adds them. (That code compares eax with 2
// again after the byte case has loaded the value into it, so a byte value of
// 2 is added a second time as a word; not repeated here.)
void ModifyData(CGameEffect* pEffect, CGameSprite* pSprite, int nSign)
{
    Runtime* rt = EngineRuntime();
    if (rt == nullptr || !RulesOn() || !AsyncReady() || pSprite == nullptr) {
        return;
    }
    rt->enter(1, [&] {
        auto& v = rt->vas();
        const Addr at = ViewOf(*rt, pSprite) + pEffect->m_dwFlags;
        const std::uint32_t add = static_cast<std::uint32_t>(pEffect->m_effectAmount) * static_cast<std::uint32_t>(nSign);
        const int nBytes = static_cast<int>(pEffect->m_special);
        if (nBytes != 1 && nBytes != 2 && nBytes != 4) {
            return;
        }
        std::uint32_t value = 0;
        for (int i = 0; i < nBytes; i++) {
            value |= static_cast<std::uint32_t>(v.read8(at + static_cast<Addr>(i))) << (8 * i);
        }
        value += add;
        for (int i = 0; i < nBytes; i++) {
            v.write8(at + static_cast<Addr>(i), static_cast<std::uint8_t>(value >> (8 * i)));
        }
    });
}

void ScreenEffects(CGameEffect* pEffect, CGameSprite* pSprite)
{
    if (!FunctionReady(FunctionName(pEffect), "opcode 502")) {
        return;
    }
    Call(kAsync, "IEex_Extern_ScreenEffectsFunc", [&](Runtime& r, std::vector<Addr>& a) {
        a.push_back(r.vas().view_of(pEffect));
        a.push_back(ViewOf(r, pSprite));
    });
}

bool RefuseEffect(CGameEffect* pEffect, CGameSprite* pSprite, BOOL bImmediateApply)
{
    if (!StatsReady() || !AsyncReady()) {
        return false;
    }
    // The constructor adds effects before its first Reload.
    ConstructFor(pSprite);
    Addr refused = 0;
    Call(
        kAsync, "IEex_Extern_OnCheckAddScreenEffectsHook",
        [&](Runtime& r, std::vector<Addr>& a) {
            // The Lua kept the addresses of the creature's opcode 502 effects
            // (ScreenEffectsFunc): those that still exist are live again.
            for (CGameEffectList* pList : { &pSprite->m_timedEffectList, &pSprite->m_equipedEffectList }) {
                POSITION pos = pList->GetHeadPosition();
                while (pos != NULL) {
                    CGameEffect* pScreen = pList->GetNext(pos);
                    if (pScreen->m_effectID == IWD2EE_CGAMEEFFECT_SCREENEFFECTS) {
                        r.vas().keep(r.vas().view_of(pScreen));
                    }
                }
            }
            a.push_back(r.vas().view_of(pEffect));
            a.push_back(ViewOf(r, pSprite));
        },
        &refused);
    if (refused == 0) {
        return false;
    }
    // The patch turns CheckAdd's answer and the caller's noSave into "no":
    // AddEffect then deletes the effect and does its last step.
    delete pEffect;
    if (!g_pBaldurChitin->GetObjectGame()->GetWorldTimer()->m_active && bImmediateApply) {
        pSprite->ProcessEffectList();
    }
    return true;
}

// IEexHelper's ResolveEffectHook: an op206 or op290 with a duration of 0 lasts
// for the rest of the current game time instead of one pass of the list.
void ResolveEffect(CGameEffect* pEffect)
{
    if (RulesOn() && (pEffect->m_effectID == 206 || pEffect->m_effectID == 290) && pEffect->m_durationType == 0
        && pEffect->m_duration == 0) {
        pEffect->m_durationType = 0x1000;
        pEffect->m_duration = g_pBaldurChitin->GetObjectGame()->GetWorldTimer()->m_gameTime + 1;
    }
}

void OnWeaponDamage(CGameSprite* pSprite, CGameEffect* pDamage, CItem* pWeapon, CItem* pLauncher, BOOL bCritical, BOOL bLastSwing)
{
    Addr frame = 0;
    Call(kThisThread, "IEex_Extern_OnWeaponDamageCRE", [&](Runtime& r, std::vector<Addr>& a) {
        // The Lua reads Damage's arguments off the stack.
        frame = r.vas().alloc(0x28, RegionKind::Heap, "CGameSprite::Damage arguments");
        r.vas().write32(frame + 0x4, pWeapon == nullptr ? 0 : r.vas().view_of(pWeapon));
        r.vas().write32(frame + 0x8, pLauncher == nullptr ? 0 : r.vas().view_of(pLauncher));
        r.vas().write32(frame + 0x10, bCritical != FALSE ? 1 : 0);
        r.vas().write32(frame + 0x24, bLastSwing != FALSE ? 1 : 0);
        a.push_back(ViewOf(r, pSprite));
        a.push_back(r.vas().view_of(pDamage));
        a.push_back(frame);
    });
    if (frame != 0) {
        EngineRuntime()->vas().free(frame);
    }
}

void PersistantEffectsBegin(CGameSprite* pSprite)
{
    if (RulesOn()) {
        pSprite->m_bAllowEffectListCall = FALSE;
    }
}

void PersistantEffectsEnd(CGameSprite* pSprite)
{
    if (RulesOn()) {
        pSprite->m_bAllowEffectListCall = TRUE;
        if (pSprite->field_72A2 > 0) {
            pSprite->ProcessEffectList();
        }
    }
}

// The Lua has a creature's effects processed from the end of its constructor
// on, before it is in an area. A creature that was killed as the party left an
// area dies there: in the original with IWD2EE the pieces of a shattered
// one are then put into no area, which stops the game. The death waits for the
// first pass the engine makes, which is when it comes without IWD2EE.
namespace {
    thread_local int t_forLua = 0;
    thread_local bool t_deathWaits = false;
} // namespace

BOOL ProcessEffectListForLua(CGameSprite* pSprite)
{
    ++t_forLua;
    t_deathWaits = false;
    const BOOL bResult = pSprite->ProcessEffectList();
    if (t_deathWaits) {
        pSprite->field_562C = TRUE; // the engine's next pass is a full one
    }
    --t_forLua;
    return bResult;
}

bool DeathWaits(CGameSprite* pSprite)
{
    if (t_forLua == 0 || pSprite->GetArea() != nullptr) {
        return false;
    }
    t_deathWaits = true;
    return true;
}

bool TimeStandsStill() { return RulesOn() && !g_pBaldurChitin->GetObjectGame()->GetWorldTimer()->m_active; }

// -- game objects

void OnGameObjectAdded(LONG nObjectId)
{
    Call(kAsync, "IEex_Extern_OnGameObjectAdded",
        [&](Runtime&, std::vector<Addr>& a) { a.push_back(static_cast<Addr>(nObjectId)); });
}

void OnGameObjectBeingDeleted(LONG nObjectId)
{
    Call(kAsync, "IEex_Extern_OnGameObjectBeingDeleted",
        [&](Runtime&, std::vector<Addr>& a) { a.push_back(static_cast<Addr>(nObjectId)); });
}

void OnGameObjectsBeingCleaned()
{
    Call(kThisThread, "IEex_Extern_OnGameObjectsBeingCleaned", [](Runtime&, std::vector<Addr>&) {});
}

void OnAfterConstructSprite(CGameSprite* pSprite)
{
    if (!StatsReady()) {
        return;
    }
    ConstructFor(pSprite);
    Call(kThisThread, "IEex_Extern_OnAfterConstructSprite",
        [&](Runtime& r, std::vector<Addr>& a) { a.push_back(ViewOf(r, pSprite)); });
}

void OnPostCreatureHandleEffects(CGameSprite* pSprite)
{
    Call(kThisThread, "IEex_Extern_OnPostCreatureHandleEffects",
        [&](Runtime& r, std::vector<Addr>& a) { a.push_back(ViewOf(r, pSprite)); });
}

void OnPostCreatureProcessEffectList(CGameSprite* pSprite)
{
    Call(kThisThread, "IEex_Extern_OnPostCreatureProcessEffectList",
        [&](Runtime& r, std::vector<Addr>& a) { a.push_back(ViewOf(r, pSprite)); });
}

// -- derived stats

void OnConstructDerivedStats(CDerivedStats* pStats)
{
    // New memory: a key the address had before is another object's.
    std::lock_guard<std::recursive_mutex> lock(g_statsMutex);
    auto it = g_statsKeys.find(pStats);
    if (it != g_statsKeys.end()) {
        if (IsOwnKey(it->second)) {
            g_freeKeys.push_back(it->second);
        }
        g_statsKeys.erase(it);
    }
}

void OnReloadDerivedStats(CDerivedStats* pStats, CGameSprite* pSprite)
{
    if (!StatsReady()) {
        return;
    }
    if (pSprite != nullptr) {
        ConstructFor(pSprite);
    }
    const Addr key = KeyOf(pStats);
    Call(kThisThread, "IEex_Extern_OnReloadDerivedStats", [&](Runtime& r, std::vector<Addr>& a) {
        a.push_back(key);
        a.push_back(ViewOf(r, pSprite));
    });
}

void OnCopyDerivedStats(CDerivedStats* pTo, const CDerivedStats* pFrom)
{
    if (!StatsReady()) {
        return;
    }
    const Addr to = KeyOf(pTo);
    const Addr from = KeyOf(pFrom);
    Call(kThisThread, "IEex_Extern_OnDerivedStatsOperatorEqu", [&](Runtime&, std::vector<Addr>& a) {
        a.push_back(to);
        a.push_back(from);
    });
}

void OnDestructDerivedStats(CDerivedStats* pStats)
{
    Addr key = 0;
    {
        std::lock_guard<std::recursive_mutex> lock(g_statsMutex);
        auto it = g_statsKeys.find(pStats);
        if (it == g_statsKeys.end()) {
            return;
        }
        key = it->second;
        g_statsKeys.erase(it);
        if (IsOwnKey(key)) {
            g_freeKeys.push_back(key);
        }
    }
    // iwd2r_Boot.lua: IEex_Extern_OnDestructDerivedStats, then the entry goes.
    Call(kThisThread, "iwd2r_OnDestructDerivedStats", [&](Runtime&, std::vector<Addr>& a) { a.push_back(key); });
}

// -- summons

bool BypassSummonLimit(CGameEffect* pEffect, CGameSprite* pSummoner)
{
    // nil: the engine's own limit. The function never answers false.
    Addr bypass = 0;
    Call(
        kAsync, "IEex_Extern_OnCheckSummonLimitHook",
        [&](Runtime& r, std::vector<Addr>& a) {
            a.push_back(r.vas().view_of(pEffect));
            a.push_back(ViewOf(r, pSummoner));
        },
        &bypass);
    return bypass != 0;
}

bool OnAddSummonToLimit(CGameEffect* pEffect, CGameSprite* pSummoner, CGameSprite* pSummoned)
{
    Addr uncounted = 0;
    Call(
        kAsync, "IEex_Extern_OnAddSummonToLimitHook",
        [&](Runtime& r, std::vector<Addr>& a) {
            a.push_back(r.vas().view_of(pEffect));
            a.push_back(ViewOf(r, pSummoner));
            a.push_back(ViewOf(r, pSummoned));
        },
        &uncounted);
    return uncounted != 0;
}

// -- actions

void OnSetCurrAction(CGameSprite* pSprite)
{
    NoteOrder(*pSprite);
    Call(kThisThread, "IEex_Extern_CGameSprite_SetCurrAction",
        [&](Runtime& r, std::vector<Addr>& a) { a.push_back(ViewOf(r, pSprite) + 0x476); });
}

// -- the record screen

void CorrectRecord(CScreenCharacter* pScreen, CGameSprite* pSprite, CUIControlTextDisplay* pText)
{
    Runtime* rt = EngineRuntime();
    const int which = Runtime::thread() == 2 ? 1 : 0;
    if (rt == nullptr || !RulesOn() || (which == 1 && !AsyncReady()) || pText->m_plstStrings->IsEmpty()) {
        return;
    }
    CTypedPtrList<CPtrList, CDisplayString*>& lines = *pText->m_plstStrings;
    // A Lua string: every byte that is no letter, digit or blank by number.
    std::string text;
    for (POSITION pos = lines.GetHeadPosition(); pos != NULL;) {
        const CString& sLine = lines.GetNext(pos)->GetString();
        for (int i = 0; i < sLine.GetLength(); i++) {
            const unsigned char c = static_cast<unsigned char>(sLine[i]);
            char number[8];
            std::snprintf(number, sizeof(number), "\\%03d", c == '\n' ? ' ' : c);
            text += std::isalnum(c) != 0 || c == ' ' ? std::string(1, static_cast<char>(c)) : number;
        }
        text += "\\n";
    }
    std::string results;
    bool ok = false;
    rt->enter(which, [&] {
        const Addr screen = rt->vas().view_of(pScreen);
        const Addr sprite = ViewOf(*rt, pSprite);
        ok = rt->eval(which, "iwd2r_RecordLines(" + std::to_string(screen) + "," + std::to_string(sprite) + ",0,\"" + text + "\")", &results);
    });
    if (!ok) {
        return;
    }
    CSingleLock lock(&(pText->field_A8E), FALSE);
    lock.Lock(INFINITE);
    std::istringstream in(results);
    std::string result;
    for (POSITION pos = lines.GetHeadPosition(); pos != NULL && std::getline(in, result);) {
        const POSITION at = pos;
        CDisplayString* pLine = lines.GetNext(pos);
        if (result == "-" && lines.GetCount() > 1) {
            for (POSITION other = lines.GetHeadPosition(); other != NULL;) {
                const POSITION own = other;
                CDisplayString* pOther = lines.GetNext(other);
                if (pOther->m_posBoss == at) {
                    pOther->m_posBoss = own;
                }
            }
            lines.RemoveAt(at);
            delete pLine;
        } else if (!result.empty() && result[0] == '+') {
            pLine->GetString() = result.c_str() + 1;
        }
    }
    lock.Unlock();
}

// -- projectiles

namespace {

    // The next DecodeProjectile call's caller, and the calls that are running,
    // innermost first. Projectiles are made on the game thread only.
    DWORD g_nCaller = 0;
    CGameObject* g_pCallerOwner = nullptr;
    CGameObject* g_pCallerParent = nullptr;
    ProjectileDecode* g_pDecode = nullptr;

    // Where the Lua looks for the caster and the parent projectile: offsets
    // from DecodeProjectile's return address up the exe's stack, by who
    // called it (IEex_DecodeProjectileSources in IEex_Projectile_State.lua).
    struct CallerFrame {
        DWORD nReturn;
        Addr nOwner;
        Addr nParent;
    };
    const CallerFrame kCallerFrames[] = {
        { 0x56A7B1, 0x20, 0 }, // opcode 430: its local, the source's share
        { 0x530AC8, 0x18, 0 }, // a barrage: ebp, the outer call's own argument
        { 0x5702EB, 0xDC, 0x10 }, // an explosion: edi, the area projectile
        { 0x52D6D2, 0, 0x14 }, // an exploding projectile: esi
        { 0x57180D, 0x24, 0x1C }, // 0x5716B0: its local, the source's share; edi
    };
    const std::uint32_t kFrameSize = 0xE0;

    // The object's own class (view_of follows a pointer's dynamic type).
    Addr ViewOfObject(Runtime& r, CGameObject* pObject)
    {
        return pObject == nullptr ? 0 : r.vas().view_of(pObject);
    }

} // namespace

void ProjectileCaller(DWORD nReturn, CGameObject* pOwner, CGameObject* pParent)
{
    if (Runtime::thread() == 2) {
        g_nCaller = nReturn;
        g_pCallerOwner = pOwner;
        g_pCallerParent = pParent;
    }
}

ProjectileProbe::ProjectileProbe(CGameSprite* pSprite, const char* sSpell, BYTE nClass, BYTE nDomain, BYTE nLevel)
{
    // The Lua has its strings out of its own memory.
    Addr text = 0;
    Call(kAsync, "iwd2r_ProbeBegin", [&](Runtime& r, std::vector<Addr>& a) {
        const std::string spell = sSpell;
        text = r.vas().alloc(static_cast<std::uint32_t>(spell.size()) + 1, RegionKind::Heap, "a spell's name");
        for (std::size_t n = 0; n <= spell.size(); n++) {
            r.vas().write8(text + static_cast<Addr>(n), static_cast<std::uint8_t>(spell.c_str()[n]));
        }
        a = { ViewOf(r, pSprite), text, nClass, nDomain, nLevel };
    });
    if (text != 0) {
        EngineRuntime()->vas().free(text);
    }
    ProjectileCaller(*sSpell != '\0' ? 0x7443A4 : 0x747B12);
}

ProjectileProbe::~ProjectileProbe()
{
    ProjectileCaller(0);
    Call(kAsync, "iwd2r_ProbeEnd", [](Runtime&, std::vector<Addr>&) {});
}

ProjectileDecode::~ProjectileDecode()
{
    if (m_bBegun) {
        g_pDecode = m_pOuter;
    }
}

void ProjectileDecode::Begin(WORD* pType, CGameAIBase* pBase)
{
    if (Runtime::thread() != 2) {
        return;
    }
    m_nReturn = g_nCaller;
    m_nAsked = *pType;
    m_pOwner = g_pCallerOwner;
    m_pParent = g_pCallerParent;
    m_pBase = pBase;
    m_pOuter = g_pDecode;
    m_bBegun = true;
    ProjectileCaller(0);
    g_pDecode = this;

    if (m_nReturn == 0x530AC8 && m_pOuter != nullptr) {
        m_pOwner = m_pOuter->m_pBase;
    }
    if (m_nReturn == 0x5702EB) {
        // The exe's stack holds, 0xDC bytes up in CScreenWorld's update, the
        // party member it looked at last. Meant is the caster (the Lua's own
        // comment there): the area projectile's source.
        const LONG nSource = static_cast<CProjectile*>(m_pParent)->m_sourceId;
        CGameObjectArray* pArray = g_pBaldurChitin->GetObjectGame()->GetObjectArray();
        if (pArray->GetShare(nSource, CGameObjectArray::THREAD_ASYNCH, &m_pOwner, INFINITE) == CGameObjectArray::SUCCESS) {
            pArray->ReleaseShare(nSource, CGameObjectArray::THREAD_ASYNCH, INFINITE);
        } else {
            m_pOwner = nullptr;
        }
    }
    Call("IEex_Extern_OnProjectileDecode", nullptr, pType);
}

void ProjectileDecode::End(CProjectile* pProjectile, WORD nType)
{
    if (m_bBegun && pProjectile != nullptr) {
        Call("IEex_Extern_OnPostProjectileCreation", pProjectile, &nType);
        NoteProjectile(pProjectile, m_nReturn, m_nAsked);
    }
}

void ProjectileDecode::Call(const char* sFunction, CProjectile* pProjectile, WORD* pType)
{
    Addr frame = 0;
    const bool ok = iwd2ee::Call(kAsync, sFunction, [&](Runtime& r, std::vector<Addr>& a) {
        auto& v = r.vas();
        frame = v.alloc(kFrameSize, RegionKind::Heap, "CProjectile::DecodeProjectile's stack");
        v.write32(frame, m_nReturn);
        v.write32(frame + 0x4, *pType);
        v.write32(frame + 0x8, ViewOfObject(r, m_pBase));
        for (const CallerFrame& f : kCallerFrames) {
            if (f.nReturn == m_nReturn) {
                if (f.nOwner != 0) {
                    v.write32(frame + f.nOwner, ViewOfObject(r, m_pOwner));
                }
                if (f.nParent != 0) {
                    v.write32(frame + f.nParent, ViewOfObject(r, m_pParent));
                }
            }
        }
        if (pProjectile != nullptr) {
            // The Lua remembers a projectile's metamagic by its address.
            a.push_back(ViewOfObject(r, pProjectile));
            v.keep(a.back());
        }
        a.push_back(frame);
    });
    if (frame != 0) {
        if (ok) {
            *pType = static_cast<WORD>(EngineRuntime()->vas().read32(frame + 0x4));
        }
        EngineRuntime()->vas().free(frame);
    }
}

void OnAddEffectToProjectile(CProjectile* pProjectile, CGameEffect* pEffect)
{
    if (Runtime::thread() != 2) {
        return;
    }
    Addr frame = 0;
    // The Lua may ask to keep the effect out; it never does (its one return
    // is false), so there is no answer here.
    Call(kAsync, "IEex_Extern_OnAddEffectToProjectile", [&](Runtime& r, std::vector<Addr>& a) {
        frame = r.vas().alloc(0x8, RegionKind::Heap, "CPtrList::AddTail's stack");
        r.vas().write32(frame + 0x4, r.vas().view_of(pEffect));
        a.push_back(ViewOfObject(r, pProjectile) + 0x7E);
        a.push_back(frame);
    });
    if (frame != 0) {
        EngineRuntime()->vas().free(frame);
    }
    NoteProjectileEffect(pProjectile, pEffect);
}

void OnRemoveEffect(POSITION pos)
{
    if (EngineRuntime() != nullptr) {
        EngineRuntime()->vas().object_gone(reinterpret_cast<const void*>(pos), nullptr);
    }
}

void OnDeleteEffect(CGameEffect* pEffect)
{
    if (EngineRuntime() != nullptr) {
        static const iwd2r::ieex::ClassInfo* const pClass = iwd2r::ieex::find_class_named("CGameEffect");
        EngineRuntime()->vas().object_gone(pEffect, pClass);
    }
}

// -- feats

UINT g_nFeats = 75;
BYTE g_nVisibleDelay = 7;

namespace {
    // Asks the Lua; *pValue keeps what the patch answers after a Lua error.
    // False: the engine's own function runs, for this one call when the Lua
    // asked for it, or because no rules are on.
    template <class T>
    bool AskFeat(const char* name, std::initializer_list<Addr> args, CGameSprite* pSprite, bool bSprite, T* pValue)
    {
        if (t_originalFeat) {
            t_originalFeat = false;
            return false;
        }
        if (EngineRuntime() == nullptr || !RulesOn() || !AsyncReady() || (bSprite && pSprite == nullptr)) {
            return false;
        }
        Addr value = static_cast<Addr>(*pValue);
        Call(
            kThisThread, name,
            [&](Runtime& r, std::vector<Addr>& a) {
                if (bSprite) {
                    a.push_back(ViewOf(r, pSprite));
                }
                a.insert(a.end(), args);
            },
            &value);
        *pValue = static_cast<T>(value);
        return true;
    }

    bool FeatTaken(CGameSprite* pSprite, UINT nFeat)
    {
        static_assert(offsetof(CCreatureFileHeader, field_1C4) == offsetof(CCreatureFileHeader, m_feats) + 12,
            "the feats' fourth dword");
        const DWORD* pFeats = pSprite->m_baseStats.m_feats;
        DWORD nBits = 0;
        if (nFeat < 96) {
            nBits = pFeats[nFeat / 32];
        } else if (nFeat < MAX_FEATS) {
            std::memcpy(&nBits, pSprite->m_baseStats.field_1C4, sizeof(nBits));
        }
        return (nBits >> (nFeat % 32) & 1) != 0;
    }
}

bool SetFeatCount(CGameSprite* pSprite, UINT nFeat, INT nCount)
{
    INT nNone = 0;
    return AskFeat("IEex_Extern_SetSpriteFeatCountHook", { nFeat, static_cast<Addr>(nCount) }, pSprite, true, &nNone);
}

bool GetFeatCount(CGameSprite* pSprite, UINT nFeat, INT* pCount)
{
    *pCount = 0;
    if (!t_originalFeat && EngineRuntime() != nullptr && RulesOn() && AsyncReady() && !FeatTaken(pSprite, nFeat)) {
        return true; // what the Lua's first lines answer; the engine asks often
    }
    return AskFeat("IEex_Extern_GetSpriteFeatCountHook", { nFeat }, pSprite, true, pCount);
}

bool GetFeatMaxPips(UINT nFeat, INT* pMax)
{
    *pMax = 1;
    return AskFeat("IEex_Extern_GetFeatMaxPipsHook", { nFeat }, nullptr, false, pMax);
}

bool MeetsFeatRequirements(CGameSprite* pSprite, UINT nFeat, INT bUseBase, BOOL* pMeets)
{
    *pMeets = FALSE;
    return AskFeat("IEex_Extern_GetSpriteMeetsFeatRequirementsHook", { nFeat, static_cast<Addr>(bUseBase) },
        pSprite, true, pMeets);
}

bool FeatIncrementable(CGameSprite* pSprite, UINT nFeat, INT bCheckOnePip, BOOL* pIncrementable)
{
    *pIncrementable = FALSE;
    return AskFeat("IEex_Extern_GetFeatIncrementableHook", { nFeat, static_cast<Addr>(bCheckOnePip) }, pSprite,
        true, pIncrementable);
}

bool FeatStringHasCount(UINT nFeat)
{
    BOOL bHasCount = FALSE;
    return AskFeat("IEex_Extern_GetFeatStringHasCountHook", { nFeat }, nullptr, false, &bHasCount) && bHasCount;
}

void OnFeatsTaken(CGameSprite* pSprite, CCreatureFileHeader* pOldBaseStats, CDerivedStats* pOldDerivedStats)
{
    Call(kAsync, "IEex_Extern_FeatHook", [&](Runtime& r, std::vector<Addr>& a) {
        a.push_back(ViewOf(r, pSprite));
        a.push_back(r.vas().view_of(pOldBaseStats));
        a.push_back(r.vas().view_of(pOldDerivedStats));
    });
}

bool RunConsoleLine(const CString& sLine)
{
    Runtime* rt = EngineRuntime();
    if (rt == nullptr || !RulesOn()) {
        return false;
    }
    Addr line = 0;
    Call(kAsync, "iwd2r_ConsoleLine", [&](Runtime& r, std::vector<Addr>& a) {
        const std::size_t size = static_cast<std::size_t>(sLine.GetLength()) + 1;
        line = r.vas().alloc(size, RegionKind::Heap, "the console's line");
        r.vas().write_bytes(line, static_cast<LPCSTR>(sLine), size);
        a.push_back(line);
    });
    if (line != 0) {
        rt->vas().free(line);
    }
    return true;
}

// -- items

bool CheckItemUsable(CGameSprite* pSprite, CItem* pItem, STRREF* pError, BOOL* pUsable)
{
    if (t_originalUsable) {
        t_originalUsable = false; // this one call is the engine's own
        return false;
    }
    Runtime* rt = EngineRuntime();
    if (rt == nullptr || !RulesOn() || pItem == nullptr || pSprite == nullptr) {
        return false;
    }
    Addr usable = 1; // what the patch answers after a Lua error
    Addr error = 0;
    if (Call(
            kThisThread, "IEex_Extern_CheckItemUsable",
            [&](Runtime& r, std::vector<Addr>& a) {
                error = r.vas().alloc(4, RegionKind::Heap, "STRREF");
                r.vas().write32(error, static_cast<std::uint32_t>(-1));
                a.push_back(ViewOf(r, pSprite));
                a.push_back(r.vas().view_of(pItem));
                a.push_back(error);
            },
            &usable)) {
        *pError = rt->vas().read32(error);
    }
    if (error != 0) {
        rt->vas().free(error);
    }
    *pUsable = usable != 0 ? TRUE : FALSE;
    return true;
}

bool CheckSwapItem(CGameSprite* pSprite, CItem* pItem, STRREF* pError, BOOL* pResult, BOOL* pDone)
{
    BOOL bUsable = TRUE;
    STRREF strError = static_cast<STRREF>(-1);
    if (!CheckItemUsable(pSprite, pItem, &strError, &bUsable)) {
        return false;
    }
    if (!bUsable) {
        *pError = strError;
        *pResult = FALSE;
        *pDone = TRUE;
    }
    return true;
}

// -- the action bar

// SelectToolbar's own branch for player characters, for every creature.
bool SelectCustomToolbar(CInfGame* pGame, CGameSprite* pSprite)
{
    if (!RulesOn()) {
        return false;
    }
    pGame->m_cButtonArray.UpdateCustomizableButtonTypes(pSprite->field_3D14);
    pGame->m_cButtonArray.UpdateSelectedWeaponSet(pSprite->m_nWeaponSet);
    pGame->m_cButtonArray.SetState(114, 0);
    return true;
}

void ClearActionbar(CGameSprite* pSprite)
{
    if (RulesOn()) {
        for (int& nButton : pSprite->field_3D14) {
            nButton = 100;
        }
    }
}

void ResetActionbar(CGameSprite* pSprite)
{
    // The patch forces the class's buttons after a Lua error as well.
    Addr force = 0;
    if (EngineRuntime() == nullptr || !RulesOn()) {
        return;
    }
    const bool ok = Call(
        kThisThread, "IEex_Extern_ShouldForceDefaultButtons",
        [&](Runtime& r, std::vector<Addr>& a) { a.push_back(ViewOf(r, pSprite)); }, &force);
    if (!ok || force != 0) {
        // ResetQuickSlots fills the empty ones.
        for (int& nButton : pSprite->field_3D14) {
            nButton = 0;
        }
    }
}

bool RestrictActionbar(CGameSprite* pSprite, INT nButtonType)
{
    Addr restricted = 0;
    Call(
        kThisThread, "IEex_Extern_RestrictCreatureActionbar",
        [&](Runtime& r, std::vector<Addr>& a) {
            a.push_back(ViewOf(r, pSprite));
            a.push_back(static_cast<Addr>(nButtonType));
        },
        &restricted);
    return restricted != 0;
}

} // namespace iwd2ee

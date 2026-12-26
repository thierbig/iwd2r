#ifndef IWD2EESEAM_H_
#define IWD2EESEAM_H_

// IWD2EE seams (docs/iwd2ee.md). A seam is the one place where an iwd2r
// function does what IEex's patch does at an exe address: IEex writes a
// jump at EXE_ADDR (the Lua patch file and line in LUA_SITE, at IWD2EE
// 60de546) and iwd2r calls the same handler at the matching point of the
// recovered function.
//
// Every use sits in its own `#ifdef IWD2R_IWD2EE` ... `#endif` block with
// no #else, so the default (vanilla) build compiles none of it and the
// evidence check and structural parity see the function unchanged
// (tools/check_evidence.py without_iwd2ee):
//
//     #ifdef IWD2R_IWD2EE
//         IWD2EE_SEAM(0x73EA38, "IEex_Opcode_Patch.lua:18", iwd2ee::OnWeaponDamage(...));
//     #endif
//
// With the option ON, a seam is one load of g_iwd2eeActive and one branch;
// the call only runs once an IWD2EE install was found.

#ifdef IWD2R_IWD2EE

class CGameEffect;
class CGameSprite;

namespace iwd2ee {

// Set once at start-up (DetectInstall) when the game folder is an IWD2EE
// install and IWD2R_IWD2EE_LUA is not "off". Without it no Lua starts.
inline bool g_iwd2eeActive = false;

// The handlers, in ieex/engine_host.cpp.

// After the data folder is known: looks for IWD2EE's Lua in it.
void DetectInstall();
// The resource manager is up, the CInfGame not yet made: starts the sync
// Lua state and runs IEex_Extern_Stage0Startup and Stage1Startup.
void OnBeforeGameObject();
// CBaldurChitin::Init is done: IEex_Extern_Stage2Startup.
void OnInitDone();
// Before the game thread is created: makes the async Lua state.
void OnGameThreadCreate();
// The game thread's first act.
void OnGameThreadStart();
// Opcode 500's ApplyEffect: the async state's function named by m_res, with
// the effect and the creature.
void InvokeLua(CGameEffect* pEffect, CGameSprite* pSprite);

} // namespace iwd2ee

#define IWD2EE_SEAM(EXE_ADDR, LUA_SITE, ...)                          \
    do {                                                              \
        static_assert((EXE_ADDR) >= 0x400000 && (EXE_ADDR) < 0x900000, \
            "IWD2EE_SEAM: exe address outside iwd2.exe .text");       \
        static_assert(sizeof(LUA_SITE) > 1,                           \
            "IWD2EE_SEAM: name the Lua site");                        \
        if (::iwd2ee::g_iwd2eeActive) {                               \
            __VA_ARGS__;                                              \
        }                                                             \
    } while (0)

#endif // IWD2R_IWD2EE

#endif // IWD2EESEAM_H_

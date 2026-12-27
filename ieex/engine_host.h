#ifndef IWD2R_IEEX_ENGINE_HOST_H
#define IWD2R_IEEX_ENGINE_HOST_H

// What engine_rules.cpp (the rules' seam handlers) needs from engine_host.cpp.
#include <cstdint>
#include <functional>
#include <string>
#include <vector>

#include "ieex/runtime.h"

#include "mfc.h"

class CGameEffect;
class CProjectile;

namespace iwd2ee {

// The running runtime, or nullptr before it is up. The game thread's state
// exists from OnGameThreadCreate on.
iwd2r::ieex::Runtime* EngineRuntime();
bool AsyncReady();
// Opcode 500's (and 502's) function `name` is switched on; logs it as called
// or inert.
bool FunctionReady(const std::string& name, const char* opcode);
// The Lua's own CheckIfSpriteCanUseItem call is running on this thread: the
// seam at the function's entry stands aside.
extern thread_local bool t_originalUsable;
// The same for the four feat functions.
extern thread_local bool t_originalFeat;
// For tests: whether the condition, in a dialog's words, holds for the object
// ("true", "false" or, with false returned, what is wrong with it).
bool ConditionHolds(LONG nObject, const std::string& condition, std::string* answer);
// For tests: the object does what a dialog's reply with these actions makes
// it do.
bool GiveActions(LONG nObject, const std::string& actions, std::string* answer);
// Writes every creature of the visible area and the party to a JSON file:
// the plain values of CGameSprite and its stats under their C++ names, and
// its two effect lists (engine_dump.cpp). It reads the engine's memory, not
// the Lua's views. tools/iwd2ee_rules.py compares two of them.
void DumpCreatures(const std::string& path);
// For that file: a projectile was made for the caller with the exe's return
// address nReturn, which asked for type nAsked; an effect joins its list.
void NoteProjectile(const CProjectile* pProjectile, DWORD nReturn, WORD nAsked);
void NoteProjectileEffect(const CProjectile* pProjectile, const CGameEffect* pEffect);

} // namespace iwd2ee

#endif

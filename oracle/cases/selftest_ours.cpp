// Calls into our engine objects linked into the runner (selftest_ours.h).
#include "oracle/cases/selftest_ours.h"

#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "IcewindMisc.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif
#include "msvc_rand.h"

namespace selftest_ours {

int SeededRoll(unsigned int seed, int nRolls, int nSides)
{
    iwd2r_srand(seed);
    return IcewindMisc::Roll(nRolls, nSides);
}

int NextRand()
{
    return iwd2r_rand();
}

} // namespace selftest_ours

#ifndef ATOMICADD_H_
#define ATOMICADD_H_

#include "mfc.h"

#ifdef _MSC_VER
#include <intrin.h>
#endif

// Adds nDelta to a count both threads change, and returns the count after the
// change. The counts stay plain INTs so their type and layout match the exe,
// which uses a plain inc or dec.
inline INT AtomicAdd(INT& nCount, INT nDelta)
{
#ifdef _MSC_VER
    return _InterlockedExchangeAdd(reinterpret_cast<volatile long*>(&nCount), nDelta) + nDelta;
#else
    return __atomic_add_fetch(&nCount, nDelta, __ATOMIC_SEQ_CST);
#endif
}

#endif /* ATOMICADD_H_ */

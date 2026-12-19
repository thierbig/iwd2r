#include "win_types.h"

extern const GUID GUID_NULL = { 0, 0, 0, { 0, 0, 0, 0, 0, 0, 0, 0 } };

// MFC's release-build validity check: any non-null address is valid (the
// exe's MFC copy at 0x7FB089 is a real out-of-line function). Defined here
// rather than inline in mfc.h so the optimizer cannot delete calls whose
// result is unused -- DumpAll's four per-entry validate loops (exe
// 0x785FB0, calls at 0x785FCE/0x785FF9/0x786021/0x786049) are observable
// behavior.
BOOL AfxIsValidAddress(const void* address, UINT bytes, BOOL readWrite)
{
    (void)bytes;
    (void)readWrite;
    return address != NULL ? TRUE : FALSE;
}

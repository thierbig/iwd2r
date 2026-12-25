#ifndef IWD2R_COMPAT_CODE_PAGE_CASE_H
#define IWD2R_COMPAT_CODE_PAGE_CASE_H

namespace compat {

// Fills both 256-entry tables from the system's ANSI code page. Windows only:
// it has a file of its own because <windows.h> and win_types.h cannot meet.
bool LoadCodePageCase(unsigned char* upper, unsigned char* lower);

} // namespace compat

#endif

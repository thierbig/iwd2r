#include "compat/code_page_case.h"

#ifdef _WIN32

#include <windows.h>

bool compat::LoadCodePageCase(unsigned char* upper, unsigned char* lower)
{
    const UINT nCodePage = GetACP();
    CPINFO info;
    if (!GetCPInfo(nCodePage, &info))
        return false;

    for (int n = 0; n < 256; ++n) {
        upper[n] = static_cast<unsigned char>(n);
        lower[n] = static_cast<unsigned char>(n);
    }

    // NOTE: The original maps the pairs of a double-byte code page through
    // LCMapString; ours maps ASCII only there, as it always did.
    for (int n = 1; n < (info.MaxCharSize == 1 ? 256 : 128); ++n) {
        const char c = static_cast<char>(n);
        wchar_t wc;
        WORD wType = 0;
        if (MultiByteToWideChar(nCodePage, 0, &c, 1, &wc, 1) != 1
            || !GetStringTypeW(CT_CTYPE1, &wc, 1, &wType)
            || (wType & (C1_UPPER | C1_LOWER)) == 0) {
            continue;
        }

        const bool bUpper = (wType & C1_UPPER) != 0;
        wchar_t wcMapped;
        char cMapped;
        if (LCMapStringW(0, bUpper ? LCMAP_LOWERCASE : LCMAP_UPPERCASE, &wc, 1, &wcMapped, 1) == 1
            && WideCharToMultiByte(nCodePage, 0, &wcMapped, 1, &cMapped, 1, nullptr, nullptr) == 1) {
            (bUpper ? lower : upper)[n] = static_cast<unsigned char>(cMapped);
        }
    }
    return true;
}

#endif

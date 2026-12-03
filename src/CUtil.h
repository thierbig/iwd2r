#ifndef CUTIL_H_
#define CUTIL_H_

#include "mfc.h"

class CVidFont;

class CUtil {
public:
    static int Compress(BYTE* pDest, DWORD* nDestSize, const BYTE* pSrc, DWORD nSrcSize, int nLevel);
    static int Uncompress(BYTE* dest, DWORD* destLen, const BYTE* source, DWORD sourceLen);
    // NOTE: __declspec(noreturn) is a project-wide codegen convenience (many
    // assert-only ported arms have no return after the call and would fail
    // MSVC C4716 without it), though the exe's UtilAssert 0x780C00 does
    // return to its caller. Call sites that must emit a post-assert tail
    // like the exe (e.g. CResCHR::Parse 0x402411 falls through to 0x40241B)
    // go through a local non-noreturn alias instead (see CResCHR.cpp).
    __declspec(noreturn) static void UtilAssert(int nLineNumber, const char* szFileName, const char* pExp, const char* pText);
    static LONG UtilRandInt(LONG nRange, LONG nWeight);
    static int GetCurrentBitsPerPixels();
    static BYTE SplitString(CVidFont* pTextFont, const CString& sSource, WORD nLineLength, BYTE nMaxStrings, CString* pStringsOut, BOOL bDivideWords, BOOL bDemanded, BOOL bCheckRemainderForNewLine, WORD nSuggestedSplitLength);
    static int Find(const CString& sString, char ch, int start);
    static int FindOneOf(const CString& sString, const CString& sSeparators, int start);
    static void MakeReverse(CString& sString);
    static BOOL IsDBCSTrailByte(const CString& sString, int end);
    static void TrimLeft(CString& sString);
    static void TrimRight(CString& sString);
    static DWORD RotateFieldRight(DWORD nValue, BYTE nBits, BYTE nLowBits);

    static CCriticalSection ZLIB_CRITICAL_SECTION;
};

#define UTIL_ASSERT(cond)                                   \
    if (!(cond)) {                                          \
        CUtil::UtilAssert(__LINE__, __FILE__, #cond, NULL); \
    }

#define UTIL_ASSERT_MSG(cond, text)                         \
    if (!(cond)) {                                          \
        CUtil::UtilAssert(__LINE__, __FILE__, #cond, text); \
    }

#endif /* CUTIL_H_ */

#ifndef CUTIL_H_
#define CUTIL_H_

#include "mfc.h"

class CVidFont;

class CUtil {
public:
    static int Compress(BYTE* pDest, DWORD* nDestSize, const BYTE* pSrc, DWORD nSrcSize, int nLevel);
    static int Uncompress(BYTE* dest, DWORD* destLen, const BYTE* source, DWORD sourceLen);
    // NOT __declspec(noreturn), even though the body ends in abort() (the
    // exe's tail-jumps to the CRT abort pattern at 0x7E9BB9): the exe's
    // callers were compiled without knowing that and keep their
    // continuation (0x5CE0EB FXBltFrom falls through to its FXBltToBack
    // tail), while the attribute made MSVC emit int3 after every call.
    static void UtilAssert(int nLineNumber, const char* szFileName, const char* pExp, const char* pText);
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

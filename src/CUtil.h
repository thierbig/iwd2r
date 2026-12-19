#ifndef CUTIL_H_
#define CUTIL_H_

#include "mfc.h"

class CVidFont;

class CUtil {
public:
    static int Compress(BYTE* pDest, DWORD* nDestSize, const BYTE* pSrc, DWORD nSrcSize, int nLevel);
    static int Uncompress(BYTE* dest, DWORD* destLen, const BYTE* source, DWORD sourceLen);
    // Not __declspec(noreturn): the exe's callers carry fallthrough code
    // after the call (0x79C704 call 0x780C00; 0x79C708 add esp,0x10;
    // 0x79C70C mov eax,[esi+0x118] / pop esi / ret) and VC6 could not even
    // mark a function noreturn.  With noreturn MSVC elides the
    // continuation at every fired-assert site and the emu differential
    // dead-ends where the exe returns to the caller.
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

#include "CUtil.h"

#include <mutex>
#include <set>
#include <string>

#include <zlib.h>

#include "CChitin.h"
#include "CVidFont.h"

// #guess
// 0x8FB8E8
CCriticalSection CUtil::ZLIB_CRITICAL_SECTION;

// 0x780AD0
int CUtil::Compress(BYTE* pDest, DWORD* nDestSize, const BYTE* pSrc, DWORD nSrcSize, int nLevel)
{
    CSingleLock compressionLock(&ZLIB_CRITICAL_SECTION, FALSE);
    compressionLock.Lock(INFINITE);

    // The exe passes nDestSize straight through to the zlib worker
    // (arg re-push dance 0x780b0c-24, call FUN_7c8830 0x780b25): zlib
    // reads and writes *nDestSize itself; no local copy.
    // The exe hands its DWORD* straight to zlib (uLongf is 4 bytes on
    // Win32); on LP64 uLongf is 8 bytes, so marshal through a temporary
    // instead of writing past the caller's DWORD; where uLongf is 4 bytes
    // (Win32, Win64) the pointer goes straight through, as in the exe.
    int err;
    if constexpr (sizeof(uLongf) == sizeof(DWORD)) {
        err = compress2(pDest, reinterpret_cast<uLongf*>(nDestSize), pSrc, nSrcSize, nLevel);
    } else {
        uLongf nDestLen = *nDestSize;
        err = compress2(pDest, &nDestLen, pSrc, nSrcSize, nLevel);
        *nDestSize = static_cast<DWORD>(nDestLen);
    }

    compressionLock.Unlock();

    return err;
}

// 0x780B60
int CUtil::Uncompress(BYTE* dest, DWORD* destLen, const BYTE* source, DWORD sourceLen)
{
    CSingleLock decompressionLock(&ZLIB_CRITICAL_SECTION, FALSE);
    decompressionLock.Lock(INFINITE);

    // The exe retries a failed call up to three times with the same
    // arguments, the lock held throughout (attempt counter edi inc'd
    // after the call 0x780bba, `test esi,esi; je` success exit 0x780bbb-d,
    // `cmp edi,3; jb` back to the arg re-reads 0x780bbf-c2).
    int err;
    int attempts = 0;
    do {
        // Same LP64 marshalling as Compress; write back each attempt so a
        // retry sees what zlib left in *destLen, as the exe's does.
        if constexpr (sizeof(uLongf) == sizeof(DWORD)) {
            err = uncompress(dest, reinterpret_cast<uLongf*>(destLen), source, sourceLen);
        } else {
            uLongf nDestLen = *destLen;
            err = uncompress(dest, &nDestLen, source, sourceLen);
            *destLen = static_cast<DWORD>(nDestLen);
        }
        ++attempts;
    } while (err != 0 && attempts < 3);

    decompressionLock.Unlock();

    return err;
}

// 0x780C00
void CUtil::UtilAssert(int nLineNumber, const char* szFileName, const char* pExp, const char* pText)
{
    // NOTE: Portability: the original takes the name after the last '\\'
    // only; GCC and Clang spell __FILE__ with '/', where that would be a bad
    // pointer, so the last separator of either kind is used.
    const char* fileName = strrchr(szFileName, '\\');
    const char* slash = strrchr(szFileName, '/');
    if (fileName == NULL || (slash != NULL && slash > fileName)) {
        fileName = slash;
    }
    fileName = fileName != NULL ? fileName + 1 : szFileName;
    // NOTE: Parity 0x780C62: the original passes the RAW pText to ShutDown
    // (mov ebx,[esp+0x424] 0x780C15; push ebx 0x780C62) -- the "no msg."
    // substitution feeds sprintf only (mov eax,ebx / mov eax,"no msg."
    // 0x780C24..0x780C28; push eax 0x780C3B).  Substitute into a local and
    // keep the caller's pointer, possibly NULL, for ShutDown.
    const char* pMsgText = pText != NULL ? pText : "no msg.";

    char buffer[1024];
    sprintf(buffer, "ASSERTION FAILED!\nFile: %s\nLine: %d\n\nExp: %s\n\nMsg: %s\nRun Debugger?", fileName, nLineNumber, pExp, pMsgText);

#ifndef _WIN32
    // iwd2r: in the log before the shutdown, which may still fail.
    fprintf(stderr, "iwd2r: assertion failed: %s:%d: %s (%s)\n", fileName, nLineNumber, pExp, pMsgText);
    fflush(stderr);
#endif

    g_pChitin->SuspendThreads();
    g_pChitin->ShutDown(nLineNumber, fileName, pText);

    abort();
}

void CUtil::LogOnce(const CString& sLine)
{
    static std::mutex mutex;
    static std::set<std::string> written;

    std::lock_guard<std::mutex> lock(mutex);
    if (written.insert(static_cast<LPCTSTR>(sLine)).second) {
        fprintf(stderr, "iwd2r: %s\n", static_cast<LPCTSTR>(sLine));
    }
}

// 0x780C80
LONG CUtil::UtilRandInt(LONG nRange, LONG nWeight)
{
    LONG nValue = nWeight + ((nRange * rand()) >> 15);

    if (nValue >= nRange) {
        nValue = nRange - 1;
    }

    if (nValue < 0) {
        nValue = 0;
    }

    return nValue;
}

// 0x780CB0
int CUtil::GetCurrentBitsPerPixels()
{
    HDC dc = GetDC(NULL);
    int bpp = GetDeviceCaps(dc, PLANES) * GetDeviceCaps(dc, BITSPIXEL);
    ReleaseDC(NULL, dc);
    return bpp;
}

// 0x780CF0
BYTE CUtil::SplitString(CVidFont* pTextFont, const CString& sSource, WORD nLineLength, BYTE nMaxStrings, CString* pStringsOut, BOOL bDivideWords, BOOL bDemanded, BOOL bCheckRemainderForNewLine, WORD nSuggestedSplitLength)
{
    if (sSource.Compare("") == 0) {
        return 0;
    }

    if (pStringsOut == NULL || nMaxStrings == 0 || nLineLength == 0) {
        return 0;
    }

    if (!bDemanded) {
        if (pTextFont->pRes->Demand() == NULL) {
            return 0;
        }
    }

    pStringsOut[0] = sSource;
    for (BYTE nNext = 1; nNext < nMaxStrings; nNext++) {
        pStringsOut[nNext] = "";
    }

    BYTE nCurrentLine = 0;
    while (nCurrentLine < nMaxStrings) {
        if (pStringsOut[nCurrentLine].IsEmpty()) {
            break;
        }

        int nSpace = -1;
        int nIndex = 0;
        while (nIndex < pStringsOut[nCurrentLine].GetLength()) {
            char ch = pStringsOut[nCurrentLine][nIndex];
            int nNext = nIndex;

            // With Double Byte Character Support a lead byte takes its trail
            // byte with it: the pair is measured as one unit and the trail
            // byte is never tested for a line break (0x780DF8-0x780E25).
            if (g_pChitin->field_1A0 != 0 && IsDBCSLeadByte(ch)) {
                nNext++;
            } else {
                if (ch == '\n' || ch == '\r') {
                    if (nCurrentLine + 1 < nMaxStrings) {
                        pStringsOut[nCurrentLine + 1] = pStringsOut[nCurrentLine].Mid(nIndex + 1);
                    }

                    if (nCurrentLine + 1 != nMaxStrings || bCheckRemainderForNewLine) {
                        pStringsOut[nCurrentLine] = pStringsOut[nCurrentLine].Left(nIndex);
                    }

                    break;
                }

                if (ch == ' ') {
                    nSpace = nIndex;
                }
            }

            nNext++;

            LONG nSubStringWidth = pTextFont->GetStringLength(pStringsOut[nCurrentLine].Left(nNext), TRUE);

            // NOTE: Signed compare. The DBCS build budgets 10 pixels less per
            // line (0x780E60-0x780E80).
            int nLineLimit = static_cast<int>(nLineLength) - (g_pChitin->field_1A0 != 0 ? 10 : 0);
            if (nSubStringWidth > nLineLimit
                || (nSubStringWidth >= nSuggestedSplitLength
                    && nSpace == nIndex)) {
                if (nCurrentLine + 1 < nMaxStrings) {
                    if (!bDivideWords && nSpace != -1) {
                        pStringsOut[nCurrentLine + 1] = pStringsOut[nCurrentLine].Mid(nSpace + 1);
                        pStringsOut[nCurrentLine] = pStringsOut[nCurrentLine].Left(nSpace);
                    } else {
                        pStringsOut[nCurrentLine + 1] = pStringsOut[nCurrentLine].Mid(nIndex);
                        pStringsOut[nCurrentLine] = pStringsOut[nCurrentLine].Left(nIndex);
                    }
                }

                break;
            }

            nIndex = nNext;
        }

        nCurrentLine++;
    }

    if (!bDemanded) {
        pTextFont->pRes->Release();
    }

    return nCurrentLine;
}

// 0x781100
int CUtil::Find(const CString& sString, char ch, int start)
{
    // Exe 0x78110B-0x781120: with the DBCS flag set, IsDBCSLeadByte(ch)
    // short-circuits the whole search to -1 before the loop -- a
    // lead-byte search char never matches (the gate is on ch, not on
    // the string bytes).
    if (g_pChitin->field_1A0 && IsDBCSLeadByte(ch)) {
        return -1;
    }

    int nIndex = start;
    while (nIndex < sString.GetLength()) {
        if (g_pChitin->field_1A0 && IsDBCSLeadByte(sString[nIndex])) {
            nIndex++;
        } else {
            if (sString[nIndex] == ch) {
                return nIndex;
            }
        }

        nIndex++;
    }

    return -1;
}

// 0x781180
int CUtil::FindOneOf(const CString& sString, const CString& sSeparators, int start)
{
    CString sMutableSeparators(sSeparators);

    if (g_pChitin->field_1A0) {
        // NOTE: The original bounds this loop by the separators' length
        // before any removal (0x7811CD, reloaded at 0x781261), so after a
        // removal it reads past their end; ours stops at their end.
        int nIndex = 0;
        while (nIndex < sMutableSeparators.GetLength()) {
            if (IsDBCSLeadByte(sMutableSeparators[nIndex])) {
                sMutableSeparators = sMutableSeparators.Left(nIndex) + sMutableSeparators.Mid(nIndex + 1);
                nIndex--;
            }
            nIndex++;
        }

        if (sMutableSeparators.IsEmpty()) {
            return -1;
        }
    }

    // A double-byte character of the searched string is skipped whole
    // (0x78128D-0x7812B9).
    int nIndex = start;
    while (nIndex < sString.GetLength()) {
        if (g_pChitin->field_1A0 && IsDBCSLeadByte(sString[nIndex])) {
            nIndex++;
        } else {
            for (int pos = 0; pos < sMutableSeparators.GetLength(); pos++) {
                if (sString[nIndex] == sMutableSeparators[pos]) {
                    return nIndex;
                }
            }
        }

        nIndex++;
    }

    return -1;
}

// 0x781330
void CUtil::MakeReverse(CString& sString)
{
    CString sReversed;

    int nIndex = 0;
    while (nIndex < sString.GetLength()) {
        if (g_pChitin->field_1A0 && IsDBCSLeadByte(sString[nIndex])) {
            sReversed = sString.Mid(nIndex, 2) + sReversed;
            nIndex++;
        } else {
            sReversed = sString.Mid(nIndex, 1) + sReversed;
        }

        nIndex++;
    }

    sString = sReversed;
}

// 0x7815D0
BOOL CUtil::IsDBCSTrailByte(const CString& sString, int end)
{
    // Exe 0x7815E2-0x7815EC: end past the string length returns FALSE
    // before the loop -- no IsDBCSLeadByte call, no out-of-bounds
    // char reads.
    if (end >= sString.GetLength()) {
        return FALSE;
    }

    // NOTE: Looks odd.
    int v1 = -2;

    for (int index = 0; index < end; index++) {
        if (IsDBCSLeadByte(sString[index])) {
            v1 = index++;
        }
    }

    return end - v1 == 1;
}

// 0x781470
void CUtil::TrimLeft(CString& sString)
{
    int nIndex = 0;
    while (nIndex < sString.GetLength()) {
        if (g_pChitin->field_1A0 && IsDBCSLeadByte(sString[nIndex])) {
            break;
        }

        if (sString[nIndex] != ' '
            && sString[nIndex] != '\t'
            && sString[nIndex] != '\n') {
            break;
        }

        nIndex++;
    }

    sString = sString.Mid(nIndex);
}

// 0x781520
void CUtil::TrimRight(CString& sString)
{
    int nEnd = -1;
    int nIndex = 0;
    while (nIndex < sString.GetLength()) {
        if (g_pChitin->field_1A0 && IsDBCSLeadByte(sString[nIndex])) {
            nIndex++;
            nEnd = nIndex;
        } else {
            if (sString[nIndex] != ' '
                && sString[nIndex] != '\t'
                && sString[nIndex] != '\n') {
                nEnd = nIndex;
            }
        }

        nIndex++;
    }

    sString = sString.Left(nEnd + 1);
}

// 0x781630
DWORD CUtil::RotateFieldRight(DWORD nValue, BYTE nBits, BYTE nLowBits)
{
    if (nValue == 0 || nBits == 0 || nLowBits == 0 || nLowBits >= nBits) {
        return nValue;
    }

    // __FILE__: C:\Projects\Icewind2\src\chitin\ChUtil.cpp
    // __LINE__: 1161
    UTIL_ASSERT(nBits <= 32);

    // The low nLowBits of the nBits-wide field rotate to its top (0x7816E7:
    // value >> (nBits - nLowBits), masked to nLowBits one-bits at
    // 0x7816EB-0x7816F0); the rest shifts up (0x7816ED).
    DWORD nRotated = (nValue >> (nBits - nLowBits)) & ((1 << nLowBits) - 1);
    DWORD nShifted = nValue << nLowBits;

    // Only a field narrower than 4 bits is masked back to its width
    // (0x7816F2: nBits < 4).
    if (nBits < 4) {
        nShifted &= (1 << nBits) - 1;
    }

    return nRotated | nShifted;
}

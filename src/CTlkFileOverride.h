#ifndef CTLKFILEOVERRIDE_H_
#define CTLKFILEOVERRIDE_H_

#include "mfc.h"

#include "CStrRes.h"

class CTlkFileOverrideTextEntry {
public:
    CTlkFileOverrideTextEntry();

    DWORD m_nNextFreeOffset;
    DWORD m_nPrevOffset;
    char m_text[512];
    DWORD m_nNextOffset;
};

// pack(2) in the exe for the text file, the header file and the override:
// the header's m_ppEntries sits at +0x12 right after the BOOLEAN m_bOpen
// (CTlkFileOverrideHeader ctor 0x7B5CFA), and the text file follows the
// 0x2E-byte header at +0x36 (CTlkTable ctor 0x793E34).
#pragma pack(push, 2)

class CTlkFileOverrideText : public CFile {
public:
    CTlkFileOverrideText();
    DWORD AddString(const CString& sString);
    void RemoveString(DWORD nOffset);
    void GetString(DWORD nOffset, CString& sString);

    /* 0010 */ DWORD m_nNextFreeOffset;
    /* 0014 */ BOOLEAN m_bOpen;
};

class CTlkFileOverrideHeaderFileHeader {
public:
    DWORD nFileType;
    int field_4;
    int field_8;
    DWORD nEntryCount;
    int field_10;
};

class CTlkFileOverrideHeaderEntry {
public:
    DWORD strId;
    DWORD dwFlags;
    RESREF sndResRef;
    DWORD volumeVariance;
    DWORD pitchVariance;
    DWORD offsetToStr;
};

class CTlkFileOverrideHeader : public CFile {
public:
    CTlkFileOverrideHeader();
    ~CTlkFileOverrideHeader();

    BOOLEAN Unmarshal();
    BOOL AddKey(CTlkFileOverrideHeaderEntry* pKey);
    CTlkFileOverrideHeaderEntry* FindKey(DWORD strId);
    void Marshal();

    /* 0010 */ BOOLEAN m_bOpen;
    /* 0012 */ CTlkFileOverrideHeaderEntry** m_ppEntries;
    /* 0016 */ int m_nEntryCount;
    /* 001A */ CTlkFileOverrideHeaderFileHeader m_header;
};

class CTlkFileOverride {
public:
    static const WORD ENTRY_HAVE_TEXT;
    static const WORD ENTRY_HAVE_SOUND;

    // Constructor is inlined in `CTlkTable`.
    CTlkFileOverride() { }

    // Destructor is inlined in `CTlkTable`.
    ~CTlkFileOverride() { }

    BOOLEAN Fetch(DWORD strId, STR_RES& strRes);
    void AddUserEntry(DWORD strId, STR_RES& strRes);
    void Remove(DWORD strId);
    void Save();
    void Open(const CString& sHeaderFileName, const CString& sTextFileName);
    DWORD Add(const CString& sString);
    void CloseFiles();

    /* 0000 */ CString field_0;
    /* 0004 */ CString field_4;
    /* 0008 */ CTlkFileOverrideHeader m_header;
    /* 0036 */ CTlkFileOverrideText m_text;
};

// Layout pins (32-bit builds only).
static_assert(sizeof(void*) != 4 || offsetof(CTlkFileOverrideText, m_bOpen) == 0x14,
    "CTlkTable's ctor clears the text file's m_bOpen at +0x14 (0x793E4D)");
static_assert(sizeof(void*) != 4 || offsetof(CTlkFileOverrideHeader, m_ppEntries) == 0x12,
    "the header ctor stores m_ppEntries at +0x12 (0x7B5CFA)");
static_assert(sizeof(void*) != 4 || offsetof(CTlkFileOverrideHeader, m_nEntryCount) == 0x16,
    "the header ctor stores m_nEntryCount=0x3C at +0x16 (0x7B5CEB)");
static_assert(sizeof(void*) != 4 || offsetof(CTlkFileOverrideHeader, m_header) == 0x1A,
    "the header ctor clears the 0x14-byte file header at +0x1A (0x7B5CC2)");
static_assert(sizeof(void*) != 4 || sizeof(CTlkFileOverrideHeader) == 0x2E,
    "the text file follows the header (at +0x8) at +0x36 (0x793E34)");
static_assert(sizeof(void*) != 4 || offsetof(CTlkFileOverride, m_header) == 0x8,
    "CTlkTable's ctor builds the header at override+0x8 (0x793E27)");
static_assert(sizeof(void*) != 4 || offsetof(CTlkFileOverride, m_text) == 0x36,
    "CTlkTable's ctor builds the text file at override+0x36 (0x793E34); Open uses it there (0x7B5AA3)");
static_assert(sizeof(void*) != 4 || sizeof(CTlkFileOverride) == 0x4C,
    "the override ends with the text file's m_bOpen at +0x4A (0x7B5AB5), padded to 0x4C");

#pragma pack(pop)

#endif /* CTLKFILEOVERRIDE_H_ */

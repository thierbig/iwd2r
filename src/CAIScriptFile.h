#ifndef CAISCRIPTFILE_H_
#define CAISCRIPTFILE_H_

#include "mfc.h"

#include "CAIAction.h"
#include "CAIIdList.h"
#include "CAIObjectType.h"

class CAICondition;
class CAIResponse;
class CAIResponseSet;
class CAIScript;

// exe layout is packed to 2 (ParseResponseString 0x410120 writes
// word [esi]=2 / dword [esi+2]=0; every member lands on an even offset).
#pragma pack(push, 2)
class CAIScriptFile {
public:
    static const CString IF;
    static const CString THEN;
    static const CString END;
    static const CString RESPONSE;
    static const CString COMMENT;

    CAIScriptFile();
    ~CAIScriptFile();
    void ParseConditionalString(CString sData);
    void ParseResponseString(CString sData);
    SHORT ParseOneLine(CString sLine);
    SHORT ParseTrigger(CString sData);
    CString GetIdLine(CAIIdList& ids, CString& name);
    SHORT DecodeTriggerType(CString IDLine, LONG& paramCount);
    CString GetConstFile(CString sLine);
    CAIAction ParseAction(CString sData);
    SHORT DecodeTriggerID(CString sName);
    SHORT DecodeActionID(CString sName);
    BYTE DecodeSpecialCase(CString sName);
    CPoint ParsePoint(CString sLine);
    LONG ParseInt(CString sID, CString sListName);
    void ParseError(CString sError);
    CAIObjectType ParseObjectType(CString& sLine);
    CAIObjectType ParseObjectFunction(CString sLine);
    CAIObjectType ParseObjectAtomic(CString sLine);
    CString ReadToChar(const CString& sLine, char c);
    CString ReadAfterChar(const CString& sLine, char c);
    BOOL LoadAllLists(CString a1);
    SHORT DecodeActionType(CString IDLine, LONG& paramCount);
    CString GetParameterType(CString param);
    CString GetParameter(SHORT parNum, CString IDLine);

    void Clear();

    void NewResponseSet();
    void NewResponse(SHORT weight);
    void NewConditional();
    void SaveEntry();

    /* 0000 */ SHORT m_parseMode;
    /* 0002 */ LONG m_lineNumber;
    /* 0006 */ CAIScript* m_curScript;
    /* 000A */ CAIResponseSet* m_curResponseSet;
    /* 000E */ CAICondition* m_curCondition;
    /* 0012 */ CAIResponse* m_curResponse;
    /* 0016 */ CString m_errors;
    /* 001A */ CFile m_file;
    /* 002A */ CString m_decompiledText;
    /* 002E */ CAIIdList m_actions;
    /* 006E */ CAIIdList m_triggers;
    /* 00AE */ CAIIdList m_objects;
};

#pragma pack(pop)

// exe offsets (CAIScriptFile ctor 0x40FDC0 / Clear 0x40FCD0 / ParseTrigger
// 0x410B40 `lea [esi+0x6e]` / ParseAction 0x415080 `lea [esi+0x2e]`):
// the ctor builds the CAIIdLists with type args 2/3/4 at 0x2E/0x6E/0xAE,
// i.e. actions, triggers, objects.
static_assert(sizeof(void*) != 4 || sizeof(CAIScriptFile) == 0xEE,
    "CAIScriptFile must match the exe's 0xEE-byte layout");
static_assert(sizeof(void*) != 4 || offsetof(CAIScriptFile, m_lineNumber) == 0x02,
    "CAIScriptFile::m_lineNumber must sit at the exe offset 0x2");
static_assert(sizeof(void*) != 4 || offsetof(CAIScriptFile, m_curCondition) == 0x0E,
    "CAIScriptFile::m_curCondition must sit at the exe offset 0xE");
static_assert(sizeof(void*) != 4 || offsetof(CAIScriptFile, m_errors) == 0x16,
    "CAIScriptFile::m_errors must sit at the exe offset 0x16");
static_assert(sizeof(void*) != 4 || offsetof(CAIScriptFile, m_file) == 0x1A,
    "CAIScriptFile::m_file must sit at the exe offset 0x1A");
static_assert(sizeof(void*) != 4 || offsetof(CAIScriptFile, m_decompiledText) == 0x2A,
    "CAIScriptFile::m_decompiledText must sit at the exe offset 0x2A");
static_assert(sizeof(void*) != 4 || offsetof(CAIScriptFile, m_actions) == 0x2E,
    "CAIScriptFile::m_actions must sit at the exe offset 0x2E");
static_assert(sizeof(void*) != 4 || offsetof(CAIScriptFile, m_triggers) == 0x6E,
    "CAIScriptFile::m_triggers must sit at the exe offset 0x6E");
static_assert(sizeof(void*) != 4 || offsetof(CAIScriptFile, m_objects) == 0xAE,
    "CAIScriptFile::m_objects must sit at the exe offset 0xAE");

#endif /* CAISCRIPTFILE_H_ */

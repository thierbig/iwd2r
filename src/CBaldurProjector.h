#ifndef CBALDURPROJECTOR_H_
#define CBALDURPROJECTOR_H_

#include "mfc.h"

#include "platform/ddraw_shim.h"

#include "CBaldurEngine.h"
#include "CKeyInfo.h"
#include "CResRef.h"
#include "CVidFont.h"

#define CBALDURPROJECTOR_VIRTUAL_KEYS 2

// #guess: the 8-byte line of the subtitle overlay's list (the list at +0x08 of
// CProjectorSubtitles): the frame the line turns current at and the text. The
// element destructor the exe passes to array_destruct (0x428F80) destroys the
// CString at +4.
struct CProjectorSubtitlesLine { // #guess name
    /* 0000 */ DWORD field_0; // #guess: elapsed-frame count that makes the line current (0 = end sentinel)
    /* 0004 */ CString m_sText;
};

// #guess: the movie-subtitle overlay at the engine global 0x8CFF30 (0x24
// bytes). Neither IEex nor WSO names the type or the global; the layout is the
// disassembly's (ctor FUN_0043f6d0 0x43F6D0, teardown FUN_0043f900 0x43F900).
// EngineActivated's subtitle block (0x43EC20) creates it around each movie and
// sub_43E300 advances it per frame; the surface it owns lives in the video
// mode's pSurfaces[8].
class CProjectorSubtitles { // #guess name
public:
    CProjectorSubtitles(CProjectorSubtitlesLine* pLines, int nWidth); // 0x43F6D0
    void Render(); // 0x43F9B0

    void Unload(); // 0x43F900

    // NOTE: The body at 0x428AD0 is subtitle machinery the original compiled
    // into CBaldurChitin.cpp (its assert names that file at line 0x127B); it
    // exists to build this class's line list, so it is ported here.
    static CProjectorSubtitlesLine* LoadLines(CResRef cMovie, int* pnColor, int nWidth); // 0x428AD0

    /* 0000 */ CString m_sText;
    /* 0004 */ int field_4;
    /* 0008 */ CProjectorSubtitlesLine* m_pLines; // #guess: a new[] array, count at -4
    /* 000C */ int field_C;
    /* 0010 */ COLORREF m_rgbColor;
    // The ctor (0x43F6D0) builds this as { 0, 0, nWidth, fontHeight * 4 } - the
    // erase/fill rectangle the surface is cleared with (same rect passed to
    // both the dest and src of the clearing blt).
    /* 0014 */ RECT rcRect;
};

// NOTE: Incomplete, but the rest is not used in the code.
typedef struct {
    unsigned int width;
    unsigned int height;
    unsigned int frames;
    unsigned int frame_num;
} BINK;

typedef BINK* HBINK;
typedef HBINK(__stdcall BinkOpen)(const char* name, unsigned int flags);
typedef int(__stdcall BinkDDSurfaceType)(void* lpDDS);
typedef int(__stdcall BinkDoFrame)(HBINK bnk);
typedef void(__stdcall BinkNextFrame)(HBINK bnk);
typedef void(__stdcall BinkClose)(HBINK bnk);
typedef void(__stdcall BinkGetSummary)(HBINK bnk, void* summary);
typedef int(__stdcall BinkCopyToBuffer)(HBINK bnk, void* dest, int pitch, unsigned int height, unsigned int x, unsigned int y, unsigned int flags);
typedef void*(__stdcall BinkOpenDirectSound)(unsigned int param);
typedef int(__stdcall BinkSetSoundSystem)(BinkOpenDirectSound* open, UINT_PTR param);
typedef int(__stdcall BinkSetSoundOnOff)(HBINK bnk, int onoff);
typedef int(__stdcall BinkWait)(HBINK bnk);
typedef char*(__stdcall BinkGetError)();
typedef void(__stdcall BinkSetVolume)(HBINK bnk, unsigned int trackid, int volume);

// pack(2) in the exe: the ctor 0x43E640 clears field_106 right after the
// 0x106-byte CBaldurEngine (0x43E6D6); operator new 0x6A2 (0x423952).
#pragma pack(push, 2)
class CBaldurProjector : public CBaldurEngine {
public:
    static BOOLEAN byte_8CFF2C;
    // #guess: the subtitle overlay global at 0x8CFF30 (created and torn down
    // only around movies; see CProjectorSubtitles above).
    static CProjectorSubtitles* pProjectorSubtitles;

    CBaldurProjector();
    ~CBaldurProjector();

    /* 0014 */ void EngineActivated() override;
    /* 0018 */ void EngineDeactivated() override;
    /* 0024 */ void EngineGameInit() override;
    /* 0028 */ void EngineGameUninit() override;
    /* 0068 */ BOOL CheckMouseLButton() override;
    /* 0070 */ void OnLButtonDown(CPoint pt) override;
    /* 00A0 */ SHORT GetNumVirtualKeys() override;
    /* 00A4 */ CKeyInfo* GetVirtualKeys() override;
    /* 00A8 */ BYTE* GetVirtualKeysFlags() override;
    /* 00AC */ void OnKeyDown(SHORT a2) override;
    /* 00C0 */ void TimerAsynchronousUpdate() override;
    /* 0118 */ BOOL StopMusic() override;

    void PlayMovie(const CResRef& cResRef);
    BOOL ResolveMovieFileName(const CResRef& cResRef, CString& sMovieFileName);
    void PlayMovieInternal(const CResRef& cResRef, BOOL bAsynchThread);
    void PlayMovieNext(const CResRef& cResRef);
    void sub_43E300(HBINK bnk);

    /* 0106 */ int field_106;
    /* 010A */ IDirectDrawSurface* field_10A; // #guess: released through vtable+8
    // Nothing in the exe touches +0x10E..+0x111 (the ctor 0x43E640 skips it).
    /* 010E */ int field_10E;
    /* 0112 */ BOOL m_bDeactivateEngine; // #guess
    /* 0116 */ CKeyInfo m_pVirtualKeys[CBALDURPROJECTOR_VIRTUAL_KEYS];
    /* 0126 */ BYTE m_pVirtualKeysFlags[CBALDURPROJECTOR_VIRTUAL_KEYS];
    /* 0128 */ CTypedPtrList<CPtrList, CResRef*> m_lMovies; // #guess
    /* 0144 */ unsigned char field_144;
    /* 0145 */ unsigned char field_145;
    /* 0146 */ BOOLEAN m_bSelectEngine;
    /* 0147 */ unsigned char field_147;
    // Nothing in the exe touches +0x148..+0x149 (the ctor 0x43E640 skips it).
    /* 0148 */ short field_148;
    /* 014A */ CVidFont field_14A;
    /* 064A */ HBINK m_hBink; // #guess
    /* 064E */ CString m_sCurrentMovieFileName;
    /* 0652 */ CResRef m_currentMovieResRef;
    /* 065A */ int field_65A;
    /* 065E */ BinkOpen* m_pfnBinkOpen; // #guess
    /* 0662 */ BinkDDSurfaceType* m_pfnBinkDDSurfaceType; // #guess
    /* 0666 */ BinkDoFrame* m_pfnBinkDoFrame; // #guess
    /* 066A */ int field_66A;
    /* 066E */ BinkNextFrame* m_pfnBinkNextFrame; // #guess
    /* 0672 */ BinkClose* m_pfnBinkClose; // #guess
    /* 0676 */ BinkGetSummary* m_pfnBinkGetSummary; // #guess
    /* 067A */ BinkCopyToBuffer* m_pfnBinkCopyToBuffer; // #guess
    /* 067E */ BinkOpenDirectSound* m_pfnBinkOpenDirectSound; // #guess
    /* 0682 */ BinkSetSoundSystem* m_pfnBinkSetSoundSystem; // #guess
    /* 0686 */ BinkSetSoundOnOff* m_pfnBinkSetSoundOnOff; // #guess
    /* 068A */ BinkWait* m_pfnBinkWait; // #guess
    /* 068E */ BinkGetError* m_pfnBinkGetError; // #guess
    /* 0692 */ BinkSetVolume* m_pfnBinkSetVolume; // #guess
    /* 0696 */ HMODULE m_hBinkDLL; // #guess
    /* 069A */ BOOL m_bThreadPriorityChanged;
    /* 069E */ int m_nPrevThreadPriority;
};

// Layout pins (32-bit builds only).
static_assert(sizeof(void*) != 4 || offsetof(CBaldurProjector, field_106) == 0x106,
    "the ctor clears field_106 at +0x106, right after the 0x106-byte CBaldurEngine (0x43E6D6)");
static_assert(sizeof(void*) != 4 || offsetof(CBaldurProjector, field_10A) == 0x10A,
    "the ctor clears field_10A at +0x10A (0x43E738)");
static_assert(sizeof(void*) != 4 || offsetof(CBaldurProjector, m_bDeactivateEngine) == 0x112,
    "the ctor clears m_bDeactivateEngine at +0x112 (0x43E6F5)");
static_assert(sizeof(void*) != 4 || offsetof(CBaldurProjector, m_pVirtualKeys) == 0x116,
    "the ctor builds m_pVirtualKeys at +0x116 (0x43E66D)");
static_assert(sizeof(void*) != 4 || offsetof(CBaldurProjector, m_pVirtualKeysFlags) == 0x126,
    "the ctor clears m_pVirtualKeysFlags at +0x126 (0x43E6DC)");
static_assert(sizeof(void*) != 4 || offsetof(CBaldurProjector, m_lMovies) == 0x128,
    "the ctor builds m_lMovies at +0x128 (0x43E688)");
static_assert(sizeof(void*) != 4 || offsetof(CBaldurProjector, field_14A) == 0x14A,
    "the ctor builds the CVidFont at +0x14A (0x43E69D)");
static_assert(sizeof(void*) != 4 || offsetof(CBaldurProjector, m_hBink) == 0x64A,
    "the ctor clears m_hBink at +0x64A (0x43E7A0)");
static_assert(sizeof(void*) != 4 || offsetof(CBaldurProjector, m_currentMovieResRef) == 0x652,
    "the ctor builds m_currentMovieResRef at +0x652 (0x43E6BD)");
static_assert(sizeof(void*) != 4 || offsetof(CBaldurProjector, field_65A) == 0x65A,
    "the ctor stores 4 in field_65A at +0x65A (0x43E7BC)");
static_assert(sizeof(void*) != 4 || offsetof(CBaldurProjector, m_hBinkDLL) == 0x696,
    "the ctor stores the Bink module handle at +0x696 (0x43E83D)");
static_assert(sizeof(void*) != 4 || offsetof(CBaldurProjector, m_nPrevThreadPriority) == 0x69E,
    "the ctor stores 1 in m_nPrevThreadPriority at +0x69E (0x43E82B)");
static_assert(sizeof(void*) != 4 || sizeof(CBaldurProjector) == 0x6A2,
    "CBaldurChitin's ctor allocates the projector at 0x6A2 bytes (push 0x6a2 0x423952)");
#pragma pack(pop)

#endif /* CBALDURPROJECTOR_H_ */

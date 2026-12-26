#pragma once

#include "win_types.h"

#include "platform/win32_api.h"

class CWnd {
public:
    CWnd()
        : m_hWnd(NULL)
        , field_038(NULL)
    {
    }
    // The exe CWnd is polymorphic (ctor 0x7fe17f stores the vptr; deleting
    // dtor 0x7fe1a1) and spans 0x3c bytes.  Layout from the exe listings:
    // CCmdTarget base +4..+0x1b, m_hWnd at +0x1c (the ctor zero-fills 0x20
    // bytes from +0x1c through +0x3b, 0x7fe187-0x7fe195), and field_038 at
    // +0x38, which Detach clears on every path (0x7fe5c0).
    virtual ~CWnd() { }

    BOOL Attach(HWND hWnd)
    {
        m_hWnd = hWnd;
        return hWnd != NULL ? TRUE : FALSE;
    }
    // exe 0x7fe59b: old = m_hWnd; if (old != NULL) { <afxMapHWND lookup +
    // RemoveHandle>; m_hWnd = NULL; } field_038 = NULL; return old
    // (0x7fe59f read, 0x7fe5a4 null gate, 0x7fe5bc conditional clear,
    // 0x7fe5c0 unconditional field_038 clear).
    HWND Detach()
    {
        HWND old = m_hWnd;
        if (old != NULL) {
            m_hWnd = NULL;
        }
        field_038 = NULL;
        return old;
    }
    // MFC tolerates a null this here; the engine never calls this through a
    // null pointer, so this is a plain member read.
    HWND GetSafeHwnd() const { return m_hWnd; }
    operator HWND() const { return m_hWnd; }

    // MFC returns nothing; the point or both rectangle corners are converted
    // with the Win32 calls, which leave them unchanged for a null window.
    void ClientToScreen(LPPOINT point) const { ::ClientToScreen(m_hWnd, point); }
    void ClientToScreen(LPRECT rect) const
    {
        POINT corners[2] = { { rect->left, rect->top }, { rect->right, rect->bottom } };
        ::ClientToScreen(m_hWnd, &corners[0]);
        ::ClientToScreen(m_hWnd, &corners[1]);
        rect->left = corners[0].x;
        rect->top = corners[0].y;
        rect->right = corners[1].x;
        rect->bottom = corners[1].y;
    }
    void ScreenToClient(LPPOINT point) const { ::ScreenToClient(m_hWnd, point); }
    void ScreenToClient(LPRECT rect) const
    {
        POINT corners[2] = { { rect->left, rect->top }, { rect->right, rect->bottom } };
        ::ScreenToClient(m_hWnd, &corners[0]);
        ::ScreenToClient(m_hWnd, &corners[1]);
        rect->left = corners[0].x;
        rect->top = corners[0].y;
        rect->right = corners[1].x;
        rect->bottom = corners[1].y;
    }

    /* 0004 */ unsigned char field_004[0x18] = {}; // CCmdTarget base tail
    /* 001c */ HWND m_hWnd;
    /* 0020 */ unsigned char field_020[0x18] = {};
    /* 0038 */ HWND field_038;
};

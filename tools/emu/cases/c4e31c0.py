"""0x4E31C0 CUIControlTextDisplay::Render, in a made-up world (tools/emu/world.py).

10 sets: the seven found by the search in that module, nullvid-1, and the two
textgate sets below; together they reach 78 of the 78 basic blocks of the
original.
nullvid-1 drives the inlined CChitin::GetCurrentVideoMode NULL arm 0x4E3226:
pActiveEngine (chitin+0x3c4) is pinned 0 so the je at 0x4E321B stores a NULL
pVidInf at [esp+0x10] instead of loading pActiveEngine->pVidMode (0x4E321D).
m_posTopString is pinned 0 so the run returns FALSE at the guard 0x4E3256
before the BKLock call 0x4E338E -- a run that reaches BKLock with a NULL
receiver faults the original inside the real m_rLockedRect copy (verdict
NULL, and NULL runs extend no coverage), while the early return keeps the
run green; both sides still exercise the NULL arm (ours in the out-of-line
CChitin::GetCurrentVideoMode) and take the same FALSE return.

textgate-1 leaves the CDisplayString +0x1c/+0x1e words unpinned (0xffff fill)
so the boss-label Y product exposes the m_nLine signedness: the exe reads it
zero-extended (0x4E34AA 'mov ax,WORD PTR [eax+0x1e]' + 0x4E34BC 'and eax,0xffff')
while ours sign-extended the SHORT -- fixed by making m_nLine WORD; the same set
runs the per-line TEXT color gate with field_AAF=1, m_sFontName='Arial' and
textFont/labelFont refs FONTX/STATES2 (both non-equal-vs-STATES2 or both equal,
so the gate's font cell is not discriminated here).
textgate-2 swaps the refs (textFont STATES2, labelFont FONTX): the exe gate at
0x4E3625 reads the LABEL font's ref (lea ecx,[esi+0x60c], same cell as the
label gates 0x4E3476/0x4E3588) so it fires the SetColor, while ours read
m_textFont.GetResRef() and skipped it -- fixed to m_labelFont.GetResRef();
the in-loop posBoss update was also matched to the exe (0x4E3526 stores the
loop POSITION 'mov [esp+0x24],edi', not GetBossPos(); latent, unobservable).
"""
import world

CASE = world.case(0x4E31C0, 1361, 'CUIControlTextDisplay', 'CUIControlTextDisplay::Render', skip=('CVidFont::GetBaseLineHeight', 'CVidFont::GetBaseLineHeight', 'CVidFont::GetBaseLineHeight'))

SETS = {
    'draw-0': {'seed': 972, 'set': {
        'this.m_posTopString': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x0:type': 'CString',
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n1.data.0x4:type': 'CString',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n2.data.0x0:type': 'CString',
        'this.m_plstStrings.n2.data.0x4:type': 'CString',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.n0.data.0x4:type': 'CString',
        'this.m_plstStrings.n1.data.0x0:type': 'CString',
    }},
    'draw-1': {'seed': 3, 'set': {
        'this.m_posTopString': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x0:type': 'CString',
        'this.m_plstStrings.n0.data.0x4:type': 'CString',
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n1.data.0x0:type': 'CString',
        'this.m_plstStrings.n1.data.0x4:type': 'CString',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.n2.data.0x0:type': 'CString',
        'this.m_plstStrings.n2.data.0x4:type': 'CString',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
    }},
    'draw-2': {'seed': 5, 'set': {
        'this.m_posTopString': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x0:type': 'CString',
        'this.m_plstStrings.n0.data.0x4:type': 'CString',
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n1.data.0x0:type': 'CString',
        'this.m_plstStrings.n1.data.0x4:type': 'CString',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.n2.data.0x0:type': 'CString',
        'this.m_plstStrings.n2.data.0x4:type': 'CString',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n2:node:CDisplayString*:0:2',
    }},
    'draw-3': {'seed': 16, 'set': {
        'this.m_posTopString': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x0:type': 'CString',
        'this.m_plstStrings.n0.data.0x4:type': 'CString',
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n1.data.0x0:type': 'CString',
        'this.m_plstStrings.n1.data.0x4:type': 'CString',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n2.data.0x0:type': 'CString',
        'this.m_plstStrings.n2.data.0x4:type': 'CString',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
    }},
    'draw-4': {'seed': 7, 'set': {
        'this.m_posTopString': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x0:type': 'CString',
        'this.m_plstStrings.n0.data.0x4:type': 'CString',
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n1.data.0x0:type': 'CString',
        'this.m_plstStrings.n1.data.0x4:type': 'CString',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.n2.data.0x0:type': 'CString',
        'this.m_plstStrings.n2.data.0x4:type': 'CString',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
    }},
    'draw-5': {'seed': 39, 'set': {
        'this.m_posTopString': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x0:type': 'CString',
        'this.m_plstStrings.n0.data.0x4:type': 'CString',
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n1.data.0x0:type': 'CString',
        'this.m_plstStrings.n1.data.0x4:type': 'CString',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n2.data.0x0:type': 'CString',
        'this.m_plstStrings.n2.data.0x4:type': 'CString',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n2:node:CDisplayString*:0:2',
    }},
    'name-1': {'seed': 1, 'set': {
        'this.m_posTopString': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x0:type': 'CString',
        'this.m_plstStrings.n0.data.0x4:type': 'CString',
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n1.data.0x0:type': 'CString',
        'this.m_plstStrings.n1.data.0x4:type': 'CString',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n2.data.0x0:type': 'CString',
        'this.m_plstStrings.n2.data.0x4:type': 'CString',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n0.data.0x1c': 0x10000,
        'this.m_plstStrings.n1.data.0x1c': 0x20001,
        'this.m_plstStrings.n2.data.0x1c': 0x30000,
        'GetBaseLineHeight#0.ret': 9,
        'GetBaseLineHeight#1.ret': 9,
        'GetBaseLineHeight#2.ret': 9,
        'Release#1.ret': 254,
        'this.m_labelFont.m_rgbForegroundColor': 3,
    }},
    'nullvid-1': {'seed': 0, 'set': {
        'chitin.pActiveEngine': 0,
        'this.m_posTopString': 0,
    }},
    'textgate-1': {'seed': 1, 'set': {
        'this.m_posTopString': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x0:type': 'CString',
        'this.m_plstStrings.n0.data.0x4:type': 'CString',
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n1.data.0x0:type': 'CString',
        'this.m_plstStrings.n1.data.0x4:type': 'CString',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n2.data.0x0:type': 'CString',
        'this.m_plstStrings.n2.data.0x4:type': 'CString',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'chitin.m_sFontName': b'Arial',
        'this.field_AAF': 1,
        'this.field_A62': 0,
        'this.m_nFontHeight': 10,
        'this.m_ptOrigin.0': 0,
        'this.m_ptOrigin.4': 0,
        'this.m_size.0': 100,
        'this.m_size.4': 100,
        'this.m_rDirty.0': 0,
        'this.m_rDirty.4': 0,
        'this.m_rDirty.8': 100,
        'this.m_rDirty.12': 100,
        'this.m_pPanel.m_ptOrigin.0': 0,
        'this.m_pPanel.m_ptOrigin.4': 0,
        'this.m_textFont.m_rgbForegroundColor': 5,
        'this.m_plstStrings.n0.data.0x14': 0,
        'this.m_plstStrings.n1.data.0x14': 6,
        'this.m_labelFont.cResRef': b'STATES2\0',
        'this.m_textFont.cResRef': b'FONTX\0\0',
    }},
    'textgate-2': {'seed': 2, 'set': {
        'this.m_posTopString': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x0:type': 'CString',
        'this.m_plstStrings.n0.data.0x4:type': 'CString',
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n1.data.0x0:type': 'CString',
        'this.m_plstStrings.n1.data.0x4:type': 'CString',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.n2.data.0x0:type': 'CString',
        'this.m_plstStrings.n2.data.0x4:type': 'CString',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'chitin.m_sFontName': b'Arial',
        'this.field_AAE': 0,
        'this.field_AAF': 1,
        'this.field_A62': 0,
        'this.m_nFontHeight': 10,
        'this.m_ptOrigin.0': 0,
        'this.m_ptOrigin.4': 0,
        'this.m_size.0': 100,
        'this.m_size.4': 100,
        'this.m_rDirty.0': 0,
        'this.m_rDirty.4': 0,
        'this.m_rDirty.8': 100,
        'this.m_rDirty.12': 100,
        'this.m_pPanel.m_ptOrigin.0': 0,
        'this.m_pPanel.m_ptOrigin.4': 0,
        'this.m_textFont.m_rgbForegroundColor': 5,
        'this.m_plstStrings.n0.data.0x14': 0,
        'this.m_plstStrings.n1.data.0x14': 6,
        'this.m_textFont.cResRef': b'STATES2\0',
        'this.m_labelFont.cResRef': b'FONTX\0\0',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

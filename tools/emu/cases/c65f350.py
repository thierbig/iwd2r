"""0x65F350 CUIControlButtonSavePopupDone::CUIControlButtonSavePopupDone
[thiscall ctor].

Vanilla (evidence + listing, ret 8 = 2 stack args): SEH frame, then the
base ctor CUIControlButton::CUIControlButton 0x4d47d0 (call at
0x65f388) with the pushed tuple (panel=[esp+0x7c], controlInfo=
[esp+0x88], LBUTTON, 0) -- LBUTTON is `mov al, byte ptr [0x84c920]'
(= 1 in the mapped image), 0 is the immediate push.  Back at 0x65f38d
the derived vtable 0x858220 lands at +0 (no member writes: the class
adds nothing to CUIControlButton).  Then the STR_RES temp: szText at
esp+8 gets the inline CString default ctor (`mov eax,[0x8c1758]' = the
MFC shared-empty block, no call) and cSound at esp+0xc gets CSound::
CSound 0x7a8bb0 (call at 0x65f3ad).  CTlkTable::Fetch 0x7941d0 (call
at 0x65f3d0) runs with ECX=[0x8cf6dc]+0x1cac (the inlined
GetTlkTable), args (0x2ec5, &strRes); SetText 0x4d58a0 (call at
0x65f3dc) with ECX=this, arg &szText; then CSound::~CSound 0x7a8e20
(0x65f3ea) and CString_Destruct 0x7fcc1a (0x65f3f8) on the temp pair.
`mov eax,esi; ret 8'.

Ours (src/CScreenSave.cpp) compiles to the same shape at 0x7800f0:
base ctor via thunk (panel=[ebp+8], controlInfo=[ebp+0xc],
`movzx eax, byte ds:0xc75798' = ?LBUTTON@CUIControlButton@@2EB, 0),
derived vtable 0xc70588 at +0, CString default ctor ??0CString@@QAE@XZ
(body ?Init@CString@@AAEXXZ = `call EmptyData; mov [ecx],eax' --
EmptyData is the pure leaf returning the shared-empty block) into the
szText temp, CSound ctor ??0CSound@@QAE@XZ into the cSound temp,
GetTlkTable (a pure `lea eax,[ecx+0x1840]; ret' leaf -- the exe
inlines that lea) feeding ?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z with
(0x2ec5, &strRes), ?SetText@CUIControlButton@@UAEXABVCString@@@Z, then
??1CSound@@UAE@XZ and ??1CString@@QAE@XZ.  ret 8, EAX=this.

Stubbed on both sides (all six callees): the base ctor (identical
no-op thiscall, pop 16, ret ECX -- the call tuple pins (panel,
controlInfo, 1, 0)), Fetch (arg_masks [0,None,0]: the ECX differs by
construction -- exe's inlined lea from a null g_pBaldurChitin gives
0x1cac, ours routes through GetTlkTable giving 0x1840 -- while the
compared 0x2ec5 strref stays full width; the &strRes stack temp has a
per-side address), SetText (arg_masks [None,0]: ECX=this is identical,
&szText is a per-side temp -- the real SetText is undrivable: it
derefs the live font [this+6], a vtable slot +0xAA, and SplitString's
allocator), the CSound ctor AND dtor (exe ctor writes the global
CSoundMixer slot 0x9060ec and exe dtor derefs it -- [0x9060ec]+0x3c8
with a null g_pBaldurChitin is unmapped; our dtor derefs ds:0xeeea24
the same way; ECX is a per-side stack temp, masked), and the CString
dtor (exe CString_Destruct falls into its InterlockedDecrement IAT
when the refcount sentinel check misses; ours' Release frees through
the CRT -- ECX temp masked).  The CString default ctors stay NATIVE:
exe inlines the shared-empty load, ours runs Init/EmptyData -- both
write only into the per-side stack temp, which drops from the diff.
No strings lane: with Fetch and SetText stubbed no string content
reaches the button's members -- the compared facts are the base-ctor
tuple, Fetch's literal strref 0x2ec5, the call order, and the
ctor/dtor pairing.

vptr_norm zeroes the vtable stores (0x858220 / 0xc70588 at +0); every
other executed store lands in a stack temp or the TIB and drops.  The
final state is the all-zero `this' on both sides.  Returns 'ptr'
(both sides hand `this' back in EAX).  this_size 0x666: the class adds
no members to the 0x666-byte CUIControlButton (no member writes on
either side); the compared stores end at the vtable word +0.

Five sets, all never dereferencing the pointers (every callee is
stubbed): distinct sentinels above both image spans, NULLs, dword
extremes, alias, near-adjacent pointers.
"""

CASE = {
    'name': 'CUIControlButtonSavePopupDone::CUIControlButtonSavePopupDone',
    'short': 'SavePopupDone::ctor',
    'exe': 0x65F350,
    'ours': ('map', '??0CUIControlButtonSavePopupDone@@QAE@PAVCUIPanel@@PAUUI_Control_Button_st@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x666,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'ccb_orig': 0x4D47D0,
              'ccb_ours': ('map', '??0CUIControlButton@@QAE@PAVCUIPanel@@PAUUI_Control_Button_st@@EE@Z'),
              'fetch_orig': 0x7941D0,
              'fetch_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
              'settext_orig': 0x4D58A0,
              'settext_ours': ('map', '?SetText@CUIControlButton@@UAEXABVCString@@@Z'),
              'sndctor_orig': 0x7A8BB0,
              'sndctor_ours': ('map', '??0CSound@@QAE@XZ'),
              'snddtor_orig': 0x7A8E20,
              'snddtor_ours': ('map', '??1CSound@@UAE@XZ'),
              'cstrdtor_orig': 0x7FCC1A,
              'cstrdtor_ours': ('map', '??1CString@@QAE@XZ')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x666)
    # the two pointer args are never dereferenced (every callee is a
    # stub) -- 4-byte blocks whose contents are the sentinels the
    # recorded base-ctor call must show, kept above both image spans
    # so vptr_norm never mistakes them for vtable words.
    panel = blk_alloc(4)
    if inp.get('alias'):
        control_info = panel                      # one object, both args
    else:
        control_info = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x666,
                [('panel', panel, 4, 'val'),
                 ('controlInfo', control_info, 4, 'val')])
    m.set_arg('panel', 0, struct.pack('<I', inp.get('panel', 0) & 0xFFFFFFFF))
    if not inp.get('alias'):
        m.set_arg('controlInfo', 0,
                  struct.pack('<I', inp.get('controlInfo', 0) & 0xFFFFFFFF))
    # -- compared on both sides (same names) --
    # base ctor: identical no-op, call tuple pins (panel, controlInfo,
    # LBUTTON=1 from each side's own global byte, 0)
    m.add_stub({'name': 'CUIControlButton::CUIControlButton', 'kind': 'code',
                'addr': addrs['ccb_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'action': 'plain', 'ret': 'ecx'})
    # Fetch: keep the compared strref 0x2ec5; hide the per-side ECX
    # (0x1cac via the exe's inlined lea vs 0x1840 through our
    # GetTlkTable leaf) and the &strRes stack temp
    m.add_stub({'name': 'CTlkTable::Fetch', 'kind': 'code',
                'addr': addrs['fetch_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, 0],
                'action': 'plain'})
    # SetText: keep ECX=this (identical), hide the &szText temp
    m.add_stub({'name': 'CUIControlButton::SetText', 'kind': 'code',
                'addr': addrs['settext_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                'action': 'plain'})
    # CSound ctor/dtor: real bodies touch the live CSoundMixer global;
    # ECX is a per-side stack temp, masked
    m.add_stub({'name': 'CSound::CSound', 'kind': 'code',
                'addr': addrs['sndctor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'action': 'plain'})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code',
                'addr': addrs['snddtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'action': 'plain'})
    # CString dtor: real bodies free through the CRT; ECX temp masked.
    # The CString default ctors stay NATIVE (exe inlines the
    # shared-empty load; ours runs Init/EmptyData) -- temp writes drop.
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstrdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'action': 'plain'})
    return m


SETS = {
    # ordinary construction: distinct panel/controlInfo sentinels above
    # both image spans
    'set1-basic': dict(panel=0x20FF8040, controlInfo=0x20FF8060),
    # NULL panel and controlInfo: the stubs never dereference, the call
    # tuple must still carry the zeros
    'set2-nulls': dict(panel=0, controlInfo=0),
    # dword extremes on both pointers
    'set3-extremes': dict(panel=0xFFFFFFFF, controlInfo=0x80000000),
    # panel and controlInfo are the SAME object: the base-ctor call must
    # record that one pointer in both slots
    'set4-alias': dict(panel=0x20FF8080, alias=True),
    # near-adjacent pointers: pins that the two args stay distinct words
    # in the call tuple
    'set5-adjacent': dict(panel=0x21001000, controlInfo=0x21001004),
}

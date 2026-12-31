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

Ours (src/CScreenSave.cpp) compiles to the same shape (0x7bf740 in the
build of 2026-12-29; these numbers move with every build): base ctor via
thunk (panel=[ebp+8], controlInfo=[ebp+0xc], LBUTTON read from each
side's own global byte, 0), derived vtable at +0, CString default ctor
??0CString@@QAE@XZ (call EmptyData; mov [ecx],eax -- EmptyData is the
pure leaf returning the shared-empty block) into the szText temp at
[ebp-0x78], CSound ctor ??0CSound@@QAE@XZ into the cSound temp at
[ebp-0x74], GetTlkTable (a pure `lea eax,[ecx+0x1cac]; ret' leaf -- the
exe inlines that lea) feeding ?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z
with (0x2ec5, &strRes), ?SetText@CUIControlButton@@UAEXABVCString@@@Z,
then ??1CSound@@UAE@XZ and ??1CString@@QAE@XZ.  ret 8, EAX=this.
Read against the listing again on 2026-12-29: no difference.

Stubbed on both sides (all six callees).  The base ctor is an identical
no-op thiscall (pop 16, ret ECX): the call tuple pins (panel,
controlInfo, 1, 0).  The other five are given per-side stack addresses
(the STR_RES temp pair), so until 2026-12-29 their stubs only masked
those arguments: the case could not tell WHICH object a callee was
given.  Now they are Python actions (_given below) that hand the
objects on and record what each callee is given:
  CSound::CSound stamps its object (a planted "SOUND" text);
  CTlkTable::Fetch puts a planted text ("Done") into the STR_RES it is
    given and records, unmasked, the table pointer, the strref, the
    text at +0 and the text of the object at +4 -- "SOUND" only if the
    sound the ctor made sits right behind szText (0x65f3a4 lea
    ecx,[esp+0xc] against 0x65f3b8 lea ecx,[esp+8]);
  CUIControlButton::SetText records the text of the CString it is
    given -- "Done" only if it is given the very address Fetch filled
    ("SOUND" for &cSound, "" for anything else);
  ~CSound and ~CString record the text of the object they destroy.
Fetch's table pointer is compared: NULL g_pBaldurChitin + 0x1CAC on both
sides (an older note here said ours gave 0x1840 -- that was an older
build).  The real bodies stay out: SetText derefs the live font
[this+6], a vtable slot +0xAA, and SplitString's allocator; the CSound
ctor writes the global CSoundMixer slot 0x9060ec and its dtor derefs
it ([0x9060ec]+0x3c8 with a null g_pBaldurChitin is unmapped); exe
CString_Destruct falls into its InterlockedDecrement IAT.  The CString
default ctors stay NATIVE: the exe inlines the shared-empty load, ours
runs Init/EmptyData -- both write only into the per-side stack temp,
which drops from the diff.
Ours alone, in a scratch copy of the actions: SetText given &cSound,
the CString dtor given &cSound, the sound dtor given szText, Fetch's
+4 read moved to +0, another table offset, another strref -- DIFF 7/7
each; Fetch not writing and SetText reading "" -- DIFF 6/7 (the
empty-text set is a lawful no-op); the sound made at +8 -- ERROR 7/7
(Fetch's action then reads an object nobody made: a crash).

vptr_norm zeroes the vtable stores (0x858220 / 0xd41364 at +0); every
other executed store lands in a stack temp or the TIB and drops.  The
final state is the all-zero `this' on both sides.  Returns 'ptr'
(both sides hand `this' back in EAX).  this_size 0x666: the class adds
no members to the 0x666-byte CUIControlButton (no member writes on
either side); the compared stores end at the vtable word +0.

Seven sets: distinct sentinels above both image spans, NULLs, dword
extremes, alias, near-adjacent pointers (the two pointer args are never
dereferenced), g_pBaldurChitin planted (Fetch's table is chitin + 0x1CAC
on both sides), and Fetch handing out an empty text.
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
              'cstrdtor_ours': ('map', '??1CString@@QAE@XZ'),
              'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A')},
    'returns': 'ptr',
}


import struct


def build(side, inp, pe, addrs, ctx):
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
    # The other five are given per-side stack addresses (the STR_RES temp
    # pair on the caller's stack), which a plain stub could only mask:
    # Python actions hand the objects on and record what each callee is
    # GIVEN (_given below).  The CString default ctors stay NATIVE (the
    # exe inlines the shared-empty load; ours runs Init/EmptyData) --
    # their writes land in the stack temp and drop.
    text = m.preseed_heap(0x20, bytes(inp.get('text', b'Done')) + b'\0', 1)
    sound = m.preseed_heap(0x20, b'SOUND\0', 1)
    acts = _given(m, text, sound)
    for key, name, nargs, pop in (('fetch', 'CTlkTable::Fetch', 2, 8),
                                  ('settext', 'CUIControlButton::SetText', 1, 4),
                                  ('sndctor', 'CSound::CSound', 0, 0),
                                  ('snddtor', 'CSound::~CSound', 0, 0),
                                  ('cstrdtor', 'CString::~CString', 0, 0)):
        m.add_stub({'name': name, 'kind': 'code',
                    'addr': addrs[key + '_' + side], 'conv': 'thiscall',
                    'nargs': nargs, 'pop': pop, 'action': acts[key]})
    # g_pBaldurChitin planted (never dereferenced: Fetch is a stub), so
    # the table pointer Fetch is given is chitin + 0x1CAC on both sides
    if inp.get('chitin') is not None:
        m.uc.mem_write(addrs['chitin_' + side],
                       struct.pack('<I', inp['chitin'] & 0xFFFFFFFF))
    return m


def _given(m, text_ptr, sound_ptr):
    """Stub actions that compare WHAT a callee is given.  `raw` is the
    argument list, `this` first; the action returns (EAX, what the compared
    call stream records).  CSound::CSound stamps its object; Fetch puts
    `text_ptr` into the STR_RES it is given and reads the object at +4;
    SetText and the two destructors record the text of the object they are
    given -- so the caller has to hand the SAME stack temp to Fetch and
    SetText, and cSound has to sit right behind szText (exe 0x65f3a4 lea
    ecx,[esp+0xc] against 0x65f3b8 lea ecx,[esp+8])."""
    def dword(a):
        return int.from_bytes(m.uc.mem_read(a, 4), 'little')

    def text(a):                                     # the bytes at a, to the NUL
        out = bytearray()
        while len(out) < 32:
            b = bytes(m.uc.mem_read(a + len(out), 1))
            if b == b'\0':
                break
            out += b
        return out.decode('latin-1')

    def given(p):                                    # the text of the CString at p
        return text(dword(p))

    def stamp(p, ptr):
        m.uc.mem_write(p, struct.pack('<I', ptr))

    def snd_ctor(mm, raw):                           # [this]
        stamp(raw[0], sound_ptr)
        return 0, [mm._norm(raw[0]), 'made: ' + given(raw[0])]

    def fetch(mm, raw):                              # [table, strref, &strRes]
        stamp(raw[2], text_ptr)
        return 0, [mm._norm(raw[0]), mm._norm(raw[1]), mm._norm(raw[2]),
                   'szText: ' + given(raw[2]), 'cSound: ' + given(raw[2] + 4)]

    def set_text(mm, raw):                           # [this, &szText]
        return 0, [mm._norm(raw[0]), mm._norm(raw[1]), 'text: ' + given(raw[1])]

    def destroyed(mm, raw):                          # [this]
        return 0, [mm._norm(raw[0]), 'destroyed: ' + given(raw[0])]

    return {'fetch': fetch, 'settext': set_text, 'sndctor': snd_ctor,
            'snddtor': destroyed, 'cstrdtor': destroyed}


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
    # g_pBaldurChitin planted: the table Fetch is given is chitin + 0x1CAC
    # on both sides
    'set6-chitin': dict(panel=0x20FF8040, controlInfo=0x20FF8060, chitin=0x20FF9000),
    # Fetch hands out an empty text: SetText is given the empty string
    'set7-empty-text': dict(panel=0x20FF8040, controlInfo=0x20FF8060, text=b''),
}

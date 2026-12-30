"""0x4EC1C0 CtrlAltDelete_DisplayText(CString sText) -- 132 bytes, ret 4.

exe 0x4EC1C0 (docs/evidence/4EC1C0.md): inlined walk `mov eax,[0x8CF6DC]`
(g_pBaldurChitin) + `mov ecx,[eax+0x1C88]` (GetScreenWorld), builds the name
argument as an empty CString from the literal at 0x8C5CF8 through the REAL
CString::CString(LPCTSTR) 0x7FCC88 (its non-resource path IAT-calls
lstrlenA at 0x84713C; length 0 leaves the image's empty-string static in
place), loads lMarker from the DWORD at 0x84C960 (-1 at rest), pushes
(FALSE, marker, &sText, &nameTemp) and calls CScreenWorld::DisplayText
0x692460 (thiscall, POSITION (const CString&, const CString&, LONG,
BOOLEAN)); destroys the name temp (0x7FCC1A) and `ret 4` pops the by-value
CString argument.  ours (src/CtrlAltDelete.cpp:30) is the cdecl sibling:
real CBaldurChitin::GetScreenWorld() at its own PDB member offset,
CString("") built by the real compat ctor (compat/mfc_string.cpp:209: Init,
strlen, Assign with length 0 = Release only, no heap), the -1 / FALSE
spelled as literals.

The seam is reconciled per side by planting the screen pointer at each
side's own chitin offset (exe 0x1C88 vs ours m_pEngineWorld) so the callee
stub's `this` compares equal -- that pins ours' walk.  The row's observable
is everything that reaches CScreenWorld::DisplayText: the receiver, the
TEXT of both CString arguments (the stub's action reads each `const
CString&` object's one word, m_pchData, and the bytes behind it -- the
object addresses are stack slots that no mask could compare), the marker
(the exe reads it out of image data at 0x84C960, ours spells the -1
literal) and the flag, at full width.  Before task 259 both CString
arguments were masked to 0 and the ctor was a stub, so a wrong name string,
or sText passed twice, compared EQUAL.

Second read (task 259), listing 0x4EC1C0-0x4EC241 against
src/CtrlAltDelete.cpp:32: same, call for call.  [E-4] is the compiler's EH
state byte (0 at 0x4EC1DF, 1 around the DisplayText call 0x4EC20A, 0 at
0x4EC218, -1 at 0x4EC226); `push ecx` at 0x4EC1D5 only allocates the name
temp's slot (ecx is never read as a value).  The marker global 0x84C960 is
only ever LOADED by the exe: 332 references in the code, every one `mov
reg,[0x84C960]` (8b / a1) or `cmp reg,[0x84C960]` (3b), no store and no
lea/push of its address, so it holds its static -1 for ever and ours'
literal is faithful.

The case's own by-value CString arg pushes the pchData of one LOCKED
CStringData buffer per side (nRefs=-1).  The two ~CString calls are stubbed
and the stub records which string each one destroys, compared: the callee
side destruction of the by-value argument would free the planted buffer on
both sides (the exe through InterlockedDecrement 0x847140 + 0x7FCB09,
ours through free -- the compat CString keeps no refcount), and the name
temp's destructor makes no call on either side.  NOT TESTED: the body of
CScreenWorld::DisplayText (stubbed), a caller that passes a real copied
CString (its refcount traffic).
Returns 'void' -- callee ret and EAX ignored.
"""

import struct

CASE = {
    'name': 'CtrlAltDelete_DisplayText',
    'short': 'DisplayText',
    'exe': 0x4EC1C0,
    'ours': '?CtrlAltDelete_DisplayText@@YAXVCString@@@Z',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'dt2_orig': 0x692460,
        'dt2_ours': ('map',
                     '?DisplayText@CScreenWorld@@QAEPAU__POSITION@@'
                     'ABVCString@@0HE@Z'),
        'cstrdtor_orig': 0x7FCC1A,
        'cstrdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'strlen_orig': 0x84713C,
    },
}


def _cstr(m, cobj, cap=256):
    # The characters of the CString OBJECT at `cobj`: its one word is
    # m_pchData, the bytes follow the 12-byte CStringData header.  An
    # unterminated string is cut at `cap` bytes.
    pch = struct.unpack('<I', m.uc.mem_read(cobj, 4))[0]
    data = bytearray()
    while len(data) < cap:
        b = bytes(m.uc.mem_read(pch + len(data), 1))
        if b == b'\0':
            break
        data += b
    return bytes(data)


def _display_text(m, raw):
    # raw = (screen, &speaker, &text, marker, flag), undecoded.
    return 0, [m._norm(raw[0]),
               'str:' + _cstr(m, raw[1]).decode('latin-1'),
               'str:' + _cstr(m, raw[2]).decode('latin-1'),
               '0x%08x' % raw[3], '0x%08x' % raw[4]]


def _destroy(m, raw):
    # raw = (the CString being destroyed,)
    return 0, ['str:' + _cstr(m, raw[0]).decode('latin-1')]


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    chitin = blk_alloc(0x2000)
    screen = blk_alloc(0x200)
    if side == 'orig':
        screen_load = 0x1C88
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CBaldurChitin')
        screen_load = ch['m_pEngineWorld'][0]
    # cdecl takes no this, but Machine zeroes a this block unconditionally
    # (c43d590 precedent): give it a small dummy blob.
    this = blk_alloc(4)
    # LOCKED CStringData header (nRefs=-1) + chars; a separate 4-byte cell
    # holds the pchData pointer (CString is one pointer wide, by value =
    # m_pchData).  Machine zeroes every arg block at creation, so the cell
    # must not overlap the chars (before task 259 the cell WAS the first
    # four bytes of the text: every set handed the callee an empty string,
    # invisible while the text was masked).
    text = inp['text']
    cell = blk_alloc(4)
    sbuf = blk_alloc(12 + len(text) + 1)
    pch = sbuf + 12
    m = Machine(side, pe, addrs[side], 'cdecl', this, 4,
                [('sText', cell, 4, 'val')])
    m.uc.mem_write(sbuf, struct.pack('<iii', -1, len(text), max(len(text), 4)))
    m.uc.mem_write(pch, text + b'\x00')
    m.set_arg('sText', 0, struct.pack('<I', pch))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + screen_load, struct.pack('<I', screen))
    stubs = [
        # the row's claim: which receiver the walk lands on, the two texts,
        # the forwarded marker/flag pair.  COMPARED (not inline_ok).
        {'name': 'CScreenWorld::DisplayText(4)', 'kind': 'code',
         'addr': addrs['dt2_' + side], 'conv': 'thiscall',
         'nargs': 4, 'pop': 16, 'action': _display_text},
        # the two destructions (name temp, then the by-value argument):
        # recorded by target string, compared (the real bodies would free
        # the planted buffer -- see the module docstring).
        {'name': 'CString::~CString', 'kind': 'code',
         'addr': addrs['cstrdtor_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'action': _destroy},
    ]
    # The CString::CString(LPCTSTR) call is NOT stubbed: it runs for real on
    # both sides, so the name temp is built exactly as in the game and its
    # bytes reach the comparison.  The exe's one import on that path is
    # modelled (inline_ok: the exe CALLS the CRT's lstrlenA, ours spells
    # strlen as an inline loop at 0x9B5F08 over the same bytes, so the call
    # exists on one side only -- a compiler difference, the scanned string
    # and the length are the same).
    if side == 'orig':
        stubs.append({'name': 'lstrlenA', 'kind': 'iat',
                      'addr': addrs['strlen_orig'], 'conv': 'stdcall',
                      'nargs': 1, 'pop': 4, 'action': 'strlen',
                      'arg_cstr': [True], 'inline_ok': True})
    for stub in stubs:
        m.add_stub(stub)
    return m


SETS = {
    'set1-empty': dict(text=b''),
    'set2-short': dict(text=b'Hello'),
    'set3-phrase': dict(text=b'Icewind Dale II ctrl-alt-delete text'),
    # a text that would be easy to mix up with the speaker's name: the two
    # arguments differ in every byte class
    'set4-mixed': dict(
        text=b'Ab 019 ~!@#$%^&*()_+{}|:"<>? \x80\xff\\\'.'),
}

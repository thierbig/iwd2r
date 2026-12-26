"""emu case 0x584320 CLUAConsole::CommandNotFound -- three-arm error printer.

exe body (0x584320..0x5843F4, /tmp/task162/exe584320.txt; docs/evidence/
584320.md): SEH frame, argslot at [esp+4] empty-initialized from the image
empty-CString static 0x8C1758 (0x584338, stack write), then a compare chain
on [esi] (0x584344-0x58435B):
  -3 (0x5843B5): literal ctor 0x7FCC88 builds the argslot straight from
     0x8AF718 ("I don't know how you go here, try again!").
  -2 (0x5843A7): same from 0x8AF744 ("Wrong Parameters : ...", the shipped
     double spaces + "seperate" typo).
  -1 (0x58435D): operator=(LPCSTR) 0x7FCD57 fills the sText temp
     ([esp+8]) with the prefix 0x8AF7DC ("Command not found : ");
     GetCommandWord 0x584400 (ecx = console, retbuf pushed) at 0x584372;
     `push eax` + operator+= 0x7FCFE6 appends the word; dtor 0x7FCC1A on
     sText; copy ctor 0x7FC98F lands sText into the argslot.
  default (0x5843CE): nothing constructed, nothing printed.
All arms then: lea ecx,[esi+0x38] + CtrlAltDelete_DisplayText 0x4EC1C0
(0x5843C9, thiscall-on-lane, callee pops its by-value CString arg -- the
following dtor addresses [esp+4]), [esi] = -1 (0x5843D2), final dtor on the
argslot, SEH restore, plain ret.

ours (src/CLUAConsole.cpp 0x584320 port): same switch; the -1 arm spells
`CString sText = "Command not found : " (literal ctor ??0PBD);
sText += GetCommandWord() (??Y ABV overload); CtrlAltDelete_DisplayText
(cdecl free fn ?...@@YAXVCString@@@Z, copy ctor ??0ABV into the arg slot,
caller destroys it);` -- the VC6-vs-VC9 plumbing differences (empty-init +
op=(LPCSTR) vs direct literal ctor; thiscall-on-lane vs cdecl print) are
per the parity waiver in docs/evidence/584320.md compiler traffic, so the
plumbing stubs are inline_ok and the WRITE lane carries the text.

Stub plan:
  clit  CString(const char*) -- exe 0x7FCC88 / ours ??0PBD: append_str
        with rep/at = case-owned text blob T: reads the literal chars at
        the pushed pointer (per-side image VA, masked arg) and appends
        them into T with the header update, per byte recorded -- the
        COMPARED bytes pin WHICH literal the arm chose.  rep points the
        object's own m_pchData at T (stack write, dropped from the write
        lane) so the later copy-ctor site reads the same blob on both
        sides.
  opas  CString::operator=(LPCSTR) -- exe 0x7FCD57 only (ours takes the
        direct ??0PBD path): same append_str into T, inline_ok (the
        plumbing asymmetry the waiver documents; the prefix bytes still
        compare through T).
  gcw   CLUAConsole::GetCommandWord -- RECORDED on both sides (a spelled
        game call per the waiver): thiscall, hidden retbuf pushed
        (masked), 'ret': W -- EAX comes back as the case-owned word blob
        data pointer, so the caller's `push eax` hands += the char
        pointer itself (exe 0x584377 pushes eax; ours' GCW returns
        `mov eax,[ebp+8]`, and the stub's EAX is ours to set) and
        append_str reads the word chars natively.
  pope  CString::operator+=(const CString&) -- exe 0x7FCFE6 / ours
        ??Y ABV: append_str at = T over the pushed word pointer
        (unmasked -- W is the same case-owned address on both sides);
        inline_ok (waiver plumbing; the word bytes compare through T).
  ccb   CString(const CString&) -- exe 0x7FC98F argslot <- sText, ours
        ??0ABV into the DisplayText arg slot: assign_ecx deref (the
        stored word is T on both sides -- stack writes, dropped);
        inline_ok.
  dtor  ~CString (exe 0x7FCC1A, ours ??1): plain, inline_ok (the exe
        destroys sText + the argslot on every arm incl. default; ours
        has no temp on the default arm).
  dt    CtrlAltDelete_DisplayText -- RECORDED (the print is the whole
        point): exe thiscall-on-lane 0x4EC1C0 / ours cdecl free fn ->
        declared cdecl on BOTH sides (ecx lane drops out), per-side pop
        (exe callee pops 4, ours caller cleans), arg masked (the
        per-frame argslot).  Which text was printed is pinned by T's
        compared bytes, not by the call record.

Fixture: this = 0x40 console blk, field_0 = the set's command id; T = text
blob with locked empty header (nRefs -1, nDataLength 0) so append_str
appends from empty; W = word blob (locked header + chars + NUL + pad) the
gcw stub hands back.  T must end the run holding exactly the printed text:
literal (arms -3/-2) or prefix+word (arm -1); the default arm must leave T
untouched.

Sets drive all four switch arms plus word edges on the concatenating arm:
-3, -2, -1 with a normal word, -1 with the empty word (+= appends zero
bytes), a long word, and two default ids (positive garbage and -4, the
nearest unhandled neighbour) -- field_0 must land -1 on every set, the dt
event only on the print arms.
"""

import struct

# exe listing literals (0x584320 listing; docs/evidence/584320.md).
EXE_CTOR_LIT = 0x7FCC88      # CString::CString(const char*)
EXE_OP_EQ_PCSZ = 0x7FCD57    # CString::operator=(const char*)
EXE_GCW = 0x584400           # CLUAConsole::GetCommandWord
EXE_OP_ADD = 0x7FCFE6        # CString::operator+=(const CString&)
EXE_CC = 0x7FC98F            # CString::CString(const CString&)
EXE_DTOR = 0x7FCC1A          # CString::~CString
EXE_DT = 0x4EC1C0            # CtrlAltDelete_DisplayText

CASE = {
    'name': 'CLUAConsole::CommandNotFound',
    'short': 'CLUAConsole::CommandNotFound',
    'exe': 0x584320,
    'ours': ('map', '?CommandNotFound@CLUAConsole@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CLUAConsole',
    'this_size': 0x40,
    'members': ('field_0',),
    'field_mapped': True,
    'vptr_norm': False,
    'returns': 'void',
    'extra': {
        'clit_orig': EXE_CTOR_LIT,
        'clit_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'opas_orig': EXE_OP_EQ_PCSZ,
        'gcw_orig': EXE_GCW,
        'gcw_ours': ('map', '?GetCommandWord@CLUAConsole@@QAE?AVCString@@XZ'),
        'pope_orig': EXE_OP_ADD,
        'pope_ours': ('map', '??YCString@@QAEAAV0@ABV0@@Z'),
        'ccb_orig': EXE_CC,
        'ccb_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'dtor_orig': EXE_DTOR,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'dt_orig': EXE_DT,
        'dt_ours': ('map', '?CtrlAltDelete_DisplayText@@YAXVCString@@@Z'),
    },
}

SETS = {
    's01-neg3-go-typo': dict(id=-3, word=b''),
    's02-neg2-wrongparams': dict(id=-2, word=b''),
    's03-neg1-word': dict(id=-1, word=b'vecture'),
    's04-neg1-empty-word': dict(id=-1, word=b''),
    's05-neg1-long-word': dict(id=-1, word=b'DEATHBYCHEESECAKE'),
    # default arms: nothing printed, field_0 still lands -1
    's06-default-garbage': dict(id=5, word=b''),
    's07-default-neg4': dict(id=-4, word=b''),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO  # per-side bump reset (c4a4fc0 idiom)
    this = blk_alloc(CASE['this_size'])
    text = blk_alloc(0x200)                  # T: appended print text
    T = text + 12
    n = len(inp['word'])
    blob = blk_alloc(25 + n)                 # W: the command word
    W = blob + 12

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # T header: locked + empty -> append_str appends from offset 0.
    m.uc.mem_write(T - 12, struct.pack('<iii', -1, 0, 0x1F0))
    # W: locked header + the word chars (gcw hands back W; pope reads them)
    m.uc.mem_write(W - 12, struct.pack('<iii', -1, n, 0x40)
                   + inp['word'] + b'\0')
    m.uc.mem_write(blob + 13 + n, bytes(0x100))
    # the command id the switch reads ([esi] / this->field_0)
    m.uc.mem_write(this, struct.pack('<i', inp['id']))

    # --- inline_ok CString plumbing (waiver compiler traffic) ---
    def app(name, key):
        a = addrs.get(key + '_' + side)
        if a:
            m.add_stub({'name': name, 'kind': 'code', 'addr': a,
                        'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                        'action': 'append_str', 'repoint': T, 'at': T,
                        'arg_masks': [0], 'inline_ok': True})

    app('clit', 'clit')    # literal ctor: -3/-2 arms (exe) / -1 sText (ours)
    app('opas', 'opas')    # op=(LPCSTR): exe -1 prefix fill
    app('pope', 'pope')    # +=: prefix+word append, arg = the word ptr
    m.add_stub({'name': 'ccb', 'kind': 'code', 'addr': addrs['ccb_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'action': 'assign_ecx', 'deref': True, 'inline_ok': True})
    m.add_stub({'name': 'dtor', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': 0}})

    # --- recorded game calls ---
    # GetCommandWord: hidden retbuf pushed (masked); EAX = the word blob
    # ptr -> the caller's push eax feeds += the char pointer.
    m.add_stub({'name': 'gcw', 'kind': 'code', 'addr': addrs['gcw_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0], 'default': {'ret': W}})
    # DisplayText: exe thiscall-on-lane vs ours cdecl -> cdecl on both
    # sides (ecx lane drops out), per-side pop (c5838a0 idiom).
    m.add_stub({'name': 'dt', 'kind': 'code', 'addr': addrs['dt_' + side],
                'conv': 'cdecl', 'nargs': 1,
                'pop': 4 if side == 'orig' else 0,
                'arg_masks': [0], 'default': {'ret': 0}})
    return m

"""0x4102B0 CAIScriptFile::ParseOneLine(CString sLine) -> SHORT -- the
dialog-script line state machine (thiscall, by-value CString).

sLine = CAIUtil::RemoveAllWS(sLine); sTemp = ReadToChar(sLine, '#');
branches on sLine == IF/THEN/END/COMMENT, sTemp == RESPONSE, or the
statement switch on m_parseMode:
  IF:   mode 0 -> NewConditional, mode=1; else ParseError (mode unchanged)
  THEN: mode 1 -> NewResponseSet, mode=2; else ParseError, mode=-1
  RESPONSE: mode 2 -> ReadAfterChar, ParseInt, NewResponse (undriven here);
            else ParseError
  END:  mode 2 -> SaveEntry, mode=0; else ParseError
  //:   nothing
  else when non-empty: mode 0 -> ParseError; mode 1 -> ParseTrigger;
        mode 2 ParseAction arm undriven; otherwise ParseError + mode=-1
returns m_parseMode.

The CString plumbing (copy/default/char* ctor, assignment, dtors) and the
new/delete inlined by the exe are stubbed inline_ok with pointer-copy/no-op
actions (our compat CString and the exe's MFC CString share the 4-byte
pchData layout and 12-byte header at -12); RemoveAllWS / ReadToChar /
ReadAfterChar write the planted string pointers into their sret slots.
Comparisons run REAL (exe strcmp 0x7e7a54 vs ours CStringCompare) on the
planted string bytes.  The compared stubs are ParseError / ParseTrigger /
ParseInt (args masked, counts/order pin the branch taken).  The CAICondition/
CAIResponseSet/CAIResponse allocations (exe operator new stubbed to NULL in
those branches) are only driven on the null-result paths so both images keep
the same NULL m_cur* fields; the ParseAction arm is left undriven.
"""

import struct

CASE = {
    'name': 'CAIScriptFile::ParseOneLine',
    'short': 'CAIScriptFile::ParseOneLine',
    'exe': 0x4102B0,
    'ours': ('map', '?ParseOneLine@CAIScriptFile@@QAEFVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xEE,
    'members': (),
    'field_mapped': False,
    'extra': {
        'remws_orig': 0x4210E0,
        'remws_ours': ('map', '?RemoveAllWS@CAIUtil@@SA?AVCString@@V2@@Z'),
        'readto_orig': 0x41DF20,
        'readto_ours': ('map', '?ReadToChar@CAIScriptFile@@QAE?AVCString@@ABV2@D@Z'),
        'readafter_orig': 0x41DFE0,
        'readafter_ours': ('map', '?ReadAfterChar@CAIScriptFile@@QAE?AVCString@@ABV2@D@Z'),
        'perr_orig': 0x41D310,
        'perr_ours': ('map', '?ParseError@CAIScriptFile@@QAEXVCString@@@Z'),
        'ptrig_orig': 0x410B40,
        'ptrig_ours': ('map', '?ParseTrigger@CAIScriptFile@@QAEFVCString@@@Z'),
        'pint_orig': 0x41D250,
        'pint_ours': ('map', '?ParseInt@CAIScriptFile@@QAEHVCString@@0@Z'),
        'ncond_ours': ('map', '?NewConditional@CAIScriptFile@@QAEXXZ'),
        'nrset_ours': ('map', '?NewResponseSet@CAIScriptFile@@QAEXXZ'),
        'nresp_ours': ('map', '?NewResponse@CAIScriptFile@@QAEXF@Z'),
        'save_ours': ('map', '?SaveEntry@CAIScriptFile@@QAEXXZ'),
        'caact_ours': ('map', '??0CAIAction@@QAE@XZ'),
        'cad_ours': ('map', '??1CAIAction@@QAE@XZ'),
        'cc_orig': 0x7FC98F,
        'cc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'cc0_ours': ('map', '??0CString@@QAE@XZ'),
        'cch_orig': 0x7FCC88,
        'cch_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'cd_orig': 0x7FCC1A,
        'cd_ours': ('map', '??1CString@@QAE@XZ'),
        'ceq_orig': 0x7FCD07,
        'ceq_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'ceqs_orig': 0x7FCD57,
        'opnew_orig': 0x7FC95B,
        'opdel_orig': 0x7FC984,
        'if_orig': 0x8C8438, 'if_ours': ('map', '?IF@CAIScriptFile@@2VCString@@B'),
        'then_orig': 0x8C8424, 'then_ours': ('map', '?THEN@CAIScriptFile@@2VCString@@B'),
        'end_orig': 0x8C8410, 'end_ours': ('map', '?END@CAIScriptFile@@2VCString@@B'),
        'resp_orig': 0x8C8430, 'resp_ours': ('map', '?RESPONSE@CAIScriptFile@@2VCString@@B'),
        'comment_orig': 0x8C8420, 'comment_ours': ('map', '?COMMENT@CAIScriptFile@@2VCString@@B'),
    },
    'returns': 'u16',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xEE)
    argb = blk_alloc(4)
    s_line = blk_alloc(0x40)
    s_readto = blk_alloc(0x40)
    s_readafter = blk_alloc(0x40)
    s_empty = blk_alloc(0x40)
    LINE_PTR = s_line + 12
    READTO_PTR = s_readto + 12
    READAFTER_PTR = s_readafter + 12
    EMPTY_PTR = s_empty + 12
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xEE,
                [('sLine', argb, 4, 'val')])

    def plant(blk, data):
        m.uc.mem_write(blk, struct.pack('<iii', 1, len(data), len(data)))
        m.uc.mem_write(blk + 12, data + b'\0')
    plant(s_line, inp.get('line', b''))
    plant(s_readto, inp.get('readto', b''))
    plant(s_readafter, inp.get('readafter', b''))
    plant(s_empty, b'')
    # static CString constants: dynamic initializers never run under emu
    consts = {}
    for key, text in (('if', b'IF'), ('then', b'THEN'), ('end', b'END'),
                      ('resp', b'RESPONSE'), ('comment', b'//')):
        blk = blk_alloc(0x20)
        plant(blk, text)
        consts[key] = blk + 12
        m.uc.mem_write(addrs[key + '_' + side],
                       struct.pack('<I', blk + 12))
    m.set_arg('sLine', 0, struct.pack('<I', LINE_PTR))
    m.uc.mem_write(this, struct.pack('<h', inp.get('mode', 0)))
    # cur pointers/script all zero; only mode varies
    for off in (6, 0xA, 0xE, 0x12):
        m.uc.mem_write(this + off, struct.pack('<I', 0))

    # --- CString plumbing: shared names, inline_ok ---
    m.add_stub({'name': 'CString::CString(CString const&)', 'kind': 'code',
                'addr': addrs['cc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'assign_ecx', 'ret': 'ecx', 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'CString::CString()', 'kind': 'code',
                    'addr': addrs['cc0_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'action': 'store_this', 'stores': [(0, 4, EMPTY_PTR)],
                    'ret': 'ecx', 'inline_ok': True})
    m.add_stub({'name': 'CString::CString(char const*)', 'kind': 'code',
                'addr': addrs['cch_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'store_this', 'stores': [(0, 4, EMPTY_PTR)],
                'ret': 'ecx', 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True})
    m.add_stub({'name': 'CString::operator=(CString const&)', 'kind': 'code',
                'addr': addrs['ceq_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'assign_ecx', 'ret': 'ecx', 'inline_ok': True})
    if side == 'orig':
        m.add_stub({'name': 'CString::operator=(char const*)', 'kind': 'code',
                    'addr': addrs['ceqs_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'action': 'store_this', 'stores': [(0, 4, EMPTY_PTR)],
                    'ret': 'ecx', 'inline_ok': True})
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['opnew_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['opdel_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [0],
                    'action': 'free', 'inline_ok': True})

    # --- RemoveAllWS: static cdecl, sret slot 0 / by-value arg ---
    m.add_stub({'name': 'CAIUtil::RemoveAllWS', 'kind': 'code',
                'addr': addrs['remws_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0, 'arg_masks': [0, 0],
                'ret': 'arg0', 'default': {'writes': [(0, [LINE_PTR])]},
                'inline_ok': True})
    # --- ReadToChar / ReadAfterChar: thiscall member returning CString ---
    m.add_stub({'name': 'CAIScriptFile::ReadToChar', 'kind': 'code',
                'addr': addrs['readto_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [None, 0, 0, 0xFF],
                'ret': 'arg0', 'default': {'writes': [(0, [READTO_PTR])]},
                'inline_ok': True})
    m.add_stub({'name': 'CAIScriptFile::ReadAfterChar', 'kind': 'code',
                'addr': addrs['readafter_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [None, 0, 0, 0xFF],
                'ret': 'arg0', 'default': {'writes': [(0, [READAFTER_PTR])]},
                'inline_ok': True})

    # --- ours New* method stubs (exe inlines them) ---
    if side == 'ours':
        for key, nm in (('ncond_ours', 'NewConditional'),
                        ('nrset_ours', 'NewResponseSet'),
                        ('nresp_ours', 'NewResponse'),
                        ('save_ours', 'SaveEntry')):
            m.add_stub({'name': 'CAIScriptFile::' + nm, 'kind': 'code',
                        'addr': addrs[key], 'conv': 'thiscall',
                        'nargs': 1 if nm == 'NewResponse' else 0,
                        'pop': 4 if nm == 'NewResponse' else 0,
                        'arg_masks': [0] + ([0] if nm == 'NewResponse' else []),
                        'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CAIAction::CAIAction', 'kind': 'code',
                    'addr': addrs['caact_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CAIAction::~CAIAction', 'kind': 'code',
                    'addr': addrs['cad_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})

    # --- compared parser stubs (args masked; call count/order pin branches) ---
    m.add_stub({'name': 'CAIScriptFile::ParseError', 'kind': 'code',
                'addr': addrs['perr_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CAIScriptFile::ParseTrigger', 'kind': 'code',
                'addr': addrs['ptrig_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                'default': {'ret': inp.get('trigger_ret', 0)}})
    m.add_stub({'name': 'CAIScriptFile::ParseInt', 'kind': 'code',
                'addr': addrs['pint_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, 0, 0],
                'default': {'ret': inp.get('weight', 0)}})
    return m


SETS = {
    # IF in mode 0 -> NewConditional, mode 1
    'if-mode0': dict(mode=0, line=b'IF', readto=b'IF'),
    # IF in mode 1 -> ParseError (mode stays 1)
    'if-mode1-error': dict(mode=1, line=b'IF', readto=b'IF'),
    # THEN in mode 1 -> NewResponseSet, mode 2
    'then-mode1': dict(mode=1, line=b'THEN', readto=b'THEN'),
    # THEN misplaced -> ParseError, mode -1
    'then-mode0-error': dict(mode=0, line=b'THEN', readto=b'THEN'),
    # RESPONSE misplaced (mode 0) -> ParseError
    'response-mode0-error': dict(mode=0, line=b'RESPONSE#1', readto=b'RESPONSE'),
    # END in mode 2 -> SaveEntry, mode 0
    'end-mode2': dict(mode=2, line=b'END', readto=b'END'),
    # END misplaced -> ParseError (mode unchanged)
    'end-mode1-error': dict(mode=1, line=b'END', readto=b'END'),
    # comment // -> nothing, return mode unchanged
    'comment': dict(mode=2, line=b'//', readto=b'//'),
    # empty line -> skipped, return mode unchanged
    'empty-line': dict(mode=1, line=b'', readto=b''),
    # statement in mode 0 -> ParseError
    'stmt-mode0-error': dict(mode=0, line=b'BOGUS', readto=b'BOGUS'),
    # statement in mode 1 -> ParseTrigger (returns value ignored)
    'stmt-mode1-trigger': dict(mode=1, line=b'BOGUS', readto=b'BOGUS',
                               trigger_ret=5),
    # unknown mode 3 -> ParseError + mode -1
    'stmt-mode3-error': dict(mode=3, line=b'BOGUS', readto=b'BOGUS'),
    # negative mode -1 -> ParseError + stays? sets -1
    'stmt-mode-neg': dict(mode=-1, line=b'BOGUS', readto=b'BOGUS'),
}

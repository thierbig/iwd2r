"""0x601CB0 CScreenConnection::AutoSelectServiceProvider, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 65 of the 68
basic blocks of the original.
No set reaches the assertion at 0x602029. No set reaches 0x601D4E.

Without the fix (0x601EC7, no provider selects nothing; 0x601DB4, the number
that is written back) the sets draw-0, draw-6 differ.
"""
import world

CASE = world.case(0x601CB0, 918, 'CScreenConnection', 'CScreenConnection::AutoSelectServiceProvider')

SETS = {
    'draw-0': {'seed': 3, 'set': {
        'chitin.field_110': 0,
        'chitin.m_bStartUpConnect': 0,
        'chitin.cNetwork.m_nTotalServiceProviders': 3,
        'chitin.cNetwork.m_nModemAddress': 1,
        'chitin.cNetwork.m_nSerialPort': 1,
        'chitin.cNetwork.m_nSerialBaudRate': 9600,
        'ini<Multiplayer.Last Protocol Used>': b'3',
        'ini<Multiplayer.Modem Selected>': b'',
        'ini<Multiplayer.Serial Port>': 2,
        'ini<Multiplayer.Serial Baud>': 9600,
    }},
    'draw-1': {'seed': 4, 'set': {
        'chitin.field_110': 0,
        'chitin.m_bStartUpConnect': 0,
        'chitin.cNetwork.m_nTotalServiceProviders': 3,
        'chitin.cNetwork.m_nModemAddress': 1,
        'chitin.cNetwork.m_nSerialPort': 1,
        'chitin.cNetwork.m_nSerialBaudRate': 9600,
        'ini<Multiplayer.Last Protocol Used>': b'4',
        'ini<Multiplayer.Modem Selected>': b'A',
        'ini<Multiplayer.Serial Port>': 1,
        'ini<Multiplayer.Serial Baud>': 38400,
    }},
    'draw-2': {'seed': 5, 'set': {
        'chitin.field_110': 0,
        'chitin.m_bStartUpConnect': 0,
        'chitin.cNetwork.m_nTotalServiceProviders': 3,
        'chitin.cNetwork.m_nModemAddress': 1,
        'chitin.cNetwork.m_nSerialPort': 1,
        'chitin.cNetwork.m_nSerialBaudRate': 9600,
        'ini<Multiplayer.Last Protocol Used>': b'3',
        'ini<Multiplayer.Modem Selected>': b'A',
        'ini<Multiplayer.Serial Port>': 1,
        'ini<Multiplayer.Serial Baud>': 38400,
    }},
    'draw-3': {'seed': 2, 'set': {
        'chitin.field_110': 0,
        'chitin.m_bStartUpConnect': 0,
        'chitin.cNetwork.m_nTotalServiceProviders': 3,
        'chitin.cNetwork.m_nModemAddress': -1,
        'chitin.cNetwork.m_nSerialPort': 2,
        'chitin.cNetwork.m_nSerialBaudRate': 38400,
        'ini<Multiplayer.Last Protocol Used>': b'1',
        'ini<Multiplayer.Modem Selected>': b'',
        'ini<Multiplayer.Serial Port>': 1,
        'ini<Multiplayer.Serial Baud>': 38400,
    }},
    'draw-4': {'seed': 7, 'set': {
        'chitin.field_110': 0,
        'chitin.m_bStartUpConnect': 0,
        'chitin.cNetwork.m_nTotalServiceProviders': 3,
        'chitin.cNetwork.m_nModemAddress': 1,
        'chitin.cNetwork.m_nSerialPort': 1,
        'chitin.cNetwork.m_nSerialBaudRate': 9600,
        'ini<Multiplayer.Last Protocol Used>': b'2',
        'ini<Multiplayer.Modem Selected>': b'',
        'ini<Multiplayer.Serial Port>': 2,
        'ini<Multiplayer.Serial Baud>': 38400,
    }},
    'draw-5': {'seed': 0, 'set': {
        'chitin.field_110': 0,
        'chitin.m_bStartUpConnect': 0,
        'chitin.cNetwork.m_nTotalServiceProviders': 3,
        'chitin.cNetwork.m_nModemAddress': -1,
        'chitin.cNetwork.m_nSerialPort': 1,
        'chitin.cNetwork.m_nSerialBaudRate': 38400,
        'ini<Multiplayer.Last Protocol Used>': b'0',
        'ini<Multiplayer.Modem Selected>': b'A',
        'ini<Multiplayer.Serial Port>': 1,
        'ini<Multiplayer.Serial Baud>': 38400,
    }},
    'draw-6': {'seed': 1, 'set': {
        'chitin.field_110': 0,
        'chitin.m_bStartUpConnect': 0,
        'chitin.cNetwork.m_nTotalServiceProviders': 3,
        'chitin.cNetwork.m_nModemAddress': -1,
        'chitin.cNetwork.m_nSerialPort': 1,
        'chitin.cNetwork.m_nSerialBaudRate': 38400,
        'ini<Multiplayer.Last Protocol Used>': b'3',
        'ini<Multiplayer.Modem Selected>': b'',
        'ini<Multiplayer.Serial Port>': 2,
        'ini<Multiplayer.Serial Baud>': 38400,
    }},
    'draw-7': {'seed': 6, 'set': {
        'chitin.field_110': 0,
        'chitin.m_bStartUpConnect': 0,
        'chitin.cNetwork.m_nTotalServiceProviders': 3,
        'chitin.cNetwork.m_nModemAddress': -1,
        'chitin.cNetwork.m_nSerialPort': 2,
        'chitin.cNetwork.m_nSerialBaudRate': 9600,
        'ini<Multiplayer.Last Protocol Used>': b'4',
        'ini<Multiplayer.Modem Selected>': b'A',
        'ini<Multiplayer.Serial Port>': 1,
        'ini<Multiplayer.Serial Baud>': 9600,
    }},
    'draw-8': {'seed': 9, 'set': {
        'chitin.field_110': 0,
        'chitin.m_bStartUpConnect': 0,
        'chitin.cNetwork.m_nTotalServiceProviders': 3,
        'chitin.cNetwork.m_nModemAddress': 1,
        'chitin.cNetwork.m_nSerialPort': 2,
        'chitin.cNetwork.m_nSerialBaudRate': 9600,
        'ini<Multiplayer.Last Protocol Used>': b'3',
        'ini<Multiplayer.Modem Selected>': b'A',
        'ini<Multiplayer.Serial Port>': 2,
        'ini<Multiplayer.Serial Baud>': 38400,
    }},
    'draw-9': {'seed': 20, 'set': {
        'chitin.field_110': 0,
        'chitin.m_bStartUpConnect': 0,
        'chitin.cNetwork.m_nTotalServiceProviders': 3,
        'chitin.cNetwork.m_nModemAddress': 1,
        'chitin.cNetwork.m_nSerialPort': 1,
        'chitin.cNetwork.m_nSerialBaudRate': 38400,
        'ini<Multiplayer.Last Protocol Used>': b'3',
        'ini<Multiplayer.Modem Selected>': b'A',
        'ini<Multiplayer.Serial Port>': 2,
        'ini<Multiplayer.Serial Baud>': 38400,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

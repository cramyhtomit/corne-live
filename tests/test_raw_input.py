import ctypes as ct
from types import SimpleNamespace

from corne_live.devices.windows import Device, Header, Keyboard, RawInput, RID_HEADER, RID_INPUT


def test_raw_input_filters_other_keyboard_before_reading_payload():
    calls = []
    raw = RawInput.__new__(RawInput)
    raw.selected = Device(10, "synthetic-device", "Synthetic keyboard")

    def get_data(handle, command, target, size, header_size):
        calls.append(command)
        header = Header(type=1, size=ct.sizeof(Header) + ct.sizeof(Keyboard), device=handle)
        if command == RID_HEADER:
            ct.memmove(target, ct.byref(header), ct.sizeof(header))
            return ct.sizeof(header)
        keyboard = Keyboard(make_code=0x1E, flags=0)
        ct.memmove(target, ct.byref(header), ct.sizeof(header))
        ct.memmove(ct.addressof(target) + ct.sizeof(header), ct.byref(keyboard), ct.sizeof(keyboard))
        return header.size

    raw.api = SimpleNamespace(GetRawInputData=get_data)
    assert raw.read(20) is None
    assert calls == [RID_HEADER]
    assert raw.read(10) == (0x1E, True)
    assert calls == [RID_HEADER, RID_HEADER, RID_INPUT]
    assert raw.removed(10)
    assert not raw.removed(20)
    raw.selected = None
    assert raw.read(10) is None
    assert calls == [RID_HEADER, RID_HEADER, RID_INPUT]

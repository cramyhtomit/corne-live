"""Read-only Windows Raw Input keyboard discovery and event routing."""

import ctypes as ct
from ctypes import wintypes as wt
from dataclasses import dataclass
import re

WM_INPUT = 0x00FF
WM_INPUT_DEVICE_CHANGE = 0x00FE
GIDC_REMOVAL = 2
RIM_TYPEKEYBOARD = 1
RID_INPUT = 0x10000003
RID_HEADER = 0x10000005
RIDI_DEVICENAME = 0x20000007
RIDEV_REMOVE = 0x00000001
RIDEV_INPUTSINK = 0x00000100
RIDEV_DEVNOTIFY = 0x00002000
UINT_ERROR = 0xFFFFFFFF


class DeviceListEntry(ct.Structure):
    _fields_ = [("handle", wt.HANDLE), ("type", wt.DWORD)]


class Registration(ct.Structure):
    _fields_ = [("page", wt.USHORT), ("usage", wt.USHORT), ("flags", wt.DWORD), ("target", wt.HWND)]


class Header(ct.Structure):
    _fields_ = [("type", wt.DWORD), ("size", wt.DWORD), ("device", wt.HANDLE), ("wparam", wt.WPARAM)]


class Keyboard(ct.Structure):
    _fields_ = [("make_code", wt.USHORT), ("flags", wt.USHORT), ("reserved", wt.USHORT),
                ("virtual_key", wt.USHORT), ("message", wt.UINT), ("extra", wt.ULONG)]


@dataclass(frozen=True)
class Device:
    handle: int
    path: str
    label: str


class RawInput:
    def __init__(self):
        self.api = ct.WinDLL("user32", use_last_error=True)
        self.api.GetRawInputDeviceList.argtypes = [ct.POINTER(DeviceListEntry), ct.POINTER(wt.UINT), wt.UINT]
        self.api.GetRawInputDeviceList.restype = wt.UINT
        self.api.GetRawInputDeviceInfoW.argtypes = [wt.HANDLE, wt.UINT, ct.c_void_p, ct.POINTER(wt.UINT)]
        self.api.GetRawInputDeviceInfoW.restype = wt.UINT
        self.api.RegisterRawInputDevices.argtypes = [ct.POINTER(Registration), wt.UINT, wt.UINT]
        self.api.RegisterRawInputDevices.restype = wt.BOOL
        self.api.GetRawInputData.argtypes = [wt.HANDLE, wt.UINT, ct.c_void_p, ct.POINTER(wt.UINT), wt.UINT]
        self.api.GetRawInputData.restype = wt.UINT
        self.selected: Device | None = None

    def devices(self) -> list[Device]:
        count = wt.UINT()
        size = ct.sizeof(DeviceListEntry)
        if self.api.GetRawInputDeviceList(None, ct.byref(count), size) == UINT_ERROR:
            raise ct.WinError(ct.get_last_error())
        entries = (DeviceListEntry * count.value)()
        actual = self.api.GetRawInputDeviceList(entries, ct.byref(count), size)
        if actual == UINT_ERROR:
            raise ct.WinError(ct.get_last_error())
        devices = []
        for entry in entries[:actual]:
            if entry.type != RIM_TYPEKEYBOARD or not entry.handle:
                continue
            length = wt.UINT()
            if self.api.GetRawInputDeviceInfoW(entry.handle, RIDI_DEVICENAME, None, ct.byref(length)) == UINT_ERROR or not length.value:
                continue
            buffer = ct.create_unicode_buffer(length.value)
            if self.api.GetRawInputDeviceInfoW(entry.handle, RIDI_DEVICENAME, buffer, ct.byref(length)) == UINT_ERROR:
                continue
            path = buffer.value
            ids = re.search(r"VID_([0-9A-F]{4})&PID_([0-9A-F]{4})", path, re.IGNORECASE)
            label = f"Keyboard {len(devices) + 1}"
            if ids:
                label += f" · USB {ids[1].upper()}:{ids[2].upper()}"
            devices.append(Device(entry.handle, path, label))
        return devices

    def start(self, device: Device, hwnd: int) -> None:
        if not any(item.handle == device.handle and item.path == device.path for item in self.devices()):
            raise ValueError("The selected keyboard is no longer connected. Refresh the list.")
        register = Registration(1, 6, RIDEV_INPUTSINK | RIDEV_DEVNOTIFY, hwnd)
        if not self.api.RegisterRawInputDevices(ct.byref(register), 1, ct.sizeof(register)):
            raise ct.WinError(ct.get_last_error())
        self.selected = device

    def stop(self) -> None:
        if self.selected is None:
            return
        self.selected = None
        register = Registration(1, 6, RIDEV_REMOVE, None)
        self.api.RegisterRawInputDevices(ct.byref(register), 1, ct.sizeof(register))

    def removed(self, handle: int) -> bool:
        return self.selected is not None and self.selected.handle == handle

    def read(self, handle: int) -> tuple[int, bool] | None:
        if self.selected is None:
            return None
        header = Header()
        size = wt.UINT(ct.sizeof(header))
        if self.api.GetRawInputData(handle, RID_HEADER, ct.byref(header), ct.byref(size), ct.sizeof(header)) != ct.sizeof(header):
            return None
        if header.type != RIM_TYPEKEYBOARD or header.device != self.selected.handle:
            return None
        minimum = ct.sizeof(Header) + ct.sizeof(Keyboard)
        if header.size < minimum or header.size > 256:
            return None
        buffer = ct.create_string_buffer(header.size)
        size = wt.UINT(header.size)
        result = self.api.GetRawInputData(handle, RID_INPUT, buffer, ct.byref(size), ct.sizeof(header))
        if result == UINT_ERROR or result < minimum:
            return None
        keyboard = Keyboard.from_buffer_copy(buffer, ct.sizeof(Header))
        if not keyboard.make_code or keyboard.make_code == 0xFF or keyboard.flags & 4:
            return None
        scan_code = keyboard.make_code | (0x100 if keyboard.flags & 2 else 0)
        return scan_code, not bool(keyboard.flags & 1)

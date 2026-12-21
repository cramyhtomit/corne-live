"""Read the verified W-CORNE vendor HID collection using Vial queries."""

from corne_live.keymap.model import MatrixPosition

VID = 0x55D4
PID = 0x0461
USAGE_PAGE = 0xFF60
USAGE = 0x61
REPORT_SIZE = 32
GET_UNLOCK_STATUS = bytes((0xFE, 0x05))
GET_MATRIX = bytes((0x02, 0x03))


def decode_matrix(report: bytes, positions: set[MatrixPosition]) -> set[MatrixPosition]:
    if len(report) != REPORT_SIZE or report[:2] != GET_MATRIX:
        raise ValueError("Unexpected Vial matrix reply.")
    rows = [int.from_bytes(report[offset:offset + 2], "big") for offset in range(2, 10, 2)]
    pressed = {MatrixPosition(row, col) for row, mask in enumerate(rows) for col in range(16) if mask & (1 << col)}
    if not pressed <= positions:
        raise ValueError("Vial returned switches outside the verified matrix.")
    return pressed


class VialMatrix:
    def __init__(self, positions: set[MatrixPosition]):
        self.positions = positions
        self.device = None

    def open(self) -> None:
        import hid

        devices = [device for device in hid.enumerate(VID, PID)
                   if device["usage_page"] == USAGE_PAGE and device["usage"] == USAGE]
        if len(devices) != 1:
            raise ValueError("Expected one W-CORNE Vial receiver. Check the connection.")
        device = hid.device()
        device.open_path(devices[0]["path"])
        self.device = device
        try:
            self.check_unlocked()
        except (OSError, ValueError):
            self.close()
            raise

    def request(self, command: bytes) -> bytes:
        if command not in {GET_UNLOCK_STATUS, GET_MATRIX}:
            raise ValueError("Only read-only Vial status and matrix queries are supported.")
        packet = bytes(1) + command.ljust(REPORT_SIZE, b"\x00")
        if self.device.write(packet) != len(packet):
            raise OSError("Vial request could not be sent.")
        report = bytes(self.device.read(REPORT_SIZE, timeout_ms=100))
        if len(report) != REPORT_SIZE:
            raise OSError("No complete Vial response. Close Vial and check the receiver.")
        return report

    def check_unlocked(self) -> None:
        report = self.request(GET_UNLOCK_STATUS)
        if report[0] != 1 or report[1] != 0:
            raise ValueError("Vial matrix is locked. Unlock in Vial before starting.")

    def poll(self) -> set[MatrixPosition]:
        return decode_matrix(self.request(GET_MATRIX), self.positions)

    def close(self) -> None:
        if self.device is not None:
            self.device.close()
            self.device = None

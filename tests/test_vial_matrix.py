import pytest

from corne_live.devices.vial_matrix import VialMatrix, decode_matrix, GET_MATRIX, GET_UNLOCK_STATUS
from corne_live.keymap.model import MatrixPosition


def test_matrix_report_decodes_physical_positions():
    positions = {MatrixPosition(0, 11), MatrixPosition(3, 4)}
    report = GET_MATRIX + b"\x08\x00\x00\x00\x00\x00\x00\x10" + bytes(22)
    assert decode_matrix(report, positions) == positions
    assert decode_matrix(GET_MATRIX + bytes(30), positions) == set()
    with pytest.raises(ValueError, match="outside"):
        decode_matrix(report, {MatrixPosition(0, 11)})
    with pytest.raises(ValueError, match="Unexpected"):
        decode_matrix(bytes(32), positions)


def test_matrix_request_allows_only_read_queries():
    class Device:
        def write(self, packet):
            assert packet == bytes(1) + GET_MATRIX + bytes(30)
            return len(packet)

        def read(self, length, timeout_ms):
            assert length == 32
            return GET_MATRIX + bytes(30)

    matrix = VialMatrix(set())
    matrix.device = Device()
    assert matrix.poll() == set()
    with pytest.raises(ValueError, match="read-only"):
        matrix.request(b"\x03\x01")


def test_locked_matrix_fails_closed():
    matrix = VialMatrix(set())
    matrix.request = lambda command: bytes(32) if command == GET_UNLOCK_STATUS else pytest.fail("Unexpected command")
    with pytest.raises(ValueError, match="locked"):
        matrix.check_unlocked()

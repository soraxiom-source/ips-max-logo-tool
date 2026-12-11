"""Serial transport. The transfer logic accepts any compatible byte stream."""

from time import monotonic


def transfer(port, blocks: tuple[bytes, ...], trace, timeout: float = 2.0) -> None:
    for index, block in enumerate(blocks):
        number = index + 1
        trace("TX", number, block)
        if port.write(block) != len(block):
            raise OSError(f"Short write in block {number}. Device state is unknown.")
        expected = 1 if index == 0 else len(block) + (number == len(blocks))
        received = 0
        deadline = monotonic() + timeout
        while received < expected and monotonic() < deadline:
            data = port.read(expected - received)
            if not data:
                continue
            trace("RX", number, data)
            if any(value != 0x55 for value in data):
                raise OSError(f"Unexpected ACK data in block {number}. Device state is unknown.")
            received += len(data)
        if received != expected:
            raise OSError(f"ACK timeout in block {number} ({received}/{expected}). Device state is unknown.")


def upload(path: str, blocks: tuple[bytes, ...], trace) -> None:
    import serial

    port = serial.Serial(
        port=None, baudrate=115200, bytesize=serial.EIGHTBITS,
        parity=serial.PARITY_NONE, stopbits=serial.STOPBITS_ONE,
        timeout=0.1, write_timeout=2.0, exclusive=True, xonxoff=False,
        rtscts=False, dsrdtr=False,
    )
    port.port = path
    port.dtr = False
    port.rts = False
    try:
        port.open()
        transfer(port, blocks, trace)
    finally:
        port.close()

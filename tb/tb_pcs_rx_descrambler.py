import random
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ReadOnly, RisingEdge, Timer
from cocotb_tools.runner import get_runner


def pack_block(payload: int, sh: int) -> int:
    return ((payload & ((1 << 64) - 1)) << 2) | (sh & ((1 << 2) - 1))


def unpack_block(block: int) -> tuple[int, int]:
    return (block >> 2) & ((1 << 64) - 1), block & ((1 << 2) - 1)


def descramble_payload(state: int, payload: int) -> tuple[int, int]:
    descrambled_payload = 0
    for i in range(64):
        in_bit = (payload >> i) & 1
        out_bit = in_bit ^ ((state >> 38) & 1) ^ ((state >> 57) & 1)
        descrambled_payload |= out_bit << i
        state = ((state << 1) | in_bit) & ((1 << 58) - 1)
    return state, descrambled_payload


async def rst(dut):
    dut.valid_i.value = 0
    dut.block_i.value = 0
    dut.rst_i.value = 1
    for _ in range(3):
        await RisingEdge(dut.clk_i)

    dut.rst_i.value = 0
    for _ in range(3):
        await RisingEdge(dut.clk_i)


async def init(dut):
    Clock(dut.clk_i, 6.4, unit="ns").start()
    await rst(dut)


@cocotb.test
async def test_reset(dut):
    await init(dut)

    await ReadOnly()
    assert int(dut.valid_o.value) == 0
    assert unpack_block(int(dut.block_o.value)) == (0x0000_0000_0000_0000, 0b10)


@cocotb.test
async def test_random(dut):
    await init(dut)
    state = (1 << 58) - 1

    corners = [
        0x0000_0000_0000_0000,
        0xFFFF_FFFF_FFFF_FFFF,
        0x5555_5555_5555_5555,
        0xAAAA_AAAA_AAAA_AAAA,
        *(1 << i for i in range(64)),
        *(~(1 << i) & ((1 << 64) - 1) for i in range(64)),
    ]

    for _ in range(10_000):
        payload = (
            random.choice(corners) if random.random() < 0.2 else random.getrandbits(64)
        )
        sh = random.choice([0b01, 0b10])

        dut.valid_i.value = 1
        dut.block_i.value = pack_block(payload, sh)
        state, expected = descramble_payload(state, payload)

        await RisingEdge(dut.clk_i)
        await ReadOnly()
        assert int(dut.valid_o.value) == 1
        assert unpack_block(int(dut.block_o.value)) == (expected, sh)
        await Timer(1, unit="ps")


@cocotb.test
async def test_mid_reset(dut):
    await init(dut)
    state = (1 << 58) - 1

    for _ in range(1_000):
        payload = random.getrandbits(64)
        sh = random.choice([0b01, 0b10])

        dut.valid_i.value = 1
        dut.block_i.value = pack_block(payload, sh)
        state, expected = descramble_payload(state, payload)

        await RisingEdge(dut.clk_i)
        await ReadOnly()
        assert int(dut.valid_o.value) == 1
        assert unpack_block(int(dut.block_o.value)) == (expected, sh)
        await Timer(1, unit="ps")

    dut.rst_i.value = 1
    await RisingEdge(dut.clk_i)
    await ReadOnly()
    assert int(dut.valid_o.value) == 0
    assert unpack_block(int(dut.block_o.value)) == (0x0000_0000_0000_0000, 0b10)
    await Timer(1, unit="ps")

    dut.rst_i.value = 0
    state = (1 << 58) - 1

    for _ in range(1_000):
        payload = random.getrandbits(64)
        sh = random.choice([0b01, 0b10])

        dut.valid_i.value = 1
        dut.block_i.value = pack_block(payload, sh)
        state, expected = descramble_payload(state, payload)

        await RisingEdge(dut.clk_i)
        await ReadOnly()
        assert int(dut.valid_o.value) == 1
        assert unpack_block(int(dut.block_o.value)) == (expected, sh)
        await Timer(1, unit="ps")


@cocotb.test
async def test_stall(dut):
    await init(dut)
    state = (1 << 58) - 1
    last_block = (0x0000_0000_0000_0000, 0b10)

    for _ in range(10_000):
        valid = random.getrandbits(1)
        payload = random.getrandbits(64)
        sh = random.choice([0b01, 0b10])

        dut.valid_i.value = valid
        dut.block_i.value = pack_block(payload, sh)
        if valid:
            state, expected = descramble_payload(state, payload)
            last_block = (expected, sh)

        await RisingEdge(dut.clk_i)
        await ReadOnly()
        assert int(dut.valid_o.value) == valid
        assert unpack_block(int(dut.block_o.value)) == last_block
        await Timer(1, unit="ps")


def tb_pcs_rx_descrambler():
    root = Path(__file__).resolve().parents[1]
    hdl_toplevel = "pcs_rx_descrambler"
    build_dir = root / "sim_build" / hdl_toplevel
    test_dir = root / "tb"
    sources = [
        root / "rtl" / "eth_phy_pkg.sv",
        root / "rtl" / f"{hdl_toplevel}.sv",
    ]

    runner = get_runner("verilator")
    runner.build(
        sources=sources,
        hdl_toplevel=hdl_toplevel,
        build_dir=build_dir,
        build_args=[
            "-Wall",
            "--assert",
            "--coverage",
            "--trace-fst",
            "--trace-structs",
        ],
        always=True,
        waves=True,
    )

    runner.test(
        hdl_toplevel=hdl_toplevel,
        test_module=Path(__file__).stem,
        test_dir=test_dir,
        build_dir=build_dir,
        waves=True,
    )


if __name__ == "__main__":
    tb_pcs_rx_descrambler()

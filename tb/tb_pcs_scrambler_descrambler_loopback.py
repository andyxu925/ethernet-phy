from pathlib import Path
from random import choice, getrandbits, random

import cocotb
from cocotb.clock import Clock
from cocotb.queue import Queue
from cocotb.triggers import ReadOnly, RisingEdge, Timer
from cocotb_tools.runner import get_runner


def pack_block(payload: int, sh: int) -> int:
    return ((payload & ((1 << 64) - 1)) << 2) | (sh & ((1 << 2) - 1))


def unpack_block(block: int) -> tuple[int, int]:
    return (block >> 2) & ((1 << 64) - 1), block & ((1 << 2) - 1)


async def rst(dut):
    dut.valid_i.value = 0
    dut.block_i.value = 0

    dut.tx_rst_i.value = 1
    dut.rx_rst_i.value = 1
    for _ in range(3):
        await RisingEdge(dut.clk_i)
    await Timer(1, unit="ps")

    dut.tx_rst_i.value = 0
    dut.rx_rst_i.value = 0
    for _ in range(3):
        await RisingEdge(dut.clk_i)
    await Timer(1, unit="ps")


async def init(dut):
    Clock(dut.clk_i, 6.4, unit="ns").start()
    await rst(dut)


async def step(dut, q, valid, payload, sh):
    block = pack_block(payload, sh)

    dut.valid_i.value = valid
    dut.block_i.value = block
    if valid:
        q.put_nowait(block)

    await RisingEdge(dut.clk_i)
    await ReadOnly()
    if int(dut.valid_o.value) == 1:
        assert unpack_block(int(dut.block_o.value)) == unpack_block(q.get_nowait())
    await Timer(1, unit="ps")


async def flush(dut, q):
    dut.valid_i.value = 0

    for _ in range(100):
        if q.empty():
            break

        await RisingEdge(dut.clk_i)
        await ReadOnly()
        if int(dut.valid_o.value) == 1:
            assert unpack_block(int(dut.block_o.value)) == unpack_block(q.get_nowait())
        await Timer(1, unit="ps")

    assert q.empty()


@cocotb.test
async def test_reset(dut):
    await init(dut)

    await ReadOnly()
    assert int(dut.valid_o.value) == 0
    assert unpack_block(int(dut.block_o.value)) == (0x0000_0000_0000_0000, 0b10)


@cocotb.test
async def test_random(dut):
    await init(dut)
    q = Queue()

    corners = [
        0x0000_0000_0000_0000,
        0xFFFF_FFFF_FFFF_FFFF,
        0x5555_5555_5555_5555,
        0xAAAA_AAAA_AAAA_AAAA,
        *(1 << i for i in range(64)),
        *(~(1 << i) & ((1 << 64) - 1) for i in range(64)),
    ]

    for _ in range(10_000):
        await step(
            dut,
            q,
            1,
            choice(corners) if random() < 0.2 else getrandbits(64),
            choice([0b01, 0b10]),
        )

    await flush(dut, q)


@cocotb.test
async def test_stall(dut):
    await init(dut)
    q = Queue()

    for _ in range(10_000):
        await step(
            dut,
            q,
            getrandbits(1),
            getrandbits(64),
            choice([0b01, 0b10]),
        )

    await flush(dut, q)


@cocotb.test
async def test_mid_reset_tx_rx(dut):
    await init(dut)
    q = Queue()

    for _ in range(1_000):
        await step(
            dut,
            q,
            1,
            getrandbits(64),
            choice([0b01, 0b10]),
        )

    dut.tx_rst_i.value = 1
    dut.rx_rst_i.value = 1
    for _ in range(3):
        await RisingEdge(dut.clk_i)
    await ReadOnly()
    assert int(dut.valid_o.value) == 0
    assert unpack_block(int(dut.block_o.value)) == (0x0000_0000_0000_0000, 0b10)
    await Timer(1, unit="ps")

    dut.tx_rst_i.value = 0
    dut.rx_rst_i.value = 0
    q = Queue()

    for _ in range(1_000):
        await step(
            dut,
            q,
            1,
            getrandbits(64),
            choice([0b01, 0b10]),
        )

    await flush(dut, q)


@cocotb.test
async def test_mid_reset_tx(dut):
    await init(dut)
    q = Queue()

    for _ in range(1_000):
        await step(
            dut,
            q,
            1,
            getrandbits(64),
            choice([0b01, 0b10]),
        )

    dut.tx_rst_i.value = 1
    for _ in range(3):
        await RisingEdge(dut.clk_i)
    await ReadOnly()
    assert int(dut.valid_o.value) == 0
    await Timer(1, unit="ps")

    dut.tx_rst_i.value = 0
    await RisingEdge(dut.clk_i)
    await Timer(1, unit="ps")

    dut.valid_i.value = 0
    await RisingEdge(dut.clk_i)
    await Timer(1, unit="ps")

    q = Queue()

    for _ in range(1_000):
        await step(
            dut,
            q,
            1,
            getrandbits(64),
            choice([0b01, 0b10]),
        )

    await flush(dut, q)


@cocotb.test
async def test_mid_reset_rx(dut):
    await init(dut)
    q = Queue()

    for _ in range(1_000):
        await step(
            dut,
            q,
            1,
            getrandbits(64),
            choice([0b01, 0b10]),
        )

    dut.rx_rst_i.value = 1
    for _ in range(3):
        await RisingEdge(dut.clk_i)
    await ReadOnly()
    assert int(dut.valid_o.value) == 0
    assert unpack_block(int(dut.block_o.value)) == (0x0000_0000_0000_0000, 0b10)
    await Timer(1, unit="ps")

    dut.rx_rst_i.value = 0
    await RisingEdge(dut.clk_i)
    await Timer(1, unit="ps")

    dut.valid_i.value = 0
    await RisingEdge(dut.clk_i)
    await Timer(1, unit="ps")

    q = Queue()

    for _ in range(1_000):
        await step(
            dut,
            q,
            1,
            getrandbits(64),
            choice([0b01, 0b10]),
        )

    await flush(dut, q)


def tb_pcs_scrambler_descrambler_loopback():
    root = Path(__file__).resolve().parents[1]
    hdl_toplevel = "pcs_scrambler_descrambler_loopback"
    build_dir = root / "sim_build" / hdl_toplevel
    test_dir = root / "tb"
    sources = [
        root / "rtl" / "eth_phy_pkg.sv",
        root / "rtl" / "pcs_tx_scrambler.sv",
        root / "rtl" / "pcs_rx_descrambler.sv",
        root / "tb" / f"{hdl_toplevel}.sv",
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
    tb_pcs_scrambler_descrambler_loopback()

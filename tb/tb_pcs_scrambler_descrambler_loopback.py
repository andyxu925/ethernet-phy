from random import getrandbits

import cocotb
import eth_phy_pkg as pkg
import eth_phy_ref as ref
from cocotb.clock import Clock
from cocotb.queue import Queue
from cocotb.triggers import ClockCycles, ReadOnly, RisingEdge

# from helpers import ref.CORNERS, pkg.PCS_SH_CTRL, ROOT, ref.pack_block, run, ref.unpack_block


async def rst(dut):
    dut.valid_i.value = 0
    dut.block_i.value = 0

    dut.tx_rst_i.value = 1
    dut.rx_rst_i.value = 1
    await ClockCycles(dut.clk_i, 4)

    dut.tx_rst_i.value = 0
    dut.rx_rst_i.value = 0
    await ClockCycles(dut.clk_i, 4)


async def init(dut):
    Clock(dut.clk_i, 6.4, unit="ns").start()
    await rst(dut)


async def step(dut, q, valid, payload, sh):
    await RisingEdge(dut.clk_i)
    block = ref.pack_block(payload, sh)
    dut.valid_i.value = valid
    dut.block_i.value = block
    if valid:
        q.put_nowait(block)

    await ReadOnly()
    if int(dut.valid_o.value) == 1:
        assert not q.empty()
        assert int(dut.block_o.value) == q.get_nowait()


async def flush(dut, q):
    for _ in range(100):
        if q.empty():
            break

        await RisingEdge(dut.clk_i)
        dut.valid_i.value = 0

        await ReadOnly()
        if int(dut.valid_o.value) == 1:
            assert not q.empty()
            assert int(dut.block_o.value) == q.get_nowait()

    assert q.empty()


@cocotb.test
async def test_reset(dut):
    await init(dut)

    await ReadOnly()
    assert int(dut.valid_o.value) == 0
    assert ref.unpack_block(int(dut.block_o.value)) == (0, pkg.PCS_SH_CTRL)


@cocotb.test
async def test_corners(dut):
    await init(dut)

    q = Queue()

    for payload in ref.CORNERS:
        for sh in range(4):
            await step(dut, q, 1, payload, sh)

    await flush(dut, q)


@cocotb.test
async def test_random(dut):
    await init(dut)

    q = Queue()

    for _ in range(10_000):
        await step(dut, q, 1, getrandbits(64), getrandbits(2))

    await flush(dut, q)


@cocotb.test
async def test_stall(dut):
    await init(dut)

    q = Queue()

    for _ in range(10_000):
        await step(dut, q, getrandbits(1), getrandbits(64), getrandbits(2))

    await flush(dut, q)


@cocotb.test
async def test_mid_reset_tx_rx(dut):
    await init(dut)

    q = Queue()

    for _ in range(1_000):
        await step(dut, q, 1, getrandbits(64), getrandbits(2))

    await RisingEdge(dut.clk_i)
    dut.tx_rst_i.value = 1
    dut.rx_rst_i.value = 1
    await ClockCycles(dut.clk_i, 4)
    await ReadOnly()
    assert int(dut.valid_o.value) == 0
    assert ref.unpack_block(int(dut.block_o.value)) == (0, pkg.PCS_SH_CTRL)

    await RisingEdge(dut.clk_i)
    dut.valid_i.value = 0
    dut.tx_rst_i.value = 0
    dut.rx_rst_i.value = 0
    await RisingEdge(dut.clk_i)
    await ReadOnly()
    assert int(dut.valid_o.value) == 0

    q = Queue()

    for _ in range(1_000):
        await step(dut, q, 1, getrandbits(64), getrandbits(2))

    await flush(dut, q)


@cocotb.test
async def test_mid_reset_tx(dut):
    await init(dut)

    q = Queue()

    for _ in range(1_000):
        await step(dut, q, 1, getrandbits(64), getrandbits(2))

    await RisingEdge(dut.clk_i)
    dut.tx_rst_i.value = 1
    await ClockCycles(dut.clk_i, 4)
    await ReadOnly()
    assert int(dut.valid_o.value) == 0

    await RisingEdge(dut.clk_i)
    dut.tx_rst_i.value = 0
    await RisingEdge(dut.clk_i)
    await ReadOnly()
    assert int(dut.valid_o.value) == 0

    await RisingEdge(dut.clk_i)
    dut.valid_i.value = 0
    await RisingEdge(dut.clk_i)
    await ReadOnly()
    assert int(dut.valid_o.value) == 1

    q = Queue()

    for _ in range(1_000):
        await step(dut, q, 1, getrandbits(64), getrandbits(2))

    await flush(dut, q)


@cocotb.test
async def test_mid_reset_rx(dut):
    await init(dut)

    q = Queue()

    for _ in range(1_000):
        await step(dut, q, 1, getrandbits(64), getrandbits(2))

    await RisingEdge(dut.clk_i)
    dut.rx_rst_i.value = 1
    await ClockCycles(dut.clk_i, 4)
    await ReadOnly()
    assert int(dut.valid_o.value) == 0
    assert ref.unpack_block(int(dut.block_o.value)) == (0, pkg.PCS_SH_CTRL)

    await RisingEdge(dut.clk_i)
    dut.rx_rst_i.value = 0
    await RisingEdge(dut.clk_i)
    await ReadOnly()
    assert int(dut.valid_o.value) == 1

    await RisingEdge(dut.clk_i)
    dut.valid_i.value = 0
    await RisingEdge(dut.clk_i)
    await ReadOnly()
    assert int(dut.valid_o.value) == 1

    q = Queue()

    for _ in range(1_000):
        await step(dut, q, 1, getrandbits(64), getrandbits(2))

    await flush(dut, q)


def tb_pcs_scrambler_descrambler_loopback():
    hdl_toplevel = "pcs_scrambler_descrambler_loopback"
    sources = (
        ref.ROOT / "rtl" / "eth_phy_pkg.sv",
        ref.ROOT / "rtl" / "pcs_tx_scrambler.sv",
        ref.ROOT / "rtl" / "pcs_rx_descrambler.sv",
        ref.ROOT / "tb" / f"{hdl_toplevel}.sv",
    )

    ref.run(hdl_toplevel, sources)


if __name__ == "__main__":
    tb_pcs_scrambler_descrambler_loopback()

from random import getrandbits

import cocotb
import eth_phy_ref as ref
from cocotb.clock import Clock
from cocotb.queue import Queue
from cocotb.triggers import ClockCycles, ReadOnly, RisingEdge
from eth_phy_pkg import *

EBLOCK_T = ref.PCS_BLOCK_ERR
LBLOCK_T = ref.PCS_BLOCK_O0O4


async def init(dut):
    Clock(dut.clk_i, 6.4, unit="ns").start()
    dut.rst_i.value = 1
    dut.tx_raw_i.value = ref.XMII_WORD_IDLE

    await ClockCycles(dut.clk_i, 4)
    dut.rst_i.value = 0


async def step(dut, q, vec):
    await RisingEdge(dut.clk_i)
    dut.tx_raw_i.value = vec[0]
    q.put_nowait(vec[1])

    await ReadOnly()
    assert not q.empty()
    assert int(dut.tx_coded_o.value) == q.get_nowait()


async def flush(dut, q):
    for _ in range(100):
        if q.empty():
            break

        await RisingEdge(dut.clk_i)
        dut.tx_raw_i.value = ref.XMII_WORD_IDLE

        await ReadOnly()
        assert not q.empty()
        assert int(dut.tx_coded_o.value) == q.get_nowait()


@cocotb.test
async def test_reset(dut):
    Clock(dut.clk_i, 6.4, unit="ns").start()
    dut.rst_i.value = 1
    dut.tx_raw_i.value = ref.XMII_WORD_IDLE

    await ClockCycles(dut.clk_i, 4)
    await ReadOnly()
    assert int(dut.tx_coded_o.value) == LBLOCK_T

    await ClockCycles(dut.clk_i, 4)
    dut.rst_i.value = 0

    await RisingEdge(dut.clk_i)
    await ReadOnly()
    assert int(dut.tx_coded_o.value) == ref.PCS_BLOCK_IDLE


@cocotb.test
async def test_corners(dut):
    await init(dut)
    q = Queue()
    q.put_nowait(ref.PCS_BLOCK_IDLE)

    for control_vector in ref.CONTROL_VECTORS:
        await step(dut, q, control_vector)

    for start_vector in ref.START_VECTORS.values():
        for terminate_vector in ref.TERMINATE_VECTORS.values():
            await step(dut, q, start_vector)
            await step(dut, q, terminate_vector)

    for start_vector in ref.START_VECTORS.values():
        for terminate_vector in ref.TERMINATE_VECTORS.values():
            await step(dut, q, start_vector)
            for _ in range(getrandbits(8)):
                await step(dut, q, ref.data_vector(getrandbits(64)))
            await step(dut, q, terminate_vector)

    for start_vector in ref.START_VECTORS.values():
        for terminate_vector in ref.TERMINATE_VECTORS.values():
            await step(dut, q, start_vector)
            for _ in range(getrandbits(8)):
                await step(dut, q, ref.data_vector(getrandbits(64)))
            await step(dut, q, terminate_vector)
            for _ in range(getrandbits(8)):
                await step(dut, q, ref.IDLE_VECTOR)

    for start_vector in ref.START_VECTORS.values():
        await step(dut, q, ref.ERR_VECTOR)
        for _ in range(getrandbits(8)):
            await step(dut, q, ref.ERR_VECTOR)
        for _ in range(getrandbits(8)):
            await step(dut, q, (start_vector[0], EBLOCK_T))
        await step(dut, q, ref.IDLE_VECTOR)

    for start_vector in ref.START_VECTORS.values():
        await step(dut, q, (ref.XMII_WORD_DATA, EBLOCK_T))
        for _ in range(getrandbits(8)):
            await step(dut, q, ref.ERR_VECTOR)
        for _ in range(getrandbits(8)):
            await step(dut, q, (start_vector[0], EBLOCK_T))
        await step(dut, q, ref.IDLE_VECTOR)

    for start_vector in ref.START_VECTORS.values():
        for terminate_vector in ref.TERMINATE_VECTORS.values():
            await step(dut, q, (terminate_vector[0], EBLOCK_T))
            for _ in range(getrandbits(8)):
                await step(dut, q, ref.ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, (start_vector[0], EBLOCK_T))
            await step(dut, q, ref.IDLE_VECTOR)

    for start_vector in ref.START_VECTORS.values():
        await step(dut, q, start_vector)
        await step(dut, q, ref.ERR_VECTOR)
        for _ in range(getrandbits(8)):
            await step(dut, q, ref.ERR_VECTOR)
        for _ in range(getrandbits(8)):
            await step(dut, q, (start_vector[0], EBLOCK_T))
        await step(dut, q, ref.IDLE_VECTOR)

    for start_vector in ref.START_VECTORS.values():
        for control_vector in ref.CONTROL_VECTORS:
            await step(dut, q, start_vector)
            await step(dut, q, (control_vector[0], EBLOCK_T))
            for _ in range(getrandbits(8)):
                await step(dut, q, ref.ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, (start_vector[0], EBLOCK_T))
            await step(dut, q, ref.IDLE_VECTOR)

    for start_vector in ref.START_VECTORS.values():
        await step(dut, q, start_vector)
        await step(dut, q, (start_vector[0], EBLOCK_T))
        for _ in range(getrandbits(8)):
            await step(dut, q, ref.ERR_VECTOR)
        for _ in range(getrandbits(8)):
            await step(dut, q, (start_vector[0], EBLOCK_T))
        await step(dut, q, ref.IDLE_VECTOR)

    for start_vector in ref.START_VECTORS.values():
        for terminate_vector in ref.TERMINATE_VECTORS.values():
            await step(dut, q, start_vector)
            await step(dut, q, terminate_vector)
            await step(dut, q, ref.ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, ref.ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, (start_vector[0], EBLOCK_T))
            await step(dut, q, ref.IDLE_VECTOR)

    for start_vector in ref.START_VECTORS.values():
        for terminate_vector in ref.TERMINATE_VECTORS.values():
            await step(dut, q, start_vector)
            await step(dut, q, terminate_vector)
            await step(dut, q, (ref.XMII_WORD_DATA, EBLOCK_T))
            for _ in range(getrandbits(8)):
                await step(dut, q, ref.ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, (start_vector[0], EBLOCK_T))
            await step(dut, q, ref.IDLE_VECTOR)

    for start_vector in ref.START_VECTORS.values():
        for terminate_vector in ref.TERMINATE_VECTORS.values():
            await step(dut, q, start_vector)
            await step(dut, q, terminate_vector)
            await step(dut, q, (terminate_vector[0], EBLOCK_T))
            for _ in range(getrandbits(8)):
                await step(dut, q, ref.ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, (start_vector[0], EBLOCK_T))
            await step(dut, q, ref.IDLE_VECTOR)

    for start_vector in ref.START_VECTORS.values():
        for control_vector in ref.CONTROL_VECTORS:
            await step(dut, q, ref.ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, ref.ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, (start_vector[0], EBLOCK_T))
            await step(dut, q, control_vector)
            await step(dut, q, ref.IDLE_VECTOR)

    for start_vector in ref.START_VECTORS.values():
        for terminate_vector in ref.TERMINATE_VECTORS.values():
            await step(dut, q, ref.ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, ref.ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, (start_vector[0], EBLOCK_T))
            await step(dut, q, ref.DATA_VECTOR)
            await step(dut, q, terminate_vector)
            await step(dut, q, ref.IDLE_VECTOR)

    for start_vector in ref.START_VECTORS.values():
        for terminate_vector in ref.TERMINATE_VECTORS.values():
            await step(dut, q, ref.ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, ref.ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, (start_vector[0], EBLOCK_T))
            await step(dut, q, terminate_vector)
            await step(dut, q, ref.IDLE_VECTOR)

    await flush(dut, q)


@cocotb.test
async def test_mid_reset(dut):
    await init(dut)
    dut.tx_raw_i.value = ref.XMII_WORD_ERR

    await RisingEdge(dut.clk_i)
    dut.rst_i.value = 1

    await ReadOnly()
    assert int(dut.tx_coded_o.value) == EBLOCK_T

    await ClockCycles(dut.clk_i, 4)
    dut.rst_i.value = 0
    dut.tx_raw_i.value = ref.XMII_WORD_DATA

    await ReadOnly()
    assert int(dut.tx_coded_o.value) == LBLOCK_T

    for terminate_vector in ref.TERMINATE_VECTORS.values():
        await RisingEdge(dut.clk_i)
        dut.rst_i.value = 1

        await ReadOnly()
        assert int(dut.tx_coded_o.value) == EBLOCK_T

        await ClockCycles(dut.clk_i, 4)
        dut.rst_i.value = 0
        dut.tx_raw_i.value = terminate_vector[0]

        await ReadOnly()
        assert int(dut.tx_coded_o.value) == LBLOCK_T

    await RisingEdge(dut.clk_i)
    dut.rst_i.value = 1

    await ReadOnly()
    assert int(dut.tx_coded_o.value) == EBLOCK_T

    await ClockCycles(dut.clk_i, 4)
    dut.rst_i.value = 0
    dut.tx_raw_i.value = ref.XMII_WORD_IDLE

    await ReadOnly()
    assert int(dut.tx_coded_o.value) == LBLOCK_T

    await RisingEdge(dut.clk_i)
    dut.rst_i.value = 1

    await ReadOnly()
    assert int(dut.tx_coded_o.value) == ref.PCS_BLOCK_IDLE

    await ClockCycles(dut.clk_i, 4)
    dut.rst_i.value = 0
    dut.tx_raw_i.value = ref.XMII_WORD_S0

    await ReadOnly()
    assert int(dut.tx_coded_o.value) == LBLOCK_T

    await RisingEdge(dut.clk_i)
    dut.rst_i.value = 1

    await ReadOnly()
    assert int(dut.tx_coded_o.value) == ref.PCS_BLOCK_S0

    await RisingEdge(dut.clk_i)
    dut.rst_i.value = 0
    dut.tx_raw_i.value = ref.XMII_WORD_S0

    await ReadOnly()
    assert int(dut.tx_coded_o.value) == LBLOCK_T

    await RisingEdge(dut.clk_i)
    dut.tx_raw_i.value = ref.XMII_WORD_T0

    await ReadOnly()
    assert int(dut.tx_coded_o.value) == ref.PCS_BLOCK_S0

    await RisingEdge(dut.clk_i)
    dut.rst_i.value = 1

    await ReadOnly()
    assert int(dut.tx_coded_o.value) == ref.PCS_BLOCK_T0

    await RisingEdge(dut.clk_i)
    await ReadOnly()
    assert int(dut.tx_coded_o.value) == LBLOCK_T


def tb_pcs_tx_encoder():
    hdl_toplevel = "pcs_tx_encoder"
    sources = (
        ref.ROOT / "rtl" / "eth_phy_pkg.sv",
        ref.ROOT / "rtl" / f"{hdl_toplevel}.sv",
    )

    ref.run(hdl_toplevel, sources)


if __name__ == "__main__":
    tb_pcs_tx_encoder()

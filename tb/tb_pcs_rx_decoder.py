from random import getrandbits

import cocotb
import eth_phy_ref as ref
from cocotb.clock import Clock
from cocotb.queue import Queue
from cocotb.triggers import ClockCycles, ReadOnly, RisingEdge

EBLOCK_R = ref.XMII_WORD_ERR
LBLOCK_R = ref.XMII_WORD_O0O4


async def reset(dut):
    await ClockCycles(dut.clk_i, 4)
    dut.rst_i.value = 1
    dut.rx_coded_i.value = ref.PCS_BLOCK_IDLE

    await ClockCycles(dut.clk_i, 4)
    await ReadOnly()
    assert int(dut.rx_raw_o.value) == LBLOCK_R

    await ClockCycles(dut.clk_i, 4)
    dut.rst_i.value = 0


async def init(dut):
    Clock(dut.clk_i, 6.4, unit="ns").start()
    await reset(dut)


async def step(dut, q, vec):
    await RisingEdge(dut.clk_i)
    dut.rx_coded_i.value = vec[1]
    q.put_nowait(vec[0])

    await ReadOnly()
    assert not q.empty()
    assert int(dut.rx_raw_o.value) == q.get_nowait()


async def flush(dut, q):
    for _ in range(100):
        if q.empty():
            break

        await RisingEdge(dut.clk_i)
        dut.rx_coded_i.value = ref.PCS_BLOCK_IDLE

        await ReadOnly()
        assert not q.empty()
        assert int(dut.rx_raw_o.value) == q.get_nowait()


@cocotb.test
async def test_cold_reset(dut):
    await init(dut)

    await RisingEdge(dut.clk_i)
    await ReadOnly()
    assert int(dut.rx_raw_o.value) == ref.XMII_WORD_IDLE


@cocotb.test
async def test_warm_reset(dut):
    await init(dut)
    q = Queue()
    q.put_nowait(ref.XMII_WORD_IDLE)
    q.put_nowait(ref.XMII_WORD_IDLE)

    for control_vector in ref.CONTROL_VECTORS:
        await step(dut, q, control_vector)
        await reset(dut)
        q = Queue()
        q.put_nowait(ref.XMII_WORD_IDLE)
        q.put_nowait(ref.XMII_WORD_IDLE)

    for start_vector in ref.START_VECTORS.values():
        await step(dut, q, start_vector)
        await reset(dut)
        q = Queue()
        q.put_nowait(ref.XMII_WORD_IDLE)
        q.put_nowait(ref.XMII_WORD_IDLE)

    for start_vector in ref.START_VECTORS.values():
        for terminate_vector in ref.TERMINATE_VECTORS.values():
            await step(dut, q, start_vector)
            await step(dut, q, terminate_vector)
            await reset(dut)
            q = Queue()
            q.put_nowait(ref.XMII_WORD_IDLE)
            q.put_nowait(ref.XMII_WORD_IDLE)

    await step(dut, q, ref.ERR_VECTOR)
    await reset(dut)
    q = Queue()
    q.put_nowait(ref.XMII_WORD_IDLE)
    q.put_nowait(ref.XMII_WORD_IDLE)

    await flush(dut, q)


@cocotb.test
async def test_corners(dut):
    await init(dut)
    q = Queue()
    q.put_nowait(ref.XMII_WORD_IDLE)
    q.put_nowait(ref.XMII_WORD_IDLE)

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

    await flush(dut, q)


@cocotb.test
async def test_error_entry(dut):
    await init(dut)
    q = Queue()
    q.put_nowait(ref.XMII_WORD_IDLE)
    q.put_nowait(ref.XMII_WORD_IDLE)

    # RX_C: R_TYPE(rx_coded) = E -> RX_E
    await step(dut, q, ref.ERR_VECTOR)
    await step(dut, q, ref.IDLE_VECTOR)
    # RX_C: R_TYPE(rx_coded) = D -> RX_E
    await step(dut, q, (EBLOCK_R, ref.DATA_VECTOR[1]))
    await step(dut, q, ref.IDLE_VECTOR)
    # RX_C: R_TYPE(rx_coded) = T -> RX_E
    for terminate_vector in ref.TERMINATE_VECTORS.values():
        await step(dut, q, (EBLOCK_R, terminate_vector[1]))
        await step(dut, q, ref.IDLE_VECTOR)

    # RX_D: (R_TYPE(rx_coded) = T * R_TYPE_NEXT = E) -> RX_E
    for start_vector in ref.START_VECTORS.values():
        for terminate_vector in ref.TERMINATE_VECTORS.values():
            await step(dut, q, start_vector)
            await step(dut, q, (EBLOCK_R, terminate_vector[1]))
            await step(dut, q, ref.ERR_VECTOR)
            await step(dut, q, ref.IDLE_VECTOR)
    # RX_D: (R_TYPE(rx_coded) = T * R_TYPE_NEXT = D) -> RX_E
    for start_vector in ref.START_VECTORS.values():
        for terminate_vector in ref.TERMINATE_VECTORS.values():
            await step(dut, q, start_vector)
            await step(dut, q, (EBLOCK_R, terminate_vector[1]))
            await step(dut, q, ref.DATA_VECTOR)
            await step(dut, q, terminate_vector)
            await step(dut, q, ref.IDLE_VECTOR)
    # RX_D: (R_TYPE(rx_coded) = T * R_TYPE_NEXT = T) -> RX_E
    for start_vector in ref.START_VECTORS.values():
        for terminate_vector in ref.TERMINATE_VECTORS.values():
            await step(dut, q, start_vector)
            await step(dut, q, (EBLOCK_R, terminate_vector[1]))
            await step(dut, q, (EBLOCK_R, terminate_vector[1]))
            await step(dut, q, ref.DATA_VECTOR)
            await step(dut, q, terminate_vector)
            await step(dut, q, ref.IDLE_VECTOR)

    # RX_D: R_TYPE(rx_coded) = C -> RX_E
    for start_vector in ref.START_VECTORS.values():
        await step(dut, q, start_vector)
        await step(dut, q, (EBLOCK_R, ref.IDLE_VECTOR[1]))
        await step(dut, q, ref.IDLE_VECTOR)
    # RX_D: R_TYPE(rx_coded) = S -> RX_E
    for start_vector in ref.START_VECTORS.values():
        await step(dut, q, start_vector)
        await step(dut, q, (EBLOCK_R, start_vector[1]))
        await step(dut, q, ref.IDLE_VECTOR)
    # RX_D: R_TYPE(rx_coded) = E -> RX_E
    for start_vector in ref.START_VECTORS.values():
        await step(dut, q, start_vector)
        await step(dut, q, ref.ERR_VECTOR)
        await step(dut, q, ref.IDLE_VECTOR)

    await flush(dut, q)


@cocotb.test
async def test_error_exit(dut):
    await init(dut)
    q = Queue()
    q.put_nowait(ref.XMII_WORD_IDLE)
    q.put_nowait(ref.XMII_WORD_IDLE)

    # RX_E: R_TYPE(rx_coded) = D -> RX_D
    for terminate_vector in ref.TERMINATE_VECTORS.values():
        await step(dut, q, ref.ERR_VECTOR)
        await step(dut, q, ref.DATA_VECTOR)
        await step(dut, q, terminate_vector)
        await step(dut, q, ref.IDLE_VECTOR)
    # RX_E: R_TYPE(rx_coded) = C -> RX_C
    await step(dut, q, ref.ERR_VECTOR)
    await step(dut, q, ref.IDLE_VECTOR)

    # RX_E: (R_TYPE(rx_coded) = T * R_TYPE_NEXT = C) -> RX_T
    for terminate_vector in ref.TERMINATE_VECTORS.values():
        await step(dut, q, ref.ERR_VECTOR)
        await step(dut, q, terminate_vector)
        await step(dut, q, ref.IDLE_VECTOR)
    # RX_E: (R_TYPE(rx_coded) = T * R_TYPE_NEXT = S) -> RX_T
    for start_vector in ref.START_VECTORS.values():
        for terminate_vector in ref.TERMINATE_VECTORS.values():
            await step(dut, q, ref.ERR_VECTOR)
            await step(dut, q, terminate_vector)
            await step(dut, q, start_vector)
            await step(dut, q, terminate_vector)
            await step(dut, q, ref.IDLE_VECTOR)

    # RX_E: (R_TYPE(rx_coded) = T * R_TYPE_NEXT = E) -> RX_E
    for terminate_vector in ref.TERMINATE_VECTORS.values():
        await step(dut, q, ref.ERR_VECTOR)
        await step(dut, q, (EBLOCK_R, terminate_vector[1]))
        await step(dut, q, ref.ERR_VECTOR)
        await step(dut, q, ref.IDLE_VECTOR)
    # RX_E: (R_TYPE(rx_coded) = T * R_TYPE_NEXT = D) -> RX_E
    for terminate_vector in ref.TERMINATE_VECTORS.values():
        await step(dut, q, ref.ERR_VECTOR)
        await step(dut, q, (EBLOCK_R, terminate_vector[1]))
        await step(dut, q, ref.DATA_VECTOR)
        await step(dut, q, terminate_vector)
        await step(dut, q, ref.IDLE_VECTOR)
    # RX_E: (R_TYPE(rx_coded) = T * R_TYPE_NEXT = T) -> RX_E
    for terminate_vector in ref.TERMINATE_VECTORS.values():
        await step(dut, q, ref.ERR_VECTOR)
        await step(dut, q, (EBLOCK_R, terminate_vector[1]))
        await step(dut, q, terminate_vector)
        await step(dut, q, ref.IDLE_VECTOR)

    # RX_E: R_TYPE(rx_coded) = E -> RX_E
    await step(dut, q, ref.ERR_VECTOR)
    await step(dut, q, ref.ERR_VECTOR)
    await step(dut, q, ref.IDLE_VECTOR)
    # RX_E: R_TYPE(rx_coded) = S -> RX_E
    for start_vector in ref.START_VECTORS.values():
        await step(dut, q, ref.ERR_VECTOR)
        await step(dut, q, (EBLOCK_R, start_vector[1]))
        await step(dut, q, ref.IDLE_VECTOR)

    await flush(dut, q)


@cocotb.test
async def test_invalid_sync_headers(dut):
    await init(dut)
    q = Queue()
    q.put_nowait(ref.XMII_WORD_IDLE)
    q.put_nowait(ref.XMII_WORD_IDLE)

    for sh in (0b00, 0b11):
        # RX_C: R_TYPE(rx_coded) = E -> RX_E
        await step(dut, q, (EBLOCK_R, (ref.IDLE_VECTOR[1] & ~0b11) | sh))
        await step(dut, q, ref.IDLE_VECTOR)

        # RX_D: R_TYPE(rx_coded) = E -> RX_E
        for start_vector in ref.START_VECTORS.values():
            await step(dut, q, start_vector)
            await step(dut, q, (EBLOCK_R, (ref.IDLE_VECTOR[1] & ~0b11) | sh))
            await step(dut, q, ref.IDLE_VECTOR)

        # RX_D: (R_TYPE(rx_coded) = T * R_TYPE_NEXT = E) -> RX_E
        for start_vector in ref.START_VECTORS.values():
            for terminate_vector in ref.TERMINATE_VECTORS.values():
                await step(dut, q, start_vector)
                await step(dut, q, (EBLOCK_R, terminate_vector[1]))
                await step(dut, q, (EBLOCK_R, (ref.IDLE_VECTOR[1] & ~0b11) | sh))
                await step(dut, q, ref.IDLE_VECTOR)

        # RX_E: R_TYPE(rx_coded) = E -> RX_E
        await step(dut, q, (EBLOCK_R, (ref.IDLE_VECTOR[1] & ~0b11) | sh))
        await step(dut, q, (EBLOCK_R, (ref.IDLE_VECTOR[1] & ~0b11) | sh))
        await step(dut, q, ref.IDLE_VECTOR)

    await flush(dut, q)


def tb_pcs_rx_decoder():
    hdl_toplevel = "pcs_rx_decoder"
    sources = (
        ref.ROOT / "rtl" / "eth_phy_pkg.sv",
        ref.ROOT / "rtl" / f"{hdl_toplevel}.sv",
    )

    ref.run(hdl_toplevel, sources)


if __name__ == "__main__":
    tb_pcs_rx_decoder()

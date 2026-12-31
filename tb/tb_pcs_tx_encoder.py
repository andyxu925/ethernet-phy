from random import getrandbits

import cocotb
from cocotb.clock import Clock
from cocotb.queue import Queue
from cocotb.triggers import ClockCycles, ReadOnly, RisingEdge
from eth_phy_pkg import *
from helpers import ROOT, run


def concat(*fields: tuple[int, int]) -> int:
    out = 0
    for value, width in fields:
        out = (out << width) | (value & ((1 << width) - 1))
    return out


def xmii_pack(ctrl: int, data: int) -> int:
    return ((ctrl & ((1 << 8) - 1)) << 64) | (data & ((1 << 64) - 1))


def pcs_pack(payload: int, sh: int) -> int:
    return ((payload & ((1 << 64) - 1)) << 2) | (sh & ((1 << 2) - 1))


def data_vector(payload: int) -> tuple[int, int]:
    return (xmii_pack(XMII_TXC_DDDD_DDDD, payload), pcs_pack(payload, PCS_SH_DATA))


XMII_WORD_DATA = xmii_pack(
    XMII_TXC_DDDD_DDDD,
    concat(
        *[(0xAA, 8)] * 8,
    ),
)

XMII_WORD_IDLE = xmii_pack(
    XMII_TXC_CCCC_CCCC,
    concat(
        *[(XMII_IDLE, 8)] * 8,
    ),
)

XMII_WORD_ERR = xmii_pack(
    XMII_TXC_CCCC_CCCC,
    concat(
        *[(XMII_ERR, 8)] * 8,
    ),
)

XMII_WORD_O4 = xmii_pack(
    XMII_TXC_DDDC_CCCC,
    concat(
        (XMII_SEQ_REMOTE_FAULT, 24),
        (XMII_SEQ, 8),
        *[(XMII_IDLE, 8)] * 4,
    ),
)

XMII_WORD_S4 = xmii_pack(
    XMII_TXC_DDDC_CCCC,
    concat(
        *[(0xAA, 8)] * 3,
        (XMII_START, 8),
        *[(XMII_IDLE, 8)] * 4,
    ),
)

XMII_WORD_O0S4 = xmii_pack(
    XMII_TXC_DDDC_DDDC,
    concat(
        *[(0xAA, 8)] * 3,
        (XMII_START, 8),
        (XMII_SEQ_LOCAL_FAULT, 24),
        (XMII_SEQ, 8),
    ),
)

XMII_WORD_O0O4 = xmii_pack(
    XMII_TXC_DDDC_DDDC,
    concat(
        (XMII_SEQ_LOCAL_FAULT, 24),
        (XMII_SEQ, 8),
        (XMII_SEQ_LOCAL_FAULT, 24),
        (XMII_SEQ, 8),
    ),
)

XMII_WORD_S0 = xmii_pack(
    XMII_TXC_DDDD_DDDC,
    concat(
        *[(0xAA, 8)] * 7,
        (XMII_START, 8),
    ),
)

XMII_WORD_O0 = xmii_pack(
    XMII_TXC_CCCC_DDDC,
    concat(
        *[(XMII_IDLE, 8)] * 4,
        (XMII_SEQ_REMOTE_FAULT, 24),
        (XMII_SEQ, 8),
    ),
)

XMII_WORD_T0 = xmii_pack(
    XMII_TXC_CCCC_CCCC,
    concat(
        *[(XMII_IDLE, 8)] * 7,
        (XMII_TERM, 8),
    ),
)

XMII_WORD_T1 = xmii_pack(
    XMII_TXC_CCCC_CCTD,
    concat(
        *[(XMII_IDLE, 8)] * 6,
        (XMII_TERM, 8),
        (0xAA, 8),
    ),
)

XMII_WORD_T2 = xmii_pack(
    XMII_TXC_CCCC_CTDD,
    concat(
        *[(XMII_IDLE, 8)] * 5,
        (XMII_TERM, 8),
        *[(0xAA, 8)] * 2,
    ),
)

XMII_WORD_T3 = xmii_pack(
    XMII_TXC_CCCC_TDDD,
    concat(
        *[(XMII_IDLE, 8)] * 4,
        (XMII_TERM, 8),
        *[(0xAA, 8)] * 3,
    ),
)

XMII_WORD_T4 = xmii_pack(
    XMII_TXC_CCCT_DDDD,
    concat(
        *[(XMII_IDLE, 8)] * 3,
        (XMII_TERM, 8),
        *[(0xAA, 8)] * 4,
    ),
)

XMII_WORD_T5 = xmii_pack(
    XMII_TXC_CCTD_DDDD,
    concat(
        *[(XMII_IDLE, 8)] * 2,
        (XMII_TERM, 8),
        *[(0xAA, 8)] * 5,
    ),
)

XMII_WORD_T6 = xmii_pack(
    XMII_TXC_CTDD_DDDD,
    concat(
        (XMII_IDLE, 8),
        (XMII_TERM, 8),
        *[(0xAA, 8)] * 6,
    ),
)

XMII_WORD_T7 = xmii_pack(
    XMII_TXC_TDDD_DDDD,
    concat(
        (XMII_TERM, 8),
        *[(0xAA, 8)] * 7,
    ),
)


PCS_BLOCK_DATA = pcs_pack(
    concat(
        *[(0xAA, 8)] * 8,
    ),
    PCS_SH_DATA,
)

PCS_BLOCK_IDLE = pcs_pack(
    concat(
        *[(PCS_CTRL_IDLE, 7)] * 8,
        (PCS_BT_C, 8),
    ),
    PCS_SH_CTRL,
)

PCS_BLOCK_ERR = pcs_pack(
    concat(
        *[(PCS_CTRL_ERR, 7)] * 8,
        (PCS_BT_C, 8),
    ),
    PCS_SH_CTRL,
)

PCS_BLOCK_O4 = pcs_pack(
    concat(
        (XMII_SEQ_REMOTE_FAULT, 24),
        (PCS_O_CODE_SEQ, 4),
        *[(PCS_CTRL_IDLE, 7)] * 4,
        (PCS_BT_O4, 8),
    ),
    PCS_SH_CTRL,
)

PCS_BLOCK_S4 = pcs_pack(
    concat(
        *[(0xAA, 8)] * 3,
        (0b0000, 4),
        *[(PCS_CTRL_IDLE, 7)] * 4,
        (PCS_BT_S4, 8),
    ),
    PCS_SH_CTRL,
)

PCS_BLOCK_O0S4 = pcs_pack(
    concat(
        *[(0xAA, 8)] * 3,
        (0b0000, 4),
        (PCS_O_CODE_SEQ, 4),
        (XMII_SEQ_LOCAL_FAULT, 24),
        (PCS_BT_O0S4, 8),
    ),
    PCS_SH_CTRL,
)

PCS_BLOCK_O0O4 = pcs_pack(
    concat(
        (XMII_SEQ_LOCAL_FAULT, 24),
        *[(PCS_O_CODE_SEQ, 4)] * 2,
        (XMII_SEQ_LOCAL_FAULT, 24),
        (PCS_BT_O0O4, 8),
    ),
    PCS_SH_CTRL,
)

PCS_BLOCK_S0 = pcs_pack(
    concat(
        *[(0xAA, 8)] * 7,
        (PCS_BT_S0, 8),
    ),
    PCS_SH_CTRL,
)

PCS_BLOCK_O0 = pcs_pack(
    concat(
        *[(PCS_CTRL_IDLE, 7)] * 4,
        (PCS_O_CODE_SEQ, 4),
        (XMII_SEQ_REMOTE_FAULT, 24),
        (PCS_BT_O0, 8),
    ),
    PCS_SH_CTRL,
)

PCS_BLOCK_T0 = pcs_pack(
    concat(
        *[(PCS_CTRL_IDLE, 7)] * 7,
        (0b0000000, 7),
        (PCS_BT_T0, 8),
    ),
    PCS_SH_CTRL,
)

PCS_BLOCK_T1 = pcs_pack(
    concat(
        *[(PCS_CTRL_IDLE, 7)] * 6,
        (0b000000, 6),
        (0xAA, 8),
        (PCS_BT_T1, 8),
    ),
    PCS_SH_CTRL,
)

PCS_BLOCK_T2 = pcs_pack(
    concat(
        *[(PCS_CTRL_IDLE, 7)] * 5,
        (0b00000, 5),
        *[(0xAA, 8)] * 2,
        (PCS_BT_T2, 8),
    ),
    PCS_SH_CTRL,
)

PCS_BLOCK_T3 = pcs_pack(
    concat(
        *[(PCS_CTRL_IDLE, 7)] * 4,
        (0b0000, 4),
        *[(0xAA, 8)] * 3,
        (PCS_BT_T3, 8),
    ),
    PCS_SH_CTRL,
)

PCS_BLOCK_T4 = pcs_pack(
    concat(
        *[(PCS_CTRL_IDLE, 7)] * 3,
        (0b000, 3),
        *[(0xAA, 8)] * 4,
        (PCS_BT_T4, 8),
    ),
    PCS_SH_CTRL,
)

PCS_BLOCK_T5 = pcs_pack(
    concat(
        *[(PCS_CTRL_IDLE, 7)] * 2,
        (0b00, 2),
        *[(0xAA, 8)] * 5,
        (PCS_BT_T5, 8),
    ),
    PCS_SH_CTRL,
)

PCS_BLOCK_T6 = pcs_pack(
    concat(
        (PCS_CTRL_IDLE, 7),
        (0b0, 1),
        *[(0xAA, 8)] * 6,
        (PCS_BT_T6, 8),
    ),
    PCS_SH_CTRL,
)

PCS_BLOCK_T7 = pcs_pack(
    concat(
        *[(0xAA, 8)] * 7,
        (PCS_BT_T7, 8),
    ),
    PCS_SH_CTRL,
)

IDLE_VECTOR = (XMII_WORD_IDLE, PCS_BLOCK_IDLE)
DATA_VECTOR = (XMII_WORD_DATA, PCS_BLOCK_DATA)
ERR_VECTOR = (XMII_WORD_ERR, PCS_BLOCK_ERR)

START_VECTORS = {
    "S4": (XMII_WORD_S4, PCS_BLOCK_S4),
    "O0S4": (XMII_WORD_O0S4, PCS_BLOCK_O0S4),
    "S0": (XMII_WORD_S0, PCS_BLOCK_S0),
}

ORDERED_SET_VECTORS = {
    "O4": (XMII_WORD_O4, PCS_BLOCK_O4),
    "O0O4": (XMII_WORD_O0O4, PCS_BLOCK_O0O4),
    "O0": (XMII_WORD_O0, PCS_BLOCK_O0),
}

TERMINATE_VECTORS = {
    "T0": (XMII_WORD_T0, PCS_BLOCK_T0),
    "T1": (XMII_WORD_T1, PCS_BLOCK_T1),
    "T2": (XMII_WORD_T2, PCS_BLOCK_T2),
    "T3": (XMII_WORD_T3, PCS_BLOCK_T3),
    "T4": (XMII_WORD_T4, PCS_BLOCK_T4),
    "T5": (XMII_WORD_T5, PCS_BLOCK_T5),
    "T6": (XMII_WORD_T6, PCS_BLOCK_T6),
    "T7": (XMII_WORD_T7, PCS_BLOCK_T7),
}

CONTROL_VECTORS = (
    IDLE_VECTOR,
    *ORDERED_SET_VECTORS.values(),
)

EBLOCK_T = PCS_BLOCK_ERR
LBLOCK_T = PCS_BLOCK_O0O4


async def init(dut):
    Clock(dut.clk_i, 6.4, unit="ns").start()
    dut.rst_i.value = 1
    dut.tx_raw_i.value = XMII_WORD_IDLE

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
        dut.tx_raw_i.value = XMII_WORD_IDLE

        await ReadOnly()
        assert not q.empty()
        assert int(dut.tx_coded_o.value) == q.get_nowait()


@cocotb.test
async def test_reset(dut):
    Clock(dut.clk_i, 6.4, unit="ns").start()
    dut.rst_i.value = 1
    dut.tx_raw_i.value = XMII_WORD_IDLE

    await ClockCycles(dut.clk_i, 4)
    await ReadOnly()
    assert int(dut.tx_coded_o.value) == LBLOCK_T

    await ClockCycles(dut.clk_i, 4)
    dut.rst_i.value = 0

    await RisingEdge(dut.clk_i)
    await ReadOnly()
    assert int(dut.tx_coded_o.value) == PCS_BLOCK_IDLE


@cocotb.test
async def test_corners(dut):
    await init(dut)
    q = Queue()
    q.put_nowait(PCS_BLOCK_IDLE)

    for control_vector in CONTROL_VECTORS:
        await step(dut, q, control_vector)

    for start_vector in START_VECTORS.values():
        for terminate_vector in TERMINATE_VECTORS.values():
            await step(dut, q, start_vector)
            await step(dut, q, terminate_vector)

    for start_vector in START_VECTORS.values():
        for terminate_vector in TERMINATE_VECTORS.values():
            await step(dut, q, start_vector)
            for _ in range(getrandbits(8)):
                await step(dut, q, data_vector(getrandbits(64)))
            await step(dut, q, terminate_vector)

    for start_vector in START_VECTORS.values():
        for terminate_vector in TERMINATE_VECTORS.values():
            await step(dut, q, start_vector)
            for _ in range(getrandbits(8)):
                await step(dut, q, data_vector(getrandbits(64)))
            await step(dut, q, terminate_vector)
            for _ in range(getrandbits(8)):
                await step(dut, q, IDLE_VECTOR)

    for start_vector in START_VECTORS.values():
        await step(dut, q, ERR_VECTOR)
        for _ in range(getrandbits(8)):
            await step(dut, q, ERR_VECTOR)
        for _ in range(getrandbits(8)):
            await step(dut, q, (start_vector[0], EBLOCK_T))
        await step(dut, q, IDLE_VECTOR)

    for start_vector in START_VECTORS.values():
        await step(dut, q, (XMII_WORD_DATA, EBLOCK_T))
        for _ in range(getrandbits(8)):
            await step(dut, q, ERR_VECTOR)
        for _ in range(getrandbits(8)):
            await step(dut, q, (start_vector[0], EBLOCK_T))
        await step(dut, q, IDLE_VECTOR)

    for start_vector in START_VECTORS.values():
        for terminate_vector in TERMINATE_VECTORS.values():
            await step(dut, q, (terminate_vector[0], EBLOCK_T))
            for _ in range(getrandbits(8)):
                await step(dut, q, ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, (start_vector[0], EBLOCK_T))
            await step(dut, q, IDLE_VECTOR)

    for start_vector in START_VECTORS.values():
        await step(dut, q, start_vector)
        await step(dut, q, ERR_VECTOR)
        for _ in range(getrandbits(8)):
            await step(dut, q, ERR_VECTOR)
        for _ in range(getrandbits(8)):
            await step(dut, q, (start_vector[0], EBLOCK_T))
        await step(dut, q, IDLE_VECTOR)

    for start_vector in START_VECTORS.values():
        for control_vector in CONTROL_VECTORS:
            await step(dut, q, start_vector)
            await step(dut, q, (control_vector[0], EBLOCK_T))
            for _ in range(getrandbits(8)):
                await step(dut, q, ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, (start_vector[0], EBLOCK_T))
            await step(dut, q, IDLE_VECTOR)

    for start_vector in START_VECTORS.values():
        await step(dut, q, start_vector)
        await step(dut, q, (start_vector[0], EBLOCK_T))
        for _ in range(getrandbits(8)):
            await step(dut, q, ERR_VECTOR)
        for _ in range(getrandbits(8)):
            await step(dut, q, (start_vector[0], EBLOCK_T))
        await step(dut, q, IDLE_VECTOR)

    for start_vector in START_VECTORS.values():
        for terminate_vector in TERMINATE_VECTORS.values():
            await step(dut, q, start_vector)
            await step(dut, q, terminate_vector)
            await step(dut, q, ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, (start_vector[0], EBLOCK_T))
            await step(dut, q, IDLE_VECTOR)

    for start_vector in START_VECTORS.values():
        for terminate_vector in TERMINATE_VECTORS.values():
            await step(dut, q, start_vector)
            await step(dut, q, terminate_vector)
            await step(dut, q, (XMII_WORD_DATA, EBLOCK_T))
            for _ in range(getrandbits(8)):
                await step(dut, q, ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, (start_vector[0], EBLOCK_T))
            await step(dut, q, IDLE_VECTOR)

    for start_vector in START_VECTORS.values():
        for terminate_vector in TERMINATE_VECTORS.values():
            await step(dut, q, start_vector)
            await step(dut, q, terminate_vector)
            await step(dut, q, (terminate_vector[0], EBLOCK_T))
            for _ in range(getrandbits(8)):
                await step(dut, q, ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, (start_vector[0], EBLOCK_T))
            await step(dut, q, IDLE_VECTOR)

    for start_vector in START_VECTORS.values():
        for control_vector in CONTROL_VECTORS:
            await step(dut, q, ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, (start_vector[0], EBLOCK_T))
            await step(dut, q, control_vector)
            await step(dut, q, IDLE_VECTOR)

    for start_vector in START_VECTORS.values():
        for terminate_vector in TERMINATE_VECTORS.values():
            await step(dut, q, ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, (start_vector[0], EBLOCK_T))
            await step(dut, q, DATA_VECTOR)
            await step(dut, q, terminate_vector)
            await step(dut, q, IDLE_VECTOR)

    for start_vector in START_VECTORS.values():
        for terminate_vector in TERMINATE_VECTORS.values():
            await step(dut, q, ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, ERR_VECTOR)
            for _ in range(getrandbits(8)):
                await step(dut, q, (start_vector[0], EBLOCK_T))
            await step(dut, q, terminate_vector)
            await step(dut, q, IDLE_VECTOR)

    await flush(dut, q)


@cocotb.test
async def test_mid_reset(dut):
    await init(dut)
    dut.tx_raw_i.value = XMII_WORD_ERR

    await RisingEdge(dut.clk_i)
    dut.rst_i.value = 1

    await ReadOnly()
    assert int(dut.tx_coded_o.value) == EBLOCK_T

    await ClockCycles(dut.clk_i, 4)
    dut.rst_i.value = 0
    dut.tx_raw_i.value = XMII_WORD_DATA

    await ReadOnly()
    assert int(dut.tx_coded_o.value) == LBLOCK_T

    for terminate_vector in TERMINATE_VECTORS.values():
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
    dut.tx_raw_i.value = XMII_WORD_IDLE

    await ReadOnly()
    assert int(dut.tx_coded_o.value) == LBLOCK_T

    await RisingEdge(dut.clk_i)
    dut.rst_i.value = 1

    await ReadOnly()
    assert int(dut.tx_coded_o.value) == PCS_BLOCK_IDLE

    await ClockCycles(dut.clk_i, 4)
    dut.rst_i.value = 0
    dut.tx_raw_i.value = XMII_WORD_S0

    await ReadOnly()
    assert int(dut.tx_coded_o.value) == LBLOCK_T

    await RisingEdge(dut.clk_i)
    dut.rst_i.value = 1

    await ReadOnly()
    assert int(dut.tx_coded_o.value) == PCS_BLOCK_S0

    await RisingEdge(dut.clk_i)
    dut.rst_i.value = 0
    dut.tx_raw_i.value = XMII_WORD_S0

    await ReadOnly()
    assert int(dut.tx_coded_o.value) == LBLOCK_T

    await RisingEdge(dut.clk_i)
    dut.tx_raw_i.value = XMII_WORD_T0

    await ReadOnly()
    assert int(dut.tx_coded_o.value) == PCS_BLOCK_S0

    await RisingEdge(dut.clk_i)
    dut.rst_i.value = 1

    await ReadOnly()
    assert int(dut.tx_coded_o.value) == PCS_BLOCK_T0

    await RisingEdge(dut.clk_i)
    await ReadOnly()
    assert int(dut.tx_coded_o.value) == LBLOCK_T


def tb_pcs_tx_encoder():
    hdl_toplevel = "pcs_tx_encoder"
    sources = (
        ROOT / "rtl" / "eth_phy_pkg.sv",
        ROOT / "rtl" / f"{hdl_toplevel}.sv",
    )

    run(hdl_toplevel, sources)


if __name__ == "__main__":
    tb_pcs_tx_encoder()

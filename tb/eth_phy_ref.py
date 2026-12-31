from pathlib import Path

import eth_phy_pkg as pkg

ROOT = Path(__file__).resolve().parents[1]
CORNERS = (
    0x0000_0000_0000_0000,
    0xFFFF_FFFF_FFFF_FFFF,
    0x5555_5555_5555_5555,
    0xAAAA_AAAA_AAAA_AAAA,
    *(1 << i for i in range(64)),
    *(~(1 << i) & ((1 << 64) - 1) for i in range(64)),
)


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
    return (
        xmii_pack(pkg.XMII_TXC_DDDD_DDDD, payload),
        pcs_pack(payload, pkg.PCS_SH_DATA),
    )


def pack_block(payload: int, sh: int) -> int:
    return ((payload & ((1 << 64) - 1)) << 2) | (sh & ((1 << 2) - 1))


def unpack_block(block: int) -> tuple[int, int]:
    return (block >> 2) & ((1 << 64) - 1), block & ((1 << 2) - 1)


def scramble_payload(state: int, payload: int) -> tuple[int, int]:
    scrambled_payload = 0
    for i in range(64):
        in_bit = (payload >> i) & 1
        out_bit = in_bit ^ ((state >> 38) & 1) ^ ((state >> 57) & 1)
        scrambled_payload |= out_bit << i
        state = ((state << 1) | out_bit) & ((1 << 58) - 1)
    return state, scrambled_payload


def descramble_payload(state: int, payload: int) -> tuple[int, int]:
    descrambled_payload = 0
    for i in range(64):
        in_bit = (payload >> i) & 1
        out_bit = in_bit ^ ((state >> 38) & 1) ^ ((state >> 57) & 1)
        descrambled_payload |= out_bit << i
        state = ((state << 1) | in_bit) & ((1 << 58) - 1)
    return state, descrambled_payload


XMII_WORD_DATA = xmii_pack(
    pkg.XMII_TXC_DDDD_DDDD,
    concat(
        *[(0xAA, 8)] * 8,
    ),
)

XMII_WORD_IDLE = xmii_pack(
    pkg.XMII_TXC_CCCC_CCCC,
    concat(
        *[(pkg.XMII_IDLE, 8)] * 8,
    ),
)

XMII_WORD_ERR = xmii_pack(
    pkg.XMII_TXC_CCCC_CCCC,
    concat(
        *[(pkg.XMII_ERR, 8)] * 8,
    ),
)

XMII_WORD_O4 = xmii_pack(
    pkg.XMII_TXC_DDDC_CCCC,
    concat(
        (pkg.XMII_SEQ_REMOTE_FAULT, 24),
        (pkg.XMII_SEQ, 8),
        *[(pkg.XMII_IDLE, 8)] * 4,
    ),
)

XMII_WORD_S4 = xmii_pack(
    pkg.XMII_TXC_DDDC_CCCC,
    concat(
        *[(0xAA, 8)] * 3,
        (pkg.XMII_START, 8),
        *[(pkg.XMII_IDLE, 8)] * 4,
    ),
)

XMII_WORD_O0S4 = xmii_pack(
    pkg.XMII_TXC_DDDC_DDDC,
    concat(
        *[(0xAA, 8)] * 3,
        (pkg.XMII_START, 8),
        (pkg.XMII_SEQ_LOCAL_FAULT, 24),
        (pkg.XMII_SEQ, 8),
    ),
)

XMII_WORD_O0O4 = xmii_pack(
    pkg.XMII_TXC_DDDC_DDDC,
    concat(
        (pkg.XMII_SEQ_LOCAL_FAULT, 24),
        (pkg.XMII_SEQ, 8),
        (pkg.XMII_SEQ_LOCAL_FAULT, 24),
        (pkg.XMII_SEQ, 8),
    ),
)

XMII_WORD_S0 = xmii_pack(
    pkg.XMII_TXC_DDDD_DDDC,
    concat(
        *[(0xAA, 8)] * 7,
        (pkg.XMII_START, 8),
    ),
)

XMII_WORD_O0 = xmii_pack(
    pkg.XMII_TXC_CCCC_DDDC,
    concat(
        *[(pkg.XMII_IDLE, 8)] * 4,
        (pkg.XMII_SEQ_REMOTE_FAULT, 24),
        (pkg.XMII_SEQ, 8),
    ),
)

XMII_WORD_T0 = xmii_pack(
    pkg.XMII_TXC_CCCC_CCCC,
    concat(
        *[(pkg.XMII_IDLE, 8)] * 7,
        (pkg.XMII_TERM, 8),
    ),
)

XMII_WORD_T1 = xmii_pack(
    pkg.XMII_TXC_CCCC_CCTD,
    concat(
        *[(pkg.XMII_IDLE, 8)] * 6,
        (pkg.XMII_TERM, 8),
        (0xAA, 8),
    ),
)

XMII_WORD_T2 = xmii_pack(
    pkg.XMII_TXC_CCCC_CTDD,
    concat(
        *[(pkg.XMII_IDLE, 8)] * 5,
        (pkg.XMII_TERM, 8),
        *[(0xAA, 8)] * 2,
    ),
)

XMII_WORD_T3 = xmii_pack(
    pkg.XMII_TXC_CCCC_TDDD,
    concat(
        *[(pkg.XMII_IDLE, 8)] * 4,
        (pkg.XMII_TERM, 8),
        *[(0xAA, 8)] * 3,
    ),
)

XMII_WORD_T4 = xmii_pack(
    pkg.XMII_TXC_CCCT_DDDD,
    concat(
        *[(pkg.XMII_IDLE, 8)] * 3,
        (pkg.XMII_TERM, 8),
        *[(0xAA, 8)] * 4,
    ),
)

XMII_WORD_T5 = xmii_pack(
    pkg.XMII_TXC_CCTD_DDDD,
    concat(
        *[(pkg.XMII_IDLE, 8)] * 2,
        (pkg.XMII_TERM, 8),
        *[(0xAA, 8)] * 5,
    ),
)

XMII_WORD_T6 = xmii_pack(
    pkg.XMII_TXC_CTDD_DDDD,
    concat(
        (pkg.XMII_IDLE, 8),
        (pkg.XMII_TERM, 8),
        *[(0xAA, 8)] * 6,
    ),
)

XMII_WORD_T7 = xmii_pack(
    pkg.XMII_TXC_TDDD_DDDD,
    concat(
        (pkg.XMII_TERM, 8),
        *[(0xAA, 8)] * 7,
    ),
)

PCS_BLOCK_DATA = pcs_pack(
    concat(
        *[(0xAA, 8)] * 8,
    ),
    pkg.PCS_SH_DATA,
)

PCS_BLOCK_IDLE = pcs_pack(
    concat(
        *[(pkg.PCS_CTRL_IDLE, 7)] * 8,
        (pkg.PCS_BT_C, 8),
    ),
    pkg.PCS_SH_CTRL,
)

PCS_BLOCK_ERR = pcs_pack(
    concat(
        *[(pkg.PCS_CTRL_ERR, 7)] * 8,
        (pkg.PCS_BT_C, 8),
    ),
    pkg.PCS_SH_CTRL,
)

PCS_BLOCK_O4 = pcs_pack(
    concat(
        (pkg.XMII_SEQ_REMOTE_FAULT, 24),
        (pkg.PCS_O_CODE_SEQ, 4),
        *[(pkg.PCS_CTRL_IDLE, 7)] * 4,
        (pkg.PCS_BT_O4, 8),
    ),
    pkg.PCS_SH_CTRL,
)

PCS_BLOCK_S4 = pcs_pack(
    concat(
        *[(0xAA, 8)] * 3,
        (0b0000, 4),
        *[(pkg.PCS_CTRL_IDLE, 7)] * 4,
        (pkg.PCS_BT_S4, 8),
    ),
    pkg.PCS_SH_CTRL,
)

PCS_BLOCK_O0S4 = pcs_pack(
    concat(
        *[(0xAA, 8)] * 3,
        (0b0000, 4),
        (pkg.PCS_O_CODE_SEQ, 4),
        (pkg.XMII_SEQ_LOCAL_FAULT, 24),
        (pkg.PCS_BT_O0S4, 8),
    ),
    pkg.PCS_SH_CTRL,
)

PCS_BLOCK_O0O4 = pcs_pack(
    concat(
        (pkg.XMII_SEQ_LOCAL_FAULT, 24),
        *[(pkg.PCS_O_CODE_SEQ, 4)] * 2,
        (pkg.XMII_SEQ_LOCAL_FAULT, 24),
        (pkg.PCS_BT_O0O4, 8),
    ),
    pkg.PCS_SH_CTRL,
)

PCS_BLOCK_S0 = pcs_pack(
    concat(
        *[(0xAA, 8)] * 7,
        (pkg.PCS_BT_S0, 8),
    ),
    pkg.PCS_SH_CTRL,
)

PCS_BLOCK_O0 = pcs_pack(
    concat(
        *[(pkg.PCS_CTRL_IDLE, 7)] * 4,
        (pkg.PCS_O_CODE_SEQ, 4),
        (pkg.XMII_SEQ_REMOTE_FAULT, 24),
        (pkg.PCS_BT_O0, 8),
    ),
    pkg.PCS_SH_CTRL,
)

PCS_BLOCK_T0 = pcs_pack(
    concat(
        *[(pkg.PCS_CTRL_IDLE, 7)] * 7,
        (0b0000000, 7),
        (pkg.PCS_BT_T0, 8),
    ),
    pkg.PCS_SH_CTRL,
)

PCS_BLOCK_T1 = pcs_pack(
    concat(
        *[(pkg.PCS_CTRL_IDLE, 7)] * 6,
        (0b000000, 6),
        (0xAA, 8),
        (pkg.PCS_BT_T1, 8),
    ),
    pkg.PCS_SH_CTRL,
)

PCS_BLOCK_T2 = pcs_pack(
    concat(
        *[(pkg.PCS_CTRL_IDLE, 7)] * 5,
        (0b00000, 5),
        *[(0xAA, 8)] * 2,
        (pkg.PCS_BT_T2, 8),
    ),
    pkg.PCS_SH_CTRL,
)

PCS_BLOCK_T3 = pcs_pack(
    concat(
        *[(pkg.PCS_CTRL_IDLE, 7)] * 4,
        (0b0000, 4),
        *[(0xAA, 8)] * 3,
        (pkg.PCS_BT_T3, 8),
    ),
    pkg.PCS_SH_CTRL,
)

PCS_BLOCK_T4 = pcs_pack(
    concat(
        *[(pkg.PCS_CTRL_IDLE, 7)] * 3,
        (0b000, 3),
        *[(0xAA, 8)] * 4,
        (pkg.PCS_BT_T4, 8),
    ),
    pkg.PCS_SH_CTRL,
)

PCS_BLOCK_T5 = pcs_pack(
    concat(
        *[(pkg.PCS_CTRL_IDLE, 7)] * 2,
        (0b00, 2),
        *[(0xAA, 8)] * 5,
        (pkg.PCS_BT_T5, 8),
    ),
    pkg.PCS_SH_CTRL,
)

PCS_BLOCK_T6 = pcs_pack(
    concat(
        (pkg.PCS_CTRL_IDLE, 7),
        (0b0, 1),
        *[(0xAA, 8)] * 6,
        (pkg.PCS_BT_T6, 8),
    ),
    pkg.PCS_SH_CTRL,
)

PCS_BLOCK_T7 = pcs_pack(
    concat(
        *[(0xAA, 8)] * 7,
        (pkg.PCS_BT_T7, 8),
    ),
    pkg.PCS_SH_CTRL,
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


def run(hdl_toplevel: str, sources: tuple[Path, ...]) -> None:
    from cocotb_tools.runner import get_runner

    build_dir = ROOT / "sim_build" / hdl_toplevel
    test_module = f"tb_{hdl_toplevel}"
    test_dir = ROOT / "tb"

    runner = get_runner("verilator")
    runner.build(
        sources=sources,
        build_args=["-Wall"],
        hdl_toplevel=hdl_toplevel,
        build_dir=build_dir,
    )

    runner.test(
        test_module=test_module,
        hdl_toplevel=hdl_toplevel,
        build_dir=build_dir,
        test_dir=test_dir,
    )

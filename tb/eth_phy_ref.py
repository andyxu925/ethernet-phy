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

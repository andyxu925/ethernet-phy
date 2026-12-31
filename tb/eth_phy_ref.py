from pathlib import Path

from cocotb_tools.runner import get_runner

ROOT = Path(__file__).resolve().parents[1]

PCS_SH_CTRL = 0b01
PCS_SH_DATA = 0b10

CORNERS = (
    0x0000_0000_0000_0000,
    0xFFFF_FFFF_FFFF_FFFF,
    0x5555_5555_5555_5555,
    0xAAAA_AAAA_AAAA_AAAA,
    *(1 << i for i in range(64)),
    *(~(1 << i) & ((1 << 64) - 1) for i in range(64)),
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

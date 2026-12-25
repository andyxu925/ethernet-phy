from pathlib import Path

from cocotb_tools.runner import get_runner

ROOT = Path(__file__).resolve().parents[1]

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

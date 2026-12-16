"""Unit tests for Chapter 41 TCO, LTO-9 archival, and migration break-even models."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_SCRIPT = Path(__file__).with_name("tco_migration_model.py")
_SPEC = importlib.util.spec_from_file_location("tco_migration_model", _SCRIPT)
assert _SPEC is not None and _SPEC.loader is not None
_MOD = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _MOD
_SPEC.loader.exec_module(_MOD)


def test_cloud_migration_payback_is_positive_and_fast() -> None:
    pricing = _MOD.CloudTierPricing()
    baseline = _MOD.CloudWorkload(
        raw_gib=102_400.0,
        compression_ratio=1.8,
        monthly_egress_fraction=0.10,
        monthly_get_requests=5_000_000,
        encode_mib_per_s_per_core=25.0,
        decode_mib_per_s_per_core=200.0,
    )
    target = _MOD.CloudWorkload(
        raw_gib=102_400.0,
        compression_ratio=3.5,
        monthly_egress_fraction=0.10,
        monthly_get_requests=250_000,
        encode_mib_per_s_per_core=120.0,
        decode_mib_per_s_per_core=850.0,
    )
    res = _MOD.evaluate_migration_payback(baseline, target, pricing)
    assert res.monthly_usd_saved > 500.0
    assert 0.0 < res.financial_payback_months < 1.0
    assert 0.0 < res.energy_payback_months < 0.25


def test_lto9_shoe_shining_and_nvme_io_crossover() -> None:
    lto_raw_no_hw = _MOD.evaluate_lto9_archive(
        raw_tb=500.0, precompressed_ratio=1.0, host_rate_mb_s=250.0, drive_hw_ratio=1.0
    )
    lto_raw_hw = _MOD.evaluate_lto9_archive(
        raw_tb=500.0, precompressed_ratio=1.0, host_rate_mb_s=250.0, drive_hw_ratio=2.5
    )
    lto_pre = _MOD.evaluate_lto9_archive(
        raw_tb=500.0, precompressed_ratio=2.5, host_rate_mb_s=250.0, drive_hw_ratio=2.5
    )
    assert lto_raw_no_hw.cartridges_needed == 28
    assert lto_raw_no_hw.shoe_shining_risk is False
    assert lto_raw_hw.cartridges_needed == 12
    assert lto_raw_hw.shoe_shining_risk is True
    assert lto_pre.cartridges_needed == 12
    assert lto_pre.shoe_shining_risk is False
    assert lto_pre.cartridges_needed < lto_raw_no_hw.cartridges_needed

    # Fast parallel codec beats raw 6 GB/s NVMe; serial slow decoder bottlenecks below raw I/O
    assert _MOD.effective_io_bandwidth_gb_s(6.0, 2.5, 24.0) == 15.0
    assert _MOD.effective_io_bandwidth_gb_s(6.0, 4.0, 1.5) == 1.5

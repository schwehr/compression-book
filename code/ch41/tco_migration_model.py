"""Total Cost of Ownership (TCO), energy payback, and migration break-even models.

Companion engineering model for Chapter 41 (*Economics, TCO, and Migration
Strategies*) covering:
1. Cloud object storage (S3/GCS) monthly storage + GET request + egress TCO.
2. LTO-9 tape archival media savings and shoe-shining stream rate safety check.
3. NVMe / DRAM effective-bandwidth speedup vs. CPU decompression ceiling.
4. One-time migration recompression cost, monthly payback, and energy break-even.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CloudTierPricing:
    """Illustrative cloud object-storage pricing parameters (USD & kWh)."""

    storage_usd_per_gib_month: float = 0.023
    get_usd_per_1k_requests: float = 0.0004
    egress_usd_per_gib: float = 0.09
    cpu_usd_per_core_hour: float = 0.04
    cpu_watts_per_core: float = 12.0
    net_kwh_per_gib_egress: float = 0.015


@dataclass(frozen=True)
class CloudWorkload:
    """Dataset size, codec ratio, monthly read fraction, and chunking layout."""

    raw_gib: float
    compression_ratio: float
    monthly_egress_fraction: float
    monthly_get_requests: int
    encode_mib_per_s_per_core: float
    decode_mib_per_s_per_core: float


@dataclass(frozen=True)
class CloudTcoResult:
    """Monthly recurring cost and one-time re-encode cost."""

    compressed_gib: float
    monthly_storage_usd: float
    monthly_egress_usd: float
    monthly_get_usd: float
    monthly_total_usd: float
    one_time_encode_usd: float
    one_time_encode_kwh: float
    monthly_net_egress_kwh: float


@dataclass(frozen=True)
class LtoArchiveResult:
    """LTO-9 cartridge requirement and shoe-shining safety assessment."""

    cartridges_needed: int
    media_cost_usd: float
    effective_tape_write_mb_s: float
    shoe_shining_risk: bool


@dataclass(frozen=True)
class MigrationPaybackResult:
    """Financial and energy break-even horizon when migrating codecs."""

    monthly_usd_saved: float
    financial_payback_months: float
    monthly_kwh_saved: float
    energy_payback_months: float


def evaluate_cloud_tco(workload: CloudWorkload, pricing: CloudTierPricing) -> CloudTcoResult:
    """Compute monthly S3/GCS TCO, egress energy, and initial encoding expense."""
    if workload.compression_ratio <= 0.0 or workload.encode_mib_per_s_per_core <= 0.0:
        raise ValueError("Compression ratio and throughput must be strictly positive")

    comp_gib = workload.raw_gib / workload.compression_ratio
    egressed_gib = comp_gib * workload.monthly_egress_fraction

    storage_usd = comp_gib * pricing.storage_usd_per_gib_month
    egress_usd = egressed_gib * pricing.egress_usd_per_gib
    get_usd = (workload.monthly_get_requests / 1000.0) * pricing.get_usd_per_1k_requests

    raw_mib = workload.raw_gib * 1024.0
    encode_core_hours = (raw_mib / workload.encode_mib_per_s_per_core) / 3600.0
    one_time_usd = encode_core_hours * pricing.cpu_usd_per_core_hour
    one_time_kwh = encode_core_hours * (pricing.cpu_watts_per_core / 1000.0)
    monthly_net_kwh = egressed_gib * pricing.net_kwh_per_gib_egress

    return CloudTcoResult(
        compressed_gib=comp_gib,
        monthly_storage_usd=storage_usd,
        monthly_egress_usd=egress_usd,
        monthly_get_usd=get_usd,
        monthly_total_usd=storage_usd + egress_usd + get_usd,
        one_time_encode_usd=one_time_usd,
        one_time_encode_kwh=one_time_kwh,
        monthly_net_egress_kwh=monthly_net_kwh,
    )


def evaluate_lto9_archive(
    raw_tb: float,
    precompressed_ratio: float,
    host_rate_mb_s: float,
    drive_hw_ratio: float = 2.5,
    cartridge_native_tb: float = 18.0,
    cartridge_usd: float = 110.0,
    lto9_min_speed_mb_s: float = 180.0,
) -> LtoArchiveResult:
    """Model LTO-9 cartridge count and detect speed-matching shoe-shining risk."""
    if precompressed_ratio <= 0.0 or drive_hw_ratio <= 0.0:
        raise ValueError("Ratios must be strictly positive")

    # If data is already compressed in software (ratio > 1), drive LZ typically yields ~1:1
    effective_hw_ratio = 1.0 if precompressed_ratio > 1.2 else drive_hw_ratio
    stored_tb = raw_tb / (precompressed_ratio * effective_hw_ratio)
    cartridges = int(-(-stored_tb // cartridge_native_tb))  # ceiling integer division
    tape_demand_mb_s = host_rate_mb_s / effective_hw_ratio
    return LtoArchiveResult(
        cartridges_needed=cartridges,
        media_cost_usd=cartridges * cartridge_usd,
        effective_tape_write_mb_s=tape_demand_mb_s,
        shoe_shining_risk=tape_demand_mb_s < lto9_min_speed_mb_s,
    )


def effective_io_bandwidth_gb_s(
    raw_device_gb_s: float,
    compression_ratio: float,
    total_decode_gb_s: float,
) -> float:
    """Effective logical read bandwidth capped by storage link*ratio and CPU decode."""
    return min(raw_device_gb_s * compression_ratio, total_decode_gb_s)


def evaluate_migration_payback(
    baseline: CloudWorkload,
    target: CloudWorkload,
    pricing: CloudTierPricing,
) -> MigrationPaybackResult:
    """Compute financial and energy break-even months moving from baseline to target."""
    if baseline.decode_mib_per_s_per_core <= 0.0:
        raise ValueError("Baseline decode throughput must be strictly positive")

    tco_old = evaluate_cloud_tco(baseline, pricing)
    tco_new = evaluate_cloud_tco(target, pricing)

    decode_core_hours = (baseline.raw_gib * 1024.0 / baseline.decode_mib_per_s_per_core) / 3600.0
    one_time_dec_usd = decode_core_hours * pricing.cpu_usd_per_core_hour
    one_time_dec_kwh = decode_core_hours * (pricing.cpu_watts_per_core / 1000.0)

    total_migration_usd = tco_new.one_time_encode_usd + one_time_dec_usd
    total_migration_kwh = tco_new.one_time_encode_kwh + one_time_dec_kwh

    monthly_usd_saved = tco_old.monthly_total_usd - tco_new.monthly_total_usd
    monthly_kwh_saved = tco_old.monthly_net_egress_kwh - tco_new.monthly_net_egress_kwh

    fin_months = (
        total_migration_usd / monthly_usd_saved
        if monthly_usd_saved > 0.0
        else float("inf")
    )
    eng_months = (
        total_migration_kwh / monthly_kwh_saved
        if monthly_kwh_saved > 0.0
        else float("inf")
    )
    return MigrationPaybackResult(
        monthly_usd_saved=monthly_usd_saved,
        financial_payback_months=fin_months,
        monthly_kwh_saved=monthly_kwh_saved,
        energy_payback_months=eng_months,
    )


def main() -> None:
    pricing = CloudTierPricing()
    # 100 TiB archive: unsharded legacy GeoTIFF/DEFLATE (1.8x, tiny GET burst) vs sharded Zstd/Pcodec (3.5x)
    baseline = CloudWorkload(
        raw_gib=102_400.0,
        compression_ratio=1.8,
        monthly_egress_fraction=0.10,
        monthly_get_requests=5_000_000,
        encode_mib_per_s_per_core=25.0,
        decode_mib_per_s_per_core=200.0,
    )
    target = CloudWorkload(
        raw_gib=102_400.0,
        compression_ratio=3.5,
        monthly_egress_fraction=0.10,
        monthly_get_requests=250_000,  # 20x fewer GETs via Zarr v3 sharding / COG
        encode_mib_per_s_per_core=120.0,
        decode_mib_per_s_per_core=850.0,
    )
    payback = evaluate_migration_payback(baseline, target, pricing)
    print(
        f"Cloud 100 TiB migration payback: saves ${payback.monthly_usd_saved:.2f}/mo, "
        f"payback={payback.financial_payback_months:.3f} months | "
        f"saves {payback.monthly_kwh_saved:.1f} kWh/mo, "
        f"energy payback={payback.energy_payback_months:.3f} months"
    )
    lto_raw_no_hw = evaluate_lto9_archive(
        raw_tb=500.0, precompressed_ratio=1.0, host_rate_mb_s=250.0, drive_hw_ratio=1.0
    )
    lto_raw_hw = evaluate_lto9_archive(
        raw_tb=500.0, precompressed_ratio=1.0, host_rate_mb_s=250.0, drive_hw_ratio=2.5
    )
    lto_pre = evaluate_lto9_archive(
        raw_tb=500.0, precompressed_ratio=2.5, host_rate_mb_s=250.0, drive_hw_ratio=2.5
    )
    print(
        f"LTO-9 500 TB: raw(no_hw)={lto_raw_no_hw.cartridges_needed} tapes "
        f"({lto_raw_no_hw.effective_tape_write_mb_s:.0f} MB/s, risk={lto_raw_no_hw.shoe_shining_risk}) | "
        f"raw(hw_2.5x)={lto_raw_hw.cartridges_needed} tapes "
        f"({lto_raw_hw.effective_tape_write_mb_s:.0f} MB/s, risk={lto_raw_hw.shoe_shining_risk}) | "
        f"precomp(2.5x)={lto_pre.cartridges_needed} tapes "
        f"({lto_pre.effective_tape_write_mb_s:.0f} MB/s, risk={lto_pre.shoe_shining_risk})"
    )


if __name__ == "__main__":
    main()

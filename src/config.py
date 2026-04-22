from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(slots=True)
class LocalConfig:
    latency_ms: float
    noise_ms: float


@dataclass(slots=True)
class RemoteConfig:
    warm_exec_ms: float


@dataclass(slots=True)
class ColdStartConfig:
    idle_gap_bins_s: list[float]
    probabilities: list[float]
    cold_start_extra_ms: float


@dataclass(slots=True)
class NetworkConfig:
    base_delay_ms: float
    jitter_ms: float
    burst_penalty_ms: float
    burst_probability: float
    burst_length_range: tuple[int, int]
    spike_probability: float
    spike_penalty_ms: float
    packet_loss_probability: float
    retry_penalty_ms: float


@dataclass(slots=True)
class ScheduleConfig:
    schedule_type: str
    total_invocations: int
    periodic_gap_ms: int
    periodic_jitter_ms: int
    burst_size_range: tuple[int, int]
    burst_gap_ms_range: tuple[int, int]
    idle_gap_ms_range: tuple[int, int]
    mixed_segment_types: list[str]
    mixed_segment_weights: list[float]


@dataclass(slots=True)
class PolicyConfig:
    ema_alpha: float
    jitter_window: int
    jitter_penalty_lambda: float
    hysteresis_ms: float
    static_threshold_ms: float
    support_warning_threshold: int
    exploration_mode: str
    bootstrap_offloads_per_bin: int
    epsilon_exploration: float
    exploration_decay: float
    exploration_safety_margin_ms: float


@dataclass(slots=True)
class ExperimentConfig:
    experiment_name: str
    output_root: str
    seeds: list[int]
    policies: list[str]
    local: LocalConfig
    remote: RemoteConfig
    coldstart: ColdStartConfig
    network: NetworkConfig
    schedule: ScheduleConfig
    policy: PolicyConfig

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def deep_merge_dicts(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge_dicts(merged[key], value)
        else:
            merged[key] = value
    return merged


def _load_yaml(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Config at {path} must be a mapping.")
    return data


def load_config(path: str | Path, override_path: str | Path | None = None) -> ExperimentConfig:
    base = _load_yaml(path)
    if override_path is not None:
        override = _load_yaml(override_path)
        base = deep_merge_dicts(base, override)
    return config_from_dict(base)


def config_from_dict(data: dict[str, Any]) -> ExperimentConfig:
    required_top_level = {
        "experiment_name",
        "output_root",
        "seeds",
        "policies",
        "local",
        "remote",
        "coldstart",
        "network",
        "schedule",
        "policy",
    }
    missing = sorted(required_top_level.difference(data))
    if missing:
        raise ValueError(f"Missing required config keys: {', '.join(missing)}")

    cold_probs = list(data["coldstart"]["probabilities"])
    cold_bins = list(data["coldstart"]["idle_gap_bins_s"])
    if len(cold_probs) != len(cold_bins) + 1:
        raise ValueError("coldstart.probabilities must have exactly one more element than idle_gap_bins_s.")

    mixed_types = list(data["schedule"].get("mixed_segment_types", []))
    mixed_weights = list(data["schedule"].get("mixed_segment_weights", []))
    if mixed_types and len(mixed_types) != len(mixed_weights):
        raise ValueError("schedule.mixed_segment_types and mixed_segment_weights must have the same length.")

    schedule_type = data["schedule"]["schedule_type"]
    allowed_schedules = {"periodic", "bursty", "long_idle", "mixed"}
    if schedule_type not in allowed_schedules:
        raise ValueError(f"Unsupported schedule type: {schedule_type}")

    allowed_policies = {"static_threshold", "network_only", "coldstart_only", "dual_state"}
    invalid_policies = sorted(set(data["policies"]).difference(allowed_policies))
    if invalid_policies:
        raise ValueError(f"Unsupported policies: {', '.join(invalid_policies)}")

    exploration_mode = str(data["policy"].get("exploration_mode", "disabled"))
    allowed_exploration_modes = {"disabled", "per_bin_bootstrap", "epsilon_greedy"}
    if exploration_mode not in allowed_exploration_modes:
        raise ValueError(f"Unsupported exploration mode: {exploration_mode}")

    return ExperimentConfig(
        experiment_name=str(data["experiment_name"]),
        output_root=str(data["output_root"]),
        seeds=[int(seed) for seed in data["seeds"]],
        policies=[str(policy) for policy in data["policies"]],
        local=LocalConfig(
            latency_ms=float(data["local"]["latency_ms"]),
            noise_ms=float(data["local"]["noise_ms"]),
        ),
        remote=RemoteConfig(warm_exec_ms=float(data["remote"]["warm_exec_ms"])),
        coldstart=ColdStartConfig(
            idle_gap_bins_s=[float(item) for item in cold_bins],
            probabilities=[float(item) for item in cold_probs],
            cold_start_extra_ms=float(data["coldstart"]["cold_start_extra_ms"]),
        ),
        network=NetworkConfig(
            base_delay_ms=float(data["network"]["base_delay_ms"]),
            jitter_ms=float(data["network"]["jitter_ms"]),
            burst_penalty_ms=float(data["network"]["burst_penalty_ms"]),
            burst_probability=float(data["network"]["burst_probability"]),
            burst_length_range=tuple(int(item) for item in data["network"].get("burst_length_range", [3, 8])),
            spike_probability=float(data["network"]["spike_probability"]),
            spike_penalty_ms=float(data["network"]["spike_penalty_ms"]),
            packet_loss_probability=float(data["network"]["packet_loss_probability"]),
            retry_penalty_ms=float(data["network"]["retry_penalty_ms"]),
        ),
        schedule=ScheduleConfig(
            schedule_type=schedule_type,
            total_invocations=int(data["schedule"]["total_invocations"]),
            periodic_gap_ms=int(data["schedule"].get("periodic_gap_ms", 15000)),
            periodic_jitter_ms=int(data["schedule"].get("periodic_jitter_ms", 0)),
            burst_size_range=tuple(int(item) for item in data["schedule"].get("burst_size_range", [6, 16])),
            burst_gap_ms_range=tuple(int(item) for item in data["schedule"].get("burst_gap_ms_range", [100, 500])),
            idle_gap_ms_range=tuple(int(item) for item in data["schedule"].get("idle_gap_ms_range", [120000, 900000])),
            mixed_segment_types=mixed_types or ["periodic", "bursty", "long_idle"],
            mixed_segment_weights=mixed_weights or [0.4, 0.35, 0.25],
        ),
        policy=PolicyConfig(
            ema_alpha=float(data["policy"]["ema_alpha"]),
            jitter_window=int(data["policy"]["jitter_window"]),
            jitter_penalty_lambda=float(data["policy"]["jitter_penalty_lambda"]),
            hysteresis_ms=float(data["policy"]["hysteresis_ms"]),
            static_threshold_ms=float(data["policy"]["static_threshold_ms"]),
            support_warning_threshold=int(data["policy"]["support_warning_threshold"]),
            exploration_mode=exploration_mode,
            bootstrap_offloads_per_bin=int(data["policy"].get("bootstrap_offloads_per_bin", 3)),
            epsilon_exploration=float(data["policy"].get("epsilon_exploration", 0.05)),
            exploration_decay=float(data["policy"].get("exploration_decay", 1.0)),
            exploration_safety_margin_ms=float(data["policy"].get("exploration_safety_margin_ms", 1000.0)),
        ),
    )


def write_config(config: ExperimentConfig, path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as handle:
        yaml.safe_dump(config.to_dict(), handle, sort_keys=False)

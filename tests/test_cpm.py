"""Tests unitarios para CPM / PERT."""

import math

from cpm_pert.activity import Activity, CPMProject, PERTProject, PertEstimate
from cpm_pert.forward_pass import forward_pass
from cpm_pert.backward_pass import backward_pass
from cpm_pert.critical_path import (
    find_critical_path,
    get_critical_path_ids,
    build_schedule,
)
from cpm_pert.pert import compute_pert_metrics


def test_simple_linear():
    """Proyecto lineal simple: A → B → C."""
    project = CPMProject()
    project.add_activities(
        Activity("A", "Tarea A", 3),
        Activity("B", "Tarea B", 2, ["A"]),
        Activity("C", "Tarea C", 4, ["B"]),
    )

    forward_pass(project)
    assert project.project_duration == 9.0, f"Expected 9, got {project.project_duration}"
    assert project.activities["A"].early_start == 0
    assert project.activities["A"].early_finish == 3
    assert project.activities["B"].early_start == 3
    assert project.activities["B"].early_finish == 5
    assert project.activities["C"].early_start == 5
    assert project.activities["C"].early_finish == 9

    backward_pass(project)
    find_critical_path(project)

    # En proyecto lineal TODO es crítico
    for act in project.activities.values():
        assert act.is_critical, f"{act.id} should be critical"
        assert abs(act.total_float) < 1e-9

    path = get_critical_path_ids(project)
    assert path == ["A", "B", "C"], f"Expected [A,B,C], got {path}"


def test_concurrent():
    """Proyecto con actividades concurrentes."""
    project = CPMProject()
    project.add_activities(
        Activity("A", "Tarea A", 5),
        Activity("B", "Tarea B", 3, ["A"]),
        Activity("C", "Tarea C", 4, ["A"]),
        Activity("D", "Tarea D", 2, ["B", "C"]),
    )

    forward_pass(project)
    assert project.project_duration == 11.0, f"Expected 11, got {project.project_duration}"

    backward_pass(project)
    find_critical_path(project)

    # Ruta crítica: A → B → D (5+3+2 = 10) o A → C → D (5+4+2 = 11)
    # La más larga es A → C → D
    assert project.activities["A"].is_critical
    assert not project.activities["B"].is_critical  # B tiene holgura
    assert project.activities["C"].is_critical
    assert project.activities["D"].is_critical

    path = get_critical_path_ids(project)
    assert "C" in path


def test_pert_estimate():
    """Verificar cálculos PERT de distribución beta."""
    pert = PertEstimate(optimistic=2, most_likely=4, pessimistic=8)

    # t_e = (2 + 4*4 + 8) / 6 = (2 + 16 + 8) / 6 = 26/6 = 4.333...
    assert abs(pert.expected - 26 / 6) < 1e-9

    # σ² = ((8 - 2) / 6)² = (6/6)² = 1.0
    assert abs(pert.variance - 1.0) < 1e-9

    assert abs(pert.std_dev - 1.0) < 1e-9


def test_pert_project():
    """Proyecto con estimaciones PERT."""
    project = CPMProject()
    project.add_activities(
        Activity("A", pert=PertEstimate(1, 2, 3)),
        Activity("B", pert=PertEstimate(2, 3, 4), predecessors=["A"]),
        Activity("C", pert=PertEstimate(3, 5, 7), predecessors=["A"]),
        Activity("D", pert=PertEstimate(1, 2, 3), predecessors=["B", "C"]),
    )

    forward_pass(project)
    backward_pass(project)
    find_critical_path(project)

    # Expected durations:
    # A: (1+8+3)/6 = 2.0
    # B: (2+12+4)/6 = 3.0
    # C: (3+20+7)/6 = 5.0
    # D: (1+8+3)/6 = 2.0
    # Ruta crítica: A(2) → C(5) → D(2) = 9
    # Ruta no crítica: A(2) → B(3) → D(2) = 7

    assert abs(project.project_duration - 9.0) < 0.01

    pert_metrics = compute_pert_metrics(project)
    # Varianza en ruta crítica:
    # A: ((3-1)/6)² = (2/6)² = 0.111...
    # C: ((7-3)/6)² = (4/6)² = 0.444...
    # D: ((3-1)/6)² = (2/6)² = 0.111...
    expected_var = (2 / 6) ** 2 + (4 / 6) ** 2 + (2 / 6) ** 2
    assert abs(pert_metrics.critical_path_variance - expected_var) < 0.01


def test_pert_probability():
    """Verificar probabilidades PERT."""
    # Si σ = 0, la duración es determinística
    project = CPMProject()
    project.add_activities(
        Activity("A", duration=10),
    )

    forward_pass(project)
    backward_pass(project)
    find_critical_path(project)
    pert = compute_pert_metrics(project)

    # Con varianza 0: P(T ≤ 10) = 1.0 (es determinístico)
    assert pert.probability_of_completion(10.0) == 1.0
    assert pert.probability_of_completion(15.0) == 1.0
    assert pert.probability_of_completion(5.0) == 0.0

    # Con varianza > 0, PERT da una probabilidad
    project2 = CPMProject()
    project2.add_activities(
        Activity("A", pert=PertEstimate(5, 10, 15)),
    )
    forward_pass(project2)
    backward_pass(project2)
    find_critical_path(project2)
    pert2 = compute_pert_metrics(project2)

    # expected = (5 + 40 + 15)/6 = 10, variance = ((15-5)/6)^2 = 2.777...
    # P(T ≤ 10) debería ser ~0.5
    prob = pert2.probability_of_completion(10.0)
    assert abs(prob - 0.5) < 0.05, f"Expected ~0.5, got {prob}"

    # T debe estar entre min y max
    assert 0.0 <= prob <= 1.0


def test_pert_ppf():
    """Verificar función cuantil (inversa de CDF)."""
    from cpm_pert.activity import _norm_ppf

    # Valores conocidos de la normal estándar
    assert abs(_norm_ppf(0.5)) < 0.01  # mediana = 0
    assert abs(_norm_ppf(0.841344746) - 1.0) < 0.01  # ~1 sigma
    assert abs(_norm_ppf(0.977249868) - 2.0) < 0.05  # ~2 sigma


def test_float_precision():
    """Actividades con holgura cero son críticas."""
    project = CPMProject()
    project.add_activities(
        Activity("A", duration=5.0),
        Activity("B", duration=3.0, predecessors=["A"]),
        Activity("C", duration=2.0, predecessors=["A"]),
    )

    forward_pass(project)
    backward_pass(project)
    find_critical_path(project)

    # A: d=5, ES=0, EF=5, LS=0, LF=5, TF=0 → crítica
    assert project.activities["A"].is_critical
    # B: d=3, ES=5, EF=8, LS=5, LF=8, TF=0 → crítica
    assert project.activities["B"].is_critical
    # C: d=2, ES=5, EF=7, LS=6, LF=8, TF=1 → NO crítica
    assert not project.activities["C"].is_critical

    path = get_critical_path_ids(project)
    assert path == ["A", "B"]


def test_empty_predecessors():
    """Actividad sin predecesores empieza en 0."""
    project = CPMProject()
    project.add_activity(Activity("X", duration=7))
    forward_pass(project)
    assert project.activities["X"].early_start == 0.0
    assert project.activities["X"].early_finish == 7.0


def test_build_schedule():
    """build_schedule produce la cantidad correcta de filas."""
    project = CPMProject()
    project.add_activities(
        Activity("A", duration=2),
        Activity("B", duration=3, predecessors=["A"]),
    )
    forward_pass(project)
    backward_pass(project)
    find_critical_path(project)

    rows = build_schedule(project)
    assert len(rows) == 2
    assert rows[0]["Actividad"] == "A"
    assert rows[1]["Actividad"] == "B"


def test_pert_invalid_estimates():
    """PERT estimates inválidas deben lanzar error."""
    import pytest

    with pytest.raises(ValueError):
        PertEstimate(optimistic=5, most_likely=3, pessimistic=1)

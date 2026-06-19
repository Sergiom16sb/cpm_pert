"""PERT — Estimación probabilística de proyectos.

Una vez calculada la ruta crítica con CPM, PERT permite:
  - Calcular la probabilidad de terminar en una fecha objetivo.
  - Calcular los días necesarios para una probabilidad dada.
  - Analizar rutas casi-críticas (holgura pequeña).
"""

from __future__ import annotations

import math
from tabulate import tabulate

from cpm_pert.activity import PERTProject, CPMProject


def compute_pert_metrics(project: CPMProject) -> PERTProject:
    """Calcula las métricas probabilísticas PERT sobre un proyecto CPM.

    Usa la ruta crítica para determinar la duración esperada del proyecto
    y su varianza.

    Args:
        project: Proyecto CPM completamente calculado.

    Returns:
        PERTProject con métricas probabilísticas.
    """
    critical = [a for a in project.activities.values() if a.is_critical]

    duration = sum(a.effective_duration for a in critical)
    variance = sum(a.pert_variance for a in critical)

    return PERTProject(
        project_cpm=project,
        critical_path_duration=duration,
        critical_path_variance=variance,
    )


def print_pert_analysis(pert: PERTProject) -> None:
    """Imprime un análisis PERT completo.

    Incluye:
      - Duración esperada y desviación estándar del proyecto.
      - Probabilidad para diferentes fechas objetivo.
      - Fechas para diferentes niveles de confianza.

    Args:
        pert: Proyecto PERT con métricas calculadas.
    """
    std = math.sqrt(pert.critical_path_variance)

    print("=" * 55)
    print("  ANÁLISIS PERT PROBABILÍSTICO")
    print("=" * 55)

    print(f"\nRuta crítica — duración esperada: {pert.critical_path_duration:.2f} días")
    print(f"Varianza del proyecto:           {pert.critical_path_variance:.4f}")
    print(f"Desviación estándar:              {std:.4f} días")

    # Probabilidades para distintas fechas objetivo
    targets = [
        pert.critical_path_duration - 2 * std,
        pert.critical_path_duration - std,
        pert.critical_path_duration - 0.5 * std,
        pert.critical_path_duration,
        pert.critical_path_duration + 0.5 * std,
        pert.critical_path_duration + std,
        pert.critical_path_duration + 2 * std,
    ]

    print("\n--- Probabilidades de cumplimiento ---")
    prob_data = []
    for t in targets:
        p = pert.probability_of_completion(t)
        prob_data.append([f"{t:.2f}", f"{p * 100:.1f}%"])

    print(
        tabulate(
            prob_data,
            headers=["Fecha objetivo (días)", "Probabilidad"],
            tablefmt="grid",
            numalign="center",
            stralign="center",
        )
    )

    # Fechas para niveles de confianza
    confidences = [0.5, 0.75, 0.9, 0.95, 0.99]

    print("\n--- Días necesarios por nivel de confianza ---")
    conf_data = []
    for conf in confidences:
        days = pert.days_for_probability(conf)
        conf_data.append([f"{conf * 100:.0f}%", f"{days:.2f}"])

    print(
        tabulate(
            conf_data,
            headers=["Confianza", "Días necesarios"],
            tablefmt="grid",
            numalign="center",
            stralign="center",
        )
    )

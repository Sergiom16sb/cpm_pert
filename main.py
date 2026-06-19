#!/usr/bin/env python3
"""CPM / PERT — Calculador de planificación de proyectos.

Uso:
    python main.py                         # Ejemplo del parcial
    python main.py --pert                  # Ejemplo con estimaciones PERT
    python main.py --gantt                 # Con diagrama de Gantt
    python main.py --network               # Con grafo de red
"""

from __future__ import annotations

import argparse
import sys

from cpm_pert.activity import Activity, CPMProject, PertEstimate
from cpm_pert.forward_pass import forward_pass
from cpm_pert.backward_pass import backward_pass
from cpm_pert.critical_path import find_critical_path, print_schedule
from cpm_pert.pert import compute_pert_metrics, print_pert_analysis
from cpm_pert.visualize import plot_network, plot_gantt


def build_example_project() -> CPMProject:
    """Ejemplo clásico de CPM (basado en el parcial)."""
    project = CPMProject()

    project.add_activities(
        Activity(id="A", description="Preparación", duration=2),
        Activity(id="B", description="Diseño", duration=3, predecessors=["A"]),
        Activity(id="C", description="Desarrollo", duration=6, predecessors=["A"]),
        Activity(id="D", description="Pruebas unitarias", duration=5, predecessors=["B"]),
        Activity(id="E", description="QA", duration=3, predecessors=["C", "D"]),
        Activity(id="F", description="— ficticia —", duration=0, predecessors=["D"]),
        Activity(id="G", description="Deploy", duration=4, predecessors=["E", "F"]),
    )

    return project


def build_fictional_project() -> CPMProject:
    """Proyecto de construcción ficticio con más actividades."""
    project = CPMProject()

    project.add_activities(
        Activity("A", "Excavación", 3),
        Activity("B", "Cimientos", 4, ["A"]),
        Activity("C", "Estructura", 6, ["B"]),
        Activity("D", "Inst. Eléctrica", 4, ["C"]),
        Activity("E", "Inst. Hidráulica", 3, ["C"]),
        Activity("F", "Pisos", 2, ["D", "E"]),
        Activity("G", "Pintura", 3, ["F"]),
        Activity("H", "Jardinería", 2, ["C"]),
        Activity("I", "Techos", 5, ["B"]),
        Activity("J", "Revoques", 3, ["I"]),
        Activity("K", "Inst. Gas", 2, ["I"]),
    )

    return project


def build_pert_example() -> CPMProject:
    """Ejemplo con estimaciones PERT probabilísticas."""
    project = CPMProject()

    project.add_activities(
        Activity(
            "A", "Relevamiento",
            pert=PertEstimate(optimistic=1, most_likely=2, pessimistic=4),
        ),
        Activity(
            "B", "Análisis",
            pert=PertEstimate(optimistic=2, most_likely=4, pessimistic=7),
            predecessors=["A"],
        ),
        Activity(
            "C", "Diseño",
            pert=PertEstimate(optimistic=3, most_likely=5, pessimistic=9),
            predecessors=["A"],
        ),
        Activity(
            "D", "Implementación",
            pert=PertEstimate(optimistic=4, most_likely=7, pessimistic=12),
            predecessors=["B", "C"],
        ),
        Activity(
            "E", "Pruebas",
            pert=PertEstimate(optimistic=1, most_likely=2, pessimistic=3),
            predecessors=["D"],
        ),
        Activity(
            "F", "Documentación",
            pert=PertEstimate(optimistic=1, most_likely=3, pessimistic=5),
            predecessors=["D"],
        ),
        Activity(
            "G", "Deploy",
            pert=PertEstimate(optimistic=0.5, most_likely=1, pessimistic=2),
            predecessors=["E", "F"],
        ),
    )

    return project


def run_cpm(project: CPMProject, title: str = "") -> None:
    """Ejecuta el pipeline CPM completo sobre un proyecto."""
    if title:
        print(f"\n{'=' * 55}")
        print(f"  {title}")
        print(f"{'=' * 55}")

    print(f"\n{'=' * 55}")
    print(f"  PROYECTO: {len(project.activities)} actividades")
    print(f"{'=' * 55}")

    # Pipeline completo
    forward_pass(project)
    backward_pass(project)
    find_critical_path(project)

    # Reporte
    print_schedule(project)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="CPM / PERT — Planificación de proyectos",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos:
  python main.py                    # Proyecto CPM del parcial
  python main.py --pert             # Con análisis PERT probabilístico
  python main.py --build            # Proyecto de construcción grande
  python main.py --gantt            # Con diagrama de Gantt
  python main.py --network          # Con grafo de red
  python main.py --pert --network   # Combinado
        """,
    )
    parser.add_argument(
        "--pert", action="store_true", help="Incluir análisis PERT probabilístico"
    )
    parser.add_argument(
        "--build", action="store_true", help="Usar proyecto de construcción (más actividades)"
    )
    parser.add_argument(
        "--gantt", action="store_true", help="Mostrar diagrama de Gantt"
    )
    parser.add_argument(
        "--network", action="store_true", help="Mostrar grafo de dependencias"
    )
    parser.add_argument(
        "--save", type=str, default=None, help="Guardar gráficos en esta ruta base"
    )

    args = parser.parse_args()

    # Seleccionar proyecto
    if args.build:
        project = build_fictional_project()
        title = "PROYECTO DE CONSTRUCCIÓN"
    elif args.pert:
        project = build_pert_example()
        title = "PROYECTO CON ESTIMACIONES PERT"
    else:
        project = build_example_project()
        title = "PROYECTO CPM — EJEMPLO PARCIAL"

    # Pipeline CPM
    run_cpm(project, title)

    # Análisis PERT
    if args.pert:
        pert_metrics = compute_pert_metrics(project)
        print()
        print_pert_analysis(pert_metrics)

    # Visualizaciones
    if args.network:
        save = f"{args.save}_network.png" if args.save else None
        plot_network(project, title=f"Red de Actividades — {title}", save_path=save)

    if args.gantt:
        save = f"{args.save}_gantt.png" if args.save else None
        plot_gantt(project, title=f"Diagrama de Gantt — {title}", save_path=save)


if __name__ == "__main__":
    main()

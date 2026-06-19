"""Visualización de proyectos CPM/PERT.

Genera:
  1. Grafo de dependencias (network diagram) con matplotlib.
  2. Diagrama de Gantt con las actividades y holguras.
"""

from __future__ import annotations

import os
from typing import Optional

# Forzar backend no-interactivo si no hay display
import matplotlib as mpl

if not os.environ.get("DISPLAY"):
    mpl.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

from cpm_pert.activity import CPMProject


def plot_network(
    project: CPMProject,
    title: str = "Red de Actividades — CPM",
    figsize: tuple[float, float] = (12, 8),
    show: bool = True,
    save_path: Optional[str] = None,
) -> plt.Figure:
    """Dibuja el grafo de dependencias del proyecto.

    Usa un layout jerárquico simple basado en niveles topológicos
    (no requiere networkx).

    Args:
        project: Proyecto CPM calculado.
        title: Título del gráfico.
        figsize: Tamaño de la figura.
        show: Si mostrar la figura.
        save_path: Ruta opcional para guardar la imagen.

    Returns:
        La figura de matplotlib.
    """
    activities = project.activities

    # 1. Asignar nivel topológico a cada nodo (por forward pass)
    levels: dict[str, int] = {}
    for act_id in activities:
        act = activities[act_id]
        if not act.predecessors:
            levels[act_id] = 0
        else:
            levels[act_id] = max(levels.get(pred, 0) + 1 for pred in act.predecessors)

    # Agrupar por nivel
    max_level = max(levels.values()) if levels else 0
    level_groups: dict[int, list[str]] = {}
    for act_id, lvl in levels.items():
        level_groups.setdefault(lvl, []).append(act_id)

    # 2. Layout: nivel = fila, distribuir horizontalmente
    pos: dict[str, tuple[float, float]] = {}
    for lvl, nodes in level_groups.items():
        n = len(nodes)
        for i, node_id in enumerate(nodes):
            x = (i - (n - 1) / 2) * 3.0
            y = -lvl * 2.0
            pos[node_id] = (x, y)

    # 3. Dibujar
    fig, ax = plt.subplots(figsize=figsize)
    ax.set_title(title, fontsize=14, fontweight="bold")
    ax.axis("off")

    # Aristas
    for act_id, act in activities.items():
        for pred in act.predecessors:
            if pred in pos and act_id in pos:
                ax.annotate(
                    "",
                    xy=pos[act_id],
                    xytext=pos[pred],
                    arrowprops=dict(
                        arrowstyle="->",
                        color="#666",
                        lw=1.5,
                        connectionstyle="arc3,rad=0.2",
                    ),
                )

    # Nodos
    for act_id, (x, y) in pos.items():
        act = activities[act_id]
        color = "#e74c3c" if act.is_critical else "#3498db"
        size = 2000

        circle = plt.Circle((x, y), size**0.5 / 10, color=color, ec="white", lw=2)
        ax.add_patch(circle)
        ax.text(
            x,
            y,
            act_id,
            ha="center",
            va="center",
            fontsize=10,
            fontweight="bold",
            color="white",
        )
        # Duración debajo
        ax.text(
            x,
            y - 0.6,
            f"d={act.effective_duration:.1f}",
            ha="center",
            va="top",
            fontsize=8,
            color="#555",
        )

    # Leyenda
    legend_patches = [
        mpatches.Patch(color="#e74c3c", label="Crítica"),
        mpatches.Patch(color="#3498db", label="No crítica"),
    ]
    ax.legend(
        handles=legend_patches,
        loc="upper center",
        bbox_to_anchor=(0.5, 1.05),
        ncol=2,
        fontsize=10,
    )

    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches="tight")
    if show:
        plt.show()

    return fig


def plot_gantt(
    project: CPMProject,
    title: str = "Diagrama de Gantt — CPM",
    figsize: tuple[float, float] = (12, 6),
    show: bool = True,
    save_path: Optional[str] = None,
) -> plt.Figure:
    """Dibuja el diagrama de Gantt del proyecto.

    Muestra:
      - Barra sólida: duración de la actividad.
      - Barra transparente: holgura total disponible.
      - Color rojo: actividades críticas.

    Args:
        project: Proyecto CPM calculado.
        title: Título del gráfico.
        figsize: Tamaño de la figura.
        show: Si mostrar la figura.
        save_path: Ruta opcional para guardar la imagen.

    Returns:
        La figura de matplotlib.
    """
    activities = list(project.activities.values())
    # Ordenar por early_start
    activities.sort(key=lambda a: (a.early_start, a.is_critical))

    fig, ax = plt.subplots(figsize=figsize)
    ax.set_title(title, fontsize=14, fontweight="bold")
    ax.set_xlabel("Tiempo (días)", fontsize=11)
    ax.set_ylabel("Actividades", fontsize=11)

    y_labels = []
    for i, act in enumerate(activities):
        y = i
        y_labels.append(act.id)

        color = "#e74c3c" if act.is_critical else "#3498db"
        alpha = 0.9 if act.is_critical else 0.7

        # Barra de duración (ES → EF)
        ax.barh(
            y,
            act.effective_duration,
            left=act.early_start,
            height=0.6,
            color=color,
            alpha=alpha,
            edgecolor="white",
            linewidth=1,
        )

        # Barra de holgura (EF → LF) si tiene margen
        if act.total_float > 0.01:
            ax.barh(
                y,
                act.total_float,
                left=act.early_finish,
                height=0.6,
                color=color,
                alpha=0.15,
                edgecolor=color,
                linewidth=1,
                linestyle="--",
            )

        # Etiqueta de duración dentro de la barra
        if act.effective_duration > 0.5:
            ax.text(
                act.early_start + act.effective_duration / 2,
                y,
                f"{act.effective_duration:.1f}",
                ha="center",
                va="center",
                fontsize=8,
                color="white",
                fontweight="bold",
            )

    ax.set_yticks(range(len(y_labels)))
    ax.set_yticklabels(y_labels)
    ax.invert_yaxis()
    ax.grid(axis="x", alpha=0.3, linestyle="--")
    ax.axvline(
        x=project.project_duration,
        color="#e74c3c",
        linestyle="--",
        alpha=0.7,
        label=f"Fin proyecto ({project.project_duration:.1f})",
    )

    legend_patches = [
        mpatches.Patch(color="#e74c3c", label="Crítica"),
        mpatches.Patch(color="#3498db", label="No crítica"),
        plt.Line2D([0], [0], color="#666", linestyle="--", label="Holgura"),
    ]
    ax.legend(handles=legend_patches, loc="lower right", fontsize=9)

    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches="tight")
    if show:
        plt.show()

    return fig

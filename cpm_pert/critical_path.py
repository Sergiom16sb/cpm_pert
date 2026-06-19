"""Ruta Crítica y generación de reportes tabulares.

Identifica actividades con holgura cero (is_critical = True)
y genera una tabla formateada del schedule completo.
"""

from __future__ import annotations

from tabulate import tabulate

from cpm_pert.activity import CPMProject


def find_critical_path(project: CPMProject) -> CPMProject:
    """Identifica actividades en la ruta crítica (holgura total = 0).

    Modifica in-place cada Activity con is_critical.

    Args:
        project: Proyecto con forward y backward pass ya ejecutados.

    Returns:
        El mismo project (modificado) para encadenamiento.
    """
    tolerance = 1e-9

    for act in project.activities.values():
        act.is_critical = abs(act.total_float) < tolerance

    return project


def get_critical_path_ids(project: CPMProject) -> list[str]:
    """Retorna los IDs de las actividades en la ruta crítica, en orden.

    Usa las dependencias para reconstruir el camino.
    """
    critical = {aid for aid, a in project.activities.items() if a.is_critical}
    if not critical:
        return []

    # Encontrar actividades sin predecesores (start candidates)
    starts = [
        aid
        for aid in critical
        if not any(pred in critical for pred in project.activities[aid].predecessors)
    ]

    # Reconstruir el camino siguiendo dependencias
    path: list[str] = []
    visited: set[str] = set()

    def dfs(aid: str) -> bool:
        if aid in visited:
            return False
        visited.add(aid)
        path.append(aid)

        act = project.activities[aid]
        # Encontrar siguiente crítica: un sucesor que también sea crítico
        successors = [
            succ_id
            for succ_id, succ_act in project.activities.items()
            if succ_act.is_critical and aid in succ_act.predecessors
        ]

        if not successors:
            return True  # llegamos al final

        return dfs(successors[0])

    if starts:
        dfs(starts[0])

    return path


def build_schedule(project: CPMProject) -> list[dict]:
    """Construye una lista de diccionarios con el schedule completo.

    Args:
        project: Proyecto completamente calculado.

    Returns:
        Lista de dicts listos para mostrar como tabla.
    """
    rows = []
    for act in project.activities.values():
        pert_str = ""
        if act.pert is not None:
            pert_str = (
                f"({act.pert.optimistic:.1f}, "
                f"{act.pert.most_likely:.1f}, "
                f"{act.pert.pessimistic:.1f})"
            )

        rows.append(
            {
                "Actividad": act.id,
                "Descripción": act.description or "",
                "Duración": act.effective_duration,
                "PERT (O,M,P)": pert_str,
                "ES": act.early_start,
                "EF": act.early_finish,
                "LS": act.late_start,
                "LF": act.late_finish,
                "Holgura": act.total_float,
                "Crítica": "✓" if act.is_critical else "",
            }
        )

    return rows


def print_schedule(project: CPMProject) -> None:
    """Imprime el schedule completo en formato tabla.

    Args:
        project: Proyecto completamente calculado.
    """
    rows = build_schedule(project)

    # Filtrar columnas para la salida principal
    table_data = []
    for r in rows:
        table_data.append(
            [
                r["Actividad"],
                r["Duración"],
                r["ES"],
                r["EF"],
                r["LS"],
                r["LF"],
                r["Holgura"],
                r["Crítica"],
            ]
        )

    headers = ["Act", "Dur", "ES", "EF", "LS", "LF", "Holgura", "Crít"]

    print(
        tabulate(
            table_data,
            headers=headers,
            tablefmt="grid",
            numalign="center",
            stralign="center",
            floatfmt=".1f",
        )
    )

    critical_path = get_critical_path_ids(project)
    print(f"\n📏 Duración total del proyecto: {project.project_duration:.1f} días")
    print(
        f"🔴 Ruta crítica: {' → '.join(critical_path)}"
        if critical_path
        else "—"
    )

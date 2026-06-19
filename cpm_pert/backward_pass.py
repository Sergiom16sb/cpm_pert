"""Backward Pass — Cálculo de Late Start (LS) y Late Finish (LF).

Regla:
  LFᵢ = min(LSⱼ) para todo j sucesor de i
  LSᵢ = LFᵢ - dᵢ

Para actividades sin sucesores: LF = duración del proyecto.
"""

from __future__ import annotations

from cpm_pert.activity import CPMProject


def _build_successors(
    project: CPMProject,
) -> dict[str, list[str]]:
    """Construye el mapa de sucesores a partir de las dependencias.

    Si A es predecesor de B, entonces B es sucesor de A.
    """
    successors: dict[str, list[str]] = {aid: [] for aid in project.activities}

    for act_id, act in project.activities.items():
        for pred_id in act.predecessors:
            if pred_id not in successors:
                successors[pred_id] = []
            successors[pred_id].append(act_id)

    return successors


def backward_pass(project: CPMProject) -> CPMProject:
    """Ejecuta el backward pass sobre todas las actividades del proyecto.

    Requiere que forward_pass ya se haya ejecutado (early_start/early_finish
    deben estar poblados y project_duration debe ser correcta).

    Modifica in-place cada Activity con late_start, late_finish y total_float.

    Args:
        project: Proyecto con forward pass ya ejecutado.

    Returns:
        El mismo project (modificado) para encadenamiento.
    """
    successors = _build_successors(project)
    duration = project.project_duration

    def compute_late(act_id: str) -> tuple[float, float]:
        """Retorna (LS, LF) computado recursivamente."""
        act = project.activities[act_id]

        if not successors[act_id]:
            # Sin sucesores → debe terminar al final del proyecto
            lf = duration
        else:
            # LF = min LS de todos los sucesores
            lf = min(compute_late(succ)[0] for succ in successors[act_id])

        ls = lf - act.effective_duration

        act.late_finish = lf
        act.late_start = ls
        act.total_float = ls - act.early_start

        return ls, lf

    # Procesar todas las actividades
    for act_id in project.activities:
        compute_late(act_id)

    return project

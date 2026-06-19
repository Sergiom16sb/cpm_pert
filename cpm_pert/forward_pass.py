"""Forward Pass — Cálculo de Early Start (ES) y Early Finish (EF).

Regla:
  ESⱼ = max(EFᵢ) para todo i predecesor de j
  EFⱼ = ESⱼ + dⱼ

Para actividades sin predecesores: ES = 0.
"""

from __future__ import annotations

from cpm_pert.activity import CPMProject


def forward_pass(project: CPMProject) -> CPMProject:
    """Ejecuta el forward pass sobre todas las actividades del proyecto.

    Modifica in-place cada Activity con early_start y early_finish.

    Args:
        project: Proyecto con actividades cargadas.

    Returns:
        El mismo project (modificado) para encadenamiento.
    """
    activities = project.activities

    # Construir diccionario de actividades para lookup rápido
    acts = {aid: activities[aid] for aid in activities}

    # Usamos DFS con memoización
    def compute_early(act_id: str) -> tuple[float, float]:
        """Retorna (ES, EF) para la actividad, computado recursivamente."""
        act = acts[act_id]

        if not act.predecessors:
            # Sin predecesores → empieza en 0
            es = 0.0
        else:
            # ES = max EF de todos los predecesores
            es = max(compute_early(pred)[1] for pred in act.predecessors)

        ef = es + act.effective_duration
        act.early_start = es
        act.early_finish = ef
        return es, ef

    # Procesar TODAS las actividades (el orden no importa gracias a memoización)
    for act_id in acts:
        compute_early(act_id)

    # La duración del proyecto es el max EF entre todas las actividades
    project.project_duration = max(a.early_finish for a in acts.values())

    return project

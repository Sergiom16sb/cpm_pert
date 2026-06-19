"""Data models for CPM / PERT project scheduling."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class PertEstimate:
    """PERT probabilistic duration estimate usando distribución beta.

    Attributes:
        optimistic: Tiempo optimista (O) — todo sale perfecto.
        most_likely: Tiempo más probable (M) — el escenario normal.
        pessimistic: Tiempo pesimista (P) — todo sale mal.
    """

    optimistic: float
    most_likely: float
    pessimistic: float

    def __post_init__(self) -> None:
        """Validar que O ≤ M ≤ P."""
        if not (self.optimistic <= self.most_likely <= self.pessimistic):
            raise ValueError(
                f"PERT estimates must satisfy O ≤ M ≤ P, "
                f"got O={self.optimistic}, M={self.most_likely}, P={self.pessimistic}"
            )

    @property
    def expected(self) -> float:
        """Tiempo esperado: tₑ = (O + 4M + P) / 6."""
        return (self.optimistic + 4 * self.most_likely + self.pessimistic) / 6.0

    @property
    def variance(self) -> float:
        """Varianza: σ² = ((P - O) / 6)²."""
        return ((self.pessimistic - self.optimistic) / 6.0) ** 2

    @property
    def std_dev(self) -> float:
        """Desviación estándar."""
        return math.sqrt(self.variance)


@dataclass
class Activity:
    """Una actividad individual dentro del proyecto.

    Attributes:
        id: Identificador único (ej: 'A', 'B', '1').
        description: Descripción opcional de la actividad.
        duration: Duración en días (CPM determinístico).
        predecessors: Lista de IDs de actividades predecesoras.
        pert: Estimación PERT opcional (3 valores). Si se provee,
              duration se ignora y se usa pert.expected.

    --- Forward Pass ---
        early_start (ES): Tiempo más temprano de inicio.
        early_finish (EF): Tiempo más temprano de finalización.

    --- Backward Pass ---
        late_start (LS): Tiempo más tardío de inicio.
        late_finish (LF): Tiempo más tardío de finalización.

    --- Resultados ---
        total_float (TF): Holgura total = LS - ES.
        is_critical: True si la actividad está en la ruta crítica.
    """

    id: str
    description: str = ""
    duration: float = 0.0
    predecessors: list[str] = field(default_factory=list)
    pert: Optional[PertEstimate] = None

    # CPM results — se llenan durante el cálculo
    early_start: float = 0.0
    early_finish: float = 0.0
    late_start: float = 0.0
    late_finish: float = 0.0
    total_float: float = 0.0
    is_critical: bool = False

    @property
    def effective_duration(self) -> float:
        """Duración efectiva: usa PERT expected si está disponible."""
        if self.pert is not None:
            return self.pert.expected
        return self.duration

    @property
    def pert_variance(self) -> float:
        """Varianza PERT si aplica."""
        if self.pert is not None:
            return self.pert.variance
        return 0.0


@dataclass
class CPMProject:
    """Proyecto completo para análisis CPM.

    Attributes:
        activities: Diccionario {id: Activity} con todas las actividades.
        start_node_id: ID del nodo de inicio ficticio (opcional).
        end_node_id: ID del nodo de fin ficticio (opcional).
    """

    activities: dict[str, Activity] = field(default_factory=dict)
    project_duration: float = 0.0

    def add_activity(self, activity: Activity) -> None:
        self.activities[activity.id] = activity

    def add_activities(self, *activities: Activity) -> None:
        for act in activities:
            self.add_activity(act)

    def get_activity(self, activity_id: str) -> Activity:
        activity = self.activities.get(activity_id)
        if activity is None:
            raise KeyError(f"Activity '{activity_id}' not found")
        return activity

    @property
    def critical_activities(self) -> list[Activity]:
        return [a for a in self.activities.values() if a.is_critical]


@dataclass
class PERTProject:
    """Proyecto para análisis PERT probabilístico.

    Una vez calculado el CPM base sobre la ruta crítica,
    permite consultar probabilidades de cumplimiento.
    """

    project_cpm: CPMProject
    critical_path_duration: float = 0.0
    critical_path_variance: float = 0.0

    def probability_of_completion(self, target_days: float) -> float:
        """Probabilidad de terminar el proyecto en `target_days` días.

        Usa el teorema del límite central: la duración del proyecto
        sigue aproximadamente una distribución normal.

        Args:
            target_days: Fecha objetivo en días.

        Returns:
            Probabilidad (0..1) de cumplir con el plazo.
        """
        if self.critical_path_variance == 0:
            return 1.0 if target_days >= self.critical_path_duration else 0.0

        z = (target_days - self.critical_path_duration) / math.sqrt(
            self.critical_path_variance
        )
        return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))

    def days_for_probability(self, probability: float) -> float:
        """Días necesarios para tener una probabilidad dada de completar.

        Args:
            probability: Probabilidad objetivo (0..1).

        Returns:
            Días necesarios.
        """
        if self.critical_path_variance == 0:
            return self.critical_path_duration

        from math import erf, sqrt

        # Inversa de la CDF normal: usar aproximación racional
        z = _norm_ppf(probability)
        return self.critical_path_duration + z * sqrt(self.critical_path_variance)


def _norm_ppf(p: float, tol: float = 1e-12) -> float:
    """Aproximación a la función cuantil normal estándar (ppf).

    Usa el algoritmo de Peter Acklam (rational approximation).
    """
    # Coeficientes para la aproximación de Acklam
    a1 = -3.969683028665376e01
    a2 = 2.209460984245205e02
    a3 = -2.759285104469687e02
    a4 = 1.383577518672690e02
    a5 = -3.066479806614716e01
    a6 = 2.506628277459239e00

    b1 = -5.447609879822406e01
    b2 = 1.615858368580409e02
    b3 = -1.556989798598866e02
    b4 = 6.680131188771972e01
    b5 = -1.328068155288572e01

    c1 = -7.784894002430293e-03
    c2 = -3.223964580411365e-01
    c3 = -2.400758277161838e00
    c4 = -2.549732539343734e00
    c5 = 4.374664141464968e00
    c6 = 2.938163982698783e00

    d1 = 7.784695709041462e-03
    d2 = 3.224671290700398e-01
    d3 = 2.445134137142996e00
    d4 = 3.754408661907416e00

    p_low = 0.02425
    p_high = 1.0 - p_low

    if p < p_low:
        if p < tol:
            return float("-inf")
        q = math.sqrt(-2.0 * math.log(p))
        return (((((c1 * q + c2) * q + c3) * q + c4) * q + c5) * q + c6) / (
            (((d1 * q + d2) * q + d3) * q + d4) * q + 1.0
        )

    if p <= p_high:
        q = p - 0.5
        r = q * q
        return (((((a1 * r + a2) * r + a3) * r + a4) * r + a5) * r + a6) * q / (
            ((((b1 * r + b2) * r + b3) * r + b4) * r + b5) * r + 1.0
        )

    if p < 1.0:
        q = math.sqrt(-2.0 * math.log(1.0 - p))
        return -(((((c1 * q + c2) * q + c3) * q + c4) * q + c5) * q + c6) / (
            (((d1 * q + d2) * q + d3) * q + d4) * q + 1.0
        )

    return float("inf")

from __future__ import annotations

import json
import os
from typing import Any, Dict, List

from groq import Groq


def _build_prompt(summary: Dict[str, Any], trends: List[Dict[str, Any]]) -> str:
    """Build a compact prompt payload for the LLM."""
    recent_trends = trends[-14:] if len(trends) > 14 else trends

    return (
        "Dado este resumen de datos de ventas y su tendencia reciente, "
        "genera 5 insights clave. "
        "Responde SOLO en JSON con esta estructura exacta: "
        "{\"insights\":[{\"title\":\"...\",\"finding\":\"...\",\"recommendation\":\"...\"}]}\n\n"
        f"Resumen:\n{json.dumps(summary, ensure_ascii=False)}\n\n"
        f"Tendencias (muestra reciente):\n{json.dumps(recent_trends, ensure_ascii=False)}"
    )


def _normalize_insights(raw_text: str) -> List[Dict[str, str]]:
    """Parse and validate LLM JSON output into 5 normalized insights."""
    try:
        parsed = json.loads(raw_text)
        insights = parsed.get("insights", []) if isinstance(parsed, dict) else []
    except json.JSONDecodeError:
        insights = []

    normalized: List[Dict[str, str]] = []
    for item in insights:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title", "")).strip()
        finding = str(item.get("finding", "")).strip()
        recommendation = str(item.get("recommendation", "")).strip()

        if title and finding and recommendation:
            normalized.append(
                {
                    "title": title,
                    "finding": finding,
                    "recommendation": recommendation,
                }
            )

    return normalized[:5]


def _fallback_insights(summary: Dict[str, Any], trends: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    """Return deterministic fallback insights when AI output is unavailable."""
    total_sales = float(summary.get("total_sales", 0) or 0)
    avg_sales = float(summary.get("avg_sales", 0) or 0)
    max_sales = float(summary.get("max_sales", 0) or 0)
    min_sales = float(summary.get("min_sales", 0) or 0)

    direction = "estable"
    if len(trends) >= 2:
        first = float(trends[0].get("sales", 0) or 0)
        last = float(trends[-1].get("sales", 0) or 0)
        if last > first * 1.05:
            direction = "al alza"
        elif last < first * 0.95:
            direction = "a la baja"

    spread = max_sales - min_sales

    return [
        {
            "title": "Volumen total de ventas",
            "finding": f"El total acumulado es {total_sales:.2f} y el promedio por registro es {avg_sales:.2f}.",
            "recommendation": "Prioriza los segmentos con mayor contribucion para sostener el ritmo comercial.",
        },
        {
            "title": "Direccion de la tendencia",
            "finding": f"La tendencia reciente se observa {direction} en la serie analizada.",
            "recommendation": "Ajusta inventario y campañas segun la direccion de demanda observada.",
        },
        {
            "title": "Rango de variacion",
            "finding": f"Existe una brecha de {spread:.2f} entre el maximo ({max_sales:.2f}) y el minimo ({min_sales:.2f}).",
            "recommendation": "Revisa los dias o segmentos extremos para replicar aciertos y corregir caidas.",
        },
        {
            "title": "Control de performance",
            "finding": "La dispersion sugiere oportunidades para estabilizar resultados diarios.",
            "recommendation": "Define umbrales de alerta para activar acciones preventivas en caidas abruptas.",
        },
        {
            "title": "Siguiente experimento",
            "finding": "Hay base suficiente para realizar pruebas comerciales guiadas por datos.",
            "recommendation": "Ejecuta un experimento A/B por region o categoria para mejorar conversion y margen.",
        },
    ]


def _format_structured_text(insights: List[Dict[str, str]]) -> str:
    """Format insight objects into a structured multiline string."""
    lines: List[str] = []
    for idx, insight in enumerate(insights[:5], start=1):
        lines.append(f"{idx}. Insight: {insight['title']}")
        lines.append(f"   Hallazgo: {insight['finding']}")
        lines.append(f"   Recomendacion: {insight['recommendation']}")
        lines.append("")

    return "\n".join(lines).strip()


def generate_insights(summary: dict, trends: list) -> str:
    """Generate 5 structured sales insights using Groq API."""
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    model = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant").strip()

    if not api_key:
        return _format_structured_text(_fallback_insights(summary, trends))

    prompt = _build_prompt(summary, trends)

    try:
        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model=model,
            temperature=0.3,
            max_tokens=900,
            messages=[
                {
                    "role": "system",
                    "content": "Eres un analista de datos comerciales. Responde de forma concreta y accionable.",
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
        )

        text = response.choices[0].message.content if response.choices else ""
        normalized = _normalize_insights(text or "")
        if len(normalized) < 5:
            normalized = _fallback_insights(summary, trends)

        return _format_structured_text(normalized)
    except Exception:
        return _format_structured_text(_fallback_insights(summary, trends))

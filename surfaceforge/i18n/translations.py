# SPDX-License-Identifier: GPL-3.0-or-later
"""Brazilian Portuguese (pt_BR) translation dictionary registered via bpy.app.translations."""

from __future__ import annotations

import contextlib

import bpy

TRANSLATIONS_DICT: dict[str, dict[tuple[str, str], str]] = {
    "pt_BR": {
        ("*", "SurfaceForge Setup & Resolution"): "SurfaceForge — Preparação & Resolução",
        ("*", "Texture Gallery & Layer Stack"): "Galeria de Texturas & Pilha de Camadas",
        ("*", "Active Layer Settings"): "Configurações da Camada Ativa",
        ("*", "3D Print Protections & Masks"): "Proteções de Impressão 3D & Máscaras",
        ("*", "Validate & Export (Non-Destructive)"): "Validar & Exportar (Não-Destrutivo)",
        ("*", "Enable SurfaceForge"): "Ativar SurfaceForge",
        ("*", "Disable SurfaceForge"): "Desativar SurfaceForge",
        ("*", "Printer Profile"): "Perfil de Impressora",
        ("*", "Profile"): "Perfil",
        ("*", "Dual-Mode Preview"): "Preview Dual-Mode",
        ("*", "Shader"): "Shader",
        ("*", "Viewport"): "Viewport",
        ("*", "Print"): "Impressão",
        ("*", "Auto-Prep"): "Auto-Prep",
        ("*", "Subdiv Levels"): "Níveis de Subdivisão",
        ("*", "Viewport Multiplier"): "Multiplicador Viewport",
        ("*", "Target Edge (mm)"): "Aresta Alvo (mm)",
        ("*", "Unapplied non-uniform scale detected"): "Escala não-uniforme não aplicada detectada",
        ("*", "Apply Scale"): "Aplicar Escala",
        ("*", "Confirm High Vertex Count"): "Confirmar Alta Contagem de Vértices",
        ("*", "Add Layer"): "Adicionar Camada",
        ("*", "Replace Active"): "Substituir Ativa",
        ("*", "Heightmap"): "Heightmap",
        ("*", "Copy Stack to Selected"): "Copiar Pilha para Selecionados",
        ("*", "Projection"): "Projeção",
        ("*", "Triplanar Blend"): "Mesclagem Triplanar",
        ("*", "Depth (mm)"): "Profundidade (mm)",
        ("*", "Scale (mm)"): "Escala (mm)",
        ("*", "Opacity"): "Opacidade",
        ("*", "Offset (mm)"): "Deslocamento (mm)",
        ("*", "Invert"): "Inverter",
        ("*", "Height Shaping"): "Modelagem de Altura",
        ("*", "Contrast"): "Contraste",
        ("*", "Gamma"): "Gama",
        ("*", "Clamp Min"): "Limite Mínimo",
        ("*", "Clamp Max"): "Limite Máximo",
        ("*", "Pre-Smooth"): "Suavização Prévia",
        ("*", "Heightmap Options"): "Opções de Heightmap",
        ("*", "Preset Parameters"): "Parâmetros do Preset",
        ("*", "3D Transform & Gizmo"): "Transformação 3D & Gizmo",
        ("*", "Create / Select"): "Criar / Selecionar",
        ("*", "Real-Time 3D Print Protections"): "Proteções 3D Print em Tempo Real",
        ("*", "Base / Build Plate Z"): "Proteção da Base / Mesa Z",
        ("*", "Overhang Guard"): "Proteção de Overhangs",
        ("*", "Sharp Edge / Holes Guard"): "Proteção de Arestas Vivas / Furos",
        ("*", "Active Layer Mask"): "Máscara da Camada Ativa",
        ("*", "Global Mask & Preview"): "Máscara Global & Preview",
        ("*", "Quick Mask Brush"): "Pincel Rápido de Máscara",
        ("*", "Preview Mask"): "Visualizar Máscara",
        ("*", "Check Mesh"): "Verificar Malha",
        ("*", "Bake Copy"): "Gerar Cópia Aplicada",
        ("*", "Auto-Repair Non-Manifold"): "Auto-Reparo Não-Manifold",
        ("*", "Decimate"): "Decimar",
        ("*", "Export 3MF"): "Exportar 3MF",
        ("*", "Fabrics"): "Tecidos",
        ("*", "Wood & Organic"): "Madeira & Orgânicos",
        ("*", "Industrial & Grip"): "Industrial & Grips",
        ("*", "Stone & Concrete"): "Pedra & Concreto",
        ("*", "Geometric"): "Geométricos",
        ("*", "Fuzzy & Noise"): "Fuzzy & Ruídos",
        ("*", "Community Packs"): "Packs Comunitários",
    }
}


def register() -> None:
    """Register SurfaceForge translations in Blender."""
    bpy.app.translations.register(__name__, TRANSLATIONS_DICT)


def unregister() -> None:
    """Unregister SurfaceForge translations from Blender."""
    with contextlib.suppress(ValueError):
        bpy.app.translations.unregister(__name__)

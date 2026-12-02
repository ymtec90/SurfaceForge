# Product Requirements Document (PRD) — SurfaceForge

**Versão do Documento:** 1.0  
**Data:** 2026-12-02  
**Status:** Aprovado para Engenharia  
**Nome Provisório do Produto:** SurfaceForge  
**Licenciamento:** Código-fonte sob **GNU GPLv3** (`GPL-3.0-or-later`) | Assets, presets e texturas nativas sob **CC0 1.0 Universal**  
**Plataforma Alvo:** **Blender 4.2 LTS+** (compatível com 4.2 LTS, 4.5 LTS e 5.x) — Formato oficial *Blender Extension* (`blender_manifest.toml`)

---

## 1. Visão Geral e Sumário Executivo

### 1.1 Contexto e Problema

Modelos digitais voltados para impressão 3D (peças funcionais CAD/STL, gabinetes, cabos ergonômicos, miniaturas, vasos e esculturas) frequentemente saem do processo de modelagem ou engenharia com superfícies excessivamente lisas e artificiais. Hoje, makers e artistas 3D enfrentam um dilema com três alternativas limitadas:

1. **Configuração de "Fuzzy Skin" nos fatiadores** (OrcaSlicer, PrusaSlicer, Bambu Studio): gera apenas um ruído aleatório uniforme pós-processamento durante o fatiamento. Não oferece controle artístico, não suporta padrões estruturados (tecido, madeira, recartilhado/knurling, escamas, couro), não possui mascaramento fino por região e não reflete o resultado real no modelo 3D exportável (STL/3MF).
2. **Escultura manual ou árvores complexas de Geometry Nodes / Displace Modifier**: exige conhecimento avançado de nós, preparação manual de UVs (frequentemente inviável em arquivos STL/CAD triangulados), configuração manual de subdivisão e conversão manual de unidades de cena para milímetros físicos.
3. **Ferramentas comerciais fechadas** (como o *Surface Lab - 3D Print Textures*, da DoubleGum): resolvem a aplicação não-destrutiva sem UV, mas carecem de inteligência nativa de manufatura aditiva (proteção automática da base/mesa de impressão, atenuação progressiva de overhangs, preservação de arestas mecânicas/tolerâncias, perfis físicos FDM/Resina, validação manifold e exportação automatizada).

### 1.2 Proposta de Valor do SurfaceForge

O **SurfaceForge** é uma **Blender Extension open source profissional** que entrega **paridade funcional completa** com o *Surface Lab - 3D Print Textures* e o supera ao integrar um motor de **inteligência nativa para impressão 3D** diretamente no fluxo de Geometry Nodes:

- **Fluxo Não-Destrutivo sem UV:** aplica texturas táteis físicas por projeção triplanar, procedural 3D, cilíndrica/esférica ou UV opcional, mantendo a malha base intacta.
- **Precisão Física em Milímetros Reais:** todos os parâmetros de profundidade, escala de padrão e resolução de malha operam em **mm reais**, compensando automaticamente `scene.unit_settings` e transformações não-aplicadas.
- **Pipeline Dual-Mode + Auto-Prep:** combina preparação automática de topologia (*Subdivide*, *Voxel Remesh* para STLs ruins, e *Subdivisão Localizada pela Máscara*) com alternância em 1 clique entre *Shader/Bump Preview* (instantâneo), *Viewport Geometry* e *Print Resolution*.
- **Biblioteca Procedural-First + Extensibilidade Comunitária:** inclui **42+ presets procedurais nativos** (peso mínimo no pacote, resolução infinita para resina 12K), suporte completo a heightmaps 8/16/32-bit externos e formato aberto de **Texture Packs comunitários** em JSON + CC0.
- **Inteligência Nativa para Manufatura Aditiva:** máscaras em tempo real para proteção da mesa de impressão (eixo Z), proteção de overhangs por ângulo e proteção de arestas vivas/tolerâncias, além de presets para FDM/Resina, validação *manifold* pré-exportação e exportação direta em **STL (binário), OBJ e 3MF**.

### 1.3 Matriz Comparativa de Mercado

| Capacidade / Critério | Slicer Fuzzy Skin | Surface Lab (Referência) | SurfaceForge v1.0 | SurfaceForge v1.1 |
| :--- | :---: | :---: | :---: | :---: |
| Modelo de licença e distribuição | Integrado ao fatiador | Comercial (Superhive / Gumroad) | Open Source (**GPLv3 + CC0**, Blender Extension) | Open Source (**GPLv3 + CC0**) |
| Aplicação não-destrutiva via Geometry Nodes | Não | Sim | Sim | Sim |
| Projeção sem UV (Triplanar / Procedural 3D) | N/A | Sim | Sim (+ Cilíndrica / Esférica / UV) | Sim |
| Empilhamento de múltiplas camadas (Layer Stack) | Não | Sim | Sim (blend modes + máscara por camada) | Sim |
| Biblioteca embutida + importação de heightmaps | Não | Sim (30+ texturas) | Sim (**42+ procedurais** + 8/16/32-bit + Packs JSON) | Sim + Packs comunitários |
| Asset Browser Drag-and-Drop | Não | Sim | Sim | Sim |
| Controles físicos em mm reais | Parcial (espessura/distância) | Parcial (dependente de cena) | Sim (compensação automática de escala/unidades) | Sim |
| Auto-Prep para STL/CAD ruim (Voxel Remesh) | N/A | Manual (Blender nativo) | **Integrado** (Subdivide / Voxel Remesh / Localizado) | Integrado + Refinamento |
| Preview instantâneo via Shader sem travar Viewport | Não | Não (geometria direta) | **Sim (Dual-Mode: Shader / Viewport / Print)** | Sim |
| Proteção automática da base / mesa (eixo Z) | Limitada por modificadores | Manual (Vertex Group) | **Automática em tempo real** (com falloff) | Automática |
| Proteção de overhangs e arestas vivas / roscas | Não | Manual | **Automática em tempo real** (ângulo Z e crease) | Automática + Paredes Finas + Heatmap |
| Presets de impressora (FDM 0.4 / 0.2 / Resina SLA) | Sim | Não | **Sim** (guiam profundidade e resolução-alvo) | Sim |
| Validação Manifold pré-exportação e Export 3MF | N/A | Manual | **Integrado** (bmesh + STL/OBJ/3MF nativo) | + Decimação adaptativa + Envio ao Slicer |

---

## 2. Personas, Casos de Uso e Jornadas Ponta-a-Ponta

### 2.1 Personas

| Persona | Perfil Técnico | Dores Principais | Objetivo com o SurfaceForge |
| :--- | :--- | :--- | :--- |
| **P1 — Maker FDM (Peças Funcionais/CAD)** | Usa Fusion 360 / FreeCAD / Onshape; baixa STLs do Printables/MakerWorld; conhecimento básico de Blender. | STLs têm triângulos esticados que quebram displacement; texturas estragam furos de parafuso, encaixes e a primeira camada na mesa. | Importar STL bruto, aplicar grip recartilhado só na lateral sem estragar a base nem furos, e exportar 3MF pronto para fatiar em < 3 minutos. |
| **P2 — Designer de Miniaturas e Resina (SLA/MSLA)** | Escultor/modelador em Blender ou ZBrush; imprime em impressoras 4K–12K. | Precisa de micro-texturas nítidas (couro, cota de malha, tecido, escamas, madeira) sem explodir a RAM durante o ajuste artístico. | Ajustar camadas com *Shader Preview* em 60 FPS, combinar máscaras de Weight Paint e exportar STL/OBJ em alta resolução física (0.03–0.05 mm). |
| **P3 — Artista 3D / Criador de Assets** | Domina Blender, cria vasos, luminárias, props e produtos estilizados. | Quer iterar rápido com Drag-and-Drop no Asset Browser, empilhar padrões e reutilizar looks consistentes. | Arrastar texturas para o objeto, ajustar escala/profundidade via Gizmo 3D e combinar padrões procedurais sem montar node trees do zero. |
| **P4 — Contribuidor Open Source de Texture Packs** | Designer técnico ou criador de materiais interessado em compartilhar texturas CC0. | Falta padrão simples para distribuir texturas compatíveis com impressão 3D sem escrever código Python. | Empacotar um arquivo `pack.json` + thumbnails/heightmaps CC0 validado pelo schema oficial e publicar para a comunidade. |

### 2.2 Jornadas Ponta-a-Ponta (Fluxos Principais)

#### Jornada A — Maker FDM: De STL CAD Bruto a Cabo Ergonomicamente Texturizado
1. O usuário importa um `handle.stl` exportado do CAD (malha triangulada irregular, sem UVs).
2. No N-Panel **SurfaceForge**, seleciona o perfil **FDM Standard (0.4 mm)** e clica em **Enable SurfaceForge**.
3. O sistema detecta triângulos assimétricos/não-aplicados, normaliza a escala e sugere **Auto-Prep: Voxel Remesh** (ou **Localized Mask Subdiv** após definir a máscara).
4. O usuário ativa o modo **Shader Preview** para navegar em 60 FPS, escolhe a textura *Diamond Knurling* na galeria e ajusta `Depth = 0.40 mm` e `Scale = 3.5 mm`.
5. Abre a seção **3D Print Protection** e ativa **Base Protection** (`1.5 mm` a partir de Z-min) + **Sharp Edge Protection** (`35°`), preservando automaticamente a base plana e os chanfros dos furos de parafuso; opcionalmente usa o botão **Quick Mask Brush** para pintar áreas livres.
6. Clica em **Validate & Export -> 3MF**: o plugin alterna para **Print Resolution**, verifica se a malha está *manifold*, mantém o objeto original intacto na cena e grava `handle_textured.3mf` pronto para o OrcaSlicer/Bambu Studio.

#### Jornada B — Artista SLA/Resina: Empilhamento em Miniatura via Asset Browser
1. O usuário seleciona a armadura/capa de uma miniatura no Viewport e alterna para o modo **Viewport Geometry** (resolução intermediária).
2. Arrasta um preset *Linen Weave* do **Asset Browser** diretamente sobre a malha (camada 1), restringindo-o ao `Material Slot` do tecido.
3. Adiciona uma camada 2 (*Leather Grain* ou heightmap 16-bit importado) no Layer Stack com blend mode `Add` e máscara por *Vertex Group* (`cinto_couro`).
4. Ajusta profundidade para `0.12 mm` usando o perfil **Resin SLA/MSLA**, valida a ausência de arestas não-manifold e exporta em **STL Binário** com *Decimate* opcional de `0.85` para equilibrar tamanho de arquivo e nitidez.

---

## 3. Escopo do Produto e Roadmap em Fases

| Capacidade / Entrega | v1.0 (MVP Profissional & Paridade+) | v1.1 (Inteligência Avançada & Ecossistema) | v2.0 / Fora de Escopo |
| :--- | :--- | :--- | :--- |
| Empacotamento Blender Extension (`blender_manifest.toml`) + GPLv3/CC0 | **In-Scope** | Manutenção contínua | — |
| Layer Stack não-destrutivo com blend modes e controles em mm reais | **In-Scope** | Presets de stack salvos (`.sfstack`) | — |
| Projeções Triplanar (sem UV), Procedural 3D, Cilíndrica/Esférica e UV | **In-Scope** | Projeção Planar/Decal localizada | — |
| 42+ Texturas Procedurais nativas + Importação 8/16/32-bit + Packs JSON CC0 | **In-Scope** | Gerador visual de Packs no N-Panel | Marketplace pago embutido |
| Auto-Prep (Subdivide / Voxel Remesh / Subdivisão Localizada na Máscara) | **In-Scope** | Remesh adaptativo por curvatura | Retopologia quad automática completa |
| Pipeline Dual-Mode (*Shader Preview* / *Viewport Geometry* / *Print Resolution*) | **In-Scope** | Cache incremental em disco | Renderização externa / Cloud baking |
| Máscaras manuais (Vertex Group, Face Set, Material, Objeto 3D/Proximidade) | **In-Scope** | Pincel de máscara direcional (flow map) | — |
| Proteções 3D Print em tempo real (Base Z, Overhangs, Arestas Vivas) | **In-Scope** | **Proteção de Paredes Finas (Raycast) + Heatmap** | Simulação térmica/estrutural FEA |
| N-Panel visual completo + Galeria de Thumbnails + Gizmo/Empty 3D | **In-Scope** | Gizmo modal interativo customizado (GPU draw) | — |
| Asset Browser Drag-and-Drop + i18n (`EN` padrão + `PT-BR`) | **In-Scope** | Novos idiomas comunitários (`ES`, `DE`, `FR`) | — |
| Presets FDM/Resina + Validação Manifold + Export STL/OBJ/3MF + Decimate | **In-Scope** | **Decimação adaptativa + Envio direto ao Fatiador** | Fatiamento G-code dentro do Blender |
| CI/CD GitHub Actions (Validação, Testes Headless, Build & Release Automática) | **In-Scope** | Submissão automatizada à `extensions.blender.org` | — |

> [!NOTE]
> **Itens explicitamente fora de escopo na v1.0:** geração de G-code nativo, suporte ao Blender 3.x/4.0/4.1, simulação de deformação de filamento, e download automático de assets pela rede dentro do Blender (para total conformidade offline/privacidade da `extensions.blender.org`).

---

## 4. Requisitos Funcionais

Convenção de prioridades: **P0** (bloqueante para v1.0), **P1** (essencial na v1.0), **P2** (planejado para v1.1).

### Módulo A — Gestão de Pilha (Layer Stack) e Fluxo Não-Destrutivo

| ID | Requisito | Descrição Detalhada | Prioridade | Versão |
| :--- | :--- | :--- | :---: | :---: |
| `RF-001` | Inicialização não-destrutiva | Aplicar o modifier `GeometryNodes` do SurfaceForge sobre o objeto ativo sem destruir ou alterar os vértices originais da malha base. | P0 | v1.0 |
| `RF-002` | Layer Stack empilhável | Permitir adicionar, remover, duplicar, reordenar (cima/baixo), silenciar (`Mute/Eye`) e isolar (`Solo`) múltiplas camadas de textura no mesmo objeto. | P0 | v1.0 |
| `RF-003` | Modos de mesclagem (Blend Modes) | Suportar mesclagem configurável entre camadas: `Add`, `Subtract`, `Mix`, `Multiply`, `Min`, `Max` e `Overlay`, com controle de opacidade/peso (`0.0–1.0`) por camada. | P0 | v1.0 |
| `RF-004` | Profundidade física em mm | Expor `Depth (mm)` como valor físico real (`0.01 mm` a `10.00 mm`), mantendo precisão independente de `scene.unit_settings` e `scale_length`. | P0 | v1.0 |
| `RF-005` | Direção e Midlevel | Suportar modos `Emboss` (positivo para fora), `Deboss` (negativo para dentro) e `Centered / Midlevel` (`0.0–1.0`), além de inversão de altura (`Invert`). | P0 | v1.0 |
| `RF-006` | Modelagem de perfil de altura | Fornecer controles por camada para `Contrast / Gamma`, `Clamp Min/Max`, `Smoothing / Blur` e `Offset` de altura em mm. | P1 | v1.0 |
| `RF-007` | Transformação 3D por camada e Gizmo | Permitir ajustar `Location`, `Rotation`, `Scale (mm)` e `Tile Stretch (X/Y)` via painel ou vinculando/criando um `Empty` manipulável diretamente no Viewport 3D. | P0 | v1.0 |
| `RF-008` | Cópia e colagem de Stack | Permitir copiar toda a configuração do SurfaceForge (camadas e máscaras compatíveis) de um objeto ativo para outros objetos selecionados. | P1 | v1.0 |

### Módulo B — Motor de Texturas, Projeções e Biblioteca (Procedural-First)

| ID | Requisito | Descrição Detalhada | Prioridade | Versão |
| :--- | :--- | :--- | :---: | :---: |
| `RF-009` | Projeção Triplanar sem UV | Implementar projeção Box/Triplanar nativa em Geometry Nodes utilizando posição/normal em espaço do objeto, com `Blend Sharpness` ajustável (`0.0–1.0`) para eliminar emendas sem necessidade de UV. | P0 | v1.0 |
| `RF-010` | Coordenadas Procedurais 3D | Permitir que texturas procedurais 3D avaliem ruído diretamente em coordenadas espaciais 3D contínuas (zero emendas em qualquer geometria fechada). | P0 | v1.0 |
| `RF-011` | Projeções Cilíndrica, Esférica e UV | Suportar mapeamento `Cylindrical` (com seleção de eixo X/Y/Z e correção de costura), `Spherical` e `UV Map` (escolhendo qual UV layer usar quando disponível). | P1 | v1.0 |
| `RF-012` | Catálogo de 42+ Texturas Procedurais | Embarcar no mínimo **42 presets procedurais nativos** organizados em 6 categorias (detalhadas na Seção 4.1), gerados 100% por nós para manter o pacote leve e com resolução infinita. | P0 | v1.0 |
| `RF-013` | Importação de Heightmaps Externos | Permitir carregar imagens externas (PNG, TIFF, EXR, TGA, JPG em 8, 16 ou 32 bits), com opção de filtro de suavização pré-displacement para evitar "degraus" (stair-stepping) de 8 bits. | P0 | v1.0 |
| `RF-014` | Suporte a Texture Packs Comunitários | Ler automaticamente diretórios de *Texture Packs* externos definidos nas preferências do add-on, validados contra `schemas/texture-pack.schema.json`. | P1 | v1.0 |
| `RF-015` | Parâmetros expostos por preset | Cada textura procedural deve expor de 2 a 6 parâmetros semânticos relevantes (ex.: *Thread Density*, *Grain Stretch*, *Cell Randomness*, *Angle*, *Seed*), ocultando complexidade interna de nós. | P0 | v1.0 |

#### 4.1 Especificação do Catálogo Inicial (42+ Texturas Procedurais Nativas)

| Categoria | Qtd. Mínima | Presets Obrigatórios na v1.0 |
| :--- | :---: | :--- |
| **1. Tecidos & Tramas (`Fabrics`)** | 8 | *Plain Linen Weave*, *Denim Twill*, *Canvas Coarse*, *Knit Sweater*, *Carbon Fiber Weave*, *Burlap / Jute*, *Microfiber Felt*, *Quilted Diamond* |
| **2. Madeira & Orgânicos (`Wood & Organic`)** | 8 | *Wood Grain Fine*, *Rough Bark*, *Driftwood*, *Pebbled Leather*, *Reptile / Dragon Scales*, *Coral / Reaction-Diffusion*, *Organic Cell / Voronoi Skin*, *Hammered Bone* |
| **3. Industrial & Grips (`Industrial & Grip`)** | 8 | *Diamond Knurling*, *Straight Knurling*, *Hexagon Grip*, *Micro-Dimples*, *Brushed Metal*, *Cast Iron / Sandcast*, *Tread Plate / Checker*, *Ribbed Grip* |
| **4. Pedra & Concreto (`Stone & Concrete`)** | 7 | *Raw Concrete*, *Chipped Plaster / Stucco*, *Sandstone*, *Slate / Layered Rock*, *Cobblestone / Cracked*, *Pumice / Porous*, *Travertine* |
| **5. Geométricos & Padrões (`Geometric`)** | 6 | *Voronoi Crackle*, *Hexagonal Honeycomb*, *Concentric Ripples*, *Wave Fluting*, *Square Grid Emboss*, *Triangular Tessellation* |
| **6. Fuzzy Skin Avançado (`Fuzzy & Noise`)** | 5 | *Classic Fuzzy Skin (Controlled)*, *Directional Fuzzy*, *Micro-Stipple (Resin)*, *Paper / Matte Grain*, *Perlin Eroded Noise* |

### Módulo C — Auto-Prep de Malha e Pipeline Dual-Mode

| ID | Requisito | Descrição Detalhada | Prioridade | Versão |
| :--- | :--- | :--- | :---: | :---: |
| `RF-016` | Diagnóstico automático de topologia | Ao ativar o SurfaceForge em uma malha, avaliar contagem de polígonos, variação de área de faces (detecção de triângulos CAD longos), escala não-aplicada e presença de faces não-trianguladas/degeneradas, exibindo recomendação clara. | P0 | v1.0 |
| `RF-017` | Auto-Prep: Subdivide | Disponibilizar estágio opcional `Subdivide` (Simple ou Catmull-Clark) antes do displacement para malhas quad/limpas. | P0 | v1.0 |
| `RF-018` | Auto-Prep: Voxel Remesh | Disponibilizar estágio opcional `Voxel Remesh` parametrizado por **tamanho do voxel em mm**, ideal para arquivos STL/CAD com triângulos irregulares, preservando volume e suavidade de quinas opcional. | P0 | v1.0 |
| `RF-019` | Auto-Prep: Subdivisão Localizada na Máscara | Permitir subdividir dinamicamente (`Subdivide Mesh` condicional em Geometry Nodes) apenas faces onde a máscara final efetiva é `> 0` (com margem de transição), reduzindo contagem de vértices em peças grandes. | P0 | v1.0 |
| `RF-020` | Alternância Dual-Mode em 1 clique | Fornecer seletor global de modo no topo do painel: `Shader Preview` (bump/normal procedural sem alterar geometria), `Viewport Geometry` (displacement real com multiplicador de resolução reduzida configurável) e `Print Resolution` (resolução física alvo em mm). | P0 | v1.0 |
| `RF-021` | Sincronização Shader vs. Geometria | Garantir que qualquer alteração de textura, camada, escala, profundidade visual, projeção e máscara seja refletida tanto no node group de Geometry Nodes quanto no shader temporário de `Shader Preview`, restaurando o material original do usuário ao sair desse modo. | P0 | v1.0 |
| `RF-022` | Guardrail de densidade de vértices | Exibir estimativa de vértices antes de aplicar `Print Resolution` ou `Voxel Remesh` fino e exigir confirmação caso ultrapasse o limite configurável de segurança (padrão: `2.500.000` vértices). | P1 | v1.0 |

### Módulo D — Sistema de Máscaras e Inteligência 3D Print

| ID | Requisito | Descrição Detalhada | Prioridade | Versão |
| :--- | :--- | :--- | :---: | :---: |
| `RF-023` | Máscara por Vertex Group + Quick Brush | Permitir vincular um `Vertex Group` à camada ou ao efeito global, com botão **Quick Mask Brush** que cria o grupo (se inexistente) e entra no modo *Weight Paint* configurado com 1 clique. | P0 | v1.0 |
| `RF-024` | Máscara por Face Sets / Seleção e Materiais | Permitir mascarar usando `Face Sets` (Sculpt), seleções de faces salvas (Boolean Attribute) ou `Material Slots` específicos do objeto. | P0 | v1.0 |
| `RF-025` | Máscara por Proximidade de Objeto 3D | Permitir selecionar um objeto/Empty/Volume (esfera, caixa ou malha arbitrária) para incluir ou excluir textura por distância com `Radius (mm)` e `Falloff (mm)` suaves. | P1 | v1.0 |
| `RF-026` | Proteção Automática da Base (Mesa Z) | Calcular em tempo real o plano mínimo em Z da malha (`Z_min` em espaço mundial ou do objeto) e zerar o displacement dentro de `Base Margin (mm)` (padrão `1.2 mm` FDM / `0.5 mm` Resina) com transição suave (`Feather mm`), garantindo aderência na mesa de impressão. | P0 | v1.0 |
| `RF-027` | Proteção Automática de Overhangs | Avaliar o ângulo entre a normal da face e o vetor `-Z` em tempo real; atenuar progressivamente a profundidade da textura acima do `Max Overhang Angle` (padrão `45°` FDM) para evitar piora de saliências sem suporte. | P0 | v1.0 |
| `RF-028` | Proteção Automática de Arestas Vivas / Tolerâncias | Detectar arestas com ângulo diedro acima de `Edge Angle Threshold` (padrão `35°`) ou marcadas como `Sharp` / `Bevel Weight`, atenuando o displacement em `Edge Buffer (mm)` ao redor delas para proteger encaixes, furos e chanfros mecânicos. | P0 | v1.0 |
| `RF-029` | Composição Booleana e Feather de Máscaras | Permitir combinar múltiplas máscaras (por camada e globalmente) via `Add`, `Subtract`, `Intersect` e `Multiply`, com controles de `Invert`, `Clamp` e `Blur/Feather`. | P0 | v1.0 |
| `RF-030` | Proteção de Paredes Finas (Raycast Thickness) | Medir espessura local da malha ao longo da normal inversa via *Raycast* e limitar dinamicamente a profundidade de `Deboss` (máximo `35%` da espessura local) para evitar perfuração ou auto-interseção. | P2 | v1.1 |
| `RF-031` | Mapa de Calor de Printabilidade (Heatmap) | Modo de visualização em Viewport colorindo áreas por risco (overhang severo, parede fina após displacement, altura fora de tolerância da camada). | P2 | v1.1 |

### Módulo E — UX/UI, Asset Browser e Internacionalização

| ID | Requisito | Descrição Detalhada | Prioridade | Versão |
| :--- | :--- | :--- | :---: | :---: |
| `RF-032` | N-Panel dedicado na 3D Viewport | Disponibilizar aba `SurfaceForge` no painel lateral (`N`) da 3D Viewport organizada em sub-painéis retráteis: *Quick Setup & Printer Profile*, *Preview & Topology*, *Layer Stack & Gallery*, *Layer Settings*, *3D Print Protections & Masks* e *Validate & Export*. | P0 | v1.0 |
| `RF-033` | Galeria visual com thumbnails | Renderizar e exibir miniaturas em grade (via `bpy.utils.previews`) filtráveis por categoria e busca textual para todos os presets nativos e Texture Packs instalados. | P0 | v1.0 |
| `RF-034` | Asset Browser Drag-and-Drop | Registrar biblioteca de presets compatível com o **Asset Browser** do Blender para permitir arrastar texturas diretamente sobre qualquer objeto na 3D Viewport, criando/atualizando automaticamente a camada de textura correspondente. | P0 | v1.0 |
| `RF-035` | Internacionalização (`bpy.app.translations`) | Manter todos os rótulos, tooltips e mensagens em **Inglês** como idioma base, com dicionário completo em **Português do Brasil (`pt_BR`)** e estrutura pronta para novas traduções. | P1 | v1.0 |
| `RF-036` | Visualização isolada de Máscara no Viewport | Botão de 1 clique (`Preview Mask`) para visualizar temporariamente a máscara combinada em escala de cinza/cor de alto contraste sobre a malha. | P1 | v1.0 |

### Módulo F — Presets de Impressora, Validação Manifold e Exportação

| ID | Requisito | Descrição Detalhada | Prioridade | Versão |
| :--- | :--- | :--- | :---: | :---: |
| `RF-037` | Perfis de Impressora (Printer Profiles) | Fornecer presets físicos pré-configurados (*FDM Standard 0.4 mm*, *FDM Fine 0.2 mm*, *Resin SLA/MSLA 4K–12K* e *Custom*) que sugerem/definem profundidade recomendada, resolução de malha alvo, proteção de base e limiar de overhang. | P0 | v1.0 |
| `RF-038` | Validação Manifold pré-exportação | Analisar via `bmesh` a malha avaliada em `Print Resolution`: verificar arestas não-manifold, vértices soltos, faces degeneradas, orientação de normais (volume fechado), dimensões finais (X/Y/Z em mm) e contagem de triângulos. | P0 | v1.0 |
| `RF-039` | Auto-Reparo leve opcional | Oferecer ação assistida para corrigir problemas comuns pós-displacement (`Recalculate Normals Outside`, `Merge by Distance` mínimo configurável e remoção de geometria solta) antes de exportar. | P1 | v1.0 |
| `RF-040` | Exportação 1-clique (STL, OBJ, 3MF) | Exportar diretamente em **STL (binário)**, **OBJ** e **3MF** (implementação em Python puro via `zipfile` + especificação XML 3MF sem depender de add-ons externos), gravando sempre em **milímetros**, preservando o objeto original não-destrutivo intacto. | P0 | v1.0 |
| `RF-041` | Decimate configurável pré-exportação | Permitir aplicar estágio opcional de `Decimate` (razão configurável `0.1–1.0`, ex.: `0.75`) apenas na cópia temporária de exportação para reduzir drasticamente o tamanho do arquivo STL/3MF sem perder detalhes perceptíveis na impressão. | P1 | v1.0 |
| `RF-042` | Bake em cópia não-destrutiva na cena | Botão `Bake Copy to Scene` que gera uma cópia com todos os modificadores aplicados em coleção separada, ocultando ou preservando o objeto paramétrico original. | P1 | v1.0 |
| `RF-043` | Decimação adaptativa consciente de máscara | Na v1.1, preservar 100% da densidade nas regiões com textura/máscara ativa e decimar agressivamente regiões planas/lisas na exportação. | P2 | v1.1 |
| `RF-044` | Integração direta com Fatiadores | Na v1.1, exportar arquivo temporário/permanente e invocar via CLI o fatiador configurado (*OrcaSlicer*, *PrusaSlicer*, *Bambu Studio*, *Chitubox*). | P2 | v1.1 |

### Módulo G — CI/CD, Empacotamento Blender Extension e Automação de Releases

| ID | Requisito | Descrição Detalhada | Prioridade | Versão |
| :--- | :--- | :--- | :---: | :---: |
| `RF-045` | Pipeline de CI para Pull Requests e `main` | Executar automaticamente em todo `push` para `main` e `pull_request`: validação sintática/JSON dos schemas e Texture Packs, lint (`ruff`), validação do `blender_manifest.toml`, suíte de testes headless no Blender 4.2 LTS e validação oficial via `blender --command extension validate`. | P0 | v1.0 |
| `RF-046` | Build contínuo de artefato de teste | No CI de PR/`main`, empacotar o add-on com `blender --command extension build` e disponibilizar o `.zip` como artefato temporário do GitHub Actions para QA manual imediato. | P1 | v1.0 |
| `RF-047` | Gate de paridade SemVer Tag vs Manifest | No workflow de Release disparado por tag `vX.Y.Z`, validar obrigatoriamente que `surfaceforge/blender_manifest.toml` possui `version = "X.Y.Z"` idêntico à tag (sem o prefixo `v`) e abortar o pipeline em caso de divergência. | P0 | v1.0 |
| `RF-048` | Extração automatizada do `CHANGELOG.md` | Extrair automaticamente a seção correspondente à versão `X.Y.Z` em `CHANGELOG.md` (formato *Keep a Changelog*) via script determinístico (`scripts/extract_changelog.py`), bloqueando a release se a seção não existir ou estiver vazia. | P0 | v1.0 |
| `RF-049` | Publicação automática de GitHub Release | Após aprovação de testes headless e `extension validate`, gerar o pacote `.zip` via `blender --command extension build`, calcular `SHA256SUMS.txt` e publicar automaticamente a GitHub Release com notas extraídas e marcação automática de `prerelease` para tags `-alpha`/`-beta`/`-rc`. | P0 | v1.0 |
| `RF-050` | Pacote pronto para `extensions.blender.org` | Garantir que o `.zip` gerado na GitHub Release obedeça integralmente às regras da plataforma oficial da Blender Foundation (manifest válido, sem caches `__pycache__`, sem binários não declarados e licenças explícitas). | P0 | v1.0 |

---

## 5. Requisitos Não-Funcionais

| ID | Categoria | Requisito | Critério Mensurável |
| :--- | :--- | :--- | :--- |
| `RNF-001` | Performance (Viewport) | Fluidez em *Shader Preview* | Manter **>= 30 FPS** em GPU desktop intermediária (ex.: RTX 3060 / Apple M2) durante ajustes de escala, rotação e profundidade em malha de até 250k triângulos. |
| `RNF-002` | Performance (Geometria) | Latência de atualização em *Viewport Geometry* | Atualização de parâmetros de máscara/profundidade em **<= 400 ms** para malhas de viewport até 300k vértices. |
| `RNF-003` | Consumo de Memória | Guardrail de RAM em subdivisão | Exibir confirmação explícita acima de `2.5M` vértices (configurável até `10M`); nunca travar silenciosamente a sessão do usuário sem aviso prévio. |
| `RNF-004` | Precisão Métrica | Exatidão dimensional física | Erro dimensional máximo de **<= 2%** (ou `<= 0.005 mm`) entre `Depth (mm)` configurado na UI e a variação real medida no STL/3MF exportado, independentemente de `unit_scale` ou escala do objeto. |
| `RNF-005` | Compatibilidade de Versão | Suporte multi-versão do Blender | Compatibilidade testada com **Blender 4.2 LTS** (mínima), **Blender 4.5 LTS** e **Blender 5.x**, usando adaptadores explícitos para eventuais diferenças de API de nós/exportadores. |
| `RNF-006` | Portabilidade | Sistemas Operacionais | Suporte integral a **Windows (x64)**, **macOS (Apple Silicon & Intel)** e **Linux (x64)** sem dependências nativas compiladas (100% Python + Blender API). |
| `RNF-007` | Tamanho do Pacote | Leveza da Extension | Pacote `.zip` base da v1.0 inferior a **15 MB** graças à estratégia *Procedural-First* e thumbnails otimizados. |
| `RNF-008` | Conformidade Extensions | Políticas `extensions.blender.org` | Zero requisições de rede em runtime; sem uso de `pip` em runtime; namespaces isolados (`surfaceforge_*`); aprovação sem erros nem warnings críticos em `blender --command extension validate`. |
| `RNF-009` | Integridade de Dados | Versionamento de Node Groups | Todo arquivo `.blend` salvo mantém identificação de versão interna (`SF_NODE_VERSION`), permitindo migração segura e não-destrutiva ao atualizar o plugin. |
| `RNF-010` | Qualidade de Código | Padrões de engenharia Python | Conformidade com `ruff` (lint + format), tipagem (`typing`) nas interfaces públicas e cobertura de testes headless nos módulos críticos (cálculo métrico, nodes, manifold, exportação 3MF/STL). |

---

## 6. Arquitetura Técnica do Sistema

### 6.1 Diagrama do Pipeline de Processamento

```mermaid
flowchart LR
    Input["Malha Base (STL / CAD / Mesh)"] --> Norm["Normalização Métrica (Scale + Unit Scale)"]
    Norm --> Prep{"Auto-Prep de Topologia"}
    Prep -->|"Limpa (Quads)"| Subdiv["Subdivide / Multires"]
    Prep -->|"STL/CAD Irregular"| Voxel["Voxel Remesh (mm)"]
    Prep -->|"Economia de Polígonos"| LocalSub["Subdivisão Localizada (Máscara > 0)"]

    Subdiv --> LayerEngine["Layer & Texture Engine (Procedural / Heightmap)"]
    Voxel --> LayerEngine
    LocalSub --> LayerEngine

    MaskManual["Máscaras Manuais (Weight / Face Set / Mat / Objeto 3D)"] --> MaskCombiner["Compositor de Máscaras (Boolean + Feather)"]
    MaskPrint["Proteções 3D Print (Base Z / Overhangs / Arestas)"] --> MaskCombiner
    MaskCombiner --> LayerEngine

    LayerEngine --> DualMode{"Seletor Dual-Mode"}
    DualMode -->|"Shader Preview"| ShaderOut["Material Bump / Normal Temporário (60 FPS)"]
    DualMode -->|"Viewport Geometry"| VpGeo["Set Position em Resolução Reduzida"]
    DualMode -->|"Print Resolution"| PrintGeo["Set Position em Target Edge Length (mm)"]

    PrintGeo --> Validator["Validador Manifold (bmesh + Auto-Reparo)"]
    Validator --> Decimate["Decimate Opcional (Preservando Cópia Original)"]
    Decimate --> Exporter["Exportador Direto (STL Binário / OBJ / 3MF Python Puro)"]
```

### 6.2 Estrutura de Diretórios do Repositório

```text
Surface Textures/
├── AGENTS.md                          # Regras e guia de engenharia para agentes de IA
├── CHANGELOG.md                       # Histórico Keep a Changelog (fonte das release notes)
├── LICENSE                            # GNU GPLv3
├── README.md                          # Documentação principal do projeto no GitHub
├── docs/
│   └── PRD.md                         # Este Product Requirements Document
├── schemas/
│   └── texture-pack.schema.json       # JSON Schema oficial dos Texture Packs comunitários
├── scripts/
│   └── extract_changelog.py           # Validador SemVer/Manifest e extrator de Release Notes
├── .agents/
│   └── skills/                        # Skills modulares de desenvolvimento e CI/CD
│       ├── surfaceforge-geometry-nodes/SKILL.md
│       ├── surfaceforge-texture-packs/SKILL.md
│       ├── surfaceforge-3d-print-export/SKILL.md
│       ├── surfaceforge-blender-ui/SKILL.md
│       └── surfaceforge-release-ci/SKILL.md
├── .github/
│   └── workflows/
│       ├── ci.yml                     # CI de PR e main (lint, schemas, Blender validate/tests)
│       └── release.yml                # Publicação automática de Releases por tag vX.Y.Z
├── surfaceforge/                      # Raiz empacotável da Blender Extension
│   ├── blender_manifest.toml          # Manifesto oficial Blender 4.2+
│   ├── __init__.py                    # Registro de classes, preferências e traduções
│   ├── core/                          # Unidades físicas, versionamento, estado e logging
│   ├── nodes/                         # Builders programáticos de Geometry Nodes + Shader Sync
│   ├── textures/                      # Catálogo dos 42+ presets procedurais + loader de Packs/EXR
│   ├── masks/                         # Operadores de Weight Paint, Face Sets, Objeto 3D e 3D Print
│   ├── printing/                      # Perfis FDM/Resina, validador bmesh e exportadores STL/OBJ/3MF
│   ├── ui/                            # N-Panel, UILists, previews, gizmos e Asset Browser hooks
│   ├── i18n/                          # Dicionários de tradução (EN padrão, PT-BR)
│   └── assets/                        # Thumbnails CC0 e catálogo Asset Browser
└── tests/
    ├── run_tests.py                   # Runner headless (blender --background --python)
    ├── fixtures/                      # Malhas de referência (cubo CAD, cilindro, miniatura)
    └── test_*.py                      # Testes unitários e de integração
```

### 6.3 Geração Programática e Versionamento de Geometry Nodes

Em vez de versionar arquivos `.blend` binários (que quebram revisão de PRs e geram conflitos de merge no Git), todos os node groups centrais do SurfaceForge são **construídos programaticamente em Python** dentro de `surfaceforge/nodes/`:

- **Estrutura Modular de Node Groups:**
  - `SF_Master_SurfaceForge_v1`: orquestrador principal aplicado como modifier no objeto.
  - `SF_AutoPrep_v1`: estágios condicionais de *Voxel Remesh* (via operação ou node group auxiliar), *Subdivide* e *Localized Mask Subdivision*.
  - `SF_Projection_Triplanar_v1`, `SF_Projection_Cylindrical_v1`, `SF_Projection_Spherical_v1`: cálculos vetoriais puros com pesos normais (`|N|^sharpness`).
  - `SF_Mask_3DPrint_v1`: cálculo vetorial em tempo real para **Base Z** (`Bounding Box.Min.Z` + `Position.Z`), **Overhangs** (`acos(dot(Normal, (0,0,-1)))`) e **Arestas Vivas** (`Edge Angle` / `Sharp` propagado ao domínio de pontos com decaimento por distância).
  - `SF_Layer_Evaluator_v1`: avaliador genérico reutilizado por cada camada ativa no stack.
- **Versionamento e Migração (`SF_NODE_VERSION`):**
  - Cada node group armazena propriedade customizada `sf_node_version`.
  - Ao carregar uma cena `.blend` ou reabrir o painel após atualização do plugin, se `sf_node_version < CURRENT_VERSION`, um migrador dedicado reconstrói a árvore mantendo intactos todos os parâmetros de camadas, máscaras e objetos vinculados.

### 6.4 Sincronização Dual-Mode (Shader Preview ↔ Geometry Nodes)

Para garantir que o modo **Shader Preview** represente com fidelidade visual o displacement físico real:

1. O **Registro Unificado de Presets** define cada textura procedural por uma especificação declarativa compartilhada (tipo de ruído, escalas relativas, distorção, mapeamento, rampa de contraste), compilada para *Geometry Nodes* (`ShaderNodeTex*` / `GeometryNode*`) e para *Shader Nodes* (`ShaderNodeTex*` + `ShaderNodeBump`) a partir dos mesmos parâmetros físicos em milímetros.
2. Quando o usuário ativa `Shader Preview`:
   - O modifier Geometry Nodes reduz o deslocamento geométrico para `0.0` (ou mantém apenas a visualização leve) e desabilita a subdivisão pesada.
   - Um node group auxiliar não-destrutivo (`SF_Preview_Bump_Overlay`) é injetado temporariamente no material ativo, armazenando referência ao material original.
3. Ao alternar para `Viewport Geometry`, `Print Resolution` ou exportar, o overlay de shader é removido imediatamente, garantindo que materiais originais nunca fiquem sujos no `.blend` final.

---

## 7. Contratos de Dados e Extensibilidade Comunitária

### 7.1 Especificação do `blender_manifest.toml`

```toml
schema_version = "1.0.0"

id = "surfaceforge"
version = "0.1.0"
name = "SurfaceForge"
tagline = "Non-destructive 3D-print surface textures with smart overhang & base protection"
maintainer = "SurfaceForge Contributors"
type = "add-on"

website = "https://github.com/<owner>/surfaceforge"
tags = ["3D View", "Mesh", "Modeling", "3D Printing", "Geometry Nodes"]

blender_version_min = "4.2.0"

license = [
  "SPDX:GPL-3.0-or-later",
]

[permissions]
files = "Import external heightmaps, community texture packs, and export STL/OBJ/3MF meshes"

[build]
paths_exclude_pattern = [
  "__pycache__/",
  "*.pyc",
  "*.blend1",
  ".DS_Store",
]
```

### 7.2 Contrato de Texture Packs Comunitários (`schemas/texture-pack.schema.json`)

Qualquer colaborador pode distribuir um pacote `.zip` ou pasta contendo um arquivo `pack.json`, thumbnails (`thumbnails/*.png`) e eventuais heightmaps 16-bit (`maps/*.png|tif|exr`), todos sob licença aberta declarada (preferencialmente `CC0-1.0`). O schema completo está versionado em [`schemas/texture-pack.schema.json`](file:///Users/ymfds/Documents/projects/Surface%20Textures/schemas/texture-pack.schema.json), exigindo:
- `schema_version` (`"1.0.0"`), `pack_id` (slug `^[a-z0-9-]+$`), `name`, `version` (SemVer), `author`, `license` (`CC0-1.0`, `CC-BY-4.0`, `GPL-3.0-or-later`), `blender_version_min`.
- Lista `textures[]`, onde cada entrada define `id`, `name`, `category`, `type` (`procedural` ou `heightmap`), `default_projection` (`triplanar`, `procedural_3d`, `cylindrical`, `spherical`, `uv`), `default_depth_mm`, `default_scale_mm`, `thumbnail` e `parameters` (ou `heightmap_file` obrigatório quando `type == "heightmap"`).

### 7.3 Tabela de Perfis de Impressora (Printer Profiles)

| Perfil | Processo / Bico | Target Edge Length (`Print Resolution`) | Profundidade Recomendada (`Depth`) | Base Protection Padrão | Overhang Cutoff Padrão |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `FDM_STANDARD` | FDM / Bico `0.4 mm` / Camada `0.20 mm` | `0.25 mm` | `0.20 – 0.80 mm` (default `0.35 mm`) | Ativa (`1.20 mm`) | Ativa (`45°`) |
| `FDM_FINE` | FDM / Bico `0.2 mm` / Camada `0.10–0.12 mm` | `0.12 mm` | `0.10 – 0.45 mm` (default `0.20 mm`) | Ativa (`0.80 mm`) | Ativa (`45°`) |
| `RESIN_SLA` | SLA / MSLA 4K–12K / Camada `0.025–0.05 mm` | `0.05 mm` | `0.04 – 0.30 mm` (default `0.12 mm`) | Ativa (`0.50 mm` opcional) | Ativa (`55°`) |
| `CUSTOM` | Definido pelo usuário | `0.02 – 2.00 mm` | `0.01 – 10.00 mm` | Configurável | Configurável |

---

## 8. Especificação de UX/UI e Wireframes

### 8.1 Arquitetura do N-Panel (`3D Viewport > N > SurfaceForge`)

```text
+----------------------------------------------------+
| SurfaceForge v1.0              [Dual-Mode: Shader] |
| Printer Profile: [ FDM Standard (0.4mm)        v ] |
+----------------------------------------------------+
| > 1. MESH PREP & RESOLUTION                        |
|   Topology Health: [!] Stretched CAD triangles     |
|   Prep Mode: [ Auto / Voxel Remesh (0.25mm)    v ] |
|   Mode: (•) Shader   ( ) Viewport   ( ) Print      |
|   Est. Print Tris: ~480k  [ Apply Prep / Preview ] |
+----------------------------------------------------+
| > 2. TEXTURE GALLERY & LAYER STACK                 |
|   [Search textures...]       Category: [ All   v ] |
|   +--------+ +--------+ +--------+ +--------+      |
|   | Knurl  | | Linen  | | Wood   | | Scales |      |
|   +--------+ +--------+ +--------+ +--------+      |
|   +----------------------------------------------+ |
|   | [v] 1. Diamond Knurling  | Add  | 0.35mm  ^v | |
|   | [v] 2. Micro-Stipple     | Mix  | 0.08mm  ^v | |
|   +----------------------------------------------+ |
|   [ + Add Layer ] [ + Import Heightmap ] [ Dup ]   |
+----------------------------------------------------+
| > 3. ACTIVE LAYER: Diamond Knurling                |
|   Projection: [ Triplanar (No UV)  v ] Blend: 0.35 |
|   Direction:  [ Emboss  v ]   Depth: [  0.35 mm ]  |
|   Scale:      [  3.50 mm ]    Contrast: [  1.20 ]  |
|   Preset Params: Angle [45°]  Groove Width [0.35]  |
|   Transform:  [ Create / Select 3D Gizmo Empty ]   |
+----------------------------------------------------+
| > 4. 3D PRINT PROTECTIONS & MASKS                  |
|   [v] Base / Build Plate Z  Margin: [ 1.20 mm ]    |
|   [v] Overhang Guard        Angle:  [ 45°     ]    |
|   [v] Sharp Edge / Holes    Angle:  [ 35°     ]    |
|   Layer Mask: [ Vertex Group: grip_area   v ] [🖌️]  |
|   [ Preview Mask ]  Feather: [ 1.00 mm ] [Invert]  |
+----------------------------------------------------+
| > 5. VALIDATE & EXPORT (NON-DESTRUCTIVE)           |
|   Status: [OK] Manifold | 98.4 x 42.0 x 110.2 mm   |
|   Decimate Export: [v] Ratio [ 0.80 ]              |
|   [ Check Mesh ]   [ Export STL ] [ OBJ ] [ 3MF ]  |
+----------------------------------------------------+
```

### 8.2 Fluxo de Drag-and-Drop no Asset Browser

1. Ao habilitar o SurfaceForge pela primeira vez (ou via preferência), o plugin registra automaticamente a biblioteca de assets `SurfaceForge Library` contendo os presets nativos como *Node Group / Asset* marcados com metadados customizados (`sf_texture_id`).
2. Quando o usuário arrasta um asset da biblioteca para um objeto na 3D Viewport:
   - Um operador `Drop Target` intercepta a soltura, garante que o modificador `SurfaceForge` exista no objeto alvo (com diagnóstico rápido se necessário) e adiciona imediatamente uma nova camada configurada com o preset solto, já com escala e profundidade compatíveis com o perfil de impressora ativo.

---

## 9. Casos de Borda, Limitações Conhecidas e Mitigações

| Caso de Borda | Comportamento Esperado e Mitigação |
| :--- | :--- |
| **Objeto com `scale != (1, 1, 1)` não aplicado** | O cálculo de profundidade e escala em mm multiplica/compensa pela escala real do objeto (`matrix_world.to_scale()`) ou exibe alerta 1-clique *Apply Scale*, evitando texturas achatadas em eixos não-uniformes. |
| **Scene Unit Scale != 1.0 (ex.: cena em cm ou metros com `unit_scale = 0.001`)** | Módulo `core/units.py` converte qualquer entrada em `mm` para unidades internas de Blender usando `1 Blender Unit = scene.unit_settings.scale_length metros`, garantindo precisão física em qualquer template de cena. |
| **STL importado aberto / não-manifold na entrada** | O diagnóstico inicial sinaliza arestas abertas antes do displacement; *Voxel Remesh* fechado pode tornar a malha estanque, e o validador pré-exportação informa exatamente quantas arestas abertas existem (diferenciando problemas pré-existentes de problemas gerados). |
| **STL/CAD com triângulos degenerados ou normais invertidas** | Auto-Prep oferece `Recalculate Normals` e *Voxel Remesh* em 1 clique; caso o usuário ignore, o displacement ainda é bloqueado de inverter para dentro acidentalmente quando o check de normais detectar inconsistência. |
| **Explosão de memória ao ativar `Print Resolution` em objetos gigantes (ex.: capacete 300 mm com Resina 0.05 mm)** | Antes de avaliar, o estimador calcula área superficial em $\text{mm}^2$ dividida pela área do triângulo alvo; se ultrapassar o limite de vértices configurado (`2.5M`), bloqueia execução automática e pede confirmação ou sugere *Localized Mask Subdivision*. |
| **Exportação 3MF sem add-on externo instalado no Blender** | O Blender 4.2+ não embarca exportador 3MF nativo em todas as distribuições; o SurfaceForge implementará um **writer 3MF em Python puro** (`zipfile` + XML seguindo a especificação *3MF Core Specification 1.2.3* com unidade `millimeter`), garantindo funcionamento 100% offline e zero dependências externas. |
| **Diferenças de API entre Blender 4.2 LTS, 4.5 LTS e 5.x** | Isolar chamadas sensíveis (ex.: sockets de Geometry Nodes, operadores de exportação STL/OBJ `wm.stl_export` vs legados, atributos `Mesh`) em `core/compat.py` com feature detection em runtime. |

---

## 10. Estratégia de Testes, Qualidade e CI/CD

### 10.1 Pirâmide de Testes Automatizados (Headless)

Todos os testes rodam de forma determinística e headless via:

```bash
blender --background --factory-startup --python tests/run_tests.py
```

| Camada de Teste | Alvo | Asserções Principais |
| :--- | :--- | :--- |
| **Unitários (Python puro)** | `core/units.py`, `schemas/`, `scripts/extract_changelog.py`, gerador XML 3MF | Conversão exata de mm sob múltiplos `unit_scale`; validação de Texture Packs JSON; extração SemVer/Changelog; estrutura válida de arquivo `.3mf` (zip + `[Content_Types].xml` + `3D/3dmodel.model`). |
| **Integração Geometry Nodes** | `nodes/` e `textures/` | Construção de todos os 42+ presets sem erros de socket/link; variação real de posição dos vértices após displacement; verificação de `Base Protection` ($Z < Z_{\min} + \text{margin} \implies \Delta = 0$) e `Overhang Protection`. |
| **Integração Export & Manifold** | `printing/` com fixtures (`cad_cube.stl`, `cylinder.obj`, `mini_bust.blend`) | Detecção correta de malha manifold vs malha com furo intencional; exportação bem-sucedida de `.stl`, `.obj` e `.3mf` não vazios; preservação do objeto original não-destrutivo. |
| **Validação Oficial Extension** | `surfaceforge/` | `blender --command extension validate ./surfaceforge` e `blender --command extension build` com código de saída `0`. |

### 10.2 Automação de CI/CD e Publicação de Releases (GitHub Actions)

```mermaid
flowchart TD
    PR["Push em main / Pull Request"] --> CI1["Job 1: Validar JSON Schemas, Changelog Script, Ruff Lint"]
    CI1 --> CI2["Job 2: Baixar/Cachear Blender 4.2 LTS Headless"]
    CI2 --> CI3["blender --command extension validate & run_tests.py"]
    CI3 --> CI4["extension build -> Upload .zip de QA"]

    Tag["Push de Tag SemVer vX.Y.Z (ou workflow_dispatch)"] --> Rel1["Gate 1: Parity Tag vX.Y.Z == blender_manifest.toml"]
    Rel1 --> Rel2["Gate 2: Extrair notas de CHANGELOG.md (extract_changelog.py)"]
    Rel2 --> Rel3["Gate 3: Blender 4.2 LTS validate + run_tests.py"]
    Rel3 --> Rel4["extension build -> .zip + SHA256SUMS.txt"]
    Rel4 --> Rel5["Publicar GitHub Release (auto pre-release se -alpha/-beta/-rc)"]
```

#### Tarefas Obrigatórias de Automação de CI/CD
1. **Workflow de CI Contínuo (`.github/workflows/ci.yml`):**
   - Disparo em `push` para `main`, `pull_request` para `main` e `workflow_dispatch`.
   - Validação de `schemas/texture-pack.schema.json` e eventuais packs JSON, verificação de `scripts/extract_changelog.py`, lint/formatação com `ruff`, instalação em cache do **Blender 4.2 LTS headless**, execução de `blender --command extension validate`, execução de `tests/run_tests.py` e build de verificação com upload de artefato `.zip`.
   - Tolerância limpa na fase inicial do repositório (antes da criação de `surfaceforge/blender_manifest.toml`), executando os checks de documentação/schemas sem falsos negativos.
2. **Script Determinístico de Release (`scripts/extract_changelog.py`):**
   - Validação estrita de SemVer (`X.Y.Z` ou `X.Y.Z-prerelease`).
   - Checagem obrigatória de igualdade entre a tag Git e o campo `version` em `surfaceforge/blender_manifest.toml`.
   - Extração exata da seção `## [X.Y.Z]` em `CHANGELOG.md` para gerar `RELEASE_NOTES.md`.
3. **Workflow de Release Automatizada (`.github/workflows/release.yml`):**
   - Disparo por tag `v*.*.*` (ou manual com opção `dry_run`).
   - Execução dos gates completos (manifest, changelog, headless Blender validate + tests).
   - Empacotamento com `blender --command extension build --source-dir ./surfaceforge --output-dir ./dist`, geração de `dist/SHA256SUMS.txt` e criação automática da **GitHub Release** com anexos prontos para upload ou submissão à `extensions.blender.org`.

---

## 11. Métricas de Sucesso (KPIs) e Critérios de Aceite da v1.0

### 11.1 Critérios Objetivos de Aceite para Lançamento da v1.0

1. **Paridade com Surface Lab:** todos os fluxos centrais (aplicação sem UV, 42+ texturas, importação de heightmaps externos, empilhamento de camadas, máscaras por vertex group, controle em Viewport e Drag-and-Drop via Asset Browser) funcionam ponta-a-ponta no Blender 4.2 LTS+.
2. **Diferencial 3D Print validado:** proteção de Base Z, Overhangs e Arestas Vivas reduzem/zeram displacement nas regiões protegidas conforme parâmetros em mm/graus verificados em testes headless.
3. **Exportação confiável:** exportação em STL binário, OBJ e 3MF gera arquivos válidos abertos sem erros nos fatiadores de referência (*OrcaSlicer* / *PrusaSlicer* / *Bambu Studio*).
4. **Automação completa:** tag `v1.0.0` gera release no GitHub de forma 100% automatizada, com `.zip` aprovado por `blender --command extension validate` e `SHA256SUMS.txt`.

### 11.2 KPIs Pós-Lançamento (6 meses)

- **Qualidade técnica:** taxa de sucesso `>= 98%` de arquivos exportados aprovados como *manifold* sem necessidade de reparo externo no fatiador.
- **Performance:** `<= 2%` de issues abertas relacionadas a travamentos de viewport em uso com *Shader Preview*.
- **Adoção Open Source:** publicação oficial na `extensions.blender.org`, `>= 500` stars no GitHub e `>= 5` Texture Packs comunitários em CC0 contribuídos ou compatíveis.

---

## 12. Riscos Técnicos e Plano de Mitigação

| Risco | Probabilidade | Impacto | Mitigação |
| :--- | :---: | :---: | :--- |
| Divergência visual entre *Shader Preview* (bump) e *Geometry Nodes* (displacement real) | Média | Alto | Construir especificações unificadas por preset e calibrar fator de escala de bump com cenas de teste comparativas lado a lado. |
| Quebra de compatibilidade em atualizações do Blender (4.2 → 4.5 → 5.x) | Média | Alto | Isolar APIs voláteis em `core/compat.py`, testar em matriz de versões do Blender no CI e evitar nós experimentais instáveis. |
| Explosão de RAM em *Subdivisão Localizada* ou *Voxel Remesh* em peças mal escaladas | Alta | Alto | Normalização métrica obrigatória antes do Auto-Prep + estimador prévio de contagem de vértices com bloqueio acima de `2.5M` sem confirmação explícita. |
| Exportação 3MF inconsistente entre fatiadores | Baixa | Médio | Seguir estritamente o padrão *3MF Core Spec 1.2.3* com unidade `millimeter` e incluir fixture de teste validada contra parsers XML e fatiadores reais. |
| Publicação de release com versão desalinhada entre tag e `blender_manifest.toml` | Média | Médio | Gate bloqueante automatizado via `scripts/extract_changelog.py` tanto no CI quanto no workflow de Release. |

---

## 13. Glossário Técnico

- **Blender Extension:** formato oficial introduzido no Blender 4.2 LTS usando `blender_manifest.toml` e CLI `blender --command extension`.
- **Displacement Físico:** deslocamento real das posições de vértices da malha (ao contrário de bump/normal maps que simulam relevo apenas na iluminação).
- **Dual-Mode Pipeline:** alternância rápida entre visualização leve por shader (*Shader Preview*) e deslocamento geométrico real (*Viewport Geometry* / *Print Resolution*).
- **FDM (Fused Deposition Modeling):** impressão 3D por extrusão de filamento termoplástico (bicos comuns de `0.2–0.6 mm`).
- **Fuzzy Skin:** recurso de fatiadores que adiciona vibração/ruído aleatório nos perímetros externos da peça impressa.
- **Manifold (Estanque / Watertight):** malha fechada onde cada aresta é compartilhada por exatamente duas faces com normais consistentes, requisito essencial para fatiamento sem erros.
- **Overhang:** superfície inclinada voltada para baixo que excede o ângulo máximo auto-sustentável da impressora sem suportes.
- **Projeção Triplanar (Box Projection):** técnica que projeta uma textura 2D a partir dos três eixos cartesianos (X, Y, Z) e mescla pelas normais da superfície, dispensando mapa UV.
- **SLA / MSLA:** impressão 3D por fotopolimerização de resina líquida, capaz de reproduzir micro-texturas de `0.02–0.05 mm`.
- **Texture Pack:** pacote modular externo contendo manifesto `pack.json` compatível com `schemas/texture-pack.schema.json`, miniaturas e eventuais mapas de altura em CC0.

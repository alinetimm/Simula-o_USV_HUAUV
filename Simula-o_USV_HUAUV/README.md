# Simulações da Dinâmica do USV para Dissertação de Mestrado

Este repositório contém os scripts Python desenvolvidos para a minha dissertação intitulada "MODELAGEM 6-DOF DE UM VEÍCULO DE SUPERFÍCIE NÃO TRIPULADO PARA MISSÕES COLABORATIVAS COM VEÍCULOS HÍBRIDOS NÃO TRIPULADOS".

Os códigos implementam o modelo matemático do USV e simulam seu comportamento sob a perturbação de um HUAUV (Hybrid Unmanned Aerial-Underwater Vehicle) durante operações de pouso e decolagem.

## Nota sobre as Versões dos Scripts

Este repositório está organizado em dois grupos de arquivos:
1. **Scripts Finais (Defesa):** Versões consolidadas utilizadas para gerar os resultados apresentados na defesa da dissertação.
2. **Scripts da Qualificação (Histórico):** Versões originais desenvolvidas para a banca de qualificação, mantidas para fins de documentação histórica e validação da evolução do modelo.

---

## 1. Simulações Finais (Versão Atual / Defesa)

Estes arquivos contêm a versão mais robusta da modelagem e da estratégia de simulação.

### Cenarios_Metodos_Tipos.py (Script Principal)
Este é o script definitivo da simulação. Ele integra a validação numérica com a análise operacional de múltiplos cenários.
* **Objetivo:** Simula 5 cenários distintos de pouso (Nominal, Excentricidade Longitudinal, Transversal e Diagonais com acoplamento Roll-Pitch) para avaliar a estabilidade do USV sob diferentes condições de carregamento.
* **Metodologia:** Cada cenário é simulado concorrentemente com três solvers diferentes (RK23, RK45, DOP853) para garantir a precisão numérica.
* **Saídas:** Gera conjuntos de gráficos comparativos em PDF para as fases de Pouso e Decolagem (ex: "_LinearPos_Landing.pdf"), permitindo a análise direta da resposta dinâmica em cada caso.

### Analise_Sensibilidade_2.0.py
Versão aprimorada da análise de robustez, alinhada com os cenários finais.
* **Objetivo:** Avalia o impacto das incertezas paramétricas (Massa Adicional e Amortecimento) sobre o modelo final utilizado na defesa.
* **Saídas:** Gráficos de envelope que demonstram os limites de estabilidade do sistema frente a variações de +/- 20% nos parâmetros hidrodinâmicos.

---

## 2. Arquivos da Qualificação (Histórico & Documentação)

Os arquivos abaixo foram utilizados durante a fase de Qualificação e são mantidos para registro histórico. Note que o script de animação ainda é a ferramenta principal para visualização 3D.

* **simulacao_completa.py:** Roda uma única simulação detalhada do modelo físico base. Foi utilizado para a validação inicial das equações de movimento.
* **Animation.py:** Gera a visualização gráfica da missão. Cria figuras com "snapshots" da operação e renderiza um vídeo MP4 mostrando a atitude do USV em tempo real.
* **analise_sensibilidade.py (Versão 1.0):** Focado na investigação inicial do impacto das incertezas do modelo (Comparação: Nominal vs. Limites).
* **Comparação_de_métodos.py:** Script dedicado exclusivamente à validação matemática dos solvers de EDOs, gerando gráficos empilhados para comparação técnica isolada.

---

## Requisitos

Para executar os scripts, você precisará do Python 3.x e das seguintes bibliotecas:

```bash
pip install numpy matplotlib scipy
```

### Dependência Especial: FFmpeg (Apenas para Animation.py)

Para salvar a animação em .mp4, o script `Animation.py` requer o FFmpeg.

* **Instalação:** Baixe em https://ffmpeg.org/download.html.
* **Configuração:** Adicione o executável ao PATH do sistema ou configure o caminho na variável `ffmpeg_path` dentro do script.

## Como Executar

### Para os Resultados da Defesa (Recomendado)

**1. Simulação Multicenário:**
Gera os dados e gráficos de todos os cenários de pouso (Nominal e Excêntricos) com validação de solvers.

```bash
python Cenarios_Metodos_Tipos.py
```

**2. Análise de Sensibilidade Atualizada:**
Gera os gráficos de envelope de incerteza para o modelo final.

```bash
python Analise_Sensibilidade_2.0.py
```

### Para Visualização e Arquivos Legados

**Visualização Animada (Vídeo):**

```bash
python Animation.py
```

**Simulações da Qualificação:**

```bash
python simulacao_completa.py
python analise_sensibilidade.py
python Comparação_de_métodos.py
```

**Autora: Aline da Graça Gouvêa Timm  
Data: 2024-2026**
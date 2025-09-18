# Simulações da Dinâmica do USV para Dissertação de Mestrado

Este repositório contém os scripts Python desenvolvidos para a minha dissertação entitulada "MODELAGEM 6-DOF DE UM VEÍCULO DE SUPERFÍCIE NÃO TRIPULADO PARA MISSÕES COLABORATIVAS COM VEÍCULOS HÍBRIDOS NÃO TRIPULADOS". Os códigos implementam o modelo matemático do USV e simulam seu comportamento sob a perturbação de um HUAUV durante operações de pouso e decolagem.

## Estrutura do Repositório

Existem quatro scripts principais, cada um com um objetivo específico:

1.  `simulacao_completa.py`: Roda uma única simulação detalhada utilizando o modelo físico completo (incluindo a matriz de Coriolis) e gera gráficos estáticos (PDF) para cada variável de estado (posição e velocidade, linear e angular).
2.  `Animation.py`: Utiliza o mesmo modelo completo para gerar visualizações avançadas, incluindo figuras em PDF com "snapshots" da missão e uma animação completa em vídeo (MP4) que mostra a atitude do USV em tempo real.
3.  `analise_sensibilidade.py`: Focado em investigar o impacto das incertezas do modelo. Roda três simulações (nominal, limite inferior e limite superior) variando os parâmetros hidrodinâmicos e gera um único gráfico comparativo que visualiza o envelope de incerteza dos resultados.
4.  `Comparação_de_métodos.py`: Compara diferentes métodos de integração numérica (solvers de EDOs) para validar a robustez da solução. Gera gráficos empilhados que mostram o resultado de cada solver lado a lado.

## Requisitos

Para executar os scripts, você precisará do Python 3.x e das seguintes bibliotecas, que podem ser instaladas via `pip`:

```bash
pip install numpy matplotlib scipy
```

### Dependência Especial: FFmpeg

O script `Animation.py` requer o **FFmpeg** para salvar a animação como um arquivo de vídeo `.mp4`.

-   **Instalação:** O FFmpeg é um programa externo e não é instalado via `pip`. Você pode baixá-lo em [https://ffmpeg.org/download.html](https://ffmpeg.org/download.html).
-   **Configuração:** Após a instalação, certifique-se de que o executável `ffmpeg.exe` esteja no PATH do seu sistema ou edite o caminho diretamente no script `visualizacao_animada.py`, na linha:
    ```python
    # Altere este caminho para o local onde você extraiu o FFmpeg
    ffmpeg_path = r"C:\caminho\para\seu\ffmpeg\bin\ffmpeg.exe" 
    ```

## Como Executar as Simulações

Abra um terminal ou prompt de comando, navegue até a pasta onde os arquivos estão salvos e execute os seguintes comandos:

### 1. Simulação Completa e Gráficos Detalhados

Este script é ideal para uma análise quantitativa detalhada de uma única simulação.

```bash
python simulacao_completa.py
```

-   **O que ele faz:** Roda a simulação com o modelo completo.
-   **Saídas Geradas:** 8 arquivos PDF com gráficos de linha para as posições e velocidades lineares/angulares (`fig_linear_positions_...`, `fig_angular_velocities_...`, etc.).

### 2. Visualização Animada da Missão

Este script é perfeito para apresentações e para uma compreensão qualitativa e intuitiva da dinâmica do USV.

```bash
python Animation.py
```

-   **O que ele faz:** Roda a simulação e renderiza os resultados visualmente.
-   **Saídas Geradas:**
    -   `figure_landing_sequence.pdf`: Snapshots da fase de pouso.
    -   `figure_takeoff_sequence.pdf`: Snapshots da fase de decolagem.
    -   `full_mission_animation.mp4`: Vídeo completo da simulação.

### 3. Análise de Sensibilidade

Use este script para gerar o gráfico que valida a robustez do modelo frente às incertezas dos parâmetros.

```bash
python analise_sensibilidade.py
```

-   **O que ele faz:** Executa três simulações (nominal, -20% e +20% nos parâmetros) e as compara.
-   **Saída Gerada:** `fig_analise_sensibilidade.pdf`, contendo os gráficos de *Heave* e *Pitch* com o envelope de incerteza.

### 4. Comparação de Métodos de Integração Numérica

Use este script para validar a solução numérica e entender como diferentes solvers se comportam.

```bash
python Comparação_de_métodos.py
```

-   **O que ele faz:** Executa a simulação com múltiplos solvers (`RK23`, `RK45`, `BDF`, etc.).
-   **Saídas Geradas:** 8 arquivos PDF (`..._comparison.pdf`), cada um contendo gráficos empilhados que comparam os resultados dos diferentes solvers.

## Resumo das Diferenças

A tabela abaixo resume as principais diferenças entre os quatro scripts:

| Arquivo | Objetivo Principal | Saídas Geradas (Outputs) | Detalhes Metodológicos Chave |
| :--- | :--- | :--- | :--- |
| `simulacao_completa.py` | Análise quantitativa detalhada de uma única simulação. | 8 arquivos PDF com gráficos de linha. | Utiliza o modelo 6-DOF completo, incluindo matriz de Coriolis e modelo de força detalhado. |
| `Animation.py.py`| Comunicação visual e qualitativa dos resultados. | 2 arquivos PDF (snapshots) e 1 vídeo MP4. | Utiliza o mesmo modelo completo do script anterior, mas o foco é na renderização gráfica. |
| `analise_sensibilidade.py`| Validar a robustez do **modelo físico** e suas incertezas. | 1 arquivo PDF com gráficos comparativos. | Executa múltiplas simulações variando sistematicamente os parâmetros de massa adicionada e amortecimento. |
| `Comparação_de_métodos.py` | Validar a robustez da **solução numérica** do modelo. | 8 arquivos PDF com gráficos comparativos empilhados. | Executa a simulação com múltiplos métodos de integração (RK23, RK45, BDF, etc.) e os compara visualmente. |

---

**Autora:** Aline da Graça Gouvêa Timm
**Data:** Setembro de 2025
# Ambiguidade geométrica em "1/4 do comprimento" para o offset longitudinal `x`

Item 6b da correção ao item 6 do prompt 13b (`docs/DECISOES.md`, 2026-07-28). Registra uma ambiguidade de leitura na predição de pitch — **não a resolve**. Pendente de medição.

## 1. A ambiguidade

`docs/ACHADOS_AUDITORIA.md` seção 5 define o offset longitudinal do pad de pouso como `x = L/4`, "à proa". `L` — "comprimento do flutuador" — é `1276,16mm` (`[DESENHO]`, seção 2 do mesmo documento). Isso dá `x = 319,04mm`, o valor usado hoje em `src/predicao.py` e em `scripts/gerar_tabela_validacao.py` (`X_PAD = L/4`).

Mas "1/4 do comprimento" admite uma segunda leitura: `B`, a "boca do convés", é `1000mm` (`[DESENHO]`, mesma seção). Se `x` fosse lido como `1/4` dessa cota de convés em vez do comprimento do flutuador, `x = 250,00mm` — um valor **21,6% menor**.

Nenhuma das duas leituras está mais claramente certa que a outra a partir do texto de `docs/ACHADOS_AUDITORIA.md` isoladamente — "1/4 do comprimento" não especifica comprimento de quê. O documento-fonte já observa, na seção 5.3, que o dado prefere `x=L/4` (erros de −15% a +1% contra 8%-29% com `x=B/4`) — mas essa preferência foi estabelecida usando pitch medido na janela transiente, que este mesmo repositório já invalidou como fonte de amplitude (`docs/DEGRAU_OU_RAMPA.md`, `docs/DECISOES.md`, 2026-07-27/28). A preferência entre as duas leituras nunca foi reestabelecida com a janela corrigida.

## 2. Impacto na predição

`src/predicao.py:degrau_pitch`, com os dois valores de `x`, `GM_L=2,87033m` (geométrico, `src/hydro.py`), `m_usv=24,37838kg`, `m_HUAUV=10,0kg`:

| leitura de `x` | valor | pitch previsto |
|---|---|---|
| `L/4` (flutuador, `1276,16mm`) | `319,04mm` | **1,8528°** |
| `B/4` (convés, `1000mm`) | `250,00mm` | **1,4517°** |

**Diferença: 27,6% (~28%).** Isso é comparável em magnitude à própria discrepância entre a predição e o pitch medido nos eventos centrais (`docs/TRIM_ESTATICO.md`, `docs/DEGRAU_OU_RAMPA.md`) — a ambiguidade de leitura, sozinha, já explicaria uma fração substancial de qualquer desvio observado, sem invocar amortecimento, `I_L` ou ruído.

## 3. O que os scripts usam hoje

`src/predicao.py` não fixa `x`, `y` — são parâmetros de `predizer()`/`degrau_pitch()`. Quem fixa `x=L/4` é o script chamador: `scripts/gerar_tabela_validacao.py` (`X_PAD, Y_PAD = L / 4, B / 4`) e `scripts/Overlay_SimVsExp.py`/`scripts/Validacao_2026.py` (mesma convenção, cenário "Diagonal Anterior"/"Diagonal_Ant"). **Todos os scripts hoje usam a leitura do flutuador (`L/4`)** — nenhum usa `B/4` para `x` (a leitura de convés só aparece hoje como o valor de `y`, o offset transversal, onde `B/4` é inequivocamente correto — `B` é a boca, o eixo certo para um offset transversal).

## 4. Isto NÃO é resolvido aqui

Não há, nos seis logs de `data/raw/`, uma medição independente de qual dimensão do desenho técnico o "pad de pouso a 1/4 do comprimento" realmente referencia — isso é uma decisão de projeto/montagem do ensaio original, não algo que os dados de atitude possam arbitrar sozinhos (o teste de razão roll:pitch, `docs/DEGRAU_OU_RAMPA.md` seção 4, é a ferramenta mais próxima disponível, mas depende de pitch ter SNR suficiente, o que não é o caso nos eventos centrais). **Pendente de medição** — a cota real do pad de pouso no desenho técnico ou no ensaio físico resolveria isso diretamente; nenhum dado deste repositório resolve.

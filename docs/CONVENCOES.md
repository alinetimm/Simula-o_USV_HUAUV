# CONVENCOES.md — braço de alavanca e massa no termo restaurador, todos os scripts

Levantamento pedido em resposta a `docs/ACHADOS_AUDITORIA.md` seção 12 (2026-07-27). Duas
grandezas verificadas em todo script que calcula o termo restaurador (`GM_T·massa·g·sin`) ou
aplica o momento do HUAUV (`tau[3]`/`tau[4]`):

1. **Braço de alavanca**: roll deve usar o offset **transversal** (`B/4` na convenção "Diagonal
   Anterior"), pitch deve usar o offset **longitudinal** (`L/4`). Índice de array: `r_pad[1]`
   (ou `R_PAD[1]`) é y/transversal, `r_pad[0]` é x/longitudinal.
2. **Massa no termo restaurador**: com o HUAUV pousado, a rigidez restauradora deve usar
   `m_usv + m_HUAUV` (deslocamento total), não `m_usv` sozinho (`docs/ACHADOS_AUDITORIA.md`
   seção 12.1 — subestima a rigidez em 41% enquanto pousado).

Escopo desta fase: só `scripts/Overlay_SimVsExp.py` e `scripts/Validacao_2026.py` podiam ser
corrigidos. Os outros 6 scripts de simulação são só registrados abaixo, não alterados.

## Tabela completa

| Script | Linha(s) | Grandeza | Convenção usada | Convenção correta | Status |
|---|---|---|---|---|---|
| `Overlay_SimVsExp.py` | 152-169 (`get_restoring_forces`) | Massa na rigidez restauradora | `m_usv + massa_pousada(t)` (0 antes do contato, `m_HUAUV` pousado) | idem | **CORRIGIDO** nesta fase (era `m_usv` sozinho) |
| `Overlay_SimVsExp.py` | 202 (`tau[3]`,`tau[4]`) | Braço de alavanca | `r_pad[1]`→roll, `r_pad[0]`→pitch, `R_PAD=[L/4,B/4,-0.2]` | roll=`B/4`, pitch=`L/4` | **já correto**, nenhuma mudança |
| `Overlay_SimVsExp.py` | 274-278 (`implied_GM_T`) | Massa no GM_T implícito | `m_usv+m_HUAUV` | idem | **CORRIGIDO** (era `m_usv` sozinho) |
| `Overlay_SimVsExp.py` | 449-451 (`eq_roll`/`eq_pitch`) | Massa no equilíbrio analítico impresso | `m_usv+m_HUAUV` | idem | **CORRIGIDO** (era `m_usv` sozinho) |
| `Validacao_2026.py` | 160-177 (`get_restoring_forces`) | Massa na rigidez restauradora | `m_usv + massa_pousada(t)` | idem | **CORRIGIDO** (era `m_usv` sozinho) |
| `Validacao_2026.py` | 248-249 (`tau_HUAUV[3]`,`[4]`) | Braço de alavanca | `r_pad[1]`→roll, `r_pad[0]`→pitch; cenários com `L/4`/`B/4` corretos | idem | **já correto** |
| `fig_6_5_convergencia_gmt.py` | 19 (`R_PAD_Y`) | Braço de alavanca (roll) | era `L/4` (`1.27616/4`) | `B/4` (`1.000/4`) | **CORRIGIDO** |
| `fig_6_5_convergencia_gmt.py` | 22-23 (`implied_GM_T`) | Massa | era `M_USV` sozinho | `M_USV+M_HUAUV` | **CORRIGIDO** |
| `fig_6_6_sensibilidade.py` | 18 (`Y_PAD`) | Braço de alavanca (roll) | era `L/4` | `B/4` | **CORRIGIDO** |
| `fig_6_6_sensibilidade.py` | 24 (`degrau_roll(...)`) | Massa | delega a `src/predicao.degrau_roll`, que já soma `m_usv+m_HUAUV` internamente | idem | **já correto** — não havia bug de massa aqui, ao contrário do que uma leitura literal da seção 12.2 sugeria; conferido antes de tocar |
| `gerar_tabela_validacao.py` | 51 (`X_PAD`,`Y_PAD`) | Braço de alavanca | `X_PAD=L/4` (pitch), `Y_PAD=B/4` (roll) | idem | **já correto** |
| `gerar_tabela_validacao.py` | 120-125 (`offset_implicado`) | Massa | `(M_USV+M_HUAUV)` | idem | **já correto** |
| `gerar_resultados_md.py` | 19 (`X_PAD`,`Y_PAD`) | Braço de alavanca | `X_PAD=L/4`, `Y_PAD=B/4` | idem | **já correto** |
| `Analise_de_sensibilidade.py` | 122-123 | Massa na rigidez restauradora | `m_usv` sozinho (sem termo de HUAUV pousado) | `m_usv+m_HUAUV` quando pousado | **NÃO corrigido** — fora do escopo, registrado |
| `Analise_de_sensibilidade.py` | 129-130 | Braço de alavanca | `r_pad[1]`→roll, `r_pad[0]`→pitch (índice correto); `r_pad=[0.1,0.05,-0.2]` é cenário próprio, não derivado de `L/4`/`B/4` | índice já correto | correto (índice); magnitude é escolha de cenário à parte, já registrada em `docs/DIVERGENCIA_PARAMETROS.md` |
| `Analise_Sensibilidade_2.0.py` | 67-68 | Massa na rigidez restauradora | `m_usv` sozinho (via `W_curr=m_curr*g`) | `m_usv+m_HUAUV` quando pousado | **NÃO corrigido** |
| `Analise_Sensibilidade_2.0.py` | 73-74 | Braço de alavanca | `r_pad_diagonal[1]`→roll (índice correto); magnitude `[-0.4,0.3,-0.2]`, cenário próprio | índice já correto | correto (índice) |
| `Animation.py` | 85-86 | Massa na rigidez restauradora | `m_usv` sozinho | `m_usv+m_HUAUV` quando pousado | **NÃO corrigido** |
| `Animation.py` | 159-160 | Braço de alavanca | índice correto; `r_pad=[0.1,0.05,-0.2]` | índice já correto | correto (índice) |
| `Cenarios_Metodos_Tipos.py` | 65-66 | Massa na rigidez restauradora | `m_usv` sozinho | `m_usv+m_HUAUV` quando pousado | **NÃO corrigido** |
| `Cenarios_Metodos_Tipos.py` | 132-133 | Braço de alavanca | índice correto; cenários com `L/4`/`B/4` corretos | idem | correto |
| `Comparação_de_métodos.py` | 43-44 | Massa na rigidez restauradora | `m_usv` sozinho | `m_usv+m_HUAUV` quando pousado | **NÃO corrigido** |
| `Comparação_de_métodos.py` | 67 | Braço de alavanca | índice correto; `r_pad=[0.1,0.05,-0.2]` | índice já correto | correto (índice) |
| `Simulação_completa.py` | 92-93 | Massa na rigidez restauradora | `m_usv` sozinho | `m_usv+m_HUAUV` quando pousado | **NÃO corrigido** |
| `Simulação_completa.py` | 179-180 | Braço de alavanca | índice correto; `r_pad=[0.1,0.05,-0.2]` | índice já correto | correto (índice) |

## Achados

1. **O bug de braço de alavanca (L/4 no lugar de B/4) é exclusivo dos dois scripts de figura novos
   desta fase** (`fig_6_5`, `fig_6_6`) — nenhum dos 8 scripts de simulação, nem os dois geradores
   de tabela/relatório, tinha esse problema. Todos os 8 scripts de simulação usam corretamente
   `r_pad[1]`/`R_PAD[1]` (índice y, transversal) para o momento de roll e `r_pad[0]`/`R_PAD[0]`
   (índice x, longitudinal) para o momento de pitch.
2. **O bug de massa (rigidez restauradora com `m_usv` sozinho) é sistêmico** — estava presente nos
   8 scripts de simulação antes desta fase. Só os 2 do escopo foram corrigidos. Os outros 6 têm o
   mesmo problema que `docs/ACHADOS_AUDITORIA.md` descreve para `Overlay_SimVsExp.py`: a rigidez
   restauradora fica subestimada em ~41% (a fração exata depende de `m_HUAUV/m_usv` de cada
   script) sempre que a simulação representa o HUAUV pousado. Isso afeta qualquer resultado desses
   6 scripts na fase pousada — não só `GM_T`, mas qualquer conclusão sobre a magnitude do degrau de
   atitude simulado.
3. `gerar_tabela_validacao.py` e `gerar_resultados_md.py` (desta mesma fase de correções, código
   novo) já estavam corretos nos dois quesitos — escritos originalmente reaproveitando
   `src/predicao.py`, que já tinha a convenção certa desde a fase anterior.

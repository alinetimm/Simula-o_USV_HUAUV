# INVENTARIO_LOGS.md — Inventário dos seis .BIN do ArduRover

Método: cada log foi aberto com `pymavlink.DFReader.DFReader_binary` (mesma classe usada em
`Overlay_SimVsExp.py:load_experimental`, linha 264). O instante de evento foi buscado com uma
cópia **literal** de `detect_event()` (`Overlay_SimVsExp.py:192-230`), aplicada ao canal `ATT.Roll`
de cada log inteiro (sem `EVENT_SEARCH`, ou seja, varrendo o log todo). Um segundo evento foi
buscado excluindo ±15 s ao redor do primeiro, para checar se existe um degrau de sinal oposto
(candidato a decolagem) em outro ponto do mesmo log. Script: ver `baseline/inventario_logs.py`.

Data/hora vêm da primeira mensagem `GPS` com `Status>=3` (fix 3D), convertendo `GWk`/`GMS`
(semana GPS / milissegundos da semana) para UTC via época GPS 1980-01-06.

**Correção (2026-07-27, `docs/ACHADOS_AUDITORIA.md`):** os horários abaixo estavam 18 s
adiantados — a conversão original não subtraía o offset GPS→UTC de segundos bissextos (18 s
acumulados desde 1980, sem novo bissexto desde 2016). Confirmado batendo a subtração com os
horários independentemente re-derivados em `docs/ACHADOS_AUDITORIA.md`. Tabela corrigida abaixo;
os instantes em "tempo de boot" (coluna Duração, coluna de evento) não são afetados — só a
conversão para UTC.

## Tabela-resumo

| Log | Duração (boot) | Data/hora (GPS, UTC) | Lat/Lng 1º fix | Evento principal (detect_event) | Sustentado? | Compatível com POUSO | Compatível com DECOLAGEM |
|---|---|---|---|---|---|---|---|
| 00000178.BIN | 261.0–338.3 s (77.2 s) | 2026-05-13 13:53:33 | ~(0, 0)* | t=333.0s, Δ=−3.17° | não verificável (log acaba 5s depois) | não | possível (sinal invertido) |
| 00000179.BIN | 56.2–106.1 s (49.8 s) | 2026-05-13 13:55:47 | ~(0, 0)* | t=94.1s, Δ=−1.71° | não verificável (log acaba 12s depois) | não | possível (sinal invertido); 2º evento oposto em t=64.3s Δ=+1.42° |
| **00000180.BIN** | 53.1–214.1 s (160.9 s) | 2026-05-13 13:57:30 | ~(0, 0)* | t=66.8s, Δ=+3.23° | **sim** (−2.45° vs −1.70° nível absoluto) | **sim** | não |
| 00000181.BIN | 187.3–233.4 s (46.2 s) | 2026-05-13 14:03:18 | ~(0, 0)* | t=207.4s, Δ=+2.16° | **sim** (+2.28° vs +2.41°) | **sim** | não |
| 00000182.BIN | 41.4–94.0 s (52.6 s) | 2026-05-13 14:04:47 | ~(0, 0)* | t=52.7s, Δ=+0.96° | sim, mas amplitude pequena | fraco/marginal | 2º evento oposto em t=85.9s Δ=−0.59° — candidato a decolagem |
| 00000183.BIN | 309.9–743.8 s (433.9 s) | 2026-05-13 14:10:49 | ~(0, 0)* | t=738.7s, Δ=+43.47° | não verificável (log acaba 5s depois) | **amplitude incompatível com o regime hidrostático visto em 180/181 (~2–3°); provável evento diferente (manuseio manual/queda), não um pouso controlado** | não |

\* Lat/Lng do fix ficam em torno de (−0.0000032°, −0.0000052°), ou seja, essencialmente a origem
(0°N, 0°E). Isso **não** é a localização real do ensaio — é o comportamento típico de um receptor
GPS sem visada de céu (ensaio indoor em tanque), que reporta `Status=3` (fix 3D) mas com posição
não confiável/travada perto de zero. As coordenadas não devem ser usadas como georreferência real.

## Achado central: NÃO é n=1

O pipeline atual (`Overlay_SimVsExp.py`) só usa `00000180.BIN` e a validação roda com **n=1**
evento de pouso. Rodando o **mesmo detector** nos outros cinco logs:

- **00000180.BIN** e **00000181.BIN** mostram um degrau de roll positivo, sustentado (nível
  comparável entre "logo após" e "bem depois"), de magnitude semelhante (+3.23° e +2.16°) — ambos
  **candidatos plausíveis a um segundo evento de pouso** com a mesma assinatura do que hoje é
  tratado como o único caso validado. Isso por si só já dobraria o n de 1 para 2.
- **00000182.BIN** tem um degrau positivo pequeno (+0.96°, sustentado) seguido, mais tarde no
  mesmo log, de um degrau **oposto** (−0.59°) — padrão compatível com um ciclo pouso→decolagem
  dentro do mesmo arquivo, embora a amplitude do primeiro degrau seja pequena e mereça inspeção
  visual antes de contar como evento válido.
- **00000178.BIN** e **00000179.BIN** têm o evento de maior amplitude do log com sinal **negativo**
  perto do fim do arquivo (o log termina poucos segundos depois, então o critério de
  "sustentado" — nível parecido bem antes vs. bem depois do degrau — não pôde ser confirmado por
  falta de dados pós-evento). Sinal negativo é o oposto do degrau de pouso visto em 180/181, e é
  consistente com a hipótese de DECOLAGEM (roll retornando/invertendo em relação à baseline), mas
  fica em aberto sem confirmação de sustentação.
- **00000183.BIN** é um caso à parte: é o log mais longo (434 s) e o único com **6 eventos de
  ARM** (campo `ARM`, contagem 6) — ou seja, this log contém **múltiplos ciclos de
  armar/desarmar**, prova de que ele cobre várias repetições de ensaio em uma única sessão de
  boot. O evento de maior amplitude (+43.47°) é fisicamente incompatível com a resposta
  hidrostática de ~2–3° observada em 180/181 (GM_T do casco não produz 43° de banda para uma
  massa pontual de 10 kg deslocada — ver `AUDITORIA_ENTRADA.md`); é quase certamente manuseio
  manual do casco (embarque/desembarque do barco no tanque, ou reposicionamento entre repetições),
  não uma dinâmica de pouso do HUAUV. Existe também um segundo evento, de amplitude compatível
  (+3.37° em t=375.6s), que **é** um candidato razoável a mais um evento de pouso.

**Resposta à pergunta do item 3 ("quantos eventos de pouso e decolagem existem no total")**: com
os critérios acima (degrau sustentado positivo ~2–3° = assinatura de pouso), a contagem plausível
de eventos-candidatos a pouso sobe de **1 (usado hoje) para pelo menos 3–4** (180, 181, o segundo
evento em 183, e possivelmente o primeiro em 182), mais **2–3 candidatos a decolagem** (eventos
negativos em 178, 179, e o segundo evento de 182). Isso é uma **estimativa por detector
automático, não uma confirmação visual/manual** de cada caso — antes de qualquer mudança na
validação (que está fora do escopo desta fase), cada candidato precisaria ser inspecionado
individualmente (plotar roll bruto ao redor do evento, cruzar com `RCOU`/`MODE` para confirmar que
não é manobra do próprio ArduRover, e idealmente cruzar com registro em vídeo/planilha de ensaio se
existir) para confirmar que é de fato um pouso/decolagem do HUAUV e não outra manobra do USV.

## Tipos de mensagem

Os seis logs têm um conjunto de tipos de mensagem quase idêntico (56–59 tipos: `ATT`, `AHR2`,
`BARO`, `GPS`, `IMU`, `MAG`, `RCIN`, `RCOU`, `XKF*` do EKF3, etc. — saída completa por log em
`baseline/inventario_logs_stdout.txt`). `00000181.BIN` e `00000183.BIN` têm dois tipos extras
(`XKY0`, `XKY1` — inovações do filtro de vento/side-slip do EKF3) que os demais não têm; isso é
normal (mensagens aparecem sob demanda) e não indica gravação diferente.

## Nota sobre a numeração dos boot-times

O tempo "desde o boot" de cada log **não é comparável entre arquivos**: cada `.BIN` corresponde a
uma sessão de energização (`power-cycle`) separada do piloto automático, com relógio de boot
próprio (por isso 179 começa em boot=56s e 178 em boot=261s, mesmo sendo cronologicamente
posterior — o boot resetou). A ordem cronológica real dos ensaios é dada pelo horário GPS (UTC),
que confirma a ordem 178 → 179 → 180 → 181 → 182 → 183, todos na mesma tarde
(2026-05-13, 13:53–14:11 UTC, ~18 minutos de sessão).

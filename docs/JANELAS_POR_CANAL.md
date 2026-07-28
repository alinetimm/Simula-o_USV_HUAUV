# Janela de amplitude por canal — teste de contaminação assimétrica

Item 0 da retomada dos itens 2-7 do prompt 13 (`docs/DECISOES.md`,
2026-07-28). A contaminação de `W=12s` por deriva/abatimento foi estabelecida
em `docs/ACHADOS_AUDITORIA.md` seção 8 para **roll** (evento de
`00000180.BIN` t=66,8s: excursão de yaw 3° em `FAST_WIN` contra 17° em
`DRIFT_WIN`, barco transladando a ~0,4 m/s). Abatimento é uma deriva de
**translação lateral/transversal** — produz um viés esperado em roll (o eixo
transversal), não necessariamente em pitch (longitudinal). Este documento
testa se essa assimetria é real: o delta de pitch em `W=12s` correlaciona com
excursão de yaw e velocidade GPS tanto quanto o de roll?

## 1. Metodologia

Para cada evento (roll e pitch, detectados independentemente,
`src/eventos.py:detectar_degraus` — versão anterior a esta fase, gap/W ainda
não separados por canal neste teste específico), medido `delta(W=12s,
gap=4s)` no próprio canal, e:

- **excursão de yaw**: `max−min` do yaw (com `unwrap` para não cortar em
  ±180°) na janela `(tc+gap, tc+gap+12]` — a mesma janela "depois" que gerou
  o delta.
- **velocidade GPS**: média do campo `GPS.Spd` (m/s) na mesma janela.

Correlação de Pearson entre o delta (e `|delta|`) e cada uma dessas duas
variáveis, através de todos os eventos com dado suficiente nos seis logs.

## 2. Resultado

| canal | n | corr(delta, yaw_excursão) | corr(delta, vel. GPS) | corr(\|delta\|, yaw_excursão) | corr(\|delta\|, vel. GPS) |
|---|---|---|---|---|---|
| roll  | 18 | −0,142 (p=0,573) | −0,298 (p=0,230) | −0,173 (p=0,493) | −0,297 (p=0,231) |
| pitch | 20 | +0,211 (p=0,371) | −0,323 (p=0,165) | −0,143 (p=0,547) | −0,058 (p=0,809) |

Nenhuma das oito correlações (quatro por canal) é estatisticamente
significativa a `α=0,05` — o maior `|r|` é 0,32 (pitch vs. velocidade GPS,
sinal bruto), com `p=0,165`. A amostra (18-20 eventos, incluindo os eventos
de recolhimento do barco em `00000183.BIN`, com excursões de yaw de até 268°)
não tem poder estatístico para detectar uma correlação moderada com
confiança — este teste não prova ausência de contaminação, só ausência de
evidência dela nesta amostra e nesta definição específica de janela (`W=12s`
pós-evento, não o `DRIFT_WIN=(5,45)` mais longo usado na evidência original
de roll).

## 3. Decisão

Seguindo a regra estabelecida: **pitch não mostrou correlação significativa,
então passa a usar `W=12s` como janela de amplitude.** Roll continua em
`W=6s` — não porque este teste tenha mostrado correlação significativa para
roll (não mostrou, com esta definição de janela), mas porque a contaminação
de roll já está estabelecida por evidência direta de um evento específico
(seção 8, ACHADOS, `DRIFT_WIN`), um teste diferente e anterior a este, que
este documento não revisita.

Isso fica registrado no código, não só aqui:
`src/eventos.py`, `W_AMPLITUDE = {"roll": 6.0, "pitch": 12.0}`, com a
justificativa completa no docstring do módulo.

## 4. O que este resultado não decide

Roll continuar em `W=6s` apesar de não mostrar correlação significativa
*nesta* definição de janela é uma decisão que prioriza a evidência de evento
único mais direta (yaw+translação medidos no mesmo evento que produziu o
degrau) sobre um teste agregado de baixo poder. Se o objetivo fosse decidir
o par de janelas por canal do zero, sem a evidência anterior, os dados deste
teste sozinhos não distinguiriam os dois canais — nenhum dos dois mostra
correlação significativa. Isso é reportado explicitamente para não passar a
impressão de uma assimetria mais forte do que os dados sustentam.

## 5. Reprodutibilidade

```python
GAP, W = 4.0, 12.0

def excursao_yaw(t, yaw, tc, gap=GAP, W=W):
    m = (t > tc + gap) & (t <= tc + gap + W)
    y = np.unwrap(np.radians(yaw[m]))
    return float(np.degrees(y).max() - np.degrees(y).min())

def gps_speed_mean(tg, spd, tc, gap=GAP, W=W):
    m = (tg > tc + gap) & (tg <= tc + gap + W)
    return float(spd[m].mean())

# delta(W=12) de cada evento vs excursao_yaw/gps_speed_mean na mesma janela,
# scipy.stats.pearsonr, por canal
```

`GPS.Spd` é o campo de velocidade ao solo (m/s) do ArduRover, lido
diretamente do `.BIN` (`data/raw/`, não alterado). Script ad-hoc, não
versionado nesta fase (mesmo status dos documentos anteriores desta linha de
trabalho).

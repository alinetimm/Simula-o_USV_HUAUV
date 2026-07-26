# src/

Vazio de propósito nesta reestruturação.

Os seis scripts em `scripts/` (`Overlay_SimVsExp.py`, `Validacao_2026.py`,
`Analise_de_sensibilidade.py`, `Analise_Sensibilidade_2.0.py`, `Animation.py`,
`Cenarios_Metodos_Tipos.py`, `Comparação_de_métodos.py`, `Simulação_completa.py`) contêm cada um
sua própria cópia do modelo 6-GDL (`usv_dynamics`, `get_restoring_forces`, `get_huauv_forces`,
etc.), com pequenas diferenças de implementação entre eles (não são cópias byte-a-byte —
nomes de variável, formas de calcular o efeito solo e a matriz de Coriolis diferem
sutilmente). Extrair um módulo `src/` compartilhado exigiria consolidar essas variantes em
uma única implementação e apontar os seis scripts para ela — uma refatoração de código, não
apenas uma reorganização de arquivos.

Esta fase tinha uma exigência explícita de tolerância zero na comparação numérica com
`baseline/` (item 6). Uma extração de módulo compartilhado, ainda que mecânica, arrisca
introduzir uma diferença sutil (ordem de operações, chave de dicionário, captura de variável)
que só apareceria como um número levemente diferente — exatamente o tipo de regressão que a
tolerância zero deveria pegar, mas que aumentaria desnecessariamente a superfície de risco
desta passada. Optou-se por mover arquivos sem tocar em lógica.

Se quiser consolidar os seis scripts num único `src/model_6dof.py` reutilizável, é um passo
futuro recomendado, mas deve ser feito como uma mudança de código deliberada e revisada
separadamente, não dentro de uma reestruturação de diretórios.

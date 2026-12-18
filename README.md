# IANAL

Análise de futebol em português. A [jornada da Liga Portugal](https://pulsebreakpt.github.io/IANAL/previsoes/) e o [painel de cinco competições](https://pulsebreakpt.github.io/IANAL/previsoes/299/) apresentam edições fixas. O laboratório mostra a validação histórica. A demonstração de odds na página inicial usa dados fictícios.

## Experimentar

Abre o [IANAL no GitHub Pages](https://pulsebreakpt.github.io/IANAL/). Para testar também o laboratório localmente, executa `python -m http.server 8080` e abre `http://localhost:8080/laboratorio/`. Não é preciso backend nem credenciais.

## Interface

Tema claro com verde, vermelho e dourado, inspirado no ViceOS. A identidade usa ilustrações de futebol geradas para o IANAL e monogramas próprios para as equipas. As fontes são locais e incluem as respetivas licenças em `assets/fonts/`. Big Shoulders Display e Lexend usam a SIL Open Font License. Yellowtail usa Apache 2.0.

Escolhe uma das cinco ligas na página inicial e desliza pelos primeiros jogos. Na lista completa podes combinar o dia com a equipa, a liga e a decisão do modelo. Abre a pesquisa com a lupa, com a tecla `/` ou com `Ctrl+K`. Também podes procurar as siglas dos escudos. São identificadores gráficos do IANAL, sem vínculo oficial aos clubes. O coração guarda um jogo no navegador atual.

A ficha mostra as probabilidades de vitória, empate e golos. Usa as setas para percorrer a seleção atual ou `Esc` para voltar à lista. Nos nove jogos da Liga Portugal podes comparar Poisson independente, Elo-Davidson e Dixon–Coles. A jornada arredonda os valores 1X2 a inteiros e as fichas a uma casa decimal. O laboratório permite alternar a métrica, explorar os intervalos de calibração e abrir as tabelas que servem de base aos gráficos.

Os botões de grelha e lista mudam a apresentação dos jogos sem perder a competição. O menu dá acesso direto à comparação, ao arquivo e à demonstração. Na pesquisa podes filtrar por liga e abrir mais resultados em grupos de 15.

Em [Frente a frente](https://pulsebreakpt.github.io/IANAL/#comparar) podes escolher dois jogos entre os 299 da edição e comparar as probabilidades na mesma escala. As barras crescem do centro para o lado do jogo a que pertencem. A ligação guarda apenas os identificadores dos dois jogos. Também podes começar por uma ficha ou, se tiveres pelo menos dois jogos guardados, pelos favoritos. A comparação usa as projeções já registadas.

Os testes de interface em `tests/test_ui.py` correm com Chrome e ChromeDriver no PATH. Os restantes testes funcionam só com Python.

## Núcleo de investigação

A primeira versão inclui três modelos de referência e replay cronológico, sem instalar dependências Python externas. Executa `python -m unittest discover -s tests -v`. O [plano científico e técnico](docs/arquitetura-ianal.md) contém as fontes, o protocolo, o comando e a primeira medição exploratória. Para um ensaio sem dados reais, usa `tests/fixtures/liga-demo.json` com `--competition DEMO --season DEMO --test-start 2026-09-05T00:00:00+01:00`.

## Laboratório científico 2.0

A [demonstração de odds](https://pulsebreakpt.github.io/IANAL/#painel) continua fictícia. O [laboratório](https://pulsebreakpt.github.io/IANAL/laboratorio/) está separado e usa resultados históricos: compara quatro modelos, apresenta a calibração observada e permite procurar todos os jogos avaliados, incluindo falhas. Não são previsões em direto. Consulta o [protocolo e guia de reprodução](docs/ianal-2.md).

## Previsões pré-jogo

A [primeira edição](https://pulsebreakpt.github.io/IANAL/previsoes/) separa os jogos com indicação dos casos em que o modelo se abstém. Consulta o [protocolo](docs/prospetivo.md) e a [expansão conceptual até 300 capacidades](docs/capacidades-221-300.md).

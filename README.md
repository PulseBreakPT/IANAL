# IANAL

Protótipo responsivo de análise desportiva. A vista 1X2 compara estimativas de demonstração com probabilidades implícitas nas odds, normalizadas para excluir a margem proporcional. A vista de incerteza expõe intervalos ilustrativos.

## Experimentar

Abre o [IANAL no GitHub Pages](https://pulsebreakpt.github.io/IANAL/). Para testar também o laboratório localmente, executa `python -m http.server 8080` e abre `http://localhost:8080/laboratorio/`. Não é preciso backend nem credenciais.

## Design

- **Direção:** caderno de análise de bancada, não boletim de apostas. Azul-tinta, lilás e pêssego; a linha desenhada sobre o campo remete para a leitura do jogo.
- **Percurso:** escolhe um jogo no painel à esquerda; compara Casa, Empate e Fora; alterna para incerteza sem perder o jogo selecionado.
- **Acessibilidade:** navegação com Tab, foco visível, estados marcados em texto e valores legíveis mesmo sem as cores.
- **Mobile:** lista de jogos acima da análise, sem deslocação horizontal.

Os jogos, probabilidades, preços e intervalos são fictícios. Não há previsões em tempo real, integração com operadores, recomendações de aposta ou colocação de apostas.

## Núcleo de investigação

A primeira versão inclui três modelos de referência e replay cronológico, sem instalar dependências Python externas. Executa `python -m unittest discover -s tests -v`. O [plano científico e técnico](docs/arquitetura-ianal.md) contém as fontes, o protocolo, o comando e a primeira medição exploratória. Para um ensaio sem dados reais, usa `tests/fixtures/liga-demo.json` com `--competition DEMO --season DEMO --test-start 2026-09-05T00:00:00+01:00`.

## Laboratório científico 2.0

A [demonstração pública](https://pulsebreakpt.github.io/IANAL/) continua fictícia. O [laboratório](https://pulsebreakpt.github.io/IANAL/laboratorio/) está separado e usa resultados históricos: compara quatro modelos, apresenta a calibração observada e permite procurar todos os jogos avaliados, incluindo falhas. Não são previsões em direto. Consulta o [protocolo e guia de reprodução](docs/ianal-2.md).

## Previsões pré-jogo

A [primeira edição](https://pulsebreakpt.github.io/IANAL/previsoes/) separa os jogos com indicação dos casos em que o modelo se abstém. Consulta o [protocolo](docs/prospetivo.md) e a [expansão conceptual até 300 capacidades](docs/capacidades-221-300.md).

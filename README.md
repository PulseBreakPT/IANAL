# IANAL

Protótipo responsivo de análise desportiva. A vista 1X2 compara estimativas de demonstração com probabilidades implícitas nas odds, normalizadas para excluir a margem proporcional. A vista de incerteza expõe intervalos ilustrativos.

## Experimentar

Abre `index.html` no navegador. Não há servidor, credenciais, dependências externas nem transmissão de dados.

## Design

- **Direção:** caderno de análise de bancada, não boletim de apostas. Azul-tinta, lilás e pêssego; a linha desenhada sobre o campo remete para a leitura do jogo.
- **Percurso:** escolhe um jogo no painel à esquerda; compara Casa, Empate e Fora; alterna para incerteza sem perder o jogo selecionado.
- **Acessibilidade:** navegação com Tab, foco visível, estados marcados em texto e valores legíveis mesmo sem as cores.
- **Mobile:** lista de jogos acima da análise, sem deslocação horizontal.

Os jogos, probabilidades, preços e intervalos são fictícios. Não há previsões em tempo real, integração com operadores, recomendações de aposta ou colocação de apostas.

## Núcleo de investigação

A primeira versão inclui três modelos de referência e replay cronológico, sem instalar dependências Python externas. Executa `python -m unittest discover -s tests -v`. O [plano científico e técnico](docs/arquitetura-ianal.md) contém as fontes, o protocolo, o comando e a primeira medição exploratória. Para um ensaio sem dados reais, usa `tests/fixtures/liga-demo.json` com `--competition DEMO --season DEMO --test-start 2026-09-05T00:00:00+01:00`.

O painel público mantém dados fictícios; os resultados do laboratório não são recomendações de aposta.

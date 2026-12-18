# Ensaio offline: Poisson bivariado penaltyblog

Ensaio executado com [penaltyblog 1.13.2](https://pypi.org/project/penaltyblog/1.13.2/). Instalar opcionalmente num ambiente isolado de investigação. O programa não usa o scraper da biblioteca, não acede à rede nem introduz dependências na produção. Usa duas épocas Liga Portugal [OpenFootball CC0](https://github.com/openfootball/football.json/tree/254520874b77d916d77ce64888e7889963b4efc6) e rejeita ficheiros cujo SHA-256 não corresponda ao original catalogado.

```sh
python -m pip install penaltyblog==1.13.2
PYTHONPATH=. python research/penaltyblog_walk_forward.py 2024-25.json 2025-26.json --output resultado.json
```

As duas variantes do pacote são ajustadas na primeira previsão de cada semana ISO, com histórico estritamente anterior ao corte. O IANAL mantém a política original de atualizar a referência em cada corte. Comparamos resultados no mesmo conjunto de **121 jogos**, em 15 semanas. Esta amostra já foi usada no laboratório; não é validação externa nem uma medida de lucro.

| Modelo | Log loss | Brier | Acerto 1X2 |
|---|---:|---:|---:|
| IANAL Poisson independente | 0,94192 | 0,55736 | 54,55% |
| penaltyblog Poisson independente | 0,94455 | 0,55819 | 56,20% |
| penaltyblog Poisson bivariado | 0,94556 | 0,55865 | 56,20% |

Mais desfechos modais certos não significam melhores probabilidades. O bivariado não melhorou log loss ou Brier face a nenhuma referência. **Nenhum modelo foi promovido.** [Resultado completo com proveniência](penaltyblog-portugal-report.json).

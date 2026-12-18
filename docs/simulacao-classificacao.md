# Simular o fim do campeonato (investigação)

Uso offline. Não alimenta rankings públicos, previsão em produção ou recomendações de aposta.

1. Guarda o JSON integral da época da [Bundesliga](https://api.openligadb.de/getmatchdata/bl1/2026) ou da [Premier League](https://api.openligadb.de/getmatchdata/pl/2026), incluindo jogos disputados e por disputar. Fonte: OpenLigaDB ([ODbL 1.0](https://www.openligadb.de/en/license)).
2. Regista a hora UTC real da recolha e o corte de avaliação. O comando não recolhe dados nem recupera versões passadas: não uses um ficheiro atual para simular uma data passada.
3. Executa, substituindo as horas do exemplo pelas horas reais:

```sh
python -m intelligence.league_finish bl1-2026.json bl1 2026 --snapshot-at 2026-12-18T10:35:00Z --as-of 2026-12-18T10:35:00Z --trials 10000 --seed 13
```

O resultado JSON inclui SHA-256, hora, fonte, número de ensaios, semente, pontos já ganhos e contagens para cada posição, da primeira à última. Divide as contagens pelo número de ensaios para obter frequências condicionais ao modelo. Para repetir, usa o mesmo ficheiro, parâmetros, versão do código e ambiente Python. Nenhuma distribuição foi calibrada contra finais de época.

A validação exige liga completa a duas voltas, rejeita duplicados, resultados em falta ou incompatíveis com o corte e jogos passados sem classificação. Cada equipa precisa de pelo menos dois jogos já concluídos em casa e dois fora. Uma rejeição não autoriza completar resultados em falta.

Os golos futuros são independentes com distribuição de Poisson. As taxas combinam médias ofensivas e defensivas em casa/fora, com regularização equivalente a cinco jogos ao nível da liga. Não há escalações, lesões, probabilidades de mercado ou vantagem extra arbitrária. A classificação usa pontos, diferença de golos, golos marcados e sorteio determinístico pela semente; não implementa todos os critérios oficiais (confronto direto, jogos de desempate ou sanções). 

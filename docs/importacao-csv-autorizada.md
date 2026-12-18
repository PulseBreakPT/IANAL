# Importação local de calendários e resultados

`intelligence.local_csv` usa a ideia de normalização/cache local do [SoccerData](https://github.com/probberechts/soccerdata), sem instalar scrapers nem depender de redes. Só aceita CSV locais normalizados de OpenFootball (CC0; URL raw GitHub com revisão fixada) e OpenLigaDB (ODbL; URL do campeonato/época e SHA-256 de captura upstream). Não foi copiado código do SoccerData. Não consulta serviços externos nem grava no site.

## Contrato

- CSV UTF-8: `event_id,home_id,away_id,kickoff_utc,observed_utc,status,home_goals_90,away_goals_90`.
- Uma competição, época e fornecedor por captura. Use IDs estáveis da fonte, não nomes aproximados. Não invente horas para datas sem pontapé de saída conhecido. Só `played` e `scheduled`; golos regulamentares inteiros são obrigatórios para o primeiro e proibidos para o segundo. Sem prolongamento/penáltis.
- Manifesto JSON: `provider`, `source_url`, `licence`, `source_revision`, `competition`, `season`, `captured_at`, `csv_sha256`. Fornecedores `openfootball` ou `openligadb`, licença `CC0-1.0` ou `ODbL-1.0`, respetivamente. A revisão é o commit Git de 40 caracteres do primeiro, ou o SHA-256 dos bytes **upstream** do segundo. O SHA separado `csv_sha256` é validado sobre o ficheiro local. A correspondência entre o original e o CSV depende da cadeia de captura do operador; o manifesto não comprova autenticidade, direitos de terceiros ou observações históricas por si só. Conserve o original e observe a licença/atribuição.
- `observed_utc` significa a primeira observação verificável do evento com o estado registado. Sem prova histórica, prefira a hora real de recolha; não reconstrua uma hora fictícia. A captura deve existir à hora de emissão, e cada observação tem de ser anterior à emissão. Uma recolha de hoje não simula o que se sabia em anos anteriores.

```bash
python -m intelligence.local_csv --csv captura.csv --manifest captura.json \
  --as-of 2026-12-18T12:00:00+00:00 --season-start 2026-08-01T00:00:00+00:00
```

O comando gera JSON **offline** através dos modelos prospetivos já existentes; respeita o corte, a regra de resultados recentes e o snapshot de proveniência. As amostras unitárias são sintéticas, têm sete resultados e um jogo futuro no teste ponta-a-ponta e não são recomendações nem observações reais.

`python -m unittest discover -s tests -p test_local_csv.py`

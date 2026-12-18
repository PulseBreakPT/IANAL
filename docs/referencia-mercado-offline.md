# Referência local de mercado 1X2

Ferramenta de investigação **offline**, sem feeds, scraping, odds no site, logging automático ou recomendações. Compare apenas fontes cuja autorização inclua esta análise. A opção `--rights-confirmed` é uma declaração do operador; o programa não concede nem comprova direitos. Não envie ao repositório, ao site ou a serviços externos os dados licenciados nem o resultado sem verificar os termos.

```bash
python -m intelligence.market_reference --forecast previsao-prospetiva.json \
  --market instantaneo-autorizado.json --rights-confirmed
```

O primeiro ficheiro é o snapshot produzido por `intelligence.prospective.predict`, com digest, identificador do jogo, nomes e data. O segundo é um JSON com `event_id`, `home`, `away`, `kickoff`, `observed_at`, `captured_at`, `provider`, `market_id`, `source_url` HTTPS, `rights_reference`, `market: "1x2-90m"`, `format: "decimal"` e `odds` com as três chaves `casa`, `empate`, `fora`. Use a mesma fonte, o mesmo fornecedor, a mesma hora e as regras dos 90 minutos mais descontos para as três cotações; não use cotações de qualificação ou odds misturadas. Os nomes, ID e pontapé de saída têm de corresponder ao snapshot. Registe horas reais com fuso. Não invente uma hora de observação retroativa.

Exige observado ≤ capturado ≤ emissão < início. Verifica o digest da previsão e inclui o SHA-256 canónico do snapshot de mercado. A referência proporcional é `(1/odd) / soma(1/odd)`; fornece a margem implícita e diferenças em pontos percentuais, não um consenso de mercado, valor esperado, indicação de aposta, previsão de lucro ou prova de qualidade. Não altera modelos, edição publicada ou histórico.

`python -m unittest discover -s tests -p test_market_reference.py`

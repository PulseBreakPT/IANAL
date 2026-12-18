# Open-Meteo: contexto meteorológico opcional

O adaptador Python é independente e não é chamado por nenhum workflow nem pelo modelo. Não altera probabilidades. Sem declaração explícita de uso não comercial, nem sequer consulta a rede.

```python
from intelligence.weather_context import WeatherContext
adapter = WeatherContext(noncommercial=True)  # só após confirmar o regime de utilização
evidence = adapter.at_venue(latitude_do_estadio, longitude_do_estadio, kickoff_com_timezone)
```

Apenas o endpoint gratuito, com utilização não comercial, é suportado. Licença dos **dados** CC BY 4.0, com atribuição, não equivale a uma licença para uso comercial do **serviço gratuito**. Não definir a opção quando a finalidade não estiver confirmada, e não usar este adaptador para uma operação comercial. Os [termos](https://open-meteo.com/en/terms) aplicam limites inferiores a 10.000 chamadas/dia, 5.000/hora e 600/minuto; respeitar também o orçamento conjunto de todas as instâncias. Não usar em consultas por visitante. Deve ser usada uma instância por processo, de forma sequencial. Não colocar a lista de coordenadas privadas no painel.

Usa o início da hora UTC do jogo (até 72 horas), não uma observação do estádio nem uma interpolação. Temperatura em °C, probabilidade de precipitação em percentagem e vento a 10 m em km/h. Probabilidade de precipitação refere-se ao intervalo horário do fornecedor, não à probabilidade de golo ou de vitória. Coordenadas arredondadas a três decimais. O cache processual dura 60 minutos, guarda até 256 entradas e guarda também falhas; não devolve dados vencidos quando a fonte falha. Não usar este módulo para um backtest histórico: a vintage registada é a hora UTC de recolha do JSON, não a inicialização do modelo meteorológico (que fica nula). Guardar à parte a evidência tal como foi obtida se for necessário reproduzir um estudo prospetivo. O SHA-256 identifica a resposta, não certifica tempo externo. Ausência de dados devolve None e não deve ser interpretada como bom tempo.

Ao publicar: manter a atribuição Open-Meteo, ligar a https://open-meteo.com/ e à [licença CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), e indicar a seleção/arredondamento. Ver [documentação da API](https://open-meteo.com/en/docs). Testes exclusivamente offline.

# StatsBomb → SPADL: investigação local privada

Esta ferramenta não descarrega dados, não altera os modelos e não publica nada no IANAL. Usar apenas ficheiros obtidos e autorizados pelo responsável. O [acordo StatsBomb](https://github.com/hudl/open-data/blob/master/LICENSE.pdf) exclui exploração comercial e redistribuição de dados; qualquer publicação permitida de análise exige atribuição e o logótipo oficial. Não colocar eventos, artefactos derivados, identificadores privados nem credenciais no repositório, no GitHub Actions ou na página pública. A biblioteca socceraction não concede direitos sobre dados de terceiros.

Em ambiente Python 3.11 separado:

```sh
python -m pip install -r requirements-research-spadl.txt
python -m intelligence.statsbomb_research --root /dados/locais/data --game-id 123 --home-team-id 456 --authorised-private-research
```

Os IDs acima são exemplos: verificar a equipa da casa nos metadados autorizados. A entrada local é `events/<game-id>.json`. A ferramenta usa [StatsBombLoader em modo local](https://socceraction.readthedocs.io/en/latest/api/generated/socceraction.data.statsbomb.StatsBombLoader.html) e o [conversor SPADL](https://socceraction.readthedocs.io/en/latest/api/generated/socceraction.spadl.statsbomb.convert_to_actions.html), devolvendo só contagens no terminal e SHA-256 do ficheiro. Não calcula xT, mapas de remates, métricas preditivas nem validade causal. O teste externo usa passes inteiramente sintéticos.

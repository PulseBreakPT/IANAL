# Packs CC0 · revisão offline

O dicionário português vem de [OpenFootball Clubs](https://github.com/openfootball/clubs/blob/ae3800227c449447b3a337fc0aac79a8f02f4c8b/europe/portugal/pt.clubs.txt), [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). A cópia está fixada por revisão. Não contém logótipos nem instala um fornecedor. Os nomes são referências, não provas de continuidade desportiva (equipas B são independentes, sucessões duvidosas exigem revisão). A resolução é exata após normalização; colisão, desconhecido ou nomes bloqueados resultam em abstenção, nunca correspondência aproximada. Usar apenas no âmbito português.

```python
from pathlib import Path
from intelligence.source_packs import portuguese_club_aliases, resolve_club

aliases = portuguese_club_aliases(Path("data/openfootball-pt-clubs.txt").read_text())
assert resolve_club("Benfica B", aliases) == "SL Benfica B"
```

Para [Europa](https://github.com/openfootball/europe), [Mundo](https://github.com/openfootball/world), [América do Sul](https://github.com/openfootball/south-america) e [provas UEFA](https://github.com/openfootball/champions-league), `audit_pack` avalia observações **já normalizadas** de uma competição e época por ficheiro (não é um parser genérico de Football.TXT). Fornecer os bytes originais e SHA da revisão, hora de recolha real e corte, e os IDs reconciliados com calendário oficial. Não declarar hora de um jogo só com data. Só há aprovação para revisão quando existir um resultado observado nos últimos 10 dias e pelo menos um jogo a até quatro dias com hora e confirmação independentes. Nem a atualização Git nem uma página com data indicativa bastam. O relatório retém o digest SHA-256 e não autoriza produção; ao ativar uma liga seria ainda necessário verificar identidades, qualidade temporal, volume de treino e regulamento.

[Open Matchday](https://github.com/oladeeayo/open-matchday) e derivados sujeitos a regras de fornecedores não entram nesta lista. Nada é automaticamente descarregado, publicado ou adicionado ao calendário do site.

`python -m unittest discover -s tests -p test_source_packs.py`

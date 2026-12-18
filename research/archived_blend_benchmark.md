# Ensaio offline: combinação de probabilidades

Na raiz do repositório, executar `python3 research/archived_blend_benchmark.py`. Sem acesso à rede, dependências externas, integrações ou alterações ao modelo em produção. O script verifica o SHA-256 do arquivo retrospectivo da Liga Portugal; o próprio JSON documenta as fontes OpenFootball CC0 e a política de disponibilidade aproximada.

A grelha de 21 pesos mistura probabilidades 1X2 de Poisson e Dixon–Coles. Seleção por log loss em 52 jogos, avaliação cronológica nos 69 jogos seguintes, sem dividir jogos da mesma data. O peso Dixon–Coles escolhido foi 0,45. Log loss nos últimos 69: Poisson 0,99662, Dixon–Coles 1,00664, combinação 0,99867. Acerto: 52,17%, 55,07% e 55,07%, respetivamente; a combinação **não melhorou** a métrica de seleção frente ao Poisson.

O recorte é interno a um arquivo já analisado, não constitui validação externa nem independente do desenvolvimento anterior. Nenhum modelo foi promovido. penaltyblog e footBayes não foram executados nem foram adicionados à produção.

# Roboflow Sports: análise local de trajetórias

O adaptador é opcional, só usa a biblioteca padrão de Python e não é importado pelo publicador. Não descarrega, instala nem executa modelos, não abre vídeo e não faz pedidos de rede. Notebooks, pesos, conjuntos de dados e imagens da demonstração não foram copiados. Confirma separadamente as permissões e condições aplicáveis ao vídeo, aos dados derivados e aos modelos (se usares modelos num ambiente à parte).

O [exemplo de futebol do Roboflow Sports](https://github.com/roboflow/sports/tree/main/examples/soccer) usa objetos [Supervision Detections](https://supervision.roboflow.com/latest/detection/core/) e transforma coordenadas para o plano do campo. Para adaptar uma exportação desse fluxo, passa cada objeto com `tracker_id` e `class_id` a `frame_rows(detections, pitch_points_m, time_s=...)`, passando as coordenadas correspondentes **já projetadas no relvado e convertidas em metros**. Usa a configuração de classes desse exemplo: guarda-redes=1, jogador=2. A origem (0,0) está num canto; eixos x ao longo do campo, y ao longo da largura. É responsabilidade da fonte validar a projeção, unidades, estabilidade dos IDs e direitos.

Formato de entrada (exemplo sintético mínimo):

```json
{"schema":"ianal-pitch-tracks-v1","origin":"synthetic","pitch_length_m":105,"pitch_width_m":68,"samples":[{"track":7,"time_s":0,"x_m":10,"y_m":10},{"track":7,"time_s":0.5,"x_m":13,"y_m":14}]}
```

Para dados reais autorizados usa `"origin":"authorized-local-footage"`. O ficheiro de saída tem de ser novo; guarda dados e relatórios apenas localmente, fora do repositório, e não uses nomes nem identificadores pessoais como IDs.

```sh
python -m intelligence.roboflow_tracks private/tracks.json private/report.json --confirm-local-rights
```

A saída regista distância e duração **apenas entre observações espaçadas no máximo 0,5 s**, velocidade média nesses segmentos, segmentos ignorados e contagem de amostras numa grelha de 6×4. Amostras não correspondem a duração, a posse de bola ou a distância total de um atleta. Um identificador do tracker não é uma identificação de jogador; saltos/cortes de câmara, oclusões e mudanças de ID limitam os resultados. Os testes usam apenas trajetórias sintéticas. Nenhum modelo foi executado e nada é publicado no painel.

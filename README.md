# Olist | Comércio e entregas

Estudo de e-commerce brasileiro em **Power BI**, com dados reais anonimizados da Olist. O recorte cobre **janeiro de 2017 a agosto de 2018**, por mês da compra.

| Valor das mercadorias | Pedidos entregues com itens | Ticket médio sem frete | Entregas em atraso |
| ---: | ---: | ---: | ---: |
| **R$ 13,18 milhões** | **96.211** | **R$ 137,00** | **6,79%** |

[Abrir o painel interativo](https://accorsi-lucas.github.io/PowerBI-Olist/) · [Baixar PBIX](https://github.com/accorsi-lucas/PowerBI-Olist/releases/download/v1.0.0/Olist.pbix) · [Projeto editável em texto](Olist.pbip) · [Como executar](#como-executar) · [DAX e modelo](Olist.SemanticModel/definition) · [Fonte e licença](LICENSE-DADOS.md)

## Visão comercial

A série mensal mostra a evolução do valor das mercadorias. O ranking detalha as categorias de maior valor no recorte selecionado. Use os filtros de ano da compra e UF de destino para comparar os resultados.

[![Visão comercial do Olist no Power BI Desktop, com indicadores de mercadorias, pedidos e ticket; gráfico mensal e ranking de categorias.](previews/visao-comercial.png)](https://accorsi-lucas.github.io/PowerBI-Olist/)

## Entregas e experiência

**6.531 de 96.203** pedidos entregues com datas válidas chegaram depois do dia prometido. A mediana entre compra e entrega foi de **10 dias corridos**. São Paulo teve o maior volume de atrasos, com **1.817 pedidos**, ou **4,50%** das entregas elegíveis no estado. No Rio de Janeiro, foram **1.495 pedidos**, ou **12,14%**. O volume indica o impacto e a taxa permite comparar UFs com bases diferentes.

Entre os pedidos avaliados, **62,42%** dos atrasados receberam nota 1 ou 2 (**3.981 de 6.378**). Entre os entregues no prazo, foram **9,25%** (**8.247 de 89.182**). Essa diferença descreve a associação observada nos grupos avaliados.

[![Entregas e experiência no Power BI Desktop, com prazo mediano, taxa de atraso, ranking por UF e notas por situação da entrega.](previews/entregas-experiencia.png)](https://accorsi-lucas.github.io/PowerBI-Olist/?visao=entregas)

Capturas e indicadores derivados do [dataset público da Olist no Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), sob [CC BY-NC-SA 4.0](LICENSE-DADOS.md).

## Métricas e modelo

| Indicador | Grão e cálculo |
| --- | --- |
| Valor das mercadorias | Soma de `price` nas linhas de itens dos pedidos entregues. O frete é excluído. |
| Pedidos entregues | Contagem distinta de pedidos entregues com ao menos um item no filtro. Um pedido com várias categorias entra uma vez no total e em cada categoria em que tem item. |
| Ticket médio sem frete | Valor das mercadorias dividido pelos pedidos entregues distintos na seleção. |
| Entregas em atraso | Entregas após o dia civil prometido, divididas pelos pedidos entregues com datas de compra, entrega e promessa válidas. Entregas no dia prometido contam como no prazo. |
| Prazo mediano | Mediana dos dias corridos entre a compra e a entrega, na mesma base logística. |
| Notas 1 e 2 | Pedidos com nota 1 ou 2 sobre os pedidos com nota válida de 1 a 5 em cada grupo. Em avaliações múltiplas, prevalece a resposta mais recente, com desempates por criação, identificador e nota. |

O [modelo semântico](Olist.SemanticModel/definition) mantém um fato por item de pedido entregue e um fato por pedido entregue com datas válidas. As dimensões compartilhadas são mês de compra e UF do cliente. Categoria se relaciona ao fato de itens. O recorte exclui os meses esparsos nas bordas da série. Oito pedidos entregues ficam fora da base logística por datas inválidas ou ausentes.

## Como executar

### Abrir no Power BI Desktop

Baixe [Olist.pbix](https://github.com/accorsi-lucas/PowerBI-Olist/releases/download/v1.0.0/Olist.pbix) e abra no Power BI Desktop para Windows. Os dados já estão incorporados, com as duas páginas e os filtros prontos para usar. O parâmetro `PastaDados` só precisa ser ajustado se você quiser atualizar a partir de CSVs em outro local.

### Reconstruir o projeto ou atualizar os dados

Use **Power BI Desktop** no Windows e **Python 3**. Rode os comandos na raiz do projeto. O script de preparação usa somente a biblioteca padrão.

```powershell
New-Item -ItemType Directory -Force data/raw | Out-Null
curl.exe --fail --location "https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce?datasetVersionNumber=2" --output data/raw/olist-v2.zip
python scripts/preparar.py
python -m unittest discover -s tests -v
Resolve-Path data/processed
```

1. Abra `Olist.pbip` para reconstruir o projeto, ou abra o `Olist.pbix` baixado para atualizar a cópia com os dados incorporados.
2. Em **Página Inicial → Transformar dados → Editar parâmetros**, preencha `PastaDados` com o caminho absoluto exibido por `Resolve-Path`. No `.pbip`, o parâmetro começa em branco.
3. Aplique a alteração e use **Página Inicial → Atualizar** para carregar as tabelas.

O teste requer o ZIP oficial e confere os resultados com os totais de referência, incluindo **109.880 itens**, **R$ 13.181.027,13** em mercadorias, a base de atraso e as contagens de notas por grupo. Na validação interativa, o filtro de 2017 retornou **43.426 entregas válidas** e **5,65% de atraso**, em linha com a conferência dos CSVs.

O código de preparação está em [scripts/preparar.py](scripts/preparar.py). As pastas [Olist.Report](Olist.Report/definition) e [Olist.SemanticModel](Olist.SemanticModel/definition) contêm os visuais nativos, as consultas Power Query e as medidas DAX. O PBIX é distribuído como anexo da versão `v1.0.0`. O ZIP original, os CSVs preparados e o cache do Desktop são gerados localmente.

A edição interativa para navegador está em [docs/](docs). Ela usa agregados por ano e UF. Depois de preparar os CSVs, rode `python scripts/agregar_web.py` para reconstruir os indicadores do site.

As decisões de modelagem e visualização se basearam nas referências de [esquema em estrela](https://learn.microsoft.com/en-us/power-bi/guidance/star-schema) e [design de painéis](https://learn.microsoft.com/en-us/power-bi/create-reports/service-dashboards-design-tips) da Microsoft e nos relatórios de [pedidos e entregas](https://help.shopify.com/en/manual/reports-and-analytics/shopify-reports/report-types/default-reports/order-reports) do Shopify.

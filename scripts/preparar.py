"""Prepara fatos e dimensões do ZIP v2 da Olist, sem dependências externas."""

import argparse
import csv
import io
from datetime import date, datetime
from pathlib import Path
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
PRIMEIRO_MES, ULTIMO_MES = '2017-01', '2018-08'
ABREVIACOES = ('jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez')
NOMES_CATEGORIAS = {
    'beleza_saude': 'Beleza e saúde',
    'relogios_presentes': 'Relógios e presentes',
    'cama_mesa_banho': 'Cama, mesa e banho',
    'esporte_lazer': 'Esporte e lazer',
    'informatica_acessorios': 'Informática e acessórios',
    'moveis_decoracao': 'Móveis e decoração',
    'utilidades_domesticas': 'Utilidades domésticas',
    'cool_stuff': 'Cool stuff',
    'automotivo': 'Automotivo',
    'ferramentas_jardim': 'Ferramentas e jardim',
    'perfumaria': 'Perfumaria',
    'bebes': 'Bebês',
    'telefonia': 'Telefonia',
    'brinquedos': 'Brinquedos',
    'consoles_games': 'Consoles e games',
    'eletrodomesticos': 'Eletrodomésticos',
    'eletrodomesticos_2': 'Eletrodomésticos 2',
    'eletroportateis': 'Eletroportáteis',
    'construcao_ferramentas_construcao': 'Construção e ferramentas',
    'pet_shop': 'Pet shop',
    'papelaria': 'Papelaria',
    'malas_acessorios': 'Malas e acessórios',
    'agro_industria_e_comercio': 'Agro, indústria e comércio',
    'instrumentos_musicais': 'Instrumentos musicais',
    'casa_conforto': 'Casa e conforto',
    'casa_conforto_2': 'Casa e conforto 2',
}


def ler(zip_file, name):
    with zip_file.open(f'olist_{name}_dataset.csv') as member:
        yield from csv.DictReader(io.TextIOWrapper(member, encoding='utf-8-sig', newline=''))


def salvar(output, file_name, columns, rows):
    file_path = output / f'{file_name}.csv'
    temp_path = file_path.with_suffix('.csv.tmp')
    with temp_path.open('w', encoding='utf-8', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(columns)
        writer.writerows(rows)
    temp_path.replace(file_path)


def categoria(raw):
    if not raw:
        return 'Categoria não informada'
    return NOMES_CATEGORIAS.get(raw, raw.replace('_', ' ').capitalize())


def preparar(path, output):
    with ZipFile(path) as archive:
        customers = {row['customer_id']: row['customer_state'] for row in ler(archive, 'customers')}
        products = {row['product_id']: categoria(row['product_category_name'])
                    for row in ler(archive, 'products')}
        orders = {}
        delivery_facts = {}
        items = []
        reviews = {}
        for order in ler(archive, 'orders'):
            purchased = order['order_purchase_timestamp']
            month = purchased[:7]
            if order['order_status'] != 'delivered' or not PRIMEIRO_MES <= month <= ULTIMO_MES:
                continue
            order_id = order['order_id']
            if order_id in orders:
                raise ValueError(f'Pedido duplicado na origem: {order_id}')
            state = customers[order['customer_id']]
            orders[order_id] = (len(orders) + 1, month, state)
            delivered = order['order_delivered_customer_date']
            estimated = order['order_estimated_delivery_date']
            if not delivered or not estimated or delivered < purchased:
                continue
            delivery_date = datetime.fromisoformat(delivered).date()
            due_date = datetime.fromisoformat(estimated).date()
            days = (delivery_date - datetime.fromisoformat(purchased).date()).days
            result = 'Atrasou' if delivery_date > due_date else 'No prazo'
            delivery_facts[order_id] = (month, state, result, days)

        item_keys = set()
        for item in ler(archive, 'order_items'):
            order_id = item['order_id']
            if order_id not in orders:
                continue
            key = (order_id, item['order_item_id'])
            if key in item_keys:
                raise ValueError(f'Item duplicado na origem: {key}')
            item_keys.add(key)
            items.append((*orders[order_id], products[item['product_id']], item['price'], item['freight_value']))

        for review in ler(archive, 'order_reviews'):
            order_id = review['order_id']
            if order_id not in delivery_facts or review['review_score'] not in '1 2 3 4 5'.split():
                continue
            ranking = (review['review_answer_timestamp'], review['review_creation_date'],
                       review['review_id'], int(review['review_score']))
            if order_id not in reviews or ranking > reviews[order_id]:
                reviews[order_id] = ranking

    all_months = sorted({order[1] for order in orders.values()})
    all_states = sorted({order[2] for order in orders.values()})
    all_categories = sorted({item[3] for item in items})
    delivery_rows = ((*row, reviews[key][-1] if key in reviews else None)
                     for key, row in delivery_facts.items())
    month_rows = []
    for month in all_months:
        first = date.fromisoformat(f'{month}-01')
        label = f'{ABREVIACOES[first.month - 1]}/{month[2:4]}'
        month_rows.append((month, label, first.year))

    output.mkdir(parents=True, exist_ok=True)
    salvar(output, 'itens', ('Pedido', 'Mes', 'UF', 'Categoria', 'Valor', 'Frete'), items)
    salvar(output, 'entregas', ('Mes', 'UF', 'Resultado', 'Dias', 'Nota'), delivery_rows)
    salvar(output, 'meses', ('Mes', 'MesAno', 'Ano'), month_rows)
    salvar(output, 'estados', ('UF',), ((state,) for state in all_states))
    salvar(output, 'categorias', ('Categoria',), ((name,) for name in all_categories))
    print(f'{len(items):,} itens | {len(delivery_facts):,} entregas com datas válidas | {len(reviews):,} avaliações')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zip', type=Path, default=ROOT / 'data' / 'raw' / 'olist-v2.zip')
    parser.add_argument('--saida', type=Path, default=ROOT / 'data' / 'processed')
    args = parser.parse_args()
    preparar(args.zip, args.saida)

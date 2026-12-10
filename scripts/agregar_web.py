"""Gera o JSON agregado da página web a partir dos CSVs preparados da Olist."""

import argparse
from collections import Counter
import csv
from dataclasses import dataclass, field
from decimal import Decimal
import json
from pathlib import Path
from statistics import median
from tempfile import NamedTemporaryFile


ROOT = Path(__file__).resolve().parents[1]
TODOS = 'todos'
GRUPOS_PRAZO = {'Atrasou': 'atrasou', 'No prazo': 'no_prazo'}


@dataclass
class Painel:
    pedidos: set = field(default_factory=set)
    mercadorias_por_mes: Counter = field(default_factory=Counter)
    mercadorias_por_categoria: Counter = field(default_factory=Counter)
    prazos: list = field(default_factory=list)
    entregas_por_mes: Counter = field(default_factory=Counter)
    atrasos_por_mes: Counter = field(default_factory=Counter)
    entregas_por_uf: Counter = field(default_factory=Counter)
    atrasos_por_uf: Counter = field(default_factory=Counter)
    avaliacoes_validas: Counter = field(default_factory=Counter)
    notas_baixas: Counter = field(default_factory=Counter)

    def adicionar_item(self, pedido, mes, categoria, centavos):
        self.pedidos.add(pedido)
        self.mercadorias_por_mes[mes] += centavos
        self.mercadorias_por_categoria[categoria] += centavos

    def adicionar_entrega(self, mes, uf, grupo, dias, nota):
        self.prazos.append(dias)
        self.entregas_por_mes[mes] += 1
        self.entregas_por_uf[uf] += 1
        if grupo == 'atrasou':
            self.atrasos_por_mes[mes] += 1
            self.atrasos_por_uf[uf] += 1
        if nota is not None:
            self.avaliacoes_validas[grupo] += 1
            if nota <= 2:
                self.notas_baixas[grupo] += 1

    def resumo(self, meses):
        categorias = [[categoria, valor]
                      for categoria, valor in sorted(self.mercadorias_por_categoria.items(),
                                                    key=lambda par: (-par[1], par[0])) if valor]
        ufs = [[uf, self.entregas_por_uf[uf], atrasos]
               for uf, atrasos in sorted(self.atrasos_por_uf.items(), key=lambda par: (-par[1], par[0]))]
        return {
            'comercial': {
                'mercadorias_centavos': sum(self.mercadorias_por_mes.values()),
                'pedidos': len(self.pedidos),
                'serie': [[mes, self.mercadorias_por_mes[mes]] for mes in meses],
                'categorias': categorias,
            },
            'entregas': {
                'total': len(self.prazos),
                'atrasos': sum(self.atrasos_por_mes.values()),
                'prazo_mediano': median(self.prazos) if self.prazos else None,
                'serie': [[mes, self.entregas_por_mes[mes], self.atrasos_por_mes[mes]] for mes in meses],
                'ufs': ufs,
                'avaliacoes': {
                    grupo: {'validas': self.avaliacoes_validas[grupo], 'notas_baixas': self.notas_baixas[grupo]}
                    for grupo in GRUPOS_PRAZO.values()
                },
            },
        }


def ler_csv(pasta, nome):
    with (pasta / f'{nome}.csv').open(encoding='utf-8-sig', newline='') as arquivo:
        yield from csv.DictReader(arquivo)


def recortes(paineis, mes, uf):
    for ano in (TODOS, mes[:4]):
        for estado in (TODOS, uf):
            yield paineis[ano, estado]


def agregar(pasta):
    meses = sorted({linha['Mes'] for linha in ler_csv(pasta, 'meses')})
    anos = sorted({int(mes[:4]) for mes in meses})
    ufs = sorted({linha['UF'] for linha in ler_csv(pasta, 'estados')})
    meses_por_ano = {TODOS: meses, **{str(ano): [mes for mes in meses if mes[:4] == str(ano)] for ano in anos}}
    paineis = {(ano, uf): Painel() for ano in meses_por_ano for uf in (TODOS, *ufs)}

    for item in ler_csv(pasta, 'itens'):
        valor = Decimal(item['Valor']) * 100
        if valor != valor.to_integral_value():
            raise ValueError(f'Valor de mercadoria com fração de centavo: {item["Valor"]}')
        centavos = int(valor)
        for painel in recortes(paineis, item['Mes'], item['UF']):
            painel.adicionar_item(item['Pedido'], item['Mes'], item['Categoria'], centavos)

    for entrega in ler_csv(pasta, 'entregas'):
        grupo = GRUPOS_PRAZO[entrega['Resultado']]
        dias = int(entrega['Dias'])
        nota = int(entrega['Nota']) if entrega['Nota'] else None
        for painel in recortes(paineis, entrega['Mes'], entrega['UF']):
            painel.adicionar_entrega(entrega['Mes'], entrega['UF'], grupo, dias, nota)

    return {
        'anos': anos,
        'ufs': ufs,
        'paineis': {f'{ano}|{uf}': painel.resumo(meses_por_ano[ano])
                    for (ano, uf), painel in paineis.items()},
    }


def salvar(dados, saida):
    saida.parent.mkdir(parents=True, exist_ok=True)
    arquivo = NamedTemporaryFile('w', dir=saida.parent, encoding='utf-8', newline='\n', delete=False)
    temporario = Path(arquivo.name)
    try:
        with arquivo:
            json.dump(dados, arquivo, ensure_ascii=False, separators=(',', ':'))
            arquivo.write('\n')
        temporario.replace(saida)
    finally:
        temporario.unlink(missing_ok=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dados', type=Path, default=ROOT / 'data' / 'processed')
    parser.add_argument('--saida', type=Path, default=ROOT / 'docs' / 'dados.json')
    args = parser.parse_args()
    salvar(agregar(args.dados), args.saida)

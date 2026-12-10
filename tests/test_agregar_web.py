import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]


class AgregacaoWebTest(unittest.TestCase):
    def test_cli_conta_pedidos_distintos_e_preserva_calendario_dos_recortes(self):
        with TemporaryDirectory() as temporary:
            pasta = Path(temporary)
            arquivos = {
                'meses': [('Mes',), ('2018-02',), ('2017-12',), ('2018-01',)],
                'estados': [('UF',), ('SP',), ('RS',), ('RJ',), ('AC',)],
                'itens': [
                    ('Pedido', 'Mes', 'UF', 'Categoria', 'Valor', 'Frete'),
                    ('pedido-a', '2017-12', 'SP', 'Categoria Z', '5.09', '99.01'),
                    ('pedido-a', '2017-12', 'SP', 'Categoria A', '5.09', '99.01'),
                    ('pedido-b', '2018-02', 'RJ', 'Categoria A', '0.02', '0.01'),
                    ('pedido-c', '2018-02', 'RJ', 'Categoria B', '0.01', '0.00'),
                ],
                'entregas': [
                    ('Mes', 'UF', 'Resultado', 'Dias', 'Nota'),
                    ('2017-12', 'SP', 'Atrasou', 4, 2),
                    ('2017-12', 'SP', 'No prazo', 7, 3),
                    ('2018-02', 'RJ', 'Atrasou', 8, ''),
                    ('2018-02', 'RJ', 'No prazo', 5, 1),
                    ('2018-02', 'RS', 'No prazo', 4, 2),
                ],
            }
            for nome, linhas in arquivos.items():
                with (pasta / f'{nome}.csv').open('w', encoding='utf-8', newline='') as arquivo:
                    csv.writer(arquivo).writerows(linhas)

            saida = pasta / 'publicacao' / 'dados.json'
            execucao = subprocess.run(
                [sys.executable, str(ROOT / 'scripts' / 'agregar_web.py'),
                 '--dados', str(pasta), '--saida', str(saida)],
                text=True, capture_output=True,
            )
            self.assertEqual(execucao.returncode, 0, execucao.stderr)
            bruto = saida.read_text(encoding='utf-8')
            publico = json.loads(bruto)

        self.assertNotIn('pedido-a', bruto)
        self.assertEqual(publico['anos'], [2017, 2018])
        self.assertEqual(publico['ufs'], ['AC', 'RJ', 'RS', 'SP'])
        paineis = publico['paineis']
        self.assertEqual(len(paineis), 15)
        geral = paineis['todos|todos']
        self.assertEqual(geral['comercial'], {
            'mercadorias_centavos': 1021,
            'pedidos': 3,
            'serie': [['2017-12', 1018], ['2018-01', 0], ['2018-02', 3]],
            'categorias': [['Categoria A', 511], ['Categoria Z', 509], ['Categoria B', 1]],
        })
        self.assertEqual(geral['entregas'], {
            'total': 5, 'atrasos': 2, 'prazo_mediano': 5,
            'serie': [['2017-12', 2, 1], ['2018-01', 0, 0], ['2018-02', 3, 1]],
            'ufs': [['RJ', 2, 1], ['SP', 2, 1]],
            'avaliacoes': {'atrasou': {'validas': 1, 'notas_baixas': 1},
                           'no_prazo': {'validas': 3, 'notas_baixas': 2}},
        })
        sp_2017 = paineis['2017|SP']
        self.assertEqual(sp_2017['comercial']['pedidos'], 1)
        self.assertEqual(sp_2017['comercial']['categorias'], [['Categoria A', 509], ['Categoria Z', 509]])
        self.assertEqual(sp_2017['entregas']['prazo_mediano'], 5.5)
        vazia = paineis['2018|AC']
        self.assertEqual(vazia['comercial'], {'mercadorias_centavos': 0, 'pedidos': 0,
            'serie': [['2018-01', 0], ['2018-02', 0]], 'categorias': []})
        self.assertEqual(vazia['entregas'], {'total': 0, 'atrasos': 0, 'prazo_mediano': None,
            'serie': [['2018-01', 0, 0], ['2018-02', 0, 0]], 'ufs': [],
            'avaliacoes': {'atrasou': {'validas': 0, 'notas_baixas': 0},
                           'no_prazo': {'validas': 0, 'notas_baixas': 0}}})

    def test_publicacao_confere_com_as_referencias_da_olist(self):
        saida = ROOT / 'docs' / 'dados.json'
        self.assertTrue(saida.is_file(), 'Gere docs/dados.json com scripts/agregar_web.py.')
        dados = json.loads(saida.read_text(encoding='utf-8'))
        self.assertEqual(dados['anos'], [2017, 2018])
        self.assertEqual(len(dados['ufs']), 27)
        self.assertEqual(len(dados['paineis']), 84)
        geral = dados['paineis']['todos|todos']
        self.assertEqual(geral['comercial']['mercadorias_centavos'], 1_318_102_713)
        self.assertEqual(geral['comercial']['pedidos'], 96_211)
        self.assertEqual(geral['entregas']['total'], 96_203)
        self.assertEqual(geral['entregas']['atrasos'], 6_531)
        self.assertEqual(geral['entregas']['prazo_mediano'], 10)
        self.assertEqual(geral['entregas']['avaliacoes'], {
            'atrasou': {'validas': 6_378, 'notas_baixas': 3_981},
            'no_prazo': {'validas': 89_182, 'notas_baixas': 8_247},
        })
        self.assertEqual(dict(geral['comercial']['serie'])['2017-11'], 98_776_537)
        self.assertEqual(geral['entregas']['ufs'][:2], [['SP', 40_399, 1_817], ['RJ', 12_310, 1_495]])
        recorte = dados['paineis']['2017|todos']['entregas']
        self.assertEqual((recorte['total'], recorte['atrasos']), (43_426, 2_453))
        self.assertAlmostEqual(100 * recorte['atrasos'] / recorte['total'], 5.65, places=2)


if __name__ == '__main__':
    unittest.main()

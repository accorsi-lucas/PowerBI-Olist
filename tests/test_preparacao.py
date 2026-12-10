import csv
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from decimal import Decimal
from pathlib import Path
from statistics import median


ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT / 'data' / 'raw' / 'olist-v2.zip'


class PreparacaoOlistTest(unittest.TestCase):
    def test_recorte_comercial_e_logistico_reconcilia_com_o_csv_oficial(self):
        self.assertTrue(ORIGINAL.is_file(), 'Salve o ZIP oficial da Olist em data/raw/olist-v2.zip, conforme o README.')
        with tempfile.TemporaryDirectory() as output:
            result = subprocess.run(
                [sys.executable, str(ROOT / 'scripts' / 'preparar.py'),
                 '--zip', str(ORIGINAL), '--saida', output],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

            def read(name):
                path = Path(output) / f'{name}.csv'
                with path.open(encoding='utf-8', newline='') as file:
                    return list(csv.DictReader(file))

            items = read('itens')
            self.assertEqual(len(items), 109_880)
            self.assertEqual(len({x['Pedido'] for x in items}), 96_211)
            self.assertEqual(sum(Decimal(x['Valor']) for x in items), Decimal('13181027.13'))
            self.assertEqual(sum(Decimal(x['Frete']) for x in items), Decimal('2192092.88'))
            self.assertEqual(len(read('meses')), 20)

            deliveries = read('entregas')
            self.assertEqual(len(deliveries), 96_203)
            self.assertEqual(median(int(x['Dias']) for x in deliveries), 10)
            self.assertEqual(Counter(x['Resultado'] for x in deliveries),
                             {'No prazo': 89_672, 'Atrasou': 6_531})
            answered = [x for x in deliveries if x['Nota']]
            self.assertEqual(len(answered), 95_560)
            self.assertEqual(Counter(x['Resultado'] for x in answered if int(x['Nota']) <= 2),
                             {'No prazo': 8_247, 'Atrasou': 3_981})
            self.assertEqual(sum(x['Nota'] != '' for x in answered if x['Resultado'] == 'Atrasou'), 6_378)
            self.assertEqual(sum(x['Resultado'] == 'Atrasou' and x['Mes'] == '2018-03'
                                 for x in deliveries), 1_328)


if __name__ == '__main__':
    unittest.main()

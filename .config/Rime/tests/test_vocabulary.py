import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('vocabulary', ROOT / 'manage_vocabulary.py')
vocabulary = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vocabulary)


class VocabularyTests(unittest.TestCase):
    def test_uses_full_codes_instead_of_short_codes(self):
        codes = vocabulary.full_codes([
            ['工', 'a', '100', 'aa'], ['工', 'aaaa', '1'],
            ['作', 'wt', '100'], ['作', 'wthf', '1'],
            ['流', 'iycq', '1'], ['程', 'tkgg', '1'],
        ])
        self.assertEqual(vocabulary.encode('工作', codes), 'aawt')
        self.assertEqual(vocabulary.encode('工作流', codes), 'awiy')
        self.assertEqual(vocabulary.encode('工作流程', codes), 'awit')
        self.assertEqual(vocabulary.encode('工作流程流', codes), 'awii')

    def test_missing_character_does_not_silently_generate_wrong_code(self):
        with self.assertRaises(KeyError):
            vocabulary.encode('未知', {})

    def test_unique_prefix_is_deferred_but_remains_in_pinyin(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'wubi86.dict.yaml').write_text(
                '---\nname: wubi86\n...\n云\tfcu\t9\n原\tdrii\t9\n'
                '生\ttgd\t9\n旧词\tfdtg\t999\n', encoding='utf-8')
            data = {'groups': {'测试': {'云原生': 'yun yuan sheng'}},
                    'allow_auto_select_changes': [], 'code_overrides': {}}
            (root / 'professional.json').write_text(json.dumps(data), encoding='utf-8')
            files = vocabulary.generate(root)
            self.assertNotIn('云原生\tfdtg', files['wubi86_personal.dict.yaml'])
            self.assertIn('云原生\tyun yuan sheng', files['wubi86_personal_pinyin.dict.yaml'])
            data['allow_auto_select_changes'] = ['云原生']
            (root / 'professional.json').write_text(json.dumps(data), encoding='utf-8')
            files = vocabulary.generate(root)
            self.assertIn('云原生\tfdtg\t1', files['wubi86_personal.dict.yaml'])

    def test_wrong_pinyin_and_unknown_override_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for data in [
                {'groups': {'测试': {'云原生': 'yun yuan'}}},
                {'groups': {}, 'code_overrides': {'未知词': 'abcd'}},
            ]:
                (root / 'professional.json').write_text(json.dumps(data), encoding='utf-8')
                with self.assertRaises(ValueError):
                    vocabulary.load_personal(root)

    def test_pinned_dictionary_integrity_and_generated_files(self):
        vocabulary.verify_ice(ROOT)
        for name, content in vocabulary.generate(ROOT).items():
            self.assertEqual((ROOT / name).read_text(encoding='utf-8'), content, name)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copy2(ROOT / 'ice.lock.json', root)
            for name in vocabulary.ICE_FILES:
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / name, target)
            (root / vocabulary.ICE_FILES[0]).write_text('tampered', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, '校验失败'):
                vocabulary.verify_ice(root)


if __name__ == '__main__':
    unittest.main()
